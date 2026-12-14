# Respaldos administrativos · entrega del 14 dic 2026

Fuente: carpeta de respaldos que envió Administración después de la sesión del 3 dic ("para evitar tanto documento suelto en Drive") y el análisis de costos solicitado. Los archivos originales tienen datos reales (nómina, cédulas, estudiantes, costos del proveedor) y **no se suben al repo**. Aquí queda solo la estructura de cada documento y dónde vive en la plataforma. Todos los datos del prototipo son ficticios; los precios de venta al público sí son los de la lista 2026.

## Qué llegó y dónde vive

| Documento | Qué contiene | Dónde vive | Estado |
|---|---|---|---|
| Precios 2026 y análisis de costo (Quito/Valle, Ambato, simulador de $ hora por programa) | Tabla de precios por programa, modalidad y horario con texto, ISBN, horas sincrónicas y asíncronas, inscripción, material, política de horas y one to one; simulador con el precio menos 25 % | `PreciosMargenes.html` → Tabla de precios, Apertura de cursos y Simulador de precio | Ya estaba (video del 3 dic); se confirmó contra el archivo |
| Nuevos precios de libros 2026 | Código (ISBN), producto, costo del proveedor, PVP actual, margen anterior, nuevo PVP, margen actual, incremento; libros nuevos sin PVP anterior | `PreciosMargenes.html` → Margen de libros | Ya estaba; se agregó margen anterior/nuevo y libros nuevos. Costos de ejemplo |
| Nuevos precios de servicios 2026 (Quito-Valle y Ambato) | Código, servicio, precio, IVA, grupo, % de incremento, nuevo precio redondeado, incremento real, precio por hora anterior y nuevo | `PreciosMargenes.html` → **Servicios 2026** (nuevo) | Agregado |
| Presupuesto 2026 | Flujo de caja mes a mes: saldo inicial, ingresos, egresos por grupo (salarios, gastos comerciales, summer camp, eventos académicos, gastos administrativos, suministros), flujo operativo, no operativos, flujo neto y acumulado; hoja de nómina por persona | `Presupuestos.html` → **Flujo de caja anual** (nuevo) | Agregado con montos de ejemplo. La nómina por persona no se modela en pantalla |
| Informe de indexados 2026 | Por estudiante: curso de origen y curso que dicta, docente, indexados ÷ estudiantes del curso, valor hora, horas, valor del curso, % docente, 20 % de comisión y a cancelar; hojas de indexados por cruzar por sede | `IndexadosSedes.html` | Ya estaba; la fórmula del archivo coincide |
| Formulario de horas extras (respuestas y hojas por mes) | Trabajador, sede, día, desde, hasta, aprobado por, trabajo realizado, horario ordinario, día de la semana, cálculo de horas y observaciones de Contabilidad | `HorasExtras.html` | Ya estaba; se agregó la observación de Contabilidad |
| Solicitud de permiso, licencia o justificación (SGC-SPLJ) | Asunto, motivo con su respaldo, horas o días, reemplazo, forma de descuento, procede / no procede, firmas de Gerencia General y Administración | `HorasExtras.html` → **Permisos y licencias** (nuevo) | Agregado como requerimiento, alcance por validar |
| Listado de colaboradores | Edad, foto, cumpleaños, nombre, cédula, sede, cargo, celular, nómina y presencial; resumen por sede | `HorasExtras.html` → Colaboradores | Ficha ampliada |
| Ejemplo de acta (herramienta de actas e informes) | Datos del acta, asistentes con asistencia, temas tratados (objetivo, temas, acuerdos, observaciones, próximos pasos, conclusión) y compromisos con responsable, fecha y recursos aprobados | `Presupuestos.html` → Compromisos de reuniones | Estructura ampliada |
| Ejemplo de informe de gestión | Objetivos, resumen ejecutivo, hitos, avance de proyectos, indicadores (población, comparativo anual, deserción, causas de retiro, satisfacción, reclamos, capacitaciones), plan de mejora y conclusiones | `Presupuestos.html` → Informes de fin de año | Indicadores agregados |
| Ejemplo de nota de crédito (PDF y XML) | Comprobante que modifica, razón de modificación, ítem de servicios educativos, estudiante y comentario | `NotaCredito.html`, `EnviosSRI.html` | Ya cubierto; la emite Dora |
| Manual de contratación, checklist de hoja de ruta y de finalización de contrato | Etapas, tareas por área | `ContratacionProfesores.html`, `FichaProfesor.html` | Ya estaba |
| Banco de preguntas, informe de entrevista, formato de llamada de referencia | Áreas de la entrevista; preguntas de la referencia | `DetalleCandidato.html` | Preguntas de la referencia y banco agregados |
| Formato de evaluación y rúbrica de clase demostrativa | 6 aspectos de 1 a 5; mínimo 21 de 30 para continuar | `DetalleCandidato.html` | Corregido el mínimo (antes 3.5 de promedio, que es lo mismo) |
| Contrato de servicios docentes 2026 | Plazo, adendas, obligaciones, honorarios (factura en los cinco primeros días; no se pagan inasistencias con reemplazo ni horas recortadas), aviso de diez días, cláusulas fijas | `ContratosDocente.html` → Reglas y recordatorios | Reglas agregadas |
| Responsabilidades docentes New Edge y autoevaluación | Seis ámbitos y checklist | `ContratosDocente.html` → **Responsabilidades docentes** (nuevo) | Agregado |
| Diseño de metodología de Dirección Académica | Marco metodológico (MCER, New Edge) | Documento de referencia; no genera pantalla | Sin cambios |
| Hojas de pago docentes de junio y horas totales | Una hoja por curso (registro diario, estudiantes) y consolidado: tipo de curso, horas, tarifa, total, horas con que empieza el mes, horas restantes y factura | `PaymentSheet.html` → **Hoja del profesor por curso** (nuevo) | Agregado |
| Export de inventario | Listado del inventario del sistema actual | `Inventario.html` | El archivo no se pudo leer (hoja sin filas legibles) |

## Dudas del video que el archivo resuelve

- **Simulador de Excel**: el precio es el de la tabla 2026 menos 25 % (confirmado en las fórmulas). La columna "estudiantes" es costo del profesor del curso ÷ precio con descuento: los estudiantes que cubren al profesor. Otra columna multiplica el precio por 4 y luego por 5 estudiantes; su lectura sigue sin confirmar.
- **Indexados**: a cancelar = (indexados ÷ estudiantes del curso) × valor hora del docente × horas + 20 % del valor que cobró la sede que vendió.
- **Incremento de precios**: 4 % o 3 % según el servicio en Quito y Valle, 2 % en Ambato; Administración redondea; los exámenes internacionales ya estaban actualizados.

## Lo que faltó en la entrega

- El PDF del pay scale de profesores certificados llegó dañado dentro del comprimido.
- El documento de accesos a la herramienta de actas no vino: solo llegó el archivo temporal de Word. Cuando llegue, las credenciales no se guardan en el repo.

## Preguntas abiertas

1. Permisos y licencias: ¿entra al alcance o se cotiza aparte? ¿Quién decide la forma de descuento, Gerencia o Administración?
2. Flujo de caja anual: ¿la plataforma debe proyectar la nómina por persona o solo recibir el total de Contabilidad?
3. One to one en Ambato: la lista de servicios y la tabla de precios no coinciden en el valor por hora.
4. ¿Qué significa la columna "precio × 4" del simulador?

## Segunda tanda (14 dic, tarde)

| Respaldo | Qué muestra | Dónde vive |
|---|---|---|
| Formulario de registro de horas extra (Google Forms) | Sede, trabajador, día de la semana, horario ordinario (catálogo, incluye sábado de jornada ordinaria), día, desde, hasta, aprobado por y trabajo realizado. Reglas: se registra el mismo día, Administración verifica, es personal e intransferible | `HorasExtras.html` → Registro por QR: el formulario usa los mismos campos y nombres |
| Documentos obligatorios del repositorio del docente | Título, cédula, antecedentes penales, pay scale firmado, RUC, hoja de vida, certificaciones, resultado del mock y demo class; los sube Coordinación Académica al crear el profesor, ya con las aprobaciones | `DetalleCandidato.html` → Documentos habilitantes (se agregaron certificaciones y clase demostrativa) y `DOCS_HABILITANTES` |
| Lista y detalle de notas de crédito del sistema anterior | Número, estado, fecha, cliente con CI/RUC, dirección, teléfono y correo, comentario, subtotal, total, pagado, estudiante y XML; detalle con factura que modifica e ítems | `Facturas.html` → Notas de crédito: qué guarda cada nota, cómo se traducen los comentarios históricos a las tres causales y migración de consulta |
| Ingreso y salida manual de inventario | Fecha, acción, proveedor, comisión, notas (número de factura), documento, ítems con cantidad y precio, totales, número IM-año-mes-secuencia, libros pendientes y auditoría | `Movimientos.html` → Movimientos: formulario "Ingreso o salida manual" |

Pregunta nueva: el "traspaso de valores" de una nota de crédito, ¿se trata como anulación con factura nueva?

La herramienta de actas e informes no se revisó en línea: no se tienen las credenciales y no se guardan en el repo.
