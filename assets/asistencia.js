/* Marcar clase con geolocalización (prototipo): el profesor solo puede iniciar o terminar una clase presencial
   si está dentro del radio de la sede. La distancia se simula con el selector de demo. Sin dependencias. */
(function () {
  if (window.__asistencia) return;
  window.__asistencia = true;
  var box = document.querySelector('[data-geo]');
  if (!box) return;
  var radio = Number(box.getAttribute('data-radio')) || 50;
  var q = function (s) { return box.querySelector(s); };
  var sel = q('[data-geo-sim]'), out = q('[data-geo-out]'), dist = q('[data-geo-dist]'), est = document.querySelector('[data-geo-estado]');
  var bIni = q('[data-geo-iniciar]'), bFin = q('[data-geo-terminar]'), bVer = q('[data-geo-verificar]'), ayuda = q('[data-geo-ayuda]');
  var log = document.querySelector('[data-geo-log]'), fila = document.querySelector('[data-geo-fila]');
  var verificado = false, iniciada = false, terminada = false;

  function toast(m) {
    var t = document.getElementById('wf-toast');
    if (!t) return;
    t.textContent = m; t.style.display = 'block';
    setTimeout(function () { t.style.display = 'none'; }, 3400);
  }
  function metros() { return Number(sel.value); }
  function texto(m) { return m >= 1000 ? (m / 1000).toFixed(1).replace('.', ',') + ' km' : m + ' m'; }
  function anotar(t, d) {
    if (!log) return;
    var li = document.createElement('li');
    li.className = 'is-done';
    li.innerHTML = '<span class="p-t"></span><span class="p-d"></span>';
    li.firstChild.textContent = t; li.lastChild.textContent = d;
    log.insertBefore(li, log.firstChild);
  }
  function estado(txt, cls) { if (est) { est.textContent = txt; est.className = 'badge badge-' + cls; } }
  function pintar() {
    var m = metros(), dentro = m <= radio;
    bIni.hidden = iniciada; bFin.hidden = !iniciada || terminada;
    if (!verificado) {
      out.className = 'cc-res'; out.textContent = 'Verifica tu ubicación para poder marcar la clase.';
      dist.hidden = true; bIni.setAttribute('aria-disabled', 'true'); bFin.setAttribute('aria-disabled', 'true');
      ayuda.hidden = true; return;
    }
    dist.hidden = false;
    dist.textContent = texto(m) + ' de la sede · radio permitido ' + radio + ' m';
    out.className = 'cc-res ' + (dentro ? 'is-ok' : 'is-bad');
    out.textContent = terminada ? 'Clase terminada: 2 horas registradas, pendientes de confirmar por Coordinación.'
      : dentro ? (iniciada ? 'Clase en curso. Para terminar debes seguir dentro de la sede.' : 'Estás dentro de la sede: ya puedes iniciar la clase.')
      : 'Estás a ' + texto(m) + ' de la sede: no puedes marcar desde aquí.';
    bIni.setAttribute('aria-disabled', dentro ? 'false' : 'true');
    bFin.setAttribute('aria-disabled', dentro ? 'false' : 'true');
    ayuda.hidden = dentro || terminada;
  }
  bVer.addEventListener('click', function () {
    verificado = true;
    anotar('Ubicación verificada', 'a ' + texto(metros()) + ' de la sede · ' + (metros() <= radio ? 'dentro del radio' : 'fuera del radio'));
    pintar();
  });
  sel.addEventListener('change', function () { if (verificado) { anotar('Ubicación verificada', 'a ' + texto(metros()) + ' de la sede'); } pintar(); });
  bIni.addEventListener('click', function () {
    if (bIni.getAttribute('aria-disabled') === 'true') { toast('Primero debes estar dentro de la sede y verificar tu ubicación.'); return; }
    iniciada = true; estado('En curso', 'navy');
    if (fila) fila.innerHTML = '<span class="badge badge-navy">En curso · inició 18:02</span>';
    anotar('Clase iniciada', '18:02 · a ' + texto(metros()) + ' de la sede · dentro de la ventana de 10 minutos');
    toast('Clase iniciada a las 18:02.'); pintar();
  });
  bFin.addEventListener('click', function () {
    if (bFin.getAttribute('aria-disabled') === 'true') { toast('Para terminar la clase debes estar dentro de la sede.'); return; }
    terminada = true; estado('Terminada · 2 h', 'ok');
    if (fila) fila.innerHTML = '<span class="badge badge-ok">Terminada · 2 h</span>';
    anotar('Clase terminada', '20:01 · 2 horas registradas · pasan a Coordinación para confirmar');
    toast('Clase terminada: 2 horas registradas.'); pintar();
  });
  pintar();
})();
