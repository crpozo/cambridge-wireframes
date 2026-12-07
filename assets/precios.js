/* Simulador de precio, margen y punto de equilibrio (Precios y márgenes). Datos de ejemplo. Sin dependencias. */
(function () {
  var box = document.querySelector('[data-pre]');
  if (!box) return;
  var def = {};
  box.querySelectorAll('[data-c]').forEach(function (el) { def[el.getAttribute('data-c')] = el.value; });
  function v(k) { if (k === 'prog') return 0; return parseFloat(box.querySelector('[data-c="' + k + '"]').value) || 0; }
  function money(x) { return (x < 0 ? '−$' : '$') + Math.abs(x).toFixed(2).replace(/\B(?=(\d{3})+(?!\d))/g, ','); }
  function set(k, t) { var e = box.querySelector('[data-o="' + k + '"]'); if (e) e.textContent = t; }
  function calc() {
    var gf = v('gf') / 100, h = v('horas'), tar = v('tarifa'), n = v('est'), pr = v('precio') * (1 - v('dcto') / 100), cl = v('clibro'), pl = v('plibro'), meta = v('meta') / 100;
    var icur = n * pr, ilib = n * pl, ing = icur + ilib, cprof = h * tar, clib = n * cl, fij = icur * gf, ut = ing - cprof - clib - fij;
    var mar = ing > 0 ? ut / ing : 0, porEst = pr * (1 - gf) + (pl - cl), pe = porEst > 0 ? Math.ceil(cprof / porEst) : 0;
    var den = n * (1 - gf - meta), psug = den > 0 ? (cprof - n * (pl - cl) + meta * n * pl) / den : 0;
    set('ing', money(ing)); set('icur', money(icur)); set('ilib', money(ilib)); set('cprof', money(cprof)); set('clib', money(clib)); set('fij', money(fij));
    set('ut', money(ut)); set('ut2', money(ut)); set('utd', ut >= 0 ? 'después de todos los costos' : 'el curso pierde dinero');
    set('mar', (mar * 100).toFixed(1) + '%'); set('mard', mar >= meta ? 'cumple el objetivo' : 'bajo el objetivo de ' + (meta * 100).toFixed(0) + ' %');
    set('pe', pe + (pe === 1 ? ' estudiante' : ' estudiantes')); set('ph', h > 0 ? money(pr / h) : '—');
    set('psug', den > 0 ? money(Math.ceil(psug / 5) * 5) + ' por estudiante' : 'no se alcanza con estos datos');
    var ml = pl > 0 ? (pl - cl) / pl * 100 : 0; set('mlib', ml.toFixed(1) + '% · ' + (ml >= 27 ? 'cumple el 27 %' : 'bajo el 27 %'));
    var pp = box.querySelector('[data-c="prog"]').value.split(',');
    set('pol', n >= 4 ? pp[0] + ' horas · curso regular' : n === 3 ? pp[1] + ' horas · sílabo reducido' : n === 2 ? pp[2] + ' horas · con aprobación de Gerencia' : 'no abre como grupo: one to one');
    var r = box.querySelector('[data-o="res"]'), ok = mar >= meta && n >= pe;
    r.className = 'badge badge-' + (ok ? 'ok' : (ut >= 0 ? 'warn' : 'bad'));
    r.textContent = ok ? 'Se puede ofrecer a este precio' : (ut >= 0 ? 'Deja utilidad, pero bajo el margen objetivo' : 'No cubre los costos');
  }
  box.addEventListener('input', calc);
  box.addEventListener('change', function (ev) {
    if (ev.target.getAttribute('data-c') === 'prog') box.querySelector('[data-c="horas"]').value = ev.target.value.split(',')[0];
    calc();
  });
  var rs = box.querySelector('[data-pre-reset]');
  if (rs) rs.addEventListener('click', function () { Object.keys(def).forEach(function (k) { box.querySelector('[data-c="' + k + '"]').value = def[k]; }); calc(); });
  calc();
})();
