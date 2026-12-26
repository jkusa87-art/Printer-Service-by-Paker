# SPDX-License-Identifier: AGPL-3.0-or-later
"""Drukarki innych marek: odczyt przez SNMP (Printer-MIB), dane Brothera i HP, konserwacja.

Oznaczenia pól Brothera: biblioteka brother (Apache-2.0, Maciej Bieniek).
Polecenia HP LEDM: hp-printer-maintenance (MIT), nowsze drukarki HP (CDM): python-hp-printer (MIT)."""
import asyncio
import contextlib
import json
import logging
import re
import socket
import ssl
import time
import urllib.error
import urllib.request
from datetime import datetime

import canon
import oprogramowanie as opr
import usbwin

log = logging.getLogger("serwis")
MARKI = ("Brother", "Canon", "HP", "Epson", "Samsung", "Xerox", "Kyocera", "Ricoh", "Lexmark", "OKI", "Konica Minolta", "Sharp",
         "Toshiba", "Pantum", "Dell", "Develop", "Utax", "Olivetti")
O_NAZWA, O_SYS = "1.3.6.1.2.1.25.3.2.1.3.1", "1.3.6.1.2.1.1.1.0"
O_SERIAL, O_STRONY = "1.3.6.1.2.1.43.5.1.1.17.1", "1.3.6.1.2.1.43.10.2.1.4.1.1"
O_STAN, O_BLEDY = "1.3.6.1.2.1.25.3.5.1.1.1", "1.3.6.1.2.1.25.3.5.1.2.1"
O_EKRAN, O_MATER = "1.3.6.1.2.1.43.16.5.1.2.1", "1.3.6.1.2.1.43.11.1.1"
BR = "1.3.6.1.4.1.2435.2.3.9.4.2.1.5.5"
# bity hrPrinterDetectedErrorState, od najstarszego
BLEDY = ("mało papieru", "brak papieru", "mało tonera lub tuszu", "brak tonera lub tuszu", "otwarta pokrywa", "zacięcie papieru",
         "offline", "wymaga serwisu", "brak podajnika", "brak odbiornika", "brak materiału", "odbiornik prawie pełny",
         "odbiornik pełny", "pusty podajnik", "przekroczony termin przeglądu")
POWAZNE = {1, 3, 4, 5, 6, 7, 8, 9, 10, 12}

_KOL = ("czarny", "cyjan", "magenta", "żółty")
BR_KONS = {"41": "Bęben", "69": "Pas transferu", "6a": "Fuser", "6b": "Laser", "6c": "Rolki podajnika uniwersalnego",
           "6d": "Rolki podajnika 1", "80": "Bęben czarny", "79": "Bęben cyjan", "7a": "Bęben magenta", "7b": "Bęben żółty",
           "85": "Pojemnik na zużyty tusz",
           **{a: "Toner/tusz " + k for a, k in zip(("6f", "70", "71", "72"), _KOL)}}
BR_LICZ = {"00": "Strony razem", "01": "Strony czarno-białe", "02": "Strony kolorowe", "06": "Dupleks", "12": "Czarny",
           "13": "Cyjan", "14": "Magenta", "15": "Żółty", "16": "Obrazy"}
BR_DO = {"73": "Laser", "77": "Rolki podajnika 1", "82": "Bęben", "86": "Rolki podajnika uniwersalnego", "88": "Pas transferu",
         "89": "Fuser", "a4": "Bęben czarny", "a5": "Bęben cyjan", "a6": "Bęben magenta", "a7": "Bęben żółty"}


# ───── SNMP ─────
async def _pobierz(ip, pojedyncze, tabele, limit):
    from pysnmp.hlapi.v1arch.asyncio import (CommunityData, ObjectIdentity, ObjectType, SnmpDispatcher, UdpTransportTarget,
                                             get_cmd, next_cmd)
    from pysnmp.proto.rfc1905 import EndOfMibView, NoSuchInstance, NoSuchObject
    puste = (EndOfMibView, NoSuchInstance, NoSuchObject)
    out, d = {}, SnmpDispatcher()
    val = lambda v: v.asOctets() if hasattr(v, "asOctets") else int(v) if hasattr(v, "__int__") else str(v)
    try:
        cel = await UdpTransportTarget.create((ip, 161), timeout=limit, retries=1)
        com = CommunityData("public", mpModel=0)
        for n, oid in enumerate(pojedyncze):
            err, stat, _i, vb = await get_cmd(d, com, cel, ObjectType(ObjectIdentity(oid)))
            if err:
                if n == 0:
                    return out  # brak SNMP
                continue
            if not stat and vb and not isinstance(vb[0][1], puste):
                out[oid] = val(vb[0][1])
        for baza in tabele:
            oid = baza
            for _ in range(200):
                err, stat, _i, vb = await next_cmd(d, com, cel, ObjectType(ObjectIdentity(oid)))
                if err or stat or not vb or isinstance(vb[0][1], puste):
                    break
                nowy = str(vb[0][0])
                if not nowy.startswith(baza + ".") or nowy == oid:
                    break
                oid = nowy
                out[oid] = val(vb[0][1])
    finally:
        d.transport_dispatcher.close_dispatcher()
    return out


def snmp(ip, pojedyncze, tabele=(), limit=2):
    return asyncio.run(_pobierz(ip, pojedyncze, tabele, limit))


def _tekst(v):
    if isinstance(v, bytes):
        for k in ("utf-8", "latin-1"):
            try:
                v = v.decode(k)
                break
            except UnicodeDecodeError:
                continue
    return re.sub(r"\s+", " ", str(v or "").replace("\0", "")).strip()


def marka_z(tekst):
    t = tekst.lower()
    if "hewlett" in t or "laserjet" in t or "officejet" in t or "deskjet" in t:
        return "HP"
    return next((m for m in MARKI if re.search(rf"\b{re.escape(m.lower())}\b", t)), "")


def przedstaw(ip):
    """(marka, nazwa) albo None, gdy urządzenie nie odpowiada jak drukarka."""
    d = snmp(ip, [O_SYS, O_NAZWA], limit=1.5)
    nazwa = _tekst(d.get(O_NAZWA)) or _tekst(d.get(O_SYS))
    return (marka_z(nazwa + " " + _tekst(d.get(O_SYS))), nazwa) if nazwa else None


def brother_pola(dane, mapa, procent):
    """Rekordy po 7 bajtów: kod, 01 04, wartość 4 bajty; na końcu FF."""
    out = []
    dane = dane or b""
    for i in range(0, len(dane) - 6, 7):
        r = dane[i:i + 7]
        kod = f"{r[0]:02x}"
        if r[0] == 0xFF or r[1:3] != b"\x01\x04":
            break
        if kod in mapa:
            v = int.from_bytes(r[3:], "big")
            if procent:
                v = round(v / 100)
                if v > 100:
                    continue
            out.append({"n": mapa[kod], "v": v})
    return out


def z_mib(d, marka, nazwa):
    mater = {}
    for oid, v in d.items():
        m = re.fullmatch(re.escape(O_MATER) + r"\.(\d+)\.(\d+)\.(\d+)", oid)
        if m:
            mater.setdefault((int(m[2]), int(m[3])), {})[int(m[1])] = v
    tusze, uwagi = [], []
    for k in sorted(mater):
        w = mater[k]
        op, mx, lv = _tekst(w.get(6)), w.get(8), w.get(9)
        if not op or not isinstance(lv, int):
            continue
        if isinstance(mx, int) and mx > 0 and lv >= 0:
            tusze.append({"kolor": op, "poziom": min(100, round(100 * lv / mx)), "odpad": w.get(4) == 4})
        else:
            uwagi.append({"n": op, "v": {-3: "jest", -2: "nieznany"}.get(lv, "?")})
    b = d.get(O_BLEDY) or b""
    bity = [i for i in range(min(len(b) * 8, len(BLEDY))) if b[i // 8] & (0x80 >> i % 8)] if isinstance(b, bytes) else []
    ekran = " ".join(_tekst(v) for o, v in sorted(d.items()) if o.startswith(O_EKRAN + "."))
    strony = [{"n": "Strony razem", "v": d[O_STRONY]}] if isinstance(d.get(O_STRONY), int) else []
    if marka == "Brother":
        br = brother_pola(d.get(BR + ".10.0"), BR_LICZ, False)
        strony = br or strony
        strony += [{"n": "Do wymiany: " + x["n"], "v": x["v"]} for x in brother_pola(d.get(BR + ".11.0"), BR_DO, False)]
        kons = brother_pola(d.get(BR + ".8.0"), BR_KONS, True)
        tusze = [{"kolor": x["n"], "poziom": x["v"], "odpad": False} for x in kons] or tusze
    return {"nazwa": nazwa, "marka": marka, "inna": True, "model": None, "wykryty": None, "zrodlo": None,
            "serial": _tekst(d.get(O_SERIAL)) or None, "firmware": _tekst(d.get(BR + ".17.0")) or None,
            "gotowa": not (set(bity) & POWAZNE) if O_STAN in d or O_BLEDY in d else None,
            "stan": ekran or None, "blad": ", ".join(BLEDY[i] for i in bity) or None, "tusze": tusze, "liczniki": [],
            "strony": strony + uwagi, "pamiec": False, "zerowanie": False, "konserwacja": []}


# ───── HP ─────
HP_NS = "http://www.hp.com/schemas/imaging/con/ledm/internalprintdyn/2008/03/21"
HP_CAL = "http://www.hp.com/schemas/imaging/con/cnx/markingagentcalibration/2009/04/08"
HP_OP = {"dysze": ("pqDiagnosticsPage", "cleaningVerificationPage"), "czyszczenie": ("cleaningPage",), "mocne": ("cleaningPageLevel2",),
         "najmocniejsze": ("cleaningPageLevel3",), "raport": ("configurationPage",)}


class _TaSamaDrukarka(urllib.request.HTTPRedirectHandler):
    """Przekierowanie tylko na https tej samej drukarki, żeby hasło nie poszło gdzie indziej."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        from urllib.parse import urlsplit
        a, b = urlsplit(req.full_url), urlsplit(newurl)
        if b.scheme != "https" or a.hostname != b.hostname or a.path != b.path:
            return None
        return urllib.request.Request(newurl, data=req.data, headers=dict(req.header_items()), method=req.get_method())


def _hp(ip, sciezka, tresc=None, haslo="", limit=8, metoda=None, schemat="http", typ="text/xml; charset=utf-8"):
    url = f"{schemat}://{ip}{sciezka}"
    ctx = ssl.create_default_context()
    ctx.check_hostname, ctx.verify_mode = False, ssl.CERT_NONE  # drukarki mają własne certyfikaty
    h = [_TaSamaDrukarka(), urllib.request.HTTPSHandler(context=ctx), urllib.request.ProxyHandler({})]
    if haslo:
        m = urllib.request.HTTPPasswordMgrWithDefaultRealm()
        for s in ("http", "https"):
            m.add_password(None, f"{s}://{ip}/", "admin", haslo)
        h += [urllib.request.HTTPDigestAuthHandler(m), urllib.request.HTTPBasicAuthHandler(m)]
    r = urllib.request.Request(url, data=tresc.encode() if tresc else None,
                               method=metoda,
                               headers={"Content-Type": typ, "Origin": f"{schemat}://{ip}", "Referer": f"{schemat}://{ip}/"})
    with urllib.request.build_opener(*h).open(r, timeout=limit) as o:
        return o.read(2_000_000).decode("utf-8", "replace")


def hp_operacje(ip):
    try:
        cap = _hp(ip, "/DevMgmt/InternalPrintCap.xml")
    except (OSError, ValueError):
        return {}
    typy = set(re.findall(r"(?i)<(?:\w+:)?\w*jobtype[^>]*>\s*([\w-]+)\s*<", cap))
    out = {}
    for k, kand in HP_OP.items():
        t = next((x for x in kand if x in typy), None)
        if t:
            out[k] = t
    return out


def hp_wyrownanie(ip):
    try:
        return "CalibrationState" in _hp(ip, "/Calibration/State")
    except (OSError, ValueError):
        return False


def cdm(ip, sciezka, dane=None, haslo=""):
    """Nowsze HP mówią JSON-em. Odczyt zwraca słownik albo None, zapis rzuca błąd."""
    for schemat in ("http", "https"):
        try:
            r = _hp(ip, sciezka, json.dumps(dane) if dane else None, haslo, 20 if dane else 6, "PATCH" if dane else None, schemat, "application/json")
            if dane:
                return {}
            r = json.loads(r)
            return r if isinstance(r, dict) else None
        except urllib.error.HTTPError as e:
            if dane and (schemat == "https" or e.code in (401, 403)):
                raise
            if e.code == 404 and not dane:
                return None
        except (OSError, ValueError):
            if dane and schemat == "https":
                raise
    return None


CDM_OP = {"dysze": ("cleaningVerificationPage", "printQualityTestReport"), "czyszczenie": ("cleaningPage",), "mocne": ("cleaningPageLevel2",),
          "najmocniejsze": ("cleaningPageLevel3",), "raport": ("configurationReport",)}
CDM_KOLOR = {"K": "czarny", "C": "cyjan", "M": "magenta", "Y": "żółty", "CMY": "kolor"}


def z_cdm(ip, r):
    """Uzupełnia odczyt danymi z CDM; zwraca polecenia konserwacji albo None, gdy to nie ten protokół."""
    d = cdm(ip, "/cdm/system/v1/identity")
    if not d:
        return None
    r["serial"], r["firmware"] = d.get("serialNumber") or r["serial"], d.get("firmwareVersion") or r["firmware"]
    tusze = []
    for t in (cdm(ip, "/cdm/supply/v1/suppliesPublic") or {}).get("suppliesList") or []:
        p = t.get("percentLifeDisplay")
        if isinstance(p, int) and 0 <= p <= 100:
            tusze.append({"kolor": CDM_KOLOR.get(t.get("supplyColorCode"), t.get("supplyColorCode") or "?"), "poziom": p, "odpad": False})
    r["tusze"] = tusze or r["tusze"]
    u = ((cdm(ip, "/cdm/deviceUsage/v1/lifetimeCounters") or {}).get("printUsage") or {}).get("impressions") or {}
    h = (cdm(ip, "/cdm/deviceUsage/v1/serviceCounters") or {}).get("hardwareEvents") or {}
    strony = [{"n": n, "v": s[k]} for s, k, n in ((u, "total", "Strony razem"), (u, "monochrome", "Strony czarno-białe"), (u, "color", "Strony kolorowe"),
              (h, "jamEventCount", "Zacięcia papieru"), (h, "mispickEventCount", "Nieudane pobrania papieru")) if isinstance(s.get(k), int)]
    r["strony"] = strony or r["strony"]
    raporty = {x.get("reportId") for x in (cdm(ip, "/cdm/report/v1/reports") or {}).get("reports") or [] if x.get("printable") == "true"}
    ops = {k: next(x for x in kand if x in raporty) for k, kand in CDM_OP.items() if raporty & set(kand)}
    if any(x.get("calibrationType") == "penAlignSemiauto" for x in (cdm(ip, "/cdm/calibration/v1/calibrations") or {}).get("calibrations") or []):
        ops["wyrownanie"] = "penAlignSemiauto"
    return ops


def hp_licznik(ip):
    try:
        x = _hp(ip, "/DevMgmt/ProductUsageDyn.xml")
    except (OSError, ValueError):
        return []
    out = []
    for tag, n in (("TotalImpressions", "Strony razem"), ("MonochromeImpressions", "Strony czarno-białe"),
                   ("ColorImpressions", "Strony kolorowe"), ("DuplexSheets", "Dupleks"), ("JamEvents", "Zacięcia papieru"),
                   ("MispickEvents", "Nieudane pobrania papieru")):
        m = re.search(rf"<(?:\w+:)?{tag}[^>]*>\s*(\d+)\s*<", x)
        if m:
            out.append({"n": n, "v": int(m[1])})
    return out


# Polecenia PJL Brothera dla atramentowych (port 9100). Zna je panel „printers” (wryayusf17); autor podaje DCP-T720DW.
BR_PJL = {"dysze": "PINCHKPRINT", "czyszczenie": "NORMALPURGE=ALL", "mocne": "POWERPURGE=ALL", "najmocniejsze": "SUPERPOWERPURGE=ALL"}
BR_PORT = 9100


def brother_atrament(nazwa):
    return bool(re.search(r"\b(DCP|MFC|HL)-[JT]\d", nazwa, re.I))


class Inna:
    """Ten sam zestaw metod co Drukarka, dla innych marek."""
    CZEKAJ = 1.5

    def __init__(self, cel, blad):
        self.cel, self.Blad = cel, blad
        self.ops, self._hp, self._br, self.canon, self._cdm, self._fw = [], {}, False, None, False, None
        self.marka, self.firmware = cel.get("marka") or "", None
        self.ip = cel["id"] if cel["typ"] == "snmp" else None

    def zamknij(self):
        pass

    def _port(self):
        try:
            return self.cel["port"]() if "port" in self.cel else usbwin.otworz(self.cel["id"])
        except OSError as e:
            raise self.Blad("brak_polaczenia", e)

    def czytaj(self):
        r = {"snmp": self._z_sieci, "canonserwis": self._z_serwisu, "usbinne": self._z_usb}[self.cel["typ"]]()
        self.ops, self.marka, self.firmware = r["konserwacja"], r["marka"], r["firmware"]
        return {**r, "typ": self.cel["typ"]}

    def _z_sieci(self):
        pojed = [O_SYS, O_NAZWA, O_SERIAL, O_STRONY, O_STAN, O_BLEDY]
        d = snmp(self.ip, pojed + ([f"{BR}.{n}.0" for n in (8, 10, 11, 17)] if self.cel.get("marka") == "Brother" else []),
                 [O_MATER, O_EKRAN])
        if not d:
            raise self.Blad("brak_polaczenia", self.ip)
        nazwa = _tekst(d.get(O_NAZWA)) or _tekst(d.get(O_SYS))
        marka = marka_z(nazwa + " " + _tekst(d.get(O_SYS)))
        if marka == "Brother" and self.cel.get("marka") != "Brother":
            self.cel["marka"] = marka
            return self._z_sieci()
        r = z_mib(d, marka, nazwa)
        if marka == "HP":
            self._hp = hp_operacje(self.ip)
            nowe = None if self._hp else z_cdm(self.ip, r)
            self._cdm = nowe is not None
            if self._cdm:
                self._hp = nowe
            elif self._hp and hp_wyrownanie(self.ip):
                self._hp["wyrownanie"] = "calibration"
            r["konserwacja"] = list(self._hp)
            if self._cdm:
                return r
            r["strony"] = hp_licznik(self.ip) or r["strony"]
        self._br = marka == "Brother" and brother_atrament(nazwa)
        if self._br:
            r["konserwacja"] = list(BR_PJL)
        return r

    def _z_usb(self):
        i = self.cel["id1284"]
        r = z_mib({}, self.cel["marka"], self.cel["nazwa"])
        if self.cel["marka"] == "Canon" and not i["polecenia"]:  # przy wyszukiwaniu port mógł być zajęty
            try:
                with self._port() as p:
                    n = usbwin.czytaj_id(p)
                i = self.cel["id1284"] = {**n, "model": n["model"] or i["model"], "serial": n["serial"] or i["serial"]}
            except (OSError, self.Blad) as e:
                log.info("brak identyfikatora 1284: %s", e)
        r["serial"] = i["serial"] or None
        r["strony"] = [{"n": "Języki drukarki", "v": i["polecenia"]}] if i["polecenia"] else []
        if self.cel["marka"] == "Canon" and "IVEC" in i["polecenia"].upper():
            self.canon = canon.model(i["model"], i["polecenia"])
            r["konserwacja"] = canon.operacje(self.canon)
            try:
                with self._usb() as t:
                    s = self._stan_canon(t)
            except Exception as e:  # bez stanu reszta danych dalej się przydaje
                log.info("brak stanu Canona: %s", e)
                s = None
            if s:
                r["gotowa"], r["blad"] = None if s["zajeta"] else not s["stoi"], s["blad"]
                r["stan"] = "pracuje" if s["zajeta"] else None
        return r

    @contextlib.contextmanager
    def _usb(self):
        from epson_usb.backends import open_transport
        t = open_transport(device=self.cel["id"], backend=usbwin.BACKEND, vendor_id=0x04A9)
        try:
            yield t
        finally:
            t.close()

    @staticmethod
    def _wyslij(t, dane):
        n = 0
        while n < len(dane):
            ile = t.write(dane[n:n + 512], 10000)
            if ile <= 0:
                raise OSError("zapis USB")
            n += ile

    def _stan_canon(self, t, limit=2.5):
        """Pyta drukarkę o stan. Pierwsza odpowiedź bywa zaległa, więc czekamy na drugą."""
        self._wyslij(t, canon.STAN)
        dane, koniec = b"", time.monotonic() + limit
        while time.monotonic() < koniec and dane.count(b"</cmd>") < 2:
            b = t.read(4096, 400)
            if not b and b"</cmd>" in dane:
                break
            dane += b
        return canon.stan(dane.decode("latin-1"))

    def _z_serwisu(self):
        with self._port() as p:
            try:
                s = canon.Serwis(p).czytaj()
            except OSError as e:
                raise self.Blad("brak_polaczenia", e)
        self.stan_serwisu = s
        r = z_mib({}, "Canon", f"Canon {s['model'] or '?'}")
        if s["procent"] is not None:
            r["liczniki"] = [{"nazwa": "D", "surowy": s["surowy"], "procent": s["procent"], "szacunek": False}]
        r["serial"], r["firmware"], r["zerowanie"] = s["serial"], s["firmware"], s["zerowanie"]
        r["strony"] = canon.raport(s["tekst"])
        return r

    def konserwuj(self, co, haslo=""):
        if co not in self.ops:
            raise self.Blad("brak_operacji")
        if self._hp:
            tresc = (f'<?xml version="1.0" encoding="UTF-8"?><ipdyn:InternalPrintDyn xmlns:ipdyn="{HP_NS}">'
                     f"<ipdyn:JobType>{self._hp[co]}</ipdyn:JobType></ipdyn:InternalPrintDyn>")
            try:
                if self._cdm and co == "wyrownanie":
                    cdm(self.ip, "/cdm/calibration/v1/calibration/penAlignSemiauto",
                        {"calibrationType": "penAlignSemiauto", "operationType": "calibration"}, haslo)
                elif self._cdm:
                    cdm(self.ip, "/cdm/report/v1/print", {"version": "1.0.0", "state": "processing", "reportId": self._hp[co]}, haslo)
                elif co == "wyrownanie":
                    _hp(self.ip, "/Calibration/Session", f'<?xml version="1.0" encoding="UTF-8"?><cal:CalibrationState xmlns:cal="{HP_CAL}">'
                        "Printing</cal:CalibrationState>", haslo, 20)
                else:
                    _hp(self.ip, "/DevMgmt/InternalPrintDyn.xml", tresc, haslo, 20)
            except urllib.error.HTTPError as e:
                raise self.Blad("haslo" if e.code in (401, 403) else "operacja", f"HTTP {e.code}")
            except OSError as e:
                raise self.Blad("brak_polaczenia", e)
            return {}
        if self._br:
            try:
                with socket.create_connection((self.ip, BR_PORT), timeout=8) as s:
                    s.sendall(f"\x1b%-12345X@PJL EXECUTE {BR_PJL[co]}\r\n\x1b%-12345X".encode())
            except OSError as e:
                raise self.Blad("brak_polaczenia", e)
            return {}
        dane = canon.zadanie(self.canon, co)
        try:
            with self._usb() as t:
                s = self._stan_canon(t)
                if s and (s["stoi"] or s["zajeta"]):
                    raise self.Blad("nie_gotowa", s["blad"] or "pracuje")
                self._wyslij(t, dane)
                time.sleep(self.CZEKAJ)
                s = self._stan_canon(t)
                if s and s["stoi"]:
                    raise self.Blad("operacja", s["blad"])
        except self.Blad:
            raise
        except Exception as e:
            raise self.Blad("brak_polaczenia", e)
        return {}

    # ── oprogramowanie drukarki ──
    def oprogramowanie(self, szukaj=False):
        """Sprawdza, czy producent ma nowszą wersję. Niczego nie wgrywa."""
        out = {"marka": self.marka, "obecna": self.firmware, "mozna": False, "nowa": "", "stan": "", "postep": ""}
        self._fw = None
        if self.cel["typ"] != "snmp" or self.marka not in ("HP", "Brother"):
            return out
        try:
            if self.marka == "HP":
                s = opr.cdm_stan(cdm, self.ip) if self._cdm else opr.hp_stan(_hp, self.ip)
                if s:
                    out.update(s, mozna=True)
                    self._fw = {"hp": True}
            else:
                d = opr.br_dane(snmp(self.ip, [], [opr.BR_OID]).values())
                if d["model"] and d["spec"] and d["czesci"]:
                    n = opr.br_pytaj(d)
                    out["obecna"] = ", ".join(f"{a} {b}" for a, b in d["czesci"])
                    if "adres" in n:
                        self._fw = {**n, "model": d["model"]}
                        out.update(mozna=True, nowa=f"{n['nr']} {n['nowa']}")
                    else:
                        out["stan"] = "aktualna" if n["znany"] else ""
        except (OSError, ValueError) as e:
            raise self.Blad("aktualizacja", e)
        return out

    def aktualizuj(self, akcja, haslo, folder, postep):
        """HP: „check” każe drukarce sprawdzić, „start” zainstalować. Brother: „start” pobiera i wysyła plik."""
        if not self._fw or akcja not in ("check", "start") or (akcja == "check" and "hp" not in self._fw):
            raise self.Blad("aktualizacja")
        try:
            if "hp" in self._fw:
                if self._cdm:
                    cdm(self.ip, "/cdm/firmwareUpdate/v2/updateCheck", {"state": {"check": "checking", "start": "downloading"}[akcja]}, haslo)
                else:
                    opr.hp_akcja(_hp, self.ip, akcja, haslo)
                return {}
            f, self._fw = self._fw, None
            b = (snmp(self.ip, [O_BLEDY]).get(O_BLEDY) or b"")
            zle = [BLEDY[i] for i in sorted(POWAZNE) if i < len(b) * 8 and b[i // 8] & (0x80 >> i % 8)]
            if zle:
                raise self.Blad("nie_gotowa", ", ".join(zle))
            nazwa = re.sub(r"[^A-Za-z0-9.-]+", "_", f"{f['model']}-{f['nr']}-{f['nowa']}") + ".djf"
            dane = opr.br_pobierz(f["adres"], folder / nazwa, postep)
            opr.br_wyslij(self.ip, dane, postep, BR_PORT)
            return {"plik": nazwa}
        except urllib.error.HTTPError as e:
            raise self.Blad("haslo" if e.code in (401, 403) else "aktualizacja", f"HTTP {e.code}")
        except (OSError, ValueError) as e:
            raise self.Blad("aktualizacja", e)

    def zeruj(self, folder):
        if self.cel["typ"] != "canonserwis":
            raise self.Blad("brak_zerowania")
        with self._port() as p:
            s = canon.Serwis(p)
            przed = s.czytaj()
            if not przed["zerowanie"]:
                raise self.Blad("brak_zerowania")
            plik = folder / f"Canon-{przed['model']}_{datetime.now():%Y-%m-%d_%H-%M-%S}.txt"
            plik.write_text(json.dumps(przed, ensure_ascii=False, indent=1), "utf-8")
            if not s.zeruj():
                raise self.Blad("operacja", "brak potwierdzenia 0D 00 00")
        return {"plik": plik.name, "przed": [], "po": [], "zmienione": 1}
