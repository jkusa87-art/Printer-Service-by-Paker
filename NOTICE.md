# Składniki obce

| Składnik | Autorzy | Licencja | Gdzie |
|---|---|---|---|
| [epson_print_conf](https://github.com/Ircama/epson_print_conf) (`3dadb97`) | Ircama i współautorzy | EUPL-1.2 | `desktop/silnik/epson_print_conf.py`, `epson_usb_bridge.py`, bez zmian |
| [reinkpy](https://codeberg.org/atufi/reinkpy) (kopia z [reinkpy-fix](https://github.com/LeFZdev/reinkpy-fix) `588e2fb`) | atufi, Daniel Gerber i współautorzy | AGPL-3.0-or-later | `desktop/silnik/epson.toml`, bez zmian |
| [epson-usb](https://github.com/onur-kesim/epson-l3251-usb-reset) | Onur Kesim, Ircama | MIT | biblioteka |
| padzero | autorzy padzero | AGPL-3.0 | dane modelu EP-M476T |
| epson-reset | nl.rlabs i współautorzy | AGPL-3.0 | zmierzone limity liczników |
| [Epson-Waste-Reset](https://github.com/RxNaison/Epson-Waste-Reset) | RxNaison i współautorzy | Apache-2.0 | lista modeli z krokiem kończącym zerowanie; `desktop/silnik/liczniki.json`: wzory i limity liczników, adresy dziennika błędów, statystyk i identyfikatora głowicy, poziomy czyszczenia; tryb JIG w `desktop/jig.py` i polecenie czyszczenia w `desktop/drukarka.py`, napisane na nowo w Pythonie (wybór z `database.json`, `bdc030c`) |
| [canon-universal-driver](https://github.com/danielmagne/canon-universal-driver) | noble6, danielmagne i współautorzy | GPL-3.0-or-later | `desktop/silnik/canon.json`, polecenia IVEC w `desktop/canon.py` (zmienione) |
| [canon-g1010-ivec](https://github.com/AdrianBonpin/canon-g1010-ivec) (`874dba5`) | Adrian Bonpin | MIT | dane serii G1010, płukanie, zerowanie poziomu tuszu i kody błędów w `desktop/canon.py` |
| [canon-megatank-reset](https://github.com/Jesssullivan/canon-megatank-reset), [canon-g6000-win](https://github.com/Frelsi778877/canon-g6000-win) | Jess Sullivan; Michael | zlib | protokół serwisowy w `desktop/canon.py` (zmieniony) |
| [Fixma Pixma](https://github.com/themichaeldaniels/fixma-pixma) | Fixma Pixma contributors | zlib | protokół serwisowy serii G7000 w `desktop/canon.py` |
| [brother](https://github.com/bieniu/brother) | Maciej Bieniek | Apache-2.0 | oznaczenia pól w `desktop/inne.py` |
| [hp-printer-maintenance](https://github.com/YannKr/hp-printer-maintenance) | autorzy hpmaint | MIT | polecenia HP w `desktop/inne.py` |
| [python-hp-printer](https://github.com/hudsonbrendon/python-hp-printer) | Hudson Brendon | MIT | polecenia nowszych HP (CDM) i aktualizacji w `desktop/inne.py`, `desktop/oprogramowanie.py` |
| [PrintBridge](https://github.com/JiriSobota/PrintBridge) | Jiří Sobota | MIT | zapytanie o oprogramowanie Brothera w `desktop/oprogramowanie.py` |
| pysnmp-sync-adapter, PyPrintLpr, epson_escp2 | Ircama | EUPL-1.2 | biblioteki |
| pysnmp, pyasn1 | LeXtudio, Ilya Etingof | BSD-2-Clause | biblioteki |
| [USBPcap](https://github.com/desowin/usbpcap) 1.5.4.0 | Tomasz Moń | GPL-2.0 (sterownik), BSD-2-Clause (USBPcapCMD) | osobny program: oryginalny, podpisany instalator `sterownik/USBPcapSetup-1.5.4.0.exe`, uruchamiany tylko na życzenie; kod źródłowy w `sterownik/USBPcap-1.5.4.0-zrodla.zip` |
| PyYAML | Kirill Simonov i współautorzy | MIT | biblioteka |
| Pillow | Jeffrey A. Clark i współautorzy | MIT-CMU | biblioteka |
| PyUSB | Wander Lairson Costa i współautorzy | BSD-3-Clause | biblioteka |
| pywebview | Roman Sirokov | BSD-3-Clause | biblioteka |

Całość programu jest na licencji AGPL-3.0-or-later. Pliki na EUPL-1.2 zachowują swoją licencję; EUPL-1.2 wymienia AGPL v3 wśród licencji zgodnych. Teksty licencji: `licencje/`.
