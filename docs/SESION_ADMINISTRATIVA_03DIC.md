# Sesión administrativa · 3 dic 2026

Revisión de los procesos de Administración (talento humano, contratación docente, precios, inventario, presupuestos e indexados) con Administración, Coordinación Académica y Orkesta. Resumen sin datos personales: la grabación y la transcripción no se suben al repo.

Fuente: notas, transcripción y video de la reunión (1 h 48 min, revisado cuadro por segundo: 578 pantallas distintas). El video y sus capturas no se suben al repo.

## Qué se pidió y dónde vive

| Tema | Qué pasa hoy | Qué se modeló | Pantalla |
|---|---|---|---|
| Horas extras | Formulario externo; Ambato reporta en papel y PDF; Contabilidad cuenta a mano | El colaborador registra con el QR de la sede, Administración aprueba y Contabilidad recibe el reporte del mes (la hora la calcula y paga Contabilidad en Dora) | `HorasExtras.html` (propuesta) |
| Fichas de colaboradores | Módulo de empleados de TeamDesk, exportable | Listado de colaboradores y ex colaboradores con cargo, sede y horario habitual | `HorasExtras.html` → Colaboradores (propuesta) |
| Calculadora de tarifa docente | Calculadora externa; la tarifa se vuelve a digitar en TeamDesk | Calculadora dentro del expediente: perfil (no certificado, certificado, nativo), sede, título, certificación, nivel y experiencia → tarifa sugerida y rango de negociación; la tarifa aprobada pasa sola a la ficha y a los contratos | `DetalleCandidato.html` → Calculadora de tarifa, `assets/tarifa.js` |
| La contratación empieza con la ficha | La ficha se crea al final; si el proceso se detiene no queda registro y otra sede no se entera | Ficha del candidato desde el inicio, con hoja de vida y antecedentes penales obligatorios; historial de quienes no siguieron, con motivo, visible para todas las sedes | `NuevoCandidato.html`, `ContratacionProfesores.html` → Historial entre sedes |
| Llamadas de referencia | Formato sin seguimiento | Cada referencia con fecha, quién llamó y resultado | `DetalleCandidato.html` |
| Rúbrica de clase demostrativa, inducción y desvinculación | Formatos y checklists en Drive | Ya estaban modelados | `DetalleCandidato.html`, `ContratacionProfesores.html` |
| Contrato docente por curso | Se imprime y se firma a mano; uno por cada curso | Se genera al asignar el curso con sus datos; el profesor lo acepta en su portal; recordatorios y aviso al coordinador; sin aceptación las sesiones quedan retenidas | `ContratosDocente.html` |
| Cambio de tarifa | Cualquiera con permiso la cambia y nadie se entera | Pasa por aprobación y avisa por correo | `FichaProfesor.html` |
| Asistencia del profesor | Reloj y hojas; Ambato en Excel | Marcación con ventana de 10 minutos y alertas al coordinador (contrato sin aceptar, clases sin marcar, días sin tomar lista) | `MarcarClase.html` → Alertas |
| Payment sheet | Automática en Quito y Valle, Excel en Ambato | Ya estaba modelada para todas las sedes, con Teacher of the Month +5 % | `PaymentSheet.html` |
| Estados del profesor | Activo, inactivo y former | Activo, Inactivo (sin cursos hasta 3 meses) y Anterior | `Profesores.html` |
| Notas de crédito | Varias notas por un mismo cambio, sin justificación | Justificación obligatoria y una sola nota por factura y causal; en el cambio de modalidad solo por la diferencia | `NotaCredito.html` |
| Devolución o cambio de libros | Ajuste manual del inventario | El libro devuelto vuelve solo al stock y la licencia sale | `Inventario.html`, `NotaCredito.html` |
| Mercadería y gift cards | Tablas de Excel aparte | Entran al mismo inventario | `Inventario.html` → Mercadería |
| Recetas de material | El sistema deja vender un libro que no corresponde al programa | Receta por programa y nivel: libro, formato y qué pasa si no hay stock; la venta solo ofrece el libro de la receta | `Programas.html` → Recetas de material |
| Margen de libros | Cruce en Excel con los costos de Contabilidad | Costo, precio, margen y alerta bajo el 27 % | `PreciosMargenes.html` → Margen de libros |
| Rentabilidad y punto de equilibrio | Simulador en Excel | Margen por curso y estudiantes necesarios para cubrir el costo | `PreciosMargenes.html` → Rentabilidad por curso |
| Cotización de ofertas corporativas | Cálculo manual con datos dispersos | Simulador: horas, tarifa, estudiantes, precio, libro, gastos fijos por modalidad y margen objetivo | `PreciosMargenes.html` → Simulador de precio, `assets/precios.js` |
| Política de horas mínimas | Tabla interna | Horas del curso según los estudiantes que pagan y autorización para abrir con menos | `PreciosMargenes.html` → Apertura de cursos |
| Tabla de precios | Una tabla por área | Una sola tabla con el precio por hora | `PreciosMargenes.html` → Tabla de precios |
| Indexados entre sedes | Dos días de trabajo en Excel, entrando curso por curso | Las dos tablas (lo que cobramos y lo que nos cobran) y el saldo se arman solos | `IndexadosSedes.html` |
| Presupuestos | Matrices de Excel distintas por área | Rubros con tope, ejecutado y solicitudes con aprobación | `Presupuestos.html` (propuesta) |
| Compromisos de reuniones e informes anuales | Herramienta externa de actas, sin seguimiento | Compromisos con responsable, fecha y recordatorios; informes de fin de año por área | `Presupuestos.html` (propuesta) |
| Contrato del estudiante | No siempre se carga | Ya estaba: aceptación electrónica obligatoria al confirmar la matrícula | `NuevaVenta.html` |
| Facturación y notas de crédito | Administración interviene | Ya estaba: Dora factura y Contabilidad es responsable | `Dora.html`, `EnviosSRI.html` |

## Fuera del alcance del contrato

Se modelaron como propuesta, con su etiqueta: personal y horas extras, presupuestos, compromisos e informes. Deben cotizarse aparte.

Con etiqueta "Requerimiento · 3 dic · alcance por validar": el simulador de precio.

## Lo que mostró el video (herramientas actuales y cómo quedó en el prototipo)

| Herramienta actual | Qué se vio | Cómo quedó |
|---|---|---|
| Calculadora de pay scale (sitio interno de Coordinación) | Tres perfiles (certificado, no certificado, nativo); criterios con valor por hora (título, certificados internacionales, experiencia y horas con Cambridge, rendimiento interno); tarifa base; total = base + bonificaciones; negociable 0, 5 o 10 % menos; tarifa virtual = presencial menos 10 %, mínimo $5; excepción aprobada por Gerencia con motivo; elabora Académico, revisa el administrador de la sede, aprueba Dirección Administrativa. Ambato tiene su propia tabla | `DetalleCandidato.html` → Calculadora de tarifa (pay scale), `assets/tarifa.js`, con la misma estructura y valores de la tabla de certificados de Quito y Valle |
| Manual de contratación (MP-ACD-CSP-SGC-001) | 14 pasos con ejecutante y aprobador; MOCK solo si no hay certificado o tiene más de 2 años; mínimo B2; sin aprobación final el pago queda retenido | Ya coincidía con `ETAPAS_CONTRATACION`; se agregó el aviso de pago retenido |
| Checklists de ingreso (hoja de ruta) y de finalización | Tres áreas: Coordinación Académica, Asistencia Académica y Coordinación Administrativa, con firma | `ContratacionProfesores.html` → Hoja de ruta de inducción y Finalización de contrato, con las tareas reales por área |
| Contrato civil por proyecto | Variables: profesional, plazo, fechas, proyecto e ID, horas; anexo de responsabilidades New Edge | `ContratosDocente.html` (sin cambios) |
| Hoja de horas extras (formulario) | Fecha, inicio, fin, quién autoriza, actividad, horario habitual, día y duración calculados, visto bueno manual; en el presupuesto se separan con recargo del 50 % y del 100 % | `HorasExtras.html`: día y duración calculados; reporte por recargo 50 % y 100 % |
| Registro mensual de pago a docentes | Horas × valor hora, retención según régimen (general 10 %, negocio popular 0 %), tipo de comprobante, cuadre de hojas según el sistema contra hojas revisadas | `PaymentSheet.html` → Cómo se calcula |
| Tabla de precios 2026 | Por programa, modalidad, horario y sede: precio del módulo, horas sincrónicas, precio por hora, inscripción, material por nivel, total con material, one to one (tarifa × horas) | `PreciosMargenes.html` → Tabla de precios, con los precios publicados |
| Política de horas | Adultos presencial 60 / 52 / 46; adultos virtual 46 / 38 / 34; Kids y Eaglets 80 / 70 / 60 (4 o más, 3 y 2 estudiantes) | `PreciosMargenes.html` → Apertura de cursos y Simulador (`assets/precios.js`) |
| Nuevos precios de libros | Margen = (precio − costo del proveedor) ÷ precio; nuevo precio para llegar al 27 %, redondeado a 25 centavos | `PreciosMargenes.html` → Margen de libros (columnas Nuevo precio e Incremento) |
| Informe de indexados (Excel por año y corte) | A cancelar = tarifa del profesor × horas ÷ estudiantes del curso + 20 % de lo cobrado por la sede que vendió; subtotal por sede; el indexado se matricula otra vez con 100 % de descuento y un profesor genérico; vistas activos, inactivos y por cruzar | `IndexadosSedes.html`: fórmula confirmada, columna Cruce y filtro "Por cruzar" |
| Solicitud de presupuesto por área | Área, periodicidad, tipo de actividad, actividad, descripción, justificación, mes, frecuencia, cantidad, monto, total, respaldo; indicador = ejecutado ÷ aprobado | `Presupuestos.html` → Solicitudes (formulario con esos campos) |
| Presupuesto de marketing y presupuesto anual | Plan contra ejecutado por rubro y mes, con registro de gastos por proyecto; flujo de caja mensual por grupos de egreso | `Presupuestos.html` → Presupuesto (indicador de ejecución y registro de gastos) |
| Herramienta de actas e informes | Actas con estados borrador, documento de trabajo y publicada; compromisos con varios responsables y marca de vencido; informes de gestión por área, sede y año, con vistos buenos y control de cambios | `Presupuestos.html` → Compromisos de reuniones e Informes de fin de año |

## Supuestos (por validar con el cliente)

- Calculadora de tarifa: las tablas de No certificado, Nativo y Ambato solo se vieron en parte (base $6 y bonos por 800 y 1.600 horas en una; base $4.25 y rendimiento $0.05 en Ambato).
- Costos del proveedor de libros: son de ejemplo; los reales no se publican.
- Política de horas de New Edge (56 o 52 horas sincrónicas, la tabla no coincide con su nota) y de Teens presencial.
- One to one en Ambato.
- Gastos fijos por modalidad: 12 % presencial, 5 % virtual, 8 % en la empresa; deben salir de los centros de costo de Dora.
- Aceptar el contrato en el portal equivale a la firma. Si se requiere firma electrónica con un proveedor externo, queda por definir.
- Horas extras: el valor lo calcula Contabilidad.
- Todos los nombres, montos por persona y cursos son ficticios.

## Dudas del video resueltas por Orkesta (inferidas de los datos; confirmar con Administración)

- **Simulador de Excel con precios menores**: cada precio es el de la tabla 2026 menos 25 % (262 → 196,50; 239 → 179,25; 218 → 163,50; 193 → 144,75), que es el descuento máximo visto en las matrículas. Es el peor caso: cuántos estudiantes hacen falta para pagar al profesor aun con el descuento máximo. La columna "precio × 4" es el ingreso del grupo mínimo que recibe las horas completas (4 estudiantes); la siguiente lo multiplica por los estudiantes ingresados. En la plataforma: campo "Descuento (%)" en el simulador.
- **Tarifa del profesor en indexados**: se usa la tarifa de la modalidad del curso. El caso cotejado en pantalla (ficha 6,25; informe 5,62) es exactamente la tarifa virtual, 10 % menos que la presencial, y casi todos los indexados son virtuales.
- **Total de la solicitud de presupuesto**: cantidad × monto × veces al año (anual 1, trimestral 4, mensual 12). La fila mensual de 25 con total 300 lo cumple; la fila de cumpleaños (45 × 5 = 225, marcada mensual) usa como cantidad el total del año, que es la inconsistencia que la plataforma elimina al calcular siempre igual.

## Pregunta abierta

- Umbral del semáforo de ejecución del presupuesto.

## Migración

Deben conservarse los adjuntos en PDF de TeamDesk: expedientes de profesores y colaboradores, contratos de estudiantes y facturas. Ya consta en `docs/REQUERIMIENTO_API_TEAMDESK.md`.

## Pendientes

- Recibir de Administración las tablas de precios, costos y presupuestos.
- Validar con Coordinación Académica el flujo de contratación y el contrato por curso.
- Temas que no son de la plataforma: cronograma de entregas y facturación del proyecto, y propuesta de rediseño del sitio web.
