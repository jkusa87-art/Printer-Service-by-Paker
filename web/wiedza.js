/* Baza wiedzy: usterki, kody błędów i odstępy śladów. Teksty: [polski, angielski].
   Usterka: g – grupa, r – rysunek, t – objaw, p – kolejne przyczyny i rady (od najczęstszej). */
(function () {
  'use strict';
  window.PakerUsterki = [
    { g: 'laser', r: 'pion', t: ['Czarne pionowe linie przez całą kartkę', 'Black vertical lines down the whole page'], p: [
      ['Brudny drut lub rolka ładująca. W Brotherze przesuń kilka razy zielony suwak na bębnie i wróć na miejsce ze strzałką.', 'Dirty corona wire or charge roller. On Brother slide the green tab on the drum a few times and return it to the arrow.'],
      ['Porysowany bęben: rysa jest widoczna i zawsze w tym samym miejscu. Wymień bęben.', 'Scratched drum: the scratch is visible and always in the same place. Replace the drum.'],
      ['Zużyte ostrze czyszczące albo pełny pojemnik zużytego tonera. Wymień kasetę lub bęben.', 'Worn cleaning blade or full waste toner bin. Replace the cartridge or drum.'],
      ['Otwórz drukarkę w połowie druku. Jeśli na papierze przed utrwalaniem linii nie ma, winne jest utrwalanie.', 'Open the printer halfway through a page. If the paper has no lines before the fuser, the fuser is to blame.']] },
    { g: 'laser', r: 'bialepion', t: ['Białe pionowe pasy lub blady pas', 'White vertical stripes or a faded band'], p: [
      ['Kończy się toner. Wyjmij kasetę i kołysz nią na boki; jeśli pas znika na chwilę, wymień ją.', 'Toner is running out. Take the cartridge out and rock it; if the band goes away for a while, replace it.'],
      ['Zabrudzona szybka lasera. Wyłącz drukarkę i przetrzyj szybkę suchą, niestrzępiącą się ściereczką.', 'Dirty laser window. Turn the printer off and wipe the window with a dry lint-free cloth.'],
      ['Coś zablokowało listwę dozującą w kasecie. Wymień kasetę.', 'Something blocks the doctor blade in the cartridge. Replace the cartridge.']] },
    { g: 'laser', r: 'powtorka', t: ['Plama lub kreska powtarza się co stały odstęp', 'A spot or mark repeats at a fixed distance'], p: [
      ['Zmierz odstęp między śladami i wpisz go w polu „Odstęp śladów”. Program wskaże wałek o takim obwodzie.', 'Measure the gap between marks and type it into “Mark spacing”. The program shows the roller with that circumference.'],
      ['Najpierw oczyść wskazaną część. Jeśli ma rysę lub wgniecenie, wymień ją.', 'Clean that part first. If it is scratched or dented, replace it.']] },
    { g: 'laser', r: 'tlo', t: ['Szare tło na całej kartce', 'Grey background over the whole page'], p: [
      ['Zużyty bęben lub kaseta. Sprawdź liczniki i załóż inną kasetę na próbę.', 'Worn drum or cartridge. Check the counters and try another cartridge.'],
      ['Zły lub zmieszany toner po regeneracji. Oczyść kasetę i użyj jednego rodzaju tonera.', 'Wrong or mixed toner after a refill. Clean the cartridge and use one type of toner.'],
      ['Wilgotny papier albo za duża gęstość druku w ustawieniach.', 'Damp paper or print density set too high.'],
      ['Brudne styki ładowania między kasetą a drukarką.', 'Dirty charging contacts between the cartridge and the printer.']] },
    { g: 'laser', r: 'blady', t: ['Cały wydruk jest blady', 'The whole print is faint'], p: [
      ['Mało tonera albo włączony tryb oszczędny.', 'Low toner or toner save mode is on.'],
      ['Brudna szybka lasera.', 'Dirty laser window.'],
      ['Zużyta rolka transferowa: obraz na bębnie jest ciemny, a na papierze blady. Wymień rolkę. Nie dotykaj jej palcami.', 'Worn transfer roller: the image on the drum is dark but faint on paper. Replace the roller. Do not touch it with your fingers.']] },
    { g: 'laser', r: 'czarna', t: ['Cała kartka czarna', 'The whole page is black'], p: [
      ['Bęben nie jest ładowany: źle włożona kaseta albo brudne styki. Wyjmij, oczyść styki i włóż do oporu.', 'The drum is not charged: cartridge not seated or dirty contacts. Take it out, clean the contacts and push it fully in.'],
      ['Uszkodzona rolka ładująca. Wymień kasetę lub bęben.', 'Faulty charge roller. Replace the cartridge or drum.'],
      ['Jeśli nowa kaseta nie pomaga: zasilacz wysokiego napięcia lub laser.', 'If a new cartridge does not help: high-voltage supply or laser unit.']] },
    { g: 'laser', r: 'pusta', t: ['Pusta, biała kartka', 'Blank white page'], p: [
      ['Nie zdjęto taśmy zabezpieczającej z nowej kasety.', 'The sealing tape is still on the new cartridge.'],
      ['Wydrukuj raport z panelu. Jeśli jest dobry, winny jest sterownik lub plik.', 'Print a report from the panel. If it is fine, the driver or file is to blame.'],
      ['Zatrzymaj druk w połowie. Obraz jest na bębnie: rolka transferowa lub jej styk. Bębna nie zadrukowano: laser lub kaseta.', 'Stop halfway. Image on the drum: transfer roller or its contact. No image on the drum: laser or cartridge.']] },
    { g: 'laser', r: 'scieranie', t: ['Toner się ściera lub odpada', 'Toner rubs off or flakes'], p: [
      ['Ustawiono złą grubość papieru. Dla grubego papieru i kopert wybierz właściwy rodzaj.', 'Wrong paper weight. Choose the right type for thick paper and envelopes.'],
      ['Zespół utrwalania grzeje za słabo: zużyta folia, grzałka lub termistor. Gdy ściera się tylko środek, zwykle winna jest folia.', 'The fuser is too cool: worn film, heater or thermistor. If only the middle rubs off, the film is usually to blame.'],
      ['Toner nie pasuje do tej drukarki.', 'The toner does not suit this printer.'],
      ['Utrwalanie jest gorące i pod napięciem. Przed naprawą odłącz prąd i odczekaj 40 minut.', 'The fuser is hot and live. Unplug the printer and wait 40 minutes before any repair.']] },
    { g: 'laser', r: 'duch', t: ['Blade powtórzenie tekstu niżej (duch)', 'Faint copy of the text lower down (ghosting)'], p: [
      ['Odstęp jak obwód bębna: zużyty bęben lub ostrze czyszczące.', 'Gap equal to the drum circumference: worn drum or cleaning blade.'],
      ['Odstęp jak obwód wałka utrwalania: brudna lub zużyta folia. Przepuść kilka czystych kartek albo stronę czyszczącą.', 'Gap equal to the fuser roller: dirty or worn film. Run a few blank sheets or a cleaning page.'],
      ['Wilgotny lub za gruby papier.', 'Damp or too thick paper.']] },
    { g: 'laser', r: 'tyl', t: ['Brudny tył kartki', 'Dirty back of the page'], p: [
      ['Toner na rolce transferowej, często po zacięciu. Wydrukuj kilka pustych stron.', 'Toner on the transfer roller, often after a jam. Print a few blank pages.'],
      ['Brudny wałek dociskowy w utrwalaniu. Użyj funkcji czyszczenia utrwalania.', 'Dirty pressure roller in the fuser. Use the fuser cleaning function.'],
      ['Kaseta sypie tonerem. Wymień ją i odkurz wnętrze odkurzaczem do tonera.', 'The cartridge leaks toner. Replace it and clean inside with a toner vacuum.']] },
    { g: 'laser', r: 'kolory', t: ['Kolory przesunięte względem siebie', 'Colours are misaligned'], p: [
      ['Uruchom kalibrację lub rejestrację kolorów z menu drukarki.', 'Run colour calibration or registration from the printer menu.'],
      ['Brudny czujnik kalibracji albo zużyty pas transferu.', 'Dirty calibration sensor or worn transfer belt.']] },
    { g: 'laser', r: 'bok', t: ['Jedna strona kartki jest bledsza', 'One side of the page is lighter'], p: [
      ['Toner zebrał się po jednej stronie. Wyjmij kasetę, pokołysz nią i postaw drukarkę równo.', 'Toner has gathered on one side. Rock the cartridge and place the printer level.'],
      ['Brudna szybka lasera z jednej strony albo słaby docisk rolki transferowej.', 'Laser window dirty on one side or weak transfer roller pressure.']] },
    { g: 'laser', r: 'poziom', t: ['Czarne poziome pasy', 'Black horizontal bands'], p: [
      ['Słaby styk rolki ładującej. Oczyść styki kasety i drukarki.', 'Poor charge roller contact. Clean the cartridge and printer contacts.'],
      ['Uszkodzony bęben lub zęby napędu, jeśli odstęp jest stały.', 'Damaged drum or drive gear teeth if the spacing is constant.']] },

    { g: 'tusz', r: 'przerwy', t: ['Cienkie poziome białe linie', 'Thin horizontal white lines'], p: [
      ['Zatkane dysze. Zrób test dysz, potem jedno czyszczenie i znowu test. Po trzech próbach bez poprawy odczekaj 12 godzin.', 'Clogged nozzles. Run a nozzle check, one cleaning and another check. After three tries without progress wait 12 hours.'],
      ['Przerwy są za każdym razem w innym miejscu: brakuje tuszu lub jest powietrze. Sprawdź poziom i wężyki.', 'Gaps move each time: ink starvation or air. Check the level and tubes.'],
      ['Przerwy są zawsze w tym samym miejscu: zaschnięty tusz. Pomaga mocne czyszczenie, a potem mycie głowicy.', 'Gaps stay in the same place: dried ink. Try power cleaning, then washing the head.'],
      ['Nie rób wielu czyszczeń po kolei: zużywają tusz i napełniają poduszki.', 'Do not run many cleanings in a row: they use ink and fill the pads.']] },
    { g: 'tusz', r: 'brakkoloru', t: ['Brakuje całego koloru', 'A whole colour is missing'], p: [
      ['Pusty wkład, zamknięty zawór transportowy albo niezdjęta folia.', 'Empty cartridge, closed transport valve or film not removed.'],
      ['Powietrze w wężyku. Zrób płukanie układu tuszu, gdy zbiorniki są pełne.', 'Air in the tube. Run an ink flush with full tanks.'],
      ['Stacja czyszcząca nie zasysa: brudna uszczelka albo odpięty wężyk pompy. Nalej kroplę płynu na gąbkę i zrób czyszczenie; płyn powinien zniknąć.', 'The capping station does not suck: dirty seal or loose pump tube. Put a drop of fluid on the pad and run a cleaning; it should disappear.'],
      ['Jeden kolor nie wraca mimo sprawnej pompy: uszkodzona głowica lub jej elektronika.', 'One colour never returns although the pump works: faulty head or its electronics.']] },
    { g: 'tusz', r: 'zanik', t: ['Kolor dobry na początku, potem znika', 'Colour is fine at first, then fades'], p: [
      ['Tusz nie nadąża: zatkany odpowietrznik zbiornika lub zagięty wężyk.', 'Ink cannot keep up: blocked tank vent or bent tube.'],
      ['Zużyty tłumik (damper) z filtrem nad głowicą. Wymień go.', 'Worn damper with filter above the head. Replace it.'],
      ['Za niski poziom tuszu w zbiorniku.', 'Ink level in the tank is too low.']] },
    { g: 'tusz', r: 'smugi', t: ['Głowica brudzi kartkę, smugi na krawędziach', 'The head smears the page, dirty edges'], p: [
      ['Pofalowany lub za gruby papier. Wyprostuj go i ustaw właściwy rodzaj.', 'Curled or too thick paper. Flatten it and set the right type.'],
      ['Włącz „gruby papier” lub „zapobiegaj ścieraniu” w sterowniku.', 'Turn on “thick paper” or “prevent abrasion” in the driver.'],
      ['Kłaczki i tusz pod głowicą. Oczyść jej brzegi i uszczelkę stacji patyczkiem bez włókien.', 'Fibres and ink under the head. Clean its edges and the cap seal with a lint-free swab.'],
      ['Zrób czyszczenie płyty dolnej (Canon) albo wytrzyj prowadnicę papieru.', 'Run bottom plate cleaning (Canon) or wipe the paper guide.']] },
    { g: 'tusz', r: 'schodki', t: ['Pionowe linie poszarpane, tekst podwójny', 'Jagged vertical lines, doubled text'], p: [
      ['Wyrównaj głowicę z menu lub sterownika.', 'Align the head from the menu or driver.'],
      ['Brudna przezroczysta taśma enkodera za karetką. Przetrzyj ją delikatnie wilgotną ściereczką.', 'Dirty clear encoder strip behind the carriage. Wipe it gently with a damp cloth.'],
      ['Wyłącz druk dwukierunkowy na próbę. Jeśli pomoże, winne jest wyrównanie lub luz karetki.', 'Turn off bidirectional printing as a test. If it helps, alignment or carriage play is to blame.']] },
    { g: 'tusz', r: 'pasy', t: ['Poziome pasy co ok. 1–3 cm', 'Horizontal banding every 1–3 cm'], p: [
      ['Papier przesuwa się nierówno. Wyczyść rolki podające i wybierz właściwy rodzaj papieru.', 'Uneven paper feed. Clean the feed rollers and choose the right paper type.'],
      ['Brudna tarcza enkodera z boku wałka. Oczyść ją.', 'Dirty encoder wheel at the side of the roller. Clean it.'],
      ['Wybierz wyższą jakość druku.', 'Choose a higher print quality.']] },
    { g: 'tusz', r: 'pusta', t: ['Pusta kartka, a drukarka pracuje', 'Blank page although the printer runs'], p: [
      ['Zrób test dysz. Pusty test: brak tuszu na głowicy, zaschnięta głowica albo stacja czyszcząca.', 'Run a nozzle check. Blank check: no ink at the head, dried head or capping station.'],
      ['Dobry test: puste strony w pliku, zły rozmiar papieru lub sterownik.', 'Good check: blank pages in the file, wrong paper size or driver.'],
      ['Po zalaniu elektroniki głowicy tuszem nie włączaj drukarki. Osusz złącza, bo zwarcie uszkodzi płytę.', 'If ink got on the head electronics, do not turn it on. Dry the connectors, as a short can damage the board.']] },
    { g: 'tusz', r: 'krople', t: ['Kapiący tusz, duże plamy', 'Dripping ink, large blots'], p: [
      ['Nieszczelność nad głowicą: tłumik, uszczelka lub wkład.', 'Air leak above the head: damper, seal or cartridge.'],
      ['Zbiornik stoi za wysoko albo odpowietrznik jest otwarty na oścież (układy dorabiane).', 'The tank is too high or its vent is wide open (add-on ink systems).'],
      ['Kolory mieszają się na głowicy: brudna uszczelka stacji. Oczyść ją.', 'Colours mix on the head: dirty cap seal. Clean it.']] },
    { g: 'tusz', r: 'kolory2', t: ['Złe kolory mimo dobrego testu dysz', 'Wrong colours with a good nozzle check'], p: [
      ['Zły rodzaj papieru lub profil koloru. Wróć do ustawień domyślnych.', 'Wrong paper type or colour profile. Restore defaults.'],
      ['Wlano tusz do złego zbiornika lub tusz nie pasuje.', 'Ink poured into the wrong tank, or unsuitable ink.'],
      ['Wyłącz oszczędzanie i tryb szary.', 'Turn off economy and greyscale mode.']] },
    { g: 'tusz', r: 'krople', t: ['Tusz wycieka spod drukarki', 'Ink leaks from under the printer'], p: [
      ['Poduszki są pełne. Odłącz prąd i wymień je. Samo zerowanie licznika tego nie naprawi.', 'The pads are full. Unplug the printer and replace them. Resetting the counter does not fix this.'],
      ['Spadł wężyk odpływowy pompy.', 'The pump drain tube has come off.'],
      ['Drukarkę przewrócono lub przewieziono z otwartym zaworem.', 'The printer was tipped or moved with the valve open.']] },

    { g: 'papier', r: 'z1', t: ['Nie pobiera papieru', 'Does not pick up paper'], p: [
      ['Śliskie rolki. Przetrzyj je wilgotną ściereczką i obróć o pół obrotu. Zużyte wymień razem z płytką separatora.', 'Slippery rollers. Wipe them with a damp cloth and turn half a turn. Replace worn ones with the separation pad.'],
      ['Za mało lub za dużo papieru, prowadnice za ciasne.', 'Too little or too much paper, guides too tight.'],
      ['Słychać kliknięcie, ale rolka się nie kręci: cewka lub sprzęgło rolki.', 'You hear a click but the roller does not turn: solenoid or clutch.']] },
    { g: 'papier', r: 'z1', t: ['Pobiera kilka kartek naraz', 'Feeds several sheets at once'], p: [
      ['Przewietrz papier i nie dokładaj świeżego na stary.', 'Fan the paper and do not top up an old stack.'],
      ['Zużyta płytka separatora.', 'Worn separation pad.'], ['Papier wilgotny lub naelektryzowany.', 'Damp or static paper.']] },
    { g: 'papier', r: 'z1', t: ['Zacięcie przy podajniku (początek kartki)', 'Jam at the tray (start of the page)'], p: [
      ['Zużyta rolka podająca: kartka rusza za późno.', 'Worn pickup roller: the sheet starts too late.'],
      ['Skrawek papieru lub obcy przedmiot w wejściu. Zajrzyj z latarką.', 'Scrap of paper or a foreign object at the entry. Look with a torch.'],
      ['Kaseta z papierem niedomknięta albo zły rozmiar w ustawieniach.', 'Tray not fully closed or wrong size set.']] },
    { g: 'papier', r: 'z2', t: ['Zacięcie w środku, pod bębnem lub karetką', 'Jam in the middle, under the drum or carriage'], p: [
      ['Laser: wyjmij kasetę i ciągnij papier w kierunku druku. Sprawdź wałki rejestracji i rolkę transferową.', 'Laser: remove the cartridge and pull the paper in the print direction. Check the registration and transfer rollers.'],
      ['Atrament: wyłącz prąd, odsuń karetkę ręką i wyjmij skrawki. Nie dotykaj taśmy enkodera.', 'Inkjet: unplug, move the carriage by hand and remove scraps. Do not touch the encoder strip.'],
      ['Dźwigienka czujnika papieru jest zablokowana lub złamana.', 'The paper sensor lever is stuck or broken.']] },
    { g: 'papier', r: 'z3', t: ['Zacięcie na wyjściu lub w utrwalaniu', 'Jam at the exit or in the fuser'], p: [
      ['Papier zwija się w harmonijkę: brudne palce oddzielające, pęknięta folia lub zużyty wałek dociskowy.', 'Paper folds like an accordion: dirty separation fingers, torn film or worn pressure roller.'],
      ['Tylna klapa niedomknięta lub pełny odbiornik.', 'Rear cover not closed or full output tray.'],
      ['Za cienki lub wilgotny papier.', 'Too thin or damp paper.'],
      ['Utrwalanie jest gorące. Odczekaj, zanim włożysz rękę.', 'The fuser is hot. Wait before reaching in.']] },
    { g: 'papier', r: 'z4', t: ['Zacięcie przy druku dwustronnym', 'Jam in duplex printing'], p: [
      ['Zły rozmiar lub grubość papieru dla dupleksu.', 'Paper size or weight not suited to duplex.'],
      ['Niedomknięta taca dupleksu lub tylna klapa.', 'Duplex tray or rear cover not closed.'],
      ['Zużyte rolki lub zwrotnica dupleksu.', 'Worn duplex rollers or gate.']] },
    { g: 'papier', r: 'z0', t: ['Zgłasza zacięcie, a papieru nie ma', 'Reports a jam but there is no paper'], p: [
      ['Skrawek papieru na czujniku lub zablokowana dźwigienka. Poruszaj nią: powinna sama wracać.', 'A scrap on the sensor or a stuck lever. Move it: it should spring back.'],
      ['Atrament: karetka nie widzi położenia. Oczyść taśmę enkodera i sprawdź, czy karetka chodzi swobodnie.', 'Inkjet: the carriage loses position. Clean the encoder strip and check that the carriage moves freely.'],
      ['Brudny czujnik optyczny. Przedmuchaj go.', 'Dirty optical sensor. Blow it clean.']] },
    { g: 'papier', r: 'krzywo', t: ['Wydruk krzywy', 'Skewed print'], p: [
      ['Prowadnice papieru za luźne.', 'Paper guides too loose.'], ['Jedna rolka śliska lub zużyta. Oczyść obie.', 'One roller slippery or worn. Clean both.'],
      ['Skrawek papieru po jednej stronie toru.', 'A scrap of paper on one side of the path.']] },
    { g: 'papier', r: 'zgiecia', t: ['Kartka pognieciona', 'Creased page'], p: [
      ['Wilgotny papier. Otwórz nową ryzę.', 'Damp paper. Open a new ream.'], ['Nierówny docisk w utrwalaniu lub zużyty wałek.', 'Uneven fuser pressure or worn roller.'],
      ['Dźwignie kopert w pozycji „koperta”. Przestaw je na zwykły papier.', 'Envelope levers set to “envelope”. Set them to plain paper.']] },

    { g: 'inne', r: 'dzwiek', t: ['Stuki, zgrzyty lub karetka uderza w bok', 'Knocking, grinding or carriage hits the side'], p: [
      ['Atrament: brudna taśma enkodera lub obcy przedmiot na drodze karetki.', 'Inkjet: dirty encoder strip or an object in the carriage path.'],
      ['Sucha prowadnica karetki. Oczyść ją i nałóż odrobinę smaru do prowadnic.', 'Dry carriage rail. Clean it and apply a little rail grease.'],
      ['Laser: wyłamany ząb w napędzie utrwalania lub kasety. Wyjmij kasetę i posłuchaj, czy dźwięk został.', 'Laser: broken tooth in the fuser or cartridge drive. Remove the cartridge and check whether the noise stays.']] },
    { g: 'inne', r: 'prad', t: ['Nie włącza się albo od razu gaśnie', 'Does not turn on or turns off at once'], p: [
      ['Podłącz prosto do gniazdka, innym kablem.', 'Plug straight into the wall with another cable.'],
      ['Atrament: odłącz taśmy głowicy. Jeśli drukarka wtedy wstaje, zwarcie jest w głowicy.', 'Inkjet: disconnect the head cables. If the printer then starts, the head is shorted.'],
      ['Przepalony bezpiecznik na płycie lub uszkodzony zasilacz. Zasilacz ma groźne napięcie także po odłączeniu.', 'Blown fuse on the board or faulty power supply. The supply holds dangerous voltage even when unplugged.']] },
    { g: 'inne', r: 'kabel', t: ['Komputer nie widzi drukarki lub „offline”', 'Computer does not see the printer or shows “offline”'], p: [
      ['Podłącz kabel wprost do komputera, bez huba. Kabel USB do 3 m.', 'Connect the cable straight to the computer, no hub. USB cable up to 3 m.'],
      ['Wyczyść zawieszoną kolejkę w oknie „Sterowniki i oprogramowanie”.', 'Clear the stuck queue in “Drivers and firmware”.'],
      ['Drukarka sieciowa zmieniła adres. Znajdź ją przez „Szukaj w sieci” i dodaj od nowa.', 'The network printer changed its address. Find it with “Search network” and add it again.'],
      ['Usuń drukarkę i sterownik w Windows, potem zainstaluj nowy ze strony producenta.', 'Remove the printer and driver in Windows, then install a new one from the maker’s site.']] },
    { g: 'inne', r: 'wifi', t: ['Nie łączy się z Wi‑Fi', 'Does not connect to Wi‑Fi'], p: [
      ['Większość drukarek obsługuje tylko 2,4 GHz. Włącz to pasmo w routerze.', 'Most printers support only 2.4 GHz. Enable that band on the router.'],
      ['Ustaw zabezpieczenie WPA2. Samo WPA3 bywa nieobsługiwane.', 'Use WPA2 security. WPA3 only is often unsupported.'],
      ['Wyzeruj ustawienia sieci w drukarce i skonfiguruj od nowa blisko routera.', 'Reset the network settings and set up again near the router.']] },
    { g: 'inne', r: 'znaczki', t: ['Drukuje dziwne znaczki', 'Prints strange characters'], p: [
      ['Zły sterownik. Zainstaluj właściwy dla tego modelu.', 'Wrong driver. Install the right one for this model.'],
      ['Przerwane zadanie. Wyczyść kolejkę i wyłącz drukarkę na minutę.', 'Interrupted job. Clear the queue and turn the printer off for a minute.'],
      ['Uszkodzony kabel. Raport z panelu wychodzi dobrze? Wymień kabel.', 'Faulty cable. Is a panel report fine? Replace the cable.']] },
    { g: 'inne', r: 'pion', t: ['Linia na kopiach i skanach, wydruki dobre', 'Line on copies and scans, prints are fine'], p: [
      ['Brudna wąska szybka pod podajnikiem dokumentów. Oczyść ją płynem do szyb. Linię robi nawet mały ślad kleju.', 'Dirty narrow glass strip under the document feeder. Clean it with glass cleaner. Even a tiny spot of glue makes a line.'],
      ['Linia także przy skanie z dużej szyby: listwa skanera.', 'Line also from the flatbed: scanner bar.']] },
    { g: 'inne', r: 'kaseta', t: ['Nie rozpoznaje wkładu lub kasety', 'Cartridge not recognised'], p: [
      ['Oczyść styki chipa i drukarki gumką lub izopropanolem i włóż wkład do kliknięcia.', 'Clean the chip and printer contacts with an eraser or isopropanol and click the cartridge in.'],
      ['Zamiennik zablokowany po aktualizacji oprogramowania drukarki.', 'A compatible cartridge blocked after a printer firmware update.'],
      ['Zły region lub model wkładu.', 'Wrong cartridge region or model.']] }
  ];

  /* Odstępy śladów w mm. Źródła: instrukcje serwisowe podanych modeli. */
  var B = ['bęben', 'drum'], W = ['wałek wywołujący', 'developer roller'], L = ['rolka ładująca', 'charge roller'], T = ['rolka transferowa', 'transfer roller'], G = ['wałek grzejny utrwalania', 'fuser heat roller'],
    D = ['wałek dociskowy utrwalania', 'fuser pressure roller'], R = ['wałek rejestracji', 'registration roller'];
  window.PakerOdstepy = [
    { m: ['Inny lub nieznany model (wartości typowe)', 'Other or unknown model (typical values)'], z: true, o: [[26, 27, L], [37, 40, ['rolka ładująca lub wałek wywołujący', 'charge or developer roller']], [55, 63, ['wałek wywołujący lub rolka transferowa', 'developer or transfer roller']], [75, 79, ['utrwalanie', 'fuser']], [93, 96, B]] },
    { m: ['HP LaserJet 4200, 4300', 'HP LaserJet 4200, 4300'], o: [[37.7, L], [62.8, W], [75, ['utrwalanie (4200)', 'fuser (4200)']], [94, ['bęben, a w 4300 także utrwalanie', 'drum, on 4300 also the fuser']]] },
    { m: ['HP Color M351, M451, CP2025', 'HP Color M351, M451, CP2025'], o: [[22, W], [38, L], [44, R], [58, ['rolka transferowa lub folia utrwalania', 'transfer roller or fuser sleeve']], [63, D], [75, B], [78, ['napęd pasa transferu', 'transfer belt drive']]] },
    { m: ['Brother HL-L2300, L2340, L2360 i pokrewne', 'Brother HL-L2300, L2340, L2360 and related'], o: [[32.4, W], [78.5, G], [94.2, B]] },
    { m: ['Brother HL-L5000, L5100, L5200, L6200', 'Brother HL-L5000, L5100, L5200, L6200'], o: [[38, ['kaseta z tonerem', 'toner cartridge']], [94, B]] },
    { m: ['Kyocera FS-1100, FS-1320, P2035', 'Kyocera FS-1100, FS-1320, P2035'], o: [[25, ['górny wałek rejestracji', 'upper registration roller']], [37.7, ['dolny wałek rejestracji', 'lower registration roller']], [45.2, T], [62.8, W], [73.2, G], [78.5, D], [94, B]] },
    { m: ['Kyocera P6030', 'Kyocera P6030'], o: [[50, W], [59, T]] }
  ];
  /* Zwraca opisy części, których obwód pasuje do odstępu z dokładnością 2,5 mm, od najbliższej. */
  window.PakerOdstep = function (nr, mm) {
    return window.PakerOdstepy[nr].o.map(function (x) {
      var od = x[0], doo = x.length > 2 ? x[1] : x[0];
      return { mm: x.length > 2 ? od + '–' + doo : String(od), c: x[x.length - 1], d: mm < od ? od - mm : mm > doo ? mm - doo : 0 };
    }).filter(function (x) { return x.d <= 2.5; }).sort(function (a, b) { return a.d - b.d; });
  };

  /* Kody błędów: marka, kody, znaczenie, rada. Epson 0x: instrukcja serwisowa WF-R8590, w innych modelach kod może znaczyć co innego. */
  var EN = ['Oczyść taśmę i tarczę enkodera, usuń papier i obce przedmioty, sprawdź swobodny ruch i wtyczki. Dalej: silnik, pasek, płyta.', 'Clean the encoder strip and wheel, remove paper and objects, check free movement and plugs. Then: motor, belt, board.'],
    PAP = ['Wyłącz drukarkę, wyjmij papier i skrawki, sprawdź rolki i czujniki.', 'Turn the printer off, remove paper and scraps, check rollers and sensors.'],
    PL = ['Wyłącz z prądu na 10 minut. Jeśli kod wraca: płyta główna.', 'Unplug for 10 minutes. If the code returns: main board.'],
    SK = ['Sprawdź, czy listwa skanera chodzi swobodnie, odblokuj ją i sprawdź taśmę. Dalej: silnik lub listwa skanera.', 'Check that the scanner bar moves freely, unlock it and check its cable. Then: scanner motor or bar.'],
    WK = ['Wyjmij i włóż wkład do kliknięcia, oczyść styki. Jeśli nie pomaga, wymień wkład.', 'Reseat the cartridge until it clicks and clean the contacts. If that fails, replace it.'],
    RES = ['Wyłącz, odłącz od prądu na kilka minut i włącz. Jeśli kod wraca, potrzebna jest naprawa.', 'Turn off, unplug for a few minutes and turn on. If the code returns, it needs repair.'],
    POD = ['Wymień lub wyczyść poduszki, potem wyzeruj licznik w tym programie albo według instrukcji z panelu.', 'Replace or clean the pads, then reset the counter in this program or by the panel guide.'];
  window.PakerKody = [
    ['Epson', '60 61 62 63 65', ['Karetka nie może znaleźć pozycji: papier lub obcy przedmiot', 'Carriage cannot find its position: paper or foreign object'], PAP],
    ['Epson', '64 94', ['Czujnik szerokości papieru', 'Paper width sensor'], ['Oczyść czujnik pod karetką. Dalej: czujnik lub płyta.', 'Clean the sensor under the carriage. Then: sensor or board.']],
    ['Epson', '67 E6 E7 EB EC ED', ['Regulacja wysokości głowicy (APG)', 'Head height adjustment (APG)'], EN],
    ['Epson', '6B F1 F2 F3 F4 F8 F9 FA', ['Napęd papieru (PF): przeciążenie, prędkość lub blokada', 'Paper feed drive (PF): overload, speed or lock'], EN],
    ['Epson', '70 71 72 73 74 75 76 77 78 79 7A 7B 7C 80 81 82 83 84 85 86 87 88 89 A0 A1 A2 A3 A4 A5 A6 A7 A8 A9 AA AB AC AD AE AF', ['Dodatkowa kaseta papieru: napęd pobierania lub windy', 'Optional paper tray: pickup or lift drive'], ['Wyjmij kasetę, usuń papier, sprawdź rolki i złącze. Na próbę odłącz dodatkową kasetę.', 'Remove the tray and paper, check rollers and connector. Try without the optional tray.']],
    ['Epson', '7D 8C B0 B1 B2 B3 B4 B5 B6 B7', ['Łączność z dodatkową kasetą papieru', 'Communication with the optional paper tray'], ['Oczyść i dociśnij złącze kasety. Dalej: płyta.', 'Clean and reseat the tray connector. Then: board.']],
    ['Epson', '7E', ['Otwarta pokrywa awaryjna', 'Emergency cover open'], ['Zamknij wszystkie pokrywy. Dalej: czujnik pokrywy.', 'Close all covers. Then: cover sensor.']],
    ['Epson', '8A', ['Wyciek tuszu', 'Ink leak'], ['Wyłącz drukarkę i sprawdź tor tuszu, głowicę i złącza.', 'Turn the printer off and check the ink path, head and connectors.']],
    ['Epson', '93', ['Czujnik papieru (PE)', 'Paper end sensor (PE)'], PAP],
    ['Epson', '96', ['Silnik pompy podciśnienia', 'Decompression pump motor'], ['Sprawdź pompę i wężyki. Dalej: silnik lub płyta.', 'Check the pump and tubes. Then: motor or board.']],
    ['Epson', '97', ['Za wysokie napięcie sterowania głowicą', 'Head drive voltage too high'], ['Odłącz od prądu, sprawdź taśmy głowicy. Nie włączaj wiele razy. Dalej: płyta główna lub głowica.', 'Unplug and check the head cables. Do not power on repeatedly. Then: main board or head.']],
    ['Epson', '9A', ['Zwarcie lub przepalony bezpiecznik', 'Short circuit or blown fuse'], ['Sprawdź, czy głowica i jej złącza nie są zalane. Odłącz taśmy głowicy i sprawdź, czy błąd znika. Dalej: bezpiecznik, płyta, zasilacz.', 'Check the head and connectors for ink. Disconnect the head cables and see if the error goes away. Then: fuse, board, power supply.']],
    ['Epson', '9B 99 8F DE DF DB EE EF FE FF', ['Układ sterowania na płycie głównej', 'Control circuit on the main board'], PL],
    ['Epson', '9C 9D 9E', ['Głowica za gorąca', 'Print head too hot'], ['Ostudź drukarkę i zrób test dysz: głowica bez tuszu się przegrzewa. Dalej: głowica.', 'Let it cool and run a nozzle check: a dry head overheats. Then: head.']],
    ['Epson', 'B9 BA C3 C0 C1', ['Wkład lub jego chip', 'Ink cartridge or its chip'], WK],
    ['Epson', 'D1 D2 D3 D4 D5 D7 D8 D9 DA DD', ['Pobieranie papieru (ASF)', 'Paper pickup (ASF)'], EN],
    ['Epson', 'E1 E2 E3 E4 E5 E8 E9 EA', ['Napęd karetki (CR): przeciążenie, prędkość lub blokada', 'Carriage drive (CR): overload, speed or lock'], EN],
    ['Epson skaner', '01 02 03 04 05 06 09 0A 0B 0C 0D 0E 41 42 43 44 45 46 49 4A 4B 4C 4D 4E', ['Podajnik dokumentów lub napęd skanera', 'Document feeder or scanner drive'], SK],
    ['Epson skaner', '10 11 12 13 14', ['Listwa skanera nie znajduje pozycji', 'Scanner bar cannot find its position'], SK],
    ['Epson skaner', '20', ['Oświetlenie skanera', 'Scanner light'], ['Sprawdź taśmę listwy skanera. Dalej: listwa lub płyta.', 'Check the scanner bar cable. Then: bar or board.']],
    ['Epson skaner', '30 31', ['Łączność płyty skanera', 'Scanner board connection'], ['Sprawdź taśmy między płytami.', 'Check the cables between the boards.']],
    ['Epson skaner', '36', ['Zacięcie w podajniku dokumentów', 'Document feeder jam'], PAP],
    ['Epson', 'E-01', ['Błąd ogólny drukarki', 'General printer error'], RES], ['Epson', 'E-02', ['Błąd skanera', 'Scanner error'], SK],
    ['Epson', 'E-11 W-11', ['Poduszki tuszu pełne lub prawie pełne', 'Ink pads full or nearly full'], POD],
    ['Canon', '1000 1003 E02', ['Brak papieru', 'Out of paper'], ['Włóż papier i naciśnij OK. Jeśli jest papier, oczyść rolki.', 'Load paper and press OK. If there is paper, clean the rollers.']],
    ['Canon', '1200 1203', ['Otwarta pokrywa', 'Cover open'], ['Zamknij pokrywę do końca.', 'Close the cover fully.']], ['Canon', '1300 1303 1304 E03', ['Zacięcie papieru', 'Paper jam'], PAP],
    ['Canon', '1401 1403 1430 1470 1471 1476 1485 168A E04 E05', ['Głowica lub wkład nierozpoznane', 'Print head or cartridge not recognised'], ['Wyjmij i włóż głowicę, oczyść styki izopropanolem i osusz. Dalej: głowica, a po niej płyta.', 'Reseat the head, clean the contacts with isopropanol and dry them. Then: head, then board.']],
    ['Canon', '1474 1475', ['Głowice zamienione miejscami', 'Print heads in the wrong slots'], ['Zamień je zgodnie z oznaczeniem kolorów.', 'Swap them according to the colour marks.']],
    ['Canon', '1600 1686 E13', ['Tusz może się skończyć', 'Ink may have run out'], ['Sprawdź tusz. Po dolaniu wyzeruj poziom tuszu.', 'Check the ink. After refilling, reset the ink level.']],
    ['Canon', '1682 1684 E14 E15', ['Wkład nierozpoznany', 'Cartridge not recognised'], WK],
    ['Canon', '1688 E16', ['Tusz się skończył', 'Ink has run out'], ['Wymień wkład. Aby drukować dalej na uzupełnionym, trzymaj Stop co najmniej 5 sekund.', 'Replace the cartridge. To keep using a refilled one, hold Stop for at least 5 seconds.']],
    ['Canon', '1700 1701 E08', ['Pochłaniacz prawie pełny', 'Ink absorber nearly full'], POD], ['Canon', '1726 1727', ['Kaseta konserwacyjna pełna', 'Maintenance cartridge full'], ['Wymień kasetę MC-G.', 'Replace the MC-G cartridge.']],
    ['Canon', '1890 E09', ['Taśma ochronna nie zdjęta', 'Protective tape still attached'], ['Zdejmij pomarańczowe taśmy z karetki.', 'Remove the orange tape from the carriage.']],
    ['Canon', '2114 E59', ['Papier niezgodny z ustawieniami', 'Paper does not match settings'], ['Ustaw rozmiar i rodzaj włożonego papieru.', 'Set the size and type of the loaded paper.']],
    ['Canon', '4102 4103 E11', ['Nie można drukować z tymi ustawieniami', 'Cannot print with these settings'], ['Zmień jakość, rozmiar lub druk bez marginesów.', 'Change quality, size or borderless printing.']],
    ['Canon', '5011 5012 5050 P03', ['Błąd skanera lub czujnika', 'Scanner or sensor error'], RES],
    ['Canon', '5100 P02', ['Karetka nie może się przesuwać', 'Carriage cannot move'], EN],
    ['Canon', '5200 5205 5206 P08', ['Układ tuszu lub temperatura głowicy', 'Ink system or head temperature'], ['Sprawdź poziom tuszu, wyłącz z prądu, włącz i zrób czyszczenie, a potem płukanie. Dalej: głowica.', 'Check ink levels, unplug, turn on, run a cleaning and then an ink flush. Then: head.']],
    ['Canon', '5400', ['Za wysoka temperatura wewnątrz', 'Internal temperature too high'], ['Ostudź drukarkę i odsłoń otwory. Jeśli kod wraca, serwis.', 'Let it cool and clear the vents. If it returns, service.']],
    ['Canon', '5700', ['Silnik pobierania papieru', 'Paper pickup motor'], PAP], ['Canon', '5B00 5B01 5B02 P07', ['Pochłaniacz tuszu pełny', 'Ink absorber full'], POD],
    ['Canon', '6000', ['Napęd papieru', 'Paper feed'], EN], ['Canon', '6800 6801', ['Pamięć lub płyta główna', 'Memory or main board'], RES],
    ['Canon', 'B200 B201', ['Napięcie głowicy', 'Print head voltage'], ['Wyłącz z prądu, wyjmij głowicę, osusz i oczyść styki. Uszkodzona głowica może zepsuć płytę, więc nie próbuj wiele razy.', 'Unplug, remove the head, dry and clean the contacts. A faulty head can damage the board, so do not retry many times.']],
    ['Canon', 'B202 B203 B204 B205 P10', ['Błąd wymagający naprawy', 'Error that needs repair'], RES],
    ['Brother', '30 31 32 33 34 35 36 37 38 39 3B 3C 3E 3F', ['Zacięcie papieru lub zablokowana karetka', 'Paper jam or blocked carriage'], EN],
    ['Brother', '40 42 43 44 48 49 4F', ['Głowica: temperatura, napięcie lub uszkodzenie', 'Print head: temperature, voltage or fault'], ['Ogrzej pomieszczenie, wyłącz na kilka minut, sprawdź taśmy głowicy. Dalej: głowica lub zasilacz.', 'Warm the room, unplug for a few minutes, check the head cables. Then: head or power supply.']],
    ['Brother', '46', ['Pochłaniacz tuszu pełny', 'Ink absorber full'], POD], ['Brother', '50 52 5A 5B 5D 5E', ['Stacja czyszcząca', 'Maintenance unit'], ['Usuń papier i obce przedmioty po prawej stronie, oczyść stację i sprawdź wężyk odpływu.', 'Remove paper and objects on the right, clean the unit and check the drain tube.']],
    ['Brother', '6901 6902', ['Zespół utrwalania', 'Fuser unit'], ['Wyłącz, włącz i zostaw włączoną na 15 minut. Dalej: utrwalanie.', 'Turn off and on and leave it on for 15 minutes. Then: fuser.']],
    ['Brother', '4200', ['Bęben do wymiany', 'Drum due for replacement'], ['Wymień bęben i wyzeruj jego licznik.', 'Replace the drum and reset its counter.']], ['Brother', '4500', ['Utrwalanie do wymiany', 'Fuser due for replacement'], ['Wymień utrwalanie i wyzeruj licznik.', 'Replace the fuser and reset its counter.']],
    ['HP', 'E0', ['Wkład nie działa', 'Cartridge problem'], WK], ['HP', 'E1 E2', ['Papier niezgodny z ustawieniami', 'Paper mismatch'], ['Włóż właściwy papier lub zmień ustawienia.', 'Load the right paper or change the settings.']],
    ['HP', 'E3', ['Karetka zablokowana', 'Carriage jammed'], EN], ['HP', 'E4', ['Zacięcie papieru', 'Paper jam'], PAP], ['HP', 'E5 E6 E8 E9', ['Błąd drukarki', 'Printer error'], RES],
    ['HP', 'E7', ['Zbiornik tuszu pusty', 'Ink tank empty'], ['Dolej tuszu, zanim powietrze dostanie się do wężyków.', 'Refill before air gets into the tubes.']],
    ['HP', '0xC19A0020', ['Układ tuszu lub głowica', 'Ink system or print head'], ['Oczyść styki głowicy i wkładów, odłącz od prądu. Potem reset z ukrytego menu: patrz „Instrukcje z panelu”.', 'Clean the head and cartridge contacts and unplug. Then the hidden menu reset: see the panel guide.']],
    ['HP', '10.0004 10.1004', ['Brak łączności z bębnem', 'Drum communication failure'], WK], ['HP', '10.000X 10.100X', ['Brak łączności z kasetą tonera', 'Toner cartridge communication failure'], WK],
    ['HP', '10.310X 10.330X', ['Kaseta nieoryginalna lub używana', 'Non-HP or used cartridge'], ['Komunikat informacyjny. Jeśli druk jest zablokowany, zmień ustawienia ochrony kaset lub kasetę.', 'Information only. If printing is blocked, change cartridge protection settings or the cartridge.']],
    ['HP', '49', ['Błąd oprogramowania drukarki', 'Printer firmware error'], ['Odłącz kabel sieciowy i USB, usuń zadania z kolejki, włącz ponownie. Jeśli bez kabli błędu nie ma, winny jest plik lub sterownik.', 'Unplug network and USB, clear the queue, restart. If the error stays away without cables, a file or driver is to blame.']]
  ];
  /* Szuka kodu bez względu na zapis: 0x97, 0097 i 97 to to samo. */
  window.PakerKod = function (tekst, marka) {
    var n = function (s) { return String(s).toUpperCase().replace(/^0X/, '').replace(/[^A-Z0-9.]/g, '').replace(/^0+(?=[0-9A-F]{2}$)/, ''); }, q = n(tekst);
    if (!q) return [];
    return window.PakerKody.filter(function (k) {
      return (!marka || k[0] === marka) && k[1].split(' ').some(function (x) { x = n(x); return x === q || (x.indexOf('X') > 0 && /^10\./.test(x) && q.length === x.length && q.indexOf(x.slice(0, -1)) === 0) || (k[0] === 'HP' && x === '49' && /^49\./.test(q)); });
    });
  };
})();
