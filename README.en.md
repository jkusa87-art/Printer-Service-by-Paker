<p align="center"><a href="https://github.com/jkusa87-art/Printer-Service-by-Paker/releases/latest"><img src="web/img/logo.png" width="120" alt="Printer Service by Paker"></a></p>

<p align="center"><a href="README.md">🇵🇱 Polski</a> &nbsp;|&nbsp; <b>🇬🇧 English</b></p>

<p align="center">
  <a href="https://github.com/jkusa87-art/Printer-Service-by-Paker/releases/latest"><img src="https://github.com/jkusa87-art/Printer-Service-by-Paker/blob/odznaki/wersja-en.svg?raw=true" alt="Latest version"></a>
  <a href="https://github.com/jkusa87-art/Printer-Service-by-Paker/releases"><img src="https://github.com/jkusa87-art/Printer-Service-by-Paker/blob/odznaki/pobrania-en.svg?raw=true" alt="Downloads"></a>
  <a href="LICENSE.txt"><img src="https://img.shields.io/badge/license-AGPL%20v3-green?style=for-the-badge" alt="AGPL v3"></a>
  <img src="https://img.shields.io/badge/platform-Windows-blue?style=for-the-badge" alt="Windows">
</p>

# Printer Service by Paker

Free service tool for printers: status, counters, maintenance and waste ink pad resets. Test version. Use it only on printers you own or with the owner's permission.

## 📥 Download

Always the latest version.

| System | File |
|---|---|
| **Windows 10 and 11** | [`PrinterService-Windows.exe`](https://github.com/jkusa87-art/Printer-Service-by-Paker/releases/latest/download/PrinterService-Windows.exe) |

Windows may show a SmartScreen warning because the files have no paid digital signature. Checksums are in `SHA256SUMS.txt` next to the release.

## What works

| Brand | What works |
|---|---|
| Epson | status, memory backup, waste ink counter reset, error log, nozzle check, head cleaning (USB and network) |
| Canon | status over network and USB, nozzle check, cleaning, ink flush; 5B00 reset for the G6000 and G7000 (firmware 1.050) series in service mode |
| HP | status over network, page and jam counters, nozzle check, cleaning |
| Brother | status over network, nozzle check and cleaning on inkjets |
| others | status over network: toner or ink, pages, serial number, errors |

- blocks writing when the chosen Epson model does not match the printer,
- backs up memory before every write, verifies every cell and rolls back on failure,
- restores a backup only to the same printer (matching serial number),
- troubleshooting guide with drawings, error code search and repeating-mark calculator,
- Windows driver versions, print queue cleanup, firmware updates for HP and Brother over the network,
- built-in printer simulator, control panel guides, 14 languages, light and dark theme.

**A reset does not empty the pads.** Replace or clean them first, otherwise ink can leak out.

A model being listed does not mean it was tested on real hardware. The program contains no manufacturer files. See [NOTICE.md](NOTICE.md) for the open-source projects it is built on. All brand names are trademarks of their owners; this program is not affiliated with them.

Feedback: pakersoft@gmail.com · [pakersoft.com](https://pakersoft.com/) · GNU AGPL v3 or later
