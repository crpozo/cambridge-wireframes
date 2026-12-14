# Kawak (actas e informes) → Plataforma Cambridge

Fuente: recorrido de solo lectura de la herramienta de actas e informes del cliente (14 dic 2026), hecho desde la sesión del usuario. Aquí queda solo la estructura, sin nombres de personas ni contenido de actas. No se guardan credenciales. Todo vive en `Presupuestos.html` (propuesta fuera del alcance del contrato): pestañas **Compromisos de reuniones** e **Informes de fin de año**.

## Actas

| En Kawak | En la plataforma |
|---|---|
| Código [proceso]-[letra de sede]-[consecutivo] (GARC-A-10) | Igual, se arma solo al elegir proceso y sede |
| Tipo de acta: informativa, resolutiva, consultiva, de seguimiento, directiva o comité | Catálogo `_TIPOS_ACTA` |
| Proceso (30, en macroprocesos estratégico, misional y de apoyo; nueve son subprocesos de Gestión Académica) | Selector de proceso (`_PROC_ACTA`, muestra de 10) |
| Sede: Ambato, Cuenca, Quito, Valle. Área: Académica, Comercial, Administrativa | Igual |
| Fecha y hora de inicio y fin, lugar, enlace de reunión virtual, quién cita, elaborador, palabras clave, acta confidencial | Formulario "Nueva acta de reunión" |
| Convocados con asistió y solicitar aprobación; por usuario o por grupo; asistentes externos | Igual |
| Permiso de visualización: pública, convocados, por usuario, cargo o grupo | Igual |
| Estados: Borrador, Documento de trabajo, Publicada; "Aprobada" es un atributo aparte | Columna Estado y columna Aprobación |
| Aprobación con código de verificación; firma autógrafa o electrónica con proveedor externo | Aprobación con código; firma electrónica "Por definir" |
| Plantillas: acta de reunión (objetivo, temas, acuerdos, observaciones, próximos pasos, conclusión) y express (objetivo, temas, conclusiones) | Igual |
| Enviar por correo (PDF o HTML), duplicar acta, heredar compromisos | Envío en PDF y heredar compromisos |

## Compromisos

| En Kawak | En la plataforma |
|---|---|
| Tarea, recursos aprobados, responsables (varios), fecha límite, individual o grupal | Igual |
| Seguimiento: estado Pendiente o Ejecutado, comentario obligatorio, archivo adjunto | "Registrar seguimiento de compromiso" |
| Visto bueno del supervisor (quien cita) | Estado "Por visto bueno" y columna Supervisor |
| Vencida: automático al pasar la fecha | Estado Vencido |
| Se ven acta por acta o en "Mis pendientes" | Tablero con todos, filtros y cifras; cada responsable los ve en Inicio |

## Informes

| En Kawak | En la plataforma |
|---|---|
| Informe de gestión: nombre, procesos, responsables, autorizados para editar y para visualizar | Igual, más período y fecha de entrega |
| Contenido por bloques: portada, título, subtítulo, párrafo, gráfica; tabla de contenido y PDF | Igual |
| Vistos buenos: una casilla por responsable. Estados: En definición, Generado | Igual |
| Control de cambios: fecha, comentario, usuario, origen | Igual, automático |
| Indicadores digitados a mano dentro del texto | Se llenan con los datos de la plataforma |
| Informe de revisión por la dirección (sin uso) | Mencionado como consolidado anual |

## Lo que la plataforma corrige

1. El acta publicada es de solo lectura y tiene historial; hoy "Ver" abre el editor con autoguardado.
2. Los acuerdos se escriben una vez: hoy se redactan en el texto y se vuelven a cargar como compromisos.
3. Tablero de compromisos y aviso al supervisor a los 7 días de vencido; hoy vencen sin consecuencia.
4. Recordatorios con anticipación y frecuencia; hoy solo se encienden o apagan por usuario.
5. Informes con período, plantilla e indicadores reales.
6. Catálogos coherentes: el mapa de procesos de hoy es una imagen que no coincide con el catálogo, y hay sede Cuenca pero no grupo Cuenca.

## Sin ver / por confirmar

- Flujo de aprobación de un acta en la práctica y paso de un informe a "Generado".
- Correspondencia completa código ↔ proceso (solo se confirmaron GARC y GEC).
- Texto y momento de los correos de notificación.
- Los plazos de recordatorio del prototipo (3 días antes, cada 2 días, aviso al supervisor a los 7) son propuesta de Orkesta.
