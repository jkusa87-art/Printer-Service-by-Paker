/* Most do programu (pywebview). Ładowany przed wspólnymi plikami Paker, żeby widziały program, a nie stronę. */
(function () {
  'use strict';
  var gotowe = new Promise(function (ok) {
    if (window.pywebview && window.pywebview.api && window.pywebview.api.info) ok();
    else window.addEventListener('pywebviewready', function () { ok(); });
  });
  window.pakerApi = function (nazwa) {
    var a = Array.prototype.slice.call(arguments, 1);
    return gotowe.then(function () { return window.pywebview.api[nazwa].apply(window.pywebview.api, a); });
  };
  window.PakerHost = { postMessage: function (m) { try { var o = JSON.parse(m); if (o.cmd === 'link') window.pakerApi('link', o.url); } catch (e) { /* obcy komunikat */ } } };
  window.pakerFolder = function (co) { return window.pakerApi('folder', co).then(function (s) { document.dispatchEvent(new Event('paker-folder')); return s; }); };
})();
