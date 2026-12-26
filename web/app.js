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
    $('state').textContent = r.gotowa == null ? D(r.stan) || '–' : zle ? (r.inna && D(r.blad)) || T('attention') : T('ready');
    $('state').title = [r.stan, D(r.blad)].filter(Boolean).join(' · '); $('state').className = zle ? 'bad' : '';
    $('badge').textContent = r.typ === 'test' ? T('sim') : T(r.typ); $('badge').className = r.typ === 'test' ? 'sim' : '';
    var n = r.inna ? (r.typ === 'canonserwis' && r.zerowanie ? T('exp') : '') : r.plyta && r.zerowanie ? T('plyta') : !r.model ? T('unknown') : r.wykryty && r.wykryty !== r.model && !r.pamiec ? T('e_inny_model', { x: r.wykryty }) : !r.pamiec && modele[r.model] ? T('locked') : !r.zerowanie ? T('noReset') : '';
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
    (r.strony || []).forEach(function (x) { var d = el('div'); d.appendChild(el('span', 'muted', D(x.n))); d.appendChild(el('b', '', typeof x.v === 'number' ? x.v.toLocaleString(document.documentElement.lang) : D(x.v))); da.appendChild(d); });
    var mb = $('maint'); mb.textContent = ''; $('maintBox').hidden = !(r.konserwacja || []).length;
    (r.konserwacja || []).forEach(function (k) { var b = el('button', '', T('op_' + k)); b.type = 'button'; b.onclick = function () { konserwuj(k); }; mb.appendChild(b); });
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
    var hp = stan.marka === 'HP', druk = k === 'dysze' || k === 'raport', pelne = k === 'plukanie' || k === 'tusz';
    pytaj(T('op_' + k), T(druk ? 'maintPaper' : pelne ? k + 'Text' : 'maintText') + (stan.typ === 'test' ? '' : ' ' + T('exp')), T('op_' + k), pelne && 'pelneZbiorniki', hp).then(function (ok) {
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
      d.querySelector('p').textContent = w ? T(w.drukarki.length || w.zmiany.length ? 'sladWynik' : 'sladPusto', { x: w.pliki.join(', ') }) : T(sladTrwa ? 'sladTrwa' : 'sladInfo') + (s.sterownik ? '' : ' ' + T('sladBrak'));
      if (w) {
        w.drukarki.forEach(function (x) { b.appendChild(el('b', '', x.nazwa)); b.appendChild(el('pre', '', x.polecenia.slice(0, 300).join('\n'))); });
        if (w.zmiany.length) { b.appendChild(el('b', '', T('sladZmiany'))); b.appendChild(el('pre', '', w.zmiany.map(function (z) { return hex(z.adres) + ': ' + hex(z.przed) + ' → ' + hex(z.po); }).join('\n'))); }
      }
      $('traceGet').hidden = s.sterownik || sladTrwa || !!w; $('traceGo').hidden = !!w; $('traceGo').textContent = sladTrwa ? 'Stop' : 'Start';
      d.showModal();
    });
  }
  $('trace').onclick = function () { oknoSladu(); };
  $('traceGet').onclick = function () { api('link', 'https://desowin.org/usbpcap/'); };
  $('traceGo').onclick = function () { $('traces').close(); var stop = sladTrwa; rob(stop ? 'slad_stop' : 'slad_start').then(function (r) { if (r) { oknoSladu(stop ? r : null); if (stop && stan) odswiez(); } }); };
  $('traces').onclick = function (e) { if (e.target === this || e.target.hasAttribute('data-no')) this.close(); };
  $('probes').onclick = function (e) { if (e.target === this || e.target.hasAttribute('data-no')) this.close(); };
  window.PakerInstrukcje.sort(function (a, b) { return a.marka.localeCompare(b.marka); }).forEach(function (x) {
    var i = document.documentElement.lang === 'pl' ? 0 : 1, d = el('details'), o = el('ol');
    d.appendChild(el('summary', '', x.marka + ' – ' + x.t[i])); x.k[i].forEach(function (t) { o.appendChild(el('li', '', t)); }); d.appendChild(o); $('guideList').appendChild(d);
  });
  $('guide').onclick = function () { $('guides').showModal(); };
  $('guides').onclick = function (e) { if (e.target === this || e.target.hasAttribute('data-no')) this.close(); };

  api('info').then(function (i) {
    var d = $('models'); i.modele.forEach(function (m) { modele[m.n] = m.z; var o = document.createElement('option'); o.value = m.n; d.appendChild(o); });
    $('trace').hidden = i.system !== 'win32';
    document.documentElement.dataset.version = i.wersja; kopie();
  });
})();
