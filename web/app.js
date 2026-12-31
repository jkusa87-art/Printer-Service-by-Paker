(function () {
  'use strict';
  var $ = function (id) { return document.getElementById(id); }, T = window.PakerT, D = window.PakerD, api = window.pakerApi;
  var stan = null, cele = [], wszystkie = false, wybrany = '', modele = {};
  var KOLOR = { black: 'var(--black)', cyan: '#12a5d8', magenta: '#d8308c', yellow: '#e8b800', 'light cyan': '#8ad4ee', 'light magenta': '#efa0c8', 'photo black': '#555', 'matte black': '#444', gray: '#888', red: '#d33', blue: '#36c', orange: '#e80', green: '#3a3' };

  function kolor(n) {
    n = String(n).toLowerCase(); if (KOLOR[n]) return KOLOR[n];
    var m = [['cyan|cyjan', 'cyan'], ['magenta', 'magenta'], ['yellow|żółty|zolty', 'yellow'], ['black|czarny|schwarz', 'black']].filter(function (x) { return new RegExp(x[0]).test(n); })[0];
    return m ? KOLOR[m[1]] : 'var(--accent)';
  }
  function el(tag, cls, txt) { var e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; }
  document.querySelectorAll('[data-t]').forEach(function (e) { e.textContent = T(e.dataset.t); });
  document.title = T('name') + ' by Paker'; $('ip').placeholder = T('ip'); $('ip').setAttribute('aria-label', T('ip')); $('model').placeholder = T('choose');

  var mt; function powiedz(txt, zle) {
    var m = $('msg'); m.firstChild.textContent = txt; m.className = zle ? 'bad' : ''; m.hidden = false; clearTimeout(mt);
    if (!zle) mt = setTimeout(function () { m.hidden = true; }, 12000);
  }
  document.querySelector('[data-x]').onclick = function () { $('msg').hidden = true; };

  var zegar; function zajety(tak) {
    $('busy').hidden = !tak; clearInterval(zegar);
    var i = document.querySelector('#busy i'); i.style.width = '0';
    if (tak) zegar = setInterval(function () { api('postep').then(function (p) { if (p && p[1]) i.style.width = Math.round(100 * p[0] / p[1]) + '%'; }); }, 400);
  }
  function rob(co, typ) {
    var usb = co === 'polacz' ? typ === 'usb' : !!stan && stan.typ === 'usb';
    zajety(true); $('msg').hidden = true;
    return api.apply(null, arguments).then(function (r) {
      zajety(false);
      if (r && r.kod) { powiedz(T('e_' + (({ brak_serialu: 'odblokowanie', nieznany_model: 'unknown', brak_klucza: 'klucz', zapis_kopii: 'inny' })[r.kod] || r.kod), { x: r.info }).replace(/^e_unknown$/, T('unknown')).replace(/^e_brak_zerowania$/, T('noReset')).replace(/^e_klucz$/, T('zbadajNic')).slice(0, 400) + (r.kod === 'brak_polaczenia' && usb ? ' ' + T('usbHint') : ''), true); return null; }
      return r.ok;
    }, function (e) { zajety(false); powiedz(T('e_inny', { x: e }), true); return null; });
  }

  function lista(brak) {
    var l = $('list'); l.textContent = '';
    if (!cele.length && brak) l.appendChild(el('p', 'muted', T('none') + ' ' + T('usbHint')));
    cele.forEach(function (c) {
      var b = el('button', 'dev' + (wybrany === c.typ + c.id ? ' on' : '')); b.type = 'button';
      b.appendChild(el('b', '', c.typ === 'canonserwis' ? 'Canon – ' + T('canonserwis') : c.nazwa)); b.appendChild(el('small', '', T(c.typ) + ' · ' + c.opis));
      b.onclick = function () { polacz(c.typ, c.id); }; l.appendChild(b);
    });
  }
  function szukaj(siec) {
    rob('szukaj', siec).then(function (r) {
      if (!r) return;
      var typy = siec ? ['lan', 'snmp'] : ['usb', 'usbinne', 'canonserwis'];
      cele = cele.filter(function (c) { return typy.indexOf(c.typ) < 0; }).concat(r); lista(!cele.length);
      if (r.length === 1) polacz(r[0].typ, r[0].id);
    });
  }
  function polacz(typ, id) {
    return rob('polacz', typ, id).then(function (r) {
      wybrany = r ? r.typ + r.id : ''; krok = 0;
      if (r && typ === 'ip' && !cele.some(function (c) { return c.typ === r.typ && c.id === id; })) cele.push({ typ: r.typ, id: id, nazwa: r.nazwa, opis: id });
      lista(); pokaz(r);
    });
  }

  function pasek(nazwa, procent, tekst, kolor) {
    var d = el('div', 'meter'), g = el('div', 'mt'), p = el('div', 'bar'), i = el('i');
    g.appendChild(el('span', '', nazwa)); g.appendChild(el('b', '', tekst)); d.appendChild(g);
    if (procent != null) { i.style.width = Math.max(0, Math.min(100, procent)) + '%'; if (kolor) i.style.background = kolor; p.appendChild(i); d.appendChild(p); }
    return d;
  }
  function pokaz(r) {
    stan = r; $('empty').hidden = !!r; $('view').hidden = !r; if (!r) { kopie(); return; }
    $('pname').textContent = r.nazwa; $('model').parentNode.parentNode.hidden = !!r.inna; $('wasteBox').hidden = !!r.inna && !r.liczniki.length; $('model').value = r.model || '';
    $('serial').textContent = r.serial || '–'; $('firmware').textContent = r.firmware || '–';
    var zle = r.gotowa === false || !!r.blad;
    stanKod(r); $('state').textContent = r.gotowa == null ? D(r.stan) || '–' : zle ? (r.inna && D(r.blad)) || T('attention') : T('ready');
    $('state').title = [r.stan, D(r.blad)].filter(Boolean).join(' · '); $('state').className = zle ? 'bad' : '';
    $('badge').textContent = r.typ === 'test' ? T('sim') : T(r.typ); $('badge').className = r.typ === 'test' ? 'sim' : '';
    var n = r.inna ? (r.typ === 'canonserwis' && r.zerowanie ? T('exp') : '') : r.plyta && r.zerowanie ? T('plyta') : !r.model ? T('unknown') : r.wykryty && r.wykryty !== r.model && !r.pamiec ? T('e_inny_model', { x: r.wykryty }) : !r.pamiec && modele[r.model] ? T('locked') : !r.zerowanie ? T('noReset') : ''; if (r.tylko_usb) n = T('jigUsb');
    $('note').textContent = n; $('note').hidden = !n;
    var w = $('waste'); w.textContent = ''; if (!r.liczniki.length) w.appendChild(el('p', 'muted', '–'));
    r.liczniki.forEach(function (c, i) {
      var p = c.procent, t = p == null ? String(c.surowy) : p.toLocaleString(document.documentElement.lang) + '%';
      var d = pasek(T('counter', { n: i + 1 }), p, t, p >= 95 ? 'var(--bad)' : p >= 80 ? 'var(--mid)' : 'var(--good)');
      if (c.szacunek) d.querySelector('b').title = T('approx');
      w.appendChild(d);
    });
    if (r.liczniki.some(function (c) { return c.szacunek; })) w.appendChild(el('small', 'muted', '≈ ' + T('approx')));
    var k = $('ink'); k.textContent = ''; $('inkBox').hidden = !r.tusze.length;
    r.tusze.forEach(function (t) { k.appendChild(pasek(D(t.kolor), t.poziom, t.poziom + '%', kolor(t.kolor))); });
    var da = $('data'); da.textContent = ''; $('dataBox').hidden = !(r.strony || []).length;
    (r.strony || []).forEach(function (x) { var d = el('div'); d.appendChild(el('span', 'muted', D(x.n))); if (/^Kody błędów/.test(x.n)) { d.appendChild(kody(x)); da.appendChild(d); return; } d.appendChild(el('b', '', typeof x.v === 'number' ? x.v.toLocaleString(document.documentElement.lang) : D(x.v))); da.appendChild(d); });
    var mb = $('maint'); mb.textContent = ''; $('maintBox').hidden = !(r.konserwacja || []).length;
    var kon = r.konserwacja || [], ile = kon.length > 7 ? 2 : kon.length;
    kon.slice(0, ile).forEach(function (k) { var b = el('button', '', T('op_' + k)); b.type = 'button'; b.onclick = function () { konserwuj(k); }; mb.appendChild(b); });
    if (ile < kon.length) {
      var wb = el('select'), w0 = el('option', '', T('wiecej')); w0.value = ''; wb.appendChild(w0); wb.id = 'maintMore'; wb.setAttribute('aria-label', T('wiecej'));
      kon.slice(ile).forEach(function (k) { var o = el('option', '', T('op_' + k)); o.value = k; wb.appendChild(o); });
      wb.onchange = function () { var k = wb.value; wb.value = ''; if (k) konserwuj(k); }; mb.appendChild(wb);
    }
    $('mem').hidden = !r.eeprom;
    $('reset').hidden = !!r.inna && r.typ !== 'canonserwis'; $('backup').hidden = !!r.inna;
    $('reset').disabled = !r.zerowanie; $('backup').disabled = !r.pamiec;
    $('unlock').hidden = r.pamiec || !!r.inna; $('probe').hidden = !!r.inna || !!r.wykryty || r.pamiec; $('find').hidden = !!r.inna || r.zerowanie || !!r.wykryty && !r.pamiec; $('unlock').disabled = !r.serial;
    kopie();
  }

  function kopie() {
    api('kopie').then(function (l) {
      var b = $('backups'); b.textContent = ''; $('backupsBox').hidden = !l.length;
      (wszystkie ? l : l.slice(0, 3)).forEach(function (k) {
        var d = el('div', 'bk'), t = el('div');
        t.appendChild(el('b', '', k.model + ' · ' + (k.serial || '–')));
        t.appendChild(el('small', '', new Date(k.czas).toLocaleString(document.documentElement.lang)));
        d.appendChild(t); var p = el('button', '', T('restore')); p.type = 'button';
        p.disabled = !(stan && stan.pamiec && stan.model === k.model && stan.serial && stan.serial === k.serial);
        p.onclick = function () {
          pytaj(T('restoreText'), k.model + ' · ' + k.serial + ' · ' + new Date(k.czas).toLocaleString(document.documentElement.lang), T('restore'), false).then(function (ok) {
            if (ok) rob('przywroc', k.plik).then(function (r) { if (r) { powiedz(T('doneRestore')); odswiez(); } else kopie(); });
          });
        };
        d.appendChild(p); b.appendChild(d);
      });
      var m = $('more'); m.hidden = l.length <= 3; m.textContent = T(wszystkie ? 'less' : 'more');
    });
  }
  $('more').onclick = function () { wszystkie = !wszystkie; kopie(); };
  document.addEventListener('paker-folder', kopie);

  function konserwuj(k) {
    var hp = stan.marka === 'HP', druk = /^dysze/.test(k) || k === 'raport', pelne = k === 'plukanie' || k === 'tusz', duzo = k === 'ladowanie';
    pytaj(T('op_' + k), (k === 'silne' ? T('silneText') + ' ' : '') + T(druk ? 'maintPaper' : pelne || duzo ? k + 'Text' : 'maintText') + (stan.typ === 'test' ? '' : ' ' + T('exp')), T('op_' + k), duzo ? 'ladowaniePotw' : pelne && 'pelneZbiorniki', hp).then(function (ok) {
      var h = $('hpPass').value; $('hpPass').value = '';
      if (ok) rob('konserwuj', k, hp ? h : '').then(function (r) { if (r) powiedz(T('doneMaint')); });
    });
  }

  function pytaj(tytul, tresc, tak, poduszki, haslo) {
    $('hpPass').hidden = !haslo; $('hpPass').value = ''; $('hpPass').placeholder = T('hpPass');
    var d = $('dlg'); d.querySelector('h3').textContent = tytul; d.querySelector('p').textContent = tresc;
    $('yes').textContent = tak; $('pads').checked = false; d.querySelector('label').hidden = !poduszki; d.querySelector('label span').textContent = T(poduszki || 'pads'); $('yes').disabled = !!poduszki;
    $('pads').onchange = function () { $('yes').disabled = !this.checked; };
    return new Promise(function (ok) {
      var wynik = false;
      $('yes').onclick = function () { wynik = true; d.close(); };
      d.querySelectorAll('[data-no]').forEach(function (b) { b.onclick = function () { d.close(); }; });
      d.onclick = function (e) { if (e.target === d) d.close(); };
      d.onclose = function () { ok(wynik); };
      d.showModal();
    });
  }
  function odswiez() { return api('odswiez').then(function (r) { if (r && r.ok) pokaz(r.ok); }); }

  $('scanUsb').onclick = function () { szukaj(false); };
  $('scanLan').onclick = function () { szukaj(true); };
  $('ipForm').onsubmit = function (e) { e.preventDefault(); if ($('ip').value.trim()) polacz('ip', $('ip').value.trim()); };
  $('demo').onclick = function () { polacz('test', 'test'); };
  $('model').onchange = function () {
    var v = this.value.trim().toUpperCase(), m = Object.keys(modele).filter(function (x) { return x.toUpperCase() === v; })[0];
    if (!m) { this.value = stan.model || ''; return; }
    rob('model', m).then(function (r) { if (r) pokaz(r); });
  };
  $('model').onfocus = function () { this.select(); };
  $('refresh').onclick = function () { rob('odswiez').then(function (r) { if (r) pokaz(r); }); };
  $('backup').onclick = function () { rob('kopia').then(function (r) { if (r) { powiedz(T('doneBackup', { x: r.plik })); kopie(); } }); };
  $('unlock').onclick = function () { rob('odblokuj').then(function (r) { if (r) { powiedz(T('doneUnlock')); odswiez(); } }); };
  $('reset').onclick = function () {
    pytaj(T('resetTitle'), T(stan.inna ? 'canonText' : 'resetText'), T('reset'), 'pads').then(function (ok) {
      if (ok) rob('zeruj', true).then(function (r) { if (r) powiedz(T('doneReset')); odswiez(); });
    });
  };

  $('probe').onclick = function () {
    rob('zbadaj').then(function (l) {
      if (!l) return;
      var d = $('probes'), b = $('probeList'); b.textContent = ''; d.querySelector('p').textContent = T(l.length ? 'zbadajInfo' : 'zbadajNic');
      l.forEach(function (x) {
        var k = el('button', '', x.model + (x.modele.length > 1 ? ' +' + (x.modele.length - 1) : '')); k.type = 'button';
        k.appendChild(el('small', '', x.modele.slice(0, 14).join(', ') + (x.modele.length > 14 ? '…' : '')));
        k.appendChild(el('small', '', x.liczniki.map(function (c, i) { return T('counter', { n: i + 1 }) + ': ' + (c.procent == null ? c.surowy : c.procent + '%'); }).join(' · ')));
        k.onclick = function () { d.close(); rob('model', x.model).then(function (r) { if (r) pokaz(r); }); }; b.appendChild(k);
      });
      d.showModal();
    });
  };
  /* Szukanie licznika: trzy odczyty, między nimi czyszczenie. Okno znika na czas pracy, a przycisk wraca do tego samego kroku. */
  var krok = 0;
  function oknoLicznika(w) {
    var d = $('finds'), b = $('findList'); b.textContent = '';
    d.querySelector('p').textContent = w ? T(w.kandydaci.length ? 'licznikWynik' : 'licznikNic', { x: w.plik }) : krok ? T('licznikKrok', { n: krok }) : T('licznikInfo');
    $('findClean').hidden = !krok || !!w; $('findNext').hidden = !!w;
    if (w) w.kandydaci.forEach(function (k) {
      var r = el('div'); r.appendChild(el('b', '', '0x' + k.adres.toString(16).toUpperCase().padStart(2, '0') + ': ' + k.wartosci.join(' → ')));
      if (!k.rodziny.length) r.appendChild(el('small', '', T('licznikObcy')));
      k.rodziny.forEach(function (x) {
        var z = el('button', '', x.model + (x.modele.length > 1 ? ' +' + (x.modele.length - 1) : '')); z.type = 'button';
        z.appendChild(el('small', '', x.modele.slice(0, 14).join(', ') + (x.modele.length > 14 ? '…' : '')));
        z.onclick = function () { d.close(); rob('model', x.model).then(function (r) { if (r) pokaz(r); }); }; r.appendChild(z);
      });
      b.appendChild(r);
    });
    d.showModal();
  }
  $('find').onclick = function () { $('findClean').disabled = false; oknoLicznika(); };
  $('findClean').onclick = function () { $('finds').close(); rob('konserwuj', 'czyszczenie', '').then(function (r) { if (r) { $('findClean').disabled = true; oknoLicznika(); } }); };
  $('findNext').onclick = function () {
    $('finds').close();
    rob('licznik', !krok).then(function (r) { if (!r) return; krok = r.krok % 3; $('findClean').disabled = false; oknoLicznika(r.krok === 3 ? r : null); });
  };
  $('finds').onclick = function (e) { if (e.target === this || e.target.hasAttribute('data-no')) this.close(); };
  /* Śledzenie innego programu serwisowego. */
  var sladTrwa = false;
  function oknoSladu(w) {
    api('slad_stan').then(function (s) {
      var d = $('traces'), b = $('traceList'), hex = function (x) { return '0x' + x.toString(16).toUpperCase().padStart(2, '0'); }; b.textContent = ''; sladTrwa = s.trwa;
      d.querySelector('p').textContent = w ? T(w.drukarki.length || w.zmiany.length ? 'sladWynik' : 'sladPusto', { x: w.pliki.join(', ') }) : T(sladTrwa ? 'sladTrwa' : 'sladInfo') + (s.sterownik ? '' : ' ' + T(s.restart ? 'sladRestart' : 'sladBrak'));
      if (w) {
        w.drukarki.forEach(function (x) { b.appendChild(el('b', '', x.nazwa)); b.appendChild(el('pre', '', x.polecenia.slice(0, 300).join('\n'))); });
        if (w.zmiany.length) { b.appendChild(el('b', '', T('sladZmiany'))); b.appendChild(el('pre', '', w.zmiany.map(function (z) { return hex(z.adres) + ': ' + hex(z.przed) + ' → ' + hex(z.po); }).join('\n'))); }
      }
      $('traceGet').hidden = s.sterownik || s.restart || sladTrwa || !!w; $('traceGo').hidden = !!w; $('traceGo').textContent = sladTrwa ? 'Stop' : 'Start';
      d.showModal();
    });
  }
  $('trace').onclick = function () { oknoSladu(); };
  $('traceGet').onclick = function () { $('traces').close(); rob('slad_sterownik').then(function (r) { if (r) oknoSladu(); }); };
  $('traceGo').onclick = function () { $('traces').close(); var stop = sladTrwa; rob(stop ? 'slad_stop' : 'slad_start').then(function (r) { if (r) { oknoSladu(stop ? r : null); if (stop && stan) odswiez(); } }); };
  $('traces').onclick = function (e) { if (e.target === this || e.target.hasAttribute('data-no')) this.close(); };
  $('probes').onclick = function (e) { if (e.target === this || e.target.hasAttribute('data-no')) this.close(); };
  window.PakerInstrukcje.sort(function (a, b) { return a.marka.localeCompare(b.marka); }).forEach(function (x) {
    var i = document.documentElement.lang === 'pl' ? 0 : 1, d = el('details'), o = el('ol');
    d.appendChild(el('summary', '', x.marka + ' – ' + x.t[i])); x.k[i].forEach(function (t) { o.appendChild(el('li', '', t)); }); d.appendChild(o); $('guideList').appendChild(d);
  });
  /* Diagnoza usterek i kody błędów (wiedza.js). */
  var PL = document.documentElement.lang === 'pl' ? 0 : 1, grupa = 'laser';
  function kody(x) {
    var s = el('span', 'kody'), marka = /skanera/.test(x.n) ? 'Epson skaner' : /drukarki/.test(x.n) ? 'Epson' : '';
    String(x.v).split(', ').forEach(function (k) { var b = el('button', '', k); b.type = 'button'; b.onclick = function () { diagnoza(k, marka); }; s.appendChild(b); }); return s;
  }
  function stanKod(r) {
    var m = r.marka === 'Canon' && /^([0-9A-Z]{4})\b/.exec(r.blad || ''), s = $('state'); s.style.cursor = m ? 'pointer' : ''; s.style.textDecoration = m ? 'underline' : '';
    s.onclick = m ? function () { diagnoza(m[1], 'Canon'); } : null;
  }
  /* Małe rysunki kartek pokazujące objaw. */
  function rysunek(r) {
    var linie = function (k, w, x) { var s = '', i; for (i = 0; i < 7; i++) s += '<path d="M' + (x || 6) + ' ' + (9 + i * 7) + 'h' + (i % 3 === 2 ? 20 : 32) + '" stroke="' + (k || '#667') + '" stroke-width="' + (w || 2.4) + '"/>'; return s; }, T0 = linie();
    var p = { pion: T0 + '<path d="M14 0v58M31 0v58" stroke="#000" stroke-width="1.6"/>', bialepion: T0 + '<path d="M24 0v58" stroke="#fff" stroke-width="7"/>', powtorka: T0 + '<g fill="#000"><circle cx="36" cy="8" r="2.4"/><circle cx="36" cy="29" r="2.4"/><circle cx="36" cy="50" r="2.4"/></g>',
      tlo: '<path d="M0 0h44v58H0z" fill="#c9cbd0"/>' + T0, blady: linie('#cfd3da'), czarna: '<path d="M0 0h44v58H0z" fill="#111"/>', pusta: '', scieranie: T0 + '<path d="M8 20q14-8 26 2M10 38q12 8 24-2" stroke="#889" stroke-width="5" fill="none" opacity=".45"/>',
      duch: linie() + '<g transform="translate(3 4)" opacity=".3">' + T0 + '</g>', tyl: '<g opacity=".25">' + T0 + '</g><path d="M4 14h36M4 40h36" stroke="#777" stroke-width="4" opacity=".6"/>', kolory: linie('#12a5d8') + '<g transform="translate(1.6 1.4)" opacity=".7">' + linie('#d8308c') + '</g>',
      bok: '<g opacity=".25">' + T0 + '</g><path d="M6 9h14M6 16h14M6 23h14M6 30h14M6 37h14M6 44h14M6 51h14" stroke="#334" stroke-width="2.6"/>', poziom: T0 + '<path d="M0 12h44M0 31h44M0 50h44" stroke="#000" stroke-width="2.6"/>',
      przerwy: '<path d="M6 8h32v42H6z" fill="#456"/><path d="M6 14h32M6 21h32M6 33h32M6 44h32" stroke="#fff" stroke-width="1.4"/>', brakkoloru: '<path d="M6 8h8v42H6z" fill="#111"/><path d="M14 8h8v42h-8z" fill="#12a5d8"/><path d="M22 8h8v42h-8z" fill="none" stroke="#d8308c" stroke-dasharray="2 2"/><path d="M30 8h8v42h-8z" fill="#e8b800"/>',
      zanik: '<path d="M6 8h32v14H6z" fill="#d8308c"/><path d="M6 22h32v12H6z" fill="#d8308c" opacity=".45"/><path d="M6 34h32v16H6z" fill="#d8308c" opacity=".1"/>', smugi: T0 + '<path d="M0 6l12 3M44 26l-14 4M0 48l14-4" stroke="#223" stroke-width="3" opacity=".7"/>',
      schodki: '<path d="M14 4v9h3v9h-3v9h3v9h-3v9M28 4v9h3v9h-3v9h3v9h-3v9" stroke="#334" stroke-width="2.2" fill="none"/>', pasy: '<path d="M6 6h32v46H6z" fill="#9ab"/><path d="M6 16h32M6 28h32M6 40h32" stroke="#567" stroke-width="2.4"/>', krople: T0 + '<g fill="#145"><circle cx="13" cy="40" r="5"/><circle cx="29" cy="22" r="3.6"/><circle cx="33" cy="47" r="2"/></g>',
      kolory2: '<path d="M6 8h16v20H6z" fill="#2a7"/><path d="M22 8h16v20H22z" fill="#a4c"/><path d="M6 28h16v22H6z" fill="#e80"/><path d="M22 28h16v22H22z" fill="#38c"/>', krzywo: '<g transform="rotate(8 22 29)">' + T0 + '</g>', zgiecia: T0 + '<path d="M0 36l12-6 9 7 11-8 12 6" stroke="#778" stroke-width="1.6" fill="none"/>' };
    var z = { z0: '', z1: 'M4 46h14', z2: 'M14 30h16', z3: 'M26 12h14', z4: 'M8 40q-4-14 8-18' }, i = { dzwiek: 'M10 24h7l9-8v26l-9-8h-7zM31 22q5 7 0 14', prad: 'M25 8L13 32h9l-3 18 13-25h-9z', kabel: 'M22 50V24M14 24h16v-9H14zM18 15V8M26 15V8', wifi: 'M8 26q14-13 28 0M13 32q9-8 18 0M18 38q4-3 8 0M22 44v1', znaczki: 'M8 14l6 8M14 14l-6 8M20 14h8v8h-8zM34 14v8M8 34h7M20 30l8 8M28 30l-8 8M33 30q6 4 0 8', kaseta: 'M9 18h26v20H9zM14 38v5h16v-5M14 24h9' }, s;
    if (r in z) s = '<path d="M8 20h28v22H8zM12 20V8h20v12M12 42v8h20v-8" fill="none" stroke="#889" stroke-width="1.6"/>' + (z[r] ? '<path d="' + z[r] + '" stroke="#d33" stroke-width="4" fill="none" stroke-linecap="round"/>' : '<path d="M17 25l10 10M27 25L17 35" stroke="#d33" stroke-width="2.6"/>');
    else if (r in i) s = '<path d="' + i[r] + '" fill="none" stroke="#456" stroke-width="2" stroke-linejoin="round"/>'; else s = p[r] || '';
    var d = el('span'); d.innerHTML = '<svg viewBox="0 0 44 58" aria-hidden="true">' + s + '</svg>'; return d.firstChild;
  }
  function kartaKodu(k, kod) { var d = el('div', 'karta'); d.appendChild(el('b', '', k[0].replace(' skaner', PL ? ' scanner' : ' skaner') + ' · ' + T('diagKod', { x: kod }) + ': ' + k[2][PL])); d.appendChild(el('span', '', k[3][PL])); return d; }
  function pokazDiag(marka) {
    var q = $('diagQ').value.trim(), l = $('diagList'), t = $('diagTabs'); l.textContent = ''; t.textContent = '';
    ['laser', 'tusz', 'papier', 'inne', 'slady'].forEach(function (g) { var b = el('button', !q && g === grupa ? 'on' : '', T('g_' + g)); b.type = 'button'; b.onclick = function () { grupa = g; $('diagQ').value = ''; pokazDiag(); }; t.appendChild(b); });
    if (!q && grupa === 'slady') {
      var w = el('div', 'slady'), s = el('select'), n = el('input'), o = el('div'); n.type = 'number'; n.min = 10; n.max = 300; n.step = '0.5'; n.placeholder = 'mm'; n.setAttribute('aria-label', 'mm');
      window.PakerOdstepy.forEach(function (x, i) { var e = el('option', '', x.m[PL]); e.value = i; s.appendChild(e); });
      var licz = function () { o.textContent = ''; if (!+n.value) return; var r = window.PakerOdstep(+s.value, +n.value); if (!r.length) o.appendChild(el('p', 'muted', T('sladyNic'))); r.forEach(function (x) { var k = el('div', 'karta'); k.appendChild(el('b', '', x.c[PL])); k.appendChild(el('span', 'muted', x.mm + ' mm')); o.appendChild(k); }); };
      s.onchange = n.oninput = licz; l.appendChild(el('p', '', T('sladyInfo'))); w.appendChild(s); w.appendChild(n); l.appendChild(w); o.id = 'sladyWynik'; o.style.cssText = 'display:grid;gap:8px'; l.appendChild(o); return;
    }
    if (q) window.PakerKod(q, marka).forEach(function (k) { l.appendChild(kartaKodu(k, q.toUpperCase())); });
    var m = q.toLowerCase();
    window.PakerUsterki.forEach(function (u) {
      if (q ? m.length < 3 || (u.t[PL] + ' ' + u.p.map(function (x) { return x[PL]; }).join(' ')).toLowerCase().indexOf(m) < 0 : u.g !== grupa) return;
      var d = el('details'), h = el('summary'), o = el('ol'); h.appendChild(rysunek(u.r)); h.appendChild(el('span', '', u.t[PL])); d.appendChild(h); u.p.forEach(function (x) { o.appendChild(el('li', '', x[PL])); }); d.appendChild(o); l.appendChild(d);
    });
    if (!l.firstChild) l.appendChild(el('p', 'muted', T('diagNic')));
  }
  function diagnoza(kod, marka) { $('diagQ').value = kod || ''; pokazDiag(marka); if (!$('diags').open) $('diags').showModal(); }
  $('diagQ').placeholder = T('diagSzukaj'); $('diagQ').setAttribute('aria-label', T('diagSzukaj')); $('diagQ').oninput = function () { pokazDiag(); };
  $('diag').onclick = function () { diagnoza(); };

  /* Sterowniki w Windows i oprogramowanie drukarki. */
  var STRONY = { Epson: 'https://epson.com/support', Canon: 'https://www.canon-europe.com/support/', HP: 'https://support.hp.com/drivers', Samsung: 'https://support.hp.com/drivers', Brother: 'https://support.brother.com/', Xerox: 'https://www.support.xerox.com/', Lexmark: 'https://support.lexmark.com/', Ricoh: 'https://www.ricoh.com/support/', OKI: 'https://www.oki.com/', Pantum: 'https://www.pantum.com/', Kyocera: 'https://www.kyoceradocumentsolutions.com/', 'Konica Minolta': 'https://www.konicaminolta.com/' };
  function marka(t) { return Object.keys(STRONY).filter(function (m) { return new RegExp('\\b' + m + '\\b', 'i').test(t || ''); })[0]; }
  function guzik(gdzie, txt, fn, glowny) { var b = el('button', glowny ? 'primary' : '', txt); b.type = 'button'; b.onclick = fn; gdzie.appendChild(b); return b; }
  function pokazSoft(o, s) {
    var a = $('softActs'), l = $('softList'), t = []; a.textContent = ''; l.textContent = ''; $('softLab').hidden = $('softPass').hidden = true; $('softOk').checked = false; $('softPass').value = ''; $('softPass').placeholder = T('hpPass');
    if (!stan) t.push(T('softBrak')); else if (o) {
      var hp = o.marka === 'HP', nowa = o.nowa !== o.obecna && o.nowa, mozna = o.mozna && !/^(checking|downloading|installing)/i.test(o.stan) && (nowa || hp && /^(available|installReady)$/i.test(o.stan));
      if (o.obecna) t.push(T('softObecna', { x: o.obecna })); if (nowa) t.push(T('softNowa', { x: nowa })); if (o.stan === 'aktualna') t.push(T('softAktualna')); else if (hp && o.stan && o.stan !== 'idle') t.push(T('softPraca', { x: o.stan + (+o.postep ? ' ' + o.postep + '%' : '') }));
      if (!o.mozna && o.stan !== 'aktualna') t.push(T('softNie')); if (mozna) t.push(T('softUwaga'));
      $('softPass').hidden = !(hp && o.mozna); $('softLab').hidden = !mozna;
      if (hp && o.mozna) guzik(a, T('softSprawdz'), function () { aktualizuj('check'); });
      if (mozna) { var b = guzik(a, T('softInstaluj'), function () { aktualizuj('start'); }, true); b.disabled = true; $('softOk').onchange = function () { b.disabled = !this.checked; }; }
      var m = marka(o.marka); if (m) guzik(a, T('softStrona'), function () { api('link', STRONY[m]); });
    }
    $('softTxt').textContent = t.join('\n');
    (s || []).forEach(function (x) {
      var d = el('div', 'karta'), m = marka(x.n + ' ' + x.s + ' ' + x.p); d.appendChild(el('b', '', x.n)); d.appendChild(el('span', 'muted', [x.s, x.w, x.port, x.zadania ? T('softZadan', { n: x.zadania }) : ''].filter(Boolean).join(' · ')));
      if (m) { var a2 = el('div', 'acts'); guzik(a2, T('softStrona'), function () { api('link', STRONY[m]); }); d.appendChild(a2); } l.appendChild(d);
    });
    if (!(s || []).length) l.appendChild(el('p', 'muted', '–'));
    if (!$('softs').open) $('softs').showModal();
  }
  function otworzSoft() { return rob('sterowniki').then(function (s) { return (stan ? rob('oprogramowanie') : Promise.resolve(null)).then(function (o) { pokazSoft(o, s); }); }); }
  function aktualizuj(co) {
    var h = $('softPass').value; $('softs').close();
    rob('aktualizuj', co, h, co === 'start').then(function (r) { if (!r) return; if (co === 'start') powiedz(T('softWyslano')); else setTimeout(otworzSoft, 4000); });
  }
  $('soft').onclick = otworzSoft;

  /* Raport do pliku, w języku programu. */
  function raport() {
    var r = stan, w = [T('name') + ' by Paker', new Date().toLocaleString(document.documentElement.lang), ''], d = function (n, v) { if (v || v === 0) w.push(n + ': ' + v); };
    d(T('model'), (r.marka ? r.marka + ' ' : '') + (r.model || r.nazwa || '')); d(T('serial'), r.serial); d(T('firmware'), r.firmware); d(T('state'), $('state').textContent.trim()); d('–', $('note').hidden ? '' : $('note').textContent);
    var dzial = function (t, l) { if (l.length) w.push('', t, l.join('\n')); };
    dzial(T('waste'), r.liczniki.map(function (c, i) { return '  ' + T('counter', { n: i + 1 }) + ': ' + (c.procent == null ? c.surowy : (c.szacunek ? '≈ ' : '') + c.procent + '%' + (c.surowy == null ? '' : ' (' + c.surowy + ')')); }));
    dzial(T('ink'), r.tusze.map(function (t) { return '  ' + D(t.kolor) + ': ' + t.poziom + '%'; }));
    dzial(T('data'), (r.strony || []).map(function (x) { return '  ' + D(x.n) + ': ' + (typeof x.v === 'number' ? x.v : D(x.v)); }));
    return w.join('\n') + '\n';
  }
  $('report').onclick = function () { rob('raport', raport()).then(function (r) { if (r) powiedz(T('doneRaport', { x: r.plik })); }); };

  /* Strony testowe przez sterownik Windows. */
  function podajniki() {
    var t = $('tTray'); t.textContent = ''; var a = el('option', '', T('testAuto')); a.value = ''; t.appendChild(a);
    return api('podajniki', $('tPrn').value).then(function (r) { (r && r.ok || []).forEach(function (x) { var o = el('option', '', x); o.value = x; t.appendChild(o); }); });
  }
  $('tPrn').onchange = podajniki;
  $('tests').onclick = function () {
    rob('sterowniki').then(function (l) {
      if (!l) return; if (!l.length) { powiedz(T('testBrak'), true); return; }
      var s = $('tPrn'), szukany = stan && (stan.model || stan.nazwa || '').toLowerCase().replace(/^(epson|canon|hp|brother) /, ''); s.textContent = '';
      l.forEach(function (x) { var o = el('option', '', x.n); o.value = x.n; if (szukany && (x.n + ' ' + x.s).toLowerCase().indexOf(szukany) >= 0 && !s.dataset.jest) { o.selected = true; s.dataset.jest = 1; } s.appendChild(o); });
      delete s.dataset.jest; podajniki(); $('testd').showModal();
    });
  };
  function test(co) { var n = Math.max(1, Math.min(50, Math.round(+$('tN').value) || 1)); $('testd').close(); rob('drukuj', co, $('tPrn').value, n, $('tTray').value, T(co === 'kolor' ? 'testKolor' : 'testPapier')).then(function (r) { if (r) powiedz(T('doneTest')); }); }
  $('tKolor').onclick = function () { test('kolor'); }; $('tPapier').onclick = function () { test('papier'); };

  /* Pamięć EEPROM: podgląd i ręczny zapis. */
  function hex(n, d) { return ('000' + n.toString(16).toUpperCase()).slice(-d); }
  function pokazPamiec(m) {
    var w = []; for (var a = 0; a < 512; a += 16) { var r = []; for (var i = 0; i < 16; i++) r.push(m[a + i] == null ? '··' : hex(m[a + i], 2)); if (r.join('') !== new Array(17).join('··')) w.push(hex(a, 3) + '  ' + r.join(' ')); }
    $('memHex').textContent = w.join('\n'); $('mOk').checked = false; $('mGo').disabled = true; $('mB').value = ''; $('memd').showModal();
  }
  $('mOk').onchange = function () { $('mGo').disabled = !this.checked; };
  $('mem').onclick = function () { rob('pamiec').then(function (m) { if (m) pokazPamiec(m); }); };
  $('mGo').onclick = function () {
    var a = $('mA').value.trim().replace(/^0x/i, ''), n = /^[0-9a-f]{1,3}$/i.test(a) ? parseInt(a, 16) : -1; $('memd').close();
    rob('wpisz', n, $('mB').value, true).then(function (r) { if (r) { powiedz(T('doneEeprom', { a: r.przed, b: r.po })); odswiez(); } else kopie(); });
  };
  $('queue').onclick = function () { $('softs').close(); pytaj(T('kolejka'), T('kolejkaText'), T('kolejka'), false).then(function (ok) { if (ok) rob('kolejka', true).then(function (r) { if (r) powiedz(T('kolejkaOk')); }); }); };
  ['diags', 'softs'].forEach(function (i) { $(i).onclick = function (e) { if (e.target === this || e.target.hasAttribute('data-no')) this.close(); }; });
  $('guide').onclick = function () { $('guides').showModal(); };
  $('guides').onclick = function (e) { if (e.target === this || e.target.hasAttribute('data-no')) this.close(); };

  api('info').then(function (i) {
    var d = $('models'); i.modele.forEach(function (m) { modele[m.n] = m.z; var o = document.createElement('option'); o.value = m.n; d.appendChild(o); });
    $('trace').hidden = $('queue').hidden = i.system !== 'win32';
    document.documentElement.dataset.version = i.wersja; kopie();
    return api('wznow'); // po aktualizacji programu wraca ta sama drukarka
  }).then(function (c) { if (c && c.typ) { if (!cele.some(function (x) { return x.typ === c.typ && x.id === c.id; }) && c.typ !== 'test') cele.push(c); polacz(c.typ, c.id); } });
})();
