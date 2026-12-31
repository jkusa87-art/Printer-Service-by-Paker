; Instalator „Printer Service by Paker” – NSIS 3, kodowanie UTF-8
Unicode true
ManifestDPIAware true
!define APPNAME "Printer Service by Paker"
!define EXE "PakerPrinterService.exe"
!ifndef VERSION
  !define VERSION "0.17.3"
!endif
!ifndef SRCDIR
  !define SRCDIR "..\dist\PakerPrinterService"
!endif
!define UNINSTKEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\PakerPrinterService"

Name "${APPNAME}"
OutFile "PrinterService-Windows.exe"
InstallDir "$PROGRAMFILES64\Printer Service by Paker"
InstallDirRegKey HKLM "${UNINSTKEY}" "InstallLocation"
RequestExecutionLevel admin
SetCompressor /SOLID lzma
SetCompressorDictSize 64
BrandingText "${APPNAME} ${VERSION}"
VIProductVersion "${VERSION}.0"
VIAddVersionKey "ProductName" "${APPNAME}"
VIAddVersionKey "FileDescription" "Instalator ${APPNAME}"
VIAddVersionKey "FileVersion" "${VERSION}"
VIAddVersionKey "ProductVersion" "${VERSION}"
VIAddVersionKey "LegalCopyright" "Copyright © 2026 PakerSoft (pakersoft.com) – licencja AGPL v3"
VIAddVersionKey "CompanyName" "PakerSoft"

!include "MUI2.nsh"
!include "x64.nsh"
!include "FileFunc.nsh"
!include "LogicLib.nsh"
!include "nsDialogs.nsh"
!include "skroty.nsh"
!include "wznowienie.nsh"
!include "StrFunc.nsh"
${StrStr}
${UnStrStr}

!define MUI_ICON "program.ico"
!define MUI_UNICON "program.ico"
!define MUI_WELCOMEFINISHPAGE_BITMAP "welcome.bmp"
!define MUI_UNWELCOMEFINISHPAGE_BITMAP "welcome.bmp"
!define MUI_HEADERIMAGE
!define MUI_HEADERIMAGE_RIGHT
!define MUI_HEADERIMAGE_BITMAP "header.bmp"
!define MUI_ABORTWARNING
!define MUI_LANGDLL_REGISTRY_ROOT "HKLM"
!define MUI_LANGDLL_REGISTRY_KEY "Software\Paker\PrinterService"
!define MUI_LANGDLL_REGISTRY_VALUENAME "InstallerLanguage"

!define MUI_WELCOMEPAGE_TITLE "$(T_WELCOME)"
!define MUI_WELCOMEPAGE_TEXT "$(T_WELCOME_TEXT)"

!define MUI_PAGE_CUSTOMFUNCTION_SHOW WelcomeAnimShow
!define MUI_PAGE_CUSTOMFUNCTION_LEAVE WelcomeAnimLeave
!insertmacro MUI_PAGE_WELCOME
Page custom LangPageShow LangPageLeave

; ───── animowany ekran powitalny (4 klatki, kolejność tam i z powrotem) ─────
Var AnimIdx
Var AnimImg
Function WelcomeAnimShow
  InitPluginsDir
  File "/oname=$PLUGINSDIR\wa1.bmp" "welcome-1.bmp"
  File "/oname=$PLUGINSDIR\wa2.bmp" "welcome-2.bmp"
  File "/oname=$PLUGINSDIR\wa3.bmp" "welcome-3.bmp"
  File "/oname=$PLUGINSDIR\wa4.bmp" "welcome-4.bmp"
  StrCpy $AnimIdx 0
  StrCpy $AnimImg ""
  ${NSD_CreateTimer} WelcomeAnimTick 200
FunctionEnd
Function WelcomeAnimTick
  Push $0
  IntOp $AnimIdx $AnimIdx + 1
  ${If} $AnimIdx >= 6
    StrCpy $AnimIdx 0
  ${EndIf}
  ${If} $AnimIdx > 3
    IntOp $0 7 - $AnimIdx
  ${Else}
    IntOp $0 $AnimIdx + 1
  ${EndIf}
  ${If} $AnimImg != ""
    ${NSD_FreeImage} $AnimImg
  ${EndIf}
  ${NSD_SetStretchedImage} $mui.WelcomePage.Image "$PLUGINSDIR\wa$0.bmp" $AnimImg
  Pop $0
FunctionEnd
Function WelcomeAnimLeave
  ${NSD_KillTimer} WelcomeAnimTick
FunctionEnd

!insertmacro MUI_PAGE_LICENSE "license.txt"
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES

!define MUI_FINISHPAGE_TITLE "$(T_FINISH)"
!define MUI_FINISHPAGE_TEXT "$(T_FINISH_TEXT)"
!define MUI_FINISHPAGE_RUN ""
!define MUI_FINISHPAGE_RUN_TEXT "$(T_RUN)"
!define MUI_FINISHPAGE_RUN_FUNCTION RunAsUser
!define MUI_PAGE_CUSTOMFUNCTION_SHOW FinishImgShow
!insertmacro MUI_PAGE_FINISH

!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES

!insertmacro MUI_LANGUAGE "English"
!insertmacro MUI_LANGUAGE "Polish"
!insertmacro MUI_LANGUAGE "German"
!insertmacro MUI_LANGUAGE "French"
!insertmacro MUI_LANGUAGE "Spanish"
!insertmacro MUI_LANGUAGE "Italian"
!insertmacro MUI_LANGUAGE "PortugueseBR"
!insertmacro MUI_LANGUAGE "Dutch"
!insertmacro MUI_LANGUAGE "Czech"
!insertmacro MUI_LANGUAGE "Slovak"
!insertmacro MUI_LANGUAGE "Ukrainian"
!insertmacro MUI_LANGUAGE "Russian"
!insertmacro MUI_LANGUAGE "Turkish"
!insertmacro MUI_LANGUAGE "SimpChinese"
!define LP_FULL
!include "langpage.nsh"
!insertmacro MUI_RESERVEFILE_LANGDLL

LangString T_WELCOME ${LANG_POLISH} "Serwis Drukarek by Paker"
LangString T_WELCOME ${LANG_ENGLISH} "Printer Service by Paker"
LangString T_WELCOME_TEXT ${LANG_POLISH} "Liczniki i kopie pamięci drukarek Epson.$\r$\n$\r$\nZerowanie usuwa tylko blokadę. Pełne poduszki dalej są pełne i tusz może wylać się z drukarki."
LangString T_WELCOME_TEXT ${LANG_ENGLISH} "Counters and memory backups for Epson printers.$\r$\n$\r$\nA reset only removes the lock. Full pads stay full and ink can leak out of the printer."
LangString T_FINISH ${LANG_POLISH} "Gotowe"
LangString T_FINISH ${LANG_ENGLISH} "Done"
LangString T_FINISH_TEXT ${LANG_POLISH} "Serwis Drukarek by Paker$\r$\n$\r$\nZerowanie usuwa tylko blokadę. Pełne poduszki dalej są pełne i tusz może wylać się z drukarki."
LangString T_FINISH_TEXT ${LANG_ENGLISH} "Printer Service by Paker$\r$\n$\r$\nA reset only removes the lock. Full pads stay full and ink can leak out of the printer."
LangString T_RUN ${LANG_POLISH} "Uruchom Serwis Drukarek by Paker"
LangString T_RUN ${LANG_ENGLISH} "Run Printer Service by Paker"
LangString M_X64 ${LANG_POLISH} "Ten program wymaga 64-bitowego Windows 10 lub 11."
LangString M_X64 ${LANG_ENGLISH} "This program requires 64-bit Windows 10 or 11."
LangString M_SHORTCUT ${LANG_POLISH} "Liczniki i kopie pamięci drukarek Epson"
LangString M_SHORTCUT ${LANG_ENGLISH} "Counters and memory backups for Epson printers"
LangString T_WELCOME ${LANG_GERMAN} "Druckerservice by Paker"
LangString T_WELCOME_TEXT ${LANG_GERMAN} "Zähler und Speichersicherung für Epson-Drucker.$\r$\n$\r$\nDas Zurücksetzen entfernt nur die Sperre. Volle Kissen bleiben voll und Tinte kann auslaufen."
LangString T_FINISH ${LANG_GERMAN} "Fertig"
LangString T_FINISH_TEXT ${LANG_GERMAN} "Druckerservice by Paker$\r$\n$\r$\nDas Zurücksetzen entfernt nur die Sperre. Volle Kissen bleiben voll und Tinte kann auslaufen."
LangString T_RUN ${LANG_GERMAN} "Druckerservice by Paker starten"
LangString M_X64 ${LANG_GERMAN} "Dieses Programm benötigt Windows 10 oder 11 (64 Bit)."
LangString M_SHORTCUT ${LANG_GERMAN} "Zähler und Speichersicherung für Epson-Drucker"
LangString T_WELCOME ${LANG_FRENCH} "Service Imprimantes by Paker"
LangString T_WELCOME_TEXT ${LANG_FRENCH} "Compteurs et sauvegarde mémoire des imprimantes Epson.$\r$\n$\r$\nLa remise à zéro ne lève que le blocage. Des tampons pleins restent pleins et l’encre peut couler."
LangString T_FINISH ${LANG_FRENCH} "Terminé"
LangString T_FINISH_TEXT ${LANG_FRENCH} "Service Imprimantes by Paker$\r$\n$\r$\nLa remise à zéro ne lève que le blocage. Des tampons pleins restent pleins et l’encre peut couler."
LangString T_RUN ${LANG_FRENCH} "Lancer Service Imprimantes by Paker"
LangString M_X64 ${LANG_FRENCH} "Ce programme nécessite Windows 10 ou 11 en 64 bits."
LangString M_SHORTCUT ${LANG_FRENCH} "Compteurs et sauvegarde mémoire des imprimantes Epson"
LangString T_WELCOME ${LANG_SPANISH} "Servicio de Impresoras by Paker"
LangString T_WELCOME_TEXT ${LANG_SPANISH} "Contadores y copias de memoria de impresoras Epson.$\r$\n$\r$\nEsto solo quita el bloqueo. Las almohadillas llenas siguen llenas y la tinta puede derramarse."
LangString T_FINISH ${LANG_SPANISH} "Listo"
LangString T_FINISH_TEXT ${LANG_SPANISH} "Servicio de Impresoras by Paker$\r$\n$\r$\nEsto solo quita el bloqueo. Las almohadillas llenas siguen llenas y la tinta puede derramarse."
LangString T_RUN ${LANG_SPANISH} "Ejecutar Servicio de Impresoras by Paker"
LangString M_X64 ${LANG_SPANISH} "Este programa requiere Windows 10 u 11 de 64 bits."
LangString M_SHORTCUT ${LANG_SPANISH} "Contadores y copias de memoria de impresoras Epson"
LangString T_WELCOME ${LANG_ITALIAN} "Assistenza Stampanti by Paker"
LangString T_WELCOME_TEXT ${LANG_ITALIAN} "Contatori e copie della memoria per stampanti Epson.$\r$\n$\r$\nL’azzeramento toglie solo il blocco. I tamponi pieni restano pieni e l’inchiostro può fuoriuscire."
LangString T_FINISH ${LANG_ITALIAN} "Fine"
LangString T_FINISH_TEXT ${LANG_ITALIAN} "Assistenza Stampanti by Paker$\r$\n$\r$\nL’azzeramento toglie solo il blocco. I tamponi pieni restano pieni e l’inchiostro può fuoriuscire."
LangString T_RUN ${LANG_ITALIAN} "Avvia Assistenza Stampanti by Paker"
LangString M_X64 ${LANG_ITALIAN} "Questo programma richiede Windows 10 o 11 a 64 bit."
LangString M_SHORTCUT ${LANG_ITALIAN} "Contatori e copie della memoria per stampanti Epson"
LangString T_WELCOME ${LANG_PORTUGUESEBR} "Serviço de Impressoras by Paker"
LangString T_WELCOME_TEXT ${LANG_PORTUGUESEBR} "Contadores e cópias de memória de impressoras Epson.$\r$\n$\r$\nZerar apenas remove o bloqueio. Almofadas cheias continuam cheias e a tinta pode vazar."
LangString T_FINISH ${LANG_PORTUGUESEBR} "Concluído"
LangString T_FINISH_TEXT ${LANG_PORTUGUESEBR} "Serviço de Impressoras by Paker$\r$\n$\r$\nZerar apenas remove o bloqueio. Almofadas cheias continuam cheias e a tinta pode vazar."
LangString T_RUN ${LANG_PORTUGUESEBR} "Executar Serviço de Impressoras by Paker"
LangString M_X64 ${LANG_PORTUGUESEBR} "Este programa requer Windows 10 ou 11 de 64 bits."
LangString M_SHORTCUT ${LANG_PORTUGUESEBR} "Contadores e cópias de memória de impressoras Epson"
LangString T_WELCOME ${LANG_DUTCH} "Printerservice by Paker"
LangString T_WELCOME_TEXT ${LANG_DUTCH} "Tellers en geheugenkopieën voor Epson-printers.$\r$\n$\r$\nResetten heft alleen de blokkering op. Volle kussens blijven vol en er kan inkt uit de printer lekken."
LangString T_FINISH ${LANG_DUTCH} "Klaar"
LangString T_FINISH_TEXT ${LANG_DUTCH} "Printerservice by Paker$\r$\n$\r$\nResetten heft alleen de blokkering op. Volle kussens blijven vol en er kan inkt uit de printer lekken."
LangString T_RUN ${LANG_DUTCH} "Printerservice by Paker starten"
LangString M_X64 ${LANG_DUTCH} "Dit programma vereist 64-bits Windows 10 of 11."
LangString M_SHORTCUT ${LANG_DUTCH} "Tellers en geheugenkopieën voor Epson-printers"
LangString T_WELCOME ${LANG_CZECH} "Servis Tiskáren by Paker"
LangString T_WELCOME_TEXT ${LANG_CZECH} "Počítadla a zálohy paměti tiskáren Epson.$\r$\n$\r$\nVynulování jen odstraní blokaci. Plné podušky zůstanou plné a inkoust může vytéct."
LangString T_FINISH ${LANG_CZECH} "Hotovo"
LangString T_FINISH_TEXT ${LANG_CZECH} "Servis Tiskáren by Paker$\r$\n$\r$\nVynulování jen odstraní blokaci. Plné podušky zůstanou plné a inkoust může vytéct."
LangString T_RUN ${LANG_CZECH} "Spustit Servis Tiskáren by Paker"
LangString M_X64 ${LANG_CZECH} "Tento program vyžaduje 64bitový Windows 10 nebo 11."
LangString M_SHORTCUT ${LANG_CZECH} "Počítadla a zálohy paměti tiskáren Epson"
LangString T_WELCOME ${LANG_SLOVAK} "Servis Tlačiarní by Paker"
LangString T_WELCOME_TEXT ${LANG_SLOVAK} "Počítadlá a zálohy pamäte tlačiarní Epson.$\r$\n$\r$\nVynulovanie len odstráni blokovanie. Plné podušky zostanú plné a atrament môže vytiecť."
LangString T_FINISH ${LANG_SLOVAK} "Hotovo"
LangString T_FINISH_TEXT ${LANG_SLOVAK} "Servis Tlačiarní by Paker$\r$\n$\r$\nVynulovanie len odstráni blokovanie. Plné podušky zostanú plné a atrament môže vytiecť."
LangString T_RUN ${LANG_SLOVAK} "Spustiť Servis Tlačiarní by Paker"
LangString M_X64 ${LANG_SLOVAK} "Tento program vyžaduje 64-bitový Windows 10 alebo 11."
LangString M_SHORTCUT ${LANG_SLOVAK} "Počítadlá a zálohy pamäte tlačiarní Epson"
LangString T_WELCOME ${LANG_UKRAINIAN} "Сервіс Принтерів by Paker"
LangString T_WELCOME_TEXT ${LANG_UKRAINIAN} "Лічильники та копії пам’яті принтерів Epson.$\r$\n$\r$\nОбнулення лише знімає блокування. Повні подушки залишаються повними, і чорнило може витекти."
LangString T_FINISH ${LANG_UKRAINIAN} "Готово"
LangString T_FINISH_TEXT ${LANG_UKRAINIAN} "Сервіс Принтерів by Paker$\r$\n$\r$\nОбнулення лише знімає блокування. Повні подушки залишаються повними, і чорнило може витекти."
LangString T_RUN ${LANG_UKRAINIAN} "Запустити Сервіс Принтерів by Paker"
LangString M_X64 ${LANG_UKRAINIAN} "Для програми потрібна 64-бітна Windows 10 або 11."
LangString M_SHORTCUT ${LANG_UKRAINIAN} "Лічильники та копії пам’яті принтерів Epson"
LangString T_WELCOME ${LANG_RUSSIAN} "Сервис Принтеров by Paker"
LangString T_WELCOME_TEXT ${LANG_RUSSIAN} "Счётчики и копии памяти принтеров Epson.$\r$\n$\r$\nОбнуление только снимает блокировку. Полные подушки остаются полными, и чернила могут вытечь."
LangString T_FINISH ${LANG_RUSSIAN} "Готово"
LangString T_FINISH_TEXT ${LANG_RUSSIAN} "Сервис Принтеров by Paker$\r$\n$\r$\nОбнуление только снимает блокировку. Полные подушки остаются полными, и чернила могут вытечь."
LangString T_RUN ${LANG_RUSSIAN} "Запустить Сервис Принтеров by Paker"
LangString M_X64 ${LANG_RUSSIAN} "Для программы нужна 64-разрядная Windows 10 или 11."
LangString M_SHORTCUT ${LANG_RUSSIAN} "Счётчики и копии памяти принтеров Epson"
LangString T_WELCOME ${LANG_TURKISH} "Yazıcı Servisi by Paker"
LangString T_WELCOME_TEXT ${LANG_TURKISH} "Epson yazıcılar için sayaçlar ve bellek yedekleri.$\r$\n$\r$\nSıfırlama yalnızca kilidi kaldırır. Dolu pedler dolu kalır ve mürekkep sızabilir."
LangString T_FINISH ${LANG_TURKISH} "Bitti"
LangString T_FINISH_TEXT ${LANG_TURKISH} "Yazıcı Servisi by Paker$\r$\n$\r$\nSıfırlama yalnızca kilidi kaldırır. Dolu pedler dolu kalır ve mürekkep sızabilir."
LangString T_RUN ${LANG_TURKISH} "Yazıcı Servisi by Paker uygulamasını çalıştır"
LangString M_X64 ${LANG_TURKISH} "Bu program 64 bit Windows 10 veya 11 gerektirir."
LangString M_SHORTCUT ${LANG_TURKISH} "Epson yazıcılar için sayaçlar ve bellek yedekleri"
LangString T_WELCOME ${LANG_SIMPCHINESE} "打印机维修 by Paker"
LangString T_WELCOME_TEXT ${LANG_SIMPCHINESE} "Epson 打印机计数器与内存备份.$\r$\n$\r$\n清零只会解除锁定。 已满的废墨垫仍然是满的，墨水可能会漏出。"
LangString T_FINISH ${LANG_SIMPCHINESE} "完成"
LangString T_FINISH_TEXT ${LANG_SIMPCHINESE} "打印机维修 by Paker$\r$\n$\r$\n清零只会解除锁定。 已满的废墨垫仍然是满的，墨水可能会漏出。"
LangString T_RUN ${LANG_SIMPCHINESE} "运行 打印机维修 by Paker"
LangString M_X64 ${LANG_SIMPCHINESE} "本程序需要 64 位 Windows 10 或 11。"
LangString M_SHORTCUT ${LANG_SIMPCHINESE} "Epson 打印机计数器与内存备份"

; Uruchomienie programu na koncie użytkownika (bez uprawnień administratora) – przez Eksploratora.
LangString M_WEBVIEW ${LANG_POLISH} "Instalowanie składnika Microsoft Edge WebView2 (może potrwać kilka minut)…"
LangString M_WEBVIEW ${LANG_ENGLISH} "Installing the Microsoft Edge WebView2 component (this may take a few minutes)…"
LangString M_WEBVIEW ${LANG_GERMAN} "Microsoft Edge WebView2 wird installiert (kann einige Minuten dauern)…"
LangString M_WEBVIEW ${LANG_FRENCH} "Installation du composant Microsoft Edge WebView2 (quelques minutes)…"
LangString M_WEBVIEW ${LANG_SPANISH} "Instalando el componente Microsoft Edge WebView2 (puede tardar unos minutos)…"
LangString M_WEBVIEW ${LANG_ITALIAN} "Installazione del componente Microsoft Edge WebView2 (può richiedere alcuni minuti)…"
LangString M_WEBVIEW ${LANG_PORTUGUESEBR} "Instalando o componente Microsoft Edge WebView2 (pode levar alguns minutos)…"
LangString M_WEBVIEW ${LANG_DUTCH} "Microsoft Edge WebView2 wordt geïnstalleerd (dit kan enkele minuten duren)…"
LangString M_WEBVIEW ${LANG_CZECH} "Instaluje se součást Microsoft Edge WebView2 (může trvat několik minut)…"
LangString M_WEBVIEW ${LANG_SLOVAK} "Inštaluje sa súčasť Microsoft Edge WebView2 (môže trvať niekoľko minút)…"
LangString M_WEBVIEW ${LANG_UKRAINIAN} "Встановлення компонента Microsoft Edge WebView2 (може тривати кілька хвилин)…"
LangString M_WEBVIEW ${LANG_RUSSIAN} "Установка компонента Microsoft Edge WebView2 (может занять несколько минут)…"
LangString M_WEBVIEW ${LANG_TURKISH} "Microsoft Edge WebView2 bileşeni kuruluyor (birkaç dakika sürebilir)…"
LangString M_WEBVIEW ${LANG_SIMPCHINESE} "正在安装 Microsoft Edge WebView2 组件(可能需要几分钟)…"

; ───── składnik WebView2 (okno programu) ─────
; Windows 11 ma go zawsze, Windows 10 nie zawsze. $0 = "1", gdy jest wpis i prawdziwe pliki
; (sam wpis zostaje po programach „odchudzających” Windows, a instalator Microsoftu uznaje wtedy, że nie ma nic do zrobienia).
!define WV2KEY "SOFTWARE\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}"
Function WebViewCheck
  Push $1
  Push $2
  StrCpy $0 ""
  SetRegView 32
  ReadRegStr $1 HKLM "${WV2KEY}" "pv"
  ReadRegStr $2 HKLM "${WV2KEY}" "location"
  ${If} $1 != ""
  ${AndIf} $1 != "0.0.0.0"
    ${If} $2 == ""
      StrCpy $2 "$PROGRAMFILES32\Microsoft\EdgeWebView\Application"
    ${EndIf}
    ${If} ${FileExists} "$2\$1\msedgewebview2.exe"
      StrCpy $0 "1"
    ${Else}
      DeleteRegValue HKLM "${WV2KEY}" "pv"
    ${EndIf}
  ${EndIf}
  SetRegView 64
  Pop $2
  Pop $1
FunctionEnd

Function WebViewInstall
  Call WebViewCheck
  ${If} $0 != "1"
    DetailPrint "$(M_WEBVIEW)"
    InitPluginsDir
    File "/oname=$PLUGINSDIR\MicrosoftEdgeWebview2Setup.exe" "MicrosoftEdgeWebview2Setup.exe"
    ; bez internetu się nie uda – wtedy program sam zaproponuje instalację przy pierwszym uruchomieniu
    ClearErrors
    ExecWait '"$PLUGINSDIR\MicrosoftEdgeWebview2Setup.exe" /silent /install' $0
    DetailPrint "WebView2: $0"
    ClearErrors
  ${EndIf}
FunctionEnd

Function RunAsUser
  Exec '"$WINDIR\explorer.exe" "$INSTDIR\${EXE}"'
FunctionEnd

; ekran końcowy: obraz skalowany do panelu (domyślnie MUI rozciąga go z niskiej rozdzielczości i jest rozmyty)
Var FinImg
Function FinishImgShow
  InitPluginsDir
  File "/oname=$PLUGINSDIR\fin.bmp" "welcome.bmp"
  ${NSD_SetStretchedImage} $mui.FinishPage.Image "$PLUGINSDIR\fin.bmp" $FinImg
FunctionEnd

Section "Program" SecMain
  SectionIn RO
  SetShellVarContext all
  !insertmacro PakerZapiszPrace "PakerPrinterService"
  ; Aktualizator zamyka okno po starcie instalatora. Czekaj maksymalnie 15 s, nigdy nie zabijaj procesu.
  StrCpy $3 0
  wait_app:
  nsExec::ExecToStack '"$SYSDIR\tasklist.exe" /FI "IMAGENAME eq ${EXE}" /FO CSV /NH'
  Pop $0
  Pop $1
  ${StrStr} $2 $1 "${EXE}"
  ${If} $0 != "0"
  ${OrIf} $2 != ""
    IntOp $3 $3 + 1
    ${If} $3 < 15
      Sleep 1000
      Goto wait_app
    ${EndIf}
    IfSilent +2
    MessageBox MB_ICONSTOP "Close Printer Service / Zamknij Printer Service."
    SetErrorLevel 2
    Quit
  ${EndIf}
  ; folder instalacji zawsze kończy się na „Printer Service by Paker” – odinstalowanie nie usunie cudzych plików
  ${GetFileName} "$INSTDIR" $0
  ${If} $0 != "Printer Service by Paker"
    StrCpy $INSTDIR "$INSTDIR\Printer Service by Paker"
  ${EndIf}
  SetOutPath "$INSTDIR"
  File /r /x "*.pdb" "${SRCDIR}\*.*"
  File "license.txt"
  File /r "..\licencje"
  File "..\THIRD-PARTY-NOTICES.txt"
  WriteUninstaller "$INSTDIR\Odinstaluj.exe"

  WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\App Paths\${EXE}" "" "$INSTDIR\${EXE}"
  CreateShortCut "$SMPROGRAMS\Printer Service by Paker.lnk" "$INSTDIR\${EXE}" "" "$INSTDIR\${EXE}" 0 SW_SHOWNORMAL "" "$(M_SHORTCUT)"

  WriteRegStr HKLM "${UNINSTKEY}" "DisplayName" "${APPNAME}"
  WriteRegStr HKLM "${UNINSTKEY}" "DisplayIcon" "$INSTDIR\${EXE},0"
  WriteRegStr HKLM "${UNINSTKEY}" "DisplayVersion" "${VERSION}"
  WriteRegStr HKLM "${UNINSTKEY}" "Publisher" "pakersoft.com"
  WriteRegStr HKLM "${UNINSTKEY}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKLM "${UNINSTKEY}" "UninstallString" '"$INSTDIR\Odinstaluj.exe"'
  WriteRegStr HKLM "${UNINSTKEY}" "QuietUninstallString" '"$INSTDIR\Odinstaluj.exe" /S'
  WriteRegDWORD HKLM "${UNINSTKEY}" "NoModify" 1
  WriteRegDWORD HKLM "${UNINSTKEY}" "NoRepair" 1
  ${GetSize} "$INSTDIR" "/S=0K" $0 $1 $2
  WriteRegDWORD HKLM "${UNINSTKEY}" "EstimatedSize" "$0"

  System::Call 'shell32::SHChangeNotify(i 0x08000000, i 0, p 0, p 0)'

  Call WebViewInstall
SectionEnd

; po cichej aktualizacji z programu (/S /RUN) – uruchom nową wersję na koncie użytkownika
Function .onInstSuccess
  ${GetParameters} $R0
  ClearErrors
  ${GetOptions} $R0 "/RUN" $R1
  ${IfNot} ${Errors}
    Exec '"$WINDIR\explorer.exe" "$INSTDIR\${EXE}"'
  ${EndIf}
FunctionEnd

Function .onInit
  Call LangParse
  ${IfNot} ${RunningX64}
    MessageBox MB_ICONSTOP "$(M_X64)"
    Abort
  ${EndIf}
  SetRegView 64
FunctionEnd

Function un.onInit
  !insertmacro MUI_UNGETLANGUAGE
  SetRegView 64
FunctionEnd

Section "Uninstall"
  SetShellVarContext all
  nsExec::ExecToStack '"$SYSDIR\tasklist.exe" /FI "IMAGENAME eq ${EXE}" /FO CSV /NH'
  Pop $0
  Pop $1
  ${UnStrStr} $2 $1 "${EXE}"
  ${If} $0 != "0"
  ${OrIf} $2 != ""
    IfSilent +2
    MessageBox MB_ICONSTOP "Close Printer Service / Zamknij Printer Service."
    SetErrorLevel 2
    Quit
  ${EndIf}
  DeleteRegKey HKLM "Software\Microsoft\Windows\CurrentVersion\App Paths\${EXE}"
  DeleteRegKey HKLM "Software\Paker\PrinterService"
  !insertmacro PakerUsunSkroty "$INSTDIR\${EXE}" all
  Delete "$SMPROGRAMS\Printer Service by Paker.lnk"
  !include "uninstall-files.nsh"
  Delete "$INSTDIR\license.txt"
  Delete "$INSTDIR\licencje\*.txt"
  RMDir "$INSTDIR\licencje"
  Delete "$INSTDIR\THIRD-PARTY-NOTICES.txt"
  Delete "$INSTDIR\Odinstaluj.exe"
  RMDir "$INSTDIR"
  DeleteRegKey HKLM "${UNINSTKEY}"
  System::Call 'shell32::SHChangeNotify(i 0x08000000, i 0, p 0, p 0)'
SectionEnd
