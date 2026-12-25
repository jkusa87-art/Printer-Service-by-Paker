# Printer Service by Paker

Service tool for Epson printers: shows status, ink and waste ink counters, backs up the printer memory and resets the waste ink pad counter. Test version.

- USB cable (no driver change on Windows) or network,
- blocks writing when the chosen model does not match the printer,
- backs up memory before every write, verifies every cell and rolls back on failure,
- restores a backup only to the same printer (matching serial number),
- temporary unlock for models that do not expose their memory,
- built-in printer simulator, 14 languages, light and dark theme.

**A reset does not empty the pads.** Replace or clean them first, otherwise ink can leak out.

A model being listed does not mean it was tested on real hardware. The program contains no Epson files. See [NOTICE.md](NOTICE.md) for the open-source projects it is built on. Epson is a trademark of Seiko Epson Corporation; this program is not affiliated with it.

Feedback: pakersoft@gmail.com · [pakersoft.com](https://pakersoft.com/) · GNU AGPL v3 or later
