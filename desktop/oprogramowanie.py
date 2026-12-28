# SPDX-License-Identifier: AGPL-3.0-or-later
"""Oprogramowanie drukarki (HP i Brother) oraz sterowniki w Windows.

HP: drukarka sama pobiera i wgrywa plik od producenta, my tylko wydajemy polecenie (python-hp-printer, MIT).
Brother: pytamy oficjalny serwer Brothera i wysyłamy drukarce jego plik (PrintBridge, MIT)."""
import json
import os
import re
import socket
import subprocess
import sys
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urlsplit
from xml.sax.saxutils import escape

BR_OID = "1.3.6.1.4.1.2435.2.4.3.99.3.1.6.1.2"
BR_URL = "https://firmverup.brother.co.jp/kne_bh7_update_nt_ssl/ifax2.asmx/fileUpdate"
HP_FW = "/FirmwareUpdate/WebFWUpdate"
HP_FW_NS = "http://www.hp.com/schemas/imaging/con/ledm/firmwareupdatedyn/2010/12/12"
MAX = 400_000_000


# ───── HP ─────
def hp_stan(hp, ip):
    """{"stan","nowa","postep","blad"} albo None, gdy drukarka nie ma aktualizacji przez sieć."""
    try:
        x = hp(ip, HP_FW)
    except (OSError, ValueError):
        return None
    p = lambda t: (re.search(rf"<(?:\w+:)?{t}[^>]*>\s*([^<]*?)\s*<", x) or [None, ""])[1]
    if not p("Status"):
        return None
    nowa = re.search(r"<(?:\w+:)?TargetFWVersion>.*?<(?:\w+:)?Revision>\s*([^<]*?)\s*<", x, re.S)
    return {"stan": p("Status"), "nowa": nowa[1] if nowa else p("TargetFWVersion"), "postep": p("ProgressPercentage"), "blad": p("Error")}


def hp_akcja(hp, ip, akcja, haslo=""):
    hp(ip, HP_FW + "/StateAction", f'<?xml version="1.0" encoding="UTF-8"?><fwudyn:FirmwareUpdateAction xmlns:fwudyn="{HP_FW_NS}">'
       f"<fwudyn:UpdateAction>{akcja}</fwudyn:UpdateAction></fwudyn:FirmwareUpdateAction>", haslo, 20, "PUT")


def cdm_stan(cdm, ip):
    s, c = cdm(ip, "/cdm/firmwareUpdate/v2/updateStatus"), cdm(ip, "/cdm/firmwareUpdate/v2/updateCheck")
    if not s and not c:
        return None
    s, c = s or {}, c or {}
    stan = c.get("state") if s.get("state") in (None, "", "idle") else s["state"]
    return {"stan": stan or "idle", "nowa": c.get("availableVersion") or s.get("toVersion") or "",
            "postep": str(s.get("downloadProgressPercent") or ""), "blad": s.get("failureReason") or ""}


# ───── Brother ─────
def br_dane(wiersze):
    """Wiersze MODEL="…", SPEC="…", FIRMID="…", FIRMVER="…" → opis do zapytania."""
    d, czesci, nr = {}, [], None
    for w in wiersze:
        w = w.decode("latin-1") if isinstance(w, bytes) else str(w)
        for k, v in re.findall(r'(\w+)\s*=\s*"?([^"\r\n]*)"?', w):
            v = v.strip()
            if k == "FIRMID":
                nr = v
            elif k == "FIRMVER" and v:
                czesci.append((nr or "MAIN", v))
                nr = None
            elif k in ("MODEL", "SPEC"):
                d[k] = v
    return {"model": d.get("MODEL", ""), "spec": d.get("SPEC", ""), "czesci": czesci}


def br_zapytanie(model, spec, nr, wersja):
    e = lambda t: escape(t, {'"': "&quot;"})
    return ("<REQUESTINFO><FIRMUPDATETOOLINFO>"
            f"<FIRMCATEGORY>{e('MAIN' if nr == 'FIRM' else nr)}</FIRMCATEGORY><OS>WIN_NATIVE</OS><INSPECTMODE>0</INSPECTMODE>"
            f"</FIRMUPDATETOOLINFO><FIRMUPDATEINFO><MODELINFO><NAME>{e(model)}</NAME><SPEC>{e(spec)}</SPEC><DRIVER>EWS</DRIVER>"
            f"<FIRMINFO><FIRM><ID>{e(nr)}</ID><VERSION>{e(wersja)}</VERSION></FIRM></FIRMINFO></MODELINFO><DRIVERCNT>1</DRIVERCNT>"
            "<LOGNO>2</LOGNO><NEEDRESPONSE>1</NEEDRESPONSE></FIRMUPDATEINFO></REQUESTINFO>")


def br_zaufany(url):
    u = urlsplit(url)
    h = (u.hostname or "").lower()
    return u.scheme in ("http", "https") and any(h == d or h.endswith("." + d) for d in ("brother.co.jp", "brother.com", "brother-usa.com"))


def br_odpowiedz(xml):
    """(kod, wersja, adres): kod "0" = jest nowsza, "1" = aktualna, inny = serwer nie zna modelu."""
    try:
        k = ET.fromstring(xml)
    except ET.ParseError:
        return "", "", ""
    p = lambda n: next((e.text.strip() for e in k.iter() if e.tag.split("}")[-1] == n and e.text), "")
    return p("VERSIONCHECK"), p("LATESTVERSION"), p("PATH")


def br_pytaj(d):
    """Pierwsza część oprogramowania, dla której serwer ma nowszą wersję."""
    znany = False
    for nr, wersja in d["czesci"]:
        r = urllib.request.Request(BR_URL, br_zapytanie(d["model"], d["spec"], nr, wersja).encode(),
                                   {"Content-Type": "text/xml", "User-Agent": "BrHttpc/1.00"})
        with urllib.request.urlopen(r, timeout=20) as o:
            kod, nowa, adres = br_odpowiedz(o.read(1_000_000))
        znany |= kod in ("0", "1")
        if kod == "0" and adres:
            if not br_zaufany(adres):
                raise OSError("adres spoza domeny Brothera")
            return {"nr": nr, "wersja": wersja, "nowa": nowa, "adres": adres}
    return {"znany": znany}


class _TylkoBrother(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not br_zaufany(newurl):
            raise OSError("przekierowanie poza domenę Brothera")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def br_pobierz(adres, plik, postep):
    with urllib.request.build_opener(_TylkoBrother()).open(adres, timeout=30) as o:
        razem, dane = int(o.headers.get("Content-Length") or 0), b""
        while b := o.read(65536):
            dane += b
            if len(dane) > MAX:
                raise OSError("plik jest za duży")
            postep(len(dane), 2 * razem)
    if razem and len(dane) != razem:
        raise OSError("plik pobrany tylko częściowo")
    if b"@PJL" not in dane[:64]:
        raise OSError("to nie jest plik oprogramowania Brothera")
    Path(plik).write_bytes(dane)
    return dane


def br_wyslij(ip, dane, postep, port=9100):
    with socket.create_connection((ip, port), timeout=60) as s:
        for i in range(0, len(dane), 65536):
            s.sendall(dane[i:i + 65536])
            postep(len(dane) + i, 2 * len(dane))
        s.shutdown(socket.SHUT_WR)


# ───── sterowniki w Windows ─────
_SPIS = r"""$ErrorActionPreference='SilentlyContinue';[Console]::OutputEncoding=[Text.Encoding]::UTF8
$d=@{};Get-PrinterDriver|%{$v=[uint64]$_.DriverVersion;$d[$_.Name]=@{w=(3..0|%{($v -shr (16*$_)) -band 0xffff}) -join '.';p=$_.Manufacturer}}
ConvertTo-Json -Compress @(Get-Printer|%{@{n=$_.Name;s=$_.DriverName;w=$d[$_.DriverName].w;p=$d[$_.DriverName].p;port=$_.PortName;stan=[string]$_.PrinterStatus;zadania=[int]$_.JobCount}})"""
_CZYSC = ("Stop-Service Spooler -Force; Remove-Item \"$env:SystemRoot\\System32\\spool\\PRINTERS\\*\" -Force -Recurse "
          "-ErrorAction SilentlyContinue; Start-Service Spooler; if((Get-Service Spooler).Status -ne 'Running'){exit 1}")


def _ps(kod, limit=60, env=None):
    return subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command", kod],
                          capture_output=True, timeout=limit, env=env, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def czytaj_spis(tekst):
    d = json.loads(tekst or "[]")
    d = d if isinstance(d, list) else [d]
    # Wydruki do pliku i faksu nie są drukarkami.
    return [x for x in d if x.get("n") and not re.search(r"(?i)print to pdf|xps|onenote|\bfax\b|by paker", f"{x['n']} {x.get('s')}")]


def sterowniki():
    if sys.platform != "win32":
        return []
    return czytaj_spis(_ps(_SPIS).stdout.decode("utf-8", "replace").strip().lstrip("\ufeff"))


# Strony testowe idą przez sterownik Windows, więc działają z drukarką każdej marki. Dane wchodzą zmiennymi środowiska.
_DRUK = r"""$ErrorActionPreference='Stop';[Console]::OutputEncoding=[Text.Encoding]::UTF8;Add-Type -AssemblyName System.Drawing
$d=New-Object System.Drawing.Printing.PrintDocument;$u=$d.PrinterSettings;$u.PrinterName=$env:PAKER_DRUKARKA
if(-not $u.IsValid){[Console]::Error.Write('IsValid');exit 3}
if($env:PAKER_CO -eq 'podajniki'){ConvertTo-Json -Compress @($u.PaperSources|%{$_.SourceName});exit}
$d.DocumentName=$env:PAKER_TYTUL;$d.PrintController=New-Object System.Drawing.Printing.StandardPrintController
if($env:PAKER_PLIK){$u.PrintToFile=$true;$u.PrintFileName=$env:PAKER_PLIK}
if($env:PAKER_PODAJNIK){$z=@($u.PaperSources|?{$_.SourceName -eq $env:PAKER_PODAJNIK})[0];if(-not $z){[Console]::Error.Write('PaperSource');exit 4};$d.DefaultPageSettings.PaperSource=$z}
$global:nr=0;$global:zle=''
$d.add_PrintPage({param($s,$e) try{
$global:nr++;$g=$e.Graphics;$g.PageUnit='Millimeter';$w=$e.PageBounds.Width*0.254;$h=$e.PageBounds.Height*0.254
$x0=$e.PageSettings.HardMarginX*0.254;$y0=$e.PageSettings.HardMarginY*0.254;$g.TranslateTransform(-$x0,-$y0)
$k=[Drawing.Brushes]::Black;$p=New-Object Drawing.Pen([Drawing.Color]::Black),0.2;$f=New-Object Drawing.Font 'Arial',10;$m=12
if($env:PAKER_CO -eq 'papier'){
$g.DrawRectangle($p,[single]$m,[single]$m,[single]($w-2*$m),[single]($h-2*$m))
for($i=0;$i -le 20;$i++){$l=if($i%5){3}else{6};$g.DrawLine($p,[single]$m,[single]($m+$i),[single]($m+$l),[single]($m+$i));$g.DrawLine($p,[single]($m+$i),[single]$m,[single]($m+$i),[single]($m+$l))}
$g.DrawString("$($global:nr) / $($env:PAKER_ILE)",(New-Object Drawing.Font 'Arial',48),$k,[single]($w/2-35),[single]($h/2-15))
$g.DrawString("$($env:PAKER_TYTUL)  $($env:PAKER_DRUKARKA)  $(Get-Date -Format 'yyyy-MM-dd HH:mm')",$f,$k,[single]($m+10),[single]($h-$m-12))
}else{
$g.DrawString("$($env:PAKER_TYTUL)  $($env:PAKER_DRUKARKA)  $(Get-Date -Format 'yyyy-MM-dd HH:mm')",$f,$k,[single]$m,[single]$m)
$b=($w-2*$m);$y=$m+10
$kol=@(@(0,174,239),@(236,0,140),@(255,242,0),@(0,0,0),@(230,30,30),@(0,150,70),@(40,50,150))
$n=$b/$kol.Count;for($i=0;$i -lt $kol.Count;$i++){$q=New-Object Drawing.SolidBrush ([Drawing.Color]::FromArgb($kol[$i][0],$kol[$i][1],$kol[$i][2]));$g.FillRectangle($q,[single]($m+$i*$n),[single]$y,[single]($n-2),[single]28)}
$y+=34
foreach($c in $kol[0..3]){for($i=0;$i -lt 20;$i++){$t=$i/19;$q=New-Object Drawing.SolidBrush ([Drawing.Color]::FromArgb([int](255-(255-$c[0])*$t),[int](255-(255-$c[1])*$t),[int](255-(255-$c[2])*$t)));$g.FillRectangle($q,[single]($m+$i*$b/20),[single]$y,[single]($b/20+0.1),[single]10)};$y+=12}
$y+=4;foreach($c in $kol[0..3]){$q=New-Object Drawing.Pen ([Drawing.Color]::FromArgb($c[0],$c[1],$c[2])),0.15;for($i=0;$i -lt 12;$i++){$g.DrawLine($q,[single]$m,[single]($y+$i*1.2),[single]($m+$b),[single]($y+$i*1.2))};$y+=16}
for($i=0;$i -le $b/2;$i++){$g.DrawLine($p,[single]($m+$i*2),[single]$y,[single]($m+$i*2),[single]($y+18))}
$y+=22;foreach($r in 5,6,8,10,14){$g.DrawString("$r pt  ABCDEFGHIJKLMNOPQRSTUVWXYZ 0123456789",(New-Object Drawing.Font 'Arial',$r),$k,[single]$m,[single]$y);$y+=$r*0.55}}
$e.HasMorePages=$global:nr -lt [int]$env:PAKER_ILE
}catch{$global:zle="$_";$e.Cancel=$true}})
$d.Print();if($global:zle){[Console]::Error.Write($global:zle);exit 5}"""


def _druk(co, drukarka, **dane):
    if sys.platform != "win32":
        raise OSError("Windows")
    srod = {**os.environ, "PAKER_CO": co, "PAKER_DRUKARKA": drukarka, **{"PAKER_" + k.upper(): str(v) for k, v in dane.items()}}
    r = _ps(_DRUK, 180, env=srod)
    if r.returncode:
        raise OSError(r.stderr.decode("utf-8", "replace").strip()[:300] or r.returncode)
    return r.stdout.decode("utf-8", "replace").strip().lstrip("\ufeff")


def podajniki(drukarka):
    d = json.loads(_druk("podajniki", drukarka) or "[]")
    return [x for x in (d if isinstance(d, list) else [d]) if x]


def drukuj(co, drukarka, ile=1, podajnik="", tytul="Test", plik=""):
    if co not in ("kolor", "papier") or type(ile) is not int or not 1 <= ile <= 50:
        raise ValueError(co)
    _druk(co, drukarka, ile=ile if co == "papier" else 1, podajnik=podajnik, tytul=tytul, plik=plik)


def wyczysc_kolejke():
    """Zatrzymuje bufor wydruku, usuwa zawieszone zadania i uruchamia go znowu. Windows pyta o zgodę administratora."""
    import base64
    kod = base64.b64encode(_CZYSC.encode("utf-16-le")).decode()
    r = _ps("$p=Start-Process powershell.exe -Verb RunAs -WindowStyle Hidden -Wait -PassThru "
            f"-ArgumentList '-NoProfile','-EncodedCommand','{kod}'; exit $p.ExitCode", 180)
    return r.returncode == 0
