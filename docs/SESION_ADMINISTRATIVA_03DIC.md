# Sesión administrativa · 3 dic 2026

Revisión de los procesos de Administración (talento humano, contratación docente, precios, inventario, presupuestos e indexados) con Administración, Coordinación Académica y Orkesta. Resumen sin datos personales: la grabación y la transcripción no se suben al repo.

Fuente: notas y transcripción de la reunión. El video no se pudo revisar desde el entorno de trabajo (ver "Pendientes").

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

## Supuestos (por validar con el cliente)

- Valores de la calculadora de tarifa: bases por perfil, ajuste por sede y méritos son de ejemplo.
- Fórmula de indexados: parte del profesor (horas × tarifa ÷ estudiantes del curso) más un porcentaje de administración del 20 % sobre lo que cobró la sede que vendió.
- Política de apertura: 60 horas con 4 o más estudiantes, 52 con 3, 44 con 2.
- Gastos fijos por modalidad: 12 % presencial, 5 % virtual, 8 % en la empresa; deben salir de los centros de costo de Dora.
- Aceptar el contrato en el portal equivale a la firma. Si se requiere firma electrónica con un proveedor externo, queda por definir.
- Horas extras: tipos suplementaria y extraordinaria; el valor lo calcula Contabilidad.
- Todos los nombres, montos y cursos son ficticios.

## Migración

Deben conservarse los adjuntos en PDF de TeamDesk: expedientes de profesores y colaboradores, contratos de estudiantes y facturas. Ya consta en `docs/REQUERIMIENTO_API_TEAMDESK.md`.

## Pendientes

- Recibir de Administración las tablas de precios, costos y presupuestos.
- Validar con Coordinación Académica el flujo de contratación y el contrato por curso.
- Revisar el video de la sesión: el enlace de Drive no es accesible desde el entorno de trabajo.
- Temas que no son de la plataforma: cronograma de entregas y facturación del proyecto, y propuesta de rediseño del sitio web.
