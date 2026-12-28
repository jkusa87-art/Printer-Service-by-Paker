<p align="center"><a href="https://github.com/jkusa87-art/Printer-Service-by-Paker/releases/latest"><img src="web/img/logo.png" width="120" alt="Serwis Drukarek by Paker"></a></p>

<p align="center"><b>🇵🇱 Polski</b> &nbsp;|&nbsp; <a href="README.en.md">🇬🇧 English</a></p>

<p align="center">
  <a href="https://github.com/jkusa87-art/Printer-Service-by-Paker/releases/latest"><img src="https://github.com/jkusa87-art/Printer-Service-by-Paker/blob/odznaki/wersja-pl.svg?raw=true" alt="Najnowsza wersja"></a>
  <a href="https://github.com/jkusa87-art/Printer-Service-by-Paker/releases"><img src="https://github.com/jkusa87-art/Printer-Service-by-Paker/blob/odznaki/pobrania-pl.svg?raw=true" alt="Liczba pobrań"></a>
  <a href="LICENSE.txt"><img src="https://img.shields.io/badge/licencja-AGPL%20v3-green?style=for-the-badge" alt="AGPL v3"></a>
  <img src="https://img.shields.io/badge/działa%20na-Windows-blue?style=for-the-badge" alt="Windows">
</p>

# Serwis Drukarek by Paker

Darmowy program serwisowy do drukarek: stan, liczniki, konserwacja i zerowanie licznika poduszek. Wersja testowa. Używaj go tylko na własnych drukarkach albo za zgodą właściciela.

## 📥 Pobierz

Zawsze najnowsza wersja.

| System | Plik |
|---|---|
| **Windows 10 i 11** | [`PrinterService-Windows.exe`](https://github.com/jkusa87-art/Printer-Service-by-Paker/releases/latest/download/PrinterService-Windows.exe) |

Windows może pokazać ostrzeżenie SmartScreen, bo pliki nie mają płatnego podpisu cyfrowego. Sumy kontrolne są w pliku `SHA256SUMS.txt` przy wydaniu.

## Co działa

| Marka | Co działa |
|---|---|
| Epson | odczyt, kopia pamięci, zerowanie licznika poduszek, test dysz, czyszczenie głowicy (USB i sieć) |
| Canon | odczyt przez sieć; stan i kody błędów, test dysz i czyszczenie przez USB (ponad 160 modeli); płukanie układu tuszu (serie G, GM i GX); zerowanie poziomu tuszu (G1010 i ta sama linia); zerowanie 5B00 serii G6000 i G7000 (oprogramowanie 1.050) w trybie serwisowym |
| HP | odczyt przez sieć, liczniki stron i zacięć, test dysz, czyszczenie |
| Brother | odczyt przez sieć: toner, bęben, pas, fuser, strony; test dysz i czyszczenie w atramentowych (DCP-T, DCP-J, MFC-J) przez sieć; instrukcja zerowania z panelu |
| inne | odczyt przez sieć: toner lub tusz, strony, numer seryjny, błędy |

Dla drukarek Epson:

- połączenie kablem USB (na Windows bez zmiany sterownika) albo przez sieć,
- rozpoznaje model, a zapis blokuje, gdy wybrany model nie pasuje do drukarki,
- pokazuje dziennik ostatnich błędów i statystyki, jeśli baza zna ich adresy,
- przed każdym zapisem robi kopię pamięci, po zapisie sprawdza każdą komórkę, a przy błędzie przywraca poprzednie wartości,
- przywraca kopię tylko do tej samej drukarki (zgodny numer seryjny),
- tymczasowe odblokowanie dla modeli, które nie udostępniają pamięci,
- śledzenie innego programu serwisowego (Windows, sterownik [USBPcap](https://desowin.org/usbpcap/)): klucze, zapisane komórki, polecenia Canona,
- symulator drukarki do wypróbowania programu,
- 14 języków, motyw jasny i ciemny.

**Zerowanie nie opróżnia poduszek.** Najpierw je wymień lub wyczyść, inaczej tusz może wylać się z drukarki.

## Diagnoza, sterowniki i oprogramowanie

- **Diagnoza usterek** (po polsku i angielsku): wady wydruku z rysunkami, zacięcia według miejsca, hałasy, łączność; przy każdym objawie przyczyny od najczęstszej,
- wyszukiwarka kodów błędów Epson, Canon, HP i Brother; kody z dziennika drukarki można kliknąć,
- odstęp śladów: wpisujesz odległość w milimetrach, program wskazuje wałek o takim obwodzie,
- drukarki i wersje sterowników w Windows, przejście na stronę producenta, czyszczenie zawieszonej kolejki,
- aktualizacja oprogramowania drukarek HP i Brother przez sieć; przy pozostałych markach program odsyła do producenta.

## Modele

Lista pochodzi z otwartych baz epson_print_conf i reinkpy. Zerowanie jest dostępne tylko tam, gdzie baza podaje klucze i komplet wartości. Dla modelu bez opisu (np. L383, L520) przycisk „Zbadaj nieznany model” sprawdza bez zapisywania, która znana rodzina kluczy pasuje do drukarki, a „Znajdź licznik” porównuje trzy odczyty pamięci między czyszczeniami głowicy i pokazuje komórki, które rosły. Obecność na liście nie oznacza, że model sprawdzono na żywej drukarce.

## Skąd jest kod

Program nie zawiera plików ani programów firmy Epson. Silnik i bazy pochodzą z projektów open source wymienionych w [NOTICE.md](NOTICE.md). Epson, Canon, HP, Brother i inne nazwy są znakami towarowymi swoich właścicieli; program nie jest z nimi powiązany.

## Uruchomienie z kodu

```
pip install -r requirements.txt
python desktop/main.py
```

Testy: `python -m pytest tests` oraz `python tests/okno.py`. Wydanie: podnieś numer w `desktop/wersja.py`, uzupełnij `RELEASE.md` i wypchnij gałąź `wydaj-v<numer>`.

Uwagi: pakersoft@gmail.com · [pakersoft.com](https://pakersoft.com/) · licencja GNU AGPL v3 lub nowsza
