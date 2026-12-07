/* Calculadora de tarifa del profesor (Detalle de candidato). Base por perfil + ajuste de sede + méritos.
   Los valores de la tabla son de ejemplo. Sin dependencias. */
(function () {
  var box = document.querySelector('[data-tar]');
  if (!box) return;
  function money(v) { return '$' + v.toFixed(2); }
  function opt(k) { var s = box.querySelector('[data-t="' + k + '"]'); return s.options[s.selectedIndex]; }
  function out(k) { return document.querySelector('[data-to="' + k + '"]'); }
  function calc() {
    var p = opt('perfil'), base = parseFloat(p.getAttribute('data-base')), max = parseFloat(p.getAttribute('data-max'));
    var sede = parseFloat(opt('sede').getAttribute('data-add')), sug = base + sede;
    ['titulo', 'cert', 'nivel', 'exp'].forEach(function (k) { sug += parseFloat(opt(k).getAttribute('data-add')); });
    max += sede; if (sug > max) sug = max;
    var tope = Math.min(sug + 0.75, max), ac = parseFloat(box.querySelector('[data-t-acordada]').value) || 0;
    out('sug').textContent = money(sug) + ' por hora';
    out('rango').textContent = 'de ' + money(sug) + ' a ' + money(tope) + ' por hora';
    var e = out('est'), ok = ac >= sug - 0.001 && ac <= tope + 0.001;
    e.className = 'badge badge-' + (ok ? 'ok' : (ac < sug ? 'warn' : 'bad'));
    e.textContent = money(ac) + (ok ? ' · dentro del rango' : (ac < sug ? ' · por debajo de la sugerida' : ' · fuera del rango: pasa a Dirección'));
  }
  box.addEventListener('input', calc); box.addEventListener('change', calc);
  calc();
})();
