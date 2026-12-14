# Control de gastos y aprobaciones (video del 14 dic)

Administración envió un video de dos minutos con el portal que hoy usa para controlar gastos. Es un desarrollo interno sobre su cuenta de Google que solo abre con correo institucional (por eso no se pudo ver desde fuera). El video y sus capturas no se suben al repo; los datos del prototipo son de ejemplo.

## Qué es hoy

Un portal web, piloto en Marketing, donde se ven los gastos por aprobar y los que se van consumiendo en el mes. Las solicitudes llegan por correo o se registran a mano, y se aprueban respondiendo el correo o desde el portal; las dos vías quedan sincronizadas.

| Bloque del portal | Qué muestra |
|---|---|
| Cabecera | Cuántos gastos hay por aprobar y cuatro cifras: monto pendiente, aprobado del mes, recurrente al mes y gastos sin comprobante |
| Gasto mensual | Anillo del gasto del mes con cuatro cortes (categoría, comercio, área, tarjeta), selector de mes y barras de los últimos seis meses |
| Por aprobar | Tarjeta por solicitud con monto, moneda, periodicidad y botones Aprobar y Denegar |
| Detalle de la solicitud | Concepto, periodicidad, área, responsable, justificación, tarjeta, cuenta del servicio, próximo cobro, soporte, por dónde llegó, cuándo se recibió y comentario opcional |
| Historial | Todos, aprobados, pagados y denegados, con buscador; cada gasto con comercio, últimos dígitos de la tarjeta, fecha, área, quién aprobó y por qué vía (portal o correo), monto y estado |
| Renovaciones | Una tarjeta por servicio recurrente: próxima fecha, monto y periodicidad (mensual, mensual por consumo, trimestral, anual, único) |

## Qué necesita Administración

- Un control de gasto más claro, sin tantas matrices ni enlaces sueltos.
- Que cualquier área pueda hacer solicitudes de gasto.
- Aprobar o denegar desde la plataforma o por correo, con el mismo resultado.
- Ver el historial de compras, la tarjeta o el método de pago de cada una y las renovaciones mensuales, trimestrales y anuales.
- Lo mismo para todas las áreas (académica, administrativa, comercial y marketing), no solo Marketing.

## Dónde vive en el prototipo

`Presupuestos.html` → pestaña **Control de gastos** (`_pr_gas` en el generador), marcada "Requerimiento · 14 dic · alcance por validar" dentro de una pantalla que ya es propuesta fuera del alcance del contrato.

| Necesidad | En la plataforma |
|---|---|
| Cifras de cabecera | Franja de resumen que cambia con los filtros |
| Gasto mensual por corte | Tarjeta "Gasto del mes" con vistas por categoría, comercio, área y forma de pago |
| Por aprobar e historial | Una sola tabla con filtros por área, estado, periodicidad, comprobante y vía de llegada; Aprobar y Denegar en la fila |
| Detalle | Tarjeta con los mismos campos del portal más el rubro del presupuesto y su disponible |
| Renovaciones | Tabla "Renovaciones que vienen" con aviso previo a quien aprueba |
| Solicitud desde cualquier área | Formulario "Nueva solicitud de gasto" con área, sede, comercio, categoría, monto, moneda, periodicidad, forma de pago, rubro y respaldo |

## Lo que agrega la plataforma

- Cada gasto aprobado suma al ejecutado de su rubro del presupuesto, así el tope y el gasto real están en el mismo lugar.
- Los gastos sin comprobante quedan marcados hasta que se adjunte el respaldo.
- Queda en la auditoría quién pidió, quién aprobó o denegó, cuándo y por qué vía.

## Por confirmar

- **Aprobación por correo**: depende de leer el buzón institucional o de un enlace firmado en el correo. Está "Por validar" y debe cotizarse aparte.
- Quién aprueba por área y desde qué monto sube a Gerencia.
- Si la lectura automática de los correos de cobro de los proveedores (como hace el piloto) se quiere mantener, o basta con el registro manual.
- Si este control reemplaza a la pestaña Solicitudes (presupuesto anual por actividad) o conviven: hoy conviven, una planifica el año y la otra aprueba cada gasto.
