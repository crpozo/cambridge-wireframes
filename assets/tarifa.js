/* Calculadora de tarifa del profesor (pay scale), en el expediente del candidato.
   Tarifa calificada = tarifa base de la tabla + bonificaciones marcadas.
   Negociable = calificada menos el porcentaje negociable. Virtual = presencial menos 10 %, con mínimo.
   La tabla depende de la sede y del perfil. Sin dependencias. */
(function () {
  var box = document.querySelector('[data-tar]');
  if (!box) return;
  var MIN_VIRTUAL = 5.00;
  /* base y criterios que cambian por tabla; el resto de valores está en el HTML (data-v) */
  var TABLAS = {
    'qv|cert': { base: 5.00, h1: ['Cada 2.400 horas con nosotros', 0.20], h2: ['Cada 4.800 horas con nosotros', 0.20], rend: 0.10 },
    'qv|nocert': { base: 6.00, h1: ['Cada 800 horas con nosotros', 0.15], h2: ['Cada 1.600 horas con nosotros', 0.20], rend: 0.10 },
    'qv|nativo': { base: 6.00, h1: ['Cada 800 horas con nosotros', 0.15], h2: ['Cada 1.600 horas con nosotros', 0.20], rend: 0.10 },
    'amb|cert': { base: 4.25, h1: ['Cada 2.400 horas con nosotros', 0.20], h2: ['Cada 4.800 horas con nosotros', 0.20], rend: 0.05 },
    'amb|nocert': { base: 4.25, h1: ['Cada 800 horas con nosotros', 0.15], h2: ['Cada 1.600 horas con nosotros', 0.20], rend: 0.05 },
    'amb|nativo': { base: 4.25, h1: ['Cada 800 horas con nosotros', 0.15], h2: ['Cada 1.600 horas con nosotros', 0.20], rend: 0.05 }
  };
  function q(s) { return box.querySelector(s); }
  function money(v) { return '$' + v.toFixed(2); }
  function out(k) { return document.querySelector('[data-to="' + k + '"]'); }
  function setCrit(key, label, val) {
    var c = q('[data-crit="' + key + '"]');
    if (!c) return;
    c.setAttribute('data-v', val);
    var l = c.parentNode.querySelector('[data-crit-label]'), v = c.parentNode.querySelector('[data-crit-val]');
    if (label && l) l.textContent = label;
    if (v) v.textContent = '+' + val.toFixed(2);
  }
  function tabla() {
    var t = TABLAS[q('[data-t="tabla"]').value + '|' + q('[data-t="perfil"]').value];
    q('[data-t="base"]').value = t.base.toFixed(2);
    setCrit('h1', t.h1[0], t.h1[1]); setCrit('h2', t.h2[0], t.h2[1]);
    setCrit('r1', null, t.rend); setCrit('r2', null, t.rend);
  }
  function calc() {
    var base = parseFloat(q('[data-t="base"]').value) || 0, bon = 0;
    [].forEach.call(box.querySelectorAll('[data-crit]'), function (c) { if (c.checked) bon += parseFloat(c.getAttribute('data-v')); });
    var total = base + bon, pct = parseFloat(q('[data-t="pct"]').value) || 0, neg = total * (1 - pct / 100);
    var on = parseFloat(q('[data-t-acordada]').value) || 0, vir = Math.max(on * 0.9, MIN_VIRTUAL);
    out('bon').textContent = money(bon);
    out('sug').textContent = money(total) + ' por hora';
    out('neg').textContent = money(neg) + ' por hora';
    out('vir').textContent = money(vir) + ' por hora' + (on * 0.9 < MIN_VIRTUAL ? ' · se aplica el mínimo' : '');
    var e = out('est'), ok = on >= neg - 0.005 && on <= total + 0.005;
    e.className = 'badge badge-' + (ok ? 'ok' : (on < neg ? 'warn' : 'bad'));
    e.textContent = ok ? 'Dentro de la tarifa calificada' : (on < neg ? 'Por debajo del valor negociable' : 'Sobre la tarifa calificada: requiere aprobación de Gerencia con motivo');
    var g = document.querySelector('[data-tar-ger]');
    if (g) g.hidden = !(on > total + 0.005);
  }
  box.addEventListener('change', function (ev) {
    var k = ev.target.getAttribute('data-t');
    if (k === 'tabla' || k === 'perfil') tabla();
    calc();
  });
  box.addEventListener('input', calc);
  var r = box.querySelector('[data-tar-reset]');
  if (r) r.addEventListener('click', function () {
    [].forEach.call(box.querySelectorAll('[data-crit]'), function (c) { c.checked = false; });
    q('[data-t="pct"]').value = '0'; tabla(); q('[data-t-acordada]').value = q('[data-t="base"]').value; calc();
  });
  tabla(); calc();
})();
