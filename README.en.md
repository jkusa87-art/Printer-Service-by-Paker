# Printer Service by Paker

Free service tool for printers: status, counters, maintenance and waste ink pad resets. Test version. Use it only on printers you own or with the owner's permission.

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
