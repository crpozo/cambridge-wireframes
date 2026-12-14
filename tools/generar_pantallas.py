import re
import json, os
import sys
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W,H=1280,820

INK="#0F1E40"; MUTE="#5B6B8A"; LINE="#D6DCEA"; FILL="#E8EDF7"; FILL2="#F4F6FB"; ACC="#1D3F8F"

def box(label, h=120, extra="", dashed=True, w="100%"):
    b = f"2px {'dashed' if dashed else 'solid'} {LINE}"
    return f'<div style="width:{w};height:{h}px;box-sizing:border-box;border:{b};background:{FILL2};display:flex;align-items:center;justify-content:center;color:{MUTE};font-size:14px;text-align:center;padding:8px;{extra}">{label}</div>'

# Destino o comportamiento de cada botón sin href explícito.
# Valor str que termina en .html → navega. Tupla (descripción, siguiente) → diálogo de confirmación y, si hay siguiente, navega.
AUDIT="Queda registrado en el audit log con tu usuario, fecha y sede."
ACTIONS={
 "Enviar comprobantes seleccionados":("Se envían por correo el PDF y el XML autorizados de las facturas marcadas con la casilla. "+AUDIT,None),
 "Salir sin guardar":("Sales de la matrícula sin guardar los cambios de este borrador. Lo que ya estaba guardado se conserva.","Ficha360.html"),
 "Cambiar módulos":("Se abre la lista de módulos del programa para agregar o quitar módulos de esta venta.",None),
 "Corregir clasificación":("Se elige la clasificación correcta (nueva, reingreso o continuidad) con un motivo. El indicador de nuevas matrículas se recalcula y el cambio queda trazado con usuario y fecha. "+AUDIT,None),
 "Eliminar matrícula":("Solo antes de facturar: la matrícula se elimina con un motivo (queda en la papelera y el audit log) y el asesor puede crearla de nuevo con los datos corregidos. "+AUDIT,None),
 "Validar pago":("Contabilidad confirma que el depósito o la transferencia llegó al banco. El pago pasa a 'Validado' y Secretaría recibe el aviso para confirmarlo. "+AUDIT,None),
 "Observar pago":("Contabilidad indica qué no cuadra (monto, fecha, cuenta) y el asesor recibe el aviso para corregir o subir otro comprobante.",None),
 "Confirmar en sistema":("Secretaría confirma el pago ya validado por Contabilidad; la factura y el saldo de la venta se actualizan. "+AUDIT,None),
 "Aplicar saldo a favor":("Se aplica el saldo a favor de la venta a la nueva matrícula de continuidad. No es una nueva venta ni un nuevo cobro: queda como aplicación con fecha, monto y saldo restante. "+AUDIT,"DetalleVenta.html"),
 "Emitir factura del módulo":("Se emite la factura de este módulo con el valor y descuento de la venta original, pagada con el saldo a favor. Queda relacionada con la misma compra y el mismo pago. "+AUDIT,None),
 "Inscribir candidato":("Se crea la inscripción con el candidato, el examen y la fecha; queda vinculada a la factura y al pago. Si faltan menos de 20 días para el examen, el sistema no deja guardar.",None),
 "Imprimir y enviar":("Se envía al candidato (y al destinatario de la factura si es otra persona) la información de inscripción: examen, fecha, sede y requisitos.",None),
 "Cargar calendario anual":("Se sube el calendario de exámenes del año (Excel o PDF del centro autorizado); las fechas quedan disponibles para elegir al inscribir.",None),
 "Registrar venta y entregar":("Se emite la factura de mercadería, se registra el pago y se descuenta el artículo del stock de la sede. Al guardar se marca como entregado.",None),
 "Enviar a Dirección Comercial":("Tu informe del mes pasa a revisión de Dirección Comercial con el detalle de ventas y cobros que lo respalda.",None),
 "Aprobar y enviar a Administración":("Dirección Comercial aprueba el informe y lo envía a Administración para su revisión y asignación del pago. "+AUDIT,None),
 "Asignar pago de comisión":("Administración revisa el informe y asigna el pago de la comisión según las reglas vigentes. El asesor recibe el aviso. "+AUDIT,None),
 "Devolver con observaciones":("El informe vuelve al asesor con las observaciones para corregir.",None),
 "Editar metas":("Se editan las metas por indicador (matrículas, servicios educativos, niveles, ventas) y por período y sede. "+AUDIT,None),
 "Ver detalle":"TableroComercial.html",
 "Congelar matrícula":("Se pide el motivo (viaje, salud, trabajo) y la fecha de regreso (máximo 3 meses). Se libera el cupo del grupo, los módulos pagados y el saldo quedan guardados y se programa un recordatorio de reactivación. Si supera 1 mes lo aprueba Coordinación. "+AUDIT,None),
 "Reactivar matrícula":("Se elige un curso con cupo del mismo programa y módulo; la matrícula vuelve a 'En curso' con los módulos que tenía pagados.","NuevaVenta.html"),
 "Retirar estudiante":("Se pide el motivo de retiro (lista cerrada). Se calcula lo no consumido según la política: nota de crédito, devolución o saldo a favor. El estudiante sale del grupo y de Teams, las cuotas pendientes se cancelan y la comisión del asesor se ajusta. Lo aprueba Administración de sucursal. "+AUDIT,"NotaCredito.html"),
 "Transferir saldo":("Se elige el estudiante que recibe el saldo (por ejemplo un hermano) y el monto. Se emite la nota de crédito en esta matrícula y queda el saldo a favor en la otra. Lo aprueba Administración de sucursal. "+AUDIT,None),
 "Agregar a lista de espera":("El curso está lleno: el estudiante queda en la lista de espera del curso con su asesor. Cuando se libera un cupo se le avisa y tiene 48 h para confirmar.",None),
 "Ofrecer cupo":("Se avisa al primero de la lista por WhatsApp y correo. Si confirma en 48 h, el asesor abre Nueva matrícula con ese curso; si no, se ofrece al siguiente.","NuevaVenta.html"),
 "Agendar examen de ubicación":("Se agenda el examen de ubicación (en línea o en la sede). El resultado define el programa y el módulo de inicio y queda en la ficha del estudiante.",None),
 "Pagar en línea":("Se abre el pago con tarjeta. Al aprobarse se registra el pago, se emite la factura y la rematrícula queda confirmada sin esperar a Secretaría.",None),
 "Subir comprobante":("Subes la foto o PDF de la transferencia o depósito. Secretaría lo valida en Facturación → Rematrículas por confirmar y te avisa cuando quede confirmada.",None),
 "Justificar ausencia":("Eliges la sesión, el motivo y adjuntas un respaldo si lo tienes. Tu profesor y Coordinación lo ven; una ausencia justificada no cuenta para el mínimo de asistencia.",None),
 "Pedir reposición":("Se envía la solicitud a Coordinación con la sesión perdida; te proponen fecha y hora de reposición y te llega el enlace.",None),
 "Cambiar contraseña":("Se pide tu contraseña actual y la nueva (mínimo 8 caracteres). Se cierra la sesión en otros dispositivos.",None),
 "Nueva plantilla":("Se crea una plantilla con categoría, asunto, cuerpo y campos que se completan solos (nombre, curso, enlace de clase, saldo, fecha). Se usa en avisos automáticos y en el correo masivo.",None),
 "Verificar":("Se busca el código: si existe, se muestran el titular, el nivel, el programa y la fecha de emisión; si no, aparece 'Certificado no encontrado'.",None),
 "Imprimir recibo":("Se imprime el recibo de caja con número, estudiante, método y monto.",None),
 "Cerrar caja":("Se cierra la caja del día: se cuadran efectivo, tarjetas y transferencias contra los recibos y se genera el reporte de cierre en PDF. "+AUDIT,None),
 "Vincular a matrícula":("Se elige la matrícula a la que pertenece la factura; el saldo de la matrícula y la comisión del asesor se recalculan. "+AUDIT,None),
 "Correo masivo":("Se elige una plantilla de correo (o se escribe uno nuevo) y se envía a todos los registros filtrados en pantalla. Queda el envío con destinatarios en el historial. "+AUDIT,None),
 "Registrar walk-in":("Se registra la visita en la sede con cédula y nombre; queda como lead con origen Walk-in asignado al asesor de turno.",None),
 "Restaurar":("El registro vuelve a su lugar con todos sus datos y queda en el audit log quién lo restauró.",None),
 "Calificar profesor":("Coordinación califica al profesor en este curso (1 a 5) con un comentario; alimenta el desempeño de su ficha.",None),
 "Registrar resultado":("Se registra el puntaje y el nivel obtenido; el certificado pasa a 'Listo para retirar' y se avisa al candidato.",None),
 "Nuevo candidato":("Se inscribe un candidato: datos personales, examen, fecha y sede; se emite la factura del examen.",None),
 "Importar notas del Muro":("Se traen las notas de participación, quiz y examen registradas en el Muro (Moodle) para este módulo.",None),
 "Guardar borrador de notas":("Las notas se guardan sin cerrar el módulo; puedes seguir editándolas.",None),
 "Cerrar módulo y emitir certificados":("Se cierran las notas del módulo 7: los aprobados avanzan al módulo 8 de su compra y, al cerrar el nivel, reciben su certificado con código único de verificación. Los bloqueados por asistencia van a Coordinación. Al cerrar, la plataforma envía sola el correo de rematrícula a los aprobados sin deuda (8), deja propuesta su matrícula en el siguiente curso con el cupo reservado 72 h y avisa a Secretaría; los que tienen deuda no reciben la nota hasta regularizar. "+AUDIT,"Rematricula.html"),
 "Confirmar mi cupo":("Confirmas que sigues en el mismo grupo para el módulo 8. No hay pago: ya está incluido en tu compra. Te llega el enlace de clase el día anterior.",None),
 "Enviar solicitud":("La solicitud va a la bandeja de Dirección Comercial. La venta queda en espera; verás aprobado o rechazado en Notificaciones y en tus pendientes de Inicio, y al aprobarse retomas la venta. "+AUDIT,"Home.html"),
 "Nuevo estudiante":"NuevoEstudiante.html","Importar / Exportar":"ImportExport.html","Nuevo curso":"NuevoCurso.html","Editar curso":"NuevoCurso.html",
 "Registrar sesión":"RegistrarSesion.html","Registrar sesión manual":"RegistrarSesion.html","Reglas de comisión":"ReglasComision.html",
 "Nuevo usuario":"NuevoUsuario.html","Nueva sede":"NuevaSede.html","Nuevo nivel":"NuevoNivel.html","Nueva regla":"NuevaRegla.html",
 "Ver PDF":("Se abre el documento adjunto.",None),
 "Validar pedido":("Se marca el pedido como validado: pago aprobado en Nuvei, datos del cliente, producto, correo y teléfono. Sigue el registro de la factura y el contacto con el cliente (24 h). "+AUDIT,None),
 "Marcar contactado":("Se registra el contacto (canal, fecha y resultado) y, si aplica, la fecha agendada del servicio. "+AUDIT,None),
 "Enviar correo informativo":("Se envía al cliente el correo informativo según el producto (Mock Test, traducción, SIELE/TOEFL) y queda en su historial.",None),
 "Registrar incidencia":("Se registra la incidencia (pago no registrado, cliente no responde, error en producto o precio, duplicación), se notifica a Dirección Administrativa y corre el plazo de 48 h. "+AUDIT,None),
 "Resolver incidencia":("Se registra la resolución y se cierra la incidencia; si pasó de 48 h queda marcada como vencida en el reporte semanal. "+AUDIT,None),
 "Llamar para recuperar venta":("Se abre el marcador con el teléfono del cliente y se registra el resultado de la llamada (recuperada, perdida, volver a llamar).",None),
 "Enviar reporte a Dirección Administrativa":("Se envía el reporte semanal (pedidos, tiempos de respuesta, sin gestionar, cancelados, incidencias) a Dirección Administrativa.",None),
 "Seleccionar":("El profesor queda asignado al curso; se valida contrato activo y que no tenga otra clase en ese horario.",None),
 "Rematricularme":("Se crea tu matrícula del siguiente nivel en estado 'Pendiente de pago' con el mismo horario y modalidad; Secretaría te confirma cuando registre el pago. Recibirás el enlace de pago por correo.",None),
 "Confirmar pago":("Se confirma el pago recibido, la rematrícula pasa a 'Activa', se emite la factura y el estudiante entra al grupo (y al equipo de Teams si es virtual). "+AUDIT,None),
 "Enviar recordatorio":("Se envía al estudiante el recordatorio de rematrícula por correo y WhatsApp con los días que le quedan y el enlace de pago. "+AUDIT,None),
 "Ubicar en el mapa":("Se abre el mapa para fijar la ubicación; provincia, cantón y parroquia se asignan automáticamente desde el punto elegido.",None),
 "Usar mi ubicación actual":("El navegador pide permiso de ubicación y el pin se coloca en la posición actual del dispositivo (útil cuando el asesor visita al estudiante). Provincia, cantón, parroquia y calle se completan por geocodificación inversa.",None),
 "Enviar resumen ahora":("Se envía ahora mismo por correo el resumen de stock negativo y bajo mínimo por sede a los destinatarios configurados. "+AUDIT,None),
 "Editar destinatarios y hora":"Configuracion.html",
 "Guardar profesor":("El profesor queda activo de inmediato (Coordinación Académica no necesita autorización). Si la tarifa está fuera de la tabla vigente, solo la tarifa pasa a aprobación de Dirección. "+AUDIT,"FichaProfesor.html"),
 "Registrar pago":"RegistrarPago.html","Emitir nota de crédito":"NotaCredito.html","Nueva nota de crédito":"NotaCredito.html",
 "Registrar movimiento":"RegistrarMovimiento.html","Nuevo pedido a proveedor":"NuevoPedido.html","Atrás":"Ficha360.html","Emitir factura y matricular":"DetalleMatricula.html",
 "Aprobar":("Se aprueba la solicitud y se notifica al solicitante. "+AUDIT,None),
 "Rechazar":("Se pide un motivo de rechazo (obligatorio) y se notifica al solicitante. "+AUDIT,None),
 "Exportar":("Se genera el archivo (Excel o PDF) con los filtros aplicados. "+AUDIT,None),
 "Exportar log":("Se genera el archivo del audit log con los filtros aplicados. "+AUDIT,None),
 "Exportar detalle":("Se genera el detalle de comisiones del asesor en Excel. "+AUDIT,None),
 "Exportar Excel":("Se genera el reporte en Excel. "+AUDIT,None),
 "Exportar PDF":("Se genera el reporte en PDF. "+AUDIT,None),
 "Exportar CSV":("Se exportan los estudiantes filtrados en CSV. Si incluye datos de menores se marca como exportación sensible. "+AUDIT,None),
 "Descargar PDF":("Se descarga la factura en PDF.",None),
 "Descargar certificado":("Se descarga el certificado del nivel en PDF con código de verificación.",None),
 "Descargar factura":("Se descarga la factura electrónica (PDF + XML) autorizada por el SRI.",None),
 "Actualizar mis datos":("Se envía la solicitud de cambio a Secretaría de tu sede; verás el cambio aplicado cuando lo validen.",None),
 "Unirse a la clase":("Se abre el enlace de la sesión virtual (Zoom) del curso en una pestaña nueva.",None),
 "Escribir a mi asesor":("Se abre un mensaje por WhatsApp a tu asesor comercial.",None),
 "Descargar XML":("Se descarga el XML autorizado por el SRI de la factura.",None),
 "Descargar facturas pendientes":("Se descarga un ZIP con el PDF y el XML de todas las facturas con saldo del estudiante seleccionado, más un resumen con el total adeudado.",None),
 "Enviar facturas pendientes al estudiante":("Se envía al correo del estudiante (y del representante si es menor) un mensaje con sus facturas pendientes adjuntas (PDF + XML) y el total a pagar. "+AUDIT,None),
 "Enviar estado de cuenta":("Se envía al estudiante un estado de cuenta con sus facturas pendientes adjuntas (PDF + XML) y el total a pagar. "+AUDIT,None),
 "Descargar XML del día":("Se descargan en un ZIP los XML autorizados de las facturas del período filtrado.",None),
 "Enviar comprobante":("Se envía por correo al cliente el PDF y el XML autorizados por el SRI y la factura queda marcada como enviada. "+AUDIT,None),
 "Enviar comprobantes pendientes":("Se envían por correo los comprobantes (PDF + XML) de todas las facturas autorizadas que aún no se enviaron. "+AUDIT,None),
 "Reintentar autorización":("Se vuelve a enviar la factura al SRI para su autorización. Si vuelve a fallar se muestra el motivo. "+AUDIT,None),
 "Anular factura":("Se anula la factura (si está autorizada se emite la nota de crédito por el total) y el saldo de la matrícula se recalcula. "+AUDIT,"Facturas.html"),
 "Descargar plantilla":("Se descarga la plantilla CSV con las columnas esperadas y un ejemplo.",None),
 "Guardar cambios":("Se validan los campos obligatorios y se guarda. "+AUDIT,None),
 "Guardar regla":("La regla queda activa desde su vigencia y se aplica en el próximo cálculo. "+AUDIT,None),
 "Guardar como reporte":("El reporte se guarda con sus filtros y columnas para volver a ejecutarlo desde 'Reportes guardados'.",None),
 "Generar":("Se ejecuta el reporte con los filtros elegidos y el resultado se muestra abajo.",None),
 "Ver resultado":("Se arma el reporte con la pregunta, el período y la sede elegidos y se muestra abajo en palabras, gráfico y tabla.",None),
 "Enviar por correo":("Se envía el reporte (Excel + PDF) por correo a quien elijas; puedes dejarlo programado para que llegue cada semana o cada mes.",None),
 "Importar":("Se importan las filas válidas. Duplicados y errores se descartan y se muestran en un resumen. "+AUDIT,None),
 "Enviar":("El asistente responde solo con datos que tu rol y sede permiten ver.",None),
 "Confirmar sesión":("La sesión queda confirmada: suma horas a la payment sheet del profesor y avance a los estudiantes.",None),
 "Marcar no dictada":("Se pide un motivo. La sesión no suma horas ni avance y se notifica a Coordinación.",None),
 "Aprobar período":("El período pasa a Aprobado, deja de recalcularse y se notifica a los asesores. "+AUDIT,None),
 "Aprobar pagos":("La payment sheet pasa a Aprobada. Las diferencias y contratos vencidos deben estar resueltos antes. "+AUDIT,None),
 "Registrar ingreso":("Se suma la cantidad recibida al stock de la sede y el pedido pasa a Recibido.",None),
 "Subir archivo":("Se adjunta el archivo a la ficha y queda registrado quién lo subió y cuándo.",None),
 "Editar precios":("Se habilita la edición en la tabla. El cambio requiere Guardar y queda en el audit log.",None),
 "Cambio de curso":("Se elige el nuevo curso. Se genera el ajuste o nota de crédito, se actualiza la matrícula y el stock de libros.",None),
 "Configurar":("Credenciales, mapeo de campos y frecuencia de sincronización del sistema.",None),
 "Editar":("Se habilita la edición de los datos de esta ficha. Los cambios requieren Guardar.",None),
 "Enviar enlace de clase":("Se envía por email y WhatsApp el enlace de la clase virtual (Zoom/Teams) a los estudiantes matriculados con saldo al día.",None),
 "Hoja de asistencia":("Se genera la hoja de asistencia del curso en PDF para la sesión de hoy.",None),
 "Calificar curso":"CalificarCurso.html",
 "Anular matrícula":("Requiere aprobación. Se revierte la matrícula, se genera nota de crédito por el saldo pagado y el libro vuelve al stock.",None),
 "Emitir certificado":("Se genera el certificado del nivel aprobado en PDF y queda en Archivos del estudiante.",None),
 "Ver matrícula":"DetalleMatricula.html","Ver curso":"DetalleCurso.html","Nueva matrícula":"NuevaVenta.html",
 "Registrar ingreso de proveedor":"NuevoPedido.html",
 "Asignar código":("Se asigna el código de activación del material digital al estudiante y se marca como entregado.",None),
 "Marcar como atendido":("El insight pasa a 'atendido' con tu usuario y fecha; deja de aparecer en Inicio y en el asistente.",None),
 "Descartar":("El insight se descarta con un motivo; el asistente aprende a no repetirlo para este caso.",None),
 # contratación de profesores
 "Nuevo candidato":("Se registra el candidato con su CV, la vacante y la sede; entra en la etapa 'Revisión de CV' y Coordinación Académica recibe el aviso.",None),
 "Publicar vacante":("Se genera el texto del anuncio (perfil, horario, sede, tipo de contrato) para publicar en LinkedIn y la web; la carpeta de CV de la sede queda enlazada al proceso.",None),
 "Registrar resultado de clase demostrativa":("Se llena la rúbrica D-SGC-002 (6 aspectos de 1 a 5) con observaciones. Si el total es 21 de 30 o más, el candidato pasa al MOCK; si no, queda descartado con la retroalimentación escrita.",None),
 "Agendar MOCK":("Se agenda el MOCK C1 (fecha, sede y evaluador). El resultado mínimo para dictar es B2.",None),
 "Descartar candidato":("El candidato sale del proceso con un motivo (perfil, referencias, demo, MOCK, no acepta la oferta). Se envía el correo de aviso y el expediente se conserva 12 meses. "+AUDIT,"ContratacionProfesores.html"),
 "Reprogramar demo":("Se elige nueva fecha y hora para la clase demostrativa y se avisa al candidato.",None),
 "Descargar expediente":("Se descarga un PDF con el informe de entrevista, referencias, rúbrica de la demo, resultado del MOCK, pay scale y documentos habilitantes.",None),
 "Aprobar pay scale":("Coordinación Administrativa aprueba la tarifa por hora según la tabla de la sede, el título y el MOCK. Con el pay scale firmado el candidato pasa a Dirección Administrativa para la aprobación de la contratación. "+AUDIT,None),
 # seguimiento, cierre e indexados
 "Marcar tarea cumplida":("La tarea de seguimiento del curso queda marcada con tu usuario y fecha; si tenía plazo (72 h, 48 h, 20%, 50%, 75%) deja de aparecer como pendiente.",None),
 "Solicitar indexado":("Se pide agregar un estudiante a este curso. Regular: con 48 h o más de anticipación; urgente: menos de 24 h, solo con autorización de Coordinación. El sistema envía el correo con asunto |REGULAR| o |URGENTE| INDEXO ESTUDIANTES y avisa al grupo de coordinación.",None),
 "Registrar contacto de reapertura":("Se registra el intento (WhatsApp, llamada o nota de voz), la respuesta del estudiante y el motivo si no continúa. Si confirma, queda 'Pendiente de pago' para que Secretaría lo matricule.",None),
 "Enviar reporte semanal de reaperturas":("Se genera el cuadro de reaperturas de la semana (cursos al 75%, estudiantes contactados, confirmados, perdidos y motivos) y se envía a Dirección Académica antes de la reunión del jueves.",None),
 # payment sheet
 "Registrar novedad":("Se registra un atraso (minutos), una cancelación con observación o un reemplazo (profesor que cubre, con 48 h de aviso). La novedad afecta el cálculo de la payment sheet del mes.",None),
 "Enviar correo de payment sheet":("Cada profesor recibe su resumen del mes: horas, valor hora, descuentos, subtotal, factura requerida y cuenta de pago. Tiene 3 días para observar antes de la consolidación. "+AUDIT,None),
 "Marcar Teacher of the Month":("Se marca al profesor del mes de la sede: recibe 5% adicional sobre su payment sheet y queda en su historial de desempeño. "+AUDIT,None),
 # activos fijos (propuesta)
 "Nueva solicitud de activo":("Se llena el formulario de solicitud (qué, para qué, sede, responsable, costo estimado). Pasa a aprobación de Gerencia; luego 2 o 3 cotizaciones, orden de compra, acta de entrega y registro en el inventario.",None),
 # reclutamiento administrativo (propuesta)
 "Nuevo postulante":("Se registra el postulante con su hoja de vida y la vacante; entra en 'Filtración y preselección' y Administración programa el pre-screen telefónico.",None),
 "Publicar vacante administrativa":("Se genera el texto del Anexo 1 (puesto, sede, funciones, requisitos, perfil, qué ofrecemos y aviso de protección de datos) y se registra el presupuesto de publicación para aprobación de Gerencia.",None),
 "Enviar aviso de no selección":("Se envía el correo de agradecimiento y aviso de no selección; el postulante queda como 'Descartado' y su expediente se conserva para futuras vacantes.",None),
 "Enviar oferta laboral":("Se envía la propuesta laboral (cargo, horario, remuneración menos aporte IESS, beneficios de ley, fecha de ingreso y documentación requerida). El postulante tiene un plazo para aceptar. "+AUDIT,None),
 "Solicitar exámenes":("Se envía al profesional externo la solicitud de evaluación psicológica y exámenes médicos preocupacionales con la hoja de vida y las funciones del cargo, bajo confidencialidad.",None),
 "Enviar correo de inicio de labores":("Tras la firma del contrato se envía el correo con misión y visión, reglamentos, funciones departamentales, organigrama, consentimiento de datos y manual de funciones.",None),
 "Comunicar ingreso al personal":("Se envía al personal el correo institucional con el nombre, cargo, funciones y datos de contacto del nuevo colaborador.",None),
 "Abrir en WooCommerce":"https://cambridgesol.edu.ec/tienda-virtual-cambridge-sol/",
 "Guardar walk-in":("Se crea el lead en Kommo por la API con origen Walk-in y la etiqueta de '¿cómo nos conoció?'; la sincronización lo trae a la plataforma asignado al asesor de turno. "+AUDIT,"Leads.html"),
 "Reenviar contrato para aceptación":("Se vuelve a enviar por correo y WhatsApp el enlace de aceptación del contrato (incluye el Reglamento del Estudiante) a quien corresponde: el representante si es menor de 18 años, o el estudiante. Queda el registro del envío.",None),
 "Agregar ítem":("Se agrega otra línea a la factura (material, horas extra, merch u otro servicio) con su código del catálogo; si descuenta inventario, se reserva al confirmar.",None),
 "Editar descuento del convenio":("Solo Dirección Comercial puede cambiar el descuento de la empresa. El cambio aplica a las matrículas nuevas; las vigentes conservan su descuento. "+AUDIT,None),
 "Conciliar pago de la empresa":("Secretaría registra el pago de la factura global de la empresa y lo concilia contra las matrículas de sus estudiantes; las facturas individuales en $0 quedan cerradas. "+AUDIT,None),
 "Editar tabla":("Se edita la tabla de rangos de esta pestaña (montos, rangos y vigencia). El simulador permite ver el efecto antes de guardar. "+AUDIT,None),
 "Registrar traspaso":("Se registra el traspaso interno del activo entre sedes o responsables (acta C.T.I.): fecha de salida, fecha de ingreso, nueva ubicación y custodio. "+AUDIT,None),
}

def btn(label, href=None, primary=False, action=None, next=None):
    st=f"display:inline-flex;align-items:center;justify-content:center;min-height:44px;padding:0 18px;border:2px solid {INK};font-size:14px;font-weight:600;text-decoration:none;box-sizing:border-box;cursor:pointer;font-family:inherit;"
    st+= f"background:{INK};color:#fff;" if primary else f"background:#fff;color:{INK};"
    if href is None and action is None:
        a=ACTIONS.get(label)
        if isinstance(a,str): href=a
        elif a: action,next=a
    if href: return f'<a href="{href}" style="{st}">{label}</a>'
    if action is None: raise ValueError(f"Botón sin destino ni acción: {label}")
    nx=f' data-next="{next}"' if next else ""
    return f'<button type="button" data-action="{action}"{nx} style="{st}">{label}</button>'

# Pantallas ocultas: se generan (los enlaces siguen funcionando) pero no aparecen en el menú ni en el hub.
# Para volver a mostrar Facturación, vaciar este set.
HIDDEN=set()  # vacío: Facturación visible. Para ocultar un módulo: {"Facturas.html","DetalleFactura.html","RegistrarPago.html","NotaCredito.html"}

# Tipos de usuario (RBAC). Código → (nombre del rol, usuario de ejemplo)
ROLES=[("ADM","Administrador General","Estefanía"),("GER","Gerente General","Gerencia"),("DIR","Director Comercial","Dir. Comercial"),("SUC","Administrador de Sucursal","Admin. Valle"),("COO","Coordinador Académico","Coord. Académica"),("ASE","Asesor Comercial","Carla M."),("SEC","Secretaría","Secretaría"),("PRO","Profesor (consulta)","P. Gómez"),("CON","Contabilidad","Contabilidad"),("MKT","Marketing","Marketing")]
ALL="ADM,GER,DIR,SUC,COO,ASE,SEC,PRO,CON"
COMERCIAL="ADM,GER,DIR,SUC,ASE,SEC"
ACADEMICO="ADM,GER,SUC,COO,PRO"
APROBADORES="ADM,GER,DIR,SUC,COO"
def only(roles, html, inline=False):
    """Envuelve html para que solo lo vean esos roles (códigos separados por coma)."""
    return f'<{"span" if inline else "div"} data-roles="{roles}" style="display:contents">{html}</{"span" if inline else "div"}>'

# Menú lateral agrupado por áreas. Cada ítem: (nombre, archivo, roles que lo ven). Un área desaparece si el rol no ve ninguno de sus ítems.
NAV=[
 ("",[("Inicio","Home.html",ALL+",MKT")]),
 ("Académico",[("Programas","Programas.html",ALL+",MKT"),("Cursos","Cursos.html",ALL+",MKT"),("Rematrícula","Rematricula.html","ADM,GER,DIR,SUC,SEC"),("Estudiantes","Estudiantes.html",ALL),("Sesiones","Sesiones.html",ACADEMICO+",SEC"),("Marcar clase","MarcarClase.html","ADM,GER,SUC,COO,PRO"),("Profesores","Profesores.html","ADM,GER,DIR,SUC,COO"),("Contratación","ContratacionProfesores.html","ADM,GER,DIR,SUC,COO"),("Contratos docentes","ContratosDocente.html","ADM,GER,DIR,SUC,COO,PRO"),("Exámenes","ExamenesInternacionales.html","ADM,GER,SUC,COO,SEC")]),
 ("Comercial",[("Leads","Leads.html",COMERCIAL+",MKT"),("Nueva matrícula","NuevaVenta.html",COMERCIAL),("Empresas","Empresas.html","ADM,GER,DIR,SUC,ASE"),("Tienda en línea","Pedidos.html",COMERCIAL+",SEC"),("Tablero comercial","TableroComercial.html","ADM,GER,DIR,SUC,ASE,CON,MKT"),("Facturación","Facturas.html",COMERCIAL+",CON"),("Contabilidad · Dora","Dora.html","ADM,GER,CON"),("Indexados entre sedes","IndexadosSedes.html","ADM,GER,CON"),("Comisiones","Comisiones.html","ADM,GER,DIR,SUC,ASE"),("Aprobaciones","Aprobaciones.html",APROBADORES)]),
 ("Inventario",[("Stock por sede","Inventario.html","ADM,GER,SUC,COO,SEC"),("Entregas de libros","EntregasLibros.html","ADM,GER,SUC,COO,SEC"),("Movimientos y pedidos","Movimientos.html","ADM,GER,SUC,SEC")]),
 ("Dirección",[("Insights de IA","Insights.html","ADM,GER,DIR,SUC,COO,MKT"),("Reportes","Reportes.html","ADM,GER,DIR,SUC,COO,CON,MKT"),("Dashboard ejecutivo","DashboardEjecutivo.html","ADM,GER,DIR"),("Precios y márgenes","PreciosMargenes.html","ADM,GER,CON"),("Automatizaciones","Automatizaciones.html","ADM,GER,DIR,SUC,COO,SEC")]),
 ("Administración",[("Usuarios y roles","Usuarios.html","ADM,GER"),("Configuración","Configuracion.html","ADM,GER"),("Audit log","AuditLog.html","ADM,GER,SUC"),("Integraciones","Integraciones.html","ADM"),("Reclutamiento","ReclutamientoAdministrativo.html","ADM,GER,SUC"),("Personal y horas extras","HorasExtras.html","ADM,GER,SUC,CON"),("Presupuestos","Presupuestos.html","ADM,GER,SUC,CON")]),
]
# Índice del buscador de la barra superior: (nombre, destino, palabras clave, roles, dónde está)
def _gs_index():
    import json as _j
    T="ADM,GER,DIR,SUC,ASE"; out=[]
    for area,items in NAV:
        for n,h,r in items: out.append([n,h,"",r,(area+" → "+n) if area else "Menú → "+n])
    tc="Comercial → Tablero comercial"
    out+=[["Seguimiento diario de ventas","TableroComercial.html#tab-seguimiento-diario","hoy dia diario acumulado ventas matriculas facturacion",T+",CON",tc],
     ["Indicadores y gráficos comerciales","TableroComercial.html#tab-indicadores-y-graficos","kpi kpis tarjetas graficos plan estrategico ingreso ticket promedio one to one certificados traducciones servicios upsell desercion conversion tendencia linea de negocio",T,tc],
     ["Tendencias comerciales","TableroComercial.html#tab-indicadores-y-graficos/tendencias","tendencia evolucion meta proyectada ticket promedio conversion desercion lineas",T,tc+" → Indicadores y gráficos"],
     ["Resultado por asesor","TableroComercial.html#tab-indicadores-y-graficos/asesores","asesor asesores upsell referidos conversion facturacion ranking",T,tc+" → Indicadores y gráficos"],
     ["Ingresos por producto, programa y sede","TableroComercial.html#tab-indicadores-y-graficos/productos","producto programa linea de negocio sede one to one planes de nivel certificaciones traducciones",T,tc+" → Indicadores y gráficos"],
     ["Embudo de Kommo","TableroComercial.html#tab-indicadores-y-graficos/embudo","embudo funnel leads etapas ganados perdidos prospeccion conversion lead matricula",T,tc+" → Indicadores y gráficos"],
     ["Matriz KPI mensual","TableroComercial.html#tab-matriz-kpi-mensual","kpi kpis indicadores mensual meta 15 variacion cumplimiento proyeccion referidos niveles espanol reporte mensual",T,tc],
     ["Resultados por origen del lead","TableroComercial.html#tab-indicadores-y-graficos/origen","origen fuente canal walk-in walkin facebook instagram tiktok whatsapp referido feria convenio alianza exalumno pauta",T+",CON",tc],
     ["Matriz exportable a Excel","TableroComercial.html#tab-indicadores-y-graficos/matriz","matriz detalle excel exportar sede asesor producto programa canal",T,tc+" → Indicadores y gráficos"],
     ["Informe mensual de sede","TableroComercial.html#tab-informe-mensual-de-sede","informe mensual sede completas cuotas abono forma de pago condicion sql sin contactabilidad perdidos ganados digital directa descuento modalidad online puro grupo etario edad walk-in servicios adicionales summer canal meta precio lleno","ADM,GER,DIR,SUC",tc],
     ["Diccionario de métricas","TableroComercial.html#tab-diccionario-de-metricas","diccionario metricas indicadores formula definicion calculo kpi glosario matricula efectiva",T,tc],
     ["Consolidado por sede","TableroComercial.html#tab-consolidado-por-sede","consolidado quito valle ambato sedes reporte general","ADM,GER,DIR,SUC",tc],
     ["Metas por asesor","TableroComercial.html#tab-metas-por-asesor","metas meta asesor avance",T+",CON",tc],
     ["Informe de comisiones del asesor","InformeComisiones.html","informe individual asesor reporte comisiones matriculas anteriores cobradas",T,"Comercial → Comisiones"],
     ["Comisión por pago completo","Comisiones.html","comision fecha de venta fecha de pago completo pagada",T,"Comercial → Comisiones"],
     ["Reglas de comisión","ReglasComision.html","reglas comision rangos porcentaje bono configurar","ADM,GER,DIR","Comercial → Comisiones"],
     ["Contrato y Reglamento del estudiante","DetalleMatricula.html","contrato reglamento firma aceptacion electronica representante menor de edad expediente",COMERCIAL,"Estudiantes → Matrícula → Contrato"],
     ["Liquidación de tarjetas","Facturas.html#tab-cobros","liquidacion tarjeta lote referencia banco deposito cruce datafast","ADM,GER,CON,SEC","Comercial → Facturación → Cobros"],
     ["Servicios y cuentas en Dora","Dora.html","dora contabilidad cuenta contable centro de costo servicios catalogo establecimiento retenciones","ADM,GER,CON","Comercial → Contabilidad · Dora"],
     ["Marcar clase con geolocalización","MarcarClase.html","asistencia profesor geolocalizacion ubicacion sede radio iniciar terminar clase marcar presencial","ADM,GER,SUC,COO,PRO","Académico → Marcar clase"],
     ["Registrar walk-in","RegistrarWalkIn.html","walk-in walkin fachada como nos conocio visita",COMERCIAL,"Comercial → Leads"]]
    return _j.dumps(out,ensure_ascii=False,separators=(",",":"))
GS_JSON=_gs_index()
# alias: nombre antiguo de sección activa → ítem del menú
NAV_ALIAS={"Inventario":"Stock por sede","Facturación":"Facturación"}
def nav(active):
    active=NAV_ALIAS.get(active,active)
    out=""
    for area,items in NAV:
        items=[(n,h,r) for n,h,r in items if h not in HIDDEN]
        if not items: continue
        roles=",".join(sorted({c for _,_,r in items for c in r.split(",")}))
        links=""
        for n,h,r in items:
            st=f"display:block;padding:10px 16px;font-size:14px;text-decoration:none;color:{INK};"
            if n==active: st+=f"background:{FILL};font-weight:700;"
            links+=f'<a href="{h}" data-roles="{r}" style="{st}">{n}</a>'
        head=f'<div style="padding:14px 16px 4px;font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:{MUTE}">{area}</div>' if area else ""
        out+=f'<div data-roles="{roles}" style="display:contents">{head}{links}</div>'
    return out

def shell(title, active, *parts, subtitle=""):
    body="".join(parts)
    return f'''<div style="min-height:{H}px;display:flex;flex-direction:column;font-family:'IBM Plex Sans',sans-serif;color:{INK};background:#fff">
<header style="display:flex;flex-wrap:wrap;align-items:center;gap:16px;padding:12px 24px;border-bottom:2px solid {INK}">
  <div style="font-weight:700;font-size:16px">Plataforma Cambridge</div>
  <div style="display:flex;align-items:center;gap:8px;margin-left:auto;font-size:13px">
    <label for="sede" style="color:{MUTE}">Sede</label>
    <select id="sede" style="height:30px;padding:0 6px;border:1px solid {LINE};border-radius:4px;background:#fff;font:inherit;font-size:13px;color:{INK};outline-offset:1px"><option>Todas</option><option>Quito</option><option>Valle</option><option>Ambato</option><option>Cuenca</option></select>
    <label for="rol" style="color:{MUTE};margin-left:8px">Ver como</label>
    <select id="rol" style="height:30px;padding:0 6px;border:1px solid {LINE};border-radius:4px;background:#fff;font:inherit;font-size:13px;color:{INK};outline-offset:1px">{"".join(f'<option value="{c}" data-user="{u}">{n}</option>' for c,n,u in ROLES)}</select>
  </div>
  <a href="Notificaciones.html" style="font-size:13px">Notificaciones (3)</a><a href="Chatbot.html" style="font-size:13px">Asistente</a><div id="rol-user" style="font-size:13px;color:{MUTE}">Estefanía · Administrador General</div>
</header>
<div style="display:flex;flex-wrap:wrap;flex:1">
  <nav style="width:200px;border-right:2px solid {INK};padding:8px 0">{nav(active)}</nav>
  <main style="flex:999 1 560px;min-width:0;padding:24px;display:flex;flex-direction:column;gap:20px">
    <div><h1 style="margin:0;font-size:24px">{title}</h1>{f'<p style="margin:4px 0 0;color:{MUTE};font-size:14px">{subtitle}</p>' if subtitle else ''}</div>
    {body}
  </main>
</div>
</div>'''

# Preguntas sugeridas y respuestas de ejemplo del asistente flotante, por pantalla (M9: solo lectura, respeta rol y sede)
AI_CTX={
 "Home.html":[("¿Qué debo atender hoy?","Hoy: 3 aprobaciones pendientes (la más antigua de ayer), 3 sesiones sin confirmar y 2 cursos terminados sin calificar. Lo más urgente es el descuento del 42% de Gabriela Núñez: la matrícula espera desde ayer."),("¿Cómo va la meta del mes?","Octubre lleva 76 niveles vendidos sobre una meta de 70 (109%). Quito aporta 40, Valle 22 y Ambato 14. Ambato lleva 2 semanas sin matrículas nuevas.")],
 "Cursos.html":[("¿Qué cursos están por abrir sin profesor?","Dos: Teens A2 (Ambato, Vi 15:00) y Tailored · Inglés corporativo (Ambato, Ma-Ju 07:00). Ambos inician en menos de 3 semanas. P. Gómez y M. Castro tienen horas libres compatibles."),("¿Cuáles tienen estudiantes con saldo?","9 cursos suman $2,840 pendientes. El mayor saldo está en B1 Virtual (0001-2026-0767): 2 estudiantes deben $445. Cuatro de esos cursos terminan en noviembre."),("¿Qué cursos terminaron sin calificar?","Adults A1 Sábados (0001-2026-0430) terminó hace 5 días con 14 estudiantes sin nota, y Teens A2 2025 (Valle). Hasta que se califiquen no se emiten certificados ni pueden matricularse en el siguiente nivel.")],
 "Estudiantes.html":[("¿Cuántos estudiantes activos hay por sede?","812 activos: Quito 420, Valle 230 y Ambato 162. Este mes entraron 52 nuevos y 14 están en transición entre niveles."),("¿Quiénes tienen asistencia menor a 75%?","14 estudiantes están en riesgo. Los 4 más críticos están en B1 Virtual (Quito) con menos de 60%. Puedo listarlos con su teléfono de contacto si quieres llamarlos."),("¿Hay duplicados entre sedes?","La migración detectó 23 posibles duplicados por cédula entre Quito y Valle. 18 ya están unificados; 5 esperan confirmación de Secretaría.")],
 "Profesores.html":[("¿Quién puede cubrir Teens B1 Virtual?","P. Gómez: dicta B1 Virtual en Quito con 88% de asistencia, tiene libres Lu-Ma-Mi-Ju 17:00–19:00 y le quedan 6 h antes del máximo de su contrato. S. Jiménez ya está al tope (20 h)."),("¿Qué profesores no tienen contrato vigente?","R. Salas (Ambato) tiene el contrato vencido y 8 h registradas este mes; D. Paredes (Valle) está pendiente de aprobación. Ninguno puede entrar en la payment sheet hasta resolverlo.")],
 "FichaProfesor.html":[("¿Cuántas horas lleva este mes?","P. Gómez lleva 48 h en octubre (24 sesiones). Su payment sheet suma $336 y coincide con su factura. Tiene 2 sesiones manuales fuera de horario pendientes de confirmar.")],
 "Ficha360.html":[("¿Qué nivel le toca y cuándo abre?","María está en el módulo 7 (B1). Al aprobarlo pasa al módulo 8 del mismo grupo (ya pagado, desde el 3 nov); después siguen los módulos 9 y 10 (B1+), presenciales los sábados desde enero de 2027. Compró los módulos 7 a 10 y aún no consume ninguno."),("¿Tiene saldo pendiente?","No. Su matrícula 001-202602794 está pagada ($980). Su descuento del 10% fue por referido y lo aplicó Carla M. dentro de su límite.")],
 "Inventario.html":[("¿Qué libros hay que pedir?","Tres productos con stock negativo: Empower B1+ (Valle −2), Super Minds 3 WB (Ambato −1) y Super Minds 3 SB (Ambato −2). El pedido sugerido a Books & Bits suma 16 libros."),("¿Cuántos códigos de activación quedan?","13 códigos comprados sin asignar: 9 en Valle y 4 en Quito. Uno de Empower A1 venció.")],
 "ContratacionProfesores.html":[("¿Qué candidatos están trabados?","Dos llevan más de 3 días en la misma etapa: Jorge Andrade espera el pay scale de Coord. Administrativa (3 días) y Paula Cevallos tiene 1 de 3 referencias (5 días). Esteban Ruiz no cumple el mínimo del MOCK (B1) y debería descartarse con retroalimentación."),("¿Quién está listo para crear el perfil?","María José Vinueza (Quito, Adults B2 Intensivo): contratación aprobada hoy y documentos completos. Al crear el perfil empieza su hoja de ruta de inducción con primer día el 3 nov.")],
 "DetalleCandidato.html":[("¿Qué le falta a Daniela para la aprobación?","El resultado del MOCK (mínimo B2), antecedentes penales y RUC. La demo es el 24 oct; con MOCK aprobado el pay scale sugerido es $6.50/h para Valle.")],
 "ReclutamientoAdministrativo.html":[("¿Qué postulante necesita respuesta hoy?","Mónica Terán (asesora comercial, Ambato) tiene la oferta laboral enviada y responde hasta el 28 oct; Valentina Rojas tiene entrevista con Gerencia el 27 oct y le faltan antecedentes penales y una carta de recomendación."),("¿Qué vacantes siguen sin cubrir?","Cuatro: Secretaría administrativa-académica (Quito), Asistente contable (Valle), Asesora comercial (Ambato) y Recepción (Quito). Coordinación académica ya se cubrió e inicia el 3 nov.")],
 "DetallePedido.html":[("¿Qué sigue con este pedido?","Validar: el pago está aprobado en Nuvei y los datos del cliente están completos. Después, contactar a Lorena Paz antes de mañana 09:12 para agendar el Mock Test con 15 días de anticipación.")],
 "RegistrarWalkIn.html":[("¿Por qué el walk-in pasa por Kommo?","Porque todo lead entra a Kommo y de Kommo a la plataforma. Aquí solo se captura porque la persona está en la sede; la plataforma lo crea en Kommo por la API con origen Walk-in y la etiqueta de cómo nos conoció.")],
 "PaymentSheet.html":[("¿Por qué no puedo aprobar la payment sheet?","Hay 3 alertas: L. Vega facturó $26 más que las horas registradas, R. Salas tiene contrato vencido con 8 h, y D. Paredes entregó factura sin sesiones. Resueltas esas tres, el total a pagar es $875.60 (P. Gómez $336, L. Vega $234, R. Salas $45.60 y M. Castro $260).")],
 "Comisiones.html":[("¿Qué descuentos dio cada asesor este mes?","Carla M. dio descuento en 12 ventas (promedio 9%), Sofía L. en 9 (8%) y Diego R. en 8 (6%). Total descontado: $1,860, el 5.6% de lo facturado. 3 ventas pasaron el límite del 10%: 1 aprobada, 1 pendiente (42% de Gabriela Núñez) y 1 rechazada."),("¿Cuánto gana cada asesor este mes?","Carla M. $420 (14 niveles, bono incluido), Sofía L. $330 (11) y Diego R. $180 (9, no llegó a la meta de 12). Solo se paga la comisión de ventas cobradas.")],
 "Aprobaciones.html":[("¿Qué pasa si apruebo el descuento del 42%?","La matrícula de Gabriela Núñez (A2) se cerraría en $261 en lugar de $450 y la comisión de Carla M. bajaría a $10. La regla permite hasta 10% sin aprobación; 42% queda en el audit log con tu justificación.")],
 "Configuracion.html":[("¿Qué aulas están libres el sábado en la mañana?","En Valle: C-2 (9 estudiantes) y C-7 (5). En Quito, Q-1 está ocupada al 60%. La capacidad se calcula con la norma SETEC.")],
 "Insights.html":[("¿Qué insight es el más urgente?","El descuento del 42% pendiente desde ayer bloquea una matrícula de $450. Después, los 14 estudiantes de A1 Sábados sin calificar: no pueden pasar a A2 y hay 3 cupos esperándolos.")],
}
NO_FAB={"Main.html","RecuperarContrasena.html","PortalEstudiante.html","VerificarCertificado.html"}
def analizar_pantalla(title, inner):
    """Análisis automático de la pantalla a partir de lo que se ve: KPIs, alertas (badges rojos/amarillos), tablas y acciones."""
    import re as _r, html as _h
    txt=lambda x: _h.unescape(_r.sub(r"<[^>]+>"," ",x)).strip()
    kp=[(txt(l),txt(v)) for l,v in _r.findall(r'<span class="kpi-label">(.*?)</span><span class="kpi-value">(.*?)</span>', inner, _r.S)][:4]
    bad=[txt(b) for b in _r.findall(r'<span class="badge badge-bad">(.*?)</span>', inner)]
    warn=[txt(b) for b in _r.findall(r'<span class="badge badge-warn">(.*?)</span>', inner)]
    ntab=len(_r.findall(r'class="wf-table tbl"', inner)); nrows=len(_r.findall(r'class="wf-row"', inner))
    acts=[txt(b) for b in _r.findall(r'class="btn btn-primary[^"]*"[^>]*>(.*?)</button>', inner, _r.S)][:3]
    out=[f"<b>Análisis de {title}</b>."]
    if kp: out.append("Indicadores: "+"; ".join(f"{l} <b>{v}</b>" for l,v in kp)+".")
    if nrows: out.append(f"Hay {ntab} listado{'s' if ntab!=1 else ''} con {nrows} registros en pantalla (según sede y filtros).")
    from collections import Counter
    if bad: c=Counter(bad); out.append("<b>Alertas críticas:</b> "+", ".join(f"{k} ×{n}" if n>1 else k for k,n in c.most_common(4))+".")
    if warn: c=Counter(warn); out.append("Por revisar: "+", ".join(f"{k} ×{n}" if n>1 else k for k,n in c.most_common(4))+".")
    if acts: out.append("Acción principal disponible: "+" · ".join(acts)+".")
    if not (kp or bad or warn or nrows): out.append("Es una pantalla de captura o detalle; puedo explicarte cada campo y qué pasa al guardar.")
    out.append("Recomendación: atiende primero lo marcado en rojo, luego lo amarillo; el resto está al día.")
    return " ".join(out)
AI_DEFAULT=[("¿Qué puedo hacer en esta pantalla?","Te explico lo que ves aquí y qué acciones tienes según tu rol. También puedo buscar un estudiante, curso o profesor por nombre o código."),("¿Hay algo pendiente que deba revisar?","Reviso aprobaciones, sesiones sin confirmar, saldos y alertas de inventario relacionados con esta pantalla y te digo qué es urgente.")]

def _div_end(s, i):
    """Índice justo después del </div> que cierra el <div que empieza en i."""
    d=0
    for m in re.finditer(r'<div\b|</div>', s[i:]):
        d+=1 if m.group()!='</div>' else -1
        if d==0: return i+m.end()
    return -1
def _list_panels(html):
    """Listados: barra de filtros + tabla + paginador quedan en un solo panel blanco (como la tarjeta de Nueva matrícula)."""
    out=[];pos=0;key='<div class="wf-filters filters"'
    while True:
        i=html.find(key,pos)
        if i<0: out.append(html[pos:]);break
        e=_div_end(html,i)
        if e<0: out.append(html[pos:i+len(key)]);pos=i+len(key);continue
        # franjas de cifras entre los filtros y la tabla: suben encima del panel
        j=e;moved=[]
        while True:
            r=html[j:];k=j+len(r)-len(r.lstrip());r=r.lstrip()
            if r.startswith('<div class="summary"') or (r.startswith('<div data-roles=') and re.match(r'<div data-roles="[^"]*" style="display:contents"><div class="summary"',r)):
                ke=_div_end(html,k);moved.append(html[k:ke]);j=ke
            else: break
        rest=html[j:];ws=len(rest)-len(rest.lstrip())
        if not rest.lstrip().startswith('<div class="tbl-wrap"'):
            out.append(html[pos:e]);pos=e;continue
        t=j+ws;te=_div_end(html,t)
        rest2=html[te:];ws2=len(rest2)-len(rest2.lstrip())
        pe=te
        if rest2.lstrip().startswith('<div class="wf-pager'):
            pe=_div_end(html,te+ws2)
        out.append(html[pos:i]+"".join(moved)+'<section class="list-panel">'+html[i:e]+html[t:pe]+'</section>');pos=pe
    return "".join(out)
def page(fname, title, inner, lang_title):
    inner=_list_panels(inner)
    fab='' if fname in NO_FAB else f'''<button type="button" class="ai-fab" id="ai-fab" aria-label="Abrir asistente">{ico("spark","nav-ico")}<span class="ai-fab-dot"></span></button>
<aside class="ai-panel" id="ai-panel" hidden aria-label="Asistente">
  <div class="ai-panel-head"><span class="ai-spark">{ico("spark","nav-ico")}</span><div><b>Asistente Cambridge</b><small>Estás en: <span id="ai-ctx">{lang_title}</span></small></div><button type="button" class="icon-btn" id="ai-close" aria-label="Cerrar">×</button></div>
  <div class="ai-log" id="ai-log"><div class="msg bot">Hola. Veo que estás en <b>{lang_title}</b>. Puedo responder sobre lo que tienes en pantalla o sobre cualquier dato de la plataforma, siempre según tu rol y sede.</div></div>
  <div class="ai-chips" id="ai-chips"><button type="button" class="chipq chipq-main" data-a="{analizar_pantalla(lang_title, inner).replace(chr(34),"&quot;")}">{ico("spark","nav-ico")} Analizar esta pantalla</button>{"".join(f'<button type="button" class="chipq" data-a="{a.replace(chr(34),"&quot;")}">{q}</button>' for q,a in AI_CTX.get(fname,[])+AI_DEFAULT)}</div>
  <form class="ai-in" id="ai-form"><label for="ai-input" class="sr">Pregunta</label><input id="ai-input" class="ctl" placeholder="Pregunta sobre {lang_title.lower()}…" autocomplete="off"><button type="submit" class="btn btn-primary">Enviar</button></form>
</aside>'''
    html=f'''<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="icon" href="assets/favicon.ico" sizes="any"><link rel="icon" type="image/png" sizes="32x32" href="assets/favicon-32.png"><link rel="apple-touch-icon" href="assets/apple-touch-icon.png">
<title>{lang_title} · Wireframes Plataforma Cambridge</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600&family=IBM+Plex+Mono:wght@400;500&family=Source+Serif+4:opsz,wght@8..60,500;8..60,600&display=swap">
<link rel="stylesheet" href="style.css">
</head>
<body>
{inner}
{fab}
<dialog id="wf-dialog">
  <h2 id="wf-dialog-title" style="margin:0 0 8px"></h2>
  <p id="wf-dialog-text" style="margin:0 0 20px;line-height:1.5"></p>
  <div style="display:flex;gap:8px;justify-content:flex-end;flex-wrap:wrap"><button type="button" id="wf-cancel" class="btn">Cancelar</button><button type="button" id="wf-ok" class="btn btn-primary">Confirmar</button></div>
</dialog>
<div id="wf-toast" role="status" aria-live="polite"></div>
<script src="assets/xlsx.js"></script>
<script>
(function(){{
  var dlg=document.getElementById('wf-dialog'),title=document.getElementById('wf-dialog-title'),text=document.getElementById('wf-dialog-text'),toast=document.getElementById('wf-toast'),cur=null;
  document.querySelectorAll('[data-action]').forEach(function(b){{
    b.addEventListener('click',function(){{cur=b;title.textContent=b.textContent.trim();text.textContent=b.dataset.action;dlg.showModal();}});
  }});
  document.getElementById('wf-cancel').addEventListener('click',function(){{dlg.close();}});
  function saveForm(list){{var rec={{}};document.querySelectorAll('.field').forEach(function(f){{var l=f.querySelector('label'),c=f.querySelector('input,select,textarea');if(!l||!c)return;var k=l.textContent.replace(/\*$/,'').trim();if(k in rec)return;var v=c.type==='file'?(c.files&&c.files[0]?c.files[0].name:''):(c.value||'');rec[k]=v.trim();}});rec._ts=Date.now();
    try{{var arr=JSON.parse(localStorage.getItem('wf-data-'+list)||'[]');arr.unshift(rec);localStorage.setItem('wf-data-'+list,JSON.stringify(arr));}}catch(e){{}}}}
  document.querySelectorAll('a[data-save]').forEach(function(a){{a.addEventListener('click',function(){{saveForm(a.dataset.save);}});}});
  document.getElementById('wf-ok').addEventListener('click',function(){{
    if(cur.dataset.save)saveForm(cur.dataset.save);
    dlg.close();toast.textContent='Hecho: '+cur.textContent.trim();toast.style.display='block';
    setTimeout(function(){{toast.style.display='none';if(cur.dataset.next)location.href=cur.dataset.next;}},1100);
  }});
}})();
(function(){{
  document.querySelectorAll('.picker-areas, .picker:not(.picker-areas .picker)').forEach(function(g){{g.querySelectorAll('.pick').forEach(function(b){{b.addEventListener('click',function(){{g.querySelectorAll('.pick').forEach(function(x){{x.classList.remove('on');x.setAttribute('aria-checked','false');}});b.classList.add('on');b.setAttribute('aria-checked','true');}});}});}});
  document.querySelectorAll('.pills').forEach(function(g){{var multi=g.hasAttribute('data-multi');g.querySelectorAll('.pill').forEach(function(b){{b.addEventListener('click',function(){{if(!multi)g.querySelectorAll('.pill').forEach(function(x){{x.classList.remove('on');x.setAttribute('aria-pressed','false');}});var on=multi?!b.classList.contains('on'):true;b.classList.toggle('on',on);b.setAttribute('aria-pressed',on);}});}});}});
}})();
(function(){{
  /* registros creados en esta demo (localStorage) → primeras filas de la lista */
  document.querySelectorAll('[data-list]').forEach(function(w){{var arr=[];try{{arr=JSON.parse(localStorage.getItem('wf-data-'+w.getAttribute('data-list'))||'[]');}}catch(e){{}}if(!arr.length)return;
    var tpl=JSON.parse(w.getAttribute('data-list-tpl')),tbl=w.querySelector('.wf-table'),first=tbl.querySelector('.wf-row');if(!first)return;
    function esc(x){{return String(x).replace(/[&<>"]/g,function(c){{return {{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}}[c];}});}}
    function cell(t,rec){{t=t.replace(/[{{]([^}}]+)[}}]/g,function(_,k){{return esc(rec[k]||'—');}});
      if(t.indexOf('badge:')===0){{var p=t.split(':');return '<span class="badge badge-'+p[1]+'"><i></i>'+p.slice(2).join(':')+'</span>';}}
      if(t.indexOf('link:')===0){{var q=t.split(':');return '<a href="'+q[1]+'">'+q.slice(2).join(':')+'</a>';}}
      if(t.indexOf('mono:')===0)return '<span class="mono">'+t.slice(5)+'</span>';
      if(t.indexOf('|')>0){{var h=t.split('|');return '<span class="c2"><span>'+h[0]+'</span><small>'+h.slice(1).join('|')+'</small></span>';}}return t;}}
    arr.slice().reverse().forEach(function(rec){{var r=first.cloneNode(true);var tds=r.querySelectorAll('.td');tds.forEach(function(td,i){{td.innerHTML=cell(tpl[i]||'—',rec);}});
      var sede=(r.textContent.match(/Quito|Valle|Ambato|Cuenca/)||[])[0];if(sede)r.setAttribute('data-sede',sede);else r.removeAttribute('data-sede');r.removeAttribute('data-href');r.classList.add('is-new');tbl.insertBefore(r,first);}});}});
  document.querySelectorAll('.wf-row').forEach(function(r){{
    var a=r.querySelector('a[data-row]'); if(!a){{var last=r.lastElementChild; a=last&&last.querySelector('a[href]'); if(!a||last.querySelectorAll('a,button').length!==1) return;}}
    r.setAttribute('data-href',a.getAttribute('href'));
    [].forEach.call(r.children,function(c){{c.addEventListener('click',function(ev){{ if(ev.target.closest('a,button,select,input,label')) return; location.href=a.getAttribute('href'); }});}});
  }});
}})();
(function(){{
  var sel=document.getElementById('sede');
  var TODAY=new Date(2026,9,23);var MES={{ene:0,feb:1,mar:2,abr:3,may:4,jun:5,jul:6,ago:7,sep:8,oct:9,nov:10,dic:11}};
  function parseDate(t){{t=(t||'').toLowerCase();if(/hoy\\b|hace \d+ ?(h|min)/.test(t))return TODAY;if(/ayer\\b/.test(t))return new Date(2026,9,22);
    var m=/(\d{{1,2}})\s+(ene|feb|mar|abr|may|jun|jul|ago|sep|oct|nov|dic)[a-z]*\.?(?:\s+(\d{{4}}))?/.exec(t);if(m)return new Date(m[3]?+m[3]:2026,MES[m[2]],+m[1]);
    m=/(\d{{4}})-(\d{{2}})-(\d{{2}})/.exec(t);if(m)return new Date(+m[1],+m[2]-1,+m[3]);m=/(\d{{1,2}})\/(\d{{1,2}})\/(\d{{4}})/.exec(t);if(m)return new Date(+m[3],+m[2]-1,+m[1]);
    m=/\\b(ene|feb|mar|abr|may|jun|jul|ago|sep|oct|nov|dic)[a-z]*\\.?\\s+(\\d{{4}})/.exec(t);if(m)return new Date(+m[2],MES[m[1]],15);return null;}}
  function rango(p){{var y=TODAY.getFullYear(),mo=TODAY.getMonth(),d=TODAY.getDate();function D(a,b,c){{return new Date(a,b,c);}}
    switch(p){{case 'Hoy':return [TODAY,TODAY];case 'Ayer':return [D(y,mo,d-1),D(y,mo,d-1)];case 'Esta semana':var wd=(TODAY.getDay()+6)%7;return [D(y,mo,d-wd),D(y,mo,d-wd+6)];
      case 'Del 1 al 15':return [D(y,mo,1),D(y,mo,15)];case 'Del 16 a fin de mes':return [D(y,mo,16),D(y,mo+1,0)];case 'Este mes':return [D(y,mo,1),D(y,mo+1,0)];case 'Mes anterior':return [D(y,mo-1,1),D(y,mo,0)];
      case 'Este trimestre':var q=Math.floor(mo/3)*3;return [D(y,q,1),D(y,q+3,0)];case 'Este año':return [D(y,0,1),D(y,11,31)];case 'Últimos 7 días':return [D(y,mo,d-6),TODAY];case 'Últimos 30 días':return [D(y,mo,d-29),TODAY];default:return null;}}}}
  function num(t){{var m=String(t).replace(/[^\d.,-]/g,'').replace(/,/g,'');return m&&!isNaN(+m)?+m:null;}}
  function fmt(v,kind,money){{if(kind==='pct')return Math.round(v)+'%';if(v<0)return '-'+fmt(-v,kind,money);if(kind==='money'||kind==='money0'||money){{var dec=(kind==='money0')?0:(Math.abs(v-Math.round(v))<0.005?0:2);return '$'+v.toLocaleString('en-US',{{minimumFractionDigits:dec,maximumFractionDigits:dec}});}}return Math.round(v*10)/10+'';}}
  window.wfSedes=null;
  function refresh(){{
    var v=sel?sel.value:'Todas';var set=window.wfSedes;
    document.querySelectorAll('[data-sv]').forEach(function(e){{var d=JSON.parse(e.getAttribute('data-sv'));
      if(set&&set.length>1){{var tot=0,ok=true,money=false;set.forEach(function(k){{var n=num(d[k]);if(n===null)ok=false;else tot+=n;if(/\$/.test(d[k]||''))money=true;}});if(ok){{e.textContent=fmt(tot,money?'money':'',money);return;}}}}
      if(d[v]!=null)e.textContent=d[v];}});
    document.querySelectorAll('.wf-table').forEach(function(t){{
      var cols=JSON.parse(t.getAttribute('data-cols'));
      var host=t.closest('.tbl-wrap')||t; var f=host.previousElementSibling; while(f&&!f.classList.contains('wf-filters')&&!f.classList.contains('wf-table')&&!f.classList.contains('tbl-wrap')) f=f.previousElementSibling;
      var tid=t.getAttribute('data-tid');var tf=tid?document.querySelector('.wf-filters[data-target="'+tid+'"]'):null;if(tf)f=tf;
      var ctrls=(f&&f.classList.contains('wf-filters'))?[].slice.call(f.querySelectorAll('[data-fcol]')):[];
      var shown=0;
      t.querySelectorAll('.wf-row').forEach(function(r){{
        var rs=r.getAttribute('data-sede'); var ok=(!rs||rs==='Todas'||(set&&set.length?set.indexOf(rs)>=0:(v==='Todas'||rs===v)));
        var cells=[].map.call(r.children,function(c){{return c.textContent.trim().toLowerCase();}});
        ctrls.forEach(function(c){{ if(!ok) return; var q=c.value.trim(); var ql=q.toLowerCase(); if(!q||/^tod[oa]s$/.test(ql)||/^todo el per/.test(ql)) return;
          var col=c.getAttribute('data-fcol');
          if(col.charAt(0)==='@'){{var rg=rango(q);if(!rg)return;var i2=cols.indexOf(col.slice(1));if(i2<0)return;var dt=parseDate(cells[i2]);ok=!!dt&&dt>=rg[0]&&dt<=rg[1];return;}}
          if(col==='*'){{ ok=cells.some(function(x){{return x.indexOf(ql)>=0;}}); }}
          else {{ var i=cols.indexOf(col); if(i>=0) ok=cells[i].indexOf(ql)>=0; }} }});
        r.hidden=!ok; if(ok) shown++;
      }});
      var e=t.querySelector('.wf-empty'); if(e) e.style.display=shown?'none':'block';
      var pg=host.nextElementSibling; if(pg&&pg.classList.contains('wf-pager')){{var sp=pg.querySelector('.wf-shown'); if(sp) sp.textContent=' · '+shown+' en pantalla';}}
      if(f&&f.classList.contains('wf-filters')&&window.wfChips) window.wfChips(f,shown);
    }});
    /* cifras calculadas sobre las filas visibles */
    document.querySelectorAll('[data-agg]').forEach(function(e){{var t=document.querySelector('.wf-table[data-tid="'+e.getAttribute('data-tid')+'"]');if(!t)return;var cols=JSON.parse(t.getAttribute('data-cols'));var rows=[].filter.call(t.querySelectorAll('.wf-row'),function(r){{return !r.hidden;}});
      var k=e.getAttribute('data-agg'),f=e.getAttribute('data-fmt')||'',parts=k.split(':'),op=parts[0],spec=parts.slice(1).join(':'),col=spec.split('=')[0],val=(spec.split('=')[1]||'').toLowerCase(),ci=cols.indexOf(col);
      function cell(r){{return (r.children[ci]?r.children[ci].textContent:'').trim();}}
      var out='';
      if(op==='count')out=spec?rows.filter(function(r){{return cell(r).toLowerCase().indexOf(val)>=0;}}).length+'':rows.length+'';
      else if(op==='pct'){{var n=rows.filter(function(r){{return cell(r).toLowerCase().indexOf(val)>=0;}}).length;out=rows.length?fmt(n*100/rows.length,'pct'):'0%';}}
      else if(op==='distinct'){{var seen={{}};rows.forEach(function(r){{seen[cell(r)]=1;}});out=Object.keys(seen).length+'';}}
      else {{var tot=0,n2=0,money=false;rows.forEach(function(r){{var c=cell(r);var x=num(c);if(x!==null){{tot+=x;n2++;if(c.indexOf('$')>=0)money=true;}}}});out=fmt(op==='avg'?(n2?tot/n2:0):tot,f,money);}}
      if(f==='int')out=Math.round(num(out)||0)+'';e.textContent=out;}});
  }}
  if(sel){{
    var saved=null; try{{saved=localStorage.getItem('wf-sede');}}catch(e){{}}
    if(saved&&[].some.call(sel.options,function(o){{return o.value===saved;}})) sel.value=saved;
    sel.addEventListener('change',function(){{try{{localStorage.setItem('wf-sede',sel.value);}}catch(e){{}}refresh();}});
  }}
  document.querySelectorAll('[data-fcol]').forEach(function(c){{c.addEventListener('input',refresh);c.addEventListener('change',refresh);}});
  /* pastillas de sede: una, varias combinadas o consolidado */
  document.querySelectorAll('.pills[data-sede-pills]').forEach(function(g){{var ps=[].slice.call(g.querySelectorAll('.pill'));
    function apply(){{var on=ps.filter(function(p){{return p.classList.contains('on');}}).map(function(p){{return p.textContent.trim();}});var spec=on.filter(function(x){{return !/consolidado|todas/i.test(x);}});
      if(!spec.length||on.some(function(x){{return /consolidado|todas/i.test(x);}})){{window.wfSedes=null;if(sel){{sel.value='Todas';}}}}else{{window.wfSedes=spec.map(function(x){{return x.replace(/ de los Chillos/,'');}});if(sel)sel.value=spec.length===1?window.wfSedes[0]:'Todas';}}
      try{{if(sel)localStorage.setItem('wf-sede',sel.value);}}catch(e){{}}refresh();}}
    ps.forEach(function(p){{p.addEventListener('click',function(){{var isC=/consolidado|todas/i.test(p.textContent);setTimeout(function(){{if(isC&&p.classList.contains('on'))ps.forEach(function(x){{if(x!==p){{x.classList.remove('on');x.setAttribute('aria-pressed','false');}}}});else if(!isC&&p.classList.contains('on'))ps.forEach(function(x){{if(/consolidado|todas/i.test(x.textContent)){{x.classList.remove('on');x.setAttribute('aria-pressed','false');}}}});apply();}},0);}});}});
    if(sel){{var cur=sel.value;ps.forEach(function(p){{var t=p.textContent.trim();var on=cur==='Todas'?/consolidado|todas/i.test(t):t.indexOf(cur)===0;p.classList.toggle('on',on);p.setAttribute('aria-pressed',on);}});}}}});
  try{{var q=new URLSearchParams(location.search).get('q');var sb=document.querySelector('input[data-fcol="*"]');if(q&&sb){{sb.value=q;}}}}catch(e){{}}
  refresh();
}})();
(function(){{
  var rs=document.getElementById('rol'); if(!rs) return;
  function apply(){{
    var r=rs.value, opt=rs.options[rs.selectedIndex];
    var u=document.getElementById('rol-user'); if(u) u.innerHTML=opt.getAttribute('data-user')+'<small>'+opt.textContent+'</small>';
    var av=document.querySelector('.user .avatar'); if(av) av.textContent=opt.getAttribute('data-user').replace(/^(Dir\.|Admin\.|Coord\.)\s*/,'').charAt(0).toUpperCase();
    document.querySelectorAll('[data-roles]').forEach(function(e){{
      var ok=e.getAttribute('data-roles').split(',').indexOf(r)>=0;
      if(e.hasAttribute('data-panel')){{ if(!ok){{e.dataset.wfHidden='1';e.style.display='none';}} else {{delete e.dataset.wfHidden;}} return; }}
      if(e.dataset.wfD===undefined) e.dataset.wfD=e.style.display||'';
      e.style.display=ok?e.dataset.wfD:'none';
    }});
    (function(){{var nav=document.getElementById('sidenav'),sb=nav&&nav.parentElement;if(!nav)return;
      nav.querySelectorAll('details.nav-group').forEach(function(d){{var k='wf-nav-'+d.getAttribute('data-area');
        d.addEventListener('toggle',function(){{var nf=document.getElementById('navfind');if(!(nf&&nf.value)){{try{{localStorage.setItem(k,d.open?'1':'0');}}catch(e){{}}}}more();}});}});
      function more(){{var m=nav.scrollHeight-nav.clientHeight-nav.scrollTop>8;sb.classList.toggle('has-more',m);}}
      nav.addEventListener('scroll',more);window.addEventListener('resize',more);more();setTimeout(more,300);
      var nf=document.getElementById('navfind');
      if(nf){{
        var norm=function(t){{return t.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'');}};
        nf.addEventListener('input',function(){{var q=norm(nf.value.trim());
          nav.querySelectorAll('.nav-link').forEach(function(a){{a.classList.toggle('nf-hide',!!q&&norm(a.textContent).indexOf(q)<0);}});
          nav.querySelectorAll('details.nav-group').forEach(function(d){{
            if(q){{if(d.dataset.nfOpen===undefined)d.dataset.nfOpen=d.open?'1':'0';var any=[].some.call(d.querySelectorAll('.nav-link'),function(a){{return !a.classList.contains('nf-hide')&&a.style.display!=='none';}});d.classList.toggle('nf-hide',!any);d.open=any;}}
            else{{d.classList.remove('nf-hide');if(d.dataset.nfOpen!==undefined){{d.open=d.dataset.nfOpen==='1';delete d.dataset.nfOpen;}}}}
          }});more();}});
        nf.addEventListener('keydown',function(e){{
          if(e.key==='Enter'){{var a=[].find.call(nav.querySelectorAll('.nav-link'),function(x){{return !x.classList.contains('nf-hide')&&x.offsetParent;}});if(a){{e.preventDefault();location.href=a.getAttribute('href');}}}}
          if(e.key==='Escape'){{nf.value='';nf.dispatchEvent(new Event('input'));}}
        }});
      }}
      var a=nav.querySelector('.nav-link.active');if(a){{var r=a.getBoundingClientRect(),n=nav.getBoundingClientRect();if(r.bottom>n.bottom||r.top<n.top)nav.scrollTop=a.offsetTop-nav.clientHeight/2;}}
    }})();
    (function(){{var ub=document.getElementById('user-btn'),up=document.getElementById('user-pop');if(!ub)return;ub.addEventListener('click',function(e){{e.stopPropagation();var o=up.hidden;up.hidden=!o;ub.setAttribute('aria-expanded',o);}});up.addEventListener('click',function(e){{e.stopPropagation();}});document.addEventListener('click',function(e){{if(!up.hidden&&!up.contains(e.target))up.hidden=true;}});document.addEventListener('keydown',function(e){{if(e.key==='Escape')up.hidden=true;}});}})();
    (function(){{var box=document.getElementById('sched-custom');if(!box)return;var card=box.closest('.card');var sel=[].find.call(document.querySelectorAll('select.ctl'),function(x){{return [].some.call(x.options,function(o){{return /^Personalizado/.test(o.textContent);}});}});
      function upd(){{var on=sel&&/^Personalizado/.test(sel.value);card.style.display=on?'':'none';}} if(sel){{sel.addEventListener('change',function(){{upd();if(/^Personalizado/.test(sel.value))card.scrollIntoView({{behavior:'smooth',block:'start'}});}});}} upd();
    }})();
    (function(){{var nb=document.getElementById('notif-btn'),np=document.getElementById('notif-pop');if(!nb)return;nb.addEventListener('click',function(e){{e.stopPropagation();var o=np.hidden;np.hidden=!o;nb.setAttribute('aria-expanded',o);}});document.addEventListener('click',function(e){{if(!np.hidden&&!np.contains(e.target))np.hidden=true;}});document.addEventListener('keydown',function(e){{if(e.key==='Escape')np.hidden=true;}});}})();

document.querySelectorAll('.tabs').forEach(function(bar){{
      var btns=[].slice.call(bar.querySelectorAll('[data-tab]'));
      var act=btns.filter(function(b){{return b.getAttribute('aria-selected')==='true'&&b.style.display!=='none';}})[0];
      if(!act){{ var first=btns.filter(function(b){{return b.style.display!=='none';}})[0]; if(first) first.click(); }}
    }});
  }}
  var saved=null; try{{saved=localStorage.getItem('wf-rol');}}catch(e){{}}
  if(saved&&[].some.call(rs.options,function(o){{return o.value===saved;}})) rs.value=saved;
  rs.addEventListener('change',function(){{try{{localStorage.setItem('wf-rol',rs.value);}}catch(e){{}}apply();}});
  window.wfApplyRole=apply;
}})();
document.querySelectorAll('.tabs').forEach(function(bar){{
  var btns=bar.querySelectorAll('[data-tab]');
  btns.forEach(function(b){{
    b.addEventListener('click',function(){{
      btns.forEach(function(x){{var on=x===b;x.setAttribute('aria-selected',on);x.setAttribute('tabindex',on?'0':'-1');x.classList.toggle('on',on);}});
      var mb=bar.querySelector('.tab-more>.btn'); if(mb){{var inMore=!!b.closest('.menu-pop');mb.classList.toggle('on',inMore);mb.firstChild.textContent=inMore?b.textContent+' ':'Más ';var mp=bar.querySelector('.tab-more .menu-pop');if(mp&&getComputedStyle(mp).display!=='contents')mp.hidden=true;}}
      var el=bar.nextElementSibling;
      while(el&&el.hasAttribute('data-panel')){{el.style.display=(el.getAttribute('data-panel')===b.dataset.tab&&!el.dataset.wfHidden)?'flex':'none';el=el.nextElementSibling;}}
      if(b.id&&!window.__wfGo&&(!location.hash||location.hash.indexOf('#tab-')===0)){{try{{history.replaceState(null,'','#'+b.id);}}catch(e){{}}}}
    }});
  }});
}});
(function(){{
  /* enlace directo a una pestaña: #tab-nombre o #tab-nombre/id-de-la-seccion */
  function go(){{var h='';try{{h=decodeURIComponent(location.hash.slice(1));}}catch(e){{}}
    if(h.indexOf('tab-')!==0)return;var p=h.split('/'),t=document.getElementById(p[0]);if(!t||!t.dataset.tab||t.style.display==='none')return;
    window.__wfGo=1;if(!t.classList.contains('on'))t.click();window.__wfGo=0;
    setTimeout(function(){{var e=(p[1]&&document.getElementById(p[1]))||t;var rm=window.matchMedia&&matchMedia('(prefers-reduced-motion: reduce)').matches;e.scrollIntoView({{block:'start',behavior:rm?'auto':'smooth'}});}},60);}}
  window.addEventListener('hashchange',go);
  document.addEventListener('click',function(e){{var a=e.target.closest&&e.target.closest('a[href*="#tab-"]');if(a&&a.hash===location.hash&&a.pathname===location.pathname)setTimeout(go,0);}});
  if(document.readyState==='complete')go();else window.addEventListener('load',go);
}})();

(function(){{
  var nm=document.querySelector('[data-hm-name]');
  function setName(){{var rs=document.getElementById('rol');if(!nm||!rs)return;var o=rs.options[rs.selectedIndex];var u=(o&&o.getAttribute('data-user'))||'';nm.textContent=u.replace(/^(Dir\.|Admin\.|Coord\.)\s*/,'').split(' ')[0]||u;}}
  setName();document.addEventListener('change',function(e){{if(e.target&&e.target.id==='rol')setTimeout(setName,0);}});
  document.querySelectorAll('[data-hm-range]').forEach(function(b){{b.addEventListener('click',function(){{var k=b.getAttribute('data-hm-range');
    document.querySelectorAll('[data-hm-range]').forEach(function(x){{x.setAttribute('aria-pressed',x===b?'true':'false');}});
    document.querySelectorAll('.hm-line').forEach(function(s){{s.hidden=s.getAttribute('data-range')!==k;}});}});}});
}})();
(function(){{
  /* buscador de la barra superior: lleva a pantallas, reportes y vistas por palabra clave */
  var inp=document.getElementById('gsearch'),pop=document.getElementById('gsearch-pop');if(!inp||!pop)return;
  var IDX={GS_JSON};
  function norm(t){{return t.toLowerCase().normalize('NFD').replace(/[\\u0300-\\u036f]/g,'');}}
  function rol(){{var rs=document.getElementById('rol');return rs?rs.value:'ADM';}}
  function buscar(){{var q=norm(inp.value.trim());if(q.length<2){{pop.hidden=true;inp.setAttribute('aria-expanded','false');return [];}}
    var ws=q.split(/\s+/),r=rol();
    var m=IDX.filter(function(x){{if(x[3].split(',').indexOf(r)<0)return false;var t=norm(x[0]+' '+x[2]);return ws.every(function(w){{return t.indexOf(w)>=0;}});}}).slice(0,7);
    pop.innerHTML=m.map(function(x){{return '<a href="'+x[1]+'"><b>'+x[0]+'</b><small>'+x[4]+'</small></a>';}}).join('')+'<a href="Estudiantes.html?q='+encodeURIComponent(inp.value.trim())+'"><b>Buscar “'+inp.value.trim().replace(/</g,'&lt;')+'” en estudiantes</b><small>Académico → Estudiantes</small></a>';
    pop.hidden=false;inp.setAttribute('aria-expanded','true');return m;}}
  inp.addEventListener('input',buscar);inp.addEventListener('focus',buscar);
  inp.form.addEventListener('submit',function(e){{var m=buscar();if(m.length){{e.preventDefault();pop.hidden=true;location.href=m[0][1];}}}});
  inp.addEventListener('keydown',function(e){{if(e.key==='ArrowDown'&&!pop.hidden){{e.preventDefault();var a=pop.querySelector('a');if(a)a.focus();}}if(e.key==='Escape'){{pop.hidden=true;inp.setAttribute('aria-expanded','false');}}}});
  pop.addEventListener('keydown',function(e){{var a=document.activeElement;if(e.key==='ArrowDown'&&a.nextElementSibling){{e.preventDefault();a.nextElementSibling.focus();}}if(e.key==='ArrowUp'){{e.preventDefault();(a.previousElementSibling||inp).focus();}}if(e.key==='Escape'){{pop.hidden=true;inp.focus();}}}});
  pop.addEventListener('click',function(){{pop.hidden=true;inp.value='';}});
  document.addEventListener('click',function(e){{if(!e.target.closest('.search'))pop.hidden=true;}});
}})();
(function(){{
  var fab=document.getElementById('ai-fab'),panel=document.getElementById('ai-panel'),log=document.getElementById('ai-log'),form=document.getElementById('ai-form'),inp=document.getElementById('ai-input');
  if(!fab) return;
  function open(){{panel.hidden=false;fab.classList.add('on');inp.focus();}}
  function close(){{panel.hidden=true;fab.classList.remove('on');}}
  fab.addEventListener('click',function(){{panel.hidden?open():close();}});
  document.getElementById('ai-close').addEventListener('click',close);
  function add(cls,html){{var d=document.createElement('div');d.className='msg '+cls;d.innerHTML=html;log.appendChild(d);log.scrollTop=log.scrollHeight;}}
  function answer(q,a){{add('me',q);var t=document.createElement('div');t.className='msg bot typing';t.textContent='…';log.appendChild(t);log.scrollTop=log.scrollHeight;
    setTimeout(function(){{t.remove();add('bot',a||('Sobre <b>'+document.getElementById('ai-ctx').textContent+'</b>: en el producto final respondo con datos reales de la base unificada, filtrados por tu rol y sede. En este mockup puedo responder las preguntas sugeridas.'));}},600);}}
  document.querySelectorAll('.chipq').forEach(function(c){{c.addEventListener('click',function(){{answer(c.textContent.trim(),c.getAttribute('data-a'));}});}});
  form.addEventListener('submit',function(e){{e.preventDefault();var q=inp.value.trim();if(!q)return;inp.value='';var m=[].find.call(document.querySelectorAll('.chipq'),function(c){{return q.toLowerCase().split(' ').filter(function(w){{return w.length>4}}).some(function(w){{return c.textContent.toLowerCase().indexOf(w)>=0;}});}});answer(q,m?m.getAttribute('data-a'):null);}});
  document.querySelectorAll('.btn-ask').forEach(function(b){{b.addEventListener('click',function(){{open();inp.value=b.getAttribute('data-ask')||'';}});}});
}})();

(function(){{
  /* menús emergentes: [data-menu] controla el elemento de aria-controls */
  function closeAll(except){{document.querySelectorAll('[data-menu][aria-expanded=true]').forEach(function(b){{if(b===except)return;b.setAttribute('aria-expanded','false');var m=document.getElementById(b.getAttribute('aria-controls'));if(m&&getComputedStyle(m).display!=='contents')m.hidden=true;}});}}
  document.querySelectorAll('[data-menu]').forEach(function(b){{
    b.addEventListener('click',function(e){{e.stopPropagation();var m=document.getElementById(b.getAttribute('aria-controls'));var open=b.getAttribute('aria-expanded')==='true';closeAll(b);b.setAttribute('aria-expanded',!open);m.hidden=open;if(!open){{var f=m.querySelector('a,button,select,input');if(f)f.focus();}}}});
  }});
  document.addEventListener('click',function(e){{if(!e.target.closest('.menu-pop,.filters-more'))closeAll();}});
  document.addEventListener('keydown',function(e){{if(e.key==='Escape'){{var o=document.querySelector('[data-menu][aria-expanded=true]');closeAll();if(o)o.focus();}}}});
  document.querySelectorAll('a[href^="#go-"]').forEach(function(a){{a.addEventListener('click',function(e){{e.preventDefault();var t=document.getElementById(a.getAttribute('href').slice(4));if(!t)return;var pn=t.closest('[data-panel]');if(pn){{var tb=document.querySelector('[data-tab="'+pn.getAttribute('data-panel')+'"]');if(tb)tb.click();}}t.click();t.scrollIntoView({{block:'center'}});}});}});
  /* navegación móvil */
  var mb=document.getElementById('menu-btn'),sb=document.querySelector('.sidebar'),scrim=document.querySelector('.scrim');
  function navOpen(o){{document.body.classList.toggle('nav-open',o);if(mb)mb.setAttribute('aria-expanded',o);if(o){{var a=sb.querySelector('.nav-link.active')||sb.querySelector('a');if(a)a.focus();}}else if(mb)mb.focus();}}
  if(mb&&sb){{mb.addEventListener('click',function(){{navOpen(!document.body.classList.contains('nav-open'));}});if(scrim)scrim.addEventListener('click',function(){{navOpen(false);}});
    document.addEventListener('keydown',function(e){{if(!document.body.classList.contains('nav-open'))return;if(e.key==='Escape')navOpen(false);if(e.key==='Tab'){{var f=[].slice.call(sb.querySelectorAll('a,button,select,summary')).filter(function(x){{return x.offsetParent!==null;}});if(!f.length)return;var first=f[0],last=f[f.length-1];if(e.shiftKey&&document.activeElement===first){{e.preventDefault();last.focus();}}else if(!e.shiftKey&&document.activeElement===last){{e.preventDefault();first.focus();}}}}}});}}
  /* sede dentro del menú en móvil */
  var sede=document.querySelector('.ctx-sede'),slot=document.querySelector('.sidebar-sede'),home=sede&&sede.parentElement,mq=window.matchMedia('(max-width:600px)');
  function placeSede(){{if(!sede||!slot)return;if(mq.matches){{if(sede.parentElement!==slot)slot.appendChild(sede);}}else if(sede.parentElement!==home)home.insertBefore(sede,home.firstChild);}}
  placeSede();if(mq.addEventListener)mq.addEventListener('change',placeSede);
  /* pestañas: flechas izquierda/derecha */
  document.querySelectorAll('.tabs').forEach(function(bar){{bar.addEventListener('keydown',function(e){{if(e.key!=='ArrowRight'&&e.key!=='ArrowLeft')return;var t=[].slice.call(bar.querySelectorAll('[role=tab]')).filter(function(x){{return x.offsetParent!==null||getComputedStyle(x).display!=='none';}});var i=t.indexOf(document.activeElement);if(i<0)return;e.preventDefault();var n=t[(i+(e.key==='ArrowRight'?1:-1)+t.length)%t.length];n.focus();n.click();}});}});
  /* chips de filtros activos */
  window.wfChips=function(f,shown){{var box=f.querySelector('.chips-active');if(!box)return;box.innerHTML='';var any=false;
    [].forEach.call(f.querySelectorAll('[data-fcol]'),function(c){{var v=(c.value||'').trim();if(!v||/^tod[oa]s$/i.test(v))return;any=true;var lab=c.tagName==='SELECT'?(c.closest('label').firstChild.textContent.trim()):'Buscar';var b=document.createElement('button');b.type='button';b.className='fchip';b.innerHTML='<b>'+lab+':</b> '+v.replace(/</g,'&lt;')+'<span aria-hidden="true">×</span>';b.setAttribute('aria-label','Quitar filtro '+lab+': '+v);b.addEventListener('click',function(){{if(c.tagName==='SELECT')c.selectedIndex=0;else c.value='';c.dispatchEvent(new Event('change'));}});box.appendChild(b);}});
    if(any){{var cl=document.createElement('button');cl.type='button';cl.className='fclear';cl.textContent='Limpiar todo';cl.addEventListener('click',function(){{[].forEach.call(f.querySelectorAll('[data-fcol]'),function(c){{if(c.tagName==='SELECT')c.selectedIndex=0;else c.value='';}});var x=f.querySelector('[data-fcol]');if(x)x.dispatchEvent(new Event('change'));}});box.appendChild(cl);}}
    var cnt=f.querySelector('.result-count');if(cnt)cnt.textContent=shown+(shown===1?' resultado':' resultados');
    var mbn=f.querySelector('.btn-more');if(mbn){{var n=[].filter.call(f.querySelectorAll('.filters-more [data-fcol]'),function(c){{var v=(c.value||'').trim();return v&&!/^tod[oa]s$/i.test(v);}}).length;var t=mbn.querySelector('.cnt');if(t)t.textContent=n?' · '+n+' activos':'';}}
  }};
  document.querySelectorAll('.wf-filters').forEach(function(f){{var x=f.querySelector('[data-fcol]');if(x)x.dispatchEvent(new Event('change'));}});
  /* elementos que aplican un filtro: franja de resumen y franja de etapas */
  document.querySelectorAll('[data-fset]').forEach(function(b){{b.addEventListener('click',function(){{var parts=b.getAttribute('data-fset').split('='),col=parts[0],val=parts[1];var grp=b.closest('[data-fgroup]');var on=b.getAttribute('aria-pressed')!=='true';if(grp)grp.querySelectorAll('[data-fset]').forEach(function(x){{x.setAttribute('aria-pressed','false');}});b.setAttribute('aria-pressed',on);
    var c=document.querySelector('[data-fcol="'+col+'"]');if(!c)return;if(c.tagName==='SELECT'){{var o=[].filter.call(c.options,function(o){{return o.text===val;}})[0];c.selectedIndex=on&&o?o.index:0;}}else c.value=on?val:'';c.dispatchEvent(new Event('change'));
    var host=c.closest('.wf-filters');if(host&&!on)return;}});}});
  /* controles segmentados */
  document.querySelectorAll('.seg').forEach(function(g){{var bs=g.querySelectorAll('[role=radio]');bs.forEach(function(b){{b.addEventListener('click',function(){{bs.forEach(function(x){{x.setAttribute('aria-checked',x===b);x.tabIndex=x===b?0:-1;var p=document.getElementById(x.getAttribute('aria-controls'));if(p)p.hidden=x!==b;}});}});
    b.addEventListener('keydown',function(e){{if(e.key!=='ArrowRight'&&e.key!=='ArrowLeft')return;e.preventDefault();var a=[].slice.call(bs),i=a.indexOf(b),n=a[(i+(e.key==='ArrowRight'?1:-1)+a.length)%a.length];n.focus();n.click();}});}});}});
  /* representante según la edad: obligatorio si es menor de 18; opcional (alguien se hace cargo) si es mayor */
  (function(){{var card=document.getElementById('rep-card'),tog=document.getElementById('rep-toggle');if(!card)return;var bd=[].filter.call(document.querySelectorAll('input[type=date]'),function(i){{var l=i.closest('.field').querySelector('label');return l&&/nacimiento/i.test(l.textContent);}})[0];var ts=tog?tog.querySelector('select'):null;
    function upd(){{var age=null;if(bd&&bd.value){{var d=new Date(bd.value),t=new Date(2026,9,23);age=t.getFullYear()-d.getFullYear()-((t.getMonth()<d.getMonth()||(t.getMonth()===d.getMonth()&&t.getDate()<d.getDate()))?1:0);}}
      var minor=age!==null&&age<18;var h=card.querySelector('h2');if(h)h.textContent=minor?'Representante · obligatorio ('+age+' años)':'Representante · opcional (mayor de edad)';
      if(tog)tog.hidden=minor||age===null;var want=ts&&/^s[ií]/i.test(ts.value);card.hidden=!(minor||want);
      card.querySelectorAll('[aria-required]').forEach(function(c){{c.setAttribute('aria-required',minor?'true':'false');}});var hint=bd&&bd.closest('.field').querySelector('.field-hint');if(hint&&age!==null)hint.textContent='Edad: '+age+' años · '+(minor?'menor de 18: el representante es obligatorio':'mayor de edad: el representante es opcional');}}
    if(bd)bd.addEventListener('change',upd);if(ts)ts.addEventListener('change',upd);upd();}})();
  /* selector con campos dependientes */
  document.querySelectorAll('select[data-dep]').forEach(function(sl){{var id=sl.getAttribute('data-dep');function upd(){{document.querySelectorAll('.dep-group[data-dep-for="'+id+'"]').forEach(function(g){{g.hidden=g.getAttribute('data-dep-when')!==sl.value;}});}}sl.addEventListener('change',upd);upd();}});
  /* origen del lead: canal de pauta y '¿cómo nos conoció?' según el origen */
  document.querySelectorAll('select[data-origen]').forEach(function(o){{var ids=o.getAttribute('data-origen').split(','),p=document.getElementById(ids[0]).closest('.field'),w=document.getElementById(ids[1]).closest('.field');var pag=['Facebook','Instagram','TikTok','Facebook Forms'];
    function upd(){{p.hidden=pag.indexOf(o.value)<0;w.hidden=o.value!=='Walk in';}}o.addEventListener('change',upd);upd();}});
  /* dirección por niveles: provincia → cantón → parroquia */
  document.querySelectorAll('select[data-dpa]').forEach(function(p){{var ids=p.getAttribute('data-dpa').split(','),c=document.getElementById(ids[0]),q=document.getElementById(ids[1]),d=JSON.parse(p.getAttribute('data-dpa-json'));
    function fill(sel,list){{sel.innerHTML=list.map(function(x){{return '<option>'+x+'</option>';}}).join('');}}
    p.addEventListener('change',function(){{fill(c,Object.keys(d[p.value]||{{}}));fill(q,((d[p.value]||{{}})[c.value]||[]).concat(['Otra parroquia…']));}});
    c.addEventListener('change',function(){{fill(q,((d[p.value]||{{}})[c.value]||[]).concat(['Otra parroquia…']));}});}});
  /* exportaciones reales: CSV de las tablas visibles, PDF por impresión, XML de ejemplo */
  document.querySelectorAll('[data-export]').forEach(function(b){{b.addEventListener('click',function(){{
    var kind=b.getAttribute('data-export'),name=((document.querySelector('h1')||{{}}).textContent||document.title||'reporte').replace(/[^\wáéíóúñ]+/gi,'-').toLowerCase()+'-'+new Date().toISOString().slice(0,10);
    function dl(txt,ext,mime){{var a=document.createElement('a');a.href=URL.createObjectURL(new Blob(['\ufeff'+txt],{{type:mime}}));a.download=name+'.'+ext;document.body.appendChild(a);a.click();setTimeout(function(){{URL.revokeObjectURL(a.href);a.remove();}},500);
      var t=document.getElementById('wf-toast');if(t){{t.textContent='Descargado: '+a.download;t.style.display='block';setTimeout(function(){{t.style.display='none';}},2200);}}}}
    if(kind==='pdf'){{window.print();return;}}
    var scope=b.closest('.panel,.card,.seg-panel')||document;var tables=[].slice.call(scope.querySelectorAll('.wf-table')).filter(function(t){{return t.offsetParent!==null;}});
    if(!tables.length)tables=[].slice.call(document.querySelectorAll('.wf-table')).filter(function(t){{return t.offsetParent!==null;}});
    function clean(s){{return '"'+s.replace(/\s+/g,' ').trim().replace(/"/g,'""')+'"';}}
    function tableRows(t){{var cols=JSON.parse(t.getAttribute('data-cols')),rows=[cols];t.querySelectorAll('.wf-row').forEach(function(r){{if(r.style.display==='none')return;var cells=[];r.querySelectorAll('.td').forEach(function(c){{var main=c.querySelector('.c2>span');cells.push((main?main.textContent:c.textContent).replace(/\s+/g,' ').trim());}});rows.push(cells);}});return rows;}}
    if(kind==='xlsx'&&window.wfXlsx){{var sheets=[],chart=null,title=((document.querySelector('h1')||{{}}).textContent||'Datos').trim();
      tables.forEach(function(t,k){{var rows3=tableRows(t);sheets.push({{name:'Datos'+(k?' '+(k+1):''),rows:rows3}});
        if(!chart&&rows3.length>1){{var numCols=[];for(var j=1;j<rows3[0].length;j++){{var ok=true;for(var i=1;i<rows3.length;i++){{var m=String(rows3[i][j]).replace(/[\s$,%h]/g,'');if(!/^-?\d+(\.\d+)?$/.test(m)){{ok=false;break;}}}}if(ok)numCols.push(j);}}
          if(numCols.length){{var rows4=[[rows3[0][0]].concat(numCols.map(function(j){{return rows3[0][j];}}))];for(var i=1;i<rows3.length;i++)rows4.push([rows3[i][0]].concat(numCols.map(function(j){{return rows3[i][j];}})));sheets.unshift({{name:'Gráfico',rows:rows4}});chart={{title:title,sheet:0,nCat:rows4.length-1,nSer:Math.min(numCols.length,4),kind:'col'}};}}}}}});
      /* gráfico visible en el mismo panel (barras horizontales o verticales): va como hoja y, si no hubo tabla numérica, como gráfico de Excel */
      var hb=scope.querySelector('.hbars'),vb=scope.querySelector('.vbars');
      if(hb){{var rows=[['Concepto','Valor']];hb.querySelectorAll('.hbar').forEach(function(r){{rows.push([r.querySelector('span').textContent.trim(),r.querySelector('b').textContent.replace(/[^\d.-]/g,'')]);}});if(!chart){{sheets.unshift({{name:'Gráfico',rows:rows}});chart={{title:title,sheet:0,nCat:rows.length-1,nSer:1,kind:'bar'}};}}else sheets.push({{name:'Gráfico de la pantalla',rows:rows}});}}
      else if(vb){{var ser=[].map.call((scope.querySelector('.legend')||{{querySelectorAll:function(){{return [];}}}}).querySelectorAll('.leg'),function(l){{return l.textContent.trim();}});if(!ser.length)ser=['Valor'];var rows2=[['Categoría'].concat(ser)];vb.querySelectorAll('.vgroup').forEach(function(g){{var vals=[].map.call(g.querySelectorAll('.vbar span'),function(x){{return x.textContent.replace(/[^\d.-]/g,'');}});rows2.push([g.querySelector('.vlabel').textContent.trim()].concat(vals));}});if(!chart){{sheets.unshift({{name:'Gráfico',rows:rows2}});chart={{title:title,sheet:0,nCat:rows2.length-1,nSer:ser.length,kind:'col'}};}}else sheets.push({{name:'Gráfico de la pantalla',rows:rows2}});}}
      if(!sheets.length){{var ks=[['Indicador','Valor','Detalle']];document.querySelectorAll('.sum-item').forEach(function(k){{ks.push([k.querySelector('.sum-label').textContent.trim(),(k.querySelector('.sum-value')||{{textContent:''}}).textContent.trim(),(k.querySelector('.sum-sub')||{{textContent:''}}).textContent.trim()]);}});sheets.push({{name:'Resumen',rows:ks}});chart={{title:title,sheet:0,nCat:ks.length-1,nSer:1,kind:'col'}};}}
      var fn=window.wfXlsx(name,sheets,chart);var t2=document.getElementById('wf-toast');if(t2){{t2.textContent='Descargado: '+fn+' (datos + gráfico)';t2.style.display='block';setTimeout(function(){{t2.style.display='none';}},2200);}}return;}}
    if(kind==='xml'){{var rows=[];tables.forEach(function(t){{var cols=JSON.parse(t.getAttribute('data-cols'));t.querySelectorAll('.wf-row').forEach(function(r){{if(r.style.display==='none')return;var o='  <registro>';r.querySelectorAll('.td').forEach(function(c,i){{o+='<'+(cols[i]||'campo').replace(/[^a-z0-9]/gi,'_')+'>'+c.textContent.replace(/\s+/g,' ').trim().replace(/&/g,'&amp;').replace(/</g,'&lt;')+'</'+(cols[i]||'campo').replace(/[^a-z0-9]/gi,'_')+'>';}});rows.push(o+'</registro>');}});}});
      dl('<?xml version="1.0" encoding="UTF-8"?>\\n<exportacion origen="Plataforma Cambridge" fecha="'+new Date().toISOString()+'">\\n'+rows.join('\\n')+'\\n</exportacion>','xml','application/xml');return;}}
    var out=[];tables.forEach(function(t,k){{var cols=JSON.parse(t.getAttribute('data-cols'));if(k)out.push('');out.push(cols.map(clean).join(';'));t.querySelectorAll('.wf-row').forEach(function(r){{if(r.style.display==='none')return;var cells=[];r.querySelectorAll('.td').forEach(function(c){{cells.push(clean(c.textContent));}});out.push(cells.join(';'));}});}});
    if(!out.length){{out.push(clean(document.title));document.querySelectorAll('.sum-item').forEach(function(k){{out.push([k.querySelector('.sum-label'),k.querySelector('.sum-value'),k.querySelector('.sum-sub')].map(function(e){{return clean(e?e.textContent:'');}}).join(';'));}});}}
    dl(out.join('\\n'),'csv','text/csv;charset=utf-8');}});}});
  /* agregar otro módulo (sin diálogo) */
  document.querySelectorAll('[data-addmod]').forEach(function(b){{b.addEventListener('click',function(){{
    var scope=b.closest('.wiz-step')||b.closest('.card')||document;var groups=scope.querySelectorAll('.mod-group');var g=groups[groups.length-1];if(!g)return;
    var rows=g.querySelectorAll('.mod'),last=rows[rows.length-1],m=/Módulo (\d+)/.exec(last.textContent),n=m?+m[1]+1:rows.length+1;
    var c=last.cloneNode(true);c.querySelector('.m-n b').textContent='Módulo '+n;var cells=c.children;
    cells[1].innerHTML='Continúa en el mismo grupo<small>cupo reservado al matricular</small>';cells[3].innerHTML='por confirmar<small>inicia</small>';cells[4].innerHTML='<span class="badge badge-navy"><i></i>Reservado</span>';
    g.appendChild(c);c.classList.add('is-new');var t=document.getElementById('wf-toast');if(t){{t.textContent='Módulo '+n+' agregado a la venta';t.style.display='block';setTimeout(function(){{t.style.display='none';}},2200);}}
  }});}});
  /* descuento recalculable */
  document.querySelectorAll('select[data-disc]').forEach(function(sel){{var lg=document.querySelector('[data-ledger="'+sel.getAttribute('data-disc')+'"]');if(!lg)return;var lim=+sel.getAttribute('data-limit')||10;
    function money(x){{return '$'+Math.round(x).toLocaleString('en-US');}}
    function calc(){{var p=+sel.value,tot=0,dsc=0;lg.querySelectorAll('[data-sub]').forEach(function(c){{var v=+c.getAttribute('data-v'),dc=c.previousElementSibling,ok=dc.hasAttribute('data-dc'),d=ok?v*p/100:0;dc.textContent=(ok&&p)?p+'%':'—';c.textContent=money(v-d);tot+=v-d;dsc+=d;}});
      lg.querySelector('[data-ldisc]').textContent=dsc?'-'+money(dsc):'—';lg.querySelector('[data-ltotal]').textContent=money(tot);
      document.querySelectorAll('[data-total-for="'+sel.getAttribute('data-disc')+'"]').forEach(function(e){{e.textContent=money(tot);}});
      document.querySelectorAll('[data-disc-for="'+sel.getAttribute('data-disc')+'"]').forEach(function(e){{e.textContent=p?p+'% · -'+money(dsc):'sin descuento';}});
      var h=sel.parentElement.querySelector('[data-disc-hint]');if(h){{h.textContent=p>lim?'Más de '+lim+'%: la matrícula queda en espera hasta que Dirección Comercial apruebe el descuento':'Los valores de la tabla y el total se recalculan al cambiar';h.classList.toggle('is-warn',p>lim);}}}}
    sel.addEventListener('change',calc);}});
  document.querySelectorAll('[data-focus]').forEach(function(b){{b.addEventListener('click',function(){{var t=document.getElementById(b.getAttribute('data-focus'));if(t)t.focus();}});}});
  /* asistente de pasos */
  document.querySelectorAll('[data-wizard]').forEach(function(w){{
    var steps=[].slice.call(w.querySelectorAll('.wiz-step')),n=steps.length,cur=0,max=0,ol=w.querySelector('.stepper'),bar=w.querySelector('.wiz-progress i'),mob=w.querySelector('.wiz-mobile b');
    var foot=w.parentElement.querySelector('.form-foot');w.classList.add('is-on');
    var finals=foot?[].slice.call(foot.querySelectorAll('.btn-primary')):[];
    var prev=document.createElement('button');prev.type='button';prev.className='btn wiz-prev';prev.textContent='Atrás';
    var next=document.createElement('button');next.type='button';next.className='btn btn-primary';
    if(foot){{foot.insertBefore(prev,foot.firstChild);foot.appendChild(next);}}
    var check='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20 6L9 17l-5-5"/></svg>';
    function render(focus){{
      steps.forEach(function(s,i){{s.classList.toggle('on',i===cur);}});
      [].forEach.call(ol.children,function(li,i){{li.classList.toggle('is-done',i<cur||(i<=max&&i!==cur&&i<max));if(i===cur)li.setAttribute('aria-current','step');else li.removeAttribute('aria-current');var b=li.querySelector('button');b.disabled=i>max;li.querySelector('.s-n').innerHTML=(i<cur||(i<max&&i!==cur))?check:(i+1);}});
      if(bar)bar.style.width=Math.round(cur/(n-1)*100)+'%';
      if(mob)mob.textContent='Paso '+(cur+1)+' de '+n+' · '+steps[cur].getAttribute('data-title');
      prev.hidden=cur===0;next.hidden=cur===n-1;finals.forEach(function(f){{f.hidden=cur!==n-1;}});
      if(cur<n-1){{var nt=steps[cur+1].getAttribute('data-title');next.innerHTML='Continuar a '+nt.charAt(0).toLowerCase()+nt.slice(1)+' <svg class="arr" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg>';}}
      if(focus){{var h=steps[cur].querySelector('h3');if(h){{h.setAttribute('tabindex','-1');h.focus();}}}}
      if(location.hash!=='#paso-'+(cur+1))history.pushState(null,'','#paso-'+(cur+1));
    }}
    function go(i,focus){{cur=Math.max(0,Math.min(n-1,i));max=Math.max(max,cur);render(focus);window.scrollTo({{top:0,behavior:'smooth'}});}}
    function validate(){{var bad=[].slice.call(steps[cur].querySelectorAll('[data-validate]')).filter(function(c){{var empty=!c.value.trim();c.setAttribute('aria-invalid',empty);var m=c.parentElement.querySelector('.field-error');if(empty&&!m){{m=document.createElement('span');m.className='field-error';m.id=c.id+'-err';m.textContent='Completa este dato para continuar.';c.parentElement.appendChild(m);c.setAttribute('aria-describedby',m.id);}}else if(!empty&&m)m.remove();return empty;}});ol.children[cur].classList.toggle('is-error',bad.length>0);if(bad.length)bad[0].focus();return !bad.length;}}
    next.addEventListener('click',function(){{if(validate())go(cur+1,true);}});
    prev.addEventListener('click',function(){{go(cur-1,true);}});
    [].forEach.call(ol.querySelectorAll('button'),function(b,i){{b.addEventListener('click',function(){{if(i<=max)go(i,true);}});}});
    w.querySelectorAll('[data-wgoto]').forEach(function(b){{b.addEventListener('click',function(){{go(+b.getAttribute('data-wgoto')-1,true);}});}});
    var tg=w.querySelector('.wiz-toggle');if(tg)tg.addEventListener('click',function(){{var o=ol.classList.toggle('is-open');tg.setAttribute('aria-expanded',o);tg.textContent=o?'Ocultar pasos':'Ver pasos';}});
    var sm=w.querySelector('.wiz-summary');function sumMode(){{if(sm)sm.open=!window.matchMedia('(max-width:1180px)').matches;}}sumMode();window.addEventListener('resize',sumMode);
    if(sm)sm.querySelector('summary').addEventListener('click',function(e){{if(!window.matchMedia('(max-width:1180px)').matches)e.preventDefault();}});
    function fromHash(){{var m=/^#paso-(\d)$/.exec(location.hash);if(m){{var i=+m[1]-1;if(i<=max||i===0){{cur=i;render(false);}}}}}}
    window.addEventListener('popstate',fromHash);var m0=/^#paso-(\d)$/.exec(location.hash);if(m0){{max=+m0[1]-1;cur=max;}}render(false);
  }});
}})();
if(window.wfApplyRole) window.wfApplyRole();
window.wfReady=true;
</script>
</body>
</html>'''
    open(os.path.join(ROOT,fname),"w").write(html)

def table(cols, rows, h=46, sede=None):
    """sede = índice de la columna cuyo valor (Quito/Valle/Ambato) filtra la fila con el selector global."""
    hd="".join(f'<div style="padding:10px 12px;font-weight:700;font-size:13px;border-bottom:2px solid {INK}">{c}</div>' for c in cols)
    body=""
    for r in rows:
        cells="".join(f'<div style="padding:12px;font-size:13px;border-bottom:1px solid {LINE};min-height:{h}px;box-sizing:border-box;display:flex;align-items:center;min-width:0;overflow-wrap:anywhere">{c}</div>' for c in r)
        sd=""
        if sede is not None:
            import re as _re
            m=_re.search(r"Quito|Valle|Ambato|Todas", str(r[sede]))
            if m: sd=f' data-sede="{m.group(0)}"'
        body+=f'<div class="wf-row" style="display:contents"{sd}>{cells}</div>'
    import json as _j
    empty=f'<div class="wf-empty" style="display:none;grid-column:1/-1;padding:24px;text-align:center;color:{MUTE};font-size:14px">Sin resultados con estos filtros</div>'
    return f'<div class="wf-table" data-cols=\'{_j.dumps(cols,ensure_ascii=False)}\' style="display:grid;grid-template-columns:repeat({len(cols)}, minmax(0, 1fr));border:2px solid {INK}">{hd}{body}{empty}</div>'

def tabs(items, active, panels=None, roles=None):
    """items: lista de etiquetas o (etiqueta, href). panels: dict etiqueta -> html del panel.
    Las pestañas con panel cambian de contenido en la misma página; las que tienen href navegan."""
    panels=panels or {}; roles=roles or {}
    bar=""; body=""
    for t in items:
        label,href = t if isinstance(t,tuple) else (t,None)
        on = label==active
        rl=f' data-roles="{roles[label]}"' if label in roles else ""
        st=f"padding:10px 16px;font-size:14px;font-family:inherit;color:{INK};background:none;border:0;border-bottom:3px solid {INK if on else 'transparent'};font-weight:{700 if on else 400};cursor:pointer;text-decoration:none"
        if href:
            bar+=f'<a href="{href}" role="tab"{rl} style="{st}">{label}</a>'
        else:
            bar+=f'<button type="button" role="tab" data-tab="{label}"{rl} aria-selected="{"true" if on else "false"}" style="{st}">{label}</button>'
    for label,content in panels.items():
        on = label==active
        rl=f' data-roles="{roles[label]}"' if label in roles else ""
        body+=f'<div role="tabpanel" data-panel="{label}"{rl} style="display:{"flex" if on else "none"};flex-direction:column;gap:20px">{content}</div>'
    return f'<div class="tabs" role="tablist" style="display:flex;flex-wrap:wrap;gap:4px;border-bottom:2px solid {LINE}">{bar}</div>{body}'

def form(fields, cols=2):
    out=""
    for i,f in enumerate(fields):
        out+=f'<div style="display:flex;flex-direction:column;gap:6px"><label for="f{i}" style="font-size:13px;font-weight:600">{f}</label><input id="f{i}" style="min-height:44px;padding:0 12px;border:2px solid {LINE};font-size:14px"></div>'
    return f'<div style="display:grid;grid-template-columns:repeat({cols}, minmax(0, 1fr));gap:16px">{out}</div>'

# ---------- Componentes de detalle (sin cajas grises) ----------
SEDES=["Todas","Quito","Valle","Ambato","Cuenca"]
def sv(todas,quito,valle,ambato,cuenca=None):
    """Valor que cambia con el selector de sede global."""
    import json as _j
    d=_j.dumps({"Todas":str(todas),"Quito":str(quito),"Valle":str(valle),"Ambato":str(ambato),"Cuenca":str(ambato if cuenca is None else cuenca)},ensure_ascii=False).replace("'","&#39;")
    return f"<span data-sv='{d}'>{todas}</span>"

def kpi(label, value, sub=""):
    return (f'<div style="border:2px solid {INK};padding:14px 16px;display:flex;flex-direction:column;gap:4px;min-width:0">'
            f'<span style="font-size:12px;color:{MUTE};text-transform:uppercase;letter-spacing:.04em">{label}</span>'
            f'<span style="font-size:26px;font-weight:700;line-height:1.1">{value}</span>'
            + (f'<span style="font-size:12px;color:{MUTE}">{sub}</span>' if sub else '') + '</div>')
def agg(kind, tid, fmt=""):
    """Cifra viva: se recalcula sobre las filas visibles de la tabla tid (JS). kind: 'count' | 'count:Col=Valor' | 'sum:Col' | 'avg:Col' | 'pct:Col=Valor' | 'distinct:Col'.
    fmt: 'money' | 'int' | 'pct' | 'money0' (sin decimales). Vacío = se deduce de los datos."""
    return f'<span data-agg="{kind}" data-tid="{tid}" data-fmt="{fmt}">…</span>'
PERIODOS=["Este mes","Hoy","Ayer","Esta semana","Del 1 al 15","Del 16 a fin de mes","Mes anterior","Este trimestre","Este año","Todo el período"]
def kpis(items):
    return f'<div style="display:grid;grid-template-columns:repeat({len(items)}, minmax(0, 1fr));gap:16px">'+"".join(kpi(*i) for i in items)+'</div>'

_fid=[0]
def _nid():
    _fid[0]+=1; return f"c{_fid[0]}"
CTL=f"min-height:40px;padding:0 10px;border:2px solid {LINE};font:inherit;font-size:14px;background:#fff;color:{INK};width:100%"
def sel(label, options, w="160px", col=None):
    """Dentro de filters(): filtra la tabla siguiente por la columna `col` (por defecto, la columna que se llama igual que la etiqueta). col=False no filtra."""
    i=_nid(); opts="".join(f'<option>{o}</option>' for o in options)
    fc="" if col is False else f' data-fcol="{col or label}"'
    return f'<label style="display:flex;flex-direction:column;gap:4px;width:{w};font-size:12px;color:{MUTE}">{label}<select id="{i}"{fc} style="{CTL}">{opts}</select></label>'
def search(label, placeholder, w="280px"):
    i=_nid()
    return f'<label style="display:flex;flex-direction:column;gap:4px;width:{w};font-size:12px;color:{MUTE}">{label}<input id="{i}" type="search" data-fcol="*" placeholder="{placeholder}" style="{CTL}"></label>'
def dates(label="Rango de fechas", a="2026-10-01", b="2026-10-31"):
    i=_nid()
    return (f'<div style="display:flex;flex-direction:column;gap:4px;font-size:12px;color:{MUTE}"><label for="{i}">{label}</label>'
            f'<div style="display:flex;gap:6px;align-items:center"><input id="{i}" type="date" value="{a}" style="{CTL};width:150px"><span>a</span><input type="date" value="{b}" aria-label="Hasta" style="{CTL};width:150px"></div></div>')
def filters(*ctrls, actions=""):
    return '<div class="wf-filters" style="display:flex;flex-wrap:wrap;gap:12px;align-items:flex-end">'+"".join(ctrls)+(f'<div style="margin-left:auto;display:flex;flex-wrap:wrap;gap:12px;align-items:center">{actions}</div>' if actions else '')+'</div>'

def note(text, kind="info"):
    col={"info":ACC,"warn":"#b45309","ok":"#047857"}[kind]
    return f'<p style="margin:0;padding:10px 14px;border-left:4px solid {col};background:#f9fafb;font-size:13px;line-height:1.5;color:{INK}">{text}</p>'
def kv(*pairs):
    return '<div style="display:flex;flex-wrap:wrap;gap:6px 20px;font-size:14px;align-items:center">'+"".join(f'<span><span style="color:{MUTE}">{k}</span> <b>{v}</b></span>' for k,v in pairs)+'</div>'
def badge(text, kind="neutral"):
    bg={"neutral":FILL,"ok":"#d1fae5","warn":"#fef3c7","bad":"#fee2e2"}[kind]
    return f'<span style="display:inline-block;padding:2px 8px;border-radius:999px;background:{bg};font-size:12px;font-weight:600">{text}</span>'
def progress(pct, label=""):
    return (f'<div style="display:flex;flex-direction:column;gap:4px;font-size:13px"><div style="display:flex;justify-content:space-between"><span>{label}</span><b>{pct}%</b></div>'
            f'<div style="height:10px;background:{FILL};border:1px solid {LINE}"><div style="width:{pct}%;height:100%;background:{INK}"></div></div></div>')
def hbars(items, unit=""):
    mx=max(v for _,v in items) or 1; out=""
    for l,v in items:
        out+=(f'<div style="display:grid;grid-template-columns:150px 1fr 80px;gap:10px;align-items:center;font-size:13px"><span>{l}</span>'
              f'<div style="height:16px;background:{FILL}"><div style="width:{v/mx*100:.0f}%;height:100%;background:{INK}"></div></div><b style="text-align:right">{unit}{v:,}{"%" if unit=="" and mx<=100 else ""}</b></div>')
    return f'<div style="display:flex;flex-direction:column;gap:8px">{out}</div>'
def vbars(groups, series, h=150):
    cols=[INK,"#9ca3af","#d1d5db"]; mx=max(v for _,vs in groups for v in vs) or 1
    g="".join('<div style="display:flex;flex-direction:column;align-items:center;gap:6px;flex:1"><div style="display:flex;align-items:flex-end;gap:3px;height:%dpx">'%h+
              "".join(f'<div title="{series[i]}: {v}" style="width:22px;height:{v/mx*h:.0f}px;background:{cols[i]};position:relative"><span style="position:absolute;top:-16px;left:50%;transform:translateX(-50%);font-size:11px">{v}</span></div>' for i,v in enumerate(vs))+
              f'</div><span style="font-size:12px;text-align:center">{l}</span></div>' for l,vs in groups)
    leg="".join(f'<span style="display:inline-flex;align-items:center;gap:6px;font-size:12px"><i style="width:12px;height:12px;background:{cols[i]};display:inline-block"></i>{n}</span>' for i,n in enumerate(series))
    return f'<div style="display:flex;flex-direction:column;gap:10px;padding-top:16px"><div style="display:flex;gap:8px;border-bottom:1px solid {LINE};padding-bottom:6px">{g}</div><div style="display:flex;gap:16px">{leg}</div></div>'
def linechart(labels, series, h=160):
    W=600; cols=[INK,"#9ca3af","#60a5fa"]; mx=max(v for vs in series.values() for v in vs) or 1
    n=len(labels); xs=[40+i*(W-60)/(n-1) for i in range(n)]
    paths=""
    for k,(name,vs) in enumerate(series.items()):
        pts=" ".join(f"{xs[i]:.0f},{h-20-(v/mx)*(h-40):.0f}" for i,v in enumerate(vs))
        paths+=f'<polyline fill="none" stroke="{cols[k]}" stroke-width="2.5" points="{pts}"/>'
    axis="".join(f'<text x="{xs[i]:.0f}" y="{h-4}" font-size="12" text-anchor="middle" fill="{MUTE}">{l}</text>' for i,l in enumerate(labels))
    grid="".join(f'<line x1="40" x2="{W-20}" y1="{h-20-(h-40)*f:.0f}" y2="{h-20-(h-40)*f:.0f}" stroke="{FILL}"/><text x="36" y="{h-16-(h-40)*f:.0f}" font-size="12" text-anchor="end" fill="{MUTE}">{mx*f:.0f}</text>' for f in (0,.5,1))
    leg="".join(f'<span style="display:inline-flex;align-items:center;gap:6px;font-size:12px"><i style="width:16px;height:3px;background:{cols[k]};display:inline-block"></i>{n}</span>' for k,n in enumerate(series))
    return f'<div style="display:flex;flex-direction:column;gap:8px"><svg viewBox="0 0 {W} {h}" style="width:100%;height:auto" role="img" aria-label="Gráfico de líneas">{grid}{paths}{axis}</svg><div style="display:flex;gap:16px">{leg}</div></div>'
def funnel(stages):
    mx=stages[0][1]; out=""
    for i,(l,v) in enumerate(stages):
        conv=f' · {v/stages[i-1][1]*100:.0f}% del paso anterior' if i else ''
        out+=f'<div style="display:flex;align-items:center;gap:12px;font-size:13px"><div style="width:{v/mx*100:.0f}%;min-width:70px;background:{INK};color:#fff;padding:8px 10px;font-weight:600;box-sizing:border-box">{v:,}</div><span>{l}{conv}</span></div>'
    return f'<div style="display:flex;flex-direction:column;gap:6px">{out}</div>'
def stacked(parts):
    cols=[INK,"#6b7280","#9ca3af","#d1d5db"]
    bar="".join(f'<div title="{l} {p}%" style="width:{p}%;background:{cols[i%4]};height:100%"></div>' for i,(l,p) in enumerate(parts))
    leg="".join(f'<span style="display:inline-flex;align-items:center;gap:6px;font-size:12px"><i style="width:12px;height:12px;background:{cols[i%4]};display:inline-block"></i>{l} <b>{p}%</b></span>' for i,(l,p) in enumerate(parts))
    return f'<div style="display:flex;flex-direction:column;gap:8px"><div style="display:flex;height:24px;border:1px solid {LINE}">{bar}</div><div style="display:flex;flex-wrap:wrap;gap:12px">{leg}</div></div>'
def upload(label, hint):
    i=_nid()
    return (f'<div style="border:2px dashed {LINE};padding:20px;display:flex;flex-direction:column;align-items:center;gap:8px;text-align:center;font-size:13px;width:100%;box-sizing:border-box">'
            f'<label for="{i}" style="font-weight:600">{label}</label><input id="{i}" type="file" style="font:inherit;font-size:13px"><span style="color:{MUTE}">{hint}</span></div>')
def pager(total, per=20):
    pages="".join(f'<a href="#" aria-label="Página {n}" style="padding:4px 10px;border:1px solid {LINE};text-decoration:none;color:{"#fff" if n==1 else INK};background:{INK if n==1 else "#fff"}">{n}</a>' for n in (1,2,3))
    return (f'<div class="wf-pager" style="display:flex;align-items:center;gap:12px;font-size:13px;color:{MUTE}"><span>{total} registros · {per} por página<span class="wf-shown"></span></span>'
            f'<span style="margin-left:auto;display:flex;gap:4px">{pages}<a href="#" aria-label="Siguiente" style="padding:4px 10px;border:1px solid {LINE};text-decoration:none;color:{INK}">›</a></span></div>')
def logo():
    return f'<div style="display:flex;flex-direction:column;align-items:center;gap:2px;padding:8px 0"><span style="font-size:22px;font-weight:700;letter-spacing:.12em">CAMBRIDGE</span><span style="font-size:11px;color:{MUTE};letter-spacing:.2em;text-transform:uppercase">School of Languages</span></div>'
def ai(items, ask="¿Qué más quieres saber?", open_=False):
    """Desactivado a pedido del cliente: las observaciones viven en Insights.html y en el asistente flotante. Se conserva la firma para no tocar las páginas."""
    return ""
    """Acordeón 'Asistente': cerrado muestra el conteo; abierto, hasta 3 observaciones con enlace."""
    items=items[:3]
    lis="".join(f'<li><span class="ai-dot" aria-hidden="true"></span><span class="ai-text">{t}</span><a class="ai-link" href="{h}">{l}</a></li>' for t,l,h in items)
    return (f'<details class="ai"{" open" if open_ else ""}><summary><span class="ai-spark" aria-hidden="true">{ico("spark","nav-ico")}</span><span class="ai-title"><b>Asistente</b><small>{len(items)} observaciones para ti · según tu rol y sede</small></span><span class="ai-caret" aria-hidden="true"><span class="chev"></span></span></summary>'
            f'<ul>{lis}</ul><div class="ai-ask"><button type="button" class="btn btn-primary btn-ask" data-ask="{ask}">{ico("spark","nav-ico")}&nbsp;Preguntar al asistente</button><a href="Insights.html" class="btn">Ver todos los insights</a></div></details>')
def flow(steps):
    return '<ol style="margin:0;padding:0;list-style:none;display:flex;flex-wrap:wrap;gap:6px;align-items:center;font-size:13px">'+"".join((f'<li style="padding:6px 10px;border:1px solid {INK}">{st}</li>'+('<li aria-hidden="true">→</li>' if i<len(steps)-1 else '')) for i,st in enumerate(steps))+'</ol>'


def row(*cells, gap=16):
    return f'<div style="display:flex;flex-wrap:wrap;gap:{gap}px;align-items:center">'+"".join(cells)+'</div>'

def two(a,b, ratio="1fr 1fr"):
    return f'<div style="display:grid;grid-template-columns:{ratio};gap:20px">{a}{b}</div>'

def card(title, inner):
    return f'<section style="border:2px solid {INK};padding:16px;display:flex;flex-direction:column;gap:12px"><h2 style="margin:0;font-size:16px">{title}</h2>{inner}</section>'

def li(items):
    return '<ul style="margin:0;padding-left:18px;font-size:14px;line-height:1.7">'+"".join(f"<li>{i}</li>" for i in items)+'</ul>'

# ================= TEMA MOCKUP · identidad Cambridge (sobrescribe los helpers lo-fi) =================
NAVY="#1D3F8F"; NAVY2="#152F6B"; RED="#D62839"; YELLOW="#F6C21C"; SKY="#4FA3DC"; OK="#1B9E77"; WARN="#C9900A"
CH=["#1D3F8F","#4A68B8","#7F97D3","#B3C2E8"]  # paleta de gráficos: azules, pizarra y verde azulado; el rojo y el ámbar quedan para estados
SVG={
 "home":"<path d='M3 11l9-8 9 8v9a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z'/>",
 "users":"<circle cx='9' cy='8' r='3.5'/><path d='M2.5 20a6.5 6.5 0 0 1 13 0'/><path d='M16 4a3.5 3.5 0 0 1 0 7M21.5 20a6.5 6.5 0 0 0-5-6.3'/>",
 "book":"<path d='M4 4.5A2.5 2.5 0 0 1 6.5 2H20v16H6.5A2.5 2.5 0 0 0 4 20.5z'/><path d='M4 20.5V4.5M8 6h8'/>",
 "cal":"<rect x='3' y='5' width='18' height='16' rx='2'/><path d='M3 10h18M8 3v4M16 3v4'/>",
 "grad":"<path d='M2 9l10-5 10 5-10 5z'/><path d='M6 11.5V16c0 1.5 3 3 6 3s6-1.5 6-3v-4.5M22 9v6'/>",
 "plus":"<circle cx='12' cy='12' r='9'/><path d='M12 8v8M8 12h8'/>",
 "doc":"<path d='M6 2h8l5 5v13a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2z'/><path d='M14 2v6h6M8 13h8M8 17h5'/>",
 "coin":"<circle cx='12' cy='12' r='9'/><path d='M15 9.5a3 3 0 0 0-3-1.5c-1.7 0-3 .9-3 2s1.3 2 3 2 3 .9 3 2-1.3 2-3 2a3 3 0 0 1-3-1.5M12 6v2M12 16v2'/>",
 "check":"<path d='M20 6L9 17l-5-5'/>",
 "box":"<path d='M21 8l-9-5-9 5v8l9 5 9-5z'/><path d='M3 8l9 5 9-5M12 13v8'/>",
 "swap":"<path d='M4 7h13l-3-3M20 17H7l3 3'/>",
 "chart":"<path d='M4 20V10M10 20V4M16 20v-7M22 20H2'/>",
 "trend":"<path d='M3 17l6-6 4 4 8-8'/><path d='M15 7h6v6'/>",
 "lock":"<rect x='4' y='10' width='16' height='11' rx='2'/><path d='M8 10V7a4 4 0 0 1 8 0v3'/>",
 "cog":"<circle cx='12' cy='12' r='3'/><path d='M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z'/>",
 "compass":"<circle cx='12' cy='12' r='9'/><path d='M15.5 8.5l-2 5-5 2 2-5z'/>",
 "plug":"<path d='M9 2v6M15 2v6M6 8h12v4a6 6 0 0 1-12 0zM12 18v4'/>",
 "search":"<circle cx='11' cy='11' r='7'/><path d='M20 20l-3.5-3.5'/>",
 "bell":"<path d='M6 8a6 6 0 0 1 12 0c0 7 3 9 3 9H3s3-2 3-9'/><path d='M10 21h4'/>",
 "spark":"<path d='M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8z'/>",
 "mail":"<rect x='3' y='5' width='18' height='14' rx='2'/><path d='M3 7l9 6 9-6'/>",
 "phone":"<path d='M5 3h4l2 5-2.5 1.5a11 11 0 0 0 6 6L16 13l5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 5a2 2 0 0 1 2-2z'/>",
 "pin":"<path d='M12 22s7-7 7-12a7 7 0 0 0-14 0c0 5 7 12 7 12z'/><circle cx='12' cy='10' r='2.5'/>",
 "id":"<rect x='3' y='5' width='18' height='14' rx='2'/><circle cx='9' cy='12' r='2.5'/><path d='M14 10h4M14 14h4'/>",
 "play":"<circle cx='12' cy='12' r='9'/><path d='M10 8.5v7l6-3.5z'/>",
 "clock":"<circle cx='12' cy='12' r='9'/><path d='M12 7v5l3 2'/>",
 "medal":"<circle cx='12' cy='9' r='5'/><path d='M8.5 13.5L7 22l5-3 5 3-1.5-8.5'/>",
 "edit":"<path d='M12 20h9M16.5 3.5a2.1 2.1 0 1 1 3 3L7 19l-4 1 1-4z'/>",
 "chat":"<path d='M21 12a8 8 0 0 1-11.6 7.1L4 21l1.9-4.6A8 8 0 1 1 21 12z'/>",
}
# íconos de las pestañas (mismo trazo que el menú lateral)
SVG.update({
 "grid":'<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/>',
 "steps":'<path d="M10 6h10M10 12h10M10 18h10"/><path d="M3.5 6l1.5 1.5L7.5 5M3.5 12l1.5 1.5L7.5 11M3.5 18l1.5 1.5L7.5 17"/>',
 "hourglass":'<path d="M7 3h10M7 21h10M8 3v3.5L12 12l-4 5.5V21M16 3v3.5L12 12l4 5.5V21"/>',
 "receipt":'<path d="M6 3h12v18l-3-2-3 2-3-2-3 2z"/><path d="M9 8h6M9 12h6M9 16h3"/>',
 "card":'<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3 10h18M7 15h4"/>',
 "percent":'<path d="M19 5L5 19"/><circle cx="7" cy="7" r="2.5"/><circle cx="17" cy="17" r="2.5"/>',
 "target":'<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1.2"/>',
 "funnel":'<path d="M3 4h18l-7 8.5V19l-4 2v-8.5z"/>',
 "history":'<path d="M3 12a9 9 0 1 0 2.6-6.4L3 8"/><path d="M3 3v5h5M12 7.5V12l3 2"/>',
 "alert":'<path d="M12 3.5l9.5 16.5h-19z"/><path d="M12 10v4.5M12 17.5h.01"/>',
 "trash":'<path d="M4 7h16M10 11v6M14 11v6M6 7l1 13h10l1-13M9 7V4h6v3"/>',
 "shield":'<path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/><path d="M9 12l2 2 4-4"/>',
 "userplus":'<circle cx="9" cy="8" r="4"/><path d="M2 21c0-4 3-6.5 7-6.5s7 2.5 7 6.5M19 8v6M16 11h6"/>',
 "list":'<path d="M9 6h12M9 12h12M9 18h12"/><path d="M4 6h.01M4 12h.01M4 18h.01"/>',
})
import unicodedata as _ud
_TAB_ICO=[
 (r"^inicio$","home"),
 (r"^asistencia","cal"),
 (r"resumen|panorama|indicadores|hoy y|vista general","grid"),
 (r"lista de espera|espera","hourglass"),
 (r"indexad","userplus"),
 (r"profesor|docente|teacher","grad"),
 (r"seguimiento diario|calendario|horario|semana|sesion|agenda","cal"),
 (r"seguimiento|etapa|flujo|proceso|paso|ciclo|hoja de ruta","steps"),
 (r"historial|movimiento|log|bitacora|auditoria","history"),
 (r"alerta|riesgo|rechaz|vencid|por validar|retenid","alert"),
 (r"papelera|anulad|eliminad","trash"),
 (r"factura|nota de credito|ride|sri|envio","receipt"),
 (r"pago|cobro|caja|transferencia|link|cartera|conciliacion|tarjeta|datafono","card"),
 (r"comision|descuento|tarifa|pay scale|precio","percent"),
 (r"meta","target"),
 (r"origen|embudo|lead|conversion|kommo","funnel"),
 (r"kpi|matriz|consolidado|reporte|grafico|tablero|capacidad|ocupacion|desempeno|rendimiento|metric","chart"),
 (r"aprobac|rol|usuario|permiso|acceso|seguridad","shield"),
 (r"reapertura|rematric|continuidad|cambio|traslado","swap"),
 (r"examen|certific|logro","medal"),
 (r"venta|ingreso","trend"),
 (r"estudiante|candidat|matriculad|grupo|asesor|equipo|empleado|personal","users"),
 (r"inventario|stock|libro|producto|pedido|mercader|activo|codigo|entrega","box"),
 (r"nivel|credito|programa|curso|modulo|clase","book"),
 (r"archivo|documento|contrato|plantilla|condicion","doc"),
 (r"configura|regla|parametro|integracion|automatiz|ajuste","cog"),
 (r"correo|mensaje|notific|whatsapp|chat","chat"),
 (r"dato|ficha|perfil|cliente|empresa|contacto","id"),
 (r"lista|todas|todos|listado","list"),
]
def tab_ico(label):
    t=_ud.normalize("NFKD",re.sub(r"<[^>]+>","",str(label))).encode("ascii","ignore").decode().lower()
    for pat,name in _TAB_ICO:
        if re.search(pat,t): return ico(name,"t-ico")
    return ico("doc","t-ico")
def ico(name, cls="nav-ico"):
    return f'<span class="{cls}" aria-hidden="true"><svg viewBox="0 0 24 24">{SVG.get(name,"")}</svg></span>'
ICON={"Contratos docentes":"doc","Precios y márgenes":"coin","Indexados entre sedes":"swap","Personal y horas extras":"clock","Presupuestos":"coin","Marcar clase":"pin","Contratación":"id","Reclutamiento":"users","Tienda en línea":"box","Tablero comercial":"chart","Exámenes":"medal","Programas":"grad","Leads":"trend","Empresas":"id","Insights de IA":"spark","Inicio":"home","Estudiantes":"users","Cursos":"book","Sesiones":"cal","Profesores":"grad","Nueva matrícula":"plus","Facturación":"doc","Comisiones":"coin","Aprobaciones":"check","Stock por sede":"box","Entregas de libros":"check","Rematrícula":"swap","Movimientos y pedidos":"swap","Reportes":"chart","Dashboard ejecutivo":"trend","Usuarios y roles":"lock","Configuración":"cog","Audit log":"compass","Integraciones":"plug","Automatizaciones":"cog"}

def btn(label, href=None, primary=False, action=None, next=None, kind=None, disabled_reason=None, save=None):
    """save='lista': al confirmar (o al navegar) guarda los campos del formulario en localStorage y la lista destino (ltable) muestra el registro nuevo."""
    if href is None and action is None:
        a=ACTIONS.get(label)
        if isinstance(a,str): href=a
        elif a: action,next=a
    k=kind or ("primary" if primary else ("danger" if label in ("Rechazar","Anular matrícula","Marcar no dictada","Reversar y anular","Anular factura","Eliminar matrícula","Retirar estudiante") else ""))
    cls="btn"+(f" btn-{k}" if k else "")
    if disabled_reason:
        i=_nid(); return f'<span class="btn-wrap"><button type="button" class="{cls}" aria-disabled="true" aria-describedby="{i}">{label}</button> <small class="why" id="{i}">{disabled_reason}</small></span>'
    sv_=f' data-save="{save}"' if save else ""
    if href: return f'<a href="{href}" class="{cls}"{sv_}>{label}</a>'
    if action is None: raise ValueError(f"Botón sin destino ni acción: {label}")
    if re.match(r"^(Exportar|Descargar)", label) and label not in ("Descargar expediente",):
        # Exportación real en la demo: CSV (abre en Excel) de las tablas visibles, PDF por impresión del navegador, XML de ejemplo.
        kind_="pdf" if "PDF" in label or label in ("Descargar certificado","Descargar factura","Descargar facturas pendientes") else ("xml" if "XML" in label else ("xlsx" if "Excel" in label or label=="Exportar" else "csv"))
        return f'<button type="button" class="{cls}" data-export="{kind_}" title="{action}">{label}</button>'
    nx=f' data-next="{next}"' if next else ""
    return f'<button type="button" class="{cls}" data-action="{action}"{nx}{sv_}>{label}</button>'

def _top_elems(html):
    """Divide HTML en sus elementos de primer nivel (para repartir acciones entre visibles y menú)."""
    out=[]; depth=0; start=None
    for m in re.finditer(r'<(/?)([a-zA-Z0-9]+)[^>]*?(/?)>', html):
        closing, tag, selfc = m.group(1), m.group(2).lower(), m.group(3)
        if tag in ("br","img","input","hr","path","circle","rect","line","polyline","polygon"):
            if depth==0 and not closing: out.append(m.group(0))
            continue
        if not closing and not selfc:
            if depth==0: start=m.start()
            depth+=1
        elif closing:
            depth-=1
            if depth==0 and start is not None: out.append(html[start:m.end()]); start=None
    return out
def more_menu(items_html, label="Más acciones"):
    i=_nid()
    return f'<div class="more"><button type="button" class="btn" data-menu aria-haspopup="menu" aria-expanded="false" aria-controls="{i}">{label} <span class="chev chev-d" aria-hidden="true"></span></button><div class="menu-pop" id="{i}" role="menu" hidden>{items_html}</div></div>'
def rowmenu(items_html, label="Acciones"):
    """Menú '⋯' de una fila (acciones múltiples)."""
    i=_nid()
    return f'<div class="more"><button type="button" class="btn kebab" data-menu aria-haspopup="menu" aria-expanded="false" aria-controls="{i}" aria-label="{label}">⋯</button><div class="menu-pop" id="{i}" role="menu" hidden>{items_html}</div></div>'
def split_actions(actions, keep=2):
    """Un primario + otra acción visibles; el resto va a 'Más acciones'."""
    els=_top_elems(actions)
    # solo los botones se agrupan; el texto (estado, totales) queda siempre a la vista
    btns=[e for e in els if 'class="btn' in e or "class='btn" in e or 'btn-' in e]
    if len(btns)<=keep: return actions
    prim=[e for e in btns if 'btn-primary' in e][:1]
    rest=[e for e in btns if e not in prim]
    vis=prim+rest[:keep-len(prim)]
    info=[e for e in els if e not in btns]
    return "".join(info)+"".join(vis)+more_menu("".join(e for e in btns if e not in vis))

def nav(active):
    active=NAV_ALIAS.get(active,active); out=""
    for area,items in NAV:
        items=[(n,h,r) for n,h,r in items if h not in HIDDEN]
        if not items: continue
        roles=",".join(sorted({c for _,_,r in items for c in r.split(",")}))
        links="".join(f'<a href="{h}" data-roles="{r}" class="nav-link{" active" if n==active else ""}">{ico(ICON.get(n,"doc"))}{n}</a>' for n,h,r in items)
        if not area:
            out+=f'<div data-roles="{roles}" class="nav-group-root">{links}</div>'; continue
        has_active=any(n==active for n,_,_ in items)
        out+=(f'<details class="nav-group" data-roles="{roles}" data-area="{area}"{" open" if has_active or (active=="Inicio" and area in ("Académico","Comercial")) else ""}{" data-active" if has_active else ""}>'
              f'<summary class="nav-area"><span>{area}</span><span class="nav-caret chev"></span></summary>{links}</details>')
    return out

_PARTS_LOG=[]
def _part_kind(pt):
    """Clasifica una parte de la página: 'hero' (cabecera de detalle), 'block' (tarjeta o fila de tarjetas con título) u 'other'."""
    if not isinstance(pt,str) or not pt.strip(): return "empty",""
    x=pt.lstrip(); roles=""
    m=re.match(r'<(?:div|span) data-roles="([^"]+)" style="display:contents">',x)
    if m: roles=m.group(1); x=x[m.end():].lstrip()
    if x.startswith('<section class="card hero">'): return "hero",roles
    if x.startswith('<section class="card') or x.startswith('<div class="grid'):
        if re.search(r'<h2>',x): return "block",roles
    return "other",roles
def _part_title(pt):
    hs=[re.sub(r"<[^>]+>","",h).strip() for h in re.findall(r'<h2>(.*?)</h2>',pt,re.S)[:2]]
    def corto(t):
        t=re.split(r" · | \(|: ",t)[0].strip()
        if len(t)>28:
            w=t.split(); t=""
            for x in w:
                if len((t+" "+x).strip())>28: break
                t=(t+" "+x).strip()
            # no terminar en una palabra de enlace ni en coma
            while t and t.split()[-1].lower().strip(",") in ("de","del","la","las","el","los","y","e","para","en","esta","este","a","con","por"): t=" ".join(t.split()[:-1])
        return t.rstrip(",")
    hs=[corto(h) for h in hs if h]
    if len(hs)==2 and len(hs[0])+len(hs[1])<=30: return hs[0]+" y "+hs[1].lower()
    return hs[0] if hs else "Más"
def _por_partes(title, parts):
    """Páginas largas: cada bloque con título pasa a ser una pestaña; la cabecera de detalle queda arriba, siempre visible.
    No toca páginas que ya tienen pestañas, asistentes ni formularios con pie fijo."""
    body="".join(p for p in parts if isinstance(p,str))
    if title=="Inicio" or 'role="tablist"' in body or 'class="wizard' in body or 'class="form-foot"' in body or 'data-plan' in body or 'form-grid' in body: return parts
    kinds=[_part_kind(p) for p in parts]
    top=[];i=0
    while i<len(parts) and kinds[i][0] in ("hero","empty"): top.append(parts[i]); i+=1
    groups=[]  # [titulo, html, roles]
    lead=""
    while i<len(parts):
        k,r=kinds[i]; pt=parts[i] if isinstance(parts[i],str) else ""
        if k=="block": groups.append([_part_title(pt),pt,r])
        elif groups: groups[-1][1]+=pt
        else: lead+=pt
        i+=1
    if lead.strip(): groups.insert(0,["Resumen" if top else _part_title(f"<h2>{title}</h2>"),lead,""])
    if len(groups)<3: return parts
    seen={}
    for g in groups:
        n=seen.get(g[0],0); seen[g[0]]=n+1
        if n: g[0]=f"{g[0]} {n+1}"
    _PARTS_LOG.append((title,[g[0] for g in groups]))
    roles={g[0]:g[2] for g in groups if g[2]}
    return top+[tabs([g[0] for g in groups],groups[0][0],panels={g[0]:g[1] for g in groups},roles=roles)]
def shell(title, active, *parts, subtitle="", actions=""):
    parts=list(parts)
    if not actions:
        # la acción principal de un listado vive junto al h1, igual en todas las pantallas
        for k,pt in enumerate(parts):
            if isinstance(pt,str) and pt.startswith('<div class="wf-filters filters"') and '<!--P-->' in pt:
                a=pt.index('<!--P-->'); b=pt.index('<!--/P-->')
                actions=pt[a+8:b]; parts[k]=pt[:a]+pt[b+9:]
                break
    # en una página de detalle, las acciones de la cabecera suben junto al h1 (la tarjeta queda con los datos);
    # si ya hay un primario arriba, se suman como secundarias en "Más acciones"
    for k,pt in enumerate(parts):
        if isinstance(pt,str) and pt.startswith('<section class="card hero">') and '<!--HA-->' in pt:
            a=pt.index('<!--HA-->'); b=pt.index('<!--/HA-->')
            if 'btn' in pt[a:b]:
                ha=pt[a+9:b]; parts[k]=pt[:a]+pt[b+10:]
                if not actions: actions=ha
                else:
                    sec="".join(e for e in _top_elems(ha) if 'class="more"' not in e)+"".join(re.findall(r'<div class="menu-pop"[^>]*>(.*?)</div></div>',ha,re.S))
                    actions=actions+more_menu(sec)
            break
    for k,pt in enumerate(parts):
        if isinstance(pt,str) and '<!--SAVED-->' in pt:
            a=pt.index('<!--SAVED-->'); b=pt.index('<!--/SAVED-->')
            actions=pt[a+12:b]+actions; parts[k]=pt[:a]+pt[b+13:]
    parts=_por_partes(title, parts)
    body="".join(parts).replace('<!--P-->','').replace('<!--/P-->','').replace('<!--HA-->','').replace('<!--/HA-->','')
    act=NAV_ALIAS.get(active,active)
    parent=next(((n,h) for _,items in NAV for n,h,_ in items if n==act),None)
    path=(f'<a href="{parent[1]}">{parent[0]}</a> / {title}' if parent and not title.startswith(parent[0]) else (subtitle or ""))
    back=parent[1] if parent and parent[0]!=title else "Home.html"
    crumb=(f'<a href="{parent[1]}" class="crumb-parent">{parent[0]}</a><span class="sep" aria-hidden="true">/</span><span class="here">{title}</span>' if parent and parent[0]!=title else f'<span class="here">{title}</span>')
    head_actions=f'<div class="page-head-actions">{actions}</div>' if actions else ""
    return f'''<div class="app">
<aside class="sidebar" id="sidebar" aria-label="Menú principal"><a class="brand" href="Home.html"><img src="assets/logo-white.webp" alt="Cambridge School of Languages"></a><div class="sidebar-sede"></div><label class="nav-find">{ico("search","nav-ico")}<span class="sr">Ir a una pantalla del menú</span><input id="navfind" type="search" placeholder="Ir a…" autocomplete="off" aria-controls="sidenav"></label><nav id="sidenav">{nav(active)}</nav><script>(function(){{try{{document.querySelectorAll('#sidenav details.nav-group').forEach(function(d){{var v=localStorage.getItem('wf-nav-'+d.getAttribute('data-area'));if(v==='1')d.setAttribute('open','');else if(v==='0'&&!d.hasAttribute('data-active'))d.removeAttribute('open');}});}}catch(e){{}}}})();</script><div class="sidebar-more" aria-hidden="true"></div></aside>
<div class="scrim" aria-hidden="true"></div>
<div class="shell-main">
<header class="topbar">
  <button type="button" class="icon-btn menu-btn" id="menu-btn" aria-label="Abrir menú" aria-controls="sidebar" aria-expanded="false"><span class="nav-ico" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M4 6h16M4 12h16M4 18h16"/></svg></span></button>
  <nav class="crumbs" aria-label="Ruta">{'' if active=="Inicio" else f'<a href="{back}" class="back" aria-label="Volver"><span class="chev chev-l"></span></a>'}{crumb}</nav>
  <div class="topbar-right">
  <label class="ctx-sede" title="Sede">{ico("pin","nav-ico")}<span class="sr">Sede</span><select id="sede"><option>Todas</option><option>Quito</option><option>Valle</option><option>Ambato</option><option>Cuenca</option></select></label>
  <form class="search" action="Estudiantes.html" role="search">{ico("search","nav-ico")}<label for="gsearch" class="sr">Buscar pantalla, reporte o estudiante</label><input id="gsearch" name="q" placeholder="Buscar pantalla o reporte…" autocomplete="off" aria-controls="gsearch-pop" aria-expanded="false"><div class="search-pop" id="gsearch-pop" hidden></div></form>
  <div class="notif"><button type="button" class="icon-btn" id="notif-btn" aria-label="Notificaciones" aria-expanded="false">{ico("bell","nav-ico")}{notif_dots()}</button>
    <div class="notif-pop" id="notif-pop" hidden><div class="notif-head"><b>Notificaciones</b><a href="Notificaciones.html">Ver todas</a></div>
{notif_pop()}
    </div></div>
  <a href="Chatbot.html" class="icon-btn" aria-label="Asistente">{ico("spark","nav-ico")}</a>
  <div class="user-menu"><button type="button" class="user" id="user-btn" aria-expanded="false" aria-label="Cuenta"><span class="avatar sm">E</span><span id="rol-user">Estefanía<small>Administrador General</small></span><span class="nav-caret chev"></span></button>
    <div class="user-pop" id="user-pop" hidden><div class="user-pop-title">Contexto de prueba</div><label>Ver como<select id="rol">{"".join(f'<option value="{c}" data-user="{u}">{n}</option>' for c,n,u in ROLES)}</select></label><a href="Usuarios.html">Mi cuenta</a><a href="Main.html">Cerrar sesión</a><div class="user-pop-foot">Plataforma Cambridge · mockup v2</div></div></div>
  </div>
</header>
<main class="main" id="main">
  <div class="page-head"><div>{f'<nav class="page-crumb" aria-label="Ubicación"><a href="{parent[1]}">{parent[0]}</a><span aria-hidden="true">/</span><span>{title}</span></nav>' if parent and parent[0]!=title else ''}<h1>{title}</h1>{f'<p>{subtitle}</p>' if subtitle else ''}</div>{head_actions}</div>
  {body}
</main>
</div>
</div>'''

# Notificaciones: (roles, tipo, tinte, símbolo, título, detalle, destino, cuándo, leída). Cada rol ve solo las suyas (campana y Notificaciones.html).
NOTIFS=[
 ("ADM,SUC,SEC,CON","SRI","red","!","Factura retenida: 000021117 · posible duplicado","El SRI informa que el secuencial ya está registrado · hoy 06:10","EnviosSRI.html","Hoy",False),
 ("ADM,GER,SUC,SEC","Rematrícula","navy","→","Notas cerradas: A1 Sábados · 8 listos para rematricular","El aviso al estudiante ya salió solo · hoy 09:10","Rematricula.html","Hoy",False),
 ("ADM,GER,DIR","Aprobación","yellow","!","Descuento 42% pendiente de tu aprobación","Gabriela Núñez · Carla M. · hace 1 día","Aprobaciones.html","Ayer",False),
 ("ADM,GER,SUC,SEC","Inventario","red","−","Stock negativo: Empower B1+ en Valle","Correo de las 07:00 enviado · hoy","Inventario.html","Hoy",False),
 ("ADM,GER,SUC,COO","Pagos","navy","$","Payment sheet de octubre lista para revisión","3 alertas · ayer 17:30","PaymentSheet.html","Ayer",False),
 ("ADM,SUC,COO","Alta","green","✓","Profesor M. Castro aprobado","Ya puede recibir cursos · ayer 11:05","Profesores.html","Ayer",True),
 ("GER,DIR","Ventas","navy","$","Octubre va 9% sobre la meta de niveles","76 de 70 niveles vendidos","DashboardEjecutivo.html","Hoy",True),
 ("DIR,SUC","Comisiones","navy","$","Comisiones de octubre en revisión","3 asesores · cierra el 31 oct","Comisiones.html","Hoy",False),
 ("ASE","Descuento","yellow","!","Tu solicitud de 42% para Gabriela Núñez espera a Dir. Comercial","Enviada ayer 16:00","SolicitudDescuento.html","Ayer",False),
 ("ASE","Leads","navy","+","Lead nuevo de Kommo: Lucía Paredes","Referida por María Andrade · sin contactar 2 días","Leads.html","Hoy",False),
 ("ASE,SEC","Cobranza","red","$","Cuota vencida: Gabriela Núñez · 2 de 2 · $225","Venció el 18 oct","Facturas.html","Hoy",False),
 ("ASE","Comisión","green","✓","Comisión de septiembre pagada","$300 · cierre del 5 oct","DetalleComision.html","05 oct",True),
 ("SEC","Rematrícula","yellow","!","Rematrícula por confirmar: Sofía Herrera","Transferencia reportada desde el portal · 12 oct","Facturas.html","Hoy",False),
 ("SEC","SRI","red","!","Factura 000021095 rechazada por el SRI","Cédula del cliente inválida","Facturas.html","Hoy",False),
 ("COO","Académico","red","!","Curso 0001-2026-0430 terminó sin calificar","14 estudiantes sin nota · hace 5 días","CalificarCurso.html","Hoy",False),
 ("COO","Curso","yellow","!","Teens A2 (Ambato) inicia el 27 oct sin profesor","0001-2026-0192 · 5 / 10 inscritos","Cursos.html","Hoy",False),
 ("PRO","Sesión","yellow","!","Sesión de hoy por confirmar: B1 Virtual 19:00","Lunes 19 oct · Zoom 2","Sesiones.html","Hoy",False),
 ("PRO","Asistencia","red","!","Sofía Herrera faltó 3 veces seguidas","B1 Virtual · 0001-2026-0767 · riesgo de perder el módulo","DetalleCurso.html","Hoy",False),
 ("PRO","Curso","navy","+","Te proponen Teens B1 Virtual (0001-2026-0772)","Lu-Ma-Mi-Ju 17:00–19:00 · inicia 20 oct","FichaProfesor.html","Ayer",True),
]
_NTONE={"yellow":"background:var(--tint-yellow);color:#B45309","red":"background:var(--tint-red);color:#B91C1C","navy":"background:var(--tint-navy);color:var(--navy)","green":"background:var(--tint-green);color:#15803D"}
def notif_pop():
    return "".join(f'<a href="{h}" data-roles="{r}" class="notif-item{" read" if rd else ""}"><span class="notif-ico nt-{t}" aria-hidden="true"></span><span><b>{ti}</b><small>{d}</small></span></a>' for r,_,t,sy,ti,d,h,_,rd in NOTIFS)
def notif_dots():
    by={}
    for c,_,_ in ROLES:
        n=sum(1 for r,*_,rd in NOTIFS if c in r.split(",") and not rd)
        by.setdefault(n,[]).append(c)
    return "".join(f'<span class="dot" data-roles="{",".join(cs)}">{n}</span>' for n,cs in by.items() if n)
def notif_table(code):
    return table(["Tipo","Mensaje","Fecha","Acción"],[[ty,c2(ti,d),w,f'<a href="{h}">Ver</a>'] for r,ty,_,_,ti,d,h,w,_ in NOTIFS if code in r.split(",")],wide=1)

def c2(main, sub):
    """Celda de dos líneas: dato principal + detalle secundario en gris."""
    return f'<span class="c2"><span>{main}</span><small>{sub}</small></span>'
_MONEY=re.compile(r'^-?\$[\d,]+(\.\d+)?$')
_CODE=re.compile(r'^(\d{4}-\d{4}-\d{4}|00\d{7}|001-\d{9}|NC-\d+|V-\d{4}-\d{4}|PG-\d+|\d{10,13})$')
_MARKS={"✓":'<span class="badge badge-ok">Sí</span>',"✗":'<span class="badge badge-bad">No</span>',"☑":'<input type="checkbox" class="chk" checked aria-label="Presente">',"☐":'<input type="checkbox" class="chk" aria-label="Presente">'}
def _cell(c):
    c=str(c); t=c.strip()
    if t in _MARKS: return _MARKS[t], ""
    if _MONEY.match(t): return f'<span class="mono">{t}</span>', " is-num"
    if _CODE.match(t): return f'<span class="mono">{t}</span>', ""
    m=re.fullmatch(r'<a href="([^"]+)">([^<]+)</a>', t)
    if m:
        h,txt=m.groups()
        if txt.lower().startswith("ver"): return f'<a href="{h}" class="row-go" aria-label="{txt}"><span class="chev" aria-hidden="true"></span></a>', ""
        return f'<a href="{h}" class="row-link">{txt}<span class="chev" aria-hidden="true"></span></a>', ""
    return c, ""
def table(cols, rows, h=46, sede=None, hide=(), wide=0, tid=None):
    """sede: índice de la columna de sede (filtro global). hide: índices que no se muestran pero siguen filtrando. wide: columna principal.
    tid: identificador para que agg() calcule cifras sobre las filas visibles y para que filters(target=tid) la filtre desde cualquier parte de la página."""
    import json as _j, re as _re
    n=len(cols); hide=set(hide)
    def cls(i): return ' td-hide' if i in hide else ''
    # Columnas numéricas (montos, días, cantidades): encabezado y valores se alinean a la derecha
    def _txt(c): return _re.sub(r'<[^>]+>','',str(c)).strip()
    numcols=set()
    for i in range(n):
        vals=[_txt(r[i]) for r in rows if i<len(r) and _txt(r[i])]
        if not vals or i==wide: continue
        money=[v for v in vals if _MONEY.match(v)]
        guiones=[v for v in vals if v in ("—","–","-")]
        enteros=[v for v in vals if _re.fullmatch(r"\d+(?:[.,]\d+)?%?",v)]
        cifras=[v for v in vals if _re.fullmatch(r"[+\-−]?\$?[\d,]+(?:\.\d+)?%?",v)]
        # columna numérica: puros importes, o importes y cifras (cantidades, porcentajes) sin texto en medio
        if money and len(cifras)+len(guiones)==len(vals): numcols.add(i)
        elif money and len(money)+len(guiones)>=0.6*len(vals): numcols.add(i)
        elif enteros and len(enteros)+len(guiones)==len(vals) and _re.search(r"d[ií]as|cant|intentos|[ií]tems|horas|sesiones",str(cols[i]),_re.I): numcols.add(i)
        else:
            # cantidades, porcentajes y fracciones (cupo 12/15, virtual / presencial 6 / 8) también van a la derecha,
            # salvo columnas que son identificadores (módulo, nivel, código, año)
            fr=[v for v in vals if _re.fullmatch(r"\d+(?:[.,]\d+)?%?|\d+/\d+",v)]
            if fr and len(fr)+len(guiones)==len(vals) and not _re.search(r"m[óo]dulo|nivel|c[óo]d|año|#|sesi[óo]n\b",_txt(cols[i]),_re.I): numcols.add(i)
    hd="".join(f'<div class="th{cls(i)}{" th-num" if i in numcols else ""}" role="columnheader">{c}</div>' for i,c in enumerate(cols)); body=""
    for r in rows:
        cells=""
        for i,c in enumerate(r):
            html,extra=_cell(c)
            if i in numcols and "is-num" not in extra and _txt(c) and not _re.search(r"<(a|button)",str(c)):
                html=f'<span class="mono">{html}</span>'; extra=" is-num"
            elif i not in numcols and "is-num" in extra:
                extra=extra.replace(" is-num","")  # columna mixta (importes entre texto): todo a la izquierda, como su encabezado
            cells+=f'<div class="td{cls(i)}{" td-wide" if i==wide else ""}{extra}" data-label="{cols[i] if i<n else ""}">{html}</div>'
        sd=""
        if sede is not None:
            m=_re.search(r"Quito|Valle|Ambato|Cuenca|Todas", str(r[sede]))
            if m: sd=f' data-sede="{m.group(0)}"'
        body+=f'<div class="wf-row"{sd}>{cells}</div>'
    empty='<div class="wf-empty" style="display:none;grid-column:1/-1">Sin resultados con estos filtros</div>'
    tpl=" ".join(("minmax(200px,2.2fr)" if i==wide else ("max-content" if cols[i] in ("Acción","Estado","") else "minmax(min-content,1fr)")) for i in range(n) if i not in hide)
    return f'<div class="tbl-wrap"><div class="wf-table tbl"{f" data-tid={chr(34)}{tid}{chr(34)}" if tid else ""} data-cols=\'{_j.dumps(cols,ensure_ascii=False)}\' style="grid-template-columns:{tpl}">{hd}{body}{empty}</div></div>'

def ltable(lst, cols, rows, tpl=None, **kw):
    """Tabla que además muestra los registros creados en esta demo (localStorage 'wf-data-<lst>', guardados por btn(save=lst)).
    tpl: una plantilla por columna con {Etiqueta del campo}; 'a|b' = dos líneas, 'badge:kind:texto', 'link:Pagina.html:texto', 'mono:texto'."""
    import json as _j
    t=table(cols, rows, **kw)
    tpl=tpl or LIST_TPL[lst]
    return t.replace('<div class="tbl-wrap">',f'<div class="tbl-wrap" data-list="{lst}" data-list-tpl=\'{_j.dumps(tpl,ensure_ascii=False).replace("&#39;","")}\'>',1)
LIST_TPL={
 "empresas":["{Razón social}|RUC {RUC} · {Contacto de RR. HH.}","{Sede que la atiende}","{Descuento del convenio (%)}% · {¿Quién paga?} · {Crédito}","0","0","$0 / mes","badge:ok:Activo · creada en esta demo","link:DetalleEmpresa.html:Ver grupo"],
 "estudiantes":["{Nombres} {Apellidos}|{Cédula / ID} · {Sede} · {Programa de interés} · asesor {Asesor asignado}","mono:{Cédula / ID}","{Sede}","{Programa de interés}","—","{Asesor asignado}","badge:navy:Nuevo · sin matrícula","link:Ficha360.html:Ver ficha"],
 "cursos":["{Programa} {Nivel}|{Código} · {Sede} · {Aula o enlace virtual} · {Horario} · {Modalidad}","{Sede}","{Programa}","{Modalidad}","{Nivel}","(sin asignar)","0/{Cupo máximo}","0%","badge:warn:Por abrir · creado en esta demo","link:DetalleCurso.html:Ver"],
 "profesores":["{Nombres y apellidos}|{Sede} · {Tipo de contrato} · ${Tarifa por hora}/h","{Sede}","{Tipo de contrato}","0","0|sin clases hoy","0 h","—","badge:ok:Activo · creado en esta demo","link:FichaProfesor.html:Ver perfil"],
 "usuarios":["{Nombres y apellidos}|{Email}","{Rol}","{Sedes visibles}","badge:ok:Activo · creado en esta demo","link:Usuarios.html:Ver"],
 "leads":["{Nombres y apellidos}|{Teléfono} · {Email}","{Sede}","Walk in|{¿Cómo nos conoció? (walk-in)}","{Interés}","{Asesor de turno}","La misma persona","Recién registrado · pendiente en Kommo","link:MatriculaLead.html:Matricular"],
}
def tabs(items, active, panels=None, roles=None, maxvis=5, counts=None):
    panels=panels or {}; roles=roles or {}; counts=counts or {}; btns=[]; body=""
    for t in items:
        label,href = t if isinstance(t,tuple) else (t,None); on=label==active
        rl=f' data-roles="{roles[label]}"' if label in roles else ""
        if href: btns.append((label,f'<a href="{href}" role="tab"{rl} class="tab{" on" if on else ""}"{" aria-selected=\"true\"" if on else ""}>{tab_ico(label)}{label}</a>'))
        else: btns.append((label,f'<button type="button" role="tab" id="tab-{_slug(label)}" data-tab="{label}"{rl} aria-selected="{"true" if on else "false"}" tabindex="{"0" if on else "-1"}" class="tab{" on" if on else ""}">{tab_ico(label)}{label}{(" "+count(counts[label])) if label in counts else ""}</button>'))
    bar="".join(b for _,b in btns[:maxvis])
    if len(btns)>maxvis:
        i=_nid(); act_in=[l for l,_ in btns[maxvis:] if l==active]
        bar+=f'<div class="tab-more"><button type="button" class="tab btn{" on" if act_in else ""}" data-menu aria-haspopup="menu" aria-expanded="false" aria-controls="{i}">{act_in[0]+" " if act_in else "Más "}<span class="chev chev-d" aria-hidden="true"></span></button><div class="menu-pop" id="{i}" hidden>{"".join(b for _,b in btns[maxvis:])}</div></div>'
    for label,content in panels.items():
        on=label==active; rl=f' data-roles="{roles[label]}"' if label in roles else ""
        body+=f'<div role="tabpanel" data-panel="{label}"{rl} class="panel" style="display:{"flex" if on else "none"}">{content}</div>'
    return f'<div class="tabs" role="tablist">{bar}</div>{body}'
def _slug(t):
    import unicodedata
    t=unicodedata.normalize("NFKD",re.sub(r"<[^>]+>","",str(t))).encode("ascii","ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+","-",t).strip("-")
def seg(options, panels, label="Vista", counts=None):
    """Control segmentado: opciones de vista dentro de un área. panels: lista de HTML en el mismo orden."""
    counts=counts or {}; ids=[_nid() for _ in options]
    bs="".join(f'<button type="button" role="radio" id="seg-{_slug(o)}" aria-checked="{"true" if k==0 else "false"}" tabindex="{0 if k==0 else -1}" aria-controls="{ids[k]}">{o}{(" "+count(counts[o])) if o in counts else ""}</button>' for k,o in enumerate(options))
    ps="".join(f'<div class="seg-panel panel" style="display:flex" id="{ids[k]}"{"" if k==0 else " hidden"}>{p}</div>' for k,p in enumerate(panels))
    return f'<div class="seg" role="radiogroup" aria-label="{label}">{bs}</div>{ps}'

_FID=[0]
def field(label, value="", kind="text", options=None, req=False, hint=""):
    """Un campo de formulario. kind: text|select|date|time|email|tel|number|file|textarea. value = valor de ejemplo o placeholder."""
    _FID[0]+=1; i=f"f{_FID[0]}"
    val=label.endswith("!"); label=label.rstrip("!")
    lab=f'<label for="{i}">{label}{"<em>*</em>" if req else ""}</label>'
    if kind=="select":
        opts="".join(f'<option{" selected" if o==value else ""}>{o}</option>' for o in (options or []))
        ctl=f'<select id="{i}" class="ctl">{opts}</select>'
    elif kind=="textarea":
        ctl=f'<textarea id="{i}" class="ctl" rows="3" placeholder="{value}"></textarea>'
    elif kind=="file":
        ctl=f'<label class="ctl ctl-file" for="{i}"><span>{value or "Seleccionar archivo…"}</span><b>Examinar</b><input id="{i}" type="file" hidden></label>'
    else:
        # Dato de ejemplo precargado (demo): en campos obligatorios o validados el valor va como value, no como placeholder,
        # para que los asistentes avancen sin que el usuario tenga que escribir. Las pistas ("Busca por…", "Ej.…") siguen como placeholder.
        hinty=(not value) or value.endswith("…") or value.lower().startswith(("busca","ej.","escribe","selecciona","se calcula")) or (kind=="date" and not re.match(r"^\d{4}-\d{2}-\d{2}$",value)) or (kind=="time" and not re.match(r"^\d{2}:\d{2}$",value))
        if (req or val) and not hinty: ctl=f'<input id="{i}" type="{kind}" class="ctl" value="{value}">'
        else: ctl=f'<input id="{i}" type="{kind}" class="ctl" placeholder="{value}">'
    if req: ctl=ctl.replace(f'id="{i}"',f'id="{i}" aria-required="true"',1)
    if val: ctl=ctl.replace(f'id="{i}"',f'id="{i}" data-validate',1)
    if hint and kind!="file": ctl=ctl.replace(f'id="{i}"',f'id="{i}" aria-describedby="{i}-h"',1)
    return f'<div class="field">{lab}{ctl}{f"<small class=field-hint id={i}-h>{hint}</small>" if hint else ""}</div>'

# División político-administrativa del Ecuador: provincia → cantón → parroquias (urbanas y rurales principales).
# Fuente: DPA del INEC (resumen para el mockup; en producción se carga la tabla completa del INEC o se consulta por API).
DPA={
 "Azuay":{"Cuenca":["El Sagrario","San Blas","San Sebastián","Sucre","Huayna Cápac","Yanuncay","Totoracocha","Monay","Machángara","Bellavista","El Batán","Hermano Miguel","El Vecino","Gil Ramírez Dávalos","San Joaquín (rural)","Baños (rural)","Ricaurte (rural)","Sayausí (rural)","Turi (rural)"],"Gualaceo":["Gualaceo","Daniel Córdova Toral","Jadán","San Juan"],"Paute":["Paute","Bulán","Chicán","El Cabo"],"Sígsig":["Sígsig","San Bartolomé","Ludo"]},
 "Bolívar":{"Guaranda":["Ángel Polibio Chaves","Gabriel Ignacio Veintimilla","Guanujo","Salinas","San Simón","Simiátug"],"San Miguel":["San Miguel","Balsapamba","Bilován"],"Chillanes":["Chillanes","San José del Tambo"]},
 "Cañar":{"Azogues":["Azogues","Aurelio Bayas Martínez","Borrero","San Francisco","Javier Loyola","Luis Cordero"],"La Troncal":["La Troncal","Manuel J. Calle","Pancho Negro"],"Cañar":["Cañar","Chontamarca","Honorato Vásquez","Ingapirca"],"Biblián":["Biblián","Nazón","Turupamba"]},
 "Carchi":{"Tulcán":["Tulcán","González Suárez","Julio Andrade","Urbina","Tufiño"],"Montúfar":["San Gabriel","González Suárez","Cristóbal Colón","La Paz"],"Espejo":["El Ángel","27 de Septiembre","La Libertad","San Isidro"]},
 "Chimborazo":{"Riobamba":["Lizarzaburu","Maldonado","Velasco","Veloz","Yaruquíes","Cacha (rural)","Calpi (rural)","Licán (rural)","San Luis (rural)"],"Alausí":["Alausí","Guasuntos","Huigra","Sibambe","Tixán"],"Guano":["Guano","El Rosario","San Andrés","Ilapo"],"Chambo":["Chambo"]},
 "Cotopaxi":{"Latacunga":["La Matriz","Eloy Alfaro","Ignacio Flores","Juan Montalvo","San Buenaventura","Aláquez (rural)","Belisario Quevedo (rural)","Guaytacama (rural)","Mulaló (rural)","Toacaso (rural)"],"Salcedo":["San Miguel","Cusubamba","Mulalillo","Panzaleo"],"La Maná":["La Maná","El Carmen","El Triunfo","Guasaganda"],"Pujilí":["Pujilí","Angamarca","Zumbahua","La Victoria"]},
 "El Oro":{"Machala":["Machala","El Cambio","Jambelí","Jubones","La Providencia","Nueve de Mayo","Puerto Bolívar","El Retiro"],"Pasaje":["Pasaje","Bolívar","Loma de Franco","Ochoa León","Tres Cerritos","Buenavista"],"Santa Rosa":["Santa Rosa","Jumón","Nuevo Santa Rosa","Puerto Jelí","Bellavista"],"Huaquillas":["Huaquillas","Ecuador","El Paraíso","Hualtaco","Milton Reyes","Unión Lojana"]},
 "Esmeraldas":{"Esmeraldas":["Esmeraldas","Bartolomé Ruiz","5 de Agosto","Luis Tello","Simón Plata Torres","Tachina (rural)","Vuelta Larga (rural)"],"Atacames":["Atacames","La Unión","Súa","Tonchigüe","Tonsupa"],"Quinindé":["Rosa Zárate","Cube","Chura","La Unión","Viche"]},
 "Galápagos":{"San Cristóbal":["Puerto Baquerizo Moreno","El Progreso"],"Santa Cruz":["Puerto Ayora","Bellavista","Santa Rosa"],"Isabela":["Puerto Villamil","Tomás de Berlanga"]},
 "Guayas":{"Guayaquil":["Tarqui","Ximena","Febres Cordero","Letamendi","García Moreno","Rocafuerte","Roca","Nueve de Octubre","Olmedo","Pedro Carbo","Sucre","Urdaneta","Bolívar","Ayacucho","Chongón (rural)","Pascuales (rural)","Posorja (rural)","Puná (rural)","Tenguel (rural)"],"Samborondón":["Samborondón","La Puntilla (Satélite)","Tarifa"],"Durán":["Eloy Alfaro","El Recreo","Divino Niño"],"Daule":["Daule","La Aurora (Satélite)","Juan Bautista Aguirre","Laurel","Limonal","Los Lojas"],"Milagro":["Milagro","Chobo","Mariscal Sucre","Roberto Astudillo"]},
 "Imbabura":{"Ibarra":["San Francisco","El Sagrario","Caranqui","Alpachaca","Priorato","Ambuquí (rural)","Angochagua (rural)","La Esperanza (rural)","San Antonio (rural)","Salinas (rural)"],"Otavalo":["Jordán","San Luis","Eugenio Espejo","González Suárez","Miguel Egas Cabezas (Peguche)","San Pablo","Quichinche"],"Cotacachi":["San Francisco","El Sagrario","Quiroga","Imantag","Apuela"],"Antonio Ante":["Atuntaqui","Andrade Marín","Chaltura","Natabuela","San Roque"]},
 "Loja":{"Loja":["El Sagrario","San Sebastián","Sucre","El Valle","Carigán","Punzara","Malacatos (rural)","Vilcabamba (rural)","Chuquiribamba (rural)","San Lucas (rural)"],"Catamayo":["Catamayo","San José","El Tambo","Guayquichuma","Zambi"],"Calvas":["Cariamanga","Chile","San Vicente","Colaisaca","Utuana"],"Paltas":["Catacocha","Lourdes","Cangonamá","Guachanamá"]},
 "Los Ríos":{"Babahoyo":["Clemente Baquerizo","Dr. Camilo Ponce","Barreiro","El Salto","Caracol","Febres Cordero","Pimocha","La Unión"],"Quevedo":["Quevedo","San Camilo","San Cristóbal","Venus del Río Quevedo","Viva Alfaro","Siete de Octubre","24 de Mayo","Nicolás Infante Díaz","La Esperanza","San Carlos"],"Ventanas":["Ventanas","10 de Noviembre","Zapotal","Chacarita"]},
 "Manabí":{"Portoviejo":["Portoviejo","12 de Marzo","Andrés de Vera","Colón","Picoazá","San Pablo","Simón Bolívar","18 de Octubre","Francisco Pacheco","Abdón Calderón (rural)","Crucita (rural)","Riochico (rural)"],"Manta":["Manta","Los Esteros","Tarqui","Eloy Alfaro","San Mateo","Santa Marianita"],"Chone":["Chone","Santa Rita","Canuto","Convento","Ricaurte","San Antonio"],"Sucre":["Bahía de Caráquez","Leonidas Plaza","Charapotó","San Isidro"]},
 "Morona Santiago":{"Morona":["Macas","Sevilla Don Bosco","General Proaño","Río Blanco","San Isidro"],"Sucúa":["Sucúa","Asunción","Huambi","Santa Marianita"],"Gualaquiza":["Gualaquiza","Mercedes Molina","Bomboiza","El Rosario"]},
 "Napo":{"Tena":["Tena","Ahuano","Chontapunta","Pano","Puerto Misahuallí","Puerto Napo","Tálag"],"Archidona":["Archidona","Cotundo","San Pablo de Ushpayacu"],"El Chaco":["El Chaco","Linares","Oyacachi","Santa Rosa"]},
 "Orellana":{"Francisco de Orellana":["Puerto Francisco de Orellana (El Coca)","Dayuma","El Dorado","Taracoa","San José de Guayusa"],"La Joya de los Sachas":["La Joya de los Sachas","Enokanqui","Pompeya","San Carlos","Unión Milagreña"]},
 "Pastaza":{"Pastaza":["Puyo","Canelos","Fátima","Tarqui","Teniente Hugo Ortiz","Veracruz","10 de Agosto"],"Mera":["Mera","Madre Tierra","Shell"]},
 "Pichincha":{"Quito":["Belisario Quevedo","Carcelén","Centro Histórico","Chilibulo","Chillogallo","Chimbacalle","Cochapamba","Comité del Pueblo","Concepción","Cotocollao","El Condado","El Inca","Guamaní","Iñaquito","Itchimbía","Jipijapa","Kennedy","La Argelia","La Ecuatoriana","La Ferroviaria","La Libertad","La Magdalena","La Mena","Mariscal Sucre","Ponceano","Puengasí","Quitumbe","Rumipamba","San Bartolo","San Isidro del Inca","San Juan","Solanda","Turubamba","Cumbayá (rural)","Tumbaco (rural)","Conocoto (rural)","Alangasí (rural)","Amaguaña (rural)","Calderón (rural)","Pomasqui (rural)","San Antonio de Pichincha (rural)","Nayón (rural)","Zámbiza (rural)","Pifo (rural)","Puembo (rural)","Yaruquí (rural)","Checa (rural)","Tababela (rural)","El Quinche (rural)","Guayllabamba (rural)","Lloa (rural)","Nono (rural)","Píntag (rural)","La Merced (rural)","Guangopolo (rural)"],"Rumiñahui":["Sangolquí","San Pedro de Taboada","San Rafael","Cotogchoa","Rumipamba"],"Mejía":["Machachi","Alóag","Aloasí","Cutuglagua","El Chaupi","Manuel Cornejo Astorga (Tandapi)","Tambillo","Uyumbicho"],"Cayambe":["Cayambe","Ayora","Juan Montalvo","Ascázubi","Cangahua","Olmedo","Otón","Santa Rosa de Cusubamba"],"Pedro Moncayo":["Tabacundo","La Esperanza","Malchinguí","Tocachi","Tupigachi"],"Pedro Vicente Maldonado":["Pedro Vicente Maldonado"],"Puerto Quito":["Puerto Quito"],"San Miguel de los Bancos":["San Miguel de los Bancos","Mindo"]},
 "Santa Elena":{"Santa Elena":["Santa Elena","Ballenita","Atahualpa","Colonche","Manglaralto","Simón Bolívar"],"La Libertad":["La Libertad"],"Salinas":["Salinas","Carlos Espinoza Larrea","General Alberto Enríquez Gallo","Vicente Rocafuerte","Anconcito","José Luis Tamayo (Muey)"]},
 "Santo Domingo de los Tsáchilas":{"Santo Domingo":["Santo Domingo de los Colorados","Abraham Calazacón","Bombolí","Chiguilpe","Río Toachi","Río Verde","Zaracay","Alluriquín (rural)","Luz de América (rural)","Valle Hermoso (rural)"],"La Concordia":["La Concordia","Monterrey","Plan Piloto","Las Villegas"]},
 "Sucumbíos":{"Lago Agrio":["Nueva Loja","Dureno","General Farfán","Jambelí","Pacayacu","Santa Cecilia","El Eno"],"Shushufindi":["Shushufindi","Limoncocha","Pañacocha","San Roque","Siete de Julio"],"Cascales":["El Dorado de Cascales","Santa Rosa de Sucumbíos","Sevilla"]},
 "Tungurahua":{"Ambato":["Atocha – Ficoa","Celiano Monge","Huachi Chico","Huachi Loreto","La Matriz","La Merced","La Península","Pishilata","San Francisco","Izamba (rural)","Picaihua (rural)","Atahualpa (rural)","Augusto N. Martínez (rural)","Quisapincha (rural)","Santa Rosa (rural)","Totoras (rural)","Huachi Grande (rural)","Martínez (rural)","Pilahuín (rural)","Juan Benigno Vela (rural)","Montalvo (rural)","Pasa (rural)","San Bartolomé de Pinllo (rural)","San Fernando (rural)","Cunchibamba (rural)","Unamuncho (rural)","Ambatillo (rural)","Constantino Fernández (rural)"],"Baños de Agua Santa":["Baños de Agua Santa","Lligua","Río Negro","Río Verde","Ulba"],"Pelileo":["Pelileo","Benítez","Bolívar","Chiquicha","Cotaló","El Rosario","García Moreno","Huambaló","Salasaca"],"Píllaro":["Píllaro","Baquerizo Moreno","Emilio María Terán","Marcos Espinel","Presidente Urbina","San Andrés","San José de Poaló","San Miguelito"],"Cevallos":["Cevallos"],"Mocha":["Mocha","Pinguilí"],"Patate":["Patate","El Triunfo","Los Andes","Sucre"],"Quero":["Quero","Rumipamba","Yanayacu"],"Tisaleo":["Tisaleo","Quinchicoto"]},
 "Zamora Chinchipe":{"Zamora":["Zamora","El Limón","Cumbaratza","Guadalupe","Imbana","Sabanilla","Timbara"],"Yantzaza":["Yantzaza","Chicaña","Los Encuentros"],"Centinela del Cóndor":["Zumbi","Triunfo-Dorado"]},
}

def direccion_fields(prov="Pichincha", canton="Quito", parroquia="Iñaquito", calle="Av. Amazonas N36-152 y Naciones Unidas", ref="Edificio Amazonas Plaza, frente al parque La Carolina", lat="-0.17631", lng="-78.48411", req=True):
    """Dirección sectorizada por niveles (Provincia → Cantón → Parroquia, DPA del INEC) + calle y referencia + ubicación exacta en Google Maps.
    Los selectores son dependientes (JS en page()): al cambiar la provincia se cargan sus cantones y al cambiar el cantón sus parroquias.
    'Buscar en Google Maps' usa Places Autocomplete para autocompletar provincia, cantón, parroquia y coordenadas; el pin se puede arrastrar."""
    import json as _j
    ids=[]
    for _ in range(3): _FID[0]+=1; ids.append(f"f{_FID[0]}")
    a,b,c=ids
    rq=' aria-required="true"' if req else ""; em="<em>*</em>" if req else ""
    po="".join(f'<option{" selected" if k==prov else ""}>{k}</option>' for k in DPA)
    co="".join(f'<option{" selected" if k==canton else ""}>{k}</option>' for k in DPA[prov])
    pa="".join(f'<option{" selected" if k==parroquia else ""}>{k}</option>' for k in DPA[prov][canton]+["Otra parroquia…"])
    data=_j.dumps(DPA,ensure_ascii=False).replace("'","&#39;")
    sel3=(f'<div class="field"><label for="{a}">Provincia{em}</label><select id="{a}" class="ctl"{rq} data-dpa="{b},{c}" data-dpa-json=\'{data}\'>{po}</select><small class="field-hint">Las 24 provincias del Ecuador</small></div>'
          f'<div class="field"><label for="{b}">Cantón{em}</label><select id="{b}" class="ctl"{rq}>{co}</select><small class="field-hint">Solo los cantones de la provincia elegida</small></div>'
          f'<div class="field"><label for="{c}">Parroquia{em}</label><select id="{c}" class="ctl"{rq}>{pa}</select><small class="field-hint">Urbanas y rurales del cantón; base de los reportes por zona</small></div>')
    rest=(field("Calle principal",calle.split(" y ")[0],"text",None,req,"Con número; se autocompleta desde Google Maps")+field("Calle secundaria",(calle.split(" y ")+["Naciones Unidas"])[1],"text",None,req,"Obligatoria: la intersección ayuda a ubicar el domicilio")
          +field("Referencia",ref,"text",None,False,"Edificio, conjunto, punto conocido"))
    mapa=(f'<div class="field field-span"><label>Ubicación exacta (Google Maps)</label><div class="gmap" role="img" aria-label="Mapa con la ubicación del domicilio">'
          f'<div class="gmap-search"><span class="cico">{ico("search","")}</span><input class="ctl" value="Av. Amazonas N36-152, Quito" aria-label="Buscar dirección en Google Maps"><button type="button" class="btn">Buscar en Google Maps</button></div>'
          f'<div class="gmap-canvas"><i class="gmap-road r1"></i><i class="gmap-road r2"></i><i class="gmap-road r3"></i><i class="gmap-park"></i><span class="gmap-pin" title="Arrastra el pin para ajustar">{ico("pin","")}</span><span class="gmap-label">Parque La Carolina</span><span class="gmap-attrib">Google Maps · Places + Geocoding</span></div>'
          f'<div class="gmap-foot"><span class="mono">{lat}, {lng}</span><span class="field-hint">Al mover el pin se recalculan provincia, cantón y parroquia (geocodificación inversa) y queda la posición exacta para visitas y reportes por zona</span>{btn("Usar mi ubicación actual")}{btn("Abrir en Google Maps","https://www.google.com/maps")}</div></div></div>')
    return sel3+rest+mapa
def _auto_field(f):
    """Convierte 'Etiqueta (pista)' en un campo con tipo, placeholder u opciones deducidas de la pista."""
    if isinstance(f, tuple): return field(*f) if not isinstance(f[-1], dict) else field(*f[:-1], **f[-1])
    m=re.match(r"^(.*?)\s*\((.*)\)\s*$", f); label, hint = (m.group(1), m.group(2)) if m else (f, "")
    low=(label+" "+hint).lower(); hl=hint.lower()
    if hint and " / " in hint and not hl.startswith(("ej.","valida","automático","calculad","desde","se valida","lead")):
        opts=[o.strip() for o in hint.split(" / ")]
        if label.lower().startswith("cómo"): opts=opts
        return field(label, opts[0], "select", ["Seleccionar…"]+[o[0].upper()+o[1:] for o in opts] if len(opts)>2 else [o[0].upper()+o[1:] for o in opts])
    if hl.startswith("automático") or hl.startswith("calculad"):
        return field(label, hint.split(":")[-1].strip() if ":" in hint else "Se calcula al guardar", "text", hint="Automático")
    if label.lower()=="estado" and not hint: return field(label, "Activo", "select", ["Activo","Inactivo"])
    if label.lower()=="sede" or label.lower().startswith("sede"): return field(label, "Quito", "select", ["Quito","Valle de los Chillos","Ambato","Cuenca"] if "(s)" not in label else ["Quito","Valle de los Chillos","Ambato","Cuenca","Todas"])
    if "fecha" in low or "vigencia" in low: return field(label, "", "date", hint=hint)
    if label.lower().startswith("hora "): return field(label, "", "time")
    if "email" in low or "correo" in low: return field(label, "nombre@ejemplo.com", "email", hint=hint)
    if "teléfono" in low: return field(label, "099 000 0000", "tel")
    if "archivo" in low or "comprobante" in label.lower(): return field(label, "", "file", hint=hint if "archivo" not in hl else "")
    if any(k in low for k in ("monto","precio","cantidad","horas","cupo","tarifa","%","días de","umbral","aulas")) and "horario" not in low: return field(label, "0", "number", hint=hint)
    if label.lower().startswith(("observación","motivo","condición","columnas","descripción")): return field(label, hint or "Escribe aquí…", "textarea")
    return field(label, hint, "text")
def form(fields, cols=2, title="", extra=""):
    out="".join(direccion_fields() if f=="@@DIR@@" else (origen_fields() if f=="@@ORIGEN@@" else (origen_fields("Walk in") if f=="@@ORIGEN_WALKIN@@" else _auto_field(f))) for f in fields)
    grid=f'<div class="form-grid cols-{cols}">{out}</div>'
    if title or extra: return card(title, grid+extra)
    return grid

def kpi(label, value, sub="", tone=0, fset=None, href=None):
    """Un ítem de la franja de resumen. Si el detalle pide acción (vencida, rechazada…) se marca con punto rojo o ámbar.
    fset='Columna=Valor' lo vuelve un botón que aplica ese filtro a la tabla; href lo vuelve enlace."""
    low=str(sub).lower(); tone_cls=" is-bad" if any(w in low for w in ("vencid","rechaz","sin contactar","negativo","bloque","riesgo")) else (" is-warn" if any(w in low for w in ("por vencer","pendiente","sin enviar","por validar")) else "")
    inner=f'<span class="sum-label">{label}</span><span class="sum-value">{value}</span>{f"<span class=\'sum-sub{tone_cls}\'>{sub}</span>" if sub else ""}'
    if fset: return f'<button type="button" class="sum-item" data-fset="{fset}" aria-pressed="false">{inner}</button>'
    if href: return f'<a class="sum-item" href="{href}">{inner}</a>'
    return f'<div class="sum-item">{inner}</div>'
def kpis(items):
    """Franja de resumen: cifras en línea separadas por filetes (reemplaza la fila de tarjetas KPI)."""
    out=""
    for it in items:
        it=list(it); kw={}
        if len(it)>3 and isinstance(it[3],dict): kw=it.pop(3)
        out+=kpi(*it[:3],**kw)
    return f'<div class="summary" data-fgroup>{out}</div>'

def sel(label, options, w="160px", col=None):
    i=_nid(); fc="" if col is False else f' data-fcol="{col or label}"'
    return f'<label class="field" style="width:{w}">{label}<select id="{i}"{fc} class="ctl">{"".join(f"<option>{o}</option>" for o in options)}</select></label>'
def search(label, placeholder, w="280px"):
    i=_nid(); return f'<label class="field" style="width:{w}">{label}<input id="{i}" type="search" data-fcol="*" placeholder="{placeholder}" class="ctl"></label>'
def dates(label="Rango de fechas", a="2026-10-01", b="2026-10-31"):
    i=_nid(); return f'<div class="field"><label for="{i}">{label}</label><div style="display:flex;gap:6px;align-items:center"><input id="{i}" type="date" value="{a}" class="ctl" style="width:150px"><span>a</span><input type="date" value="{b}" aria-label="Hasta" class="ctl" style="width:150px"></div></div>'
def filters(*ctrls, actions="", show=3, target=None):
    """Buscador + hasta 2 selectores visibles; el resto en el popover 'Filtros'. Debajo, chips de filtros activos.
    Filtra la primera tabla que le sigue, o la tabla con tid=target (aunque esté en otra pestaña). sel(col="@Columna") filtra por período sobre una columna de fecha."""
    ctrls=[c for c in ctrls if c]
    main="".join(ctrls[:show]); more=ctrls[show:]
    i=_nid()
    extra=(f'<button type="button" class="btn btn-more" data-menu aria-expanded="false" aria-controls="{i}">Filtros ({len(more)})<span class="cnt"></span></button>' if more else "")
    hidden=(f'<div id="{i}" class="filters-more menu-pop" hidden>{"".join(more)}</div>' if more else "")
    acts=''
    if actions:
        els=_top_elems(actions); prim=next((e for e in els if 'btn-primary' in e),None)
        if prim:
            rest="".join(e for e in els if e is not prim)
            acts=f'<div class="filters-actions"><!--P-->{prim}<!--/P-->{split_actions(rest,1) if rest else ""}</div>'
        else:
            acts=f'<div class="filters-actions">{split_actions(actions,1)}</div>'
    return f'<div class="wf-filters filters"{f" data-target={chr(34)}{target}{chr(34)}" if target else ""}>{main}{extra}{hidden}{acts}<div class="chips-active" aria-live="polite"></div></div>'

def note(text, kind="info"):
    return ""  # las notas explicativas se quitaron del mockup a pedido del cliente; la explicación vive en docs/
def kv(*pairs):
    return '<div class="kv">'+"".join(f'<span><span class="k">{k}</span> <b>{v}</b></span>' for k,v in pairs)+'</div>'
def badge(text, kind="neutral"):
    """Estado = punto + texto en color semántico. Las etiquetas de alcance llevan fondo (tag)."""
    if str(text).startswith(("Propuesta","Requerimiento")): return f'<span class="tag tag-warn">{text}</span>'
    t=str(text)
    # "Estado · detalle" largo: el estado queda en la línea del punto y el detalle debajo, en gris
    if " · " in t and "<" not in t and len(t)>18:
        a,b=t.split(" · ",1)
        return f'<span class="badge badge-{kind}"><span class="b-t">{a}<small class="b-d">{b}</small></span></span>'
    return f'<span class="badge badge-{kind}">{text}</span>'
def totals(rows):
    """Bloque de totales alineado a la derecha; la última fila es el total con filete doble."""
    return '<dl class="totals">'+"".join(f'<div class="{"t-total" if i==len(rows)-1 else ""}"><dt>{k}</dt><dd>{v}</dd></div>' for i,(k,v) in enumerate(rows))+'</dl>'
def count(n):
    return f'<span class="count">{n}</span>'
def progress(pct, label="", color=None):
    return f'<div class="prog"><div class="prog-head"><span>{label}</span><b>{pct}%</b></div><div class="prog-track"><div class="prog-fill" style="width:{pct}%;background:{color or NAVY}"></div></div></div>'
def hbars(items, unit=""):
    mx=max(v for _,v in items) or 1
    return '<div class="hbars">'+"".join(f'<div class="hbar"><span>{l}</span><div class="hbar-track"><div class="hbar-fill" style="width:{v/mx*100:.0f}%"></div></div><b>{unit}{v:,}{"%" if unit=="" and mx<=100 else ""}</b></div>' for l,v in items)+'</div>'
def vbars(groups, series, h=150):
    mx=max(v for _,vs in groups for v in vs) or 1
    g="".join('<div class="vgroup"><div class="vbars-stack" style="height:%dpx">'%h+"".join(f'<div class="vbar" title="{series[i]}: {v}" style="height:{v/mx*h:.0f}px;background:{CH[i%4]}"><span>{v}</span></div>' for i,v in enumerate(vs))+f'</div><span class="vlabel">{l}</span></div>' for l,vs in groups)
    leg="".join(f'<span class="leg"><i style="background:{CH[i%4]}"></i>{n}</span>' for i,n in enumerate(series)) if len(series)>1 else ""
    return f'<div class="chart"><div class="vbars">{g}</div>{f"<div class=legend>{leg}</div>" if leg else ""}</div>'
def linechart(labels, series, h=160, W=600):
    mx=max(v for vs in series.values() for v in vs) or 1; n=len(labels); xs=[40+i*(W-60)/(n-1) for i in range(n)]
    paths="".join(f'<polyline fill="none" stroke="{CH[k%4]}" stroke-width="2.5" stroke-linejoin="round" points="{" ".join(f"{xs[i]:.0f},{h-20-(v/mx)*(h-40):.0f}" for i,v in enumerate(vs))}"/>' for k,(name,vs) in enumerate(series.items()))
    axis="".join(f'<text x="{xs[i]:.0f}" y="{h-4}" font-size="12" text-anchor="middle" fill="{MUTE}">{l}</text>' for i,l in enumerate(labels))
    grid="".join(f'<line x1="40" x2="{W-20}" y1="{h-20-(h-40)*f:.0f}" y2="{h-20-(h-40)*f:.0f}" stroke="{LINE}"/><text x="36" y="{h-16-(h-40)*f:.0f}" font-size="12" text-anchor="end" fill="{MUTE}">{mx*f:.0f}</text>' for f in (0,.5,1))
    leg="".join(f'<span class="leg"><i style="background:{CH[k%4]};height:3px"></i>{n}</span>' for k,n in enumerate(series))
    return f'<div class="chart"><svg viewBox="0 0 {W} {h}" style="width:100%;height:auto" role="img" aria-label="Gráfico de líneas">{grid}{paths}{axis}</svg><div class="legend">{leg}</div></div>'
def areachart(labels, values, h=150, color=None, unit="%"):
    """Una serie con relleno suave, como el gráfico de tendencia de la referencia."""
    W=600; c=color or CH[0]; mx=max(values) or 1; n=len(labels); xs=[36+i*(W-56)/(n-1) for i in range(n)]
    pts=[(xs[i], h-24-(v/mx)*(h-44)) for i,v in enumerate(values)]
    line=" ".join(f"{x:.0f},{y:.0f}" for x,y in pts); area=f"{pts[0][0]:.0f},{h-24} "+line+f" {pts[-1][0]:.0f},{h-24}"
    gid=_nid()
    axis="".join(f'<text x="{xs[i]:.0f}" y="{h-6}" font-size="12" text-anchor="middle" fill="{MUTE}">{l}</text>' for i,l in enumerate(labels))
    grid="".join(f'<line x1="36" x2="{W-20}" y1="{h-24-(h-44)*f:.0f}" y2="{h-24-(h-44)*f:.0f}" stroke="{LINE}"/><text x="32" y="{h-20-(h-44)*f:.0f}" font-size="12" text-anchor="end" fill="{MUTE}">{mx*f:.0f}{unit}</text>' for f in (0,.5,1))
    last=pts[-1]
    return f'<svg viewBox="0 0 {W} {h}" style="width:100%;height:auto" role="img" aria-label="Tendencia">{grid}<polygon points="{area}" fill="{c}" fill-opacity=".08"/><polyline fill="none" stroke="{c}" stroke-width="2.5" stroke-linejoin="round" points="{line}"/><circle cx="{last[0]:.0f}" cy="{last[1]:.0f}" r="5" fill="{c}" stroke="#fff" stroke-width="2"/>{axis}</svg>'
def stackbars(labels, series, h=170, unit="h"):
    """Barras apiladas por día (series: dict nombre -> lista), como 'Learning activity' de la referencia."""
    names=list(series); tot=[sum(series[n][i] for n in names) for i in range(len(labels))]; mx=max(tot) or 1
    cols=""
    for i,l in enumerate(labels):
        segs="".join(f'<div title="{n}: {series[n][i]}{unit}" style="height:{series[n][i]/mx*h:.0f}px;background:{CH[k%4]}"></div>' for k,n in enumerate(names) if series[n][i])
        cols+=f'<div class="vgroup"><div class="sbar" style="height:{h}px"><div class="sbar-track"></div><div class="sbar-fill">{segs}</div></div><span class="vlabel">{l}</span></div>'
    leg="".join(f'<span class="leg"><i style="background:{CH[k%4]}"></i>{n}</span>' for k,n in enumerate(names))
    ticks="".join(f'<span>{mx*f:g}{unit}</span>' for f in (1,.75,.5,.25,0))
    return f'<div class="chart"><div class="vbars axed"><div class="yaxis">{ticks}</div>{cols}</div><div class="legend">{leg}</div></div>'
def gauge(pct, label="", color=None, segments=False):
    """Medidor semicircular (0–100). segments=True pinta la escala en 4 colores como la referencia."""
    import math
    r=52; cx=70; cy=70; v=min(pct,100)
    def pt(p):
        a=math.pi*(1-p); return cx+r*math.cos(a), cy-r*math.sin(a)
    def arc(p0,p1,col,w=12):
        x0,y0=pt(p0); x1,y1=pt(p1)
        return f'<path d="M{x0:.1f},{y0:.1f} A52,52 0 0 1 {x1:.1f},{y1:.1f}" fill="none" stroke="{col}" stroke-width="{w}" stroke-linecap="round"/>'
    if segments:
        cols=["#16A34A","#F6C21C","#F59E0B","#D62839"]; base="".join(arc(i*0.25+0.01,(i+1)*0.25-0.01,c) for i,c in enumerate(cols))
        x,y=pt(v/100); needle=f'<circle cx="{x:.1f}" cy="{y:.1f}" r="7" fill="#fff" stroke="{INK}" stroke-width="3"/>'
        return f'<div class="gauge"><svg viewBox="0 0 140 84" style="width:170px;height:auto" role="img" aria-label="{label} {pct}%">{base}{needle}<text x="70" y="64" text-anchor="middle" font-size="22" font-weight="600" fill="{INK}">{pct}%</text></svg><span class="kpi-sub">{label}</span></div>'
    c=color or CH[0]
    return f'<div class="gauge"><svg viewBox="0 0 140 84" style="width:160px;height:auto" role="img" aria-label="{label} {pct}%">{arc(0,1,LINE)}{arc(0,max(v,1)/100,c)}<text x="70" y="66" text-anchor="middle" font-size="22" font-weight="600" fill="{INK}">{pct}%</text></svg><span class="kpi-sub">{label}</span></div>'
def ring(pct, color=None, size=44):
    import math
    c=color or CH[0]; r=16; circ=2*math.pi*r
    return f'<svg viewBox="0 0 40 40" width="{size}" height="{size}" role="img" aria-label="{pct}%"><circle cx="20" cy="20" r="{r}" fill="none" stroke="{LINE}" stroke-width="5"/><circle cx="20" cy="20" r="{r}" fill="none" stroke="{c}" stroke-width="5" stroke-linecap="round" stroke-dasharray="{circ*pct/100:.1f} {circ:.1f}" transform="rotate(-90 20 20)"/><text x="20" y="24" text-anchor="middle" font-size="10" font-weight="700" fill="{INK}">{pct}%</text></svg>'
def avatar(initials, size="lg"):
    return f'<span class="avatar {size}">{initials}</span>'
def funnel(stages):
    mx=stages[0][1]; out=""
    for i,(l,v) in enumerate(stages):
        conv=f' · {v/stages[i-1][1]*100:.0f}% del paso anterior' if i else ''
        out+=f'<div class="funnel-row"><div class="funnel-bar" style="width:{v/mx*100:.0f}%;background:{CH[0]}">{v:,}</div><span>{l}{conv}</span></div>'
    return f'<div class="funnel">{out}</div>'
def stacked(parts):
    bar="".join(f'<div title="{l} {p}%" style="width:{p}%;background:{CH[i%4]}"></div>' for i,(l,p) in enumerate(parts))
    leg="".join(f'<span class="leg"><i style="background:{CH[i%4]}"></i>{l} <b>{p}%</b></span>' for i,(l,p) in enumerate(parts))
    return f'<div class="chart"><div class="stack">{bar}</div><div class="legend">{leg}</div></div>'
def upload(label, hint):
    i=_nid(); return f'<div class="upload"><label for="{i}">{label}</label><input id="{i}" type="file"><span class="kpi-sub">{hint}</span></div>'
def pager(total, per=20):
    pages="".join(f'<a href="#" aria-label="Página {n}" class="pg{" on" if n==1 else ""}">{n}</a>' for n in (1,2,3))
    return f'<div class="wf-pager pager"><span>{total} registros · {per} por página<span class="wf-shown"></span></span><span class="pages">{pages}<a href="#" aria-label="Siguiente" class="pg"><span class="chev"></span></a></span></div>'
def logo():
    return '<div class="brand brand-dark"><img src="assets/logo.webp" alt="Cambridge School of Languages" style="width:240px"></div>'
def flow(steps, horizontal=None):
    """Pasos de proceso numerados (línea vertical estilo GOV.UK). Cada paso: texto o (título, detalle, estado, 'done'|'now'|'')."""
    h=len(steps)<=3 if horizontal is None else horizontal
    lis=""
    for st in steps:
        t,d,e,k=(st+("","","",""))[:4] if isinstance(st,tuple) else (st,"","","")
        lis+=f'<li{f" class=is-{k}" if k else ""}><span class="p-t">{t}</span>{f"<span class=p-s>{e}</span>" if e else ""}{f"<span class=p-d>{d}</span>" if d else ""}</li>'
    return f'<ol class="proc{" proc-h" if h else ""}">{lis}</ol>'
def row(*cells, gap=16):
    return f'<div class="row" style="gap:{gap}px">'+"".join(cells)+'</div>'
def foot(*buttons):
    """Pie de formulario fijo abajo: acción principal primero, luego secundarias."""
    def _tert(b):
        # Cancelar / Salir sin guardar: acción terciaria, como enlace a la izquierda (referencia Nueva matrícula)
        if re.search(r'>(Cancelar|Salir sin guardar|Volver)<',b) and 'btn-primary' not in b and 'btn-ghost' not in b:
            b=re.sub(r'class="btn(?=[ "])','class="btn btn-ghost',b,count=1)
        return b
    return '<div class="form-foot">'+"".join(_tert(b) for b in buttons)+'</div>'
def stack(*parts):
    """Bloques a todo el ancho, uno debajo del otro (cuando una columna puede quedar vacía según el rol)."""
    return "".join(p for p in parts if isinstance(p,str))
def two(a,b, ratio="1fr 1fr"):
    a=f'<div class="g-cell">{a}</div>'; b=f'<div class="g-cell">{b}</div>'
    if ratio=="1fr 1fr": return f'<div class="grid grid-2">{a}{b}</div>'
    return f'<div class="grid grid-r" style="--cols:{ratio}">{a}{b}</div>'
def card(title, inner, extra=""):
    head=f'<div class="card-head"><h2>{title}</h2>{extra}</div>' if (title or extra) else ""
    return f'<section class="card">{head}{inner}</section>'
def hero(pairs, actions="", extra="", tag=""):
    """Cabecera de página de detalle: tarjeta con datos clave en cuadrícula, acciones a la derecha y contenido extra (p. ej. progreso)."""
    facts="".join(f'<div class="fact"><dt>{k}</dt><dd>{v}</dd></div>' for k,v in pairs)
    top=f'<div class="hero-top"><div class="hero-tag">{tag}</div><div class="hero-actions"><!--HA-->{split_actions(actions,2)}<!--/HA--></div></div>' if (tag or actions) else ""
    return f'<section class="card hero">{top}<dl class="facts">{facts}</dl>{extra}</section>'
def li(items):
    return '<ul class="list">'+"".join(f"<li>{i}</li>" for i in items)+'</ul>'
def course_item(name, meta, pct, status, grade, cert, href="DetalleMatricula.html", tone=0, sessions="", hours=""):
    """Fila de curso matriculado: ícono tintado, nombre, meta, sesiones/horas, anillo, estado, nota, certificado."""
    tints=["var(--surface-2)"]*4; inks=["var(--ink-2)"]*4
    g=grade.split("/") if "/" in grade else [grade,""]
    return (f'<div class="course"><span class="course-ico" style="background:{tints[tone%4]};color:{inks[tone%4]}"><svg viewBox="0 0 24 24">{SVG["book"]}</svg></span>'
            f'<div class="course-name"><a href="{href}">{name}</a><small>{meta}</small></div>'
            f'<div class="course-meta"><span><svg viewBox="0 0 24 24">{SVG["play"]}</svg>{sessions}</span><span><svg viewBox="0 0 24 24">{SVG["clock"]}</svg>{hours}</span></div>'
            f'{ring(pct,"var(--ok)" if pct>=100 else NAVY)}<span class="course-state">{status}<small>Certificado</small>{cert}</span><span class="course-grade">{g[0].strip()}{f"<small>/{g[1].strip()}</small>" if g[1] else ""}</span></div>')
def journey(levels):
    """Ruta del programa por niveles: (nivel, módulos, % avance, detalle). El ancho de cada tramo es proporcional a sus módulos."""
    segs="".join(f'<div class="journey-seg{" done" if p==100 else " now" if p>0 else ""}" style="flex:{m}"><div class="journey-bar"><i style="width:{p}%"></i></div><b>{n}</b><small>{d}</small></div>' for n,m,p,d in levels)
    return f'<div class="journey">{segs}</div>'
CHECK='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20 6L9 17l-5-5"/></svg>'
def route(levels):
    """Ruta de niveles del programa: (nivel, módulos, estado done|now|paid|todo, detalle, % del nivel actual)."""
    lab={"done":"Aprobado","now":"Estás aquí","paid":"Pagado","todo":"Por comprar"}
    lis=""
    for n,m,st,d,*pc in levels:
        pct=pc[0] if pc else (100 if st=="done" else 0)
        bar=f'<span class="r-bar" aria-hidden="true"><i style="width:{pct if st in ("now","done") else 0}%"></i></span>'
        name=f'<span class="r-name">{CHECK if st=="done" else ""}{n}</span>'
        here='<span class="r-here">Estás aquí</span>' if st=="now" else ('<span class="r-here r-paid">Pagado</span>' if st=="paid" else f'<span class="sr">{lab[st]}</span>')
        lis+=f'<li class="is-{st}" style="flex:{m}">{bar}{name}{here}<span class="r-det">{d}</span></li>'
    return f'<ol class="route" aria-label="Ruta de niveles del programa">{lis}</ol>'
def wizard(steps, summary="", saved="Borrador guardado 10:14"):
    """Asistente de pasos: steps=[(título, html, subtítulo)]. Un paso visible a la vez (JS en page()), stepper con barra de progreso y resumen lateral."""
    lis="".join(f'<li><button type="button"><span class="s-n">{i+1}</span><span class="s-t">{t}</span></button></li>' for i,(t,_,_) in enumerate(steps))
    secs="".join(f'<section class="wiz-step" data-title="{t}" aria-labelledby="wz{i}"><h3 id="wz{i}"><span class="sr">Paso {i+1} · </span>{t}{f"<small>{sub}</small>" if sub else ""}</h3>{h}</section>' for i,(t,h,sub) in enumerate(steps))
    sv=f'<!--SAVED--><p class="wiz-saved">{ico("check","nav-ico")}{saved.replace("guardado ","guardado · ")}</p><!--/SAVED-->' if saved else ""
    return (f'<div class="wizard{" has-sum" if summary else ""}" data-wizard>{sv}<div class="wiz-head"><ol class="stepper" aria-label="Pasos">{lis}</ol>'
            f'<div class="wiz-mobile"><b></b><button type="button" class="btn btn-ghost wiz-toggle" aria-expanded="false">Ver pasos</button></div>'
            f'<div class="wiz-progress" aria-hidden="true"><i></i></div></div><div class="wiz-main">{secs}</div>{summary}</div>')
def wiz_summary(title_total, rows, extra="", title="Resumen", who=None, tag="", chips=None):
    """Resumen lateral del asistente: rows=[(etiqueta, valor)] con '---' para separador y '*' al inicio para el total.
    who=(nombre, detalle) pone avatar con iniciales; tag = etiqueta a la derecha del título; chips=[(título, [chip…], pie)] (chip con '*' = destacado)."""
    body=""
    if who:
        ini="".join(w[0] for w in who[0].split()[:2]).upper()
        body+=f'<div class="sum-who"><span class="avatar lg" aria-hidden="true">{ini}</span><div><b>{who[0]}</b><small>{who[1]}</small></div></div>'
    if chips:
        def _chip(c): return f'<span class="chip{" is-on" if c.startswith("*") else ""}">{c.lstrip("*")}</span>'
        body+='<div class="sum-chips">'+"".join(f'<div><h4>{t}</h4><p>{"".join(_chip(c) for c in cs)}</p>{f"<small>{pie}</small>" if pie else ""}</div>' for t,cs,pie in chips)+'</div>'
    for r in rows:
        if r=="---": body+="<hr>"; continue
        k,v=r; tot=k.startswith("*")
        neg=isinstance(v,str) and v.startswith(("-$","−$"))
        body+=f'<dl class="{"tot" if tot else ""}{" neg" if neg else ""}"><dt>{k.lstrip("*")}</dt><dd>{v}</dd></dl>'
    return f'<details class="wiz-summary" open><summary><span class="sum-t">{title}</span>{f"<span class=sum-tag>{tag}</span>" if tag else f"<span>{title_total}</span>"}</summary><div class="wiz-sum-body">{body}{extra}</div></details>'
def wizcard(steps_html, summary=""):
    """Convierte step()+step()… en un asistente de pasos (un paso a la vez)."""
    parts=steps_html.split('<div class="step"><span class="step-n">')[1:]
    out=[]
    for p_ in parts:
        body=p_.split('<div class="step-body"><h3>',1)[1]
        head,inner=body.split('</h3>',1)
        inner=inner[:-len('</div></div>')]
        m=re.match(r'(.*?)<small>(.*)</small>$',head,re.S)
        t,sub=(m.group(1),m.group(2)) if m else (head,"")
        out.append((t.strip(),inner,sub))
    return wizard(out, summary)
def facts(pairs):
    """Resumen en cuadrícula (etiqueta arriba, valor abajo), igual que la cabecera de detalle. Para confirmaciones y resúmenes."""
    return '<dl class="facts">'+"".join(f'<div class="fact"><dt>{k}</dt><dd>{v}</dd></div>' for k,v in pairs)+'</dl>'
def info_line(text):
    """Aviso breve en línea (fondo azul claro con ícono): solo para un dato que el usuario necesita en ese momento."""
    return f'<p class="info-line"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8h.01"/></svg>{text}</p>'
def student_picker(name, doc, new_href="NuevoEstudiante.html", status="Estudiante seleccionado"):
    """Selector de estudiante: control Buscar / Nuevo, buscador y tarjeta del estudiante elegido con 'Cambiar'."""
    ini="".join(w[0] for w in name.split()[:2]).upper()
    return ('<div class="pick-seg" role="group" aria-label="Estudiante"><button type="button" class="is-on" aria-pressed="true">Buscar estudiante</button>'
            f'<a href="{new_href}">Nuevo estudiante</a></div>'
            '<label class="pick-search"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/></svg>'
            '<span class="sr">Buscar por nombre, cédula o pasaporte</span><input type="search" id="pick-q" placeholder="Buscar por nombre, cédula o pasaporte" autocomplete="off"></label>'
            f'<div class="pick-card"><span class="avatar lg" aria-hidden="true">{ini}</span><div class="pick-who"><b>{name}</b><small>{doc}</small></div>'
            f'<span class="pick-ok"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20 6L9 17l-5-5"/></svg>{status}</span>'
            '<button type="button" class="pick-change" data-focus="pick-q">Cambiar</button></div>')
_LID=[0]
def ledger_calc(items, disc=10, lid=None):
    """Tabla de valores con descuento recalculable (JS en page()). items=(concepto, detalle, valor, aplica_descuento).
    El selector de descuento se crea con disc_field(lid). Los elementos con data-total-for=lid / data-disc-for=lid se actualizan solos."""
    if lid is None: _LID[0]+=1; lid=f"lg{_LID[0]}"
    rows=""; tot=0; dsc=0
    for c,d,v,ok in items:
        dv=round(v*disc/100) if ok else 0; tot+=v-dv; dsc+=dv
        rows+=(f'<div>{c}<small>{d}</small></div><div class="n">${v:,}</div><div class="n ld"{" data-dc" if ok else ""}>{f"{disc}%" if ok and disc else "—"}</div><div class="n" data-sub data-v="{v}">${v-dv:,}</div>')
    return (f'<div class="ledger" data-ledger="{lid}"><div class="lh">Concepto</div><div class="lh n">Valor</div><div class="lh n ld">Dcto.</div><div class="lh n">Subtotal</div>{rows}'
            f'<div class="lt">Total</div><div class="lt n"></div><div class="lt n ld" data-ldisc>{f"-${dsc:,}" if dsc else "—"}</div><div class="lt n" data-ltotal>${tot:,}</div></div>')
DESCUENTOS=[(0,"Sin descuento"),(10,"Referido · 10%"),(10,"Hermano o familiar matriculado · 10% · requiere aprobación"),(10,"Promoción vigente · 10%"),(5,"Pronto pago · 5%"),(15,"Convenio Grupo Nova · 15% (se aplica solo si en el paso 1 paga la empresa)"),(10,"Alianza Banco del Valle · 10% (paga el estudiante)"),(20,"Beneficio cancela 2 módulos · 20% · pasa a aprobación"),(100,"Indexado · 100%")]
def disc_field(lid, value=10, limit=10, opts=None):
    """Selector de descuento ligado a un ledger_calc, con la tabla de descuentos (DESCUENTOS: la real la envían Dayana y Estefanía). Por encima del límite del asesor avisa que pasa a aprobación."""
    _FID[0]+=1; i=f"f{_FID[0]}"
    opts=opts or DESCUENTOS; seen=False; o=""
    for p,t in opts:
        sel_=(p==value and not seen); seen=seen or sel_
        o+=f'<option value="{p}"{" selected" if sel_ else ""}>{t}</option>'
    return f'<div class="field"><label for="{i}">Descuento (tabla de descuentos)</label><select id="{i}" class="ctl" data-disc="{lid}" data-limit="{limit}">{o}</select><small class="field-hint" data-disc-hint>Los valores de la tabla y el total se recalculan al cambiar</small></div>'
def _disc_field_old(lid, value=10, limit=10):
    _FID[0]+=1; i=f"f{_FID[0]}"
    opts=[(0,"0% · sin descuento"),(5,"5%"),(10,f"10% · tu límite sin aprobación"),(15,"15% · pasa a aprobación de Dirección Comercial"),(20,"20% · pasa a aprobación de Dirección Comercial")]
    o="".join(f'<option value="{p}"{" selected" if p==value else ""}>{t}</option>' for p,t in opts)
    return f'<div class="field"><label for="{i}">Descuento sobre el curso</label><select id="{i}" class="ctl" data-disc="{lid}" data-limit="{limit}">{o}</select><small class="field-hint" data-disc-hint>Los valores de la tabla y el total se recalculan al cambiar</small></div>'
def addmod_btn(label="Agregar otro módulo"):
    """Botón que agrega una fila de módulo al último grupo del paso (sin diálogo)."""
    return f'<button type="button" class="btn" data-addmod>{label}</button>'
def mod_row(n, nivel, prog, prog_sub, code, code_sub, fecha, estado):
    return f'<div class="mod"><div class="m-n"><b>Módulo {n}</b><small>Nivel {nivel}</small></div><div>{prog}<small>{prog_sub}</small></div><div><span class="mono">{code}</span><small>{code_sub}</small></div><div>{fecha}<small>inicia</small></div><div>{estado}</div></div>'
ORIGENES=["Facebook","Instagram","TikTok","Facebook Forms","WhatsApp","Exalumno","Referencia / Referido","Convenios empresariales","Alianzas","Feria","Walk in","Contacto Web","Test Online","Otros"]  # mismo orden y etiquetas que Contact Channel en TeamDesk
ORIGENES_PAGADOS=["Facebook","Instagram","TikTok","Facebook Forms"]
CANALES_PAUTA=["Meta Ads · Facebook","Meta Ads · Instagram","TikTok Ads","Google Ads","Facebook Forms (formulario de la pauta)","Orgánico (sin pauta)"]
WALKIN_COMO=["Fachada o sector","Redes sociales orgánicas","Google o IA orgánica","Pauta digital visualizada","Activaciones o ferias","Prensa o medios","Conocía la marca SOL","Asociación de marca","Otros"]
def origen_fields(origen="Instagram", canal="Meta Ads · Instagram", como="Fachada o sector", req=True):
    """Origen del lead (lista única de Dirección Comercial) + campos dependientes: canal de la estrategia pagada (Facebook, Instagram, TikTok, Facebook Forms)
    y '¿Cómo nos conoció?' cuando el origen es Walk-in. La clasificación se conserva al pasar a Ganado (hoy es una etiqueta en Kommo)."""
    _FID[0]+=1; a=f"f{_FID[0]}"; _FID[0]+=1; b=f"f{_FID[0]}"; _FID[0]+=1; c=f"f{_FID[0]}"
    rq=' aria-required="true"' if req else ""; em="<em>*</em>" if req else ""
    oo="".join(f'<option{" selected" if o==origen else ""}>{o}</option>' for o in ORIGENES)
    co="".join(f'<option{" selected" if o==canal else ""}>{o}</option>' for o in CANALES_PAUTA)
    wo="".join(f'<option{" selected" if o==como else ""}>{o}</option>' for o in WALKIN_COMO)
    pag=origen in ORIGENES_PAGADOS; wk=origen=="Walk in"
    return (f'<div class="field"><label for="{a}">Origen del lead{em}</label><select id="{a}" class="ctl"{rq} data-origen="{b},{c}">{oo}</select><small class="field-hint">Mismo catálogo en Kommo y en la plataforma; se conserva al pasar a Ganado</small></div>'
            f'<div class="field" data-origen-pauta{"" if pag else " hidden"}><label for="{b}">Canal de la estrategia pagada{em}</label><select id="{b}" class="ctl">{co}</select><small class="field-hint">Para pauta: de qué canal llegó exactamente</small></div>'
            f'<div class="field" data-origen-walkin{"" if wk else " hidden"}><label for="{c}">¿Cómo nos conoció? (walk-in){em}</label><select id="{c}" class="ctl">{wo}</select><small class="field-hint">Si el lead entró solo como Walk-in, el asesor lo completa a mano</small></div>'
            +dep_select("¿Es referido?",["No","Sí"],"No",{"Sí": field("Referido por","",'text',None,True,"Nombre o cédula del estudiante o exalumno que lo recomendó; se usa para el descuento por referido y el reporte de referidos")},req=False,hint="Márcalo aunque el lead haya entrado como Walk in o por WhatsApp"))
def pills(items, on=0, multi=False, sede=False):
    """sede=True: las pastillas controlan el selector de sede global (una, varias combinadas o 'Consolidado' = Todas); las cifras sv() se suman."""
    out="".join(f'<button type="button" class="pill{" on" if (i in on if isinstance(on,(list,tuple,set)) else i==on) else ""}" aria-pressed="{"true" if (i in on if isinstance(on,(list,tuple,set)) else i==on) else "false"}">{t}</button>' for i,t in enumerate(items))
    return f'<div class="pills"{" data-multi" if multi else ""}{" data-sede-pills" if sede else ""}>{out}</div>'
def dep_select(label, options, value, deps, req=True, hint=""):
    """Select cuyo valor muestra u oculta grupos de campos: deps={valor: html_de_campos}. Los grupos no listados se ocultan."""
    _FID[0]+=1; i=f"f{_FID[0]}"
    o="".join(f'<option{" selected" if x==value else ""}>{x}</option>' for x in options)
    rq=' aria-required="true"' if req else ""; em="<em>*</em>" if req else ""
    out=f'<div class="field"><label for="{i}">{label}{em}</label><select id="{i}" class="ctl"{rq} data-dep="{i}">{o}</select>{f"<small class=field-hint>{hint}</small>" if hint else ""}</div>'
    for when,html in deps.items():
        out+=f'<div class="dep-group" data-dep-for="{i}" data-dep-when="{when}"{"" if when==value else " hidden"}>{html}</div>'
    return out
def tasks(items, title="Qué tengo pendiente hoy"):
    """Lista de tareas con estado (estilo Task list de GOV.UK): (título, detalle, estado, href)."""
    lis="".join(f'<li><span><a href="{h}">{t}</a><small>{d}</small></span>{e}<a href="{h}" class="row-go" aria-label="Abrir: {t}"><span class="chev" aria-hidden="true"></span></a></li>' for t,d,e,h in items)
    return f'<section aria-label="{title}"><h2 class="section-title" style="margin:0 0 12px">{title}</h2><ul class="tasks">{lis}</ul></section>'
def step(n, title, inner, sub=""):
    return f'<div class="step"><span class="step-n">{n}</span><div class="step-body"><h3>{title}{f"<small>{sub}</small>" if sub else ""}</h3>{inner}</div></div>'
# ================= FIN TEMA =================

# ================= PROTOTIPO nov 2026 · rematrícula, matrícula + factura, capacidad, conciliación y entregas digitales =================
def calendario_curso(inicio="2027-02-01", dias=(1,2,3,4), hps="2", total="36"):
    """Calendario del curso: calcula primera clase, fin y feriados saltados. JS: assets/cursos.js"""
    nombres=["Lu","Ma","Mi","Ju","Vi","Sa"]
    chips="".join(f'<label class="daychip"><input type="checkbox" data-cal-day value="{i+1}"{" checked" if (i+1) in dias else ""}><span>{n}</span></label>' for i,n in enumerate(nombres))
    return ('<div class="cal" data-cal><div class="cal-in">'
            +field("Fecha de inicio",inicio,"date",None,True)
            +'<div class="field"><span class="lbl">Días de clase</span><div class="daychips" role="group" aria-label="Días de clase">'+chips+'</div></div>'
            +field("Horas por sesión",hps,"select",["1","2","4"],True)+field("Total de horas",total,"number",None,True,"One to one: paquete de 20 o 40 h")+'</div>'
            +'<dl class="cal-out" aria-live="polite"><div><dt>Primera clase</dt><dd data-cal-first>—</dd></div><div><dt>Fin del curso</dt><dd data-cal-end>—</dd></div><div><dt>Sesiones</dt><dd data-cal-sessions>—</dd></div><div class="cal-skip"><dt>Feriados saltados</dt><dd data-cal-skipped>—</dd></div></dl></div>'
            +'<script src="assets/cursos.js"></script>')

METODOS_PAGO=["Efectivo","Tarjeta de débito","Tarjeta de crédito","Depósito","Transferencia","Nota de crédito","Pago en línea (link)","Retención del cliente","Otro (cheque, cruce de cuentas, gift card)"]
def _comp():
    return field("Comprobante (PDF, JPG o PNG)","","file",None,True,"El que mandó el cliente por WhatsApp o el del historial de la plataforma")
def pago_linea(n, metodo, monto, visible=True):
    """Una línea de pago: el método define qué datos se piden y si se adjunta comprobante. Fecha de cierre de caja = día en que Contabilidad lo revisa."""
    deps={
     "Efectivo": form([("Recibo de caja","0432","text",None,False,"Automático"),("Persona que entrega el efectivo","Camila Sánchez","text",None,True)],cols=2),
     "Tarjeta de débito": form([("Datáfono","Datafast · Banco Pichincha","select",["Datafast · Banco Pichincha","Medianet · Produbanco"],True),("Nombre de tarjeta","Visa","select",["Visa","Mastercard","Diners Club","American Express","Discover"],True),("Últimos 4 dígitos de la tarjeta","4821","text",None,True,"Nunca el número completo"),("Lote","0193","text",None,True,"Con el lote Contabilidad cruza la liquidación del banco"),("Referencia","004512","text",None,True,"Está en el voucher, junto al lote"),("Número de autorización","209832","text",None,False,"Opcional · está en el voucher")],cols=3)+_comp(),
     "Tarjeta de crédito": form([("Datáfono","Datafast · Banco Pichincha","select",["Datafast · Banco Pichincha","Medianet · Produbanco"],True),("Nombre de tarjeta","Visa","select",["Visa","Mastercard","Diners Club","American Express","Discover"],True),("Últimos 4 dígitos de la tarjeta","4821","text",None,True,"Nunca el número completo"),("Lote","0193","text",None,True,"Con el lote Contabilidad cruza la liquidación del banco"),("Referencia","004512","text",None,True,"Está en el voucher, junto al lote"),("Tipo de pago","Corriente","select",["Corriente","Diferido 3 meses","Diferido 6 meses","Diferido 12 meses"],True)],cols=3)+_comp(),
     "Depósito": form([("Número de documento","55120","text",None,True,"El de la papeleta"),("Persona que realiza el depósito","Andrés Pazmiño","text",None,True),("Cuenta donde se realiza el depósito","Banco Pichincha · ahorros Cambridge Quito","select",["Banco Pichincha · ahorros Cambridge Quito","Banco Pichincha · corriente Cambridge","Produbanco · corriente Cambridge"],True)],cols=3)+_comp(),
     "Transferencia": form([("Número de documento","928390","text",None,True,"El del comprobante que mandó el cliente"),("Persona que realiza la transferencia","Sebastián Ríos","text",None,True),("Cuenta donde se realiza la transferencia","Banco Pichincha · corriente Cambridge","select",["Banco Pichincha · ahorros Cambridge Quito","Banco Pichincha · corriente Cambridge","Produbanco · corriente Cambridge"],True),("Banco de origen","Banco Pichincha","select",["Banco Pichincha","Otro banco (interbancaria)"],False,"Si es de otro banco, el número puede no coincidir con el del banco: se concilia por monto y fecha")],cols=2)+_comp(),
     "Nota de crédito": form([("Nota de crédito a aplicar","NC-000000313 · $25.00 · vigente","select",["NC-000000313 · $25.00 · vigente","NC-000000311 · $250.00 · vigente"],True,"Vigencia de 12 meses desde su emisión"),("Número de la nota","NC-000000313","text",None,False,"Automático")],cols=2),
     "Pago en línea (link)": form([("Tipo","Nuvei","select",["Bendo","Nuvei","Datafast"],True,"La pasarela por la que pagó"),("Nombre del pagador","Andrea Villacís","text",None,True,"Quien realiza el pago; puede no ser el estudiante"),("Nombre de tarjeta","Visa","select",["Visa","Mastercard","Diners Club","American Express","Discover"],True),("Últimos 4 dígitos de la tarjeta","7714","text",None,True,"Nunca el número completo"),("Autorización","209832","text",None,True),("Recibo","R-4471","text",None,True,"El número de recibo de la pasarela")],cols=3)+field("Traer del historial de links","— elegir —","select",["— elegir —","LP-4471 · Andrea Villacís · $545.00 · aut. 209832","LP-4472 · Roberto Salgado · $225.00 · aut. 209833","LP-4475 · Martín Ortega · $160.00 · aut. 209835"],False,"Trae el pagador, la tarjeta, la autorización y el recibo; no hay que copiar nada")+_comp(),
     "Retención del cliente": form([("Comprobante de retención","001-001-000004521","select",["001-001-000004521 · Andes Logística S.A. · $9.80","001-002-000000877 · Textiles del Valle Cía. Ltda. · $17.50"],True,"Dora las baja del SRI; aquí solo se elige la que corresponde a la factura"),("Retención de renta","9.80","number",None,False,"Automático"),("Retención de IVA","0.00","number",None,False,"Automático")],cols=3),
     "Otro (cheque, cruce de cuentas, gift card)": form([("Tipo","Cheque","select",["Cheque","Cruce de cuentas","Gift card"],True),("Número del documento","000118","text",None,True)],cols=2)+_comp()}
    head='<div class="pago-head"><b>Pago '+str(n)+'</b>'+('' if n==1 else '<button type="button" class="btn btn-ghost" data-pago-del>Quitar</button>')+'</div>'
    comun=form([("Valor",monto,"number",None,True,"Lo que paga con este método"),("Fecha del pago","2026-10-23","date",None,True,"En una transferencia, la fecha de la transferencia"),("Fecha de cierre de caja","2026-10-23","date",None,True,"El día en que se cierra la caja; Contabilidad revisa el pago con esa fecha")],cols=3)
    return '<div class="pago-line" data-pago-line'+('' if visible else ' hidden')+'>'+head+dep_select("Método de pago",METODOS_PAGO,metodo,deps)+comun+'</div>'
def pagos_bloque(total):
    t=float(total)
    lineas=pago_linea(1,"Transferencia",f"{t:.2f}")+pago_linea(2,"Tarjeta de crédito","0.00",False)+pago_linea(3,"Efectivo","0.00",False)
    tabla=table(["Método","Qué se registra","Comprobante adjunto"],[
      ["Efectivo","valor, fecha, recibo de caja y quién entrega","No"],["Depósito","valor, fecha, número de documento, quién deposita y cuenta de destino","Sí"],["Transferencia","valor, fecha de la transferencia, número de documento, quién transfiere y cuenta de destino","Sí · el del cliente"],
      ["Tarjeta en físico (datáfono)","valor, fecha, nombre de tarjeta, últimos 4 dígitos, lote y referencia","Sí · foto del voucher"],["Pago en línea","valor, fecha, tipo (Bendo o Nuvei), pagador, nombre de tarjeta, últimos 4 dígitos, autorización y recibo","Sí · se trae del historial"],
      ["Nota de crédito","la nota que se aplica (vigencia de 12 meses)","No · queda ligada"],["Retención del cliente","el comprobante de retención que Dora bajó del SRI","No · queda ligada"],["Otro","tipo (cheque, cruce de cuentas, gift card) y número","Sí"]],wide=0)
    return ('<div data-pagos data-total="'+f"{t:.2f}"+'">'+lineas
            +'<div class="pago-bar"><button type="button" class="btn btn-ghost" data-pago-add>Agregar otro método de pago</button><span class="pagos-sum" data-pagos-sum aria-live="polite"></span></div></div>'
            +'<details class="policy"><summary>Qué se pide según el método</summary>'+tabla+kv(("Fecha de cierre de caja","cada pago lleva el día de cierre con el que Contabilidad lo revisa"),("Comprobantes","quedan adjuntos al pago y a la factura; no hace falta imprimirlos ni pegarlos en hojas"),("En Dora","cada forma de pago va a su cuenta contable; sin los datos obligatorios no se puede guardar, así nadie registra una tarjeta como efectivo"))+'</details>'
            +'<script src="assets/pagos.js"></script>')

def aprob_descuento(lid):
    """Bloque 'Aprobado por': aparece solo si el descuento lo exige (más del límite del asesor, hermanos o beneficios) y bloquea el guardado hasta registrarlo. JS: assets/descuentos.js"""
    return (f'<div class="appr" data-appr-for="{lid}" data-appr-required="0" hidden><div class="appr-head"><b>Aprobación del descuento</b><span data-appr-msg></span></div>'
            +form([("Aprobado por","","select",["Selecciona quién aprobó…","Dirección Comercial","Administración General","Gerencia General"],True,"Obligatorio antes de guardar la matrícula"),
                   ("Referencia de la aprobación","","text",None,False,"Ej.: solicitud en Aprobaciones o correo"),
                   ("Fecha y hora de la aprobación","se registra al guardar","text",None,False,"Automático")],cols=3)
            +'</div><script src="assets/descuentos.js"></script>')
def politica_descuentos():
    """Tabla de políticas (supuestos hasta recibir la tabla real de Dirección Comercial y Administración)."""
    rows=[]
    for pct,t in DESCUENTOS:
        if pct==0: continue
        nombre=t.split(" · ")[0].split(" (")[0]
        aprob="Sí · registra quién aprobó" if (pct>10 or "aprobaci" in t.lower() or "hermano" in t.lower()) else "No · hasta 10% lo aplica el asesor"
        rows.append([nombre,f"{pct}%",aprob])
    return ('<details class="policy"><summary>Ver políticas de descuento</summary>'+table(["Motivo","Descuento","¿Necesita aprobación?"],rows,wide=0)
            +kv(("Regla","hasta 10% lo aplica el asesor; más de 10%, hermanos y beneficios por pago de módulos necesitan aprobación"),("Registro","el nombre de quien aprobó, la fecha y la referencia quedan en la matrícula antes de guardarla"),
                ("Tabla real",badge("Por confirmar")+'<small> · la envían Dirección Comercial y Administración</small>'))+'</details>')

# Helpers y acciones compartidos por Cursos, Rematrícula, Facturas, Tablero y las pantallas de entrega de libros.
import urllib.parse
ACTIONS.update({
 # Marcar clase con geolocalización (propuesta)
 "Pedir validación al coordinador":("Se envía al coordinador de la sede el motivo por el que no pudiste marcar desde la sede (sin señal, clase fuera de la sede, celular sin batería). Si la valida, la sesión cuenta; si no, queda como no dictada. "+AUDIT,None),
 "Validar marcación":("El coordinador confirma que la clase sí se dictó aunque la marcación quedó fuera del radio o sin ubicación. La sesión pasa a Confirmada y suma horas a la payment sheet. Se pide un motivo. "+AUDIT,None),
 "Rechazar marcación":("La sesión queda como No dictada: no suma horas ni avance. Se pide un motivo y se avisa al profesor. "+AUDIT,None),
 "Guardar radio de la sede":("Se guarda el radio permitido alrededor de la sede y la ventana de tiempo para marcar. Aplica a las clases presenciales desde mañana. "+AUDIT,None),
})
ACTIONS.update({
 # Contabilidad · Dora (sesión con Contabilidad, 24 nov)
 "Cargar liquidación de tarjetas":("Se elige el archivo de liquidación del banco o de la pasarela (Excel o CSV). La plataforma cruza cada lote o referencia con las ventas con tarjeta y marca lo que cuadra, lo que tiene diferencia y lo que no tiene venta. "+AUDIT,None),
 "Marcar como pagado":("Contabilidad registra el número de la factura del profesor y la fecha del egreso hecho en Dora. La payment sheet del mes queda Pagada para ese profesor y él lo ve en su perfil. "+AUDIT,None),
 "Sincronizar catálogo con Dora":("Se comparan los servicios y productos de la plataforma con los de Dora. Los que coinciden quedan vinculados con su código y su cuenta; los que faltan se listan para crearlos en Dora. No se factura un ítem sin vincular. "+AUDIT,None),
 "Probar conexión con Dora":("Se hace una consulta de prueba a Dora con las credenciales guardadas y se muestra si respondió. No crea ni cambia ningún documento.",None),
})
ACTIONS.update({
 # Sesión administrativa (3 dic)
 "Solicitar permiso":("La solicitud queda registrada con el motivo, las fechas, el reemplazo y el respaldo, y pasa a Administración y a Gerencia General. El colaborador ve el estado en su Inicio.",None),
 "Aprobar permiso":("El permiso queda como Procede, con la forma de descuento elegida (vacaciones, sin descuento o descuento del rol). Se avisa al colaborador y a su reemplazo, y entra al reporte del mes para Contabilidad.",None),
 "Negar permiso":("El permiso queda como No procede, con la observación de quien lo niega. Se avisa al colaborador.",None),
 "Nueva acta de reunión":("Se abre el acta con la plantilla elegida: datos de la reunión, asistentes, temas tratados y compromisos. Cada compromiso lleva responsable, fecha y recursos aprobados.",None),
 "Registrar seguimiento de compromiso":("Se abre el compromiso elegido: el responsable marca Pendiente o Ejecutado, escribe el comentario obligatorio y puede adjuntar un archivo. Si queda ejecutado, pasa al supervisor para su visto bueno.",None),
 "Aprobar gasto":("El gasto queda aprobado con tu usuario, fecha y comentario, y suma al ejecutado de su rubro y de su área. Quien lo pidió recibe el aviso. "+AUDIT,None),
 "Denegar gasto":("El gasto queda denegado con tu comentario y quien lo pidió recibe el aviso. No suma al ejecutado. "+AUDIT,None),
 "Enviar solicitud de gasto":("La solicitud llega a quien aprueba, en la plataforma y por correo, y queda en Por aprobar. "+AUDIT,None),
 "Adjuntar comprobante":("El comprobante queda guardado en el gasto y deja de contar como gasto sin comprobante. "+AUDIT,None),
 "Aprobar horas extras":("Las horas quedan aprobadas y entran al reporte del mes para Contabilidad, que las paga en el rol de Dora. "+AUDIT,None),
 "Rechazar horas extras":("Las horas no entran al reporte. Se pide un motivo y se avisa al colaborador. "+AUDIT,None),
 "Registrar horas extras":("El registro queda Por aprobar y Administración recibe el aviso. El colaborador ve el estado desde el mismo QR.",None),
 "Enviar reporte de horas extras a Contabilidad":("Contabilidad recibe el reporte del mes con las horas aprobadas por colaborador y por tipo; las horas por aprobar no se incluyen. "+AUDIT,None),
 "Enviar recordatorio de contrato":("Se envía un recordatorio por correo y en el portal a los profesores con contrato pendiente de aceptar.",None),
 "Editar plantilla de contrato":("Se edita el texto del contrato por curso; los campos entre «» se llenan solos. El cambio aplica a los contratos nuevos. "+AUDIT,None),
 "Aceptar contrato":("Aceptas las fechas, el horario, las horas y la tarifa de este curso. Queda registrado con fecha, hora y código de verificación, y tus sesiones entran a la payment sheet.",None),
 "Crear ficha del candidato":("Se crea la ficha con sus documentos y empieza el proceso de contratación. Queda visible para todas las sedes.","DetalleCandidato.html"),
 "Enviar cotización a aprobación":("La cotización va a la bandeja de Aprobaciones con el precio, el margen y el punto de equilibrio calculados. Gerencia la aprueba o pide ajustar el precio.","Aprobaciones.html"),
 "Enviar liquidación de indexados a Cuenca":("Se envía a la sede Cuenca la liquidación del semestre con las dos tablas y el saldo para su revisión. "+AUDIT,None),
 "Nuevo rubro de presupuesto":("Se agrega un rubro con su área, tope anual y centro de costo. Lo aprueba Gerencia.",None),
 "Aprobar presupuesto":("La solicitud queda aprobada y el monto se reserva del disponible del rubro. Si lo excede, queda marcado como excedido. "+AUDIT,None),
 "Rechazar presupuesto":("La solicitud se rechaza con un motivo y se avisa a quien la pidió. "+AUDIT,None),
 "Nuevo compromiso":("Se registra el compromiso con su reunión, responsable y fecha. El responsable recibe recordatorios hasta marcarlo cumplido.",None),
 "Enviar recordatorio de informe":("Se envía un recordatorio al responsable con la plantilla y la fecha de entrega.",None),
 "Descargar contrato en PDF":("Se descarga el contrato del curso en PDF.",None),
 "Descargar informe en PDF":("Se descarga el informe en PDF.",None),
 "Aprobar tarifa":("La tarifa queda aprobada por Coordinación Administrativa y se usa en los contratos por curso. Si está fuera del rango de la calculadora, pasa a Dirección. "+AUDIT,None),
 "Enviar aviso al profesor":("El profesor recibe el aviso por correo y en su portal, con copia al coordinador de la sede.",None),
 "Registrar llamada de referencia":("Se registra quién llamó, cuándo, con quién habló y el resultado. Queda en el expediente del candidato.",None),
 "Nueva receta de material":("Se define el libro por defecto de un programa y nivel, su formato y si admite alternativa. Aplica a las ventas nuevas. "+AUDIT,None),
})
ACTIONS.update({
 "Enviar solicitud de presupuesto":("La solicitud pasa a aprobación de Gerencia con su justificación y respaldo. El total se compara con el disponible del rubro. "+AUDIT,None),
})
ACTIONS.update({
 # Entrega digital de libros
 "Buscar entrega":("Se busca la entrega pendiente por nombre, cédula, matrícula o ISBN. Si el estudiante tiene varias, se listan para elegir.",None),
 "Crear entrega manual":("Para un libro vendido sin matrícula (factura suelta) o una reposición: se crea una entrega ligada a la factura, con el mismo flujo de firma y recibo.","EntregarLibro.html"),
 "Enviar recordatorio de retiro":("Se envía un correo al estudiante (o a su representante) recordándole retirar el libro en su sede. Queda anotado en la entrega. El envío por WhatsApp es una propuesta aparte.",None),
 "Enviar recordatorio a todos":("Se envía el recordatorio de retiro a todos los matriculados de la lista que aún no retiran su libro. "+AUDIT,None),
 "Descargar recibo PDF":("Se descarga el recibo en PDF con estudiante, libro, fecha, hora, quién entregó y la firma. Es el mismo archivo que queda en la ficha del estudiante.",None),
 "Reenviar recibo por correo":("Se reenvía el PDF del recibo al correo del estudiante o de su representante. "+AUDIT,None),
 "Editar umbrales de stock":("Se edita el mínimo de libros por nivel y sede que dispara la alerta de stock bajo en el correo de las 07:00 y en Notificaciones. "+AUDIT,None),
 # Rematrícula
 "Rematricular seleccionados":("Para cada estudiante marcado se crea la matrícula en el siguiente curso (cupo reservado 72 h) y su factura, y se le avisa por correo. Los que tienen cuota vencida se omiten y se listan. "+AUDIT,None),
 "Enviar alerta de rematrícula":("Se envía el correo 'Tu nota es … tu nivel empieza el …' con el enlace para confirmar y pagar. Se registra el envío en la ficha.",None),
 "Recordar al profesor":("Se envía un recordatorio al profesor para cerrar las notas del módulo. Sin notas cerradas no se puede rematricular a nadie del curso.",None),
 "Guardar reglas de rematrícula":("Las reglas de la rematrícula se guardan y se aplican desde el próximo cierre de notas. "+AUDIT,None),
 "Matricular y facturar":("Se crea la matrícula 001-202603262 en el siguiente curso, se emite la factura con servicios educativos y materiales por separado (el módulo pagado por adelantado queda ligado a la bolsa) y se registra el pago con su comprobante. Si es transferencia queda 'Por conciliar' hasta que el extracto del banco la confirme. "+AUDIT,"DetalleFactura.html"),
 "Enviar enlace de compra con aceptación":("Se envía al estudiante por correo un enlace de compra con la casilla de aceptación de términos, política de no reembolso y datos ya marcada (puede desmarcarla). Al aceptar se guarda fecha, hora y dispositivo y le llega el comprobante. Requerimiento: falta la validación del equipo legal.",None),
 "Descargar RIDE en PDF":("Se descarga el RIDE de la factura en PDF.",None),
 "Enviar RIDE por correo":("Se envía al correo del cliente el RIDE en PDF con su diseño y el XML autorizado; ya no se envía en Word. Queda anotado en el historial de la factura.",None),
 "Registrar el cambio":("Se registra el cambio de curso, horario o modalidad. La matrícula se conserva con su código y su fecha de venta; el cambio queda como movimiento en el historial y el reporte de nuevos estudiantes no cambia.",None),
 "Agregar pago":("Se agrega otra línea de pago (p. ej. parte en efectivo y parte con transferencia) con su comprobante.",None),
 "Crear curso y continuar":("Se crea el curso del módulo 7 (0001-2026-0790) con el docente, el aula, el horario y el código del LMS indicados; la fecha de fin se calcula saltando feriados, se reserva el cupo y se avisa a Coordinación para crearlo en el LMS. Vuelves a la matrícula con este curso ya elegido. "+AUDIT,None),
 "Volver a generar ítems":("Se vuelven a leer los datos de la matrícula (módulos, descuento y material del nivel) y se recalculan los ítems de la factura. Los ítems que agregaste a mano se conservan.",None),
 "Agregar producto":("Se agrega un producto del inventario (libro, merchandising) a la sección Productos de la factura; descuenta stock al emitirla.",None),
 "Matricular a los que ya pagaron":("Los estudiantes con el módulo pagado se matriculan en el curso elegido usando ese módulo: no se emite otra factura, la matrícula queda ligada a la factura original y reciben el enlace de clase. "+AUDIT,None),
 "Asignar a un curso existente":("Se elige un curso abierto del mismo módulo y se matricula al estudiante con el módulo que ya pagó. No se emite otra factura. "+AUDIT,None),
 "Vincular a la bolsa":("Se liga la factura al módulo pagado de la bolsa del estudiante; queda disponible para matricularlo cuando exista el curso. No se emite nada nuevo y el saldo se recalcula. "+AUDIT,None),
 "Registrar recepción parcial":("Se suma al stock lo que llegó, el pedido queda 'Con pendientes' con los libros que faltan y se avisa al proveedor. Los libros ya vendidos se asignan a su entrega solo cuando lleguen. "+AUDIT,"Movimientos.html"),
 "Crear pedido con esta lista":("Se crea el pedido a Books & Bits con las cantidades de la lista de compra de la semana y queda En camino. Secretaría de la sede lo recibe cuando llegue. "+AUDIT,"Movimientos.html"),
 "Pedir los datos al cliente":("Se envía al cliente la plantilla de datos para el registro (correo; el envío por WhatsApp es una propuesta aparte): apellidos, nombres, cédula, fecha de nacimiento, celular, correo y el PDF de la cédula.",None),
 "Pedir la cédula al cliente":("Se envía un recordatorio al cliente pidiendo el PDF de la cédula del candidato. Sin ese documento no se puede registrar el examen, aunque el pago ya esté hecho.",None),
 "Pedir cédula":("Se envía un recordatorio al cliente pidiendo el PDF de la cédula. El candidato sigue en 'Falta cédula' y se muestra la fecha límite de inscripción para que no se pase de los 20 días.",None),
 "Pedir excepción de fecha":("Se envía la solicitud a Coordinación Académica para inscribir con menos de 20 días de anticipación. No está garantizada: el cliente queda informado. Queda en Aprobaciones. "+AUDIT,None),
 "Enviar resumen al cliente":("Se envía por correo el resumen con datos, examen y fecha para que el cliente los verifique. No se imprime nada.",None),
 "Guardar pendiente de cédula":("El candidato queda 'Falta cédula': la factura y el pago ya están registrados, se pide el PDF y se reserva el cupo hasta el cierre de inscripción (20 días antes). Si no llega a tiempo se avisa a Coordinación. "+AUDIT,"ExamenesInternacionales.html"),
 "Traer del historial de links":("Se abre el historial de links de pago, eliges el pago y se traen el código de autorización y el comprobante. No hay que descargar nada de la pasarela ni copiar números a mano.",None),
 "Editar regla":("Se abre la regla para cambiar cuándo se dispara, a quién avisa, por qué canal y con qué plantilla. Los cambios aplican desde el próximo envío. "+AUDIT,None),
 "Nueva regla de automatización":("Se crea una regla nueva: eliges el evento (apertura, reapertura, cobranza o notas), el momento, los destinatarios, el canal y la plantilla. Queda apagada hasta que la actives. "+AUDIT,None),
 "Guardar parámetros":("Los parámetros se guardan y todas las alertas de ocupación, apertura y el resumen semanal los usan desde el próximo cálculo. "+AUDIT,None),
 "Enviar resumen ahora":("Se envía ahora el resumen semanal a Secretaría, Coordinación y Dirección Comercial, sin esperar al lunes. No cambia el envío programado.",None),
 "Reintentar envío":("Se vuelve a enviar la factura a Dora. Si Dora la recibe, sigue el camino normal: la emite, la autoriza en el SRI y registra su asiento. Queda el intento en el registro. "+AUDIT,None),
 "Corregir y reenviar":("Se corrige el dato que rechazó el SRI (por ejemplo, la cédula del cliente) y la factura se envía de nuevo. Si ya estaba autorizada, se emite una nota de crédito y se refactura. "+AUDIT,None),
 "Guardar ventana de envío":("Se guarda la ventana de corrección y los reintentos. Aplican a las facturas que se emitan desde ahora. "+AUDIT,None),
 "Consultar estado en el SRI":("Se consulta en el SRI, con la clave de acceso, si la factura ya fue registrada. Si existe, se trae su autorización y NO se reenvía; si no existe, se puede reenviar con seguridad. Así se evitan facturas duplicadas. "+AUDIT,None),
 "Emitir en contingencia":("La factura se emite a mano en el portal del SRI y aquí se registra su clave de acceso y la fecha de autorización, para no frenar la venta. Queda marcada como 'Emitida fuera de la plataforma' y Contabilidad la revisa. "+AUDIT,None),
 "Marcar como revisada":("Se registra que alguien revisó esta inconsistencia y qué decidió. Queda en el audit log con tu usuario y fecha. "+AUDIT,None),
 "Enviar recibo":("Se envía el recibo de caja en PDF al estudiante por correo y queda guardado en su ficha. No se imprime.",None),
 "Descargar paquete PDF":("Se descarga el cierre de caja completo (lista de pagos, de ventas y de matrículas, con su versión y el acuse de Contabilidad) para auditoría. Es el respaldo que antes se guardaba impreso.",None),
 "Validar pago":("Contabilidad confirma que la transferencia o el depósito llegó al banco y registra el número oficial del documento, el valor y la fecha. La plataforma los compara sola con lo que registró Secretaría y con la lista de pagos; si algo no coincide, avisa. El pago pasa a 'Validado'. "+AUDIT,None),
 "Generar link de pago":("Se genera el link en Datafast ligado a la factura o matrícula elegida y se envía al cliente. Cuando pague, Datafast avisa y el pago se registra solo en la factura, con su código de autorización y su comprobante, y aparece en la Caja del día. "+AUDIT,None),
 "Reenviar link":("Se reenvía el mismo link al cliente por correo. Sigue ligado a su factura y vence en la fecha original.",None),
 "Generar de nuevo":("Se genera un link nuevo con el mismo valor y la misma factura, porque el anterior venció. El viejo queda anulado. "+AUDIT,None),
 "Ver comprobante":("Se abre el comprobante de la transacción de Datafast (autorización, lote, tarjeta, valor y fecha) guardado en la factura y en el pago. No hay que imprimirlo.",None),
 "Importar historial de Datafast":("Eliges el reporte de transacciones que descargas de Datafast (Excel o CSV). Cada pago aprobado se busca por su código de autorización y se registra en la factura de su link, con su comprobante. Sirve mientras no haya conexión directa. "+AUDIT,None),
 "Descargar comprobante PDF":("Se descarga el comprobante de Datafast (autorización, lote, tarjeta, valor y fecha) en PDF: el mismo que queda guardado en la factura y en el pago. No hace falta imprimirlo.",None),
 "Conciliar con Datafast":("Se compara el pago registrado con el historial de Datafast por código de autorización; si coincide, queda conciliado. "+AUDIT,None),
 "Avisar que llegó un certificado":("Se envía un correo al candidato avisando que su certificado llegó a la sede, con el horario de entrega y qué traer: su cédula o pasaporte. No se imprime nada. "+AUDIT,None),
 "Descargar acta PDF":("Se descarga el acta de entrega en PDF, con los datos del certificado, la identificación del candidato y su firma. Es el comprobante ante un reclamo y el mismo que queda en su expediente.",None),
 "Reenviar acta por correo":("Se reenvía el acta de entrega al correo del candidato. "+AUDIT,None),
 "Matricular sin facturar":("La matrícula se guarda en estado pendiente de facturación (en rojo) con el nombre de quien aprobó el descuento, si lo hubo, y a las 24 horas Secretaría recibe una alerta para facturarla. "+AUDIT,"Rematricula.html"),
 # Conciliación de pagos
 "Importar extracto bancario":("Eliges el archivo del banco (Excel o CSV). Se leen fecha, referencia, ordenante y monto. No cambia nada hasta que revises el resultado de la conciliación.",None),
 "Conciliar ahora":("Se concilian los ingresos del extracto con los pagos 'Por validar': la coincidencia exacta valida el pago y marca la factura como Pagada; las dudosas quedan para revisión. "+AUDIT,None),
 "Confirmar coincidencia":("Confirmas que este ingreso del banco corresponde al pago indicado. El pago queda Validado y la factura Pagada. "+AUDIT,None),
 "Ignorar ingreso":("El ingreso queda marcado como 'No corresponde a una venta' (por ejemplo, un depósito de la empresa). "+AUDIT,None),
})

SIGN_SVG="data:image/svg+xml;utf8,"+urllib.parse.quote('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 240 90"><path d="M14 60 C 30 12, 50 10, 60 54 S 94 86, 114 36 S 152 12, 166 48 S 198 64, 226 28" fill="none" stroke="#16181D" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></svg>')

def qr_svg(seed=7, n=25):
    """QR de ejemplo (no se puede escanear): módulos pseudoaleatorios + tres marcas de esquina."""
    import random
    rnd=random.Random(seed); cells=""
    for yy in range(n):
        for xx in range(n):
            if (xx<8 and yy<8) or (xx>=n-8 and yy<8) or (xx<8 and yy>=n-8): continue
            if rnd.random()<0.48: cells+=f'<rect x="{xx}" y="{yy}" width="1" height="1"/>'
    def finder(x,y): return f'<rect x="{x}" y="{y}" width="7" height="7" fill="#16181D"/><rect x="{x+1}" y="{y+1}" width="5" height="5" fill="#fff"/><rect x="{x+2}" y="{y+2}" width="3" height="3" fill="#16181D"/>'
    return f'<svg viewBox="-1 -1 {n+2} {n+2}" role="img" aria-label="Código QR de ejemplo para firmar desde el celular" shape-rendering="crispEdges"><g fill="#16181D">{cells}</g>{finder(0,0)}{finder(n-7,0)}{finder(0,n-7)}</svg>'

# ---- Capacidad y ocupación proyectada de los cursos por abrir (Cursos y Rematrícula) ----
RETENCION=0.71  # índice de retención del tablero: 14 de 20 que terminaron se rematricularon
MIN_ABRIR=6     # criterio actual: no abren con menos de 6 inscritos
CAPACIDAD=[  # (curso, detalle, sede, aula, capacidad, inscritos, terminan)
 ("B1+ Virtual · módulos 9–10","0001-2026-0801 · Lu-Ju 19:00 · inicia 24 nov","Quito","Zoom 2",15,4,12),
 ("Kids 3 Tarde","0001-2026-0812 · Sa 09:00 · inicia 28 nov","Valle","C-3",10,2,8),
 ("B1 Presencial","por crear · Lu-Mi 14:00","Valle","C-5",12,0,9),
 ("B2 Intensivo · módulos 11–12","0001-2026-0838 · Sa 09:00 · inicia 5 dic","Quito","Q-4",12,9,6),
 ("Kids 2 Mañana","por crear · Lu-Mi 16:00","Ambato","A-2",10,0,7),
 ("Teens A2 Viernes","por crear · Vi 15:00","Ambato","A-1",10,1,3)]
def ocupacion(cap, ins, term):
    esp=round(term*RETENCION); tot=ins+esp; pct=round(tot/cap*100)
    if tot<MIN_ABRIR: est=badge(f"Riesgo: menos de {MIN_ABRIR} · no abre","bad")
    elif pct>100: est=badge("Sobrecupo · abrir 2.º grupo","warn")
    elif pct>=80: est=badge("Buena ocupación","ok")
    else: est=badge("Por llenar · reforzar contacto","warn")
    return esp,tot,pct,est
def occ_cell(cap, ins, esp, pct, tone):
    """Celda de ocupación proyectada: total grande + porcentaje, barra segmentada y tres mini-cifras (inscritos / esperados / libres)."""
    tot=ins+esp; wi=min(ins/cap*100,100); we=max(min(tot/cap*100,100)-wi,0); mn=min(MIN_ABRIR/cap*100,100)
    over=' occ-over' if pct>100 else ''
    return (f'<div class="occ occ-{tone}{over}">'
            f'<div class="occ-top"><span class="occ-n"><b>{tot}</b><span>de {cap} cupos</span></span><span class="occ-pct">{pct}%</span></div>'
            f'<div class="occ-bar" role="img" aria-label="{ins} inscritos y {esp} esperados de {cap} cupos"><i class="occ-in" style="width:{wi:.0f}%"></i><i class="occ-ex" style="width:{we:.0f}%"></i><b class="occ-min" style="left:{mn:.0f}%" title="Mínimo para abrir: {MIN_ABRIR}"></b></div>'
            f'<span class="occ-line">{ins} inscritos · {esp} esperados · {max(cap-tot,0)} libres</span></div>')
def capacidad_tbl(tid="capacidad"):
    rows=[]
    for c,d,sd,aula,cap,ins,term in CAPACIDAD:
        esp,tot,pct,est=ocupacion(cap,ins,term)
        tone="bad" if tot<MIN_ABRIR else ("warn" if pct>100 or pct<80 else "ok")
        rows.append([c2(c,d),sd,c2(aula,f"capacidad {cap}"),occ_cell(cap,ins,esp,pct,tone),est])
    return table(["Curso proyectado","Sede","Aula","Ocupación proyectada","Estado"],rows,sede=1,hide=(1,),wide=0,tid=tid)+kv(("Cómo leerlo","barra oscura = inscritos hoy · clara = rematrícula esperada ("+str(round(RETENCION*100))+"% de quienes terminan) · la marca es el mínimo para abrir ("+str(MIN_ABRIR)+")"))

# ===== Entregas de libros 100% digitales (módulo Inventario) =====
# Matrícula confirmada → entrega pendiente automática → el encargado la abre en la tablet buscando al estudiante → el estudiante firma
# con el dedo o desde su celular (QR) → recibo PDF con firma en la ficha y por correo → se descuenta el stock. Nada se imprime.
def _est_ent(s):
    return {"Lista para entregar":badge("Lista para entregar","navy"),"Sin retirar":badge("Sin retirar","warn"),"Sin stock":badge("Sin stock","bad"),"Entregada":badge("Entregada","ok")}[s]
ENT=[  # (id, matrícula, estudiante, detalle, libro, isbn, nivel, sede, estado, creada)
 ("EN-2026-0431","001-202602794","María Andrade","B1 · módulo 7","Empower B1 Combo A (digital pack)","9781108961516","B1","Quito","Lista para entregar","Hoy 09:15"),
 ("EN-2026-0430","001-202603251","Daniela Ríos","B2 · módulo 11","Four Corners 2ED L4 ESB with DP","9781009293891","B2","Quito","Lista para entregar","Hoy 08:50"),
 ("EN-2026-0428","001-202602846","Pedro Mora","B1+ · módulo 9","Empower B1+ Intermediate Combo B","9781108961523","B1+","Valle","Sin stock","Ayer"),
 ("EN-2026-0427","001-202603220","Mateo Salazar (menor)","A1 · módulo 1","Empower A1 Starter SB with digital pack","9781108961691","A1","Ambato","Sin stock","Ayer"),
 ("EN-2026-0432","001-202602871","Sofía Herrera","B1 · módulo 7","Empower B1 Combo A (digital pack)","9781108961516","B1","Quito","Entregada","Hoy 10:02"),
 ("EN-2026-0425","001-202603217","Camila Sánchez","A2 · módulo 3","Prepare 3 SB with eBook 2E","9781009029780","A2","Ambato","Entregada","Ayer"),
 ("EN-2026-0409","001-202603215","Ana Ruiz (menor)","Kids 2 · módulo 3","Super Minds 2Ed Level 3 WB with Digital Pack","9781108909303","Kids 2","Quito","Sin retirar","12 oct"),
 ("EN-2026-0408","001-202603221","Valeria Cedeño","B2 · módulo 11","Four Corners 2ED L4 ESB with DP","9781009293891","B2","Quito","Sin retirar","11 oct"),
 ("EN-2026-0412","001-202603209","Tomás Villacrés","A2 · módulo 3","Prepare 3 SB with eBook 2E","9781009029780","A2","Quito","Sin retirar","14 oct"),
 ("EN-2026-0414","001-202603212","Isabela Aguirre","A1 · módulo 1","Empower A1 Starter SB with digital pack","9781108961691","A1","Quito","Sin retirar","15 oct")]
def _ent_row(e):
    i,mat,est,det,libro,isbn,niv,sd,estado,cre=e
    acc='<a href="ReciboEntrega.html">Ver recibo</a>' if estado=="Entregada" else ('<a href="NuevoPedido.html">Pedir libro</a>' if estado=="Sin stock" else '<a href="EntregarLibro.html">Entregar</a>')
    return [c2(f'<span class="mono">{i}</span>',mat),c2(f'<a href="Ficha360.html">{est}</a>',det),c2(libro,f"ISBN {isbn} · {niv}"),sd,_est_ent(estado),cre,acc]
_ent_tbl=table(["Entrega","Estudiante","Libro","Sede","Estado","Creada","Acción"],[_ent_row(e) for e in ENT],sede=3,hide=(3,),wide=1,tid="entregas")

_dias={"EN-2026-0409":11,"EN-2026-0408":12,"EN-2026-0412":9,"EN-2026-0414":8}
_sin_retirar=table(["Estudiante","Libro","Matriculado","Sin retirar","Contacto","Acción"],[
  [c2(f'<a href="Ficha360.html">{e[2]}</a>',f"{e[1]} · {e[7]}"),c2(e[4],f"ISBN {e[5]}"),e[9],badge(f"{_dias[e[0]]} días","bad" if _dias[e[0]]>10 else "warn"),
   c2("Representante" if "menor" in e[2] else "Estudiante","correo enviado hace 3 días" if _dias[e[0]]>10 else "sin recordatorio"),btn("Enviar recordatorio de retiro",kind="ghost")]
  for e in ENT if e[8]=="Sin retirar"],wide=0)
def _stock_alert(libro,niv,sd,stock,minimo,porent):
    est=badge("Negativo","bad") if stock<0 else (badge("Sin stock","bad") if stock==0 else (badge("Bajo mínimo","warn") if stock<minimo else badge("OK","ok")))
    ped='<a href="NuevoPedido.html">Pedir '+str(max(minimo+porent-stock,1))+'</a>' if (stock<minimo) else "—"
    return [c2(libro,f"nivel {niv}"),sd,str(stock),str(minimo),str(porent),est,ped]
_alertas=table(["Libro · nivel","Sede","Stock","Mínimo","Por entregar","Estado","Acción"],[
  _stock_alert("Empower A1 Starter SB with digital pack","A1","Quito",2,4,3),_stock_alert("Empower A1 Starter SB with digital pack","A1","Ambato",0,3,1),
  _stock_alert("Empower B1+ Intermediate Combo B","B1+","Valle",-2,3,2),_stock_alert("Super Minds 2Ed Level 3 WB with Digital Pack","Kids 2","Ambato",-1,3,1),
  _stock_alert("Prepare 3 SB with eBook 2E","A2","Valle",2,3,1),_stock_alert("Four Corners 2ED L4 ESB with DP","B2","Quito",6,4,2)],sede=1,hide=(1,),wide=0)

page("EntregasLibros.html","Entregas de libros",shell("Entregas de libros","Entregas de libros",
 kpis([("Listas para entregar",agg("count:Estado=Lista para entregar","entregas"),"en la sede",{"fset":"Estado=Lista para entregar"}),
       ("Sin retirar",agg("count:Estado=Sin retirar","entregas"),"pendiente de retiro · más de 7 días",{"fset":"Estado=Sin retirar"}),
       ("Sin stock",agg("count:Estado=Sin stock","entregas"),"stock negativo · esperando compra",{"fset":"Estado=Sin stock"}),
       ("Entregadas",agg("count:Estado=Entregada","entregas"),"con recibo firmado",{"fset":"Estado=Entregada"}),
       ("Papel impreso","0","recibos y etiquetas")]),
 tabs(["Entregas","Sin retirar","Alertas de stock","Cómo funciona"],"Entregas",panels={
  "Entregas": filters(search("Buscar","Estudiante, matrícula, libro o ISBN",w="280px"),sel("Estado",["Todos","Lista para entregar","Sin retirar","Sin stock","Entregada"],w="190px"),sel("Sede",["Todas","Quito","Valle","Ambato"],w="140px",col=False),sel("Período",PERIODOS,w="170px",col="@Creada"),
      actions=btn("Abrir entrega","EntregarLibro.html",True)+btn("Crear entrega manual")+btn("Exportar Excel"))+_ent_tbl+pager(sv(48,22,14,12)),
  "Sin retirar": card("Matriculados que aún no retiran su libro",
      kv(("Criterio","más de 7 días desde que la entrega quedó lista"),("Recordatorio","automático al 7.º y 14.º día por correo al estudiante o a su representante"))
      +_sin_retirar+row(btn("Enviar recordatorio a todos",None,True),btn("Exportar Excel")),extra=badge("Reporte","navy")),
  "Alertas de stock": card("Stock bajo por nivel y sede",
      _alertas+kv(("Cómo se calcula","stock de la sede menos entregas por hacer; alerta si queda bajo el mínimo del nivel"),("Aviso","correo de las 07:00 a Secretaría y Administración de sucursal, y campanita en Notificaciones"))
      +row(btn("Editar umbrales de stock"),btn("Nuevo pedido a proveedor","NuevoPedido.html",kind="ghost")),extra=badge("Alertas","warn")),
  "Cómo funciona": two(card("El flujo, sin imprimir nada",flow([
      ("Se confirma la matrícula","se crea sola la entrega con el libro del nivel (solo el primer nivel; el asesor puede cambiar físico por licencia digital)","Automático","done"),
      ("El encargado abre la entrega","desde la tablet de la sede, buscando al estudiante por nombre, cédula o matrícula, o desde la lista de pendientes","Tablet","now"),
      ("El estudiante firma","con el dedo en la pantalla, o desde su celular escaneando un QR. Si es menor de 18, firma el representante",""," "),
      ("Se genera el recibo en PDF","estudiante, libro, fecha, hora, quién entregó y la firma; queda en la ficha y sale por correo",""," "),
      ("Se descuenta el stock","en el mismo momento de confirmar, en la sede donde se entregó",""," ")])),
    card("Qué reemplaza y qué queda fuera",kv(("Reemplaza","recibo impreso en la impresora de facturas, cinta, firma a mano y etiquetas por libro"),("Reportes","matriculados sin retiro y stock bajo por nivel y sede (pestañas de esta pantalla)"),("Correo","incluido: el recibo sale por el correo transaccional de la plataforma"),("WhatsApp",badge("Propuesta · fuera del alcance del contrato actual")+'<small> · requiere la API oficial de Meta y tiene costo por mensaje</small>'),("Búsqueda","por nombre, cédula o matrícula del estudiante; los libros no tienen código de barras"))))}),
 subtitle="Entrega digital del libro de cada matrícula: firma en pantalla, recibo en PDF y stock al instante",
 actions=btn("Abrir entrega","EntregarLibro.html",True)),"Entregas de libros")


_msg_wa='<div class="msg-prev"><small>Vista previa del mensaje</small><p>Hola María, gracias por retirar tu libro en Cambridge Quito. Aquí está tu recibo de entrega.</p><span class="msg-file">recibo-EN-2026-0431.pdf</span></div>'
_canal_correo=form([("Correo del estudiante","maria.andrade@ejemplo.com","email",None,True,"Recibe el recibo en PDF como adjunto")],cols=1)
_canal_wa=form([("Celular con WhatsApp","099 000 0001","tel",None,True,"Recibe el recibo en PDF por WhatsApp")],cols=1)+_msg_wa+kv(("Estado",badge("Propuesta · fuera del alcance del contrato actual")+'<small> · requiere la API oficial de Meta y tiene costo por mensaje</small>'))
_canal_ambos=form([("Correo del estudiante","maria.andrade@ejemplo.com","email",None,True),("Celular con WhatsApp","099 000 0001","tel",None,True)],cols=2)+_msg_wa
# ---- Pantalla de entrega (pensada para la tablet) ----
_firma_tab=('<div class="sigpad" data-sigpad><canvas aria-label="Zona de firma: firma aquí con el dedo o el lápiz"></canvas><span class="sig-hint">Firma aquí con el dedo o el lápiz</span></div>'
  '<div class="sig-bar"><button type="button" class="btn btn-ghost" data-sig-clear>Borrar y firmar de nuevo</button><span class="sig-status" data-sig-status role="status">Sin firma todavía</span></div>')
_firma_qr=('<div class="qrbox">'+qr_svg(11)+'<div class="qr-side"><b>Escanea con tu celular</b><p>Se abre una página con tu nombre y el libro que recibes. Firma ahí con el dedo y confirma.</p>'
  '<span class="sig-status" data-qr-status role="status">Esperando la firma…</span>'
  '<button type="button" class="btn" data-qr-sim>Simular firma recibida en el celular</button></div></div>'
  +kv(("Enlace","de un solo uso · vence en 10 minutos"),("Qué ve el estudiante","solo su nombre, el libro y la zona de firma"),("QR","de ejemplo en el prototipo"))
  )
page("EntregarLibro.html","Entregar libro",shell("Entregar libro","Entregas de libros",
 '<div class="deliver"><div class="deliver-main">'
 +card("1 · Identifica la entrega",
   '<div class="scan"><label class="sr" for="scan-in">Buscar entrega</label><input id="scan-in" class="ctl" data-scan-input placeholder="Busca por nombre, cédula o matrícula del estudiante…" autocomplete="off"><button type="button" class="btn btn-primary" data-scan>Buscar entrega</button></div>'
   +facts([("Entrega",'<span class="mono">EN-2026-0431</span> '+badge("Lista para entregar","navy")),("Estudiante",'<a href="Ficha360.html">María Andrade</a>'),("Matrícula",'<span class="mono">001-202602794</span>'),("Curso",'<span class="mono">0001-2026-0767</span> · B1 virtual'),
           ("Libro","Empower B1 Combo A (digital pack)"),("ISBN",'<span class="mono">9781108961516</span>'),("Sede","Quito"),("Stock de la sede","4 → 3 al confirmar"),("Creada","hoy 09:15, al confirmar la matrícula")]))
 +card("2 · Revisa el libro",'<div class="checks">'
   '<label class="check"><input type="checkbox" data-check><span><b>El libro coincide con la entrega</b><small>Mismo título que el de la entrega</small></span></label>'
   '<label class="check"><input type="checkbox" data-check><span><b>Está completo y en buen estado</b><small>Si es digital pack, el código de activación viene dentro y queda asignado al estudiante</small></span></label>'
   '<label class="check"><input type="checkbox" data-check><span><b>Los datos del estudiante son correctos</b><small>Nombre, correo para el recibo y, si es menor de 18 años, el representante que firma</small></span></label></div>')
 +card("3 · Firma de recepción",
   '<div data-signer-wrap>'+form([("¿Quién firma?","Estudiante · mayor de edad","select",["Estudiante · mayor de edad","Representante · estudiante menor de 18 años"],True,"Si el estudiante es menor de 18 años firma su representante")],cols=1)+'</div>'
   +seg(["En esta tablet","Desde el celular (QR)"],[_firma_tab,_firma_qr],label="Cómo firma"))
 +card("4 · Envío del recibo",'<div data-canal-wrap>'+seg(["Correo","WhatsApp","Correo y WhatsApp"],[_canal_correo,_canal_wa,_canal_ambos],label="Enviar recibo por")+'</div>'+kv(("Siempre","el recibo queda guardado en la ficha del estudiante, se elija el canal que se elija")))
 +'</div><aside class="deliver-aside">'
 +card("Al confirmar",flow([("Se guarda la firma","con fecha, hora y quién entregó"),("Se genera el recibo en PDF","queda en la ficha del estudiante, en Archivos y certificados"),("Se envía el recibo","<span data-canal-resumen>por correo · maria.andrade@ejemplo.com</span>"),("Se descuenta el stock","Quito · 1 libro"),("La entrega pasa a Entregada","y el checklist de bienvenida se marca solo")],horizontal=False))
 +card("Quién entrega",kv(("Entrega","Secretaría Quito"),("Fecha y hora","23 oct 2026 · se toma al confirmar"),("Papel","ninguno: sin recibo impreso ni etiquetas")))
 +'</aside></div><script src="assets/entregas.js"></script>',
 foot('<button type="button" class="btn btn-primary" data-sig-confirm data-next="ReciboEntrega.html">Confirmar entrega y generar recibo</button>',btn("Volver a entregas","EntregasLibros.html",kind="ghost")),
 subtitle="Identifica el libro, revísalo y recoge la firma del estudiante"),"Entregar libro")

# ---- Recibo digital ----
page("ReciboEntrega.html","Recibo de entrega",shell("Recibo de entrega EN-2026-0431","Entregas de libros",
 two('<article class="receipt" aria-label="Recibo de entrega de libro">'
   '<header class="receipt-head"><img src="assets/logo.webp" alt="Cambridge School of Languages"><div class="rc-num"><span class="mono">EN-2026-0431</span><small>Recibo de entrega de material</small></div></header>'
   '<h2>Recibo de entrega de libro</h2>'
   '<dl><dt>Estudiante</dt><dd>María Andrade · CED 1712345678</dd><dt>Matrícula</dt><dd class="mono">001-202602794</dd><dt>Curso</dt><dd>English for Adults B1 Virtual · 0001-2026-0767</dd>'
   '<dt>Libro</dt><dd>Empower B1 Combo A (digital pack)</dd><dt>ISBN</dt><dd class="mono">9781108961516</dd><dt>Fecha y hora</dt><dd>23 de octubre de 2026 · 10:42</dd>'
   '<dt>Sede</dt><dd>Quito</dd><dt>Entregó</dt><dd>Secretaría Quito</dd><dt>Recibió</dt><dd data-sig-por>Estudiante · mayor de edad</dd></dl>'
   '<div class="receipt-sign"><div><div class="sig-line"><img data-sig-img src="'+SIGN_SVG+'" alt="Firma de quien recibe"></div><span>Firma de quien recibe</span><small data-sig-via>Firmado en la tablet de la sede</small></div><div><div class="sig-line"><b>Secretaría Quito</b></div><span>Quien entregó · usuario con sesión iniciada</span></div></div>'
   '<footer class="receipt-foot"><span>Código de verificación <span class="mono">EN0431-7K2Q</span> · verificable en la plataforma</span><span>Documento digital · no requiere impresión</span></footer></article>',
   card("Qué pasó al confirmar",flow([("Firma capturada","en la tablet · 23 oct 10:42","Hecho","done"),("PDF generado y guardado","en la ficha de María Andrade · <a href=\"Ficha360.html\">Archivos y certificados</a>","Hecho","done"),('<span data-canal-titulo>Enviado por correo</span>','<span data-canal-detalle>maria.andrade@ejemplo.com · 10:42</span>',"Hecho","done"),
      ("Stock descontado","Quito · Empower B1 Combo A: 4 → 3","Hecho","done"),("Checklist de bienvenida","libro entregado marcado en la matrícula","Hecho","done"),("Audit log","entrega, firma y envío con tu usuario, fecha y sede","Hecho","done")],horizontal=False)
      +kv(("WhatsApp",badge("Propuesta · fuera del alcance del contrato actual")+'<small> · requiere la API oficial de Meta y tiene costo por mensaje</small>'))
      +row(btn("Descargar recibo PDF",None,True),btn("Reenviar recibo por correo"),btn("Ver ficha del estudiante","Ficha360.html",kind="ghost")),
      extra=badge("Enviado","ok")),ratio="7fr 5fr")
 +'<script src="assets/entregas.js"></script>',
 foot(btn("Siguiente entrega","EntregasLibros.html",True),btn("Volver a entregas","EntregasLibros.html",kind="ghost")),
 subtitle="El recibo con firma queda guardado en la ficha y se envía por correo; no se imprime"),"Recibo de entrega")

# ===== Rematrícula guiada por las notas + matrícula y factura en una sola pantalla =====
# Antes: buscar por apellido, copiar el código del curso, matricular, salir a Facturación, abrir la matrícula y generar ítems.
# Ahora: el cierre de notas dispara la alerta y deja la matrícula propuesta; Secretaría factura sin salir de la pantalla.
def _est_re(s):
    return {"Esperando notas":badge("Esperando notas","bad"),"Alerta enviada":badge("Alerta enviada","navy"),"Sin factura":badge("Sin factura","bad"),
            "Por conciliar":badge("Por conciliar","warn"),"Confirmada":badge("Confirmada","ok"),"Con deuda":badge("Con deuda","bad")}[s]
RE=[  # (estudiante, sede, curso que terminó, detalle, notas, siguiente, detalle siguiente, estado, acción)
 ("Valentina Cruz","Quito","A1 Sábados","0001-2026-0430 · terminó hace 5 días","sin notas","A2 Presencial","0001-2026-0620 · inicia 14 nov · cupo 9/12","Esperando notas","calif"),
 ("Joaquín Mena","Quito","A1 Sábados","0001-2026-0430 · terminó hace 5 días","sin notas","A2 Presencial","0001-2026-0620 · inicia 14 nov · cupo 9/12","Esperando notas","calif"),
 ("Camila Sánchez","Ambato","Teens A2","0001-2025-0330 · cerrado 12 oct","nota 8.1 · 92%","Teens B1","0001-2026-0772 · inicia 2 nov · cupo 6/12","Alerta enviada","mat"),
 ("Martín Ortega","Valle","Adults A2","0001-2026-0620 · cerrado 10 oct","nota 7.4 · 88%","Adults B1","0001-2026-0801 · inicia 24 nov · cupo 13/15","Alerta enviada","mat"),
 ("Sofía Herrera","Quito","Adults B1","0001-2026-0599 · cerrado 8 oct","nota 9.0 · 96%","Adults B1+","0001-2026-0801 · inicia 24 nov · cupo 13/15","Sin factura","fact"),
 ("Daniela Ríos","Quito","Adults B1+","0001-2026-0538 · cerrado 6 oct","nota 8.6 · 94%","Adults B2","0001-2026-0838 · inicia 5 dic · cupo 13/12","Por conciliar","ver"),
 ("Luis Torres","Quito","Adults B1","0001-2026-0599 · cerrado 8 oct","nota 7.8 · 90%","Adults B1+","0001-2026-0801 · inicia 24 nov · cupo 13/15","Confirmada","ver"),
 ("Pedro Mora","Valle","Adults B1","0001-2026-0620 · cerrado 10 oct","nota 7.6 · 85%","Adults B1+","0001-2026-0801 · inicia 24 nov · cupo 13/15","Con deuda","deuda"),
 ("Gabriela Núñez","Quito","Adults A2","0001-2026-0620 · cerrado 10 oct","nota 8.0 · 91%","Adults B1","0001-2026-0772 · inicia 2 nov · cupo 6/12","Alerta enviada","mat")]
_ACC={"calif":'<a href="CalificarCurso.html">Calificar curso</a>',"mat":'<a href="RematriculaFactura.html">Matricular y facturar</a>',"fact":'<a href="RematriculaFactura.html">Facturar</a>',
      "ver":'<a href="Ficha360.html">Ver ficha</a>',"deuda":'<a href="Facturas.html">Ver cartera</a>'}
_re_tbl=table(["Estudiante","Sede","Curso que terminó → siguiente","Notas","Estado","Acción"],
  [[c2(f'<a href="Ficha360.html">{r[0]}</a>',r[1]),r[1],c2(f"{r[2]} → {r[5]}",f"{r[3].split(' · ',1)[-1]} · {r[6]}"),r[4],_est_re(r[7]),_ACC[r[8]]] for r in RE],sede=1,hide=(1,),wide=2,tid="remat")

def _mail(asunto,para,cuerpo,cta,href,nota=""):
    return (f'<article class="mail" aria-label="Vista previa del correo"><dl class="mail-head"><div><dt>De</dt><dd>Cambridge School of Languages</dd></div><div><dt>Para</dt><dd>{para}</dd></div><div><dt>Asunto</dt><dd><b>{asunto}</b></dd></div></dl>'
            f'<div class="mail-body">{cuerpo}<a class="btn btn-primary" href="{href}">{cta}</a>{f"<small>{nota}</small>" if nota else ""}</div></article>')
_mail_ok=_mail("Aprobaste el módulo 7 · tu módulo 8 empieza el 3 de noviembre","maria.andrade@ejemplo.com",
  '<p>Hola María,</p><p>Tu profesor cerró las notas de <b>English for Adults B1</b>. Tu nota final fue <b>8.4</b> y aprobaste.</p>'
  '<p>Tu siguiente módulo: <b>Módulo 8 · B1</b> · Lu-Ma-Mi-Ju 19:00–21:00 · inicia el 3 de noviembre con P. Gómez.</p><p>Te reservamos el cupo hasta el <b>26 de octubre a las 10:00</b>. Valor pendiente: <b>$250.00</b>.</p>',
  "Confirmar mi matrícula y pagar","PortalEstudiante.html","El enlace es personal. Si ya pagaste varios módulos, tu cupo está asegurado y solo debes confirmar.")
_mail_rec=_mail("Tu nota del módulo 7 · siguientes pasos","sofia.herrera@ejemplo.com",
  '<p>Hola Sofía,</p><p>Tu nota final fue <b>6.8</b>. Antes de pasar al módulo 8 necesitas <b>tutorías y el examen de recuperación</b>.</p><p>Coordinación Académica te contactará en las próximas 48 horas para agendarlas.</p>',
  "Agendar mi tutoría","PortalEstudiante.html","No se te matricula en el siguiente módulo hasta decidirlo con Coordinación.")
_mail_deuda=_mail("Tienes un saldo pendiente · regularízalo para ver tu nota","pedro.mora@ejemplo.com",
  '<p>Hola Pedro,</p><p>Tus notas del módulo 7 ya están listas. Tienes un saldo vencido de <b>$500.00</b>; al regularizarlo te enviaremos tu nota y la matrícula de tu siguiente módulo.</p>',
  "Ver mi estado de cuenta","PortalEstudiante.html","Si ya pagaste, responde este correo con tu comprobante.")
_AV=[("23 oct 09:10","María Andrade","Adults B1 · módulo 7","Aprobado · matrícula propuesta","Correo","Confirmó"),("23 oct 09:10","Martín Ortega","Adults A2 · módulo 4","Aprobado · matrícula propuesta","Correo","Abierto"),
     ("23 oct 09:10","Camila Sánchez","Teens A2 · módulo 6","Aprobado · matrícula propuesta","Correo","Enviado"),("23 oct 09:10","Gabriela Núñez","Adults A2 · módulo 4","Aprobado · matrícula propuesta","Correo","Sin abrir"),
     ("23 oct 09:10","Sofía Herrera","Adults B1 · módulo 7","Recuperación · tutorías","Correo","Abierto"),("23 oct 09:10","Luis Torres","Adults B1 · módulo 7","Aprobado · matrícula propuesta","Correo","Rebotó")]
_bad_av={"Confirmó":badge("Confirmó","ok"),"Abierto":badge("Abierto","navy"),"Enviado":badge("Enviado","neutral"),"Sin abrir":badge("Sin abrir","warn"),"Rebotó":badge("Rebotó","bad")}
_avisos=(kpis([("Avisos enviados",agg("count","avisos"),"hoy, al cerrar las notas"),("Confirmaron",agg("count:Estado=Confirmó","avisos"),"ya matriculados",{"fset":"Estado=Confirmó"}),("Abiertos",agg("count:Estado=Abierto","avisos"),"sin confirmar todavía",{"fset":"Estado=Abierto"}),
    ("Sin abrir",agg("count:Estado=Sin abrir","avisos"),"se reenvía a las 48 h",{"fset":"Estado=Sin abrir"}),("Rebotaron",agg("count:Estado=Rebotó","avisos"),"correo inválido: lo corrige Secretaría",{"fset":"Estado=Rebotó"})])
  +card("Correo que recibe el estudiante",seg(["Aprobado","Recuperación","Con deuda"],[_mail_ok,_mail_rec,_mail_deuda],label="Tipo de aviso")
         +kv(("Cuándo sale","al cerrar las notas del módulo, sin que nadie lo envíe"),("Si no responde","se reenvía a las 48 h; a las 72 h se libera el cupo y se avisa a Secretaría")))
  +card("Registro de envíos",table(["Hora","Estudiante","Curso","Aviso","Canal","Estado"],[[h,c2(e,""),c,a,ca,_bad_av[es]] for h,e,c,a,ca,es in _AV],hide=(0,),wide=1,tid="avisos")
         +kv(("Canal","correo; el aviso por WhatsApp es una propuesta aparte"),("Disparador",badge("Depende de que las notas se registren en la plataforma")+'<small> · si siguen en GradeKeeper hace falta una integración que no está en el contrato</small>'))))
_BOLSA=[("Gabriela Núñez","Quito","Módulo 5 · A2+","000021074","18 sep"),("Luis Torres","Quito","Módulo 5 · A2+","000021081","26 sep"),("Andrés Pazmiño","Quito","Módulo 5 · A2+","000021069","12 sep"),
        ("Martín Ortega","Valle","Módulo 6 · A2+","000021098","14 oct"),("Isabela Aguirre","Quito","Módulo 6 · A2+","000021086","1 oct"),
        ("María Andrade","Quito","Módulo 9 · B1+","000021090","28 ago"),("Daniela Ríos","Quito","Módulo 9 · B1+","000021077","20 sep"),("Sofía Herrera","Quito","Módulo 9 · B1+","000021083","28 sep"),("Pedro Mora","Valle","Módulo 9 · B1+","000021080","25 sep")]
_bolsa_grupos=table(["Curso que falta crear","Estudiantes que ya pagaron","Fecha sugerida","Estado","Acción"],[
   [c2("Adults A2+ · módulo 5","Quito · virtual"),"3",c2("lun 15 feb 2027","después de Carnaval (8 y 9 feb)"),badge("Faltan 3 para el mínimo (6)","warn"),'<a href="NuevoCurso.html">Crear curso</a>'],
   [c2("Adults A2+ · módulo 6","Valle y Quito · virtual"),"2",c2("lun 15 feb 2027","después de Carnaval (8 y 9 feb)"),badge("Faltan 4 para el mínimo (6)","bad"),'<a href="NuevoCurso.html">Crear curso</a>'],
   [c2("Adults B1+ · módulo 9","Quito · presencial"),"4",c2("lun 1 feb 2027","salta Carnaval en el cálculo"),badge("Faltan 2 para el mínimo (6)","warn"),'<a href="NuevoCurso.html">Crear curso</a>']],wide=0)
_bolsa_est=table(["Estudiante","Sede","Módulo pagado","Factura","Pagado el","Estado","Acción"],[[c2(f'<a href="Ficha360.html">{e}</a>',sd),sd,m,f'<a href="DetalleFactura.html">{f}</a>',p,badge("Pagado · sin curso","warn"),'<a href="NuevoCurso.html">Crear curso</a>'] for e,sd,m,f,p in _BOLSA],hide=(1,),wide=0,tid="bolsa")
_bolsa_tab=(kpis([("Módulos pagados sin curso",agg("count","bolsa"),"en la bolsa de módulos"),("Estudiantes",agg("distinct:Estudiante","bolsa"),"con al menos un módulo pagado"),("Cursos por crear","3","con la demanda de estos módulos")])
  +card("Cursos que faltan por crear",_bolsa_grupos+kv(("Para qué sirve","Secretaría ve de un vistazo qué cursos de febrero hay que crear y cuántos estudiantes ya los pagaron"),("Al crear el curso","los que pagaron se matriculan solos con su módulo, sin una factura nueva"))
        +row(btn("Matricular a los que ya pagaron",None,True),btn("Nuevo curso","NuevoCurso.html",kind="ghost")),extra=badge("Módulos pagados por adelantado","navy"))
  +card("Quién pagó qué módulo",filters(search("Buscar","Estudiante o factura",w="260px"),sel("Módulo pagado",["Todos","Módulo 5 · A2+","Módulo 6 · A2+","Módulo 9 · B1+"],w="190px",col="Módulo pagado"),sel("Sede",["Todas","Quito","Valle"],w="130px",col=False))
        +_bolsa_est+kv(("Sin factura suelta","cada módulo pagado queda ligado a su factura y a la bolsa; ya no hay que buscar el producto del módulo ni agregarlo a una factura aparte"))))
page("Rematricula.html","Rematrícula",shell("Rematrícula","Rematrícula",
 kpis([("Terminaron el módulo",agg("count","remat"),"según filtros y sede"),("Esperando notas",agg("count:Estado=Esperando notas","remat"),"bloquean la rematrícula",{"fset":"Estado=Esperando notas"}),
       ("Alerta enviada",agg("count:Estado=Alerta enviada","remat"),"listos para matricular",{"fset":"Estado=Alerta enviada"}),
       ("Sin factura",agg("count:Estado=Sin factura","remat"),"matriculados en rojo",{"fset":"Estado=Sin factura"}),
       ("Por conciliar",agg("count:Estado=Por conciliar","remat"),"pago reportado, sin validar",{"fset":"Estado=Por conciliar"}),
       ("Confirmadas",agg("count:Estado=Confirmada","remat"),"cupo asegurado",{"fset":"Estado=Confirmada"})]),
 tabs(["Estudiantes","Avisos automáticos","Bolsa de módulos","Capacidad del siguiente curso","Reglas"],"Estudiantes",counts={"Bolsa de módulos":9},panels={
  "Avisos automáticos": _avisos,
  "Bolsa de módulos": _bolsa_tab,
  "Estudiantes": card("Del cierre de notas a la matrícula",flow([
      ("El profesor cierra las notas del módulo","nota ≥ 7 y asistencia ≥ 75%","Automático","done"),
      ("La plataforma avisa al estudiante","correo: 'Tu nota es … tu siguiente nivel empieza el …' con enlace para confirmar y pagar","Automático","done"),
      ("Queda propuesta la matrícula en el siguiente curso","cupo reservado 72 horas; si el curso no existe, se avisa a Coordinación para crearlo","Automático","now"),
      ("Secretaría matricula y factura en una pantalla","sin salir de la matrícula; el módulo pagado por adelantado queda ligado a la bolsa",""," "),
      ("El pago se concilia con el banco","la transferencia se valida sola cuando aparece en el extracto",""," ")],horizontal=False)
    +filters(search("Buscar","Estudiante o curso",w="260px"),sel("Estado",["Todos","Esperando notas","Alerta enviada","Sin factura","Por conciliar","Confirmada","Con deuda"],w="190px"),sel("Sede",["Todas","Quito","Valle","Ambato"],w="140px",col=False),
      actions=btn("Rematricular seleccionados",None,True)+btn("Enviar alerta de rematrícula")+btn("Exportar Excel"))
    +_re_tbl+pager(sv(31,16,9,6)),extra=badge("Prototipo","navy")),
  "Capacidad del siguiente curso": card("Ocupación proyectada de los cursos por abrir",capacidad_tbl("capacidad_remat")
    +kv(("Cómo se proyecta","inscritos hoy + estudiantes que terminan × índice de retención ("+str(round(RETENCION*100))+"%) sobre la capacidad del aula"),("Mínimo para abrir","6 inscritos"),("Capacidad","la del aula, no más de 12 por defecto; en virtual compartido suma todas las sedes"))
    +row(btn("Nuevo curso","NuevoCurso.html",kind="ghost")),extra=badge("Se actualiza solo","ok")),
  "Reglas": card("Reglas de la rematrícula",form([
      ("Cuándo se dispara","El profesor cierra las notas del módulo","select",["El profesor cierra las notas del módulo","El estudiante llega al 100% de avance en el Muro (Moodle)"],True,"La segunda opción requiere la integración con el Muro; hoy se usa el cierre de notas de la plataforma"),
      ("Condiciones para rematricular","Nota ≥ 7 y asistencia ≥ 75%","select",["Nota ≥ 7 y asistencia ≥ 75%","Solo nota ≥ 7"],True),
      ("Si tiene cuota vencida","Bloquear y avisar a Secretaría","select",["Bloquear y avisar a Secretaría","Avisar a Secretaría pero continuar"],True),
      ("Qué hace el sistema","Sugerir: Secretaría confirma con un clic","select",["Sugerir: Secretaría confirma con un clic","Matricular y facturar sola (requiere aprobación de Gerencia)"],True,"Matricular sola solo conviene cuando el Muro confirme el avance y haya cupo"),
      ("Reserva de cupo","72 horas","select",["48 horas","72 horas","7 días"],True),
      ("Aviso al estudiante","Correo con enlace para confirmar y pagar","select",["Correo con enlace para confirmar y pagar","Correo y WhatsApp"],True,"WhatsApp es una propuesta aparte: requiere la API oficial de Meta y tiene costo por mensaje")],cols=2)
    +row(btn("Guardar reglas de rematrícula",None,True)))}),
 subtitle="Las notas cerradas disparan el aviso y dejan lista la matrícula en el siguiente curso",
 actions=btn("Rematricular seleccionados",None,True)),"Rematrícula")

# ---- Matrícula y factura en una sola pantalla (rematrícula de un estudiante) ----
_rm_ledger=ledger_calc([("Valor del curso","course fee · módulos 7 y 8 · 2 × $250 · servicio educativo",500,True),("Inscripción","tuition fee · estudiante antiguo, exonerado",0,False),("Libros y materiales","producto · sin material: ya lo tiene del primer nivel",0,False)],10,"lgr")
_curso_abierto=(
 form([("Curso","Teens B1 · 0001-2026-0772 · Virtual · Lu-Ma-Mi-Ju 17:00–19:00 · inicia 2/11/2026 · cupo 6/12","select",["Teens B1 · 0001-2026-0772 · Virtual · Lu-Ma-Mi-Ju 17:00–19:00 · inicia 2/11/2026 · cupo 6/12","Teens B1 · 0001-2026-0791 · Presencial Ambato · Vi 15:00–19:00 · inicia 20/11/2026 · cupo 3/10"],True,"Solo aparecen cursos del módulo, con cupo y sin choque de horario")],cols=1)
 +facts([("Programa","English for Teens · Virtual · Grupal"),("Módulo",'Módulo 7 · B1'),("Docente",'<a href="FichaProfesor.html">P. Gómez</a> · contrato activo'),("Aula","Teams 1 (virtual)"),
         ("Plataforma LMS","Cambridge One · CSL-TB1-0772"),("Días y horario","Lu-Ma-Mi-Ju 17:00–19:00"),("Inicio","2 nov 2026 · primera clase el 4 (feriados 2 y 3)"),("Fin","3 dic 2026 · calculada, salta feriados"),
         ("Horas totales","36 h · 18 sesiones de 2 h"),("Cupo","6 de 12 · "+badge("Con cupo","ok")),("Valor del módulo","$250 · virtual"),("Progreso del curso",progress(0,"Aún no inicia")) ])
 +row(btn("Ver curso completo","DetalleCurso.html",kind="ghost")))
_curso_crear=(
 kv(("Qué pasa","el módulo 7 todavía no tiene un curso abierto: lo creas aquí sin salir de la matrícula y vuelves con el curso ya elegido"))
 +form([("Programa","English for Teens","select",["English for Teens","English for Adults","English for Kids","Business English"],True),("Modalidad","Virtual","select",["Virtual","Presencial"],True),("Módulo","7 · B1","select",["6 · A2+","7 · B1","8 · B1"],True),
        ("Docente","P. Gómez · contrato activo · 14 de 20 h","select",["P. Gómez · contrato activo · 14 de 20 h","L. Vega · contrato activo · 18 de 20 h","D. Paredes · tarifa en aprobación"],True,"Solo docentes con contrato activo y libres en ese horario"),
        ("Aula o enlace virtual","Teams 1 (virtual)","select",["Teams 1 (virtual)","Zoom 1 (virtual)","Zoom 2 (virtual)"],True,"Capacidad SETEC · el cupo no puede superarla"),("Código en el LMS","CSL-TB1-0790","text",None,False,"El código del curso en Cambridge One / Moodle; hoy se copia a mano"),
        ("Cupo máximo","12","number",None,True,"≤ capacidad del aula")],cols=2)
 +'<h4 class="section-title">Calendario del curso</h4>'+calendario_curso()
 +row(btn("Crear curso y continuar",None,True),btn("Abrir el formulario completo","NuevoCurso.html",kind="ghost")))

page("RematriculaFactura.html","Matrícula y factura",shell("Matrícula y factura","Rematrícula",
 two('<div class="deliver-main">'+
  card("1 · Estudiante",
   facts([("Estudiante",'<a href="Ficha360.html">Camila Sánchez</a>'),("Curso que terminó",'<a href="DetalleCurso.html">Teens A2 · 0001-2025-0330</a>'),("Notas","8.1 · asistencia 92% · aprobó"),("Cuotas","al día · sin deuda vencida")])
   +form([("Módulos que paga ahora","2 · módulo 7 y módulo 8 (por adelantado)","select",["1 · solo el módulo 7","2 · módulo 7 y módulo 8 (por adelantado)","4 · nivel completo con descuento"],True,"El módulo 8 aún no tiene curso propio: queda en la bolsa y la factura queda ligada a él, no suelta")],cols=2))
  +card("2 · Curso nuevo",
   seg(["Curso abierto","El módulo aún no tiene curso"],[_curso_abierto,_curso_crear],label="Curso del siguiente módulo"),
   extra=badge("Propuesto por el cierre de notas","navy"))
  +card("3 · Factura que se genera con la matrícula",
   '<div class="linked"><div><b>Ítems generados desde la matrícula <a class="mono" href="DetalleMatricula.html">001-202603262</a></b><span>La factura queda vinculada a la matrícula. Servicios educativos y productos van en secciones separadas.</span></div>'+btn("Volver a generar ítems",kind="ghost")+'</div>'
   +'<h4 class="section-title">Servicios educativos</h4>'
   +table(["Ítem","Código","Origen","Valor"],[[c2("Módulo 7 · B1","course fee · virtual · matrícula 001-202603262"),'<span class="mono">SRV-MOD-07</span>',"Matrícula","$250.00"],[c2("Módulo 8 · B1","pagado por adelantado"),'<span class="mono">SRV-MOD-08</span>',"Bolsa de módulos","$250.00"],[c2("Inscripción","tuition fee · estudiante antiguo, exonerado"),'<span class="mono">SRV-INS</span>',"Matrícula","$0.00"]],wide=0)
   +kv(("Subtotal servicios educativos","$500.00"),("Módulos facturados","2 · se pueden contar en reportes"))
   +'<h4 class="section-title">Productos</h4>'
   +table(["Ítem","Código","Origen","Valor"],[[c2("Empower B1 Combo A","ya lo tiene del primer nivel · no se cobra ni descuenta stock"),'<span class="mono">1141</span>',"Material del nivel","$0.00"]],wide=0)
   +row(btn("Agregar producto",kind="ghost"))+kv(("Subtotal productos","$0.00"))
   +'<h4 class="section-title">Valores y descuento</h4>'
   +_rm_ledger+disc_field("lgr",10)+aprob_descuento("lgr")+politica_descuentos()
   +kv(("Módulo de pago","queda guardado en la factura: ya no hay que buscar la factura suelta del módulo siguiente")))
  +card("4 · Pago y comprobante",pagos_bloque("450.00")
   +kv(("Conciliación","al guardar, la plataforma busca el ingreso en el extracto del banco; si coincide, el pago queda Validado sin que nadie lo digite")))
  +'</div>',
  card("Resumen",kv(("Estudiante","Camila Sánchez"),("Matrícula","001-202603262 · módulo 7"),("Bolsa","módulo 8 · pagado, sin curso"),("Total",'<span data-total-for="lgr">$450</span>'),("Estado al guardar",badge("Matriculada · facturada · pago por conciliar","warn")))
   +flow([("Se crea la matrícula","001-202603262 y cupo en 0001-2026-0772"),("Se emite la factura","servicios y productos por separado, firmada y enviada al SRI"),("Se registra el pago","con su comprobante adjunto"),("Se avisa al estudiante","correo con el comprobante y el enlace de clase"),("Si hay libro, se crea la entrega","pendiente de firma en la tablet")],horizontal=False)),
  ratio="7fr 5fr"),
 foot(btn("Matricular y facturar",None,True),btn("Matricular sin facturar",kind="ghost"),btn("Volver a rematrícula","Rematricula.html",kind="ghost")),
 subtitle="Matricula, factura y registra el pago sin salir de esta pantalla"),"Matrícula y factura")

# ===== Facturación · Cobros · Conciliación bancaria (pagos por transferencia que se sincronizan) =====
_CON=[  # (fecha, ref banco, ordenante, banco, monto, pago en plataforma, resultado, acción)
 ("23 oct","884512","Camila Sánchez","Pichincha","$450.00","PG-1094 · Camila Sánchez","Coincide exacto","—"),
 ("23 oct","884377","Andrea Villacís","Pichincha","$545.00","PG-1093 · Andrea Villacís","Coincide exacto","—"),
 ("22 oct","IB-90312","Mateo Salazar (representante)","Interbancaria","$420.00","PG-1092 · Mateo Salazar","Coincide por monto y fecha","confirmar"),
 ("22 oct","55120","Pedro Mora","Pichincha","$250.00","PG-1091 · Pedro Mora","Coincide exacto","—"),
 ("21 oct","IB-77410","Constructora Alba S.A.","Interbancaria","$1,200.00","—","Sin pago registrado","registrar"),
 ("21 oct","77812","Martín Ortega","Pichincha","$400.00","PG-1088 · Martín Ortega ($440)","Monto distinto","confirmar")]
def _res_con(r):
    return {"Coincide exacto":badge("Conciliado solo","ok"),"Coincide por monto y fecha":badge("Revisar","warn"),"Sin pago registrado":badge("Sin pago","bad"),"Monto distinto":badge("Revisar","warn")}[r]
_DET_CON={"Coincide exacto":"misma referencia, monto y fecha","Coincide por monto y fecha":"referencia distinta: interbancaria","Sin pago registrado":"nadie lo registró en la plataforma","Monto distinto":"el banco recibió $400.00, la plataforma espera $440.00"}
def _acc_con(a):
    return {"—":"—","confirmar":btn("Confirmar coincidencia",kind="ghost"),"registrar":btn("Registrar pago manual","RegistrarPago.html",kind="ghost")}[a]
P_CONC=(
 flow(["Se importa el extracto del banco (archivo Excel o CSV)","La plataforma busca cada ingreso por monto, fecha y referencia","Si coincide: el pago pasa a Validado y la factura a Pagada, sin digitar nada","Si hay duda: queda para revisión de Contabilidad con el motivo"],horizontal=False)
 +kpis([("Ingresos del extracto",agg("count","conc"),"del 19 al 23 oct"),("Conciliados solos",agg("count:Resultado=Conciliado solo","conc"),"sin tocar nada"),("Por revisar",agg("count:Resultado=Revisar","conc"),"referencia o monto distintos"),("Sin pago en la plataforma",agg("count:Resultado=Sin pago","conc"),"alguien pagó y nadie lo registró")])
 +filters(search("Buscar","Ordenante o referencia",w="240px"),sel("Resultado",["Todos","Conciliado solo","Revisar","Sin pago"],w="170px",col=False),sel("Banco",["Todos","Pichincha","Interbancaria"],w="150px"),
    actions=btn("Importar extracto bancario",None,True)+btn("Conciliar ahora")+btn("Verificar con Contabilidad","VerificarTransferencias.html")+btn("Exportar Excel"))
 +table(["Fecha","Ref. banco","Ordenante","Banco","Monto","Pago en la plataforma","Resultado","Acción"],
   [[f,c2(f'<span class="mono">{rf}</span>',bn),o,bn,m,c2(p.split(' (')[0],_DET_CON[res]),_res_con(res),_acc_con(a)] for f,rf,o,bn,m,p,res,a in _CON],hide=(3,),wide=2,tid="conc")
 +kv(("Banco Pichincha","el número del comprobante coincide con el del banco"),("Otros bancos","el número del comprobante del cliente suele ser distinto al del banco; se concilia por monto, fecha y nombre"),
     ("Conexión directa con el banco",badge("Propuesta · depende de que el banco ofrezca API")+'<small> · la importación del extracto sí es viable hoy</small>'),("Pagos en línea","los links de pago se concilian contra el historial de la pasarela (Datafast / Nuvei), no contra el banco")))

def tablero_indice():
    """Índice del tablero con las palabras que usa Dirección Comercial: cada entrada abre su pestaña o sección."""
    T="ADM,GER,DIR,SUC,ASE,CON"
    P="#tab-indicadores-y-graficos"; D="ADM,GER,DIR,SUC,ASE"
    it=[("Seguimiento diario","Ventas, matrículas y facturación de hoy y del mes","#tab-seguimiento-diario",T),
        ("Indicadores principales","Ingreso, matrículas, ticket, servicios y cumplimiento de la meta",P+"/resumen",D),
        ("Tendencias","Real frente a la meta, ticket, conversión y deserción por mes",P+"/tendencias",D),
        ("Embudo de Kommo","Leads por etapa y conversión de lead a matrícula",P+"/embudo",D),
        ("Matriz KPI mensual","2025 frente a 2026, variación, meta +15 % y cumplimiento","#tab-matriz-kpi-mensual",D),
        ("Origen del lead","Matrículas, ingresos y conversión por canal y walk-in",P+"/origen",D),
        ("Resultado por asesor","Matrículas, facturación, conversión, referidos y upsell",P+"/asesores",D),
        ("Matriz exportable","Detalle por sede, asesor, producto, programa y canal",P+"/matriz",D),
        ("Informe mensual de sede","Forma de pago, embudo digital y directo, modalidad, edad y canal frente a la meta","#tab-informe-mensual-de-sede","ADM,GER,DIR,SUC"),
        ("Diccionario de métricas","Qué mide cada indicador, su fórmula y dónde se ve","#tab-diccionario-de-metricas",T)]
    return card("¿Qué quieres ver?",'<nav class="goto" aria-label="Ir directo a">'+"".join(f'<a href="{h}" data-roles="{r}"><b>{n}</b><small>{d}</small></a>' for n,d,h,r in it)+'</nav>')

# ===== Tablero comercial · pestaña "Indicadores y gráficos" (antes "Plan estratégico" (métricas de Dirección Comercial, nov 2026) =====
# Tarjetas, líneas para evolución, barras para comparar, circulares para %, embudo de Kommo y matriz exportable. Cifras ficticias de ejemplo.
def tablero_plan():
    """Plan estratégico: todo se recalcula en el navegador (assets/plan.js) con los filtros; los datos de ejemplo son ficticios (tools/plan_datos.py)."""
    import json as _j, sys as _s
    _s.path.insert(0, os.path.join(ROOT, "tools"))
    import plan_datos
    datos=plan_datos.build(ORIGENES, WALKIN_COMO)
    blob=_j.dumps({"S":datos["S"],"L":datos["L"],"D":datos["D"],"dim":datos["dim"]},ensure_ascii=False,separators=(",",":"))
    per=["Este mes","Hoy","Ayer","Esta semana","Mes anterior","Este trimestre","Trimestre anterior","Este año"]
    def pf(key,label,opts,w="170px"):
        return f'<label class="field" style="width:{w}">{label}<select class="ctl" data-pf="{key}">'+"".join(f"<option>{o}</option>" for o in opts)+'</select></label>'
    barra=('<div class="filters plan-filters" aria-label="Filtros del plan estratégico">'
      +pf("periodo","Período",per)
      +'<label class="field" style="width:170px">Día específico<input type="date" class="ctl" data-pf="dia" min="2025-06-01" max="2026-10-23"></label>'
      +pf("ase","Asesor",["Todos"]+plan_datos.ASES,"150px")
      +pf("prog","Programa",["Todos"]+plan_datos.PROGS,"150px")
      +pf("prod","Producto o servicio",["Todos"]+plan_datos.PROD,"180px")
      +pf("orig","Origen del lead",["Todos"]+ORIGENES,"200px")
      +pf("walk","Clasificación de walk-in",["Todas"]+WALKIN_COMO,"210px")
      +'<div class="filters-actions"><button type="button" class="btn btn-ghost" data-pf-reset>Limpiar filtros</button>'+btn("Exportar Excel")+'</div></div>')
    ctx='<p class="plan-ctx" data-plan-ctx aria-live="polite"></p>'
    etbl=('<div class="plan-tools"><label class="field" style="width:200px">Agrupar por<select class="ctl" data-pf="egrupo"><option>Sede</option><option>Asesor</option><option>Canal</option><option>Mes</option></select></label></div>'
          '<div class="tbl-wrap" data-plan-etbl><div class="wf-table tbl" data-cols="[]"></div></div>')
    embudo=card("Embudo comercial · fuente: Kommo",'<div data-plan-out="embudo"></div>'+etbl
        +kv(("Qué se trae de Kommo","solo los totales por etapa, período, sede, asesor y canal; el lead individual pasa a la plataforma al ganarse, con origen, asesor, programa, sede, fecha y valor"),("Etapas","se conservan todas las del proceso de Kommo")),
        extra=badge("Depende de la API de Kommo","warn"))
    dims="".join(f'<label class="chk-inline"><input type="checkbox" class="chk" data-mdim="{i}"{" checked" if i<2 else ""}> {n}</label>' for i,n in enumerate(["Sede","Asesor","Programa","Producto","Canal"]))
    matriz=card("Matriz consultable y exportable",
        '<div class="plan-tools"><div class="plan-dims" role="group" aria-label="Agrupar la matriz por"><span class="k">Agrupar por</span>'+dims+'</div>'
        '<label class="field" style="width:260px">Buscar en la matriz<input type="search" class="ctl" data-pf-mbus placeholder="Asesor, programa o canal"></label></div>'
        '<div class="tbl-wrap" data-plan-mtbl><div class="wf-table tbl" data-cols="[]"></div></div>'
        '<p class="plan-nota" data-plan-minfo></p>'
        +kv(("Filtros","día, mes, trimestre y año; sede o combinación de sedes; asesor; programa; producto o servicio; origen del lead y clasificación de walk-in"),("Exportar","descarga en Excel lo que ves, con el gráfico y la tabla")),
        extra=badge("Se recalcula con los filtros","navy"))
    embudo='<div class="plan-sec" data-pv-sec="embudo" hidden>'+embudo+'</div>'
    matriz='<div class="plan-sec" data-pv-sec="matriz" hidden>'+matriz+'</div>'
    vistas=('<div class="quick plan-vistas" id="vistas" role="group" aria-label="Qué ver">'
      +"".join(f'<button type="button" class="q" data-pv="{k}" aria-pressed="{"true" if i==0 else "false"}">{n}</button>' for i,(k,n) in enumerate([("resumen","Resumen"),("tendencias","Tendencias"),("productos","Productos y sedes"),("origen","Origen del lead"),("asesores","Asesores"),("embudo","Embudo de Kommo"),("matriz","Matriz exportable")]))+'</div>')
    return ('<div data-plan>'+barra+ctx+vistas+'<div data-plan-out="todo"></div>'+embudo+matriz
            +'<script id="plan-data" type="application/json">'+blob+'</script><script src="assets/plan.js"></script></div>')


# 1 Login
login=f'''<div class="auth">
<form>
  {logo()}
  <h1 style="margin:0;font-size:22px">Ingresar</h1>
  <label for="email">Correo</label>
  <input id="email" type="email" placeholder="nombre@cambridge.edu.ec" class="ctl">
  <label for="pass">Contraseña</label>
  <input id="pass" type="password" placeholder="••••••••" class="ctl">
  {btn("Ingresar","Home.html",True)}
  <a href="RecuperarContrasena.html" style="font-size:13px;text-align:center">Olvidé mi contraseña</a>
  <a href="VerificarCertificado.html" style="font-size:12px;text-align:center">Verificar un certificado</a>
  <p style="margin:0;font-size:12px;color:{MUTE};text-align:center">Un solo ingreso: según tu usuario entras al panel del equipo o al portal del estudiante · 2FA opcional</p>
  <a href="PortalEstudiante.html" style="font-size:12px;text-align:center;color:{MUTE}">Demo: ver qué ve un estudiante al ingresar</a>
</form>
</div>'''
page("Main.html","Login",login,"Login")
# 1b Portal del estudiante (propuesta fuera del alcance contractual)
portal_route=route([("A1",2,"done","módulos 1–2 · nota 80 · certificado"),("A2",4,"done","módulos 3–6 · nota 85 · certificado"),("B1",2,"now","módulos 7–8 · 60% del nivel",60),("B1+",2,"paid","módulos 9–10"),("B2",4,"todo","módulos 11–14"),("C1",2,"todo","módulos 15–16")])
def _dc(span, html): return f'<div class="dash-cell {span}">{html}</div>'
_portal_dash=(kpis([("Nivel actual",'<span class="level-big level-inline">B1</span>',"módulo 7 de 16 · 41% del programa"),("Asistencia","92%","mínimo 75% para certificar"),("Promedio","83 / 100","2 certificados emitidos"),("Saldo","$0","todo al día")])
 +'<div class="dash">'
 +_dc("s4",'<section class="card next-class dash-next" aria-label="Próxima clase"><span class="sum-label">Próxima clase</span><span class="nc-when">Hoy 19:00</span><span>Zoom 2 · P. Gómez · B1 módulo 7</span>'+btn("Unirse a la clase",None,True)+'</section>')
 +_dc("s5",card("Mi curso actual",'<dl class="facts"><div class="fact"><dt>Curso</dt><dd>English for Adults B1 Virtual</dd></div><div class="fact"><dt>Horario</dt><dd>Lu-Ma-Mi-Ju 19:00–21:00</dd></div><div class="fact"><dt>Profesor</dt><dd>P. Gómez</dd></div><div class="fact"><dt>Asesor</dt><dd>Carla M. · 099 000 0010</dd></div></dl>'+progress(60,"Avance del nivel B1 · termina el 20 nov")))
 +_dc("s3",card("Tu siguiente paso",'<p class="dash-big">Módulo 8</p><p class="dash-sub">inicia 3 nov · mismo grupo · ya pagado</p>'+btn("Confirmar mi cupo")+'<a href="#tab-mis-cursos" class="row-link">Ver rematrícula <span class="chev" aria-hidden="true"></span></a>'))
 +_dc("s8",card("Mi ruta de niveles",portal_route+'<div class="stat-line"><div><span>Horas cursadas</span><b>130 h</b></div><div><span>Módulos aprobados</span><b>6 de 16</b></div><div><span>Pagados hasta</span><b>módulo 10</b></div><div><span>Certificados</span><b>A1 · A2</b></div></div>',extra='<a href="#tab-notas-y-certificados" class="row-link">Notas y certificados <span class="chev" aria-hidden="true"></span></a>'))
 +_dc("s4",card("Esta semana",'<div class="hours"><b>6</b><span>horas</span><b>30</b><span>min</span></div>'+stackbars(["Lu","Ma","Mi","Ju","Vi","Sa","Do"],{"Clase":[2,2,2,2,0,0,0],"Moodle":[0.5,0,0.5,0,1,0,0]},h=110),extra='<a href="#tab-asistencia" class="row-link">Asistencia <span class="chev" aria-hidden="true"></span></a>'))
 +_dc("s6",card("Últimas notas",table(["Evaluación","Fecha","Nota"],[["Quiz 4 · módulo 7","20 oct","8.8"],["Participación · semana 7","17 oct","9.0"],["Quiz 3 · módulo 7","13 oct","7.9"]],wide=0)))
 +_dc("s6",card("Pagos",kv(("Saldo pendiente","$0 · todo al día"),("Módulos comprados","7 a 10 · B1 y B1+"),("Próximo pago","al rematricularte en B2 · $250"))+row(btn("Pagar en línea")),extra='<a href="#tab-pagos-y-facturas" class="row-link">Facturas <span class="chev" aria-hidden="true"></span></a>'))
 +'</div>')
portal=f'''<div class="portal">
<header class="portal-top"><a href="PortalEstudiante.html"><img src="assets/logo.webp" alt="Cambridge School of Languages"></a><div class="portal-title"><b>Portal del estudiante</b><small>{badge("Propuesta · fuera del alcance del contrato actual")}</small></div>
 <div class="portal-user"><a href="#tab-mis-datos" class="portal-me" aria-label="Mis datos">{avatar("MA","sm")}</a><span>Hola, María<small>EST-00412 · Quito</small></span><a href="Main.html" class="btn btn-ghost portal-logout">Cerrar sesión</a></div></header>
<main class="portal-main">
 {tabs(["Inicio","Mis cursos","Asistencia","Notas y certificados","Pagos y facturas","Mis datos"],"Inicio",panels={
  "Inicio": _portal_dash,
  "Mis cursos": card("Mi siguiente módulo",
     '<p style="margin:0"><b>Módulo 8</b> · inicia 3 nov · mismo grupo <span class="mono">0001-2026-0767</span> · P. Gómez</p>'
     +'<ul class="checklist"><li>'+CHECK+'Avance en el Muro: 100% del módulo 7</li><li>'+CHECK+'Nota 8.4 / 10 (mínimo 7)</li><li>'+CHECK+'Pago incluido en tu compra de los módulos 7 a 10</li></ul>'
     +row(btn("Confirmar mi cupo",None,True)))
   +card("Rematrícula · cuando termines lo que compraste",
     flow([("Aprobar el módulo 10","el último que compraste","Pendiente","now"),("Elegir horario","","Aún no disponible"),("Pagar en línea o subir el comprobante","","Aún no disponible"),("Secretaría confirma","","Aún no disponible"),("Entrar al grupo y a Teams","","Aún no disponible")],horizontal=False)
     +'<fieldset class="opts" disabled><legend class="sr">Horarios para B2 · módulo 11</legend>'
     +'<label class="opt"><input type="radio" name="hor" disabled><span><b>Virtual · Lu-Ma-Mi-Ju 19:00 a 21:00</b><small>Inicia mar 2027 · 6 cupos · $250 por módulo</small></span></label>'
     +'<label class="opt"><input type="radio" name="hor" disabled><span><b>Presencial Quito · Sábados 09:00 a 13:00</b><small>Inicia mar 2027 · 3 cupos · $250 por módulo</small></span></label></fieldset>'
     +kv(("Tu bolsa de módulos","2 módulos pagados sin curso (9 y 10) · se usan solos al abrir el siguiente curso"),("Después del módulo 10","compras los módulos que quieras desde el 11"))
     +row(btn("Rematricularme",disabled_reason="Se activa al aprobar el módulo 10 · tu bolsa cubre hasta el 10"))
     +'<p class="plain">Si tuvieras un saldo pendiente verías aquí un aviso con el contacto de Secretaría de tu sede en lugar del botón, hasta regularizarlo.</p>')
   +card("Próximos cursos", table(["Curso","Inicia","Profesor","Horario","Estado"],[[c2("Adults · virtual · B1 módulo 8","0001-2026-0767"),"3 nov 2026","P. Gómez","Lu-Ma-Mi-Ju 19:00–21:00",badge("Confirma tu cupo","warn")],[c2("Adults · presencial · B1+ módulos 9–10","sábados · Quito"),"9 ene 2027","L. Vega","Sa 09:00–13:00",badge("Pagado · cupo reservado","navy")],[c2("Adults · virtual · B2 módulos 11–14","por abrir"),"mar 2027","por asignar","—",badge("Rematrícula al terminar B1+","neutral")]],wide=0))
   +card("Cursos", course_item("Adults · virtual · B1","módulo 7 · P. Gómez",60,badge("En curso","navy"),"84 / 100",badge("Pendiente"),href="PortalEstudiante.html",tone=0,sessions="18",hours="36 h")
     +course_item("English for Adults A2","Adults · A2 · módulos 3–6 · L. Vega",100,badge("Completado","ok"),"85 / 100",badge("A2.pdf","navy"),href="PortalEstudiante.html",tone=2,sessions="36",hours="72 h")
     +course_item("English for Adults A1","Adults · A1 · módulos 1–2 · L. Vega",100,badge("Completado","ok"),"80 / 100",badge("A1.pdf","navy"),href="PortalEstudiante.html",tone=3,sessions="18",hours="36 h")
     +course_item("English for Adults B2 · por abrir","Adults · B2 · módulos 11–14 · inicia mar 2027",0,badge("Pendiente"),"—",badge("Ninguno"),href="PortalEstudiante.html",tone=1,sessions="0",hours="0 h")),
  "Asistencia": two(card("Esta semana", stackbars(["Lu","Ma","Mi","Ju","Vi","Sa","Do"],{"Clase":[2,2,2,2,0,0,0],"Moodle":[0.5,0,0.5,0,1,0,0]},h=160)),
     card("Últimas sesiones", row(btn("Justificar ausencia"),btn("Pedir reposición"))+table(["Sesión","Fecha","Asistí"],[["Sesión 11 · módulo 7","Mié 7 oct · 19:00",badge("Sí","ok")],["Sesión 10 · módulo 7","Mar 6 oct · 19:00",badge("Sí","ok")],["Sesión 9 · módulo 7","Lun 5 oct · 19:00",badge("No · aviso previo","warn")],["Sesión 8 · módulo 7","Jue 1 oct · 19:00",badge("Sí","ok")],["Sesión 7 · módulo 7","Mié 30 sep · 19:00",badge("Sí","ok")]])+kv(("Asistencia del curso","90%"),("Mínimo para certificado","75%")))),
  "Notas y certificados": two(card("Puntaje actual · B1", '<div class="perf">'+gauge(84,"Puntaje total")+'<div class="perf-legend"><div><i style="background:var(--ch1)"></i>Participación<b>55%</b></div><div><i style="background:var(--ch2)"></i>Quiz en clase<b>15%</b></div><div><i style="background:var(--ch3)"></i>Examen<b>10%</b></div><div><i style="background:var(--ch4)"></i>Ausencias<b>10%</b></div></div></div>'),
     card("Certificados por nivel y módulo", table(["Nivel","Módulos (programa · modalidad)","Nota","Acción"],[["A2",c2("Módulos 3–6","3 y 4 presencial · 5 y 6 virtual · ESL grupal"),"85 · Pass",btn("Descargar certificado")],["A1",c2("Módulos 1–2","presencial · ESL grupal"),"80 · Pass",btn("Descargar certificado")],["B1",c2("Módulos 7–8","7 virtual (en curso) · 8 virtual"),"en curso","—"]],wide=1))),
  "Pagos y facturas": two(card("Mi compra", kv(("Saldo pendiente","$0 · todo al día"),("Módulos comprados","7 a 10 · B1 y B1+"),("En curso","módulo 7 · quedan 3 por cursar"),("Plan de pago","2 cuotas · pagadas"))+progress(25,"Compra del 28 ago · 1 de 4 módulos en curso")
     +table(["Por pagar","Vence","Monto"],[["Rematrícula B2 · módulo 11 (al confirmarla)","al rematricularte","$250.00"]])+row(btn("Pagar en línea",None,True),btn("Subir comprobante"))),
     card("Facturas", table(["Factura","Total","Acción"],[[c2("000021090","28 ago 2026 · módulos 7 a 10 · pagada"),"$980.00",btn("Descargar factura")],[c2("000020411","15 jun 2026 · A2 · pagada"),"$450.00",btn("Descargar factura")],[c2("000019872","10 ene 2026 · A1 · pagada"),"$450.00",btn("Descargar factura")]]))),
  "Mis datos": '<div class="mobile-only">'+row('<a href="Main.html" class="btn">Cerrar sesión</a>')+'</div>'+card("Datos personales", kv(("Nombres","María Andrade"),("Cédula","1712345678"),("Email","maria.andrade@ejemplo.com"),("Teléfono","099 000 0001"),("Dirección","Quito · La Carolina"),("Sede","Quito"),("Representante","— (mayor de edad)"))+row(btn("Actualizar mis datos"),btn("Cambiar contraseña"))),
 })}
</main>
<nav class="bottom-nav" aria-label="Secciones del portal"><a href="#tab-inicio" data-bn="tab-inicio" aria-current="page">{ico("home","bn-ico")}<span>Inicio</span></a><a href="#tab-mis-cursos" data-bn="tab-mis-cursos">{ico("book","bn-ico")}<span>Cursos</span></a><a href="#tab-asistencia" data-bn="tab-asistencia">{ico("cal","bn-ico")}<span>Asistencia</span></a><a href="#tab-notas-y-certificados" data-bn="tab-notas-y-certificados">{ico("medal","bn-ico")}<span>Notas</span></a><a href="#tab-pagos-y-facturas" data-bn="tab-pagos-y-facturas">{ico("card","bn-ico")}<span>Pagos</span></a></nav>
<script>(function(){{
  var nav=document.querySelector('.bottom-nav');if(!nav)return;
  function mark(){{var on=document.querySelector('.portal [role=tab].on');var id=on?on.id:'tab-inicio';
    nav.querySelectorAll('a').forEach(function(a){{if(a.getAttribute('data-bn')===id)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current');}});}}
  function goTab(id){{var t=document.getElementById(id);if(t&&!t.classList.contains('on'))t.click();window.scrollTo(0,0);mark();}}
  nav.addEventListener('click',function(e){{var a=e.target.closest('a');if(!a)return;e.preventDefault();goTab(a.getAttribute('data-bn'));try{{history.replaceState(null,'','#'+a.getAttribute('data-bn'));}}catch(x){{}}}});
  document.addEventListener('click',function(e){{if(e.target.closest&&e.target.closest('[role=tab],a[href^="#tab-"]'))setTimeout(function(){{if(matchMedia('(max-width:700px)').matches)window.scrollTo(0,0);mark();}},80);}});
  window.addEventListener('hashchange',function(){{setTimeout(mark,80);}});setTimeout(mark,300);
}})();</script>
</div>'''
page("PortalEstudiante.html","Portal del estudiante",portal,"Portal del estudiante")

# ===== Programas (estructura académica) =====
PROGRAMAS=["Cambridge Eaglets (preescolar)","English for Kids","English for Teens","English for Adults","Business English","Exam Preparation","Listening & Speaking","Spanish","Summer for Kids","Summer for Preschoolers","Summer for Teens","Tailored"]
# Programas legados de TeamDesk que aquí son programa + modalidad: "English for Adults Virtual" y "Online" → English for Adults · Virtual
AULAS=["Zoom 1 (virtual)","Zoom 2 (virtual)","Teams 1 (virtual)"]+[f"Q-{i} · Quito · {c} pers." for i,c in zip(range(1,9),[15,12,12,10,10,8,8,6])]+[f"C-{i} · Valle · {c} pers." for i,c in zip(range(1,29),[12,10,10,10,8,8,8,8,6,6,6,6,6,6,10,10,8,8,8,8,6,6,6,6,6,6,6,6])]+[f"A-{i} · Ambato · {c} pers." for i,c in zip(range(1,7),[12,10,10,8,8,6])]
PLANTILLAS=["Regular noche · Lu-Ma-Mi-Ju 19:00–21:00 · 2 h","Regular tarde · Lu-Ma-Mi-Ju 17:00–19:00 · 2 h","Regular mañana · Lu-Mi 09:00–11:00 · 2 h","Sábados intensivo · Sa 09:00–13:00 · 4 h","Kids tarde · Ma-Ju 15:00–17:00 · 2 h","Eaglets · Ma-Ju 15:00–16:00 · 1 h","Personalizado · elegir días y horas…"]
def horario_builder(dias_on=(1,2), inicio="15:00", fin="16:00", total="20"):
    """Constructor de horario personalizado: días de la semana como chips múltiples, hora inicio/fin y vista previa de sesiones."""
    dias=pills(["Lu","Ma","Mi","Ju","Vi","Sa"],list(dias_on),multi=True)
    return (f'<div class="sched" id="sched-custom"><div class="pill-row"><span>Días</span>{dias}</div>'
            +form(fields=[("Hora inicio",inicio,'time',None,True),("Hora fin",fin,'time',None,True),("Horas por sesión","1",'number',None,False,"Se calcula de inicio y fin"),("Total de horas",total,'number',None,True,"One to one: 20 o 40 h")],cols=4)
            +kv(("Vista previa","Ma · Mi · 15:00–16:00 · 1 h por sesión · 20 sesiones · del 3 nov al 20 ene · salta 2 feriados (2-3 nov)"),("Choques","ninguno con el profesor ni con el aula"))
            +row(btn("Previsualizar calendario",None,False,"Se muestran todas las sesiones en el calendario con los feriados saltados."))+'</div>')

MODALIDADES=["Virtual","Presencial"]
TIPOS_CLASE=["Grupal","One to one","One to one reducido","One to one Business"]
# Tabla canónica nivel (CEFR) ↔ módulos (confirmada con el cliente, oct 2026). 1 nivel comercial = 2 módulos de 18 h; A2 y B2 son 2 niveles comerciales.
NIVELES=[("A1","1–2"),("A2","3–6"),("B1","7–8"),("B1+","9–10"),("B2","11–14"),("C1","15–16")]
NIVEL_LIBRO={"A1":"Empower A1 Starter","A2":"Empower A2 Elementary","B1":"Empower B1 Pre-intermediate","B1+":"Empower B1+ Intermediate","B2":"Empower B2 Upper-intermediate","C1":"Empower C1 Advanced"}
NIVEL_OPC=[f"{n} · módulos {m}" for n,m in NIVELES]
NIVEL_FILTRO=["Todos"]+[n for n,_ in NIVELES]
def _nmods(m):
    a,b=m.split("–"); return int(b)-int(a)+1
def tabla_niveles():
    return table(["Nivel","Módulos","Niveles comerciales","Libro"],[[n,m,str(_nmods(m)//2),NIVEL_LIBRO[n]] for n,m in NIVELES])
def tree(items):
    def node(label, children=None, meta=""):
        kids="".join(node(*c) if isinstance(c,tuple) else node(c) for c in (children or []))
        return f'<li><div class="tree-node"><b>{label}</b>{f"<small>{meta}</small>" if meta else ""}</div>{f"<ul>{kids}</ul>" if kids else ""}</li>'
    return '<ul class="tree">'+"".join(node(*i) if isinstance(i,tuple) else node(i) for i in items)+'</ul>'
jerarquia=tree([
 ("English for Adults (ESL)",[("Virtual",[("Grupal · Lu-Ma-Mi-Ju 19:00–21:00",None,'<a href="DetalleCurso.html">0001-2026-0767 · B1</a> · 12/15'),("One to one reducido · personalizado",None,"0001-2026-0790 · B2 · 20 h · lunes 15:00–16:00")]),("Presencial",[("Grupal · Sa 09:00–13:00",None,"0001-2026-0430 · A1 · Quito Q-1 · 14/15"),("One to one Business · personalizado",None,"0001-2026-0608 · B1 · Ma-Ju 07:00–08:30")])],"16 módulos · A1–C1 · 2 h por sesión, 4 h sábados"),
 ("English for Teens",[("Virtual",[("Grupal · Lu-Ma-Mi-Ju 17:00–19:00",None,"0001-2026-0772 · B1 · por abrir")]),("Presencial",[("Grupal · Vi 15:00–19:00",None,"0001-2026-0192 · A2 · Ambato · sin profesor")])],"12 módulos · 18 h"),
 ("English for Kids",[("Presencial",[("Grupal · Sa 09:00–13:00",None,"0001-2026-0328 · Kids 2 · Valle C-3")])],"8 módulos · 16 h"),
 ("Cambridge Eaglets (preescolar)",[("Presencial",[("Grupal · Ma-Ju 15:00–16:00",None,"0001-2026-0801 · Eaglets 1 · Quito · por abrir")])],"4 módulos · 12 h · 1 h por sesión"),
 ("Exam Preparation",[("Presencial",[("Grupal · Sa 09:00–13:00",None,"0001-2026-0815 · B2 First · Quito Q-2 · 8/10")])],"preparación a exámenes Cambridge · 36 h"),
 ("Spanish",[("Virtual",[("One to one · personalizado",None,"0001-2026-0820 · Aula Internacional 1 · 20 h")])],"español para extranjeros · 4 niveles"),
 ("Summer (Kids · Preschoolers · Teens)",[("Presencial",[("Grupal · Lu-Vi 09:00–12:00 · julio",None,"0001-2026-0700 · Summer Teens · Valle")])],"programas de vacaciones · 2 semanas"),
 ("Listening & Speaking · Tailored",[("Virtual",[("One to one · personalizado",None,"0001-2026-0790 · 20 h · lunes 15:00–16:00")])],"complementarios y a medida"),
 ("Business English",[("Virtual",[("One to one Business · paquete 40 h",None,"0001-2026-0810 · Grupo Nova · Teams")]),("Presencial",[("Grupal corporativo · Ma-Ju 07:00–08:30",None,"0001-2026-0608 · Grupo Nova · Ambato")])],"a medida · B1–C1"),
])
page("Programas.html","Programas",shell("Programas, modalidades y tipos de clase","Programas",
 kpis([("Programas","12","Eaglets, Kids, Teens, Adults, Business, Exam Prep, Listening & Speaking, Spanish, Summer ×3, Tailored"),("Modalidades","2","virtual y presencial"),("Tipos de clase","4","grupal y 3 variantes one to one"),("Cursos activos",sv(41,22,12,7),"en la jerarquía de abajo")]),
 tabs(["Jerarquía","Niveles y módulos","Recetas de material","Tipos de clase y horas","Plantillas de horario","Feriados","Microsoft Teams"],"Jerarquía",panels={
  "Recetas de material": filters(search("Buscar","Programa, nivel o libro…"),sel("Programa",["Todos","Adults","Teens","Kids"]),actions=btn("Nueva receta de material",None,True)+btn("Exportar"))
     +table(["Programa y nivel","Programa","Módulos","Libro de la receta","Formato","Si no hay stock"],[
      [c2("English for Adults · A1","Starter"),"Adults","1–2",c2("Empower A1 Starter SB with digital pack","Cód. 1132 · ISBN 9781108961691"),"Digital · físico a pedido","Se vende en negativo y entra a la lista de compra"],
      [c2("English for Adults · B1","Intermediate"),"Adults","7–8",c2("Empower B1 Combo A","Cód. 1141 · ISBN 9781108961523"),"Digital · físico a pedido","Se vende en negativo y entra a la lista de compra"],
      [c2("English for Adults · B2","Upper Intermediate"),"Adults","11–14",c2("Four Corners 2ED L4 ESB with DP","Cód. 1271 · ISBN 9781009293891"),"Solo digital","Licencia inmediata"],
      [c2("English for Teens · A2","Prepare 3"),"Teens","3–4",c2("Prepare 3 SB with eBook 2E + WB","Cód. 1115 y 1116"),"Físico","Se vende en negativo y entra a la lista de compra"],
      [c2("English for Kids · Kids 2","Super Minds 3"),"Kids","3–4",c2("Super Minds 2Ed Level 3 SB + WB","Cód. 1292 y 1293"),"Físico","Se vende en negativo y entra a la lista de compra"]],hide=(1,),wide=3,tid="recetas")
     +kv(("En la venta","el asesor y secretaría solo pueden elegir el libro de la receta de ese programa y nivel: no se puede vender un libro de adultos a un curso de adolescentes"),("Físico o digital","cuando la receta lo permite, es el mismo libro en otro formato"),("Licencia digital","una vez activada no se devuelve ni se reembolsa: se avisa antes de entregarla"),("Quién la define","Coordinación Académica y Administración, sin depender de una sola persona"),("Costo y margen",'<a href="PreciosMargenes.html">Precios y márgenes</a>')),
  "Niveles y módulos": two(card("Nivel ↔ módulos · English for Adults (ESL)", tabla_niveles()),
     card("Regla", kv(("1 nivel comercial","2 módulos de 18 h"),("A2 y B2","4 módulos cada uno · se venden como 2 niveles"),("Programa completo","16 módulos · A1 a C1"),("Se vende y factura","por módulo (una matrícula por módulo, factura multi-módulo)"),("Certificado","al aprobar todos los módulos del nivel con nota ≥ 7"))+row(btn("Nuevo nivel","NuevoNivel.html")))),
  "Jerarquía": card("Programa → Modalidad → Tipo de clase → Curso", jerarquia+row(btn("Nuevo curso","NuevoCurso.html",True),btn("Nuevo nivel","NuevoNivel.html")),extra='<small class="card-hint">La misma jerarquía se refleja en la matrícula, las notas y los certificados</small>'),
  "Tipos de clase y horas": two(card("Tipos de clase", table(["Tipo","Horas por sesión","Duración","Precio"],[[c2("Grupal","Lunes a jueves · 6 a 15 estudiantes"),"2 h","18 h por módulo · 9 sesiones","Por nivel · catálogo"],[c2("Grupal sábados","Intensivo · 6 a 15 estudiantes"),"4 h","18 h por módulo · 4.5 sábados","Por nivel · catálogo"],[c2("One to one","1 estudiante · mismo contenido que el grupo"),"1 a 2 h","Paquete de 20 o 40 h","$18 / h"],[c2("One to one reducido","1 estudiante · menos horas que el grupo"),"1 h","Paquete de 20 h","$18 / h"],[c2("One to one Business","Ejecutivos y empresas · contenido a medida"),"1 a 2 h","Paquete de 20 o 40 h","$24 / h · factura a empresa"],[c2("Preescolar","4 a 5 años · 1 h por sesión"),"1 h","12 h por módulo","Por nivel · catálogo"]],wide=0)),
     card("Reglas", kv(("Horas por sesión","las define el tipo de clase; el curso solo elige la plantilla de horario"),("Fin del curso","se calcula: total de horas ÷ horas por sesión, saltando feriados"),("One to one","se vende como paquete de 20 o 40 h; el horario se arma a medida con el estudiante"),("Business","siempre factura a la empresa y aparece en la vista B2B"))+row(btn("Editar tipos de clase","Configuracion.html")))),
  "Plantillas de horario": two(card("Plantillas estándar", table(["Plantilla","Días","Hora","Horas por sesión","Usada en"],[["Regular tarde","Lu-Ma-Mi-Ju","17:00–19:00","2 h","9 cursos"],["Regular noche","Lu-Ma-Mi-Ju","19:00–21:00","2 h","14 cursos"],["Regular mañana","Lu-Mi","09:00–11:00","2 h","4 cursos"],["Sábados intensivo","Sa","09:00–13:00","4 h","8 cursos"],["Kids tarde","Ma-Ju","15:00–17:00","2 h","6 cursos"],["Preescolar","Ma-Ju","15:00–16:00","1 h","1 curso"]])+row(btn("Nueva plantilla",None,False,"Se crea una plantilla de horario reutilizable en nuevos cursos."))),
     card("Horario personalizado (one to one)", kv(("Ejemplo","Paquete de 20 h · solo lunes 15:00–16:00 · 20 semanas"),("Cómo se arma","se eligen días y horas con el estudiante; el sistema calcula las sesiones y la fecha de fin saltando feriados"),("Validación","no choca con otra clase del profesor ni con el aula"))+form(fields=[("Paquete","20 h",'select',["20 h","40 h"]),("Días","Lunes",'select',["Lunes","Martes","Miércoles","Jueves","Viernes","Sábado","Varios…"]),("Hora","15:00",'time'),("Horas por sesión","1",'number'),"Fecha inicio","Fecha fin (calculada: 20 sesiones · salta feriados)"])+row(btn("Previsualizar calendario",None,False,"Se muestran las 20 sesiones en el calendario con los feriados saltados.")))),
  "Feriados": two(card("Calendario de feriados 2026 · Ecuador", table(["Fecha","Feriado","Origen","Aplica a"],[["1 ene","Año Nuevo","Ecuador · automático","Todas las sedes"],["16–17 feb","Carnaval","Ecuador · automático","Todas las sedes"],["3 abr","Viernes Santo","Ecuador · automático","Todas las sedes"],["1 may","Día del Trabajo","Ecuador · automático","Todas las sedes"],["24 may","Batalla de Pichincha","Ecuador · automático","Todas las sedes"],["10 ago","Primer Grito de Independencia","Ecuador · automático","Todas las sedes"],["9 oct","Independencia de Guayaquil","Ecuador · automático","Todas las sedes"],["2–3 nov","Difuntos e Independencia de Cuenca","Ecuador · automático","Todas las sedes"],["6 dic","Fundación de Quito","Local · configurado","Quito y Valle"],["25 dic","Navidad","Ecuador · automático","Todas las sedes"],["26 nov","Thanksgiving","EE. UU. · configurado","Cursos Business · Grupo Nova"]])),
     card("Cómo funciona", kv(("Automático","los feriados nacionales de Ecuador se cargan cada año desde el calendario oficial"),("Configurable","se agregan feriados locales o de otro país (p. ej. EE. UU. para clientes corporativos) por sede o por curso"),("Efecto","las sesiones que caen en feriado se saltan y la fecha de fin del curso se recalcula; el profesor y los estudiantes reciben el aviso"))+form(fields=[("Calendario","Ecuador",'select',["Ecuador","Estados Unidos","Personalizado"]),("Fecha","",'date'),("Nombre del feriado","Ej. Fiestas de Ambato"),("Aplica a","Todas las sedes",'select',["Todas las sedes","Quito","Valle","Ambato","Un curso específico"])])+row(btn("Agregar feriado",None,True,"El feriado queda en el calendario y los cursos afectados recalculan sus sesiones y fecha de fin.")))),
  "Microsoft Teams": card("Grupos de Teams vinculados a cursos", table(["Curso","Equipo de Teams","Profesor","Estudiantes","Estado"],[[c2("English for Adults B1 Virtual","0001-2026-0767 · Quito"),"CSL-2026-0767-B1","P. Gómez","12 / 12 sincronizados",badge("Vinculado","ok")],[c2("English for Teens B1 Virtual","0001-2026-0772 · Valle · por abrir"),"CSL-2026-0772-B1","—","6 / 6",badge("Sin profesor","bad")],[c2("Business · Grupo Nova","0001-2026-0810 · one to one Business"),"CSL-2026-0810-BUS","L. Vega","1 / 1",badge("Vinculado","ok")],[c2("English for Adults A2","0001-2026-0620 · Valle · presencial"),"—","P. Gómez","—",badge("No aplica · presencial","neutral")]],wide=0)+kv(("Al crear un curso virtual","se crea el equipo de Teams y se agregan profesor y estudiantes automáticamente"),("Al matricular","el estudiante entra al equipo; al retirarse, sale"),("Alerta","grupos de Teams sin profesor o estudiantes sin grupo aparecen en el dashboard"))+row(btn("Vincular equipo existente",None,False,"Se elige un equipo de Teams ya creado y se asocia al curso; se sincronizan profesor y estudiantes."),btn("Ver integración","Integraciones.html"))),
 }),
 subtitle="La estructura académica: programas, modalidades, tipos de clase, horarios, feriados y Teams"),"Programas y modalidades")

# ===== Leads (Kommo → matrícula) =====
VL='<a href="MatriculaLead.html">Matricular</a>'
def stages(head, items):
    """Franja de etapas de un embudo: (nombre, conteo, tasa, color, valor de filtro). Clic = filtra la tabla por Etapa."""
    st="".join(f'<button type="button" class="stage" data-fset="Etapa={fv}" aria-pressed="false" style="--sc:{c}"><span class="st-name"><i aria-hidden="true"></i>{n}</span><span class="st-count">{k}</span><span class="st-rate">{r}</span></button>' for n,k,r,c,fv in items)
    return f'<section class="stages" style="--n:{len(items)}" data-fgroup aria-label="Etapas del embudo"><div class="stages-head">{head}</div>{st}</section>'
page("Leads.html","Leads",shell("Leads y conversión","Leads",
 stages(f'<b>{sv(310,180,80,50,0)} leads del mes · {agg("count","leads")} ganados en la lista</b><span class="sync-ok">Resumen de consulta del embudo de Kommo · el trabajo diario sigue en Kommo · sincronizado hace 3 min</span><span style="margin-left:auto">'+btn("Sincronizar con Kommo",None,False,"Se traen los leads nuevos y cambios de etapa desde Kommo (API).",kind="ghost")+'</span>',[
   ("Sin contactabilidad",sv(96,55,25,16,0),"31% · no responde tras los intentos","var(--mute)","Sin contactabilidad"),
   ("Calificados (SQL)",sv(131,79,32,20,0),"42% · interés y perfil validado","var(--info)","SQL"),
   ("Perdidos",sv(31,18,8,5,0),"precio y horario, las causas más comunes","var(--warn)","Perdido"),
   ("Ganados",sv(52,28,15,9,0),"17% de conversión global · meta 20%","var(--ok)","Ganado")]),
 filters(search("Buscar","Nombre, teléfono o correo",w="240px"),sel("Período",PERIODOS,w="150px",col="@Ganado en Kommo"),sel("Asesor",["Todos","Carla M.","Diego R.","Sofía L.","Ana P."],w="150px"),sel("Origen",["Todos"]+ORIGENES,w="160px"),sel("Quién estudia",["Todos","La misma persona","Dependiente","Varios"],w="160px"),actions='<span class="result-count" aria-live="polite"></span>'+btn("Exportar"))
 +ltable("leads",["Lead ganado","Sede","Origen","Interés","Asesor","Quién estudia","Ganado en Kommo","Acción"],[
  [c2("Andrea Villacís","099 000 0101 · a.villacis@ejemplo.com"),"Quito",c2("Instagram","Meta Ads · Instagram"),"Adults · virtual · grupal","Carla M.","La misma persona","Hoy 10:20",VL],
  [c2("Roberto Salgado","099 000 0107 · padre"),"Valle",c2("Walk in","Fachada o sector"),"Kids · presencial",'Diego R.',c2("Hijo","Tomás · 9 años"),"Hoy 09:05",VL],
  [c2("Grupo Nova · RR. HH.","empresa · 8 ejecutivos"),"Ambato","Convenios empresariales","Business · one to one","Sofía L.",c2("Empresa","8 estudiantes"),"Ayer",'<a href="DetalleEmpresa.html">Ver empresa</a>'],
  [c2("Lucía Paredes","099 000 0103"),"Quito",c2("Referencia / Referido","María Andrade"),"Adults · presencial sábados","Carla M.","La misma persona","Ayer",VL],
  [c2("Sebastián Toro","099 000 0105"),"Quito",c2("Test Online","test de nivel en la web"),"Preescolar","Carla M.",c2("Hija","Emma · 5 años"),"10 oct",'<a href="Ficha360.html">Ver ficha</a>'],
  [c2("Paula Cárdenas","099 000 0106"),"Valle","Exalumno","Adults · virtual","Diego R.","La misma persona","08 oct",'<a href="Ficha360.html">Ver ficha</a>'],
  [c2("Dana Pérez","099 000 0108"),"Ambato",c2("TikTok","TikTok Ads"),"Tailored · one to one","Sofía L.","La misma persona","14 oct",'<a href="Ficha360.html">Ver ficha</a>'],
  [c2("Daniela Cruz","099 000 0109"),"Cuenca","Feria","Adults · virtual","Ana P.","La misma persona","06 oct",'<a href="Ficha360.html">Ver ficha</a>'],
  [c2("Fernanda Flor","099 000 0110 · madre"),"Valle",c2("Facebook Forms","formulario de la pauta"),"Kids · presencial","Diego R.",c2("Hija","Marelis · 8 años"),"15 oct",VL],
  [c2("Marco Vinueza","099 000 0205"),"Quito",c2("Instagram","Meta Ads · Instagram"),"Exam Preparation · Mock Test","Carla M.","La misma persona","02 oct",'<a href="Ficha360.html">Ver ficha</a>']],sede=1,hide=(1,),wide=0,tid="leads")+pager(sv(310,180,80,50)),
 subtitle="Solo entran los leads que Kommo marca como ganados (webhook); llegan como estudiantes nuevos para completar la ficha o matricular. El embudo completo es solo de consulta",
 actions=btn("Registrar walk-in","RegistrarWalkIn.html",True)),"Leads y conversión (Kommo)")
page("RegistrarWalkIn.html","Registrar walk-in",shell("Registrar walk-in","Leads",
 form(title="Quién llegó a la sede", fields=[("Nombres y apellidos","Lorena Paz",'text',None,True),("Teléfono","099 000 0220",'tel',None,True),("Email","l.paz@ejemplo.com",'email'),("Cédula (opcional)","",'text'),"Sede",("Interés","Adults · virtual",'select',["Adults · virtual","Adults · presencial","Teens","Kids","Preescolar","Business","Exam Preparation","Spanish"],True),"@@ORIGEN_WALKIN@@",("Asesor de turno","Carla M.",'select',["Carla M.","Diego R.","Sofía L.","Ana P."],True),("Observación","Ej.: preguntó por horarios de sábado",'textarea')],cols=3),
 card("Qué pasa al guardar", flow([("Se crea el lead en Kommo","por la API, con origen Walk-in y la etiqueta de '¿cómo nos conoció?'","Plataforma → Kommo","done"),("Kommo lo devuelve a la plataforma","sincronización automática; aparece en Leads con etapa Nuevo","Kommo → Plataforma","now"),("El asesor de turno lo atiende","cotiza y, si matricula, pasa a Ganado conservando la clasificación","Asesor","")])+kv(("Por qué pasa por Kommo","la regla es que todo lead entra a Kommo y de Kommo a la plataforma; el walk-in no es la excepción, solo se captura aquí porque la persona está en la sede"))),
 foot(btn("Guardar walk-in",None,True,save="leads"),btn("Cancelar","Leads.html")),
 subtitle="Visita a la sede sin cita: se registra como lead con origen Walk-in y cómo nos conoció"),"Registrar walk-in")

# ===== B2B / grupos empresariales =====
page("Empresas.html","Empresas",shell("Empresas y grupos B2B","Empresas",
 kpis([("Empresas en la lista",agg("count","empresas"),"según filtros y sede"),("Activas",agg("count:Estado=Activo","empresas"),"con convenio vigente"),("Estudiantes corporativos",agg("sum:Estudiantes","empresas","int"),"vinculados"),("Facturación mensual",agg("sum:Facturación","empresas","money0"),"según convenios"),("Por renovar",agg("count:Estado=Por renovar","empresas"),"convenio vence pronto")]),
 filters(search("Buscar","Empresa o RUC",w="240px"),sel("Estado",["Todos","Activo","Por renovar","Inactivo"],w="130px"),actions=btn("Nueva empresa","NuevaEmpresa.html")+btn("Exportar PDF"))
 +ltable("empresas",["Empresa","Sede","Convenio","Estudiantes","Inscritos frente a comprometidos","Facturación","Estado","Acción"],[
  [c2("Grupo Nova","RUC 1790012345001 · contacto RR. HH."),"Ambato","15% · factura a la empresa · 30 días","17",c2("85%","17 de 20 comprometidos"),"$2,800 / mes",badge("Activo","ok"),'<a href="DetalleEmpresa.html">Ver grupo</a>'],
  [c2("Banco del Valle","RUC 1790098765001"),"Quito","10% · factura al empleado","12",c2("80%","12 de 15 comprometidos"),"$1,900 / mes",badge("Activo","ok"),'<a href="DetalleEmpresa.html">Ver grupo</a>'],
  [c2("Colegio Los Andes","convenio institucional"),"Valle","20% · Kids y Teens","6",c2(badge("60% · plan de activación","warn"),"6 de 10 comprometidos"),"$720 / mes",badge("Por renovar · dic","warn"),'<a href="DetalleEmpresa.html">Ver grupo</a>'],
  [c2("Clínica Santa Fe","RUC 1790055555001"),"Quito","10% · factura a la empresa","8",c2("80%","8 de 10 comprometidos"),"$1,000 / mes",badge("Activo","ok"),'<a href="DetalleEmpresa.html">Ver grupo</a>'],
  [c2("Cooperativa Andina","RUC 0190077777001"),"Cuenca","12% · factura a la empresa · 30 días","9",c2("75%","9 de 12 comprometidos"),"$1,350 / mes",badge("Activo","ok"),'<a href="DetalleEmpresa.html">Ver grupo</a>'],
  [c2("Textiles Andinos","RUC 1890033333001"),"Ambato","10% · factura al empleado","5",c2(badge("62% · plan de activación","warn"),"5 de 8 comprometidos"),"$620 / mes",badge("Activo","ok"),'<a href="DetalleEmpresa.html">Ver grupo</a>'],
  [c2("Hotel Quinta Real","RUC 1790044444001"),"Quito","15% · factura a la empresa · 15 días","4",c2(badge("67% · plan de activación","warn"),"4 de 6 comprometidos"),"$480 / mes",badge("Inactivo","neutral"),'<a href="DetalleEmpresa.html">Ver grupo</a>'],
  [c2("Unidad Educativa San Patricio","convenio institucional"),"Valle","20% · Kids y Teens","11",c2("92%","11 de 12 comprometidos"),"$1,100 / mes",badge("Activo","ok"),'<a href="DetalleEmpresa.html">Ver grupo</a>']],sede=1,hide=(1,),wide=0,tid="empresas"),
 seg(["Grupo Nova","Banco del Valle","Colegio Los Andes","Clínica Santa Fe"],[
   two(card("Grupo Nova · consolidado", kpis([("Vinculados","17","desde ene 2026"),("Activos","14","con matrícula vigente"),("En curso","12","2 en bolsa sin curso"),("Finalizados","3","1 rematriculado")])+kv(("Asistencia promedio","91%"),("Aprobación","12 de 12 módulos cerrados"),("Rematrícula","9 de 12 que terminaron (75%)"),("Saldo","$1,200 · factura 000021102 · vence 11 nov"))+hbars([("Business one to one · L. Vega",8),("Business grupal · Ma-Ju 07:00",6),("Adults B2 virtual",3)],unit="")+row(btn("Exportar PDF"),btn("Enviar estado de cuenta"),btn("Ver grupo","DetalleEmpresa.html"))),
       card("Convenio · paga la empresa", kv(("Descuento","15% sobre el course fee · lo edita solo Dirección Comercial; un cambio aplica a las matrículas nuevas"),("Factura global","000021102 · $1,200 · crédito 30 días · vence 11 nov · "+badge("Por cobrar","warn")),("Facturas individuales","a cada estudiante en $0 (por validar con el contador)"),("Contacto","RR. HH. · rrhh@gruponova.ejemplo.com"),("Vigencia","ene – dic 2026"),("Reporte mensual","asistencia, avance y aprobación por persona · se envía el 1 de cada mes"))
         +row(only("ADM,GER,DIR",btn("Editar descuento del convenio"),True),btn("Conciliar pago de la empresa"),btn("Ver factura global","DetalleFactura.html")))),
   two(card("Banco del Valle · consolidado", kpis([("Vinculados","12",""),("Activos","12",""),("En curso","12",""),("Finalizados","0","")])+kv(("Asistencia promedio","87%"),("Aprobación","8 de 9 módulos cerrados"),("Rematrícula","6 de 8 que terminaron (75%)"),("Saldo","$0 · factura al empleado"))+hbars([("Adults B1 virtual · Lu-Ju 19:00",7),("Adults A2 virtual · Ma-Ju 20:00",5)],unit="")+row(btn("Exportar PDF"),btn("Enviar estado de cuenta"),btn("Ver grupo","DetalleEmpresa.html"))),
       card("Alianza · paga el estudiante", kv(("Descuento","10% sobre el course fee · lo edita solo Dirección Comercial"),("Factura","normal al estudiante, con el descuento · la empresa no paga"),("Contacto","Talento Humano · th@bancodelvalle.ejemplo.com"),("Vigencia","mar 2026 – feb 2027"),("Reporte mensual","solo asistencia y avance; sin datos de pago")))),
   two(card("Colegio Los Andes · consolidado", kpis([("Vinculados","9",""),("Activos","6",""),("En curso","6",""),("Finalizados","3","")])+kv(("Asistencia promedio","94%"),("Aprobación","3 de 3 módulos cerrados"),("Rematrícula","5 de 6 (83%)"),("Saldo","$720 · factura 000021110 · vence 30 oct"))+hbars([("Teens A2 presencial · Vi 15:00",6)],unit="")+row(btn("Exportar PDF"),btn("Enviar estado de cuenta"),btn("Ver grupo","DetalleEmpresa.html"))),
       card("Convenio", kv(("Descuento","20% · Kids y Teens"),("Factura","a la institución · crédito 15 días"),("Contacto","Vicerrectorado"),("Vigencia",badge("Por renovar · vence dic 2026","warn")),("Reporte mensual","asistencia y notas por estudiante al tutor")))),
   two(card("Clínica Santa Fe · consolidado", kpis([("Vinculados","11",""),("Activos","7","1 congelado"),("En curso","7",""),("Finalizados","3","")])+kv(("Asistencia promedio","82%"),("Aprobación","4 de 5 módulos cerrados"),("Rematrícula","3 de 4 (75%)"),("Saldo","$1,000 · factura 000021108 · vence 20 nov"))+hbars([("Adults A1 sábados · Sa 09:00",5),("Adults B1 sábados · Sa 09:00",3)],unit="")+row(btn("Exportar PDF"),btn("Enviar estado de cuenta"),btn("Ver grupo","DetalleEmpresa.html"))),
       card("Convenio", kv(("Descuento","10% sobre el course fee"),("Factura","a la empresa · crédito 30 días"),("Contacto","Administración · admin@clinicasantafe.ejemplo.com"),("Vigencia","jul 2026 – jun 2027"),("Alerta",badge("1 estudiante congelado · regresa en enero","warn")))))],label="Empresa")
 +card("Qué resuelve", li(["Ver a todos los estudiantes de una empresa juntos, aunque estén en cursos y sedes distintas","Facturar a la empresa o al empleado según el convenio","Reporte mensual para RR. HH.: asistencia, avance y aprobación por persona","Alertas: convenio por vencer, saldo de la empresa, estudiantes sin grupo"])),
 subtitle="Vista consolidada por empresa: estudiantes, cursos, facturación y convenio"),"Empresas y grupos B2B")

# Detalle de empresa B2B (Ver grupo) y alta de empresa con convenio (Configuración → Empresas y convenios)
page("DetalleEmpresa.html","Detalle de empresa",shell("Grupo Nova","Empresas",
 hero([("RUC","1790012345001"),("Sede","Ambato"),("Convenio","15% · todos los programas"),("Factura a","la empresa · crédito 30 días"),("Contacto","RR. HH. · rrhh@gruponova.ejemplo"),("Vigencia","hasta dic 2027")],
   btn("Exportar PDF")+btn("Enviar estado de cuenta")+btn("Matricular empleado","NuevaVenta.html",True),
   tag='<span class="hero-code">B2B</span>'+badge("Activo","ok")+badge("Ambato","navy")),
 kpis([("Estudiantes","17","14 activos · 3 terminaron"),("Asistencia promedio","91%","meta 85%"),("Aprobación","12 de 12","módulos cerrados"),("Saldo de la empresa","$1,200","factura 000021102 · vence 11 nov")]),
 card("Estudiantes del grupo", filters(search("Buscar","Nombre o curso",w="220px"),sel("Estado",["Todos","En curso","Terminó"],w="140px"))
  +table(["Estudiante","Curso","Profesor","Asistencia","Estado","Acción"],[
   [c2('<a href="Ficha360.html">Ricardo Almeida</a>',"Gerente comercial"),c2("Business · one to one","0001-2026-0810 · Teams · 40 h"),"L. Vega","96%",badge("En curso","navy"),'<a href="Ficha360.html">Ver ficha</a>'],
   [c2('<a href="Ficha360.html">Carolina Benítez</a>',"Jefa de finanzas"),c2("Business grupal","0001-2026-0608 · Ma-Ju 07:00–08:30"),"M. Castro","90%",badge("En curso","navy"),'<a href="Ficha360.html">Ver ficha</a>'],
   [c2('<a href="Ficha360.html">Jorge Paredes</a>',"Analista"),c2("Business grupal","0001-2026-0608 · Ma-Ju 07:00–08:30"),"M. Castro","88%",badge("En curso","navy"),'<a href="Ficha360.html">Ver ficha</a>'],
   [c2('<a href="Ficha360.html">Natalia Cruz</a>',"Coordinadora de logística"),c2("Adults B2 Virtual · módulo 11","0001-2026-0790 · one to one reducido · lunes 15:00"),"L. Vega","92%",badge("En curso","navy"),'<a href="Ficha360.html">Ver ficha</a>'],
   [c2('<a href="Ficha360.html">Esteban Vaca</a>',"Supervisor de planta"),c2("Business grupal","0001-2026-0608 · Ma-Ju 07:00–08:30"),"M. Castro","72%",badge("Riesgo asistencia","bad"),'<a href="Ficha360.html">Ver ficha</a>'],
   [c2('<a href="Ficha360.html">Paola Ruiz</a>',"Asistente de gerencia"),c2("Adults B1+ · módulo 10","terminó en sep · nota 8.6"),"P. Gómez","94%",badge("Terminó","neutral"),'<a href="Ficha360.html">Ver ficha</a>']],wide=0)),
 two(card("Facturación a la empresa", table(["Factura","Concepto","Total","Estado","Acción"],[[c2("000021102","12 oct · crédito 30 días"),"Octubre · 14 estudiantes","$1,200.00",badge("Por vencer · 11 nov","warn"),'<a href="DetalleFactura.html">Ver</a>'],[c2("000021088","sin estudiantes asignados"),"Business one to one · paquete 40 h","$1,200.00",badge("Sin vincular","bad"),'<a href="Facturas.html">Vincular</a>'],[c2("000021041","12 sep"),"Septiembre · 15 estudiantes","$1,600.00",badge("Pagada","ok"),'<a href="DetalleFactura.html">Ver</a>']],wide=0)),
     card("Reporte mensual para RR. HH.", kv(("Incluye","asistencia, avance y aprobación por persona"),("Se envía","el día 1 de cada mes a rrhh@gruponova.ejemplo"),("Alertas","1 estudiante con asistencia < 75%"),("Convenio","se renueva en dic 2027 · aviso 60 días antes"))+row(btn("Exportar PDF"),btn("Editar convenio","NuevaEmpresa.html")))),
 two(card("Condiciones comerciales e historial", table(["Desde","Programa contratado","Condición"],[["ene 2026","Business grupal · Ambato","15% · factura a la empresa · 30 días"],["mar 2026","One to one Business · 40 h","precio especial $22/h"],["sep 2026","Adults virtual para empleados","10% · factura al empleado"]])),
     card("Ventas, facturación y pagos por período", filters(sel("Período",["Este año","Este mes","2025"],w="130px",col=False))+kv(("Vendido","$14,400 · servicios educativos"),("Facturado","$15,100"),("Cobrado","$13,900"),("Pendiente","$1,200"))+row(btn("Ver detalle")))),
 subtitle="Todos los estudiantes de la empresa juntos, aunque estén en cursos y sedes distintas"),"Detalle de empresa B2B")

page("NuevaEmpresa.html","Nueva empresa",shell("Nueva empresa y convenio","Empresas",
 form(title="Datos de la empresa", fields=[("Razón social","Ej. Clínica Santa Fe S.A.",'text',None,True),("RUC","",'text',None,True,"13 dígitos · se valida en el SRI"),("Dirección fiscal","",'text',None,True,"Para la factura electrónica"),("Sede que la atiende","Quito",'select',["Quito","Valle","Ambato"],True),("Contacto de RR. HH.","",'text',None,True),("Email de RR. HH.","",'email',None,True,"Recibe el reporte mensual"),("Teléfono","",'tel')]),
 form(title="Convenio", fields=[("Descuento del convenio (%)","10",'number',None,True,"Se aplica como motivo 'Convenio empresa' en la matrícula"),("¿Quién paga?","La empresa",'select',["La empresa","El empleado"],True,"Define a quién se emite la factura"),("Crédito","30 días",'select',["Contado","15 días","30 días"],True),("Programas incluidos","Todos",'select',["Todos","Adults (ESL)","Business English","Kids y Teens"],True),("Vigencia desde","",'date',None,True),("Vigencia hasta","",'date',None,True,"Aviso automático 60 días antes"),("Convenio firmado","",'file',None,True,"PDF firmado por ambas partes")]),
 foot(btn("Guardar empresa",None,True,"La empresa y su convenio quedan activos: aparecen en '¿Paga la empresa?' y 'Facturar a' de Nueva matrícula, y en la vista B2B. "+AUDIT,"DetalleEmpresa.html",save="empresas"),btn("Cancelar","Empresas.html")),
 subtitle="El convenio se ofrece en la matrícula y alimenta la vista B2B"),"Nueva empresa y convenio")

# ===== Tienda en línea (WooCommerce) · pedidos, SLA, incidencias =====
WOO="https://cambridgesol.edu.ec/tienda-virtual-cambridge-sol/"
VPED='<a href="DetallePedido.html">Ver</a>'
pedidos_tbl=table(["Pedido","Sede","Cliente","Producto","Pago (Nuvei)","Recibido","Etapa","SLA","Acción"],[
 [c2("#WC-10482","hoy 09:12 · tienda en línea"),"Quito",c2("Lorena Paz","099 000 0201 · l.paz@ejemplo.com"),"Mock Test Internacional · B2","$45.00 · aprobado","hace 2 h","Por validar",badge("Validar antes de 13:12","warn"),VPED],
 [c2("#WC-10481","hoy 08:40"),"Valle",c2("Grupo Nova · RR. HH.","empresa · 3 traducciones"),"Traducción · 12 páginas","$180.00 · aprobado","hace 3 h","Validado · registrar factura",badge("Contactar antes de mañana 08:40","warn"),VPED],
 [c2("#WC-10479","ayer 17:05"),"Quito",c2("Esteban Ruiz","099 000 0203"),"TOEFL ITP","$60.00 · aprobado","hace 20 h","Contactado · agendado",badge("Al día","ok"),VPED],
 [c2("#WC-10477","ayer 11:30"),"Ambato",c2("Daniela Cruz","099 000 0204"),"SIELE Global","$155.00 · aprobado","hace 26 h","Facturado · servicio en gestión",badge("Al día","ok"),VPED],
 [c2("#WC-10475","20 oct"),"Quito",c2("Marco Vinueza","099 000 0205"),"Mock Test Internacional · C1","$45.00 · rechazado en Nuvei","3 días","Cancelado · llamar para recuperar",badge("Recuperación pendiente","bad"),VPED],
 [c2("#WC-10474","20 oct"),"Valle",c2("Sin datos de contacto","pedido abandonado en checkout"),"Traducción · 3 páginas","sin pago","3 días","Abandonado",badge("Sin datos · no recuperable","neutral"),"—"],
 [c2("#WC-10470","19 oct"),"Quito",c2("Ana Lucía Torres","099 000 0207"),"Mock Test Internacional · B1","$45.00 · aprobado","4 días","Incidencia · pedido duplicado",badge("Resolver antes de 48 h","bad"),VPED],
 [c2("#WC-10466","17 oct"),"Ambato",c2("Jorge Salazar","099 000 0208"),"Traducción · 4 páginas","$60.00 · aprobado","6 días","Entregado",badge("Cerrado · 2 días laborables","ok"),VPED]],sede=1,hide=(1,),wide=0,tid="pedidos")
plantillas_correo=table(["Producto","Asunto del correo","Qué explica","Acción"],[
 [c2("Mock Test Internacional","Cambridge · presencial"),"Confirmación de proceso para tu Mock Test Internacional","Pago → contacto en 24 h → fecha con 15 días de anticipación → respaldo de inscripción → horarios 3 días antes (disponibilidad todo el día)",btn("Enviar correo informativo")],
 [c2("Traducciones","PDF por correo"),"Confirmación de proceso de entrega de traducción","Hasta 4 páginas: 3 días laborables; más de 5 páginas: proporcional; urgentes con recargo; adjuntar documento a infoquito@…",btn("Enviar correo informativo")],
 [c2("SIELE y TOEFL ITP","presenciales en el instituto"),"Confirmación de proceso para tu examen internacional","Inscripción con 15 días de anticipación · horarios flexibles · TOEFL: certificado físico en 1 semana · SIELE: certificado digital, validez 5 años",btn("Enviar correo informativo")]],wide=0)
incidencias_tbl=table(["Incidencia","Pedido","Tipo","Reportada","Plazo (48 h)","Estado","Acción"],[
 [c2("INC-031","Ana Lucía Torres pagó dos veces el mismo Mock Test"),"#WC-10470","Duplicación de pedido","19 oct 10:20",badge("Vencido · 2 días","bad"),"Notificada a Dir. Administrativa",btn("Resolver incidencia")],
 [c2("INC-030","Pago aprobado en Nuvei pero el pedido quedó 'Pendiente' en WooCommerce"),"#WC-10468","Pago no se registra","18 oct 15:00",badge("Resuelta en 6 h","ok"),"Cerrada",'<a href="Pedidos.html">Ver</a>'],
 [c2("INC-029","Cliente no responde a WhatsApp, correo ni llamada"),"#WC-10461","Cliente no responde","16 oct",badge("Resuelta · 3 intentos","ok"),"Cerrada · reembolso",'<a href="Pedidos.html">Ver</a>'],
 [c2("INC-028","Precio del TOEFL en la tienda distinto al catálogo"),"#WC-10455","Error en precio","14 oct",badge("Resuelta en 20 h","ok"),"Cerrada · precio corregido",'<a href="Pedidos.html">Ver</a>']],wide=0)
page("DetallePedido.html","Detalle pedido",shell("Pedido #WC-10482 · Mock Test Internacional B2","Tienda en línea",
 hero([("Cliente","Lorena Paz · 099 000 0201 · l.paz@ejemplo.com"),("Producto","Mock Test Internacional · B2"),("Pago","$45.00 · aprobado en Nuvei · 09:12"),("Recibido","hoy 09:12 · tienda en línea"),("Sede","Quito"),("Asignado a","Secretaría Académica Quito")],
  btn("Validar pedido",None,True)+btn("Marcar contactado")+more_menu(btn("Enviar correo informativo")+btn("Registrar incidencia")+btn("Llamar para recuperar venta")+btn("Abrir en WooCommerce",WOO)),
  tag='<span class="hero-code">#WC-10482</span>'+badge("Por validar · vence 13:12","warn")+badge("Quito","navy")),
 two(card("Seguimiento del pedido", flow([("Recepción automática","WooCommerce crea el pedido y avisa por correo a Secretaría Académica","máx. 4 h laborales para revisar","done"),("Validación","Pago aprobado en Nuvei (sin rechazo), datos del cliente, producto, correo y teléfono; estado Pagado/Completado","máx. 12 h","done"),("Registro interno","La factura se registra en la plataforma (hoy TeamDesk) según el proceso de ingreso de facturas","","now"),("Contacto con el cliente","WhatsApp, correo o llamada: explicar pasos y agendar el servicio","máx. 24 h",""),("Gestión del servicio","Según el producto: Mock Test, traducción, SIELE/TOEFL o derivación a Books and Bits","",""),("Cierre y seguimiento","Entrega del servicio; reporte semanal a Dirección Administrativa","","")])+kv(("Etapa actual","Validación · lleva 2 h de las 12 h"),("Siguiente","contacto con el cliente antes de mañana 09:12"))),
     card("Historial", table(["Cuándo","Quién","Qué pasó"],[["hoy 09:12","WooCommerce","Pedido creado · pago aprobado en Nuvei (lote 44812)"],["hoy 09:13","Sistema","Correo de aviso a Secretaría Académica Quito"],["hoy 09:20","Secretaría","Pedido abierto · revisión iniciada"],["—","—","Pendiente: validar datos y registrar factura"]],wide=2)
       +kv(("Correo automático al cliente","Confirmación de proceso para tu Mock Test Internacional · enviado 09:12"),("Factura","por registrar al validar")))),
 subtitle="Cada pedido tiene su propio seguimiento con los plazos del procedimiento (4 h, 12 h, 24 h)"),"Detalle de pedido de la tienda en línea")
page("Pedidos.html","Tienda en línea",shell("Tienda en línea · pedidos WooCommerce","Tienda en línea",
 kpis([("Pedidos en la lista",agg("count","pedidos"),"tienda cambridgesol.edu.ec"),("Por validar",agg("count:Etapa=Por validar","pedidos"),"revisar antes de 4 h"),("En gestión",agg("count:Etapa=gestión","pedidos"),"validados o contactados"),("Cancelados",agg("count:Etapa=Cancelado","pedidos"),"meta < 5% · llamar para recuperar"),("Entregados",agg("pct:Etapa=Entregado","pedidos"),"de la lista")]),
 tabs(["Pedidos","Incidencias","Correos al cliente","Certificaciones internacionales","Control semanal"],"Pedidos",counts={"Pedidos":8,"Incidencias":4},panels={
  "Pedidos": filters(search("Buscar","Nº de pedido, cliente o producto",w="260px"),sel("Período",PERIODOS,w="150px",col="@Pedido"),sel("Etapa",["Todas","Por validar","Validado · registrar factura","Contactado · agendado","Facturado · servicio en gestión","Entregado","Cancelado · llamar para recuperar","Abandonado","Incidencia · pedido duplicado"],w="220px"),sel("Producto",["Todos","Mock Test Internacional","Traducción","TOEFL ITP","SIELE Global"],w="180px",col="Producto"),dates(),actions='<span class="result-count" aria-live="polite"></span>'+btn("Sincronizar pedidos",None,False,"Se traen los pedidos nuevos y cambios de estado de WooCommerce y el resultado del pago en Nuvei."))
   +pedidos_tbl+pager(sv(23,12,6,5))
   +two(card("Pedido #WC-10482 · qué sigue", kv(("Cliente","Lorena Paz · 099 000 0201 · l.paz@ejemplo.com"),("Producto","Mock Test Internacional · B2 · $45.00"),("Pago","Aprobado en Nuvei · 09:12 · sin rechazo"),("Recibido","hoy 09:12 · revisar antes de 13:12"),("Asignado a","Secretaría Académica Quito"))+flow([("Validar pedido","pago, datos, producto","","now"),("Registrar factura","","",""),("Contactar y agendar","antes de mañana 09:12","",""),("Enviar correo informativo","plantilla Mock Test","","")])+row(btn("Validar pedido",None,True),btn("Registrar factura","Facturas.html"),btn("Marcar contactado"),btn("Enviar correo informativo"),btn("Registrar incidencia"))),
        card("Pedidos cancelados · recuperar la venta", kv(("Regla","si hay datos del cliente, llamar para conocer el inconveniente e intentar recuperar la venta"),("Hoy","1 cancelado con datos (Marco Vinueza · pago rechazado en Nuvei)"),("Guion","confirmar el rechazo, ofrecer transferencia o pago en sede, registrar el resultado"))+row(btn("Llamar para recuperar venta",None,True),btn("Marcar como perdido",None,False,"El pedido queda como perdido con el motivo registrado; cuenta en el indicador de abandonados.")))),
  "Incidencias": filters(sel("Tipo",["Todos","Pago no se registra","Cliente no responde","Error en producto","Error en precio","Duplicación de pedido"],w="200px"),sel("Estado",["Todos","Abierta","Vencida","Cerrada"],w="130px",col=False),actions=btn("Registrar incidencia",None,True))+incidencias_tbl+kv(("Regla","toda incidencia se registra, se notifica a Dirección Administrativa y se resuelve en máximo 48 h")),
  "Correos al cliente": plantillas_correo+kv(("Firma","Secretaría Académica · infoquito@cambridgesol.edu.ec · Secretarías Quito, Valle de los Chillos y Ambato"),("Cuándo","al validar el pedido; el correo queda registrado en el historial del cliente")),
  "Certificaciones internacionales": card("Cambridge, Oxford y Anglia · se compran en Books and Bits", kv(("Dónde","exams.booksandbits.ec/csol (URL exclusiva para Cambridge)"),("Quién gestiona","Books and Bits: transacción, información, citas y todo lo del servicio"),("Qué recibimos","correo de confirmación por cada registro y un cierre diario de registros"),("En la plataforma","los registros del cierre diario se cargan como candidatos en Exámenes internacionales"))+row(btn("Abrir Books and Bits","https://exams.booksandbits.ec/csol",True),btn("Ver candidatos","ExamenesInternacionales.html"),btn("Cargar cierre diario",None,False,"Se carga el correo de cierre diario de Books and Bits y se crean o actualizan los candidatos en Exámenes internacionales."))),
  "Control semanal": two(card("Semana 20–24 oct", kv(("Pedidos","23"),("Tiempo promedio de respuesta","9 h (meta < 24 h)"),("Sin gestionar","2"),("Cancelados","2 · 1 recuperable"),("Incidencias abiertas","1 vencida"))+row(btn("Enviar reporte a Dirección Administrativa",None,True),btn("Exportar PDF"))),
     card("Indicadores", hbars([("Contacto en menos de 24 h",96),("Atendidos correctamente (meta 99%)",96),("Abandonados (meta < 5%)",9),("Conversión tienda (visitas → pedido)",3)],unit=""))),
 }),
 actions=btn("Abrir la tienda (WooCommerce)",WOO,True)+btn("Ver en Books and Bits","https://exams.booksandbits.ec/csol"),
 subtitle="Procedimiento de pedidos de la tienda virtual: validación, registro, contacto en 24 h, servicio, incidencias y reporte semanal"),"Tienda en línea · pedidos WooCommerce")

# 2 Home

# ===== Inicio (dashboard de bienvenida, adaptado de la referencia del cliente, 16 nov) =====
_HM_COL={"navy":"#1D3F8F","red":"#C8202F","ok":"#1F7A4D","sky":"#2E8BC9","warn":"#B7791F"}
def _spark(vals,col,w=120,h=42):
    mn,mx=min(vals),max(vals); rg=(mx-mn) or 1
    pts=[(round(i*(w/(len(vals)-1)),1),round(h-4-(v-mn)/rg*(h-10),1)) for i,v in enumerate(vals)]
    line=" ".join(f"{x},{y}" for x,y in pts)
    area=f"0,{h} "+line+f" {w},{h}"
    return (f'<svg class="hm-spark" viewBox="0 0 {w} {h}" aria-hidden="true"><polygon points="{area}" fill="{col}" fill-opacity=".12"/>'
            f'<polyline points="{line}" fill="none" stroke="{col}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/></svg>')
def _hm_kpi(icon,col,value,label,trend,trend_kind,series):
    c=_HM_COL[col]
    return (f'<div class="hm-kpi"><span class="hm-ico" style="--c:{c}">{ico(icon,"hm-ico-i")}</span>'
            f'<div class="hm-kv"><b>{value}</b><span>{label}</span><em class="hm-trend {trend_kind}">{trend}</em></div>{_spark(series,c)}</div>')
def _hm_task(icon,col,title,detail,state,kind,href):
    c=_HM_COL[col]
    return (f'<li><span class="hm-ico sm" style="--c:{c}">{ico(icon,"hm-ico-i")}</span>'
            f'<span class="hm-tt"><a href="{href}">{title}</a><small>{detail}</small></span>'
            f'<span class="hm-pill {kind}">{state}</span><a href="{href}" class="row-go" aria-label="Abrir: {title}"><span class="chev" aria-hidden="true"></span></a></li>')
def _hm_line(labels,vals,rid,hidden=False):
    W,H,L,B=640,280,40,30; mx=-(-max(vals)*1.15//10)*10; n=len(vals)
    xs=[L+i*((W-L-24)/(n-1)) for i in range(n)]; ys=[H-B-(v/mx)*(H-B-24) for v in vals]
    pts=" ".join(f"{x:.0f},{y:.0f}" for x,y in zip(xs,ys)); area=f"{xs[0]:.0f},{H-B} {pts} {xs[-1]:.0f},{H-B}"
    grid="".join(f'<line x1="{L}" x2="{W-12}" y1="{H-B-(H-B-24)*f:.0f}" y2="{H-B-(H-B-24)*f:.0f}" stroke="var(--line)"/><text x="{L-8}" y="{H-B-(H-B-24)*f+4:.0f}" text-anchor="end">{round(mx*f)}</text>' for f in (0,.5,1))
    step=max(1,n//6)
    ax="".join(f'<text x="{x:.0f}" y="{H-8}" text-anchor="middle">{l}</text>' for i,(x,l) in enumerate(zip(xs,labels)) if i%step==0 or i==n-1)
    dots="".join(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="3.5" fill="#fff" stroke="#1D3F8F" stroke-width="2"><title>{l}: {v}</title></circle>' for x,y,l,v in zip(xs,ys,labels,vals))
    ex,ey=xs[-1],ys[-1]
    tip=f'<g><rect x="{ex-20:.0f}" y="{ey-34:.0f}" width="40" height="22" rx="11" fill="#1D3F8F"/><text x="{ex:.0f}" y="{ey-19:.0f}" text-anchor="middle" fill="#fff" font-weight="600" font-size="12">{vals[-1]}</text></g>'
    return (f'<svg class="hm-line" data-range="{rid}"{" hidden" if hidden else ""} viewBox="0 0 {W} {H}" role="img" aria-label="Matrículas por mes, último valor {vals[-1]}">{grid}'
            f'<polygon points="{area}" fill="#1D3F8F" fill-opacity=".08"/><polyline points="{pts}" fill="none" stroke="#1D3F8F" stroke-width="2.5" stroke-linejoin="round"/>{dots}{tip}{ax}</svg>')
_HM_SKYLINE=('<svg class="hm-sky" viewBox="0 0 420 160" aria-hidden="true"><g fill="#fff" fill-opacity=".14">'
  '<rect x="10" y="96" width="46" height="64"/><rect x="62" y="70" width="34" height="90"/><polygon points="62,70 79,48 96,70"/>'
  '<rect x="104" y="84" width="58" height="76"/><path d="M104 84 Q133 50 162 84Z"/><rect x="170" y="104" width="40" height="56"/>'
  '<rect x="222" y="26" width="30" height="134"/><polygon points="222,26 237,0 252,26"/><circle cx="237" cy="46" r="9" fill="#10214A" fill-opacity=".6"/>'
  '<rect x="260" y="92" width="62" height="68"/><rect x="330" y="78" width="36" height="82"/><polygon points="330,78 348,58 366,78"/><rect x="372" y="108" width="44" height="52"/></g>'
  '<g fill="#fff" fill-opacity=".22"><rect x="70" y="84" width="6" height="10"/><rect x="82" y="84" width="6" height="10"/><rect x="114" y="100" width="8" height="12"/><rect x="128" y="100" width="8" height="12"/><rect x="142" y="100" width="8" height="12"/><rect x="232" y="70" width="10" height="14"/><rect x="232" y="94" width="10" height="14"/><rect x="272" y="104" width="8" height="12"/><rect x="288" y="104" width="8" height="12"/><rect x="304" y="104" width="8" height="12"/></g></svg>')
_HM_CAP=('<svg class="hm-cap" viewBox="0 0 160 120" aria-hidden="true"><polygon points="80,18 150,46 80,74 10,46" fill="#fff" fill-opacity=".9"/>'
  '<path d="M38 58v26c0 10 19 18 42 18s42-8 42-18V58L80 74Z" fill="#fff" fill-opacity=".55"/><line x1="140" y1="50" x2="140" y2="86" stroke="#F6C21C" stroke-width="4"/><circle cx="140" cy="90" r="6" fill="#F6C21C"/>'
  '<g transform="translate(14 92)"><rect width="34" height="5" fill="#C8202F"/><rect y="7" width="34" height="5" fill="#fff"/><rect y="14" width="34" height="5" fill="#8FB0F5"/></g></svg>')
_HM_SERIES={"6M":(["May","Jun","Jul","Ago","Sep","Oct"],[58,61,55,64,70,76]),
 "12M":(["Nov","Dic","Ene","Feb","Mar","Abr","May","Jun","Jul","Ago","Sep","Oct"],[49,38,44,60,66,63,58,61,55,64,70,76]),
 "24M":(["N24","E25","M25","M25","J25","S25","N25","E26","M26","M26","J26","S26"],[44,40,52,57,55,61,49,44,66,58,55,70])}
def home_admin():
    hero=('<section class="hm-hero"><div class="hm-photo" aria-hidden="true"></div><div class="hm-hero-tx"><h2>¡Hola, <span data-hm-name>Estefanía</span>!</h2>'
      '<p>Esto es lo que pasa hoy en tus sedes.</p><span class="hm-date">'+ico("cal","hm-ico-i")+'Vie, 23 de oct. 2026</span></div>'
      +only(COMERCIAL,'<a href="NuevaVenta.html" class="btn hm-cta">Nueva matrícula</a>',True)+'</section>')
    kp=('<div class="hm-kpis">'
      +_hm_kpi("users","navy",sv(812,420,230,162),"Estudiantes activos","↑ 3,2 %","up",[760,772,781,790,801,812])
      +_hm_kpi("trend","red",sv(76,40,22,14),"Ventas del mes · meta 70","↑ 5,1 %","up",[58,61,55,64,70,76])
      +_hm_kpi("coin","ok",sv("$31,200","$16,900","$9,100","$5,200"),"Cobrado del mes","↑ 7,1 %","up",[24,26,25,28,29,31.2])
      +_hm_kpi("grad","sky",sv("82%","85%","80%","76%"),"Ocupación de cursos","↑ 2,3 %","up",[74,76,79,78,80,82])
      +_hm_kpi("alert","warn",sv("$12,450","$6,200","$4,100","$2,150"),"Matrículas con saldo","↑ 4,8 %","down",[10.1,10.8,11.2,11.6,11.9,12.45])
      +'</div>')
    tasks_html=('<section class="card hm-card"><div class="card-head"><h2>'+ico("spark","hm-ico-h")+'¿Qué tengo pendiente hoy?</h2><a href="Notificaciones.html" class="row-link">Ver todo <span class="chev" aria-hidden="true"></span></a></div><ul class="hm-tasks">'
      +_hm_task("shield","warn","Aprobar descuento de 42% · Gabriela Núñez","pedido por Carla M. ayer · supera el límite de 10%","Espera tu decisión","warn","Aprobaciones.html")
      +_hm_task("receipt","navy","Revisar la payment sheet de octubre","3 alertas: diferencia de $26 y una factura sin sesiones","Pendiente","warn","PaymentSheet.html")
      +_hm_task("coin","ok","Cobrar $12,450 en matrículas con saldo","el 60% en 4 cursos que terminan en noviembre","Por vencer","warn","Facturas.html")
      +_hm_task("alert","red","Ambato sin matrículas nuevas hace 2 semanas","2 cursos por abrir con menos de 5 inscritos","Requiere acción","bad","Cursos.html")
      +'</ul></section>')
    seg='<div class="hm-seg" role="group" aria-label="Rango">'+"".join(f'<button type="button" data-hm-range="{k}" aria-pressed="{"true" if k=="6M" else "false"}">{k}</button>' for k in _HM_SERIES)+'</div>'
    chart=('<section class="card hm-card"><div class="card-head"><h2>'+ico("chart","hm-ico-h")+'Matrículas por mes · niveles</h2>'+seg+'</div>'
      +"".join(_hm_line(l,v,k,hidden=k!="6M") for k,(l,v) in _HM_SERIES.items())+'</section>')
    bars="".join(f'<div class="hm-bar"><span>{n}</span><div class="hm-track"><i style="width:{v}%;background:{c}"></i></div><b>{v}%</b></div>' for n,v,c in (("Adults",58,"#1D3F8F"),("Teens",24,"#2E8BC9"),("Kids",18,"#C8202F")))
    bars2="".join(f'<div class="hm-bar"><span>{n}</span><div class="hm-track"><i style="width:{v}%;background:{c}"></i></div><b>{v}%</b></div>' for n,v,c in (("Presencial",63,"#1D3F8F"),("Virtual",37,"#8FB0F5")))
    mix=('<section class="card hm-card"><div class="card-head"><h2>'+ico("grid","hm-ico-h")+'Mix del mes</h2></div><div class="hm-bars">'+bars+'</div><div class="hm-bars hm-sep">'+bars2+'</div></section>')
    grow=('<section class="card hm-card hm-grow">'+ico("trend","hm-ico-big")+'<b>+12 %</b><span>matrículas vs. mes anterior</span><small>mejor mes del año</small></section>')
    promo=('<section class="hm-promo"><img class="hm-stud" src="assets/home-estudiante.jpg" alt=""><div class="hm-promo-tx"><h2>Octubre va 9 % sobre la meta</h2><p>Quito y Valle lideran. Ambato necesita apoyo para abrir sus 2 cursos.</p>'
      '<a href="TableroComercial.html" class="btn hm-cta">Ver tablero comercial</a></div></section>')
    return ('<div class="hm">'+hero+only("ADM,GER,DIR,SUC",kp+'<div class="hm-row hm-r1">'+tasks_html+chart+'</div><div class="hm-row hm-r2">'+mix+grow+promo+'</div>')+'</div>')
home=shell("Inicio","Inicio",
 home_admin(),
 only("SEC", kpis([("Estudiantes activos",sv(812,420,230,162),"en tu sede"),("Rematrículas por confirmar",sv(2,1,1,0),"pago reportado desde el portal"),("Cobrado hoy",sv("$3,160","$1,420","$980","$760"),"15 pagos · caja abierta"),("Facturas sin autorizar",sv(2,2,0,0),"1 rechazada por el SRI")]))+
 only("COO,PRO", kpis([("Cursos en curso",sv(41,22,12,7),"esta semana"),("Sesiones por confirmar",sv(3,1,1,1),"de esta semana"),("Terminados sin calificar",sv(2,1,1,0),"bloquean certificados"),("Estudiantes en riesgo",sv(14,6,5,3),"asistencia < 75%")]))+
 only("ASE", kpis([("Mis matrículas del mes",sv(14,14,0,0),"meta 12 · 117%"),("Mis leads Kommo",sv(23,23,0,0),"5 sin contactar"),("Mis matrículas con saldo",sv("$1,420","$1,420","$0","$0"),"4 estudiantes"),("Comisión estimada",sv("$338","$338","$0","$0"),"meta cumplida · ver cálculo")]))+
 only("SEC", tasks([("Rematricular a 8 estudiantes","el profesor cerró las notas de A1 Sábados; el aviso ya salió solo",badge("Listos","ok"),"Rematricula.html"),("Confirmar 2 rematrículas","Sofía Herrera reportó una transferencia desde el portal",badge("Pendiente","warn"),"Facturas.html"),("Corregir la factura 000021095","rechazada por el SRI: cédula del cliente inválida",badge("Rechazada SRI","bad"),"Facturas.html"),("Llamar por 2 cuotas vencidas","$725 en cartera · Pedro Mora y Gabriela Núñez",badge("Vencida","bad"),"Facturas.html"),("Pedir 3 libros con stock negativo","el correo de las 07:00 ya salió",badge("Stock negativo","bad"),"Inventario.html"),("Cerrar la caja de hoy","15 pagos · 1 con diferencia por revisar · las listas se arman solas",badge("Abierta","warn"),"CierreCaja.html"),("Recibir el pedido #P-041","Books & Bits · llega hoy · 12 libros para Valle",badge("En camino","navy"),"RecepcionPedido.html"),("Entregar 2 libros pendientes","y 4 matriculados llevan más de 7 días sin retirar el suyo",badge("Pendiente","warn"),"EntregasLibros.html")]))+
 only("ASE", tasks([("Contactar 5 leads de Kommo","2 llevan más de 3 días sin respuesta",badge("Sin contactar","bad"),"Leads.html"),("Seguir tu solicitud de descuento de 42%","Gabriela Núñez · espera a Dirección Comercial",badge("En revisión","info"),"SolicitudDescuento.html"),("Llamar a 4 estudiantes con saldo vencido","$1,420 en total",badge("Vencida","bad"),"Facturas.html")]))+
 only("MKT", kpis([("Leads del mes",sv(310,180,80,50),"digitales y directas · Kommo"),("Sin sede u origen",sv(4,2,1,1),"corregir en Kommo · meta 0"),("Conversión global",sv("17%","16%","19%","18%"),"ganados ÷ recibidos"),("Canales en meta",sv("9 de 14","8 de 14","9 de 14","10 de 14"),"ventas por canal frente a la meta")]))+
 only("MKT", tasks([("Corregir 4 leads sin sede u origen","sin sede no se asignan ni se miden por canal",badge("Calidad","warn"),"Leads.html"),("Revisar canales bajo 80 % de la meta","Facebook Forms y Contacto Web · octubre",badge("Bajo meta","warn"),"TableroComercial.html#tab-informe-mensual-de-sede"),("Ver el informe mensual de sede","forma de pago, embudo digital y directo, modalidad y edad",badge("Octubre","info"),"TableroComercial.html#tab-informe-mensual-de-sede")]))+
 only("COO,PRO", tasks([("Confirmar 3 sesiones de esta semana","2 de P. Gómez · Teens A2 lleva 2 días",badge("Pendiente","warn"),"Sesiones.html"),("Calificar Adults A1 Sábados","terminó hace 5 días · 14 estudiantes esperan su certificado",badge("Requiere acción","bad"),"CalificarCurso.html"),("Asignar profesor a Teens B1 Virtual","abre en 2 semanas · P. Gómez tiene horario libre",badge("Sin profesor","warn"),"Cursos.html")])),
 stack(""
     +only("COO", card("Pendientes de aprobación", li(["Tarifa de profesor fuera de tabla · coordinación","Asignación profesor sin contrato activo"])+row(btn("Ir a aprobaciones","Aprobaciones.html"))))
     +only("SEC", card("Pendientes de secretaría", li(['<a href="Facturas.html">2 rematrículas por confirmar · Sofía Herrera reportó transferencia</a>','<a href="Facturas.html">Factura 000021095 rechazada por el SRI · cédula inválida</a>','<a href="Facturas.html">Cartera vencida: 2 cuotas · $725</a>','<a href="Inventario.html">3 libros con stock negativo · correo de las 07:00 enviado</a>'])+row(btn("Ir a facturación","Facturas.html"))))
     +only("ASE", card("Mis pendientes", li(['<a href="SolicitudDescuento.html">Solicitud de descuento 42% · Gabriela Núñez · esperando a Dir. Comercial</a>',"4 matrículas con saldo vencido · llamar esta semana","Lead Kommo sin contactar: 5"])+row(btn("Ver estudiantes","Estudiantes.html"))))
     +only("PRO", card("Mis clases de hoy", li(["Adults A2 · 14:00–16:00 · Valle C-5 · 9 estudiantes","B1 Virtual · 19:00–21:00 · Zoom 2 · 12 estudiantes"])+row(btn("Registrar sesión",None,True),btn("Ver mis cursos","Cursos.html")))),
     ""),
 only("ADM,GER,DIR,SUC", ai([("Octubre va 9% sobre la meta de niveles, pero Ambato lleva 2 semanas sin matrículas nuevas y tiene 2 cursos por abrir con menos de 5 inscritos.","Ver cursos de Ambato","Cursos.html"),("Hay $12,450 en matrículas con saldo; el 60% está en 4 cursos que terminan en noviembre. Conviene cobrar antes del cierre.","Ver matrículas con saldo","Cursos.html"),("La payment sheet de octubre tiene 3 alertas: una diferencia de $26 y una factura de profesor sin sesiones registradas.","Revisar payment sheet","PaymentSheet.html"),("Stock negativo en 3 libros de cursos que ya están en curso: 4 estudiantes sin material.","Ver inventario","Inventario.html")],"Pregunta: ¿qué cursos terminan este mes con saldo pendiente?"))+
 only("COO,PRO", ai([("Hoy hay 3 sesiones sin confirmar; dos son de P. Gómez y la tercera (Teens A2, Ambato) lleva 2 días pendiente.","Confirmar sesiones","Sesiones.html"),("Adults A1 Sábados terminó hace 5 días y sigue sin calificar: 14 estudiantes esperan su certificado y no pueden matricularse en A2.","Calificar curso","DetalleCurso.html"),("Teens B1 Virtual abre en 2 semanas sin profesor. P. Gómez tiene libre Lu-Ma-Mi-Ju 17:00–19:00 y ya dicta B1.","Ver perfil de P. Gómez","FichaProfesor.html"),("4 estudiantes con asistencia menor a 60% en B1 Virtual: riesgo de perder el módulo.","Ver estudiantes del curso","DetalleCurso.html")],"Pregunta: ¿qué profesores tienen horas libres el sábado?"))+
 only("ASE", ai([("Tienes 5 leads de Kommo sin contactar desde hace más de 3 días; dos preguntaron por B1 Virtual, que abre el 3 de noviembre con 3 cupos.","Ver leads","Estudiantes.html"),("4 estudiantes tuyos tienen saldo vencido ($1,420). Dos de ellos terminan curso en noviembre.","Ver matrículas con saldo","Cursos.html"),("Tu solicitud de descuento del 42% para Gabriela Núñez sigue pendiente desde ayer; con 10% la matrícula se puede cerrar hoy.","Ver solicitud","SolicitudDescuento.html")],"Pregunta: ¿cuántos niveles me faltan para el bono del mes?")),
 subtitle="Resumen del día según tu rol")
page("Home.html","Inicio",home,"Inicio por rol")

# 3 Estudiantes
est=shell("Estudiantes","Estudiantes",
 filters(search("Buscar","Nombre, cédula o email",w="300px"),sel("Estado",["Todos","Activo","En transición","Inactivo"],w="150px"),sel("Programa",["Todos","Preescolar","Adults","Teens","Kids","Business"],w="130px"),sel("Nivel",NIVEL_FILTRO+["Kids 1","Kids 2"],w="120px"),sel("Asesor",["Todos","Carla M.","Diego R.","Sofía L."],w="130px"),sel("Vista",["Todos","Activo","Inactivo","En transición"],w="150px",col="Estado"),actions=only(COMERCIAL,btn("Nuevo estudiante",None,True),True)+only("ADM,GER,SUC,SEC",btn("Importar / Exportar"),True)+only("ADM,GER,DIR,SUC,SEC,COO",btn("Correo masivo"),True)),
 note("Las vistas guardadas reemplazan las de TeamDesk (Alumnos indexados activos / inactivos / x cruzar). Un nivel = 2 módulos; se muestra el nivel comercial y el módulo académico en curso."),
 kpis([("Estudiantes en la lista",agg("count","estudiantes"),"según filtros y sede"),("Activos",agg("count:Estado=Activo","estudiantes"),agg("pct:Estado=Activo","estudiantes")+" de la lista"),("En transición",agg("count:Estado=En transición","estudiantes"),"terminaron un módulo y aún no empiezan el siguiente"),("Inactivos",agg("count:Estado=Inactivo","estudiantes"),"sin matrícula vigente"),("Asesores",agg("distinct:Asesor","estudiantes"),"con estudiantes en la lista")]),
 ltable("estudiantes",["Nombre","Cédula","Sede","Programa","Nivel","Asesor","Estado","Acción"],[
  [c2("María Andrade","1712345678 · Quito · English for Adults · asesor Carla M."),"1712345678","Quito","Adults","B1 · módulo 7","Carla M.",badge("Activo","ok"),'<a href="Ficha360.html">Ver ficha</a>'],
  [c2("Juan Pérez","1723456789 · Valle · English for Adults · asesor Diego R."),"1723456789","Valle","Adults","A2 · módulo 4","Diego R.",badge("En transición","warn"),'<a href="Ficha360.html">Ver ficha</a>'],
  [c2("Luis Torres","1834567890 · Ambato · English for Adults · asesor Sofía L."),"1834567890","Ambato","Adults","A1 · módulo 1","Sofía L.",badge("Inactivo","neutral"),'<a href="Ficha360.html">Ver ficha</a>'],
  [c2("Ana Ruiz (menor)","1745678901 · Quito · English for Kids · asesor Carla M."),"1745678901","Quito","Kids","Kids 2","Carla M.",badge("Activo","ok"),'<a href="Ficha360.html">Ver ficha</a>'],
  [c2("Pedro Mora","1756789012 · Valle · English for Adults · asesor Diego R."),"1756789012","Valle","Adults","B1 · módulo 7","Diego R.",badge("Activo","ok"),'<a href="Ficha360.html">Ver ficha</a>'],
  [c2("Camila Sánchez","1867890123 · Ambato · English for Teens · asesor Sofía L."),"1867890123","Ambato","Teens","A2 · módulo 5","Sofía L.",badge("Activo","ok"),'<a href="Ficha360.html">Ver ficha</a>'],
  [c2("Diego Vargas (menor)","1778901234 · Valle · English for Kids · asesor Diego R."),"1778901234","Valle","Kids","Kids 1","Diego R.",badge("Activo","ok"),'<a href="Ficha360.html">Ver ficha</a>'],
  [c2("Valeria Cedeño","1789012345 · Quito · English for Adults · asesor Carla M."),"1789012345","Quito","Adults","B2 · módulo 11","Carla M.",badge("Activo","ok"),'<a href="Ficha360.html">Ver ficha</a>'],
  [c2("Mateo Salazar (menor)","1890123456 · Ambato · English for Teens · asesor Sofía L."),"1890123456","Ambato","Teens","A1 · módulo 2","Sofía L.",badge("En transición","warn"),'<a href="Ficha360.html">Ver ficha</a>'],
  [c2("Gabriela Núñez","1701234567 · Quito · English for Adults · asesor Carla M."),"1701234567","Quito","Adults","A2 · módulo 4","Carla M.",badge("En transición","warn"),'<a href="Ficha360.html">Ver ficha</a>'],
  [c2("Joaquín Vivar","1750112233 · Valle · English for Teens · asesor Diego R."),"1750112233","Valle","Teens","A2 · módulo 3","Diego R.",badge("Activo","ok"),'<a href="Ficha360.html">Ver ficha</a>'],
  [c2("Emma Toro (menor)","1755667788 · Quito · Cambridge Eaglets · asesor Carla M."),"1755667788","Quito","Preescolar","Eaglets 1","Carla M.",badge("Activo","ok"),'<a href="Ficha360.html">Ver ficha</a>'],
  [c2("Daniela Cruz","0104455667 · Cuenca · English for Adults · asesor Ana P."),"0104455667","Cuenca","Adults","B1 · módulo 7","Ana P.",badge("Activo","ok"),'<a href="Ficha360.html">Ver ficha</a>'],
  [c2("Renata Vallejo","1723344556 · Valle · English for Adults · asesor Diego R."),"1723344556","Valle","Adults","A1 · módulo 1","Diego R.",badge("Activo","ok"),'<a href="Ficha360.html">Ver ficha</a>'],
  [c2("Dana Pérez","1809988776 · Ambato · Tailored one to one · asesor Sofía L."),"1809988776","Ambato","Tailored","20 horas","Sofía L.",badge("Activo","ok"),'<a href="Ficha360.html">Ver ficha</a>'],
  [c2("Carlos Guamán","1766554433 · Quito · English for Adults · asesor Carla M."),"1766554433","Quito","Adults","B1 · módulo 8","Carla M.",badge("Inactivo","neutral"),'<a href="Ficha360.html">Ver ficha</a>']],sede=2,hide=(1,2,3),wide=0,tid="estudiantes"),
 pager(sv(812,420,230,162)),
 subtitle="Una sola base para Quito, Valle y Ambato · exportar queda registrado en el audit log")
page("Estudiantes.html","Estudiantes",est,"Listado de estudiantes")

# 4 Ficha 360
_ficha_resumen=(f'''<div class="grid" style="grid-template-columns:320px 1fr">

  <aside class="profile"><div class="profile-cover"></div><div class="profile-body">{avatar("MA")}<div class="chips" style="justify-content:center;gap:8px"><span class="badge badge-navy">EST-00412</span>{badge("Activa","ok")}</div><h2>María Andrade</h2><span class="kpi-sub">Matriculada el 10 jul 2025 · Quito</span>
    <div class="actions"><button type="button" class="btn" style="flex:0 0 46px" aria-label="Llamar" data-action="Se abre el marcador con el teléfono del estudiante y se registra el contacto en su historial.">{ico("phone")}</button><button type="button" class="btn" style="flex:0 0 46px" aria-label="Email" data-action="Se abre un correo con la plantilla de contacto y queda registrado en el historial.">{ico("mail")}</button><button type="button" class="btn" style="background:var(--tint-navy);border-color:var(--tint-navy)" data-action="Se abre WhatsApp con la plantilla elegida (enlace de clase, recordatorio de saldo, certificado listo).">{ico("chat")}&nbsp;WhatsApp</button></div>
    <div class="section"><h3>Contacto</h3><div class="clist"><div><span class="cico">{ico("mail","")}</span><span><b>Email</b>maria.andrade@example.com</span></div><div><span class="cico">{ico("phone","")}</span><span><b>Teléfono</b>099 000 0001</span></div><div><span class="cico">{ico("pin","")}</span><span><b>Sector</b>Quito Norte · La Carolina (ubicada en el mapa)</span></div><div><span class="cico">{ico("id","")}</span><span><b>Cédula · ID legado</b>1712345678 · TeamDesk Quito 001-2026xxxxx</span></div><div><span class="cico">{ico("grad","")}</span><span><b>Programa · asesor</b>English for Adults · B1 (módulo 7 de 16) · Carla M.</span></div></div></div>
    <div class="section"><h3>Logros y certificados</h3><div class="awards"><div><i></i>Certificado A1 · dic 2025</div><div><i></i>Certificado A2 · jun 2026 · nota 85</div><div><i></i>Asistencia perfecta · módulo 5</div><div><i></i>Mejor progreso del grupo · módulo 6</div><div><i></i>Referido: trajo a 1 estudiante</div></div></div>
    <div class="actions"><a href="NuevoEstudiante.html" class="btn">{ico("edit")}&nbsp;Editar</a><a href="PortalEstudiante.html" class="btn btn-ghost btn-portal"><span>Ver portal del estudiante</span><small>lo que ve María al ingresar · propuesta</small></a></div></div></aside>
  <div style="display:flex;flex-direction:column;gap:20px;min-width:0">
    <div class="grid" style="grid-template-columns:1.25fr 1fr">
      {card("Actividad de aprendizaje", '<div class="hours"><b>6</b><span>horas</span><b>30</b><span>minutos esta semana</span></div>'+stackbars(["Lu","Ma","Mi","Ju","Vi","Sa","Do"],{"B1 Virtual":[2,2,2,2,0,0,0],"Club de conversación":[0,1,0,0,0,0,0],"Moodle":[0.5,0,0.5,0,1,0,0]},h=160)+'<div class="chips"><span class="chip"><b>8 h</b>B1 Virtual · P. Gómez</span><span class="chip"><b>1 h</b>Club de conversación</span><span class="chip"><b>2 h</b>Tareas en Moodle</span></div>', sel("Período",["Esta semana","Últimas 4 semanas","Módulo actual"],w="160px",col=False))}
      {card("Rendimiento", '<div class="perf">'+gauge(84,"Puntaje total")+'<div class="perf-legend"><div><i style="background:var(--ch1)"></i>Participación<b>55%</b></div><div><i style="background:var(--ch2)"></i>Quiz en clase<b>15%</b></div><div><i style="background:var(--ch3)"></i>Examen<b>10%</b></div><div><i style="background:var(--ch4)"></i>Ausencias<b>10%</b></div></div></div><div class="trend"><div class="big"><b>84% <span class="up">+3.4%</span></b>últimos 6 meses</div>'+areachart(["May","Jun","Jul","Ago","Sep","Oct"],[72,78,75,81,83,84],h=140)+'</div><div class="quote">Va al día con el módulo 7 y mejoró 12 puntos desde mayo. Si mantiene la asistencia, cierra B1 en noviembre con certificado.</div>', sel("Período",["Últimos 6 meses","Módulo actual","Todo"],w="160px",col=False))}
    </div>
    {card("Rematrícula (conectada con el Muro)", '<div class="grid kpi-2x2">'+kpi("Avance en el Muro","100%","módulo 7 · B1 Virtual")+kpi("Nota de aprobación","8.4 / 10","mínimo 7 · aprobado")+kpi("Siguiente","Módulo 8","ya pagado · mismo grupo · inicia 3 nov")+kpi("Bolsa de módulos","2","9 y 10 · pagados sin curso")+'</div>'+kv(("Estado",badge("Pagado, pendiente de matricular (9 y 10)","navy")),("Por qué","los módulos 7 a 10 están en la venta del 28 ago (factura 000021090)"),("Rematrícula con pago","se activa al aprobar el módulo 10, el último comprado"))+only(COMERCIAL,row(btn("Enviar recordatorio"))),extra=badge("Condiciones cumplidas","ok"))}
    {card("Cursos matriculados", course_item("English for Adults B1 Virtual","Adults · B1 · módulo 7 · P. Gómez",60,badge("En curso","navy"),"84 / 100",badge("Pendiente"),tone=0,sessions="18",hours="36 h")+course_item("English for Adults A2","Adults · A2 · módulos 3–6 · L. Vega",100,badge("Completado","ok"),"85 / 100",badge("A2.pdf","navy"),tone=2,sessions="36",hours="72 h")+course_item("English for Adults A1","Adults · A1 · módulos 1–2 · L. Vega",100,badge("Completado","ok"),"80 / 100",badge("A1.pdf","navy"),tone=3,sessions="18",hours="36 h")+course_item("Club de conversación B1","Extracurricular · sábados · S. Jiménez",35,badge("En curso","navy"),"—",badge("Ninguno"),tone=1,sessions="4",hours="4 h")+course_item("English for Adults B2 · por abrir","Adults · B2 · módulos 11–14 · inicia mar 2027",0,badge("Pendiente"),"—",badge("Ninguno"),tone=0,sessions="0",hours="0 h"), filters(search("Buscar","Curso, categoría…",w="240px"),sel("Estado",["Todos","En curso","Completado","Pendiente"],w="130px",col=False),actions='<a href="Cursos.html" class="btn btn-ghost">Ver todos</a>'))}
  </div>
</div>''')
ficha=shell("María Andrade","Estudiantes",
 tabs(["Resumen","Datos","Matrículas y notas","Niveles / crédito","Facturas y pagos","Archivos y certificados","Historial"],"Resumen",roles={"Niveles / crédito":COMERCIAL,"Facturas y pagos":COMERCIAL,"Historial":"ADM,GER,DIR,SUC,COO,SEC"},panels={"Resumen":_ficha_resumen,
  "Datos": two(card("Datos personales", form([("Nombres","María"),("Apellidos","Andrade"),("Cédula / ID","1712345678"),"Fecha de nacimiento",("Email","maria.andrade@ejemplo.com",'email'),("Teléfono","099 000 0001",'tel'),"@@DIR@@","Sede"])),
               card("Comercial y origen", form(["Asesor asignado",("Canal de contacto (editable)","Walk in","select",ORIGENES,True,"Si entró como Walk in pero era un referido, se corrige aquí"),"Lead Kommo (origen)","Ocupación / empresa","Cómo nos conoció"])+'<p class="plan-nota" data-canal-log hidden></p><script src="assets/matricula.js"></script>'+note("Mayor de edad: no requiere representante. Si fuera menor, aquí van nombre, cédula y teléfono del representante y la autorización firmada.")))+row(btn("Guardar cambios",None,True)),
  "Matrículas y notas": table(["Matrícula","Curso","Horario","Módulo","Total","Pagado","Saldo","Asistencia","Nota","Estado","Acción"],hide=(0,2,4,5),wide=1,rows=[
     ["001-202602794",c2('<a href="DetalleMatricula.html">Adults · virtual · B1</a>',"001-202602794 · 0001-2026-0767 · módulo 7 · Lu-Ma-Mi-Ju 19:00–21:00"),"Lu-Ma-Mi-Ju 19:00–21:00","7","$305","$305","$0","90%","—",badge("En curso","navy"),'<a href="DetalleMatricula.html">Ver</a>'],
     ["001-202601245",c2('<a href="DetalleMatricula.html">Adults · presencial · A2</a>',"001-202601245 · 0001-2026-0620 · módulo 4 · Lu-Mi 14:00–16:00"),"Lu-Mi 14:00–16:00","4","$240","$240","$0","95%","85 · Pass",badge("Aprobado","ok"),'<a href="DetalleMatricula.html">Ver</a>'],
     ["001-202601102",c2('<a href="DetalleMatricula.html">English for Adults A2</a>',"001-202601102 · 0001-2026-0512 · Lu-Mi 18:00–20:00"),"Lu-Mi 18:00–20:00","3","$240","$240","$0","92%","88 · Pass",badge("Aprobado","ok"),'<a href="DetalleMatricula.html">Ver</a>'],
     ["001-202500811",c2('<a href="DetalleMatricula.html">English for Adults A1</a>',"001-202500811 · 0001-2025-0430 · Sa 09:00–13:00"),"Sa 09:00–13:00","2","$495","$455","$0","88%","80 · Pass",badge("Aprobado","ok"),'<a href="DetalleMatricula.html">Ver</a>']])
     +kv(("Matrículas","4"),("Módulos aprobados","6"),("Asistencia promedio","91%"),("Saldo total","$0"))
     +note("Cada matrícula conserva su número y código de curso de TeamDesk (migración). Notas y asistencia se sincronizan desde Moodle cada noche; nota mínima para Pass: 70."),
  "Niveles / crédito": two(card("Niveles comprados vs consumidos", kv(("Comprados","módulos 1 a 10 (A1, A2, B1, B1+)"),("Aprobados","6 (A1 y A2)"),("En curso","módulo 7 (B1)"),("Pagados por cursar","módulos 8, 9 y 10"))+progress(38,"Avance del programa · 6 de 16 módulos aprobados")+table(["Nivel","Estado","Curso","Cierre"],[["A1",badge("Pass","ok"),"Adults A1 · L. Vega","dic 2025"],["A2",badge("Pass","ok"),"Adults A2 · L. Vega","jun 2026"],["B1",badge("En curso"),"Adults B1 Virtual · P. Gómez","—"],["B1+",badge("Pagado","warn"),"Sábados · por abrir","—"]])),
     card("Resumen financiero", kv(("Factura","000021090 (módulos 7–10)"),("Total","$980"),("Pagado","$980"),("Saldo","$0"),("Descuento","10% referido · dentro del límite del asesor"))+hbars([("Facturado",1880),("Cobrado",1880),("Notas de crédito",45)],"$")+row('<a href="DetalleFactura.html" style="font-size:13px">Ver factura 000021090</a>')))+
     card("Cursos tomados", table(["Curso","Nivel","Profesor","Estado","Nota"],[["Adults B1 Virtual","B1","P. Gómez","En curso","—"],["Adults A2","A2","L. Vega","Pass","85"]])),
  "Facturas y pagos": row(btn("Enviar estado de cuenta"),btn("Descargar facturas pendientes"))+table(["Factura","Concepto","Total","Pagado","Saldo","Estado","Acción"],[["000021090","Venta multi-módulo · módulos 7 a 10","$980","$980","$0","Pagada",btn("Ver","DetalleFactura.html")],["000020411","A2 · módulos 3 a 6","$450","$450","$0","Pagada",btn("Ver","DetalleFactura.html")],["000019872","A1 · módulos 1 y 2","$450","$450","$0","Pagada",btn("Ver","DetalleFactura.html")],["NC-000000298","Nota de crédito · libro devuelto","-$45","—","—","Aplicada",btn("Ver","DetalleFactura.html")]])+row(btn("Nueva venta","NuevaVenta.html",True),btn("Registrar pago")),
  "Archivos y certificados": card("Recibos de entrega de libros", table(["Recibo","Libro","Fecha y hora","Enviado por","Acción"],[[c2('<span class="mono">EN-2026-0431</span>',"firmado en la tablet de Quito"),"Empower B1 Combo A (digital pack)","23 oct 2026 · 10:42",'<span data-recibo-canal>Correo</span>','<a href="ReciboEntrega.html">Ver recibo</a>']],wide=0)+kv(("Cada entrega","genera un recibo en PDF con la firma y queda aquí automáticamente"))+'<script src="assets/entregas.js"></script>',extra=badge("Digital","ok"))
   +two(card("Archivos", table(["Archivo","Tipo","Subido por","Fecha"],[["cedula_maria_andrade.pdf","Identificación","Carla M.","12 ene"],["matricula-001-202602794.pdf","Matrícula firmada","Carla M.","28 ago"],["comprobante_transferencia_884512.pdf","Comprobante de pago","Secretaría","28 ago"]])+row(upload("Adjuntar archivo","PDF, JPG o PNG · máx. 10 MB"),btn("Subir archivo",None,True))),
     card("Certificados emitidos", table(["Nivel","Nota","Emitido","Acción"],[["A1","80 · Pass","dic 2025",btn("Descargar PDF")],["A2","85 · Pass","jun 2026",btn("Descargar PDF")]])+row(btn("Emitir certificado"))+note("Los exámenes internacionales (tabla International Exams de TeamDesk) no están en los 11 módulos del contrato: se migran como archivo histórico y se confirma con el cliente si se gestionan aquí."))),
  "Historial": table(["Fecha/hora","Usuario","Acción","Detalle"],[["27 sep 17:20","Secretaría","Registró pago","Cuota 2 de 2 · $490 · tarjeta"],["28 ago 10:11","Carla M.","Creó venta","Módulos 7 a 10 · 4 matrículas · factura 000021090 · 10% referido"],["30 jun 16:00","Sistema","Cerró nivel","A2 · Pass · nota 85"],["10 jul 2025","Secretaría","Creó estudiante","Alta desde lead Kommo"]])+note("Vista filtrada del audit log para este estudiante. El registro completo está en Configuración → Audit log."),
 }),
 only("ADM,GER,DIR,SUC,COO,ASE,SEC", ai([("Lleva 6 módulos aprobados (A1 y A2) con 91% de asistencia; con lo comprado llega al módulo 10 (B1+) en febrero de 2027. Buen candidato para ofrecerle B2 (módulos 11 a 14) antes de que termine B1+.","Nueva matrícula","NuevaVenta.html"),("Faltó 2 veces seguidas la semana pasada en B1 Virtual (antes nunca). Vale la pena un mensaje antes de que afecte el módulo.","Ver asistencia","DetalleMatricula.html"),("Su descuento del 10% fue por referido: trajo a Pedro Mora, que ya está matriculado.","Ver detalle de comisión","DetalleComision.html")],"Pregunta: ¿qué nivel le toca y cuándo abre el próximo curso?")),
 subtitle="Ficha 360°: todo lo del estudiante en una sola vista", actions=only(COMERCIAL,btn("Nueva matrícula",None,True),True))
page("Ficha360.html","Ficha estudiante",ficha,"Ficha 360 del estudiante")

# 5 Nueva venta
# 5 Nueva matrícula: sigue el flujo del Enrollment de TeamDesk (una matrícula por módulo; la venta de varios módulos sale en una sola factura "multi-módulo")
ACTIONS.update({
 "Buscar estudiante":("Se busca por cédula, pasaporte o nombre en las tres sedes. Si existe se cargan sus datos y su historial (estudiante antiguo); si no, se crea desde Nuevo estudiante.",None),
 "Agregar otro módulo":("Se agrega el siguiente módulo del mismo programa a la venta. Cada módulo genera su propia matrícula 001-AAAANNNNN; todas salen en una sola factura multi-módulo.",None),
 "Descargar RIDE en PDF":("Se descarga el RIDE de la factura en PDF.",None),
 "Enviar RIDE por correo":("Se envía al correo del cliente el RIDE en PDF con su diseño y el XML autorizado; ya no se envía en Word. Queda anotado en el historial de la factura.",None),
 "Registrar el cambio":("Se registra el cambio de curso, horario o modalidad. La matrícula se conserva con su código y su fecha de venta; el cambio queda como movimiento en el historial y el reporte de nuevos estudiantes no cambia.",None),
 "Agregar pago":("Se agrega otra línea de pago (p. ej. parte en efectivo y parte con tarjeta) con su comprobante.",None),
 "Guardar borrador":("La venta queda como borrador del asesor; no reserva cupo ni compromete libros hasta confirmarla.",None),
 "Imprimir etiquetas de libros":("Se imprimen las etiquetas de los libros que están en stock en la sede para entregarlos de inmediato al estudiante.",None),
 "Confirmar matrícula y emitir factura":("Se crea la venta V-2026-0412 con su valor completo y 4 matrículas (001-202602794 a 001-202602797, una por módulo), una factura multi-módulo firmada y enviada al SRI, las cuotas del plan de pago en la cartera, la comisión del asesor en estado Pendiente y se crea la entrega digital pendiente del libro (EN-2026-0431). El estudiante entra al grupo de Teams y recibe el enlace de clase. "+AUDIT,"DetalleMatricula.html"),
})
venta_sum=wiz_summary('<span data-total-for="lgv">$980</span>',[("Programa","4 módulos · desde el módulo 7"),"---",("Subtotal","$1,080"),("Descuento","-$100"),("*Total",'<span data-total-for="lgv">$980</span>'),"---",("Pagado hoy","$490"),("Saldo pendiente","$490")],
  title="Resumen de matrícula",who=("María Andrade","Cédula 1712345678"),tag="Continuidad",
  chips=[("Se matricula ahora",["*Módulo 7","*Módulo 8"],"0001-2026-0767"),("En la bolsa",["Módulo 9","Módulo 10"],"Pagados, sin curso todavía")])
mods=('<div class="mod-group"><header>B1 · Virtual · Lu-Ma-Mi-Ju 19:00 a 21:00 · P. Gómez</header>'
  +'<div class="mod"><div class="m-n"><b>Módulo 7</b><small>Nivel B1</small></div><div>English for Adults (ESL) · Virtual · Grupal<small>Plantilla regular noche · 2 h por sesión</small></div><div><span class="mono">0001-2026-0767</span><small>Zoom 2</small></div><div>1 sep 2026<small>inicia</small></div><div>'+badge("12 de 15 cupos","ok")+'<small>Quito 7 · Valle 3 · Ambato 2 (virtual compartido)</small></div></div>'
  +'<div class="mod"><div class="m-n"><b>Módulo 8</b><small>Nivel B1</small></div><div>Continúa en el mismo grupo<small>cupo reservado al matricular</small></div><div><span class="mono">0001-2026-0767</span><small>Lu-Ma-Mi-Ju 19:00–21:00 · Zoom 2 · P. Gómez</small></div><div>3 nov 2026<small>inicia</small></div><div>'+badge("Reservado","info")+'</div></div></div>'
  +'<div class="mod-group"><header>B1+ · Presencial Quito · Sábados 09:00 a 13:00</header>'
  +'<div class="mod"><div class="m-n"><b>Módulo 9</b><small>Nivel B1+</small></div><div>English for Adults (ESL) · Presencial · Grupal<small>Plantilla sábados · 4 h por sesión</small></div><div><span>Por abrir</span><small>Quito</small></div><div>ene 2027<small>inicia</small></div><div>'+badge("Por abrir","neutral")+'</div></div>'
  +'<div class="mod"><div class="m-n"><b>Módulo 10</b><small>Nivel B1+</small></div><div>Continúa en el mismo grupo<small>sábados</small></div><div><span>Por abrir</span><small>Quito</small></div><div>feb 2027<small>inicia</small></div><div>'+badge("Por abrir","neutral")+'</div></div></div>')
ledger=ledger_calc([("Derecho de matrícula","tuition fee · estudiante antiguo, exonerado",0,False),("Valor del curso","course fee · 4 módulos × $250",1000,True),("Libros y materiales","Empower B1 Combo A + B1+ Combo B",80,False)],10,"lgv")
review=('<dl class="review">'
  +'<div><dt>Estudiante y origen</dt><dd>María Andrade · CED 1712345678 · continuidad · Carla M. · Kommo KM-48213 (contacto: madre)</dd><button type="button" class="btn btn-ghost" data-wgoto="1">Editar</button></div>'
  +'<div><dt>Programa y cursos</dt><dd>Módulos 7 y 8 en 0001-2026-0767 (virtual) · módulos 9 y 10 por abrir (sábados)</dd><button type="button" class="btn btn-ghost" data-wgoto="2">Editar</button></div>'
  +'<div><dt>Valores y descuentos</dt><dd>Subtotal $1,080 · descuento 10% referido (-$100) · total $980</dd><button type="button" class="btn btn-ghost" data-wgoto="3">Editar</button></div>'
  +'<div><dt>Factura y pago</dt><dd>A nombre de María Andrade · 2 cuotas cada 30 días · hoy $490 por transferencia</dd><button type="button" class="btn btn-ghost" data-wgoto="4">Editar</button></div></dl>')
venta=shell("Nueva matrícula","Nueva matrícula",
 wizard([
  ("Estudiante y origen",
   student_picker("María Andrade","Cédula 1712345678")+'<h4 class="section-title">Datos de la matrícula</h4><div class="form-grid cols-2">'+dep_select("Tipo de transacción",["Matrícula regular","Examen internacional","Solo facturación (simuladores, traducciones, otros servicios)"],"Matrícula regular",{
      "Examen internacional": field("Cédula escaneada","",'file',None,True,"Para el registro con el centro examinador")+field("Fecha de nacimiento","2001-05-14",'date',None,True)+field("Correo del candidato","nombre@ejemplo.com",'email',None,True,"Recibe la confirmación y los horarios del examen"),
      "Solo facturación (simuladores, traducciones, otros servicios)": field("Servicio","Simulador (Mock Test) · B2",'select',["Simulador (Mock Test) · B2","Traducción · por página","Mercadería","Otro servicio"],True,"No crea ficha de estudiante: solo factura")})
   +field("Clasificación","Continuidad","select",["Nueva","Reingreso (exestudiante)","Continuidad"],True)+field("Correo del estudiante","maria.andrade@ejemplo.com","email",None,True)
   +field("Tiempo sin matrícula","1 mes","select",["Sin historial (primera vez)","1 mes","2 meses","3 meses","4 a 5 meses","6 meses o más"],False)+field("Oportunidad Kommo","KM-48213","text",None,False)
   +field("Asesor","Carla M.","select",["Carla M.","Diego R.","Andrea S.","Luis P."],False)+'</div>'
   +info_line("El estudiante recibirá el contrato y los recordatorios en este correo.")
   +'<details class="more-fields"><summary>Origen, representante y forma de pago</summary><div class="form-grid cols-2">'+origen_fields()
   +dep_select("¿Menor de 18 años?",["No","Sí"],"No",{"Sí": field("Representante · nombre","",'text',None,True)+field("Representante · teléfono","099 000 0000",'tel',None,True)+field("Representante · correo","nombre@ejemplo.com",'email',None,True,"Recibe el contrato para aceptarlo y los recordatorios de cuotas")},req=False,hint="Se calcula desde la fecha de nacimiento; si es menor, firma el representante")
   +field("¿Indexado?","No","select",["No","Sí · entra al curso de indexados con 100% de descuento (regular ≥ 48 h · urgente < 24 h con autorización)"],False,"")
   +dep_select("¿Paga la empresa?",["No","Alianza · paga el estudiante con el descuento de la alianza","Convenio · paga la empresa"],"No",{
      "Alianza · paga el estudiante con el descuento de la alianza": field("Alianza","Banco del Valle · 10%",'select',["Banco del Valle · 10%","Colegio Los Andes · 20% (Kids y Teens)"],True,"Factura normal al estudiante con el descuento"),
      "Convenio · paga la empresa": field("Convenio","Grupo Nova · 15% · crédito 30 días",'select',["Grupo Nova · 15% · crédito 30 días","Clínica Santa Fe · 10% · crédito 30 días"],True,"Factura al estudiante en $0 (validar con el contador) y factura global a la empresa a crédito; Secretaría concilia el cobro")},req=False,hint="Alianza y convenio no se mezclan")
   +field("Sede","Quito","text",None,False,"Automático")+'</div></details>'
   +'<p class="plan-nota" data-estado-out aria-live="polite"></p>',"Selecciona un estudiante y revisa sus datos."),
  ("Programa y cursos", '<div class="form-grid cols-3">'+field("Programa","English for Adults","select",PROGRAMAS,True)
   +dep_select("Qué compra",["Módulos (grupal)","Horas (one to one o personalizado)"],"Módulos (grupal)",{
      "Módulos (grupal)": field("Desde el módulo","7 · B1","select",[f"{n} · {lv}" for n,lv in [(1,"A1"),(2,"A1"),(3,"A2"),(4,"A2"),(5,"A2+"),(6,"A2+"),(7,"B1"),(8,"B1"),(9,"B1+"),(10,"B1+"),(11,"B2"),(12,"B2"),(13,"C1"),(14,"C1")]],True,"Puede empezar en un módulo par, por ejemplo el 8")+field("Cantidad de módulos","4","number",None,True,"7 niveles = 14 módulos; no se obliga a vender en pares"),
      "Horas (one to one o personalizado)": field("Cantidad de horas","20","number",None,True,"Se liquidan por hora dictada")+field("Tipo de clase","One to one","select",["One to one","One to one reducido","One to one Business","Personalizado (grupo cerrado)"],True)},hint="N módulos desde el módulo X, o N horas")
   +field("Nivel de ingreso (editable)","B1","select",["A1","A2","A2+","B1","B1+","B2","C1"],True,"Lo sugiere el test; edítalo si no hay horario exacto para ese nivel, por ejemplo en B2")+field("Horario (editable)","Lu-Ma-Mi-Ju 19:00–21:00","select",["Lu-Ma-Mi-Ju 19:00–21:00","Lu-Ma-Mi-Ju 07:00–09:00","Sábados 09:00–13:00","Otro horario · se acuerda con Académico"],True,"Puedes cambiarlo mientras matriculas; el curso se elige abajo")+'</div>'+kv(("Lo que compra",'<b>4 módulos desde el 7</b> · 7, 8, 9 y 10 (B1 y B1+)'),("Se matricula ahora","módulos 7 y 8 · 0001-2026-0767"),("Quedan en la bolsa","módulos 9 y 10 · pagados, sin curso todavía · visibles para Secretaría"))
   +form([("Curso para el módulo 7","En curso · 0001-2026-0767 · Virtual · Lu-Ma-Mi-Ju 19:00–21:00 · inició 1/09/2026 · P. Gómez · 12/15","select",["En curso · 0001-2026-0767 · Virtual · Lu-Ma-Mi-Ju 19:00–21:00 · inició 1/09/2026 · P. Gómez · 12/15","Por abrir · 0001-2026-0983 · Virtual · QUITO INDEXADO · Lu-Ma-Mi-Ju 07:00–09:00 · inicia 26/10/2026","Por abrir · 0001-2026-0985 · Virtual · Lu-Ma-Mi-Ju 19:00–21:00 · inicia 9/11/2026 · L. Vega","Por abrir · 0001-2026-1005 · Presencial Quito · Sa 09:00–13:00 · inicia 9/11/2026 · S. Jiménez","Por abrir · 0001-2026-0772 · Virtual Valle · Lu-Ma-Mi-Ju 17:00–19:00 · inicia 2/11/2026","LLENO · 0001-2026-0990 · Virtual · Lu-Ma-Mi-Ju 19:00–21:00 · 15/15 · bloqueado, no se puede matricular"],True,"Estado · código · modalidad · horario · inicio · profesor · cupo. El cupo se define al crear el grupo según el aula; al llenarse se bloquea. En virtuales compartidos el cupo suma todas las sedes")],cols=3)
   +mods+row(addmod_btn(),more_menu(btn("Agregar a lista de espera"),"Más")),
   "Una matrícula por módulo. Solo aparecen cursos del programa y módulo elegidos, con cupo y sin choque de horario"),
  ("Valores y descuentos",
   two(ledger+kv(("Tu límite sin aprobación","10%"),("Aplicado",'<span data-disc-for="lgv">10% · -$100</span>'),("Más de 10%",'<a href="SolicitudDescuento.html">pasa a aprobación de Dirección Comercial</a>'),("Tabla de descuentos","se administra en Configuración; la tabla real la envían Dayana y Estefanía"),("Empresa","si en el paso 1 elegiste alianza o convenio, su descuento se aplica solo y no se suma a otro")),
       disc_field("lgv",10)+aprob_descuento("lgv")+politica_descuentos()+form([("Motivo del descuento","Referido","select",["Referido","Promoción vigente","Convenio empresa","Hermano matriculado","Beneficio cancela 2 módulos","Indexado","Otro"],True,"Obligatorio si hay descuento"),
             ("Observaciones","","textarea",None,False,"Ej.: matrícula condicionada, ingresa a medio nivel"),("Contrato y Reglamento del Estudiante","Enviar para aceptación electrónica al estudiante (mayor de edad)","select",["Enviar para aceptación electrónica al estudiante (mayor de edad)","Enviar para aceptación electrónica al representante (menor de 18 años)","Adjuntar contrato firmado en papel (PDF)"],True,"Se envía solo al confirmar la matrícula, por correo y WhatsApp; la aceptación queda en el expediente con fecha, hora y código de verificación. Reemplaza Jotform")],cols=1),ratio="7fr 5fr"),
   "Cada concepto tiene su propio descuento, como en TeamDesk"),
  ("Factura y pago",
   form([("Facturar a","María Andrade · CED 1712345678","select",["María Andrade · CED 1712345678","Consumidor final","Grupo Nova · RUC 1790012345001","Clínica Santa Fe · RUC 1790055555001","Otro cliente…"],True),("Identificación","Cédula","select",["Cédula","RUC","Pasaporte"],True),
         ("RUC especial","No","select",["No","Sí · verificado en el SRI"],False,"Solo si verificaste el RUC en el SRI"),("Plan de pago","2 cuotas · cada 30 días","select",["Contado","Abono · pago parcial que separa el cupo","2 cuotas · cada 15 días","2 cuotas · cada 30 días","3 cuotas · cada 30 días","Personalizado (según convenio)"],True,"Elige uno o edita los días y las cuotas"),("Días entre cuotas","30","number",None,True,"Editable de 15 a 60 días; más de 30 solo con convenio de crédito"),("Número de cuotas","2","number",None,True,"De 1 a 12"),
         ("Crédito","Sí · 30 días","text",None,False,"Automático"),("Actualizar datos de facturación en la ficha","No","select",["No","Sí · reemplazar en la ficha del estudiante"],False)],cols=3)+'<p class="plan-nota" data-credito-out aria-live="polite"></p>'
   +card("Datos de la factura",'<div class="form-grid cols-3">'+field("Nombre o razón social","",'text',None,True)+field("Número de identificación","",'text',None,True)+field("Correo para la factura","",'email',None,True)+field("Dirección","",'text',None,False)+field("Teléfono de la factura","",'tel',None,False)+'</div>'+row('<button type="button" class="btn" data-copy-est>Usar los datos del estudiante</button>')+'<p class="plan-nota" data-copy-out>Un clic copia nombre, identificación, correo, dirección y teléfono de la ficha; no hay que volver a escribirlos.</p>')+card("Aceptación de términos y condiciones",'<label class="check"><input type="checkbox" data-acepta><span><b>El estudiante acepta los términos, la política de no reembolso y el tratamiento de sus datos</b><small>Como en una compra en línea: el estudiante marca la casilla y recibe el comprobante por correo</small></span></label>'+'<p class="plan-nota" data-acepta-out>Sin aceptación: no se puede confirmar la matrícula por canales digitales</p>'+kv(("Registro","fecha, hora, enlace y correo quedan guardados con la matrícula"),("Validación legal",badge("Requerimiento · por consultar con el equipo legal")))+row(btn("Enviar enlace de compra con aceptación",kind="ghost")))+card("Ítems de la factura · todos con su código", table(["Ítem","Cant.","Valor"],[
      [c2("Módulo 7 · B1","SRV-MOD-07 · course fee · virtual"),"1","$250.00"],[c2("Módulo 8 · B1","SRV-MOD-08 · course fee · virtual"),"1","$250.00"],
      [c2("Módulo 9 · B1+","SRV-MOD-09 · pagado por adelantado · bolsa"),"1","$250.00"],[c2("Módulo 10 · B1+","SRV-MOD-10 · pagado por adelantado · bolsa"),"1","$250.00"],
      [c2("Empower B1 Combo A","1141 · material del primer nivel · físico"),"1","$80.00"],[c2("Horas extra de nivelación · one to one","SRV-1TO1-H · opcional"),"0","$0.00"],[c2("Tomatodo Cambridge","1999 · merch · descuenta inventario"),"0","$0.00"]],wide=0)
      +row(btn("Agregar ítem",kind="ghost"))+kv(("Una factura por venta","módulos, material, horas extra y merch en la misma factura; cada ítem con su código ligado al inventario")))
   +card("Material sugerido · editable", table(["Módulo","Material sugerido","Cómo se entrega","Incluir"],[
      ["7 · B1",c2("Empower B1 Combo A","libro + cuaderno de trabajo · cód. 1141"),field("Entrega","Físico","select",["Físico","Licencia digital","Medio material (módulo par)","Ya lo tiene · quitar"]),badge("Incluido","ok")],
      ["8 · B1",c2("Empower B1 Combo A","mismo libro del nivel"),field("Entrega","Ya lo tiene · quitar","select",["Físico","Licencia digital","Medio material (módulo par)","Ya lo tiene · quitar"]),badge("No se cobra","neutral")],
      ["9 · B1+",c2("Empower B1+ Combo B","cód. 1142"),field("Entrega","Se decide al matricular","select",["Se decide al matricular","Físico","Licencia digital"]),badge("Después","neutral")]],wide=1)
      +kv(("Política","aunque se vendan varios niveles, solo se cobra el material del primer nivel más la inscripción; el asesor puede quitar, cambiar físico por licencia o dejar medio material en los módulos pares"),("Inventario","solo se descuenta el material seleccionado")))
   +card("Pagos y cuotas", table(["Pago","Método","Comprobante","Monto"],[["Cuota 1 · hoy, 28 ago","Transferencia","Banco Pichincha · ref. 884512","$490.00"],["Cuota 2 · 27 sep 2026",badge("Programada","neutral"),"queda en la cartera del estudiante","$490.00"]])
      +row(btn("Agregar pago",kind="ghost"),btn("Ver entrega de libro","EntregasLibros.html",kind="ghost"))
      +kv(("Recordatorios automáticos","3 días antes y el día del vencimiento, al estudiante o a su representante por correo y WhatsApp, con copia al asesor"),("Campanita","el asesor y Secretaría ven la cuota por vencer en Notificaciones"))),"Efectivo, cheque, tarjeta, depósito, transferencia, retención, nota de crédito, cruce de cuentas, gift card o pago en línea"),
  ("Confirmación", review+'<h4 class="section-title">Qué pasa al confirmar</h4>'
   +flow([("Se crean 2 matrículas y 2 módulos quedan en la bolsa","001-202602794 y 001-202602795 (módulos 7 y 8); los módulos 9 y 10 quedan pagados sin curso, visibles para Secretaría"),("Se emite 1 factura con todos los ítems","módulos, material y lo demás, cada uno con su código; firmada y enviada al SRI"),("Las cuotas pasan a la cartera","cuota 2 de $490 vence el 27 sep · recordatorios automáticos con copia al asesor"),("Se crea la entrega digital del libro","Empower B1 Combo A (primer nivel) · queda pendiente de firma en la tablet; no se imprime nada"),("Se envía el contrato para aceptación","al estudiante o a su representante"),("Entra al grupo de Teams","y recibe el enlace de clase"),("La comisión del asesor queda pendiente","se paga al cobrar todo")]),
   "Revisa antes de emitir: la factura no se puede deshacer sin nota de crédito")], venta_sum),
 '<script src="assets/matricula.js"></script>',
 foot(btn("Confirmar matrícula y emitir factura",None,True),btn("Salir sin guardar",kind="ghost"),btn("Guardar borrador")),
 subtitle="Configura la inscripción y el pago del estudiante.")
page("NuevaVenta.html","Nueva matrícula",venta,"Nueva matrícula (una por módulo, factura multi-módulo)")

# Matrícula desde un lead de Kommo: el estudiante se crea con los datos del lead (precargados) y sigue el mismo flujo de 5 pasos
venta_lead=shell("Nueva matrícula · desde lead","Nueva matrícula",
 wizcard(step(1,"Estudiante creado desde el lead",
   flow([("Entra a Kommo","Instagram · 17 oct 09:40 · formulario de la campaña","Kommo","done"),("Kommo lo pasa a la plataforma","sincronización automática cada 5 min · lead KM-48310 · etapa Cotizado · 10:20","Plataforma","done"),("Matrícula desde el lead","los datos del lead ya están aquí; al confirmar, Kommo recibe 'Ganado' y el enlace a la ficha","Asesor","now")])
   +kv(("Lead","Andrea Villacís · KM-48310 · Instagram · cotizado hoy 10:20"),("Interés","Adults · virtual · grupal"),("Asesor","Carla M. · Quito"))
   +'<div class="form-grid cols-3">'+dep_select("¿Quién estudia?",["El mismo contacto del lead","Un dependiente (hijo/a u otra persona)"],"El mismo contacto del lead",{
      "Un dependiente (hijo/a u otra persona)": field("Nombres del estudiante","",'text',None,True)+field("Apellidos del estudiante","",'text',None,True)+field("Fecha de nacimiento del estudiante","2014-03-09",'date',None,True,"Si es menor, el contacto del lead queda como representante")+field("Relación con el contacto","Madre / padre",'select',["Madre / padre","Tutor legal","Empresa","Otra"],True)},hint="El lead ganado no siempre es quien estudia: por ejemplo, el papá es el lead y la ficha es del hijo")+'</div>'
   +form([("Nombres","Andrea","text",None,True,"Del lead"),("Apellidos","Villacís","text",None,True,"Del lead"),("Teléfono","099 000 0101","tel",None,True,"Del lead"),
          ("Email","a.villacis@ejemplo.com","email",None,True,"Del lead"),("Tipo de identificación","Cédula","select",["Cédula","RUC","Pasaporte"],True),("Cédula / ID!","1726543210","text",None,True,"Falta en el lead · se valida al pasar al siguiente paso"),
          "@@DIR@@",("Tipo de estudiante","Nuevo · creado desde el lead","text",None,False,"Automático"),
          ("Asesor (vendor)","Carla M.","select",["Carla M.","Diego R.","Andrea S.","Luis P."],True),"@@ORIGEN@@",("Sede","Quito","text",None,False,"Del lead")],cols=3)
   ,sub="El lead entra a Kommo y de Kommo a la plataforma: sus datos se precargan; solo faltan la cédula y la dirección")
  +step(2,"Programa, nivel y curso por módulo",
   kv(("Prueba de ubicación","A1 · sin conocimientos previos · 15 oct"))
   +'<div class="mod-group"><header>A1 · Virtual · Lu-Ma-Mi-Ju 17:00 a 19:00 · L. Vega · Zoom 3</header>'
   +mod_row(1,"A1","English for Adults (ESL) · Virtual · Grupal","Plantilla regular tarde · 2 h por sesión","0001-2026-0781","Lu-Ma-Mi-Ju 17:00–19:00 · Zoom 3 · L. Vega","3 nov 2026",badge("8 de 15 cupos","ok"))
   +mod_row(2,"A1","Continúa en el mismo grupo","cupo reservado al matricular","0001-2026-0781","Lu-Ma-Mi-Ju 17:00–19:00 · Zoom 3 · L. Vega","1 dic 2026",badge("Reservado","navy"))+'</div>'
   +row(addmod_btn()),sub="A1 = módulos 1 y 2 (1 nivel). Solo se listan cursos del programa y módulo elegidos, con cupo y sin choque de horario")
  +step(3,"Valores y descuentos",
   ledger_calc([("Derecho de matrícula","tuition fee · estudiante nuevo",25,False),("Valor del curso","course fee · 2 módulos × $225 · virtual",450,True),("Libros y materiales","Empower A1 Starter SB with digital pack",70,False)],0,"lgl")
   +kv(("Tu límite sin aprobación","10%"),("Aplicado",'<span data-disc-for="lgl">sin descuento</span>'))
   +'<div class="form-grid cols-3">'+disc_field("lgl",0)+field("Motivo del descuento","Sin descuento","select",["Sin descuento","Referido","Promoción vigente","Convenio empresa","Hermano matriculado","Otro"],False,"Obligatorio si hay descuento")+field("Matrícula firmada","","file",None,True,"Adjunta la matrícula original firmada (PDF)")+'</div>'+aprob_descuento("lgl")+politica_descuentos(),
   sub="Mismos conceptos que una venta normal; el asesor puede aplicar hasta 10% con motivo")
  +step(4,"Factura y forma de pago",
   form([("Facturar a","Andrea Villacís · cédula por completar","select",["Andrea Villacís · cédula por completar","Consumidor final","Otro cliente…"],True),("Plan de pago","Contado","select",["Contado","Abono · pago parcial que separa el cupo","2 cuotas · cada 15 días","2 cuotas · cada 30 días","3 cuotas · cada 30 días"],True),("Crédito","No","text",None,False,"Automático")],cols=3)
   +table(["Pago","Método","Comprobante","Monto"],[["Pago único · hoy, 19 oct","Tarjeta de crédito","Datafast · lote 0193","$545.00"]])
   +row(btn("Agregar pago")))
  +step(5,"Confirmación",
   '<div class="review-facts">'+facts([("Estudiante","Andrea Villacís · nueva"),("Origen","Lead KM-48310 · Kommo · Instagram"),("Matrículas",'<span class="mono">001-202603224</span> y <span class="mono">001-202603225</span>'),("Curso",'<span class="mono">0001-2026-0781</span> · A1 virtual · Lu-Ma-Mi-Ju 17:00–19:00'),("Factura","1 multi-módulo · módulos 1 y 2"),("Total",'<span data-total-for="lgl">$545</span>'),("Pagado hoy","$545 · tarjeta"),("Contrato","se envía ahora por correo y WhatsApp para aceptación electrónica · firma la estudiante (mayor de edad)"),("Comisión del asesor","Carla M. · se genera al completar el pago (hoy, contado)")])+'</div>'
   +flow(["Estudiante creado con los datos del lead","Matrículas por módulo","Factura enviada al SRI","Contrato enviado para aceptación electrónica","Entrega digital del libro creada (firma en tablet, sin imprimir)","Lead Ganado en Kommo (conserva origen y '¿cómo nos conoció?')"])),summary=wiz_summary('<span data-total-for="lgl">$545</span>',[("Estudiante","Andrea Villacís"),("Cédula","1726543210"),("Clasificación","Nueva · desde Kommo"),("Asesor","Carla M."),"---",("Módulos 1 y 2","0001-2026-0781 · Lu-Ju 17:00"),"---",("*Total",'<span data-total-for="lgl">$545</span>'),("Pagado hoy",'<span data-total-for="lgl">$545</span>')])),
 foot(btn("Confirmar matrícula y emitir factura",None,True,"Se crea la estudiante Andrea Villacís con los datos del lead, 2 matrículas (001-202603224 y 001-202603225), una factura multi-módulo enviada al SRI y la comisión de Carla M. en Pendiente. El lead se marca como Ganado en Kommo y queda enlazado a la ficha. "+AUDIT,"Ficha360.html"),btn("Guardar borrador"),btn("Volver a leads","Leads.html",kind="ghost")),
 subtitle="El lead se convierte en estudiante sin volver a escribir sus datos")
page("MatriculaLead.html","Matrícula desde lead",venta_lead,"Matrícula desde un lead de Kommo")

# 5b Detalle de matrícula (equivalente al Enrollment de TeamDesk: una matrícula por módulo)
ACTIONS.update({
 "Imprimir matrícula":("Se genera la matrícula en PDF con los datos del estudiante, curso, valores y plan de pago para firmar.",None),
 "Agregar comentario":("Se agrega un comentario con tu usuario y fecha al historial de la matrícula.",None),
 "Reversar y anular":("Requiere aprobación. Se revierte la matrícula: nota de crédito por lo pagado, cuotas pendientes canceladas, libro de vuelta al stock y comisión del asesor en NA. "+AUDIT,None),
})
page("DetalleMatricula.html","Detalle matrícula",shell("Matrícula 001-202602794","Estudiantes",
 hero([("Estudiante",'<a href="Ficha360.html">María Andrade</a>'),("Curso",'<a href="DetalleCurso.html">0001-2026-0767</a>'),("Programa","English for Adults (ESL) · Virtual · Grupal"),("Nivel","Módulo 7 · B1"),("Horario","Lu-Ma-Mi-Ju 19:00–21:00"),("Inicio","1 sep 2026"),("Asesor (vendor)","Carla M."),("Plan de pago","2 cuotas · cada 30 días"),("Contrato",badge("Aceptado · 28 ago 10:40 · María Andrade","ok")+'<small> · código por correo · IP registrada</small>'),("Indexado","No"),("Tipo de estudiante","Antiguo · 3.ª matrícula"),("Documento de matrícula",'<a href="#">matricula-001-202602794.pdf</a>'),("Comisión del asesor","Pendiente · se paga al cobrar")],
  only(COMERCIAL,btn("Generar factura",None,False,disabled_reason="Ya está facturada: 000021090"),True)+only(COMERCIAL+",COO",btn("Cambio de curso, horario o modalidad","CambioMatricula.html"),True)+only(ACADEMICO+",SEC",btn("Enviar enlace de clase"),True)+only(ACADEMICO+",SEC",btn("Hoja de asistencia"),True)+btn("Ver venta completa","DetalleVenta.html")+btn("Reenviar contrato para aceptación")+btn("Imprimir matrícula")+btn("Agregar comentario")+only("ASE,DIR,ADM",btn("Eliminar matrícula"),True)+only("ADM,GER,DIR,SUC",btn("Reversar y anular"),True),
  tag='<span class="hero-code">001-202602794</span>'+badge("En curso","navy")+badge("Quito","navy")+badge("Antiguo","neutral")),
 only(COMERCIAL,
 two(card("Resumen", kv(("Subtotal","$330.00"),("Descuento","-$25.00 · referido"),("Total","$305.00"),("Pagado","$305.00"),("Saldo","$0 · venta pagada en 2 cuotas"))+progress(100,"Pagado de esta matrícula")
       +kv(("Venta","multi-módulo · 4 matrículas en la factura 000021090"),("Canal de contacto","Kommo · WhatsApp"),("Paga la empresa","No"),("Matrícula firmada",'<a href="#">matricula-001-202602794.pdf</a>'))),
     card("Valores y descuentos", table(["Concepto","Valor","Dcto.","Subtotal"],[[c2("Derecho de matrícula (tuition fee)","estudiante antiguo · exonerado"),"$0","—","$0"],[c2("Valor del curso (course fee)","módulo 7 · B1"),"$250","10%","$225"],[c2("Libros y materiales","Empower B1 Combo A + B1+ Combo B"),"$80","—","$80"]])
       +kv(("Motivo del descuento","Referido · dentro del límite del asesor"),("Aprobado por","No requerido · 10% está dentro del límite del asesor"),("Observaciones","Continúa en el mismo grupo para el módulo 8"))))),
 only("COO,PRO", card("Resumen académico", kv(("Módulo","7 · B1"),("Asistencia","10/11 · 90%"),("Nota parcial","8.4"),("Estado",badge("En curso","navy")))+progress(60,"Avance del módulo 7"))),
 tabs(["Matrículas de la venta","Estado de la matrícula","Facturas y pagos","Cartera","Códigos de libros","Asistencia","Portafolio","Certificados","Comisión","Historial"],"Matrículas de la venta",roles={"Estado de la matrícula":COMERCIAL+",COO","Facturas y pagos":COMERCIAL,"Cartera":COMERCIAL,"Comisión":"ADM,GER,DIR,ASE"},panels={
  "Estado de la matrícula": flow(["Reservada","En curso","Congelada (máx. 3 meses)","Reactivada","Terminada · aprobada o reprobada","Retirada"])
     +table(["Cambio","Qué pasa","Quién aprueba","Acción"],[
       [c2("Congelar","viaje, salud o trabajo"),"Libera el cupo; guarda módulos pagados y saldo; recordatorio de regreso","Coordinación si supera 1 mes",btn("Congelar matrícula")],
       [c2("Reactivar","al volver"),"Elige un curso con cupo del mismo módulo","—",btn("Reactivar matrícula")],
       [c2("Cambio de curso","otro horario o modalidad"),"Conserva la matrícula y ajusta la diferencia de precio; si ya inició o no es nuevo, lo autoriza Académico","Comercial (nuevo y sin iniciar) · Académico",btn("Cambio de curso, horario o modalidad","CambioMatricula.html")],
       [c2("Retiro","deja el instituto"),"Nota de crédito, devolución o saldo a favor según la política","Administración de sucursal",btn("Retirar estudiante")],
       [c2("Transferir saldo","a otro estudiante"),"Nota de crédito aquí y saldo a favor en el otro","Administración de sucursal",btn("Transferir saldo")]],wide=0),
  "Matrículas de la venta": table(["Matrícula","Módulo","Curso","Total","Estado","Acción"],[["001-202602794","7 · B1",c2("0001-2026-0767","Virtual · Lu-Ma-Mi-Ju 19:00–21:00"),"$305",badge("En curso","navy"),'<a href="DetalleMatricula.html">Ver</a>'],["001-202602795","8 · B1",c2("Mismo grupo","se asigna al cerrar el módulo 7"),"$225",badge("Reservada","navy"),'<a href="DetalleMatricula.html">Ver</a>'],["001-202602796","9 · B1+",c2("Por abrir · Quito","Presencial · sábados"),"$225",badge("Por iniciar","neutral"),'<a href="DetalleMatricula.html">Ver</a>'],["001-202602797","10 · B1+",c2("Por abrir · Quito","Presencial · sábados"),"$225",badge("Por iniciar","neutral"),'<a href="DetalleMatricula.html">Ver</a>']],wide=2),
  "Facturas y pagos": table(["Factura","Fecha","Monto","Pagado","Saldo","Estado","Acción"],[["000021090","28 ago 2026","$980","$980","$0",badge("Pagada","ok"),'<a href="DetalleFactura.html">Ver</a>']])+kv(("Vinculación","la factura 000021090 está ligada a esta matrícula: servicios educativos $900 y productos $80"),("Si no tuviera factura","aquí se genera con un clic, con los ítems de la matrícula"))+row(btn("Registrar pago"),btn("Emitir nota de crédito")),
  "Cartera": table(["Cuota","Vence","Monto","Pagado","Días vencidos","Estado"],[["1 de 2","28 ago 2026","$490","$490","—",badge("Pagada","ok")],["2 de 2","27 sep 2026","$490","$490","—",badge("Pagada","ok")]])+row(btn("Enviar estado de cuenta"),btn("Registrar pago")),
  "Códigos de libros": table(["Material","ISBN","Código de activación","Entregado","Acción"],[["Empower B1 Combo A (digital pack)","9781108961516","EMP-B1-7K2Q-••••",'<a href="ReciboEntrega.html">28 ago 2026 · recibo firmado</a>',badge("Activado","ok")],["Empower B1+ Combo B (digital pack)","9781108961523","EMP-B1P-3M9X-•••• · reservado",'<a href="EntregasLibros.html">entrega pendiente · módulo 9</a>',btn("Asignar código",None,False)]]),
  "Asistencia": table(["Sesión","Fecha","Presente","Observación"],[["8","13 oct · 19:00","✓","—"],["9","14 oct · 19:00","✓","—"],["10","15 oct · 19:00","✗","Aviso previo"],["11","19 oct · 19:00","✓","—"]])+kv(("Asistencia","10 de 11 sesiones · 90%"),("Mínimo para aprobar","75%")),
  "Portafolio": table(["Módulo","Documento","Generado","Acción"],[["7",c2("Student Report · módulo 7","notas, asistencia y comentarios del profesor"),"al cerrar el módulo",badge("Se genera al calificar","neutral")],["6",c2("Student Report · módulo 6","A2 · nota 8.1 · asistencia 92%"),"28 ago 2026",btn("Ver PDF")],["5",c2("Student Report · módulo 5","A2 · nota 7.9 · asistencia 88%"),"3 jul 2026",btn("Ver PDF")]],wide=1)+kv(("Portafolio","un Student Report en PDF por módulo cerrado, como la pestaña Portfolio de TeamDesk; se adjunta al expediente y lo ve el estudiante en el portal")),
  "Certificados": table(["Módulo","Programa · modalidad · curso","Nota","Certificado","Acción"],[["7",c2("Adults · virtual","0001-2026-0767 · P. Gómez · Quito"),"8.4 · en curso",badge("Al cerrar el módulo","neutral"),"—"],["8",c2("Adults · virtual","0001-2026-0767 · P. Gómez · Quito"),"—",badge("Pendiente","neutral"),"—"]],wide=1)+kv(("Certificado de nivel B1","se emite al aprobar los módulos 7 y 8 con nota ≥ 7, con código único de verificación"))+row(btn("Emitir certificado")),
  "Comisión": kv(("Asesor","Carla M."),("Regla","2 niveles (4 módulos) · Adults virtual"),("Monto","$39.00 · tabla de niveles virtual"),("Estado",badge("Pagada en el cierre de septiembre","ok")))+row('<a href="DetalleComision.html">Ver detalle de comisiones del asesor</a>'),
  "Historial": table(["Fecha","Usuario","Acción"],[["28 ago 10:11","Carla M.","Creó la venta multi-módulo (4 matrículas) y la factura 000021090"],["28 ago 10:15","Carla M.","Adjuntó la matrícula firmada"],["28 ago 12:14","Sistema","Factura enviada a Dora a las 12:11 (2 h después de emitirla), autorizada por el SRI y enviada al cliente"],["31 ago 09:00","Sistema","Envió el enlace de clase y agregó a la estudiante al equipo de Teams"],["27 sep 17:20","Secretaría","Registró el pago de la cuota 2"]]),
 }),
 subtitle="Una matrícula por módulo, como el Enrollment de TeamDesk; la venta agrupa sus módulos en una factura"),"Detalle de matrícula")


# 8b Calificar curso (cierra el módulo: notas, pass/fail y certificados)
page("CalificarCurso.html","Calificar curso",shell("Calificar módulo 7 · 0001-2026-0767","Cursos",
 hero([("Curso","Adults · virtual · B1"),("Módulo","7 · primero del nivel B1"),("Profesor","P. Gómez"),("Horas dictadas","18 de 18 del módulo"),("Escala","0 a 10 · aprueba con 7"),("Asistencia mínima","75%")],
  btn("Importar notas del Muro"), tag='<span class="hero-code">0001-2026-0767</span>'+badge("Módulo por cerrar","warn")),
 card("Notas por estudiante", table(["Estudiante","Asistencia","Participación 40%","Quiz 30%","Examen 30%","Nota final","Resultado"],[
   [c2('<a href="Ficha360.html">María Andrade</a>',"001-202602794"),"90%","8.8","8.2","8.0","8.4",badge("Aprobado","ok")],
   [c2('<a href="Ficha360.html">Pedro Mora</a>',"001-202602846"),"85%","8.0","7.5","7.2","7.6",badge("Aprobado","ok")],
   [c2('<a href="Ficha360.html">Sofía Herrera</a>',"001-202602871"),"70%","7.5","6.8","6.4","7.0",badge("Bloqueado · asistencia","bad")],
   [c2('<a href="Ficha360.html">Andrés Pazmiño</a>',"001-202602875"),"45%","5.0","4.5","—","—",badge("Reprobado","bad")]],wide=0)
   +kv(("Aprobados","10 de 12"),("Bloqueados por asistencia","1 · decide Coordinación"),("Reprobados","1 · repite el módulo"))),
 card("Qué se dispara solo al cerrar las notas",table(["Grupo","Estudiantes","Qué recibe","Qué queda"],[
   [badge("Aprobados sin deuda","ok"),"8",c2("Correo con su nota y el siguiente módulo","enlace para confirmar y pagar"),c2("Matrícula propuesta","cupo reservado 72 h en 0001-2026-0801")],
   [badge("Aprobados con deuda","warn"),"2",c2("Nada todavía","la nota no se envía con saldo vencido"),c2("Bloqueados","Secretaría los ve en cartera")],
   [badge("Bloqueado por asistencia","bad"),"1",c2("Aviso a Coordinación","decide si se matricula"),c2("Pendiente de decisión","no se rematricula solo")],
   [badge("Reprobado","bad"),"1",c2("Llamada de Coordinación","antes de publicar la nota"),c2("Repite el módulo","rematrícula del mismo módulo")]],wide=0)
   +kv(("Secretaría","recibe la notificación y ve a los 8 listos en Rematrícula, sin esperar a que Académico le avise"),("Quién dispara","el profesor o Coordinación al cerrar el módulo en la plataforma"))
   +row(btn("Ver los avisos automáticos","Rematricula.html",kind="ghost")),extra=badge("Automático","ok")),
 two(card("Al cerrar el módulo", flow(["Speaking mock y notas (48 h)","Aprobados avanzan al módulo 8 de su compra","Nivel cerrado → certificado con código de verificación y End of level report","Reprobados: rematrícula del mismo módulo"])),
     card("Reglas del proceso de cierre", table(["Nota final","Qué pasa"],[['<span class="mono">≥ 7.00</span>',"Aprueba · Student Report en PDF a su expediente"],['<span class="mono">6.50 – 6.99</span>',"Tutorías y examen de recuperación antes de decidir"],['<span class="mono">≤ 6.49</span>',"Pierde el módulo · repite con descuento para repetir"],["Cualquiera · con deuda","No se envía la nota ni el certificado hasta regularizar el saldo"],["Menor a 7.00","Coordinación llama al estudiante o representante antes de publicar"]],wide=0)
       +kv(("Plazo","72 h después de la última clase"),("Encuesta","se envía al cerrar; el informe trimestral consolida resultados por sede")))),
 foot(btn("Cerrar módulo y emitir certificados",None,True),btn("Guardar borrador de notas"),btn("Cancelar","DetalleCurso.html")),
 subtitle="Reemplaza la vista 'Finished courses with ungraded students' de TeamDesk: el curso no se cierra sin notas"),"Calificar curso")

# 8c Exámenes internacionales (propuesta: no está en los 11 módulos del contrato)
page("ExamenesInternacionales.html","Exámenes internacionales",shell("Exámenes internacionales","Exámenes",
 hero([("Qué es","Inscripción a exámenes Cambridge, Oxford, TOEFL, SIELE y Anglia"),("Cambridge · Oxford · Anglia","se compran en Books and Bits (exams.booksandbits.ec/csol); llega confirmación por registro y cierre diario"),("TOEFL ITP · SIELE · Mock Test","se compran en la tienda en línea (WooCommerce) y Secretaría gestiona el pedido"),("Hoy en TeamDesk","tabla International Exams")],btn("Avisar que llegó un certificado")+btn("Cargar calendario anual")+btn("Ver pedidos de la tienda","Pedidos.html")+btn("Abrir Books and Bits","https://exams.booksandbits.ec/csol"),tag=badge("Requerimiento de Dirección Comercial · confirmar alcance","warn")),
 kpis([("Candidatos en la lista",agg("count","examenes"),"según filtros y sede"),("Esperando resultados",agg("count:Estado=Esperando","examenes"),"enviados al centro"),("Listos para retirar",agg("count:Estado=Listo","examenes"),"certificado en la sede"),("Entregados",agg("count:Estado=Entregado","examenes"),"cerrados"),("Falta cédula",agg("count:Estado=Falta cédula","examenes"),"pagados, sin el PDF",{"fset":"Estado=Falta cédula"})]),
 filters(search("Buscar","Candidato o cédula",w="220px"),sel("Examen",["Todos","Cambridge","Oxford","TOEFL","Anglia"],w="140px"),sel("Estado",["Todos","Inscrito","Falta cédula","Esperando resultados","Listo para retirar","Entregado"],w="190px"),actions=btn("Nuevo candidato","NuevaInscripcionExamen.html",True)),
 table(["Candidato","Sede","Examen","Factura","Puntaje","Estado","Acción"],[
  [c2("Lucía Benítez","CED 1716543210 · 17 años"),"Quito",c2("B2 First (FCE)","Cambridge · 14 nov 2026"),c2("000021101","pagada"),"—",badge("Inscrito","navy"),btn("Registrar resultado")],
  [c2("Tomás Villacrés","CED 1719876543"),"Quito",c2("C1 Advanced","Cambridge · 10 oct 2026"),c2("000021043","pagada"),"—",badge("Esperando resultados","warn"),btn("Registrar resultado")],
  [c2("Paula Ortiz","PAS AB123456"),"Valle",c2("TOEFL iBT","26 sep 2026"),c2("000021020","pagada"),"96 · B2",badge("Listo para retirar","ok"),'<a href="EntregaCertificado.html">Entregar certificado</a>'],
  [c2("Daniel Paz","CED 1803456789"),"Ambato",c2("Oxford Test of English","19 sep 2026"),c2("000020998","pagada"),"128 · B2",badge("Entregado","neutral"),'<a href="ActaCertificado.html">Ver acta</a>'],
  [c2("Emilia Torres","CED 1724567890 · 12 años"),"Valle",c2("A2 Key for Schools","Cambridge · 5 dic 2026"),c2("000021105","crédito"),"—",badge("Inscrito","navy"),btn("Registrar resultado")],
  [c2("Gabriel Mora","CED 1712349876"),"Quito",c2("Intermediate","Anglia · 28 nov 2026"),c2("000021110","pagada"),"—",badge("Inscrito","navy"),btn("Registrar resultado")],
  [c2("Sebastián Ríos","Cliente externo · sin cédula adjunta"),"Quito",c2("B1 Preliminary","Cambridge · 5 dic 2026 · cierra 15 nov"),c2("000021112","pagada"),"—",badge("Falta cédula","bad"),btn("Pedir cédula")]],sede=1,wide=0,tid="examenes"),
 card("Reporte por examen", table(["Examen","Internos","Externos","Importe","Asesor con más ventas"],[["B2 First (FCE)","12","5","$3,995","Carla M."],["C1 Advanced","4","3","$1,925","Diego R."],["TOEFL iBT","2","6","$1,600","Ana P."]])),
 card("Flujo", flow(["Factura emitida antes de inscribir","Datos y cédula en PDF (obligatoria)","Fecha con 20 días de anticipación","Inscripción en el centro autorizado","Esperando resultados","Puntaje y nivel","Listo para retirar","Entregado con firma"])),
 subtitle="Propuesta para validar con Cambridge: hoy se gestiona en la tabla International Exams de TeamDesk"),"Exámenes internacionales")


# ===== Procesos comerciales (documento de Dirección Comercial, oct 2026) =====
CONCEPTOS=[("Servicios educativos","formación vendida · base de metas",CH[0]),("Inscripción","derecho de matrícula",CH[1]),("Materiales","libros y digital packs",CH[2]),("Exámenes internacionales","Cambridge, Oxford, TOEFL, Anglia",CH[3]),("Traducciones","las registra Secretaría",CH[4] if len(CH)>4 else CH[0]),("Mercadería","tomatodos, camisetas, otros",CH[5] if len(CH)>5 else CH[1])]

# Detalle de venta: la compra completa con módulos, facturas, pago único y aplicaciones de saldo
page("DetalleVenta.html","Detalle de venta",shell("Venta V-2026-0412","Tablero comercial",
 hero([("Estudiante",'<a href="Ficha360.html">María Andrade</a>'),("Asesor original","Carla M."),("Sede","Quito"),("Fecha de venta","28 ago 2026"),("Clasificación","Continuidad"),("Origen","Referido · Kommo KM-48213"),("Programa · modalidad","Adults (ESL) · Virtual"),("Compra","3 módulos · B1 y B1+")],
  btn("Corregir clasificación")+btn("Exportar"),
  progress(33,"Aplicado a matrículas · $200 de $600 pagados"),
  tag='<span class="hero-code">V-2026-0412</span>'+badge("Pagada","ok")+badge("Saldo a favor $400","navy")),
 kpis([("Valor total vendido","$600","servicios educativos de 3 módulos"),("Facturado a la fecha","$200","1 factura · módulo 7"),("Cobrado","$600","pago único · 28 ago"),("Saldo a favor","$400","para los módulos 8 y 9")]),
 two(card("Conceptos de la venta", table(["Concepto","Valor","Cuenta para metas"],[["Servicios educativos (3 módulos × $200)","$600",badge("Sí","ok")],["Inscripción","$0 · exonerada",badge("No","neutral")],["Materiales","se venden aparte",badge("No","neutral")]])),
     card("Fechas de la venta", table(["Evento","Fecha","Monto"],[["Venta","28 ago 2026","$600"],["Factura módulo 7","28 ago 2026","$200"],["Pago único","28 ago 2026","$600"],["Aplicación de saldo · módulo 8","3 nov 2026 (programada)","$200"],["Aplicación de saldo · módulo 9","ene 2027 (programada)","$200"]]))),
 card("Módulos, matrículas, facturas y aplicaciones del saldo", table(["Módulo","Matrícula","Factura","Pagado con","Estado","Acción"],[
   [c2("Módulo 7 · B1","0001-2026-0767 · Virtual"),"001-202602794","000021090","pago PG-0942 · $200",badge("En curso","navy"),'<a href="DetalleMatricula.html">Ver</a>'],
   [c2("Módulo 8 · B1","mismo grupo · inicia 3 nov"),"por crear (Secretaría)","por emitir","saldo a favor · $200",badge("Pendiente de continuidad","warn"),'<a href="MatriculaContinuidad.html">Matricular</a>'],
   [c2("Módulo 9 · B1+","por abrir · sábados"),"por crear (Secretaría)","por emitir","saldo a favor · $200",badge("Pagado · sin curso aún","neutral"),'<a href="MatriculaContinuidad.html">Matricular</a>']],wide=0)
   +kv(("Pago único","PG-0942 · transferencia · $600 · validado por Contabilidad y confirmado por Secretaría"),("Regla","cada aplicación consume el saldo sin generar otra venta ni otro cobro"))),
 card("Historial", table(["Fecha","Usuario","Acción"],[["28 ago 10:11","Carla M.","Creó la venta (3 módulos · nivel completo B1 + módulo 9)"],["28 ago 10:20","Carla M.","Registró el pago de $600 y subió el comprobante"],["28 ago 16:05","Contabilidad","Validó la transferencia"],["28 ago 16:30","Secretaría","Confirmó el pago en el sistema"]])),
 subtitle="La compra completa: valor vendido, módulos, facturas, pago único y saldo a favor, sin duplicar ventas ni cobros"),"Detalle de venta")

# Matrícula de continuidad (Secretaría): aplica el saldo a favor
page("MatriculaContinuidad.html","Matrícula de continuidad",shell("Matrícula de continuidad","Facturación",
 wizcard(step(1,"Estudiante y venta original", kv(("Estudiante","María Andrade"),("Venta","V-2026-0412 · asesor original Carla M."),("Saldo a favor","$400.00"),("Módulos pagados por cursar","8 y 9")))
  +step(2,"Siguiente módulo y curso", form([("Módulo","Módulo 8 · B1","select",["Módulo 8 · B1","Módulo 9 · B1+"],True),("Curso","0001-2026-0767 · Virtual · Lu-Ma-Mi-Ju 19:00–21:00 · 12/15","select",["0001-2026-0767 · Virtual · Lu-Ma-Mi-Ju 19:00–21:00 · 12/15","0001-2026-0781 · Presencial Quito · Sa 09:00–13:00 · 9/15"],True)],cols=2))
  +step(3,"Aplicar el saldo y facturar el módulo", table(["Concepto","Monto"],[["Valor del módulo 8 (precio de la venta original)","$200.00"],["Aplicado desde el saldo a favor","-$200.00"],["A cobrar ahora","$0.00"],["Saldo a favor que queda","$200.00"]])
     +kv(("Factura","se emite la del módulo 8, relacionada con la misma venta y el mismo pago"),("Para metas y comisiones","no cuenta como venta nueva ni como cobro del mes")))),
 foot(btn("Aplicar saldo a favor",None,True),btn("Emitir factura del módulo"),btn("Cancelar","Facturas.html")),
 subtitle="Secretaría matricula en el siguiente módulo usando el saldo ya pagado"),"Matrícula de continuidad")

# Inscripción a examen internacional (venta, factura, pago e inscripción)
page("NuevaInscripcionExamen.html","Inscripción a examen",shell("Nueva inscripción a examen internacional","Exámenes",
 wizcard(step(1,"Cliente y destinatario de la factura", form([("Tipo de cliente","Estudiante de Cambridge","select",["Estudiante de Cambridge","Cliente externo"],True),("Estudiante","Lucía Benítez · CED 1716543210","text",None,False,"Si es estudiante se reutiliza su ficha"),("Facturar a","Su madre · Carmen Ortiz · CED 1705432198","select",["La misma candidata","Su madre · Carmen Ortiz · CED 1705432198","Empresa","Otra persona"],True,"El destinatario puede ser distinto del candidato")],cols=3)+row(btn("Pedir los datos al cliente",kind="ghost")))
  +step(2,"Examen, tarifa y pago", form([("Categoría","Cambridge","select",["Cambridge","Oxford","TOEFL","Anglia"],True),("Examen","B2 First (FCE)","select",["A2 Key","B1 Preliminary","B2 First (FCE)","C1 Advanced"],True),("Tarifa vigente","$235.00","text",None,False,"Automático"),("Forma de pago","Tarjeta de crédito","select",["Efectivo","Tarjeta de crédito","Tarjeta de débito","Transferencia","Depósito"],True)],cols=4)
     +form([("Número de factura","000021101","text",None,True,"Obligatorio: la factura se emite antes de inscribir y es el respaldo del pago")],cols=3)+kv(("Orden","primero la factura y después la inscripción"),("Validación del pago","posterior, por Contabilidad")))
  +step(3,"Datos de quien rendirá el examen", form([("Apellidos","Benítez Ortiz","text",None,True),("Nombres","Lucía","text",None,True),("Género","Femenino","select",["Femenino","Masculino","Otro"],True),("Identificación","1716543210","text",None,True),("Fecha de nacimiento","2001-05-14","date",None,True),("Celular","099 000 0031","tel",None,True),("Correo","lucia.b@ejemplo.com","email",None,True,"Para las comunicaciones del examen")],cols=4)
     +'<div class="doc-req" data-exam-doc>'+field("Cédula del candidato en PDF","","file",None,True,"Obligatoria: sin este documento no se puede registrar el examen")+'<div class="doc-status" data-doc-status role="status"><b>Falta el PDF de la cédula</b><span>Se contrasta con los nombres y la fecha de nacimiento</span></div></div>'+row(btn("Pedir la cédula al cliente",kind="ghost"))+'<script src="assets/examen.js"></script>')
  +step(4,"Fecha del calendario anual", table(["Fecha del examen","Sede","Cierre de inscripción","Faltan","Disponible","Acción"],[["14 nov 2026","Quito","25 oct","22 días",badge("Sí · cierra en 2 días","warn"),"—"],["5 dic 2026","Quito","15 nov","43 días",badge("Sí","ok"),"—"],["7 nov 2026","Valle","18 oct","15 días",badge("No · menos de 20 días","bad"),btn("Pedir excepción de fecha",kind="ghost")]],wide=0)
     +kv(("Regla","la inscripción se cierra 20 días antes del examen"),("Hoy","23 oct 2026"),("Con menos de 20 días","solo con excepción de Coordinación; no está garantizada")))
  +step(5,"Verificar con el cliente y enviar", kv(("Revisar","datos, examen y fecha con el cliente"),("Orden","factura → datos y cédula en PDF → fecha → inscripción"))+row(btn("Enviar resumen al cliente")))),
 foot('<button type="button" class="btn btn-primary" data-exam-submit data-next="ExamenesInternacionales.html">Inscribir candidato</button>',btn("Guardar pendiente de cédula",kind="ghost"),btn("Cancelar","ExamenesInternacionales.html",kind="ghost")),
 subtitle="Venta, factura, pago e inscripción vinculados; candidato separado del pagador"),"Inscripción a examen")

# Venta de mercadería
page("VentaMercaderia.html","Venta de mercadería",shell("Venta de mercadería","Facturación",
 wizcard(step(1,"Cliente y factura", form([("Cliente","María Andrade · CED 1712345678","text",None,True,"Estudiante registrado o cliente externo"),("Facturar a","La misma estudiante","select",["La misma estudiante","Consumidor final","Otra persona"],True)],cols=2))
  +step(2,"Producto", table(["Producto","Precio","Stock en tu sede","Cantidad"],[["Tomatodo Cambridge","$12.00 · IVA incluido",badge("18","ok"),"1"],["Camiseta Summer Camp · talla M","$15.00",badge("4","warn"),"0"],["Cuaderno Cambridge","$4.50",badge("0","bad"),"0"]]))
  +step(3,"Pago y entrega", form([("Forma de pago","Efectivo","select",["Efectivo","Tarjeta de débito","Tarjeta de crédito","Transferencia"],True),("Monto","$12.00","text",None,False,"Automático")],cols=2)
     +kv(("Al guardar","factura de mercadería, pago registrado y stock descontado; luego se entrega el artículo")))),
 foot(btn("Registrar venta y entregar",None,True),btn("Cancelar","Facturas.html")),
 subtitle="La mercadería se registra aparte de los servicios educativos, la inscripción y los materiales"),"Venta de mercadería")

# Informe mensual de comisiones del asesor (anexo 1)
page("InformeComisiones.html","Informe de comisiones",shell("Mi informe de comisiones · Octubre 2026","Comisiones",
 flow(["Asesor revisa y envía","Dirección Comercial revisa","Administración revisa y asigna el pago"]),
 kpis([("Matrículas del mes","11","7 de 2+ módulos · 2 de 1 módulo · 3 por horas"),("Servicios educativos","$4,201.40","base de la meta y de la comisión"),("Total de facturas","$4,962.40","incluye inscripción y materiales"),("Ticket","$451.13","por matrícula · $381.95 en servicios")]),
 card("Registro mensual de matrículas · base del cálculo de comisiones", filters(sel("Grupo",["Todos","2 módulos o más","1 módulo","Horas","Summer y cursos cortos","Estudiante existente","Venta en otra sede"],w="200px"),sel("Modalidad",["Todas","Presencial","Virtual","Híbrido"],w="140px"),actions='<span class="result-count" aria-live="polite"></span>'+btn("Exportar Excel"))
   +table(["Fecha","Estudiante","Módulos vendidos","Matrícula","Total factura","Servicios educativos","Modalidad","Programa","Grupo"],[
   ["02 oct",c2('<a href="DetalleVenta.html">'+"Sofía Herrera</a>","V-2026-0398"),"2",'<span class="mono">001-202603218</span>',"$542.00","$432.00","Presencial","English for Teens","2 módulos o más"],
   ["03 oct",c2('<a href="DetalleVenta.html">'+"Gabriel Mora</a>","V-2026-0411"),"2",'<span class="mono">001-202603241</span>',"$573.60","$453.60","Presencial","English for Adults","2 módulos o más"],
   ["07 oct",c2('<a href="DetalleVenta.html">'+"Valeria Cedeño</a>","V-2026-0404"),"2",'<span class="mono">001-202603236</span>',"$419.50","$351.00","Virtual","English for Adults Virtual","2 módulos o más"],
   ["08 oct",c2('<a href="DetalleVenta.html">'+"Andrés Pazmiño</a>","V-2026-0403"),"1",'<span class="mono">001-202603230</span>',"$336.00","$252.00","Presencial","English for Adults","1 módulo"],
   ["10 oct",c2('<a href="DetalleVenta.html">'+"Camila Sánchez</a>","V-2026-0401"),"1",'<span class="mono">001-202603233</span>',"$263.50","$195.00","Virtual","English for Adults Virtual","1 módulo"],
   ["12 oct",c2('<a href="DetalleVenta.html">'+"Julián Morejón</a>","V-2026-0406"),"40 horas normales",'<span class="mono">001-202603238</span>',"$675.00","$640.00","Presencial","Tailored (one to one)","Horas"],
   ["14 oct",c2('<a href="DetalleVenta.html">'+"Dana Pérez</a>","V-2026-0408"),"20 horas normales",'<span class="mono">001-202603240</span>',"$337.50","$320.00","Presencial","Tailored (one to one)","Horas"],
   ["15 oct",c2('<a href="DetalleVenta.html">'+"Fernanda Flor</a>","V-2026-0409"),"18 horas preparatorias",'<span class="mono">001-202603242</span>',"$325.30","$307.80","Virtual","Tailored (one to one)","Horas"],
   ["16 oct",c2('<a href="DetalleVenta.html">'+"Emilia Ludeña</a>","V-2026-0410"),"1",'<span class="mono">001-202603244</span>',"$220.00","$170.00","Presencial","Summer for Kids","Summer y cursos cortos"],
   ["18 oct",c2('<a href="DetalleVenta.html">'+"Julina Rosero</a>","V-2026-0412 · ya era estudiante"),"1",'<span class="mono">001-202603250</span>',"$210.00","$160.00","Presencial","English for Teens","Estudiante existente"],
   ["20 oct",c2('<a href="DetalleVenta.html">'+"Paula Ortiz</a>","V-2026-0407 · vendida en Quito"),"4",'<span class="mono">001-202603252</span>',"$1,060.00","$920.00","Virtual","English for Adults Virtual","Venta en otra sede"]],hide=(8,),wide=1)
   +kv(("Total","11 matrículas · total facturas $4,962.40 · servicios educativos $4,201.40"),("Ticket","$451.13 por matrícula (facturas) · $381.95 (servicios educativos)"),("Mismo formato","que el 'Reporte para comisiones' mensual: fecha, estudiante, módulos u horas vendidos, matrícula, total de facturas, servicios educativos, modalidad, programa y vendedor, agrupado en bloques"),("Comisión","Administración la calcula con estas filas: base de la sede, módulos sueltos, niveles por módulos vendidos, one to one por horas, summer camp y bonos (Reglas de comisión)"))),
 card("Cobros del mes de ventas anteriores", table(["Venta original","Fecha de venta","Asesor original","Cobrado en octubre","Cuenta como"],[[c2('<a href="DetalleVenta.html">V-2026-0371</a>',"Gabriela Núñez · cuota 2"),"18 sep","Carla M.","$225",badge("Cobro, no venta nueva","navy")],[c2('<a href="DetalleVenta.html">V-2026-0365</a>',"Mateo Salazar · saldo"),"5 sep","Carla M.","$755",badge("Cobro, no venta nueva","navy")]])),
 foot(only("ASE",btn("Enviar a Dirección Comercial",None,True),True)+only("DIR",btn("Aprobar y enviar a Administración",None,True),True)+only("ADM,GER",btn("Asignar pago de comisión",None,True),True)+only("DIR,ADM,GER",btn("Devolver con observaciones"),True)+btn("Volver","Comisiones.html")),
 subtitle="Reemplaza el registro manual del asesor: ventas, servicios educativos y cobros de ventas anteriores con su asesor original"),"Informe de comisiones del asesor")

# Tablero comercial (diario y mensual) y consolidado de Dirección Comercial (anexo 2)
conc_tbl=table(["Concepto","Hoy","Mes","Meta","Cumplimiento"],[[c2("Servicios educativos","base de metas"),"$1,240",sv("$18,460","$9,820","$4,310","$2,630","$1,700"),"$20,000",badge("92%","warn")],["Inscripción","$80","$1,520","—","—"],["Materiales","$160","$2,880","—","—"],["Exámenes internacionales","$235","$3,290","—","—"],["Traducciones","$0","$420","—","—"],["Mercadería","$27","$310","—","—"]],wide=0,hide=(3,))
VENTAS=[  # (fecha, estudiante, venta, origen, origen_sub, producto, programa, modalidad, clasificación, servicios, total, pagada, asesor, sede)
 ("23 oct","Lorena Paz","V-2026-0418","Contacto Web","formulario de la web","Mock Test Internacional · B2","Exam Preparation","Presencial","Nueva",45,45,"Sí · 23 oct","Carla M.","Quito"),
 ("23 oct","Tomás Villacrés","V-2026-0417","Walk in","Fachada o sector","1 módulo · A2","English for Adults","Presencial","Reingreso",252,336,"Sí · 23 oct","Diego R.","Valle"),
 ("22 oct","Valeria Cedeño","V-2026-0416","Instagram","Meta Ads · Instagram","2 módulos · 1 nivel B2","English for Adults","Virtual","Nueva",351,419.5,"No · 2 cuotas","Carla M.","Quito"),
 ("22 oct","Emma Toro","V-2026-0415","Test Online","test de nivel en la web","2 módulos · Eaglets","Cambridge Eaglets (preescolar)","Presencial","Nueva",380,470,"Sí · 22 oct","Carla M.","Quito"),
 ("21 oct","Grupo Nova · 3 ejecutivos","V-2026-0414","Convenios empresariales","Grupo Nova","20 horas · one to one Business","Business English","Presencial","Nueva",960,1080,"No · factura global 30 días","Sofía L.","Ambato"),
 ("20 oct","Paula Ortiz","V-2026-0413","Referencia / Referido","por María Andrade","4 módulos · B1 y B1+","English for Adults","Virtual","Nueva",920,1060,"Sí · 20 oct","Carla M.","Quito"),
 ("19 oct","María Andrade","V-2026-0412","Exalumno","continuidad","3 módulos · 1 nivel","English for Adults","Virtual","Continuidad",600,680,"Sí · 19 oct","Carla M.","Quito"),
 ("18 oct","Gabriel Mora","V-2026-0411","Instagram","Meta Ads · Instagram","2 módulos · 1 nivel A1","English for Teens","Presencial","Nueva",432,542,"Sí · 18 oct","Carla M.","Quito"),
 ("17 oct","Pedro Mora","V-2026-0409","Walk in","Redes sociales orgánicas","1 módulo · B1","English for Adults","Virtual","Reingreso",195,263.5,"No · saldo $250","Diego R.","Valle"),
 ("17 oct","Martín Ortega","V-2026-0405","Referencia / Referido","por Pedro Mora","4 módulos · 2 niveles","English for Adults","Presencial","Nueva",880,1060,"No · 2 cuotas","Ana P.","Cuenca"),
 ("16 oct","Camila Sánchez","V-2026-0401","Convenios empresariales","Clínica Santa Fe","2 módulos · 1 nivel A2","English for Adults","Presencial","Nueva",460,573.6,"Sí · 16 oct","Sofía L.","Ambato"),
 ("16 oct","Lucía Benítez","V-2026-0399","Facebook","Meta Ads · Facebook","Traducción · 4 páginas","Servicios","Virtual","Nueva",60,60,"Sí · 16 oct","Carla M.","Quito"),
 ("15 oct","Julián Morejón","V-2026-0398","WhatsApp","chat directo","40 horas · one to one","Tailored","Presencial","Nueva",640,675,"Sí · 15 oct","Diego R.","Valle"),
 ("14 oct","Dana Pérez","V-2026-0397","TikTok","TikTok Ads","20 horas · one to one","Tailored","Presencial","Nueva",320,337.5,"Sí · 14 oct","Sofía L.","Ambato"),
 ("13 oct","Andrés Pazmiño","V-2026-0396","Alianzas","Banco del Valle · 10%","1 módulo · A2","English for Adults","Presencial","Nueva",226.8,310,"No · 3 cuotas","Diego R.","Valle"),
 ("10 oct","Sofía Herrera","V-2026-0395","Facebook Forms","formulario de la pauta","2 módulos · 1 nivel B1","English for Teens","Presencial","Nueva",432,542,"Sí · 10 oct","Carla M.","Quito"),
 ("09 oct","Familia Rojas · Kids","V-2026-0394","Walk in","Pauta digital visualizada","2 módulos · Kids 2","English for Kids","Presencial","Nueva",395,501.25,"Sí · 09 oct","Sofía L.","Ambato"),
 ("08 oct","Esteban Ruiz","V-2026-0393","Contacto Web","formulario de la web","TOEFL ITP","Exam Preparation","Presencial","Nueva",60,60,"Sí · 08 oct","Carla M.","Quito"),
 ("07 oct","Mateo Salazar","V-2026-0392","Referencia / Referido","hermano matriculado","2 módulos · A1","English for Kids","Presencial","Nueva",380,420,"No · 2 cuotas","Sofía L.","Ambato"),
 ("06 oct","Daniela Cruz","V-2026-0391","Feria","feria universitaria","2 módulos · 1 nivel B1","English for Adults","Virtual","Nueva",351,419.5,"Sí · 06 oct","Ana P.","Cuenca"),
 ("03 oct","Gabriela Núñez","V-2026-0390","Exalumno","volvió tras 4 meses","2 módulos · A2","English for Adults","Presencial","Reingreso",450,475,"Sí · 03 oct","Carla M.","Quito"),
 ("02 oct","Marco Vinueza","V-2026-0389","Instagram","Meta Ads · Instagram","Mock Test Internacional · C1","Exam Preparation","Presencial","Nueva",45,45,"Sí · 02 oct","Carla M.","Quito"),
 ("01 oct","Joaquín Vivar","V-2026-0388","WhatsApp","chat directo","2 módulos · Teens A2","English for Teens","Presencial","Nueva",384,476.5,"Sí · 01 oct","Diego R.","Valle"),
 ("30 sep","Ana Lucía Torres","V-2026-0386","Otros","prensa","Curso de español · A1","Spanish","Virtual","Nueva",300,330,"Sí · 30 sep","Carla M.","Quito"),
 ("28 sep","Renata Vallejo","V-2026-0384","Instagram","Meta Ads · Instagram","2 módulos · 1 nivel A1","English for Adults","Virtual","Nueva",351,419.5,"Sí · 12 oct","Diego R.","Valle"),
 ("25 sep","Carlos Guamán","V-2026-0381","Referencia / Referido","por Gabriela Núñez","1 módulo · B1","English for Adults","Presencial","Continuidad",252,336,"Sí · 25 sep","Carla M.","Quito"),
]
def ventas_rows():
    out=[]
    for f,est,v,o,osub,prod,prog,mod,cls,serv,tot,pag,ase,sede in VENTAS:
        out.append([f,c2(f'<a href="DetalleVenta.html">{est}</a>',f"{v} · {cls.lower()}"),c2(o,osub),prod,prog,mod,cls,f"${serv:,.2f}",f"${tot:,.2f}",badge(pag,"ok" if pag.startswith("Sí") else "warn"),f"{ase} · {sede}",sede,'<a href="DetalleVenta.html">Ver venta</a>'])
    return out
ventas_tbl=table(["Fecha de venta","Venta · estudiante","Origen","Producto o servicio","Programa","Modalidad","Clasificación","Servicios educativos","Total facturado","Pagada por completo","Asesor · sede","Sede","Acción"],ventas_rows(),sede=11,hide=(4,5,6,11),wide=1,tid="ventas")
# ================= INFORME MENSUAL DE SEDE (R-12 "Mediciones mensuales" + R-13 MP-MKT-04) =================
def _reparto(total, pesos):
    """Reparte un entero según pesos con el método del mayor residuo: la suma siempre es exactamente total."""
    s=sum(pesos) or 1; base=[total*p/s for p in pesos]; ent=[int(b) for b in base]
    for i in sorted(range(len(pesos)), key=lambda i: base[i]-ent[i], reverse=True)[:total-sum(ent)]: ent[i]+=1
    return ent
EST_DIG=["WhatsApp","Instagram","Facebook","Facebook Forms","TikTok","Test Online","Contacto Web"]
EST_DIR=["Walk in","Referencia / Referido","Exalumno","Convenios empresariales","Alianzas","Feria","Otros"]
_INF_SEDES={  # matrículas del mes · Valle replica el corte de referencia del documento (65)
 "Quito":{"tot":92,"seed":1},"Valle de los Chillos":{"tot":65,"seed":2},"Ambato":{"tot":41,"seed":3}}
def _inf_data(tot, seed):
    pesos=[14,9,6,5,3,4,5, 12,10,6,3,2,2,1]
    pesos=[p+((i*seed)%3) for i,p in enumerate(pesos)]   # cada sede con su propia mezcla de canales
    g_can=_reparto(tot,pesos)
    conv=[12,6,5,9,4,18,10, 45,38,40,30,25,15,20]
    leads=[max(g, round(g*100/c)) if g else 3 for g,c in zip(g_can,conv)]
    perd=[max(0,round((l-g)*0.55)) for l,g in zip(leads,g_can)]
    pago=[_reparto(g,[5,3,2]) for g in g_can]          # completas, cuotas, abonos por canal
    desc=_reparto(tot,[38,62]); mod=_reparto(tot,[44,30,6,12,8]); eta=_reparto(tot,[6,22,24,48])
    srv=[3+seed,6-seed%2,4+seed,2]                      # pruebas internacionales, summer, traducciones, español
    walk=_reparto(g_can[7],[30,22,14,12,8,6,4,4])
    return dict(tot=tot,can=g_can,leads=leads,perd=perd,pago=pago,desc=desc,mod=mod,eta=eta,srv=srv,walk=walk)
def _inf_sum(a,b):
    if isinstance(a,list): return [_inf_sum(x,y) for x,y in zip(a,b)]
    return a+b
def _pct(n,t): return f"{(n*100/t if t else 0):.0f}%"
def informe_panel(nombre, d):
    tot=d["tot"]; can=EST_DIG+EST_DIR; nd=len(EST_DIG)
    comp=sum(p[0] for p in d["pago"]); cuo=sum(p[1] for p in d["pago"]); abo=sum(p[2] for p in d["pago"])
    L=sum(d["leads"]); P=sum(d["perd"]); G=sum(d["can"]); sinc=round((L-G-P)*0.45); sql=L-G-P-sinc
    gd=sum(d["can"][:nd]); gr=G-gd; ld=sum(d["leads"][:nd]); lr=L-ld
    s_tot=sum(d["srv"])
    cuadre=all(x==tot for x in (comp+cuo+abo, gd+gr, sum(d["desc"]), sum(d["mod"]), sum(d["eta"]), G))
    head=(kpis([("Total matrículas de la sede",str(tot),"completas + en cuotas + abonos"),("Completas",f"{comp}",f"{_pct(comp,tot)} · pago total al inscribirse"),("En cuotas",f"{cuo}",f"{_pct(cuo,tot)} · financiamiento"),("Con abono",f"{abo}",f"{_pct(abo,tot)} · separa el cupo"),("Con descuento",f"{d['desc'][0]}",f"{_pct(d['desc'][0],tot)} frente a tarifa plena")])
      +kpis([("Leads recibidos",f"{L}",f"digitales {ld} · directas {lr}"),("Sin contactabilidad",f"{sinc}","no responde · Kommo"),("Calificados (SQL)",f"{sql}","con interés y perfil validado"),("Perdidos",f"{P}","no concretaron"),("Ganados",f"{G}",f"= matrículas · conversión {_pct(G,L)}"),("Servicios adicionales",f"{s_tot}","no suman a matrículas")])
      +info_line(f'Cuadre único: las {tot} matrículas cuadran en condición de pago, estrategia, descuento, modalidad y grupo etario. '+(badge("Cuadra","ok") if cuadre else badge("No cuadra · revisar","bad"))))
    rows=[]
    for i,c in enumerate(can):
        rows.append([c,"Digital" if i<nd else "Directa",str(d["pago"][i][0]),str(d["pago"][i][1]),str(d["pago"][i][2]),str(d["can"][i])])
    t_canal=table(["Canal","Estrategia","Completas","En cuotas","Abono","Total"],rows)
    funnel=table(["Medio","Estrategia","Leads","Perdidos","Ganados","Conversión"],[[can[i],"Digital" if i<nd else "Directa",str(d["leads"][i]),str(d["perd"][i]),str(d["can"][i]),_pct(d["can"][i],d["leads"][i])] for i in range(len(can))])
    walk_lab=["Fachada o sector","Pauta digital vista","Asociación de marca","Redes orgánicas","Google o IA","Ferias","Prensa","Conocía la marca"]
    comp_card=card("Participación del mes",
        '<h4 class="section-title">Condición de pago</h4>'+hbars([("Completas",round(comp*100/tot)),("En cuotas",round(cuo*100/tot)),("Abono",round(abo*100/tot))])
        +'<h4 class="section-title">Estrategia</h4>'+hbars([("Digitales",round(gd*100/tot)),("Directas y referencias",round(gr*100/tot))])
        +'<h4 class="section-title">Descuento</h4>'+hbars([("Con descuento",round(d["desc"][0]*100/tot)),("Tarifa plena",round(d["desc"][1]*100/tot))]))
    mod_card=card("Por modalidad y grupo etario",
        '<h4 class="section-title">Modalidad académica</h4>'+hbars(list(zip(["Cursos presencial","Cursos virtual","Online puro","One to one","Summer camp"],d["mod"])),unit=" ")
        +'<h4 class="section-title">Grupo etario</h4>'+hbars(list(zip(["Pre-School","Kids","Teens","Adults"],d["eta"])),unit=" "))
    srv_card=card("Servicios adicionales y walk-in",
        '<h4 class="section-title">Servicios adicionales por categoría</h4>'+hbars(list(zip(["Pruebas internacionales","Summer camp","Traducciones","Curso de español"],d["srv"])),unit=" ")
        +f'<h4 class="section-title">Walk-in ganados ({d["can"][7]}) · cómo nos conocieron</h4>'+hbars([(l,round(v*100/(d["can"][7] or 1))) for l,v in zip(walk_lab,d["walk"]) if v]))
    meses=["May","Jun","Jul","Ago","Sep","Oct"]; k=tot/65
    evo=two(card("Evolución mensual",linechart(meses,{"Completas":[round(v*k) for v in (28,30,26,31,29,comp*65/tot)],"En cuotas":[round(v*k) for v in (18,17,20,19,21,cuo*65/tot)],"Abonos":[round(v*k) for v in (12,11,13,10,12,abo*65/tot)]})),
            card("Leads recibidos frente a ganados",linechart(meses,{"Recibidos":[round(v*k) for v in (420,455,430,470,445,L*65/tot)],"Ganados":[round(v*k) for v in (58,61,55,66,60,65)]})))
    # R-13 MP-MKT-04 4.7: ventas por canal contra meta, precio lleno frente a descuento
    metas=_reparto(round(tot*1.08),[14,9,6,5,3,4,5,12,10,6,3,2,2,1])
    vrows=[]
    for i,c in enumerate(can):
        real=d["can"][i]; m=metas[i] or 1; con_d=_reparto(real,[38+(i*7)%30,62-(i*7)%30])[0]
        cump=round(real*100/m); alerta=cump<80 or (real and con_d*100/real>50)
        vrows.append([c,str(m),str(real),f"{cump}%",str(real-con_d),str(con_d),badge("Acción correctiva","warn") if alerta else badge("En meta","ok")])
    ventas=card("Ventas por canal frente a la meta · precio lleno y con descuento",table(["Canal","Meta","Real","Cumplimiento","Precio lleno","Con descuento","Estado"],vrows,wide=0)
        +kv(("Regla de alerta","canal con cumplimiento menor a 80 % o con más del 50 % de sus ventas con descuento (propuesta a validar del manual de marketing)"),("Metas","se registran por canal y sede en la matriz de metas; sin meta aprobada no se calcula cumplimiento")))
    fuera=card("Costo por matrícula y ROAS por canal",'<p>'+badge("Propuesta · fuera del alcance del contrato actual")+' Requiere la inversión de pauta de Meta, Google y TikTok y conectores a esas plataformas (M11 solo incluye Kommo, Moodle y Dora). Con la inversión cargada a mano se podría calcular por canal y sede.</p>')
    return (head+card("Matrículas por estrategia y forma de pago",t_canal)
            +card(f"Embudo por medio · digitales {_pct(gd,ld)} · directas y referencias {_pct(gr,lr)} de conversión",funnel)
            +'<div class="grid grid-3">'+"".join(f'<div class="g-cell">{c}</div>' for c in (comp_card,mod_card,srv_card))+'</div>'+evo+ventas+fuera)
def informe_mensual():
    ds={n:_inf_data(v["tot"],v["seed"]) for n,v in _INF_SEDES.items()}
    cons=None
    for d in ds.values(): cons=d if cons is None else {k:(_inf_sum(cons[k],d[k]) if k!="tot" else cons[k]+d[k]) for k in d}
    noms=list(ds)+["Consolidado"]; panels=[informe_panel(n,ds[n]) for n in ds]+[informe_panel("Consolidado",cons)]
    return ('<div class="kv"><span><span class="k">Informe de</span> octubre 2026 · fuente: matrículas de la plataforma y estados de Kommo</span></div>'
            +seg(noms,panels,label="Sede del informe")+row(btn("Exportar Excel"),btn("Descargar PDF")))
# ================= DICCIONARIO DE MÉTRICAS (R-12, los dos descriptivos de Cambridge) =================
_IG="#tab-indicadores-y-graficos"; _IM="#tab-informe-mensual-de-sede"
DICC=[  # (grupo, indicador, qué mide, fórmula, formato, dónde se ve, ancla)
 ("Tarjetas","Ingreso total","Facturación neta por matrículas y servicios complementarios","∑ ingresos netos (matrículas + servicios)","$","Indicadores y gráficos · Resumen",_IG),
 ("Tarjetas","Número de matrículas","Inscripciones formalizadas en el período","conteo(matrículas efectivas)","#","Indicadores y gráficos · Resumen",_IG),
 ("Tarjetas","Número de niveles vendidos","Módulos o niveles adquiridos; una matrícula puede agrupar varios","∑ niveles adquiridos por matrícula","#","Indicadores y gráficos · Resumen",_IG),
 ("Tarjetas","Ticket promedio","Valor medio por matrícula","ingresos por matrículas ÷ número de matrículas","$","Indicadores y gráficos · Resumen",_IG),
 ("Tarjetas","Programas one to one vendidos","Matrículas en clases personalizadas","conteo(matrículas con modalidad one to one)","#","Indicadores y gráficos · Resumen",_IG),
 ("Tarjetas","Certificados vendidos","Derechos de certificación o exámenes facturados","conteo(ventas de categoría certificados)","#","Indicadores y gráficos · Resumen",_IG),
 ("Tarjetas","Traducciones vendidas","Servicios de traducción facturados","conteo(ventas de categoría traducciones)","#","Indicadores y gráficos · Resumen",_IG),
 ("Tarjetas","Total de servicios vendidos","Servicios complementarios no regulares","certificados + traducciones + otros servicios","#","Indicadores y gráficos · Resumen",_IG),
 ("Tarjetas","Ticket promedio de servicios","Valor medio por servicio complementario","ingresos por servicios ÷ total de servicios","$","Indicadores y gráficos · Resumen",_IG),
 ("Tarjetas","Cumplimiento de la meta","Avance frente a la meta de ingresos o matrículas","(resultado real ÷ meta proyectada) × 100","%","Indicadores y gráficos · Resumen",_IG),
 ("Tarjetas","Variación frente al año anterior","Crecimiento frente al mismo rango de días del año previo","((actual − año anterior) ÷ año anterior) × 100","%","Indicadores y gráficos · Resumen",_IG),
 ("Evolución","Ingresos y matrículas mensuales","Estacionalidad de facturación e inscritos","∑ ingresos del mes · conteo(matrículas del mes)","$ / #","Indicadores y gráficos · Tendencias",_IG),
 ("Evolución","Ticket promedio mensual","Impacto de promociones o tarifas en el valor medio","ingresos por matrículas del mes ÷ matrículas del mes","$","Indicadores y gráficos · Tendencias",_IG),
 ("Evolución","Real frente a la meta proyectada","Brecha mensual entre ejecución y presupuesto","real del mes − meta del mes","$ / #","Indicadores y gráficos · Tendencias",_IG),
 ("Evolución","Comparación con el año anterior","Año actual superpuesto al año previo","((valor t − valor t−12) ÷ valor t−12) × 100","%","Indicadores y gráficos · Tendencias",_IG),
 ("Evolución","Conversión y deserción","Cierre de prospectos frente a abandono de alumnos activos","conversión = matrículas ÷ leads recibidos × 100 · deserción = retirados ÷ activos × 100","%","Indicadores y gráficos · Tendencias",_IG),
 ("Comparación","Ingresos por sede","Facturación por sucursal o modalidad virtual","∑ ingresos netos por sede","$","Indicadores y gráficos · Productos y sedes",_IG),
 ("Comparación","Ingresos por línea, producto y tipo de programa","Facturación por unidad de negocio y categoría","∑ ingresos netos por línea, producto o tipo","$","Indicadores y gráficos · Productos y sedes",_IG),
 ("Comparación","Resultado por asesor","Matrículas, facturación, conversión, referidos y upsell de cada asesor","conteo, ∑ ingresos y (matrículas ÷ leads asignados) × 100 por asesor","# / $ / %","Indicadores y gráficos · Asesores",_IG),
 ("Comparación","Certificaciones, traducciones y servicios","Unidades por tipo de servicio","conteo(unidades vendidas por tipo)","#","Indicadores y gráficos · Productos y sedes",_IG),
 ("Comparación","Matrículas e ingresos por origen del lead","Rendimiento por fuente de adquisición","conteo y ∑ ingresos por origen","# / $","Indicadores y gráficos · Origen del lead",_IG),
 ("Comparación","Conversión por canal","Cierre por medio de contacto (WhatsApp, llamada, web, presencial)","(matrículas del canal ÷ leads gestionados del canal) × 100","%","Indicadores y gráficos · Origen del lead",_IG),
 ("Participación","Estudiantes en planes de nivel","Nivel único frente a paquete de niveles","(estudiantes en el plan ÷ total) × 100","%","Indicadores y gráficos · Resumen",_IG),
 ("Participación","One to one frente a programas regulares","Peso de las matrículas personalizadas","(matrículas de la modalidad ÷ total) × 100","%","Indicadores y gráficos · Productos y sedes",_IG),
 ("Participación","Matrículas de referidos","Peso de las inscripciones por recomendación","(matrículas con origen referido ÷ total) × 100","%","Indicadores y gráficos · Origen del lead",_IG),
 ("Participación","Upsell por asesor","Participación de cada asesor en las ventas adicionales del equipo","(upsell del asesor ÷ upsell del equipo) × 100","%","Indicadores y gráficos · Asesores",_IG),
 ("Participación","Matrículas por programa","Composición por programa académico","(matrículas del programa ÷ total) × 100","%","Indicadores y gráficos · Productos y sedes",_IG),
 ("Informe mensual","Total matrículas de sede","Inscripciones del mes en la sede, todas las formas de pago","completas + en cuotas + abonos","#","Informe mensual de sede",_IM),
 ("Informe mensual","Matrículas completas, en cuotas y con abono","Cada condición de pago y su peso","conteo por condición · (condición ÷ total) × 100","# / %","Informe mensual de sede",_IM),
 ("Informe mensual","Servicios adicionales","Summer camp, traducciones, pruebas internacionales y español, aparte de las matrículas","∑ unidades de las cuatro categorías","#","Informe mensual de sede",_IM),
 ("Informe mensual","Leads recibidos","Prospectos del mes por estrategias digitales y directas","leads digitales + leads directos","#","Informe mensual de sede",_IM),
 ("Informe mensual","Sin contactabilidad · SQL · perdidos · ganados","Estado del lead en Kommo; ganados = matrículas","conteo por estado","#","Informe mensual de sede",_IM),
 ("Informe mensual","Tasa de conversión global","Cierre sobre el total de leads de la sede","(leads ganados ÷ leads recibidos) × 100","%","Informe mensual de sede",_IM),
 ("Informe mensual","Matrículas con descuento","Cierres con beneficio frente a tarifa plena","conteo · (con descuento ÷ total) × 100","# / %","Informe mensual de sede",_IM),
 ("Informe mensual","Matrículas por canal y forma de pago","Cierres por fuente, apilados por condición de pago","conteo(matrículas por canal y condición)","#","Informe mensual de sede",_IM),
 ("Informe mensual","Embudo digital y embudo directo","Leads, perdidos, ganados y conversión por medio","(ganados del medio ÷ leads del medio) × 100","# / %","Informe mensual de sede",_IM),
 ("Informe mensual","Matrículas por modalidad y grupo etario","Presencial, virtual, online puro, one to one, summer · Pre-School, Kids, Teens, Adults","conteo por segmento · (segmento ÷ total) × 100","# / %","Informe mensual de sede",_IM),
 ("Informe mensual","Origen walk-in (ganados)","Cómo conocieron la sede quienes llegaron sin contacto previo","(ganados walk-in por motivo ÷ total walk-in) × 100","%","Informe mensual de sede",_IM),
 ("Informe mensual","Ventas por canal frente a la meta","Cumplimiento por canal con precio lleno y con descuento (manual de marketing)","(real del canal ÷ meta del canal) × 100","# / %","Informe mensual de sede",_IM),
]
def diccionario_metricas():
    rows=[[c2(i,g),q,f'<code>{f}</code>',fm,f'<a href="{a}">{w}</a>',g] for g,i,q,f,fm,w,a in DICC]
    return (filters(search("Buscar","Indicador, fórmula o pantalla","320px"),sel("Grupo",["Todos","Tarjetas","Evolución","Comparación","Participación","Informe mensual"],w="170px"),actions=btn("Exportar Excel"))
            +table(["Indicador","Qué mide","Fórmula","Formato","Dónde se ve","Grupo"],rows,wide=0,hide=(5,))
            +kv(("Valores netos","todo indicador monetario y de volumen descuenta anulaciones, devoluciones y notas de crédito"),
                ("Filtros","las fórmulas se recalculan con el período, la sede, la línea de negocio, el programa y el asesor elegidos"),
                ("Año anterior","se compara exactamente el mismo rango de días del año previo"),
                ("Matrícula efectiva","contrato aprobado y primer pago validado en el período; no cuentan anuladas ni desistidas antes del inicio"),
                ("Estrategias","digitales: WhatsApp, Instagram, Facebook, Facebook Forms, TikTok, Test Online, Contacto Web · directas: walk-in, referidos, exalumnos, convenios y alianzas, ferias"),
                ("Condición de pago","completa: pago total al inscribirse · en cuotas: pagos periódicos · abono: pago parcial que separa el cupo")))

page("TableroComercial.html","Tablero comercial",shell("Tablero comercial","Tablero comercial",
 tablero_indice(),
 '<div class="kv"><span><span class="k">Sedes</span> </span>'+pills(["Quito","Valle","Ambato","Cuenca","Consolidado"],on=(4,),multi=True,sede=True)+'<span class="field-hint">Elige una, combina dos o tres, o mira el consolidado. Cuenca lleva un reporte distinto y no entra en el consolidado de Quito, Valle y Ambato.</span></div>'
 +filters(sel("Período",PERIODOS,w="170px",col="@Fecha de venta"),sel("Asesor",["Todos","Carla M.","Diego R.","Sofía L.","Ana P."],w="140px",col="Asesor · sede"),sel("Programa",["Todos","Preescolar","Kids","Teens","Adults","Business","Exam Preparation","Tailored","Spanish"],w="150px"),sel("Modalidad",["Todas","Virtual","Presencial"],w="130px"),sel("Origen",["Todos"]+ORIGENES,w="200px"),sel("Producto o servicio",["Todos","módulo","horas","Mock Test","TOEFL","Traducción","español"],w="170px"),sel("Clasificación",["Todas","Nueva","Reingreso","Continuidad"],w="140px"),actions=btn("Exportar Excel"),show=3,target="ventas"),
 kpis([("Ventas",agg("count","ventas"),"en el período y sedes elegidos"),("Nuevas matrículas válidas",agg("count:Clasificación=Nueva","ventas"),"meta del mes 22 · reingresos y continuidad aparte"),("Servicios educativos",agg("sum:Servicios educativos","ventas","money0"),"base de metas y comisiones"),("Total facturado",agg("sum:Total facturado","ventas","money0"),"todos los conceptos"),("Pagadas por completo",agg("pct:Pagada por completo=Sí","ventas"),"solo estas generan comisión")]),
 tabs(["Seguimiento diario","Indicadores y gráficos","Informe mensual de sede","Matriz KPI mensual","Por origen del lead","Metas por asesor","Consolidado por sede","Ventas","Cobros del período","Clasificación","Origen y oferta","Diccionario de métricas"],"Seguimiento diario",maxvis=6,roles={"Consolidado por sede":"ADM,GER,DIR,SUC","Matriz KPI mensual":"ADM,GER,DIR,SUC,ASE,MKT","Indicadores y gráficos":"ADM,GER,DIR,SUC,ASE,MKT","Informe mensual de sede":"ADM,GER,DIR,SUC,MKT","Cobros del período":"ADM,GER,DIR,SUC,ASE,CON","Metas por asesor":"ADM,GER,DIR,SUC,ASE"},panels={
  "Informe mensual de sede": informe_mensual(),
  "Diccionario de métricas": diccionario_metricas(),
  "Indicadores y gráficos": tablero_plan(),
  "Metas por asesor": table(["Asesor","Sede","Meta del mes","Lleva","Le falta","Avance","Días restantes"],[
     ["Carla M.","Quito","$6,000 · 12 niveles","$5,420 · 14 niveles","$580 · meta de niveles cumplida",progress(90),"8"],
     ["Diego R.","Valle","$5,000 · 12 niveles","$3,100 · 9 niveles","$1,900 · 3 niveles",progress(62),"8"],
     ["Sofía L.","Ambato","$3,000 · 10 niveles","$2,630 · 11 niveles","$370 · meta de niveles cumplida",progress(88),"8"],
     ["Ana P.","Cuenca","$2,000 · 8 niveles","$1,700 · 7 niveles","$300 · 1 nivel",progress(85),"8"]],sede=1,wide=0)
    +kv(("Base por sede","cada sede tiene su propia meta; se edita en 'Editar metas'"),("Ritmo","las ventas suben después del día 15: el avance se compara con el mismo día del mes anterior"))+row(btn("Editar metas"),btn("Exportar Excel")),
  "Matriz KPI mensual": filters(sel("Sede",["Valle de los Chillos","Quito","Ambato","Consolidado Quito + Valle + Ambato"],w="240px",col=False),sel("Mes",["Julio 2026","Agosto 2026","Septiembre 2026","Octubre 2026"],w="160px",col=False),sel("Asesor",["Todos","Carla M.","Diego R.","Sofía L."],w="150px",col=False),actions=btn("Exportar Excel")+btn("Editar metas"))
    +card("Indicadores · Valle de los Chillos · julio", table(["Indicador","2025","2026","Variación %","Meta (2025 + 15 %)","Cumplimiento"],[
     ["Matrículas","132","123","-6.8%","151.8",badge("No","bad")],
     ["Facturación total","$37,332.77","$37,030.20","-0.8%","$42,932.69",badge("No","bad")],
     [c2("Ticket","facturación total / matrículas"),"$282.82","$301.06","+6.4%","$325.25",badge("No","bad")],
     ["Total servicios educativos","$32,607.77","$30,085.45","-7.7%","$37,498.94",badge("No","bad")],
     [c2("Ticket de servicios","servicios educativos / matrículas"),"$247.03","$244.60","-1.0%","$284.08",badge("No","bad")],
     ["Referidos","31","16","-48.4%","35.7",badge("No","bad")],
     ["Niveles","5","16","+220%","5.8",badge("Sí","ok")],
     ["One to one","5","12","+140%","5.8",badge("Sí","ok")],
     ["Certificaciones","3","5","+66.7%","3.5",badge("Sí","ok")],
     ["Traducciones","2","1","-50%","2.3",badge("No","bad")],
     ["Cursos de español","0","0","—","0",badge("Sí","ok")]],wide=0)
     +kv(("Meta","valor del mismo mes de 2025 × 1.15 (proyección de crecimiento del 15 %)"),("Variación","(2026 − 2025) / 2025"),("Cumplimiento","Sí si 2026 ≥ meta"),("Cifras","del reporte real de Valle del tercer trimestre; Cuenca lleva un reporte distinto y no entra en el consolidado")))
    +card("Comparativo por origen del lead · matrículas", table(["Origen","2025","2026","Variación %","Meta (2025 + 15 %)","Cumplimiento"],[
     ["Estrategias pagadas","—","43","sin base","—",badge("Sí","ok")],["Referidos","31","16","-48.4%","35.7",badge("No","bad")],["Walk-in","36","28","-22.2%","41.4",badge("No","bad")],["Exalumno","11","6","-45.5%","12.7",badge("No","bad")],
     ["Convenios y alianzas","6","20","+233%","6.9",badge("Sí","ok")],["Ferias","0","0","—","0",badge("Sí","ok")],["Leads anteriores","2","0","-100%","2.3",badge("No","bad")],[c2("Total","matrículas con origen registrado"),"86","113","+31.4%","98.9",badge("Sí","ok")]],wide=0)
     +kv(("Walk-in","se puede abrir por '¿cómo nos conoció?' en la pestaña Por origen del lead"),("Trimestre","julio, agosto y septiembre en la misma vista al elegir 'Este trimestre' en el período"))),
  "Por origen del lead": filters(sel("Fuente",ORIGENES+["Walk in · "+w for w in WALKIN_COMO],w="260px",col=False),sel("Período",["Este mes","Este trimestre","Este año"],w="150px",col=False),actions=btn("Exportar Excel"))
    +kpis([("Leads de esta fuente",sv(86,50,22,14,0),"28% de los leads del mes"),("Matrículas",sv(14,8,4,2,0),"16% de conversión"),("Servicios vendidos",sv(17,10,5,2,0),"niveles 11 · exámenes 5 · traducción 1"),("Facturación",sv("$7,840","$4,600","$2,100","$1,140","$0"),"29% del total del mes")])
    +table(["Fuente","Sede","Leads","Matrículas","Servicio educativo","Total facturado","Asesor con más cierres"],[
     ["Instagram · Meta Ads","Quito","50","8","$3,980","$4,600","Carla M."],["Instagram · Meta Ads","Valle","22","4","$1,800","$2,100","Diego R."],["Instagram · Meta Ads","Ambato","14","2","$990","$1,140","Sofía L."],
     [c2("Referencia / Referido","3 por María Andrade · 2 por Pedro Mora · 2 otros"),"Quito","31","7","$3,350","$3,900","Carla M."],[c2("Referencia / Referido","2 por Camila Sánchez"),"Ambato","9","2","$900","$1,050","Sofía L."],
     ["Walk in · Fachada o sector","Quito","12","3","$1,200","$1,380","Carla M."],["Test Online","Valle","18","2","$820","$940","Diego R."],["Convenios empresariales","Ambato","6","4","$2,400","$2,800","Sofía L."]],sede=1,wide=0)
    +kv(("Para qué","informe individual del asesor y reporte consolidado: cuánto generó cada fuente en leads, matrículas, servicios y facturación"),("Walk-in","se puede abrir por '¿cómo nos conoció?' porque la etiqueta se conserva al pasar a Ganado")),
  "Seguimiento diario": two(card("Por concepto (no se mezclan)", conc_tbl),
     card("Indicadores del período (se recalculan con los filtros)", kv(("Ventas nuevas",agg("count:Clasificación=Nueva","ventas")),("Reingresos",agg("count:Clasificación=Reingreso","ventas")),("Continuidad",agg("count:Clasificación=Continuidad","ventas")),("Índice de retención","71% · 14 de las 20 que terminaron el mes pasado se rematricularon"),("Ticket de servicios por venta",agg("avg:Servicios educativos","ventas","money")),("Ticket total por venta",agg("avg:Total facturado","ventas","money")),("Virtuales",agg("pct:Modalidad=Virtual","ventas")),("Asesores con ventas",agg("distinct:Asesor · sede","ventas"))))
       +linechart(["1","5","10","15","19"],{"Servicios 2026":[1.2,5.4,9.8,14.6,18.5],"Mismo día 2025":[1.0,4.8,9.1,13.0,16.2]})),
  "Ventas": ventas_tbl+pager(26)
    +kv(("Seguimiento diario","número de ventas y matrículas, facturación, servicios y productos vendidos, origen de cada venta y resultado por asesor y sede"),("Pagada por completo","la comisión se genera en el mes en que la venta termina de pagarse, no en el mes de la venta")),
  "Cobros del período": table(["Fecha de cobro","Venta original","Fecha de venta","Asesor original","Monto","Tipo"],[["19 oct",c2('<a href="DetalleVenta.html">V-2026-0371</a>',"Gabriela Núñez · cuota 2"),"18 sep","Carla M.","$225",badge("Venta anterior","navy")],["18 oct",c2('<a href="DetalleVenta.html">V-2026-0411</a>',"Gabriel Mora"),"18 oct","Carla M.","$500",badge("Venta del mes","ok")],["15 oct",c2('<a href="DetalleVenta.html">V-2026-0352</a>',"Tomás Villacrés · saldo"),"30 ago","Diego R.","$410",badge("Venta anterior","navy")]],wide=1)
     +kv(("Aplicaciones de saldo a favor","no aparecen aquí: no son cobros nuevos")),
  "Clasificación": table(["Matrícula","Estudiante","Clasificada como","Debería ser","Acción"],[["001-202603241","Gabriel Mora",badge("Nueva","ok"),"Nueva",btn("Corregir clasificación")],["001-202603236","Valeria Cedeño",badge("Nueva","ok"),"Reingreso · estudió en 2024",btn("Corregir clasificación")],["001-202603230","Andrés Pazmiño",badge("Continuidad","neutral"),"Nueva",btn("Corregir clasificación")]],wide=1)
     +kv(("Regla","solo las nuevas válidas cuentan para la meta de matrículas; cada corrección queda trazada")),
  "Consolidado por sede": table(["Sede","Matrículas oct 2026","Oct 2025","Variación","Servicios educativos","Meta","Cumplimiento"],[["Quito","24","21","+14%","$9,820","$10,000",badge("98%","ok")],["Valle","11","13","-15%","$4,310","$5,000",badge("86%","warn")],["Ambato","7","6","+17%","$2,630","$3,000",badge("88%","warn")],[c2("Consolidado","Quito + Valle + Ambato"),"42","40","+5%","$16,760","$18,000",badge("93%","warn")],[c2("Cuenca","reporte propio · no entra al consolidado"),"4","—","sin base","$1,700","$2,000",badge("85%","warn")]],sede=0,wide=0)
     +kv(("Comparación","mismo número de días transcurridos y mismos conceptos (sin inscripción ni materiales)"),("Sin base de comparación","se muestra 'sin base' en lugar de dividir por cero"))+row(btn("Editar metas")),
  "Origen y oferta": two(card("Ventas por origen del lead", hbars([("Instagram · Meta Ads",14),("Referencia / Referido",9),("Walk in",6),("Exalumno",4),("Convenios empresariales",3),("Contacto Web",3),("Test Online",2),("Facebook · Meta Ads",2),("TikTok",1),("Feria",1),("WhatsApp",1)],unit="")),
     card("Ventas por oferta", hbars([("Niveles",21),("One to one",6),("Certificaciones (exámenes)",14),("Traducciones",3),("Cursos de español",2)],unit=""))),
 }),
 subtitle="Ventas, facturación, servicios educativos y cobros con cifras reales; cada total abre su detalle"),"Tablero comercial")
# 6 Aprobaciones
apr=shell("Bandeja de aprobaciones","Aprobaciones",
 tabs(["Todas (3)","Descuentos","Tarifas de profesores","Asignaciones"],"Todas (3)",{
  "Todas (3)": table(["Tipo","Detalle","Solicitado por","Fecha","Acción"],[["Descuento","42% · Gabriela Núñez · A2 · motivo: referido","Carla M. (asesor)","Hoy",row(btn("Aprobar",None,True),btn("Rechazar"),gap=8)],["Tarifa de profesor","D. Paredes · $9.00/h · fuera de la tabla ($6.50–$7.50)","Coordinación académica","Ayer",row(btn("Aprobar",None,True),btn("Rechazar"),gap=8)],["Asignación","Profesor sin contrato activo en curso B1","Coordinación académica","Ayer",row(btn("Aprobar",None,True),btn("Rechazar"),gap=8)]],h=64),
  "Descuentos": table(["Tipo","Detalle","Solicitado por","Fecha","Acción"],[["Descuento","42% · Gabriela Núñez · A2 · motivo: referido","Carla M. (asesor)","Hoy",row(btn("Aprobar",None,True),btn("Rechazar"),gap=8)]],h=64)+note("Regla vigente: hasta 10% lo aplica el asesor. Más de 10% requiere Director Comercial."),
  "Tarifas de profesores": table(["Tipo","Detalle","Solicitado por","Fecha","Acción"],[["Tarifa de profesor","D. Paredes · $9.00/h · fuera de la tabla ($6.50–$7.50)","Coordinación académica","Ayer",row(btn("Aprobar",None,True),btn("Rechazar"),gap=8)]],h=64)+note(""),
  "Asignaciones": table(["Tipo","Detalle","Solicitado por","Fecha","Acción"],[["Asignación","Profesor sin contrato activo en curso B1","Coordinación académica","Ayer",row(btn("Aprobar",None,True),btn("Rechazar"),gap=8)]],h=64)+note("Se bloquea la asignación de un profesor sin contrato vigente hasta que Coordinación apruebe la excepción.","warn"),
 }),
 card("Decisiones recientes", table(["Fecha","Tipo","Detalle","Decisión","Por","Justificación"],[["Ayer 16:20","Descuento","15% · Ana Ruiz","Aprobado","Dir. Comercial","Convenio empresa"],["Ayer 11:05","Tarifa de profesor","M. Castro · $8.00/h","Aprobado","Dirección","Perfil CELTA · justificado"],["02 oct","Descuento","30% · Luis Torres","Rechazado","Dir. Comercial","Sin motivo válido"]])+note("Cada decisión queda en el audit log con quién, cuándo y justificación. El solicitante recibe notificación en la plataforma y por email.")),
 subtitle="Control preventivo: nada sensible pasa sin un segundo par de ojos")
page("Aprobaciones.html","Aprobaciones",apr,"Bandeja de aprobaciones")

# 7 Cursos
V='<a href="DetalleCurso.html">Ver</a>'
cursos=shell("Cursos","Cursos",
 filters(search("Buscar","Código, nombre o profesor",w="240px"),sel("Estado",["Todos","En curso","Por abrir","Sin calificar","Cerrado"],w="140px"),sel("Programa",["Todos","Adults","Teens","Kids","Tailored","Business"],w="130px"),sel("Modalidad",["Todas","Virtual","Presencial"],w="130px"),sel("Vista",["Todos los cursos","Cursos abiertos por horario","Disponibilidad (cupos libres)","Cursos con saldos de estudiantes","Terminados sin calificar","Próximos a iniciar","Cerrados"],w="230px",col=False),sel("Programa",["Todos","Adults","Teens","Kids","Tailored"],w="130px"),sel("Nivel",NIVEL_FILTRO+["Kids 1","Kids 2"],w="110px"),sel("Modalidad",["Todas","Virtual","Presencial"],w="130px"),sel("Profesor",["Todos","P. Gómez","L. Vega","M. Castro","(sin asignar)"],w="150px"),sel("Estado",["Todos","En curso","Por abrir","Sin calificar","Cerrado"],w="160px"),actions=only("ADM,GER,SUC,COO",btn("Nuevo curso",None,True),True)),
 only(COMERCIAL, kpis([("Cursos en la lista",agg("count","cursos"),"según filtros y sede"),("En curso",agg("count:Estado=En curso","cursos"),"dictándose"),("Por abrir",agg("count:Estado=Por abrir","cursos"),"con cupo para vender"),("Terminados sin calificar",agg("count:Estado=Sin calificar","cursos"),"bloquean certificados")])),
 only("COO,PRO", kpis([("Cursos en la lista",agg("count","cursos"),"según filtros y sede"),("En curso",agg("count:Estado=En curso","cursos"),"dictándose"),("Por abrir",agg("count:Estado=Por abrir","cursos"),"sin profesor en algunos"),("Terminados sin calificar",agg("count:Estado=Sin calificar","cursos"),"bloquean certificados")])),
 ltable("cursos",["Curso","Sede","Programa","Modalidad","Nivel","Profesor","Cupo","Avance","Estado","Acción"],[
  [c2("English for Adults B1 Virtual","0001-2026-0767 · Zoom 2 · Lu-Ma-Mi-Ju 19:00–21:00"),"Quito","Adults","Virtual","B1","P. Gómez","12/15",progress(60),badge("En curso","navy"),V],
  [c2("English for Kids 2 Tarde","0001-2026-0328 · C-3 · Sa 09:00–13:00"),"Valle","Kids","Presencial","Kids 2","L. Vega","8/10",progress(55),badge("En curso","navy"),V],
  [c2("English for Teens A2","0001-2026-0192 · A-1 · Vi 15:00–19:00"),"Ambato","Teens","Presencial","A2","(sin asignar)","5/10",progress(0),badge("Por abrir","warn"),V],
  [c2("English for Adults A2","0001-2026-0620 · C-5 · Lu-Mi 14:00–16:00"),"Valle","Adults","Presencial","A2","P. Gómez","9/12",progress(59),badge("En curso","navy"),V],
  [c2("English for Kids 1 Mañana","0001-2026-0518 · A-2 · Lu-Mi 16:00–18:00"),"Ambato","Kids","Presencial","Kids 1","M. Castro","7/10",progress(28),badge("En curso","navy"),V],
  [c2("English for Adults B2 Intensivo","0001-2026-0538 · Q-4 · Sa 09:00–13:00"),"Quito","Adults","Presencial","B2","L. Vega","11/12",progress(46),badge("En curso","navy"),V],
  [c2("English for Adults A1 Sábados","0001-2026-0430 · Q-1 · Sa 09:00–13:00"),"Quito","Adults","Presencial","A1","L. Vega","14/15",progress(100),badge("Sin calificar","bad"),V],
  [c2("English for Teens B1 Virtual","0001-2026-0772 · Teams 1 · Lu-Ma-Mi-Ju 17:00–19:00"),"Valle","Teens","Virtual","B1","P. Gómez (propuesto)","6/12",progress(0),badge("Por abrir","warn"),V],
  [c2("English for Kids 2 Mañana","0001-2026-0599 · Q-2 · Sa 09:00–13:00"),"Quito","Kids","Presencial","Kids 2","M. Castro","10/10",progress(53),badge("En curso","navy"),V],
  [c2("Tailored · Inglés corporativo","0001-2026-0608 · Zoom 1 · Ma-Ju 07:00–08:30"),"Ambato","Tailored","Virtual","B1","(sin asignar)","3/12",progress(0),badge("Por abrir","warn"),V],
  [c2("English for Teens A2","0001-2025-0330 · C-2 · Vi 15:00–19:00"),"Valle","Teens","Presencial","A2","L. Vega","9/10",progress(100),badge("Cerrado"),V]],sede=1,hide=(1,2,3),wide=0,tid="cursos"),
 pager(sv(58,29,18,11)),
 only("ADM,GER,SUC,COO,SEC", card("Capacidad y ocupación de los cursos por abrir", capacidad_tbl()+kv(("Cómo se proyecta","inscritos hoy + estudiantes que terminan × índice de retención ("+str(round(RETENCION*100))+"%) sobre la capacidad del aula"),("Mínimo para abrir","6 inscritos"))+row(btn("Ver rematrícula","Rematricula.html",kind="ghost")),extra=badge("Se actualiza solo","ok"))),
 only("ADM,GER,DIR,SUC,COO,ASE,SEC", card("Reaperturas · cursos al 75% que terminan en las próximas semanas", filters(sel("Semana",["Esta semana","Próxima semana"],w="150px",col=False),actions=btn("Enviar reporte semanal de reaperturas"))
   +table(["Curso que termina y su continuidad","Sede","Estudiantes","Contactados","Confirmados","Perdidos","Acción"],[
    [c2("B1 Virtual · módulo 8 → B1+ Virtual · módulos 9–10","termina 20 nov · sigue en 0001-2026-0801 · Lu-Ju 19:00"),"Quito","12","10","7",c2("2","precio y horario"),btn("Registrar contacto de reapertura")],
    [c2("Kids 2 Tarde → Kids 3 Tarde","termina 28 nov · sigue en 0001-2026-0812 · Sa 09:00"),"Valle","8","8","6",c2("1","se muda"),btn("Registrar contacto de reapertura")],
    [c2("A2 Presencial → B1 Presencial","termina 4 dic · curso por crear · Lu-Mi 14:00"),"Valle","9","3","1","0",btn("Registrar contacto de reapertura")],
    [c2("Kids 1 Mañana → Kids 2 Mañana","termina 12 dic · curso por crear · contacto sin iniciar"),"Ambato","7","0","0","0",btn("Registrar contacto de reapertura")]],sede=1,hide=(1,),wide=0)
   +kv(("Protocolo","al 75% del curso: mensaje de WhatsApp → llamada → nota de voz; 10% de descuento al pagar 2 módulos"),("Cuándo","se crean los cursos de continuidad como 'upcoming' y se revisa el cuadro cada jueves"),("Control","Dirección Académica audita entre el 10% y el 20% de los contactos registrados"))+row(btn("Configurar avisos automáticos","Automatizaciones.html",kind="ghost")))),
 note("El código de curso conserva el formato de TeamDesk (0001-AAAA-NNNN) para la migración y la reconciliación. Avance = % de horas dictadas sobre el total."),
 only("ADM,GER,SUC,COO", ai([("Adults A1 Sábados terminó hace 5 días sin calificar: 14 estudiantes no pueden matricularse en A2 y hay 3 cupos esperándolos en 0001-2026-0620.","Calificar","DetalleCurso.html"),("Dos cursos 'por abrir' en Ambato tienen menos de 5 inscritos a 2 semanas del inicio. Históricamente no abren con menos de 6.","Ver cursos de Ambato","Cursos.html"),("El aula Q-1 está al 60% de ocupación y C-2 (Valle) al 0%: el nuevo Kids 2 podría ir a C-2 el sábado.","Ver aulas","Configuracion.html")],"Pregunta: ¿qué cursos abren en noviembre y cuántos libros necesitan?")),
 subtitle="Programa, nivel, modalidad, horario y aula por sede")
page("Cursos.html","Cursos",cursos,"Listado de cursos")

# 8 Detalle curso
det=shell("English for Adults B1 Virtual","Cursos",
 hero([("Programa","English for Adults"),("Nivel","B1 · módulos 7–8"),("Modalidad","Virtual · Zoom 2"),("Plataforma LMS","Cambridge One · CSL-B1-0767"),("Horario","Lu-Ma-Mi-Ju 19:00–21:00"),("Inicio","1 sep 2026"),("Fin","20 nov 2026"),("Cupo","12 / 15"),("Libro","Empower B1+ Combo B")],
  btn("Registrar sesión",None,True)+btn("Enviar enlace de clase")+btn("Hoja de asistencia")+only("ADM,GER,SUC,SEC",btn("Rematricular estudiantes","Rematricula.html"),True)+only("ADM,GER,SUC,COO",btn("Calificar profesor")+btn("Editar curso"),True),
  progress(60,"Avance del curso · 22 de 36 horas dictadas · termina en 7 semanas"),
  tag='<span class="hero-code">0001-2026-0767</span>'+badge("En curso","navy")+badge("Quito","navy")),
 two(card("Profesor asignado", kv(("Profesor",'<a href="FichaProfesor.html">P. Gómez</a>'),("Contrato",badge("Activo hasta dic 2026","ok")),("Horas en este curso","22 h dictadas"))+only("ADM,GER,SUC",kv(("Tarifa","$7.00/h · $154 en este curso")))+only("ADM,GER,SUC,COO",filters(sel("Cambiar profesor",["P. Gómez","L. Vega","M. Castro","R. Salas (contrato vencido)"],w="260px"),actions=btn("Cambiar",None,False,"Si el nuevo profesor no tiene contrato activo, el cambio queda pendiente de aprobación de Coordinación.")))),
     card("Sesiones", table(["Fecha","Horas","Registro"],[["Lu 12 oct","2","Automático"],["Ma 13 oct","2","Automático"],["Mi 14 oct","2","Manual"],["Ju 15 oct","2","Automático"],["Lu 19 oct","2","Pendiente"]]))),
 card("Estudiantes matriculados", only(COMERCIAL, filters(sel("Mostrar",["Todos","Sin factura","Con saldo pendiente","En riesgo (asistencia < 75%)"],w="220px",col=False),actions=only("ADM,GER,DIR,SUC",btn("Exportar"),True))+table(["Matrícula","Estudiante","Asistencia","Total","Pagado","Saldo","Estado","Acción"],[
  ["001-202602794",c2('<a href="Ficha360.html">María Andrade</a>',"001-202602794 · 099 000 0001"),"90%","$305","$305","$0",badge("En curso","navy"),'<a href="DetalleMatricula.html">Ver</a>'],
  ["001-202602846",c2('<a href="Ficha360.html">Pedro Mora</a>',"001-202602846 · 099 000 0002"),"85%","$250","$0","$250",badge("Factura vencida","bad"),'<a href="DetalleMatricula.html">Ver</a>'],
  ["001-202602871",c2('<a href="Ficha360.html">Sofía Herrera</a>',"001-202602871 · 099 000 0005"),"70%","$230","$230","$0",badge("Riesgo asistencia","bad"),'<a href="DetalleMatricula.html">Ver</a>'],
  ["001-202602875",c2('<a href="Ficha360.html">Andrés Pazmiño</a>',"001-202602875 · 099 000 0006"),"45%","$195","$0","$195",badge("Sin pago · riesgo","bad"),'<a href="DetalleMatricula.html">Ver</a>'],
  ["001-202603270",c2('<a href="Ficha360.html">Renata Salazar</a>',"001-202603270 · 099 000 0012"),"—","$250","$0","$250",badge("Matriculada · sin factura","bad"),'<a href="RematriculaFactura.html">Facturar</a>']],hide=(0,),wide=1)+kv(("Matriculados","12/15"),("Saldo pendiente del curso","$695"),("Asistencia promedio","84%")))
  +only("COO,PRO", filters(sel("Mostrar",["Todos","En riesgo (asistencia < 75%)"],w="220px",col=False),actions=btn("Calificar curso",None,True)+only("COO",btn("Exportar"),True))+table(["Estudiante","Asistencia","Nota parcial","Muro","Estado","Acción"],[
  [c2('<a href="Ficha360.html">María Andrade</a>',"001-202602794"),"90%","8.4","100% módulo 7",badge("En curso","navy"),'<a href="CalificarCurso.html">Calificar</a>'],
  [c2('<a href="Ficha360.html">Pedro Mora</a>',"001-202602846"),"85%","7.6","90%",badge("En curso","navy"),'<a href="CalificarCurso.html">Calificar</a>'],
  [c2('<a href="Ficha360.html">Sofía Herrera</a>',"001-202602871"),"70%","6.9","75%",badge("Riesgo asistencia","bad"),'<a href="CalificarCurso.html">Calificar</a>'],
  [c2('<a href="Ficha360.html">Andrés Pazmiño</a>',"001-202602875"),"45%","—","30%",badge("Riesgo asistencia","bad"),'<a href="CalificarCurso.html">Calificar</a>']],wide=0)+kv(("Matriculados","12/15"),("Asistencia promedio","84%"),("Mínimo para aprobar","75% de asistencia y nota ≥ 7")))
  +only("ADM,GER,SUC",row(btn("Calificar curso",None,True)))),
 only("ADM,GER,DIR,SUC,COO,PRO,SEC", card("Seguimiento del curso · apertura, acompañamiento y cierre", flow([
   ("Crear el curso en Cambridge One y GradeKeeper","72 h antes del inicio · Coord. Académica","Hecho · 28 ago","done"),
   ("Correo informativo a los estudiantes (YAMM)","48 h antes · horario, aula o enlace, libro y profesor","Hecho · 30 ago","done"),
   ("Grupo de WhatsApp y contrato firmado","Grupo solo informativo; ningún estudiante inicia sin contrato firmado","Hecho · 12 de 12","done"),
   ("Recepción y bienvenida","Primera clase: presentación, reglas, acceso a plataformas","Hecho · 1 sep","done"),
   ("Checklist de bienvenida","Segunda clase: libros entregados, códigos activados, Teams","Hecho · 2 sep","done"),
   ("Observación de clase","Al 20% del curso · rúbrica de observación y retroalimentación al profesor","Hecho · 15 sep · 4.2/5","done"),
   ("Follow up con estudiantes","Al 50% · asistencia, notas parciales, saldos; llamada a los que están en riesgo","Hecho · 6 oct · 2 en riesgo","done"),
   ("Mensaje de próximo módulo y Mock Test","Al 75% · oferta del siguiente curso (reapertura) y agendar Mock Test","Vence 30 oct","now"),
   ("Encuesta de satisfacción","Última semana · se envía a todos los estudiantes",""," "),
   ("Cierre del curso","72 h después de la última clase: speaking mock, notas en GradeKeeper en 48 h, End of level report",""," ")])
   +kv(("Responsables","Coord. Académica · profesor · Secretaría"),("Regla","un curso no se cierra sin notas ni se envía nota a un estudiante con deuda"))+row(btn("Marcar tarea cumplida",None,True)))),
 only("ADM,GER,DIR,SUC,COO,SEC", card("Indexados · agregar estudiantes al curso", kv(("Regular","con 48 h o más de anticipación · correo con asunto |REGULAR| INDEXO ESTUDIANTES"),("Urgente","menos de 24 h · solo con autorización de Coord. Académica · asunto |URGENTE|"),("Aviso","grupo de WhatsApp |IMPORTANTE| INDEXADOS CAMBRIDGE SOL"),("Nivelación","si entra en la primera semana rinde la prueba de ubicación antes de la clase"),("Último indexado","Sofía Herrera · regular · 8 sep · 3 días antes"))+row(btn("Solicitar indexado",None,True)))),
 only(COMERCIAL+",COO",card("Lista de espera", table(["Estudiante","Desde","Asesor","Estado","Acción"],[["Lucía Benítez","10 oct","Carla M.",badge("Primera en la lista","navy"),btn("Ofrecer cupo")],["Tomás Villacrés","14 oct","Diego R.",badge("Esperando","neutral"),btn("Ofrecer cupo")]])+kv(("Regla","al liberarse un cupo se avisa al primero; tiene 48 h para confirmar")))),
 subtitle="Las sesiones registradas aquí alimentan la payment sheet del profesor y el progreso del estudiante")
page("DetalleCurso.html","Detalle curso",det,"Detalle de curso y sesiones")

# 9 Profesores
prof=shell("Profesores","Profesores",
 filters(search("Buscar","Nombre o cédula",w="260px"),sel("Estado",["Todos","Activo","Standby","Inactivo","Anterior"],w="150px"),sel("Contrato",["Todos","Por horas","Nómina","Vencido"],w="140px"),sel("Vista",["Todos","Dictando ahora","Con horas libres","Sin contrato vigente"],w="170px",col=False),actions=btn("Alta de profesor","AltaProfesor.html",True)+btn("Contratación","ContratacionProfesores.html")+btn("Payment sheet","PaymentSheet.html")+btn("Correo masivo")),
 kpis([("Profesores en la lista",agg("count","profesores"),"según filtros y sede"),("Activos",agg("count:Estado=Activo","profesores"),"con contrato vigente"),("Horas esta semana",agg("sum:Horas / semana","profesores","int"),"programadas"),("Sin contrato vigente",agg("count:Contrato=Vencido","profesores"),"bloquea pago"),("Cursos activos",agg("sum:Cursos activos","profesores","int"),"asignados")]),
 ltable("profesores",["Profesor","Sede","Contrato","Cursos activos","Clases hoy","Horas / semana","Asistencia","Estado","Acción"],[
  [c2("P. Gómez","Quito · Por horas · vigente · $7.00/h"),"Quito","Por horas · vigente","3",c2("2","B1 Virtual 19:00, A2 18:00"),"14 h",progress(88),badge("Activo","ok"),'<a href="FichaProfesor.html">Ver perfil</a>'],
  [c2("L. Vega","Valle · Por horas · vigente · $6.50/h"),"Valle","Por horas · vigente","2",c2("1","Kids 2 Tarde 15:00"),"10 h",progress(91),badge("Activo","ok"),'<a href="FichaProfesor.html">Ver perfil</a>'],
  [c2("R. Salas","Ambato · Vencido · $5.70/h"),"Ambato","Vencido","0",c2("0","sin clases hoy"),"0 h","—",badge("Inactivo","bad"),'<a href="FichaProfesor.html">Ver perfil</a>'],
  [c2("M. Castro","Ambato · Por horas · vigente · $6.50/h"),"Ambato","Por horas · vigente","2",c2("1","Kids 1 Mañana 16:00"),"8 h",progress(84),badge("Activo","ok"),'<a href="FichaProfesor.html">Ver perfil</a>'],
  [c2("S. Jiménez","Quito · Nómina · —/h"),"Quito","Nómina","4",c2("2","A1 Sábados, B2 Intensivo"),"20 h",progress(93),badge("Activo","ok"),'<a href="FichaProfesor.html">Ver perfil</a>'],
  [c2("D. Paredes","Valle · Por horas · $9.00/h (tarifa en aprobación)"),"Valle","Por horas","0",c2("0","sin clases hoy"),"0 h","—",badge("Nuevo · tarifa en aprobación","warn"),'<a href="FichaProfesor.html">Ver perfil</a>'],
  [c2("A. Ruiz","Quito · Por horas · vigente · $6.50/h"),"Quito","Por horas · vigente","0",c2("0","disponible para reemplazos"),"0 h","—",badge("Standby","warn"),'<a href="FichaProfesor.html">Ver perfil</a>'],
  [c2("C. Valverde","Ambato · Por horas · vigente · $7.00/h"),"Ambato","Por horas · vigente","2",c2("1","Teens A2 15:00"),"12 h",progress(90),badge("Activo","ok"),'<a href="FichaProfesor.html">Ver perfil</a>'],
  [c2("T. Tinoco","Cuenca · Por horas · vigente · $6.50/h"),"Cuenca","Por horas · vigente","2",c2("2","Adults B1 09:00, A2 18:00"),"10 h",progress(86),badge("Activo","ok"),'<a href="FichaProfesor.html">Ver perfil</a>'],
  [c2("G. Salazar","Quito · Nómina · —/h"),"Quito","Nómina","3",c2("1","Kids 2 Mañana"),"16 h",progress(95),badge("Activo","ok"),'<a href="FichaProfesor.html">Ver perfil</a>'],
  [c2("N. Dávila","Valle · Por horas · vigente · $6.50/h"),"Valle","Por horas · vigente","1",c2("0","sin clases hoy"),"6 h",progress(80),badge("Activo","ok"),'<a href="FichaProfesor.html">Ver perfil</a>'],
  [c2("J. Mena","Valle · salió en jun 2026"),"Valle","—","0",c2("0","—"),"0 h","—",badge("Anterior","neutral"),'<a href="FichaProfesor.html">Ver perfil</a>']],sede=1,hide=(1,2),wide=0,tid="profesores"),
 ai([("Teens B1 Virtual (Valle) abre en 2 semanas sin profesor. P. Gómez dicta B1 Virtual en Quito con 88% de asistencia y tiene libres Lu-Ma-Mi-Ju 17:00–19:00.","Ver perfil","FichaProfesor.html"),("S. Jiménez está en 20 h/semana, el máximo de su contrato de nómina. No asignarle el curso nuevo de sábado.","Ver carga","FichaProfesor.html"),("R. Salas tiene contrato vencido y 8 h registradas este mes: la payment sheet no se puede aprobar hasta renovar o anular esas sesiones.","Renovar contrato","PaymentSheet.html")],"Pregunta: ¿quién puede cubrir Kids 2 Tarde el miércoles?"),
 card("De candidato a profesor", flow(["Selección y evaluación (CV, referencias, entrevista, demo, MOCK)","Pay scale aprobado por Coord. Administrativa","Contratación aprobada por Dirección Administrativa","Coordinación crea el profesor","Inducción y primer curso"])+kv(("Alta del profesor","la crea Coordinación Académica sin pedir otra autorización: las aprobaciones ya ocurrieron en el proceso de contratación"),("Payment sheet","solo entra con pay scale aprobado, RUC y el contrato del curso aceptado"),("Estados","Activo: con cursos · Inactivo: sin cursos hasta 3 meses · Anterior: más de 3 meses sin cursos o desvinculado"),("Ver el proceso",'<a href="ContratacionProfesores.html">Contratación de profesores</a>'))),
 subtitle="Nadie crea un profesor que pueda cobrar sin aprobación (el caso del profesor falso)")
page("Profesores.html","Profesores",prof,"Listado de profesores")

# 10 Payment sheet
ps=shell("Payment sheet · Octubre 2026","Profesores",
 filters(sel("Mes",["Octubre 2026","Septiembre 2026","Agosto 2026"],w="170px"),sel("Contrato",["Todos","Por horas","Nómina"],w="150px"),sel("Alerta",["Todas","Diferencia","Contrato vencido","Factura sin sesiones"],w="190px"),actions=kv(("Estado",badge("Borrador","warn")),("Profesores",agg("count","ps")),("Horas",agg("sum:Horas","ps","int")),("Total a pagar",agg("sum:A pagar","ps","money")))+btn("Exportar")+btn("Aprobar pagos",None,True)),
 table(["Profesor","Sede","Contrato","Sesiones","Horas","Tarifa","A pagar","Factura prof.","Alerta","Pago"],[
  ["P. Gómez","Quito","Por horas","24","48","$7.00","$336","$336","—",c2(badge("Pagado","ok"),"fact. 001-001-000000412 · egreso 04 nov")],
  ["L. Vega","Valle","Por horas","18","36","$6.50","$234","$260",badge("Diferencia +$26","warn"),badge("En revisión","warn")],
  ["R. Salas","Ambato","Por horas","4","8","$5.70","$45.60","—",badge("Contrato vencido","bad"),badge("Bloqueado","bad")],
  ["M. Castro","Ambato","Por horas","20","40","$6.50","$260","$260","—",c2(badge("Por pagar","navy"),"aprobado por Académico")],
  ["S. Jiménez","Quito","Nómina","30","60","—","Salario","—","—","Nómina"],
  ["D. Paredes","Valle","Por horas","0","0","$6.00","$0","$120",badge("Factura sin sesiones","bad"),badge("Bloqueado","bad")]],sede=1,hide=(2,),tid="ps")+only("ADM,GER,CON",row(btn("Marcar como pagado",None,True)),False),
 two(card("Cómo se calcula", flow(["Sesiones confirmadas","× tarifa/hora","Monto a pagar","vs factura del profesor","Alertas"])+kv(("Sesiones","se generan al crear el curso, descontando feriados; one to one se liquida desde 10 h"),("Horas dictadas","virtuales por Moodle; presenciales por la marcación del profesor dentro de la sede (propuesta) y la confirmación de Coordinación"),("Actividades sin código de curso","payment sheet manual (talleres, mock, reemplazos)"),("Teacher of the Month","+5% sobre la payment sheet de la sede"),("Retención en la fuente","según el régimen del RUC del profesor: general 10 %; RIMPE negocio popular 0 %, con nota de venta"),("Cuadre del mes","hojas según la plataforma = hojas revisadas; lo que queda pendiente pasa al mes siguiente"),("Cierre","revisión mensual → correo al profesor → 3 días para observar → consolidación → factura del profesor"),("Pago","Académico aprueba las horas; Contabilidad cruza con la factura del profesor y marca Pagado con el número de factura y la fecha del egreso; el egreso se hace en Dora"),("Histórico","se puede consultar cualquier mes o el año completo"))),
     card("Alertas del mes", table(["Profesor","Alerta","Acción"],[["L. Vega","Factura $260 vs calculado $234 (+$26)",'<a href="FichaProfesor.html">Revisar sesiones</a>'],["R. Salas","Contrato vencido · 8 h registradas",btn("Renovar contrato",None,False,"Se renueva el contrato de R. Salas con la tarifa vigente de la tabla y vigencia hasta dic 2027. Al quedar vigente, sus 8 h registradas entran al pago de este mes. "+AUDIT,"FichaProfesor.html")],["D. Paredes","Factura $120 sin sesiones registradas",'<a href="Sesiones.html">Revisar sesiones</a>']]))),
 two(card("Novedades del mes · atrasos, cancelaciones y reemplazos", filters(sel("Tipo",["Todos","Atraso","Cancelación","Reemplazo"],w="150px"),actions=btn("Registrar novedad",None,True)+only("ADM,GER,SUC,COO",btn("Marcar Teacher of the Month"),True))
   +table(["Fecha","Profesor","Tipo","Novedad"],[
    ["14 oct",c2("L. Vega","Kids 2 Tarde"),"Atraso",c2("12 min · -$1.30","CAMB-CLOCK · Minutes Late")],
    ["09 oct",c2("P. Gómez","Adults A2"),"Reemplazo",c2("Cubrió A. Ruiz · 2 h pasan a A. Ruiz","aviso con 72 h · aprobado")],
    ["07 oct",c2("M. Castro","Kids 1 Mañana"),"Cancelación",c2("Feriado local · sin pago","Remarks: se repone el 21 oct")],
    ["03 oct",c2("D. Paredes","—"),"Cancelación",c2("Sin estudiantes · sin pago","Remarks: curso aún no abre")],
    ["01 oct",c2("S. Jiménez","B2 Intensivo"),"Atraso",c2("5 min · sin descuento","dentro de la tolerancia")]],hide=(2,),wide=3)
   +kv(("Reemplazos","con 48 h de aviso; las horas se pagan al profesor que cubre"),("Atrasos","minutos del reloj de asistencia; se descuentan según la política"),("Teacher of the Month · octubre",'<a href="FichaProfesor.html">P. Gómez · Quito</a> · +5%'))),
     card("Correo de payment sheet al profesor", kv(("Asunto","Payment sheet · Octubre 2026 · Cambridge Quito"),("Plantilla","Estimado/a «NOMBRES»: en octubre dictaste «hrs» horas a «V.H» por hora; descuentos «DCTOS»; subtotal «SUBT». Emite tu factura por «FACT» (RIMPE o régimen general) y confirma la cuenta «No. cuenta»."),("Plazo para observar","3 días desde el envío"),("Último envío",badge("Pendiente · se envía al aprobar","warn")))+row(btn("Enviar correo de payment sheet",None,True)))),
 card("Hoja del profesor por curso · P. Gómez · octubre 2026",table(["Curso","Horas del mes","Tarifa","Total","Horas al empezar el mes","Horas restantes","Factura"],[
   [c2("Adults B1 Virtual","0001-2026-0767 · Lu-Ma-Mi-Ju 19:00–21:00"),"24","$7.00","$168.00","36","12","412"],
   [c2("Adults A2","0001-2026-0620 · Lu-Mi 14:00–16:00"),"16","$7.00","$112.00","60","44","412"],
   [c2("Tutorías","sin código de curso · hoja manual"),"6","$7.00","$42.00","—","—","412"],
   [c2("Speaking placements","sin código de curso · hoja manual"),"2","$7.00","$14.00","—","—","412"]],wide=0)
   +kv(("Una hoja por curso","profesional, curso y código, duración en horas, horario y modalidad, mes, fecha de inicio y número de factura"),("Registro diario","fecha, hora de entrada y de salida, tiempo, secuencia y notas de avance: sale de las sesiones marcadas, el profesor ya no lo escribe"),("Estudiantes del curso","nombre, número de matrícula, sede y si está vigente o retirado: sale de la matrícula"),("Horas restantes","horas del contrato del curso menos las dictadas; en cero el curso debe cerrarse o pedir adenda"),("Consolidado del mes","todas las hojas de todos los profesores en una sola tabla para Contabilidad; reemplaza el archivo de horas totales"))),
 subtitle="Reemplaza el Excel + Drive de 2 días al mes")
page("PaymentSheet.html","Payment sheet",ps,"Payment sheet de profesores")

# 11 Comisiones
V3='<a href="DetalleMatricula.html">Ver</a>'
descuentos=table(["Fecha","Estudiante","Asesor","Venta","Precio lista","% dcto.","Descuento","Motivo","Aprobación","Acción"],[
  ["28 ago",c2('<a href="Ficha360.html">María Andrade</a>',"Quito · módulos 7–10"),"Carla M.","B1–B1+","$1,000","10%","-$100","Referido",badge("Dentro del límite","ok"),V3],
  ["11 oct",c2('<a href="Ficha360.html">Valeria Cedeño</a>',"Quito · B2"),"Carla M.","B2","$550","10%","-$55","Promoción octubre",badge("Dentro del límite","ok"),V3],
  ["11 oct",c2('<a href="Ficha360.html">Camila Sánchez</a>',"Ambato · A2–B1"),"Sofía L.","A2–B1","$1,000","15%","-$150","Convenio empresa",badge("Aprobado · Dir. Comercial","navy"),V3],
  ["10 oct",c2('<a href="Ficha360.html">Ana Ruiz (menor)</a>',"Quito · Kids 2"),"Carla M.","Kids 2","$387.50","0%","$0","—",badge("Sin descuento","neutral"),V3],
  ["09 oct",c2('<a href="Ficha360.html">Juan Pérez</a>',"Valle · A2"),"Diego R.","A2","$500","5%","-$25","Referido",badge("Dentro del límite","ok"),V3],
  ["24 sep",c2('<a href="Ficha360.html">Pedro Mora</a>',"Valle · B1 módulos 7–8"),"Diego R.","B1","$500","20%","-$100","Otro",badge("Rechazado · sin motivo válido","bad"),V3],
  ["06 oct",c2('<a href="Ficha360.html">Mateo Salazar (menor)</a>',"Ambato · A1"),"Sofía L.","A1","$420","10%","-$42","Hermano matriculado",badge("Dentro del límite","ok"),V3],
  ["03 oct",c2('<a href="Ficha360.html">Gabriela Núñez</a>',"Quito · A2"),"Carla M.","A2","$450","42%","-$189","Referido",badge("Pendiente de aprobación","warn"),V3]],hide=(3,),wide=1,tid="dctos")
com=shell("Comisiones y descuentos · Octubre 2026","Comisiones",
 tabs(["Comisiones","Descuentos otorgados"],"Comisiones",roles={"Descuentos otorgados":"ADM,GER,DIR,SUC"},panels={
  "Comisiones": only("ASE", card("Tu comisión de septiembre, en corto", kpis([("Matrículas válidas","24","base 15 · meta cumplida"),("Sobre la base","9","desde la matrícula 16"),("Comisión","$337.66","módulos, niveles, one to one, summer y bono"),("Se paga","octubre","tras la aprobación del período")])+progress(100,"Base superada: 24 de 15",CH[0])+row(btn("Preparar mi informe del mes","InformeComisiones.html",True),btn("Ver el cálculo paso a paso","DetalleComision.html"),btn("Exportar Excel"))))
   +only("ADM,GER,DIR,SUC", filters(sel("Período",["Octubre 2026","Septiembre 2026","Agosto 2026"],w="170px"),actions=kv(("Estado",badge("En revisión","warn")),("Total asesores","$714.18"),("Niveles vendidos","34"))))
   +only("ADM,GER,DIR,SUC", flow([("Borrador (cálculo automático)","","","done"),("En revisión (Dir. Comercial)","","","now"),("Aprobado (se paga)","","","")])
   +table(["Asesor","Sede","Matrículas válidas","Base","Sobre la base","Comisión","Acción"],[
    ["Carla M.","Quito","24","15 · meta cumplida","9","$337.66",'<a href="DetalleComision.html">Ver cálculo</a>'],
    ["Diego R.","Valle","25","30","0 · solo one to one, summer y bono","$147.80",'<a href="DetalleComision.html">Ver cálculo</a>'],
    ["Sofía L.","Ambato","14","6 · meta cumplida","8","$228.72",'<a href="DetalleComision.html">Ver cálculo</a>']])
   +two(card("Meta vs real por asesor", vbars([("Carla M.",[12,14]),("Diego R.",[12,9]),("Sofía L.",[10,11])],["Meta","Real"])),
        card("Tabla vigente · niveles presencial (extracto)", table(["Módulos vendidos en la venta","Kids","Teens","Adults"],[["1 nivel (2 módulos)","$32.00","$21.00","$22.00"],["2 niveles (4 módulos)","$79.00","$43.00","$44.00"],["3 niveles (6 módulos)","$142.00","$66.00","$68.00"]],wide=0)
          +kv(("Base","Quito y Valle 30 matrículas, Ambato 12; a la mitad si el asesor cumple la meta"),("Quién configura","Administración (Estefanía) en Reglas de comisión; los asesores solo consultan y exportan"),("Dirección Comercial","cobra aparte, sobre el crecimiento frente a la base comercial"))+row('<a href="ReglasComision.html" style="font-size:13px">Ver todas las tablas</a>')))
   +card("Reporte mensual por grupo · octubre 2026 · bloques del registro de matrículas", table(["Grupo","Asesor","Matrículas","Módulos / horas","Servicios educativos"],[
     [c2("2 módulos o más","nivel completo o varios"),"Carla M.","9","26 módulos","$6,500"],[c2("2 módulos o más","nivel completo o varios"),"Diego R.","5","12 módulos","$3,000"],
     [c2("1 módulo","módulo suelto"),"Carla M.","3","3 módulos","$750"],[c2("1 módulo","módulo suelto"),"Sofía L.","4","4 módulos","$1,000"],
     [c2("Horas","one to one, tailored y preparatorias"),"Carla M.","2","30 h","$900"],[c2("Horas","one to one, tailored y preparatorias"),"Sofía L.","1","10 h","$300"],
     [c2("Summer y cursos cortos","summer camp, clubes"),"Carla M.","3","3","$510"],[c2("Estudiante existente","ya era estudiante · no cuenta como nueva"),"Diego R.","2","2 módulos","$320"],[c2("Venta en otra sede","se registra con la sede donde estudia"),"Carla M.","1","4 módulos","$920"]],wide=0)
     +kv(("Bloques","los mismos del 'Reporte para comisiones' mensual: 2 módulos o más, 1 módulo, horas, summer y cursos cortos, estudiante existente y venta en otra sede"))+row(btn("Exportar Excel")))
   +card("Ventas que entran a la comisión de octubre · pagadas por completo en octubre", table(["Venta","Estudiante","Fecha de venta","Pagada por completo","Asesor","Monto","Comisión"],[
     [c2("V-2026-0338","multi-módulo · 2 niveles"),"Tomás Villacrés","12 ago 2026",badge("15 oct 2026","ok"),"Diego R.","$980",c2("$44.00","2 niveles Adults presencial")],
     [c2("V-2026-0371","1 nivel"),"Gabriela Núñez","18 sep 2026",badge("19 oct 2026","ok"),"Carla M.","$450",c2("$18.72","1 nivel Adults virtual")],
     [c2("V-2026-0411","1 nivel"),"Gabriel Mora","18 oct 2026",badge("18 oct 2026","ok"),"Carla M.","$500",c2("$18.72","1 nivel Adults virtual")],
     [c2("V-2026-0405","2 niveles"),"Martín Ortega","17 oct 2026",badge("Pendiente · cuota 2, 16 nov","warn"),"Ana P.","$880","$0.00"]],wide=0)
     +kv(("Regla","venta de agosto pagada por completo en octubre = venta de agosto en el tablero y comisión de octubre"),("Ventas vendidas en octubre sin pagar","no generan comisión hasta completar el pago")))),
  "Descuentos otorgados": kpis([("Ventas en la lista",agg("count","dctos"),"según filtros"),("Con descuento",agg("count:% dcto.=%","dctos"),"el resto sin descuento"),("Total descontado",agg("sum:Descuento","dctos","money0"),"sobre el precio de lista"),("Descuento promedio",agg("avg:% dcto.","dctos","pct"),"límite del asesor: 10%"),("Fuera del límite",agg("count:Aprobación=aprobación","dctos"),"aprobados, pendientes o rechazados")])
   +filters(search("Buscar","Estudiante o venta",w="220px"),sel("Asesor",["Todos","Carla M.","Diego R.","Sofía L."],w="140px"),sel("Aprobación",["Todos","Dentro del límite","Aprobado","Pendiente","Rechazado","Sin descuento"],w="170px"),sel("Período",["Octubre 2026","Septiembre 2026","Agosto 2026"],w="160px",col=False),actions=btn("Exportar"))
   +descuentos+pager(sv(34,18,9,7))
   +two(card("Descuento promedio por asesor", hbars([("Carla M. · 12 ventas",9),("Sofía L. · 9 ventas",8),("Diego R. · 8 ventas",6)],unit="")+kv(("Límite sin aprobación","10% (Configuración → Reglas de aprobación)"),("Más de 10%","requiere aprobación del Director Comercial"))),
        card("Motivos del mes", hbars([("Referido",11),("Promoción octubre",6),("Convenio empresa",3),("Hermano matriculado",2),("Otro",1)],unit="")+row(btn("Editar motivos permitidos","Configuracion.html")))),
 }),
 subtitle="Comisiones calculadas al cierre de mes; descuentos de cada asesor visibles para Dirección",
 actions=only("ADM,GER,DIR,SUC",split_actions(btn("Aprobar período",None,True)+btn("Reglas de comisión")+btn("Informes de asesores","InformeComisiones.html")+btn("Exportar"),2),True))
page("Comisiones.html","Comisiones",com,"Motor de comisiones")

# 11b Insights de IA (M9 + M8): todas las observaciones del asistente, por área, con prioridad y acción
INS_COMERCIAL={"Comercial","Cobranza","Dirección"}  # áreas que un académico (COO) no ve
def insight(area, sev, title, text, link, href, when="hoy"):
    k={"alta":"bad","media":"warn","baja":"neutral"}[sev]
    rl=f' data-roles="ADM,GER,DIR,SUC"' if area in INS_COMERCIAL else ""
    return (f'<div class="insight"{rl}><div class="insight-side"><span class="badge badge-{k}">{sev}</span><small>{when}</small></div><div class="insight-body"><small class="insight-area">{area}</small><b>{title}</b><p>{text}</p>'
            f'<div class="insight-actions"><a href="{href}" class="btn btn-primary">{link}</a>{btn("Marcar como atendido")}{btn("Descartar")}</div></div></div>')
INSIGHTS=[
 ("Académico","media","Teens B1 Virtual (Valle) abre en 2 semanas y su candidata aún no rinde el MOCK","Daniela Paredes tiene la clase demostrativa el 24 oct; si el MOCK y el pay scale toman más de una semana, el curso abre sin profesor. P. Gómez podría cubrir las primeras clases.","Ver candidata","DetalleCandidato.html","hoy"),
 ("Académico","alta","4 estudiantes pagaron y no tienen grupo asignado","Matriculados entre el 8 y 12 oct en Adults virtual; no aparecen en ningún curso ni equipo de Teams. Dos ya preguntaron por el enlace de clase.","Asignar grupo","Estudiantes.html","hoy"),
 ("Comercial","media","De los 20 que terminaron en septiembre, 6 no se han rematriculado","3 dijeron precio, 2 horario, 1 no responde. Los de horario podrían entrar al grupo de sábados que abre el 9 ene.","Ver retención","Reportes.html","hoy"),
 ("Inventario","alta","3 libros con stock negativo hoy: el correo de las 07:00 ya salió a 5 personas","Empower B1+ Combo B (Valle -2), Super Minds L3 (Ambato -2) y Aula Internacional 1 (todas). Hay 1 pedido en camino que cubre solo el primero.","Ver stock negativo","Inventario.html","hoy 07:00"),
 ("Comercial","media","Carla M. aplicó descuento en 10 de sus 12 ventas (promedio 9%)","Está dentro del límite del 10%, pero el 83% de sus ventas con descuento es el doble que el resto del equipo. Vale revisar si el motivo 'Referido' se está usando bien.","Ver descuentos otorgados","Comisiones.html","hoy"),
 ("Comercial","alta","Descuento del 42% bloquea una matrícula de $450","La solicitud de Carla M. para Gabriela Núñez espera desde ayer. Con 10% la matrícula cierra hoy; con 42% la comisión baja a $23 y requiere justificación.","Resolver en Aprobaciones","Aprobaciones.html","hace 1 día"),
 ("Académico","alta","14 estudiantes de A1 Sábados sin calificar","El curso 0001-2026-0430 terminó hace 5 días. Sin notas no se emiten certificados y los estudiantes no pueden matricularse en A2, donde hay 3 cupos esperándolos.","Calificar curso","DetalleCurso.html","hace 5 días"),
 ("Pagos a profesores","alta","Payment sheet de octubre con 3 alertas","L. Vega facturó $26 más que sus horas; R. Salas tiene contrato vencido con 8 h; D. Paredes entregó factura sin sesiones. Bloquean la aprobación.","Revisar payment sheet","PaymentSheet.html","hoy"),
 ("Académico","media","Teens B1 Virtual abre en 2 semanas sin profesor","P. Gómez tiene libres Lu-Ma-Mi-Ju 17:00–19:00, dicta B1 con 88% de asistencia y le quedan 8 h de contrato. Es el mejor candidato.","Ver perfil y asignar","FichaProfesor.html","hoy"),
 ("Cobranza","media","$12,450 en matrículas con saldo; el 60% vence con cursos que terminan en noviembre","4 cursos concentran $7,470. Conviene contactar antes del cierre: después del fin de curso la recuperación cae a la mitad.","Ver matrículas con saldo","Cursos.html","hoy"),
 ("Inventario","media","Stock negativo en 3 libros de cursos en marcha","Empower B1+ (Valle −2), Super Minds 3 WB y SB (Ambato). 4 estudiantes están sin material. Pedido sugerido a Books & Bits: 16 libros.","Crear pedido","NuevoPedido.html","hoy"),
 ("Comercial","media","Ambato lleva 2 semanas sin matrículas nuevas","Tiene 2 cursos por abrir con menos de 5 inscritos. Históricamente no abren con menos de 6. Hay 5 leads de Kommo sin contactar en esa sede.","Ver cursos de Ambato","Cursos.html","hace 3 días"),
 ("Académico","media","4 estudiantes de B1 Virtual con asistencia menor a 60%","Riesgo de perder el módulo 7. Dos de ellos nunca habían faltado antes de la semana pasada.","Ver estudiantes del curso","DetalleCurso.html","hoy"),
 ("Operación","baja","Aula Q-1 al 60% y C-2 (Valle) al 0% el sábado","El nuevo Kids 2 de sábado podría ir a C-2 sin chocar con otro curso.","Ver aulas","Configuracion.html","hoy"),
 ("Dirección","baja","Octubre va 9% sobre la meta de niveles","76 niveles vendidos sobre 70. Quito empuja (+15%); Ambato es la única sede bajo meta.","Ver dashboard ejecutivo","DashboardEjecutivo.html","hoy"),
]
_ins_rows="".join(insight(*i) for i in INSIGHTS)
page("Insights.html","Insights de IA",shell("Insights de IA","Insights de IA",
 only("ADM,GER,DIR,SUC", kpis([("Insights abiertos","14","5 de prioridad alta"),("Atendidos esta semana","7","tiempo medio de atención: 1.4 días"),("Impacto estimado","$21,300","matrículas y cobros en juego"),("Cobertura","7 áreas","académico · comercial · pagos · cobranza · inventario · operación · dirección")])),
 only("COO", kpis([("Insights abiertos","8","4 de prioridad alta"),("Atendidos esta semana","5","tiempo medio de atención: 1.2 días"),("Estudiantes en juego","26","sin grupo, sin nota o en riesgo"),("Cobertura","4 áreas","académico · pagos a profesores · inventario · operación")])),
 two(card("Insights por área", only("ADM,GER,DIR,SUC", hbars([("Académico",4),("Comercial",4),("Inventario",2),("Pagos a profesores",1),("Cobranza",1),("Operación",1),("Dirección",1)],""))+only("COO", hbars([("Académico",4),("Inventario",2),("Pagos a profesores",1),("Operación",1)],""))), card("Evolución (últimas 8 semanas)", linechart(["S1","S2","S3","S4","S5","S6","S7","S8"],{"Nuevos":[6,8,7,9,8,11,9,10],"Atendidos":[4,7,6,8,9,9,8,7]},h=150)+'<span class="kpi-sub">El asistente analiza cada noche la base unificada y propone acciones. Solo lectura: nada cambia sin que alguien lo confirme.</span>')),
 filters(sel("Área",["Todas","Académico","Comercial","Pagos a profesores","Cobranza","Inventario","Operación","Dirección"],w="180px",col=False),sel("Prioridad",["Todas","alta","media","baja"],w="130px",col=False),sel("Estado",["Abiertos","Atendidos","Descartados"],w="140px",col=False),actions=btn("Preguntar al asistente",None,False,action="",next=None) if False else '<button type="button" class="btn btn-ask" data-ask="¿Qué insight es el más urgente?">✦&nbsp;Preguntar al asistente</button>'),
 f'<div class="insights">{_ins_rows}</div>',
 subtitle="Todo lo que el asistente detectó en la base unificada, por área y prioridad"),"Insights de IA")

# 12 Reportes · las tres vistas comparten la misma barra de pestañas (cada una es una pantalla)
# 29 Constructor de reportes (guiado, para usuarios no técnicos)
PREG=[("¿Cuántos estudiantes nuevos tuvimos?","Por mes y por sede, con quién los trajo","users"),
      ("¿Quiénes nos deben dinero?","Matrículas con saldo, cuánto y desde cuándo","coin"),
      ("¿Cuánto facturamos en total este mes?","Suma de las facturas por sede y asesor, sin armar el Excel a mano","doc"),
      ("¿Qué matrículas están pagadas por completo y cuáles son abonos?","Para comisiones: cuenta el mes en que se completa el pago","coin"),
      ("¿Cómo van las ventas de cada asesor?","Niveles vendidos, meta y comisión","chart"),
      ("¿Qué facturamos y cobramos este mes?","Facturas, pagos, notas de crédito y XML del SRI","doc")]
PREG_COO=[("¿Qué cursos terminaron sin calificar?","Bloquean certificados y rematrícula","cal"),
      ("¿Cuántos aprobaron y cuántos perdieron el nivel?","Por programa, nivel y profesor","medal"),
      ("¿Cuántas horas dictó cada profesor?","Sesiones confirmadas del mes","grad"),
      ("¿Quiénes están en riesgo por asistencia?","Menos de 75% en el módulo actual","users")]
PREG_AREAS=[("Estudiantes y matrículas",[
      ("¿Cuántos estudiantes nuevos tuvimos?","Por mes y por sede, con quién los trajo","users"),
      ("¿Quiénes están activos, inactivos o en transición?","El consolidado de las 3 sedes, sin cruzar listas","users"),
      ("¿Quiénes están por terminar su nivel?","Para ofrecerles el siguiente a tiempo","spark"),
      ("¿Cuántos aprobaron y cuántos perdieron el nivel?","Por programa, nivel y profesor","medal"),
      ("¿Cuántos se rematricularon?","Retención por cohorte: terminaron, aprobaron, volvieron","trend"),
      ("¿De qué sectores vienen los estudiantes?","Por zona de la ciudad y sede","pin")]),
   ("Cursos y profesores",[
      ("¿Qué cursos están por abrir o sin profesor?","Con cupo, fecha de inicio y aula","book"),
      ("¿Qué cursos terminaron sin calificar?","Bloquean certificados y rematrícula","cal"),
      ("¿Cuántas horas dictó cada profesor?","Sesiones confirmadas y payment sheet del mes","grad"),
      ("¿Qué aulas y horarios están disponibles?","Ocupación por sede y franja","home"),
      ("¿Qué cursos abren próximamente y cuáles no tienen profesor?","Con cupo, fecha y equipo de Teams","cal")]),
   ("Ventas y facturación",[
      ("¿Qué facturamos y cobramos este mes?","Facturas, pagos y notas de crédito por sede","doc"),
      ("¿Quiénes nos deben dinero?","Facturas con saldo, días de atraso y asesor","coin"),
      ("¿Qué facturas faltan por autorizar o enviar?","Estado SRI y comprobantes sin enviar","check"),
      ("¿Cuánto facturamos en total este mes?","Suma de las facturas por sede y asesor, sin armar el Excel a mano","doc"),
      ("¿Qué matrículas están pagadas por completo y cuáles son abonos?","Para comisiones: cuenta el mes en que se completa el pago","coin"),
      ("¿Cómo van las ventas de cada asesor?","Niveles vendidos, meta y comisión","chart"),
      ("¿Qué descuentos dio cada asesor?","Porcentaje, monto, motivo y si fue aprobado","coin"),
      ("¿Este mes vs el anterior?","Ventas, matrículas y cobros comparados","trend"),
      ("Facturas y XML del SRI de un período","Para contabilidad: lista y archivos descargables","swap"),
      ("¿Qué ventas con tarjeta hubo y con qué lote?","Para cruzar con la liquidación del banco: lote, referencia y tipo de tarjeta","coin"),
      ("¿Qué traducciones se facturaron y ya se cobraron?","Para pagar al traductor solo lo que el cliente ya pagó","doc"),
      ("¿Cuánto se vendió de cada servicio y de cada libro?","El mismo detalle que llega a Dora, por cuenta y centro de costo","chart"),
      ("¿Cómo va cada empresa (B2B)?","Estudiantes, asistencia, aprobación y facturación por empresa","id")]),
   ("Inventario",[
      ("¿Qué libros faltan en stock?","Por sede, con pedidos en camino","box"),
      ("¿Qué compramos a cada proveedor?","Ingresos, egresos y notas de crédito por proveedor","swap"),
      ("¿Qué códigos de activación están sin asignar?","Comprados vs entregados","lock")]),
   ("Otra pregunta",[("Escríbela con tus palabras","El asistente arma el reporte y lo puedes guardar","chat")])]
AREAS_COMERCIALES={"Ventas y facturación"}  # un académico (COO) no ve estas preguntas
def picker_areas(areas, on=(0,0)):
    out=""
    for gi,(area,items) in enumerate(areas):
        rl=' data-roles="ADM,GER,DIR,SUC,ASE,SEC"' if area in AREAS_COMERCIALES else ""
        cards="".join(f'<button type="button" class="pick{" on" if (gi,i)==on else ""}" role="radio" aria-checked="{"true" if (gi,i)==on else "false"}">{ico(ic,"pick-ico")}<b>{t}</b><small>{d}</small></button>' for i,(t,d,ic) in enumerate(items))
        out+=f'<div class="pick-area"{rl}><h4>{area}</h4><div class="picker">{cards}</div></div>'
    return f'<div class="picker-areas" role="radiogroup">{out}</div>'
def picker(items, on=0):
    out="".join(f'<button type="button" class="pick{" on" if i==on else ""}" role="radio" aria-checked="{"true" if i==on else "false"}">{ico(ic,"pick-ico")}<b>{t}</b><small>{d}</small></button>' for i,(t,d,ic) in enumerate(items))
    return f'<div class="picker" role="radiogroup">{out}</div>'
def rep_tabs(active):
    return tabs([("Dashboard por rol","Reportes.html"),("Reportes self-service","ConstructorReportes.html"),("Dashboard ejecutivo","DashboardEjecutivo.html")],active,roles={"Dashboard ejecutivo":"ADM,GER,DIR"})
rep=shell("Reportes y dashboards","Reportes",
 rep_tabs("Dashboard por rol"),
 only("ADM,GER,DIR,SUC", kpis([("Ventas del mes (niveles)",sv(76,40,22,14),"meta 70 · 109%"),("Matrículas del mes",sv(52,28,15,9),"+8% vs sep"),("Cobrado / pendiente",sv("$31,200 / $12,450","$16,900 / $6,200","$9,100 / $4,100","$5,200 / $2,150"),"71% cobrado"),("Ocupación de cursos",sv("82%","86%","78%","75%"),sv("41 cursos activos","22 cursos","12 cursos","7 cursos"))])
 +two(card("Ventas por sede y modalidad (niveles, octubre)", vbars([("Quito",[24,16]),("Valle",[14,8]),("Ambato",[9,5])],["Presencial","Virtual"])),
     card("Pipeline comercial (Kommo → venta → matrícula)", funnel([("Leads Kommo",310),("Contactados",205),("Cotizaciones",120),("Ventas",76),("Matriculados",52)])))),
 only("COO", kpis([("Ocupación de cursos",sv("82%","86%","78%","75%"),sv("41 cursos activos","22 cursos","12 cursos","7 cursos")),("Asistencia promedio",sv("86%","88%","84%","83%"),"meta 85%"),("Aprobación (nota ≥ 7)",sv("91%","93%","89%","88%"),"módulos cerrados en sep"),("Terminados sin calificar",sv(2,1,1,0),"bloquean certificados")])
 +two(card("Aprobación por nivel (módulos cerrados, %)", hbars([(f"{n} · módulos {m}",v) for (n,m),v in zip(NIVELES,[94,91,90,88,86,92])],unit="")),
     card("Asistencia por sede y modalidad (%)", vbars([("Quito",[88,86]),("Valle",[85,82]),("Ambato",[84,81])],["Presencial","Virtual"])))),
 kpis([("Programas","12","Eaglets · Kids · Teens · Adults · Business · Exam Prep · Spanish · Summer · Tailored"),("Cursos activos",sv(41,22,12,7),sv("6 por abrir","3 por abrir","2 por abrir","1 por abrir")),("Estudiantes activos",sv(812,420,230,162),"43 corporativos"),("Libros en stock",sv("1,240","640","380","220"),"3 con stock negativo")]),
 two(card("Retención · cohorte que terminó en septiembre", funnel([("Terminaron su nivel",20),("Aprobaron (nota ≥ 7)",18),("Se rematricularon",14),("Rematrícula pagada",12)])+kv(("Retención","70% (14 de 20)"),("Se fueron","6 · 3 por precio, 2 por horario, 1 sin respuesta"),)+only("ADM,GER,DIR,SUC",kv(("Pendientes de pago","2 · recordatorio enviado")))+row(btn("Ver quiénes no se rematricularon","Estudiantes.html"))),
     card("Alertas de información escondida", table(["Alerta","Cuántos","Acción"],[[c2("Estudiantes sin grupo asignado","matriculados y pagados, sin curso"),"4",'<a href="Estudiantes.html">Ver</a>'],[c2("Grupos de Teams sin profesor","curso virtual creado sin docente"),"1",'<a href="Programas.html">Ver</a>'],[c2("Cursos por abrir sin profesor","inician en menos de 3 semanas"),"2",'<a href="Cursos.html">Ver</a>'],[c2("Terminados sin calificar","bloquean certificado y rematrícula"),"2",'<a href="Cursos.html">Ver</a>'],],wide=0)+only("ADM,GER,DIR,SUC",table(["Alerta comercial","Cuántos","Acción"],[[c2("Rematrículas pendientes de pago","más de 5 días"),"2",'<a href="Facturas.html">Ver</a>']],wide=0)))),
 card("Cursos que abren próximamente", table(["Curso","Programa · modalidad · tipo","Inicia","Profesor","Cupo","Estado","Acción"],[[c2("Teens B1 Virtual","0001-2026-0772 · Valle"),"Teens · Virtual · Grupal","20 oct","P. Gómez","6 / 12",badge("Confirmado","ok"),'<a href="DetalleCurso.html">Ver</a>'],[c2("Teens A2","0001-2026-0192 · Ambato"),"Teens · Presencial · Grupal","27 oct","sin asignar","5 / 10",badge("Sin profesor","bad"),'<a href="DetalleCurso.html">Ver</a>'],[c2("Preescolar Pre 1","0001-2026-0801 · Quito"),"Preescolar · Presencial · Grupal","3 nov","M. Castro","4 / 8",badge("Cupo bajo","warn"),'<a href="DetalleCurso.html">Ver</a>'],[c2("ESL B1 módulo 8","0001-2026-0767 · Quito · continúa"),"Adults · Virtual · Grupal","3 nov","P. Gómez","12 / 15",badge("Confirmado","ok"),'<a href="DetalleCurso.html">Ver</a>'],[c2("Business · Grupo Nova","0001-2026-0810 · Ambato"),"Business · Virtual · One to one","10 nov","L. Vega","1 / 1",badge("Confirmado","ok"),'<a href="DetalleCurso.html">Ver</a>']],wide=0)+row(btn("Exportar PDF"))),
 card("¿Qué quieres saber hoy?", only("ADM,GER,DIR,SUC",picker(PREG[:4],None))+only("COO",picker(PREG_COO,None))+row(btn("Armar mi reporte","ConstructorReportes.html",True),btn("Ver reportes guardados","ConstructorReportes.html")),extra='<small class="card-hint">Elige una pregunta y te la respondemos en palabras, gráfico y tabla</small>'),
 subtitle="Estefanía arma sus propios reportes sin pedirle nada a un desarrollador")
page("Reportes.html","Reportes",rep,"Reportes y dashboards")


# 13 Usuarios y roles
page("Usuarios.html","Usuarios",shell("Usuarios y roles","Usuarios y roles",
 filters(search("Buscar","Nombre o email",w="260px"),sel("Rol",["Todos","Administrador General","Gerente General","Director Comercial","Administrador de Sucursal","Coordinador Académico","Asesor Comercial","Secretaría","Profesor (consulta)"],w="220px"),sel("Estado",["Todos","Activo","Inactivo"],w="130px"),actions=btn("Nuevo usuario",None,True)),
 ltable("usuarios",["Usuario","Rol","Sedes visibles","Estado","Acción"],[["Estefanía","Administrador General","Todas",badge("Activo","ok"),'<a href="NuevoUsuario.html">Editar</a>'],["Carla M.","Asesor Comercial","Quito",badge("Activo","ok"),'<a href="NuevoUsuario.html">Editar</a>'],["Coord. Académica","Coordinador Académico","Valle",badge("Activo","ok"),'<a href="NuevoUsuario.html">Editar</a>'],["P. Gómez","Profesor (consulta)","Quito",badge("Activo","ok"),'<a href="NuevoUsuario.html">Editar</a>'],["Diego R.","Asesor Comercial","Valle",badge("Activo","ok"),'<a href="NuevoUsuario.html">Editar</a>'],["Sofía L.","Asesor Comercial","Ambato",badge("Activo","ok"),'<a href="NuevoUsuario.html">Editar</a>'],["Dir. Comercial","Director Comercial","Todas",badge("Activo","ok"),'<a href="NuevoUsuario.html">Editar</a>'],["Secretaría Ambato","Secretaría","Ambato",badge("Inactivo","neutral"),'<a href="NuevoUsuario.html">Editar</a>'],["Admin. Sucursal Valle","Administrador de Sucursal","Valle",badge("Activo","ok"),'<a href="NuevoUsuario.html">Editar</a>'],["Gerencia","Gerente General","Todas",badge("Activo","ok"),'<a href="NuevoUsuario.html">Editar</a>']],sede=2),
 note("Los empleados de TeamDesk (tabla Employees: p. ej. 'Administrador de Sucursal') se migran como usuarios con rol; los datos personales del empleado (cédula, teléfono, cumpleaños) quedan en su ficha de usuario, no en una tabla aparte."),
 card("Matriz de permisos por rol", table(["Acción","Admin General","Gerente","Dir. Comercial","Admin. Sucursal","Coord. Académica","Asesor","Secretaría"],[["Crear estudiante / matrícula","✓","—","✓","✓","—","✓","✓"],["Aplicar descuento >10%","✓","—","✓","—","—","—","—"],["Aprobar profesor","✓","✓","✓","—","—","—","—"],["Calificar curso (pass/fail)","✓","—","—","—","✓","—","—"],["Aprobar payment sheet","✓","✓","—","✓","—","—","—"],["Exportar base completa","✓","—","—","—","—","—","—"],["Ver otras sedes","✓","✓","✓","—","—","—","—"],["Dashboard ejecutivo","✓","✓","✓","—","—","—","—"]])),
 subtitle="RBAC: roles, permisos por acción y visibilidad multi-sede"),"Usuarios y roles")

# 14 Audit log
page("AuditLog.html","Audit log",shell("Audit log","Audit log",
 filters(sel("Período",PERIODOS,w="150px",col="@Fecha/hora"),sel("Usuario",["Todos","Estefanía","Carla M.","Dir. Comercial","Secretaría","Coord. Académica"],w="160px"),sel("Acción",["Todas","Creó","Modificó","Aprobó","Rechazó","Exportó","Eliminó"],w="130px"),sel("Entidad",["Todas","Estudiante","Factura","Descuento","Profesor","Tarifa","Curso","Inventario"],w="140px"),actions='<span class="result-count" aria-live="polite"></span>'+btn("Exportar log")),
 table(["Fecha/hora","Usuario","Acción","Entidad","Detalle","IP / sede"],[["04 oct 10:12","Carla M.","Creó","Estudiante","Gabriela Núñez","Quito"],["04 oct 09:40","Carla M.","Solicitó","Descuento","42% · Gabriela Núñez · pendiente","Quito"],["03 oct 17:05","Secretaría","Exportó","Estudiantes","120 registros (filtro Valle)","Valle"],["03 oct 15:30","Estefanía","Modificó","Tarifa","P. Gómez $6.50 → $7.00","Quito"],["03 oct 11:20","Coord. Académica","Creó","Curso","Teens B1 Virtual · Valle","Valle"],["02 oct 16:45","Carla M.","Rechazó","Descuento","Solicitud 30% · Luis Torres (retirada)","Quito"],["02 oct 10:05","Secretaría","Modificó","Inventario","Traslado 3 × Adults B1 Quito → Valle","Valle"],["01 oct 09:30","Dir. Comercial","Aprobó","Profesor","M. Castro · $6.50/h","Ambato"],["30 sep 18:00","Estefanía","Eliminó","Curso","Kids 1 Tarde (sin inscritos)","Ambato"]],sede=5,tid="audit"),
 pager(sv("4,120","2,210","1,180","730"),50),
 card("Alertas marcadas para revisión", table(["Fecha","Alerta","Usuario","Estado"],[["03 oct 17:05","Exportación masiva: 120 estudiantes (incluye menores)","Secretaría",badge("Revisada","ok")],["03 oct 15:30","Cambio de tarifa de profesor","Estefanía",badge("Pendiente","warn")],["02 oct 11:00","Descuento fuera de regla (42%)","Carla M.",badge("Rechazado","bad")]])+note("Exportaciones masivas, cambios de tarifa y descuentos fuera de regla se marcan automáticamente (LOPDP, datos de menores). Nada se borra.")),
 card("Papelera", table(["Eliminado","Registro","Por","Acción"],[["30 sep 18:00","Curso Kids 1 Tarde (sin inscritos) · Ambato","Estefanía",btn("Restaurar")],["28 sep 11:10","Estudiante duplicado · Juan Pérez (Valle)","Secretaría",btn("Restaurar")],["20 sep 09:45","Factura borrador sin número · Consumidor final","Diego R.",btn("Restaurar")]])+kv(("Se conserva","90 días; después se archiva, y el audit log nunca se borra"))),
 subtitle="Quién hizo qué, cuándo y desde dónde. Nada se borra."),"Audit log")

VP='<a href="DetalleProducto.html">Ver</a>'
def prod(cod,nombre,sub,tipo,cat,prog,precio,iva,stock,estado="Activo"):
    k={"Activo":"ok","Inactivo":"neutral","Sin stock":"bad"}[estado]
    return [cod,c2(f'<a href="DetalleProducto.html">{nombre}</a>',sub),tipo,cat,prog,precio,iva,stock,badge(estado,k),VP]
catalogo=table(["Código","Producto o servicio","Tipo","Categoría","Programa","Precio","IVA","Stock (Q / V / A)","Estado","Acción"],[
  prod("00139","Servicios educativos · nivel (2 módulos)","Precio por nivel según programa y modalidad · se factura como servicio","Servicio","Servicio educativo","Adults · Teens · Kids","$450–$550","0%","—"),
  prod("00140","Matrícula (tuition fee)","Una vez por estudiante nuevo · $0 en promociones","Servicio","Servicio educativo","Todos","$30.00","0%","—"),
  prod("00151","Clases individuales / Tailored","Precio por hora · corporativo o particular","Servicio","Servicio educativo","Tailored","$18.00 / h","0%","—"),
  prod("00160","Club de conversación","Sábados · 4 sesiones al mes","Servicio","Servicio educativo","Adults","$25.00 / mes","0%","—"),
  prod("00170","Examen internacional B2 First (FCE)","Inscripción al examen Cambridge · se paga al centro autorizado","Servicio","Examen internacional","Adults · Teens","$215.00","0%","—"),
  prod("00171","Examen internacional A2 Key (KET) for Schools","Inscripción al examen Cambridge","Servicio","Examen internacional","Teens · Kids","$120.00","0%","—"),
  prod("00180","Summer Camp Teens · 2 semanas","Julio · incluye camiseta y materiales","Servicio","Programa especial","Teens","$180.00","0%","—"),
  prod("00190","Certificado de nivel (reimpresión)","Duplicado físico del certificado","Servicio","Otro servicio","Todos","$5.00","12%","—"),
  prod("1132","Empower A1 Starter SB with digital pack 2nd Ed","ISBN 9781108961691 · Cambridge · nivel A1 · módulos 1–2","Producto","Libro","Adults","$70.00","0%","2 / 1 / 0"),
  prod("1141","Empower B1+ Intermediate Combo B with digital pack","ISBN 9781108961523 · nivel B1+ · módulos 9–10","Producto","Libro","Adults","$40.00","0%","4 / -2 / 1","Sin stock"),
  prod("1115","Prepare 3 SB with eBook 2E","ISBN 9781009029780 · nivel A2 · módulos 3–4","Producto","Libro","Teens","$40.00","0%","8 / 2 / 5"),
  prod("1116","Prepare 3 WB with Digital Pack 2E","ISBN 9781009030502 · workbook · nivel A2","Producto","Libro","Teens","$24.00","0%","1 / 1 / 1"),
  prod("1292","Super Minds 2Ed Level 3 SB with eBook","ISBN 9781108812276 · Kids 2","Producto","Libro","Kids","$36.00","0%","3 / 0 / -2","Sin stock"),
  prod("1309","Compact First Student's Digital Pack 3rd Edition","ISBN 9781009013482 · código de activación · sin stock físico","Producto","Libro digital","Adults","$54.50","0%","13 códigos"),
  prod("1230","Aula Internacional Nueva Edición 1 · Libro del alumno","ISBN 9788419236043 · programa de español · módulos 1–2","Producto","Libro","Spanish","$58.00","0%","0 / 0 / 0","Sin stock"),
  prod("1341","Botella térmica corporativa azul","Merchandising · obsequio de matrícula","Producto","Merchandising","Todos","$10.43","12%","12 / 6 / 4"),
  prod("1261","Camiseta Summer Camp teens","Tallas S–XL · incluida en Summer Camp","Producto","Merchandising","Teens","$11.00","12%","20 / 0 / 0"),
  prod("1453","Canguro celeste","Merchandising","Producto","Merchandising","Todos","$11.31","12%","5 / 0 / 0"),
  prod("1999","Libreta Superpower","Útiles · obsequio Kids","Producto","Merchandising","Kids","$10.00","12%","25 / 10 / 8"),
  prod("1228","Complete Advanced SB with digital pack 3rd Ed","ISBN 9781009162333 · nivel C1 · descontinuado","Producto","Libro","Adults","$83.00","0%","0 / 0 / 0","Inactivo")],hide=(0,2,4),wide=1)
productos_tab=(kpis([("Productos",sv("96","96","96","96"),"libros, digitales y merchandising"),("Servicios",sv("14","14","14","14"),"niveles, exámenes, programas"),("Sin stock en alguna sede",sv("9","4","3","2"),"3 con stock negativo"),("Códigos digitales sin asignar",sv("13","6","4","3"),"comprados, sin entregar")])
  +filters(search("Buscar","Código, ISBN, nombre o descripción",w="280px"),sel("Tipo",["Todos","Producto","Servicio"],w="130px"),sel("Categoría",["Todas","Libro","Libro digital","Merchandising","Servicio educativo","Examen internacional","Programa especial","Otro servicio"],w="180px"),sel("Programa",["Todos","Adults","Teens","Kids","Spanish","Tailored"],w="130px"),sel("Estado",["Todos","Activo","Sin stock","Inactivo"],w="130px"),actions=btn("Nuevo producto o servicio",None,True,"Se crea el producto o servicio con código, tipo, categoría, precio, IVA y, si aplica, ISBN, stock por sede y parámetros de matrícula (programa, modalidad, módulos).","DetalleProducto.html")+btn("Importar catálogo","ImportExport.html")+btn("Exportar"))
  +catalogo+pager(sv(110,110,110,110)))
page("DetalleProducto.html","Detalle producto",shell("Empower B1+ Intermediate Combo B","Configuración",
 hero([("Tipo","Producto físico · no digital"),("Categoría","Libro · Student Book + Workbook"),("ISBN","9781108961523"),("Precio de venta","$40.00 · IVA 0% · $40.00 con IVA"),("Costo último ingreso","$35.98 · Books & Bits · 1 oct"),("Stock","Quito 4 · Valle -2 · Ambato 1"),("Códigos digitales","2 comprados · 1 sin asignar"),("Descripción","Combo B · nivel B1+ · English for Adults")],
   btn("Editar",None,False,"Se editan nombre, precio, IVA, categoría y parámetros de matrícula; el historial de precios guarda el cambio. "+AUDIT)+btn("Pedir a proveedor","NuevoPedido.html")+btn("Ver movimientos","Movimientos.html")+btn("Desactivar",None,False,"El producto deja de ofrecerse en nuevas ventas; las matrículas existentes no cambian. "+AUDIT),
   tag='<span class="hero-code">1141</span>'+badge("Producto","navy")+badge("Activo","ok")+badge("Stock negativo en Valle","bad")),
 two(card("Parámetros de matrícula", kv(("Programa","English for Adults"),("Nivel","B1+"),("Módulos","9 y 10"),("Modalidades","Virtual y presencial"),("Se descuenta del stock","al matricular, de la sede del curso"),("Reemplaza a","Empower B1+ 1st Ed (inactivo)"))+row(btn("Editar parámetros",None,False,"Se editan programa, nivel, módulos y modalidades en los que este producto se entrega al matricular."))),
     card("Stock por sede", table(["Sede","Stock","Estado"],[[c2("Quito","comprometido 5 · mínimo 6"),"4",badge("Bajo mínimo","warn")],[c2("Valle","comprometido 3 · mínimo 6"),"-2",badge("Negativo","bad")],[c2("Ambato","comprometido 0 · mínimo 4"),"1",badge("Bajo mínimo","warn")]],wide=0)+kv(("Pedido en camino","#P-041 · 12 unidades · llega 8 oct")))),
 two(card("Códigos de activación comprados", table(["Código","Estado"],[[c2("EMP-B1P-7K2Q-…","Ingreso IM202610-01 · 1 oct · sin entregar"),badge("Sin asignar","warn")],[c2("EMP-B1P-3M9X-…","Ingreso IM202609-12 · reservado para María Andrade (módulo 9) · 12 oct"),badge("Entregado","ok")]],wide=0)),
     card("Historial de precios", table(["Vigente desde","Precio","IVA","Cambió"],[["1 ene 2026","$40.00","0%","Administración"],["1 ene 2025","$38.00","0%","Administración"],["1 mar 2024","$36.00","0%","Administración"]]))),
 card("Movimientos recientes", table(["Fecha","Tipo","Sede","Cantidad","Vinculado a","Usuario"],[["28 ago","Reserva · venta","Quito","-1","Factura 000021090 · María Andrade","Carla M."],["01 oct","Ingreso · proveedor","Valle","+1","IM202610-01 · Books & Bits","Secretaría Valle"],["30 sep","Devolución","Quito","+1","NC-000000312 · Luis Torres","Secretaría Quito"],["25 sep","Traslado","Quito → Ambato","1","Movimiento MV-0912","Secretaría Quito"]])),
 subtitle="Equivale al registro Product/Service de TeamDesk: ítem, precio e IVA, stock, parámetros de matrícula y códigos comprados"),"Detalle de producto o servicio")

# 15 Configuración
page("Configuracion.html","Configuración",shell("Configuración","Configuración",
 tabs(["Sedes","Aulas","Programas y niveles","Productos y servicios","Empresas y convenios","Tarifas de profesores","Reglas de aprobación","Metas comerciales","Plantillas de correo","Parámetros"],"Programas y niveles",{
  "Metas comerciales": filters(sel("Período",["Octubre 2026","Noviembre 2026","2026"],w="150px",col=False),sel("Sede",["Todas","Quito","Valle","Ambato","Cuenca"],w="130px",col=False))+table(["Indicador","Quito","Valle","Ambato","Cuenca"],[["Nuevas matrículas válidas","26","13","8","5"],["Servicios educativos","$10,000","$5,000","$3,000","$2,000"],["Niveles vendidos","12","6","4","2"],["Exámenes internacionales","8","4","2","2"]])+kv(("Servicios educativos","excluye inscripción y materiales"))+row(btn("Editar metas")),
  "Plantillas de correo": table(["Plantilla","Categoría","Se usa en","Canal","Acción"],[
     [c2("Bienvenida al curso","enlace de clase, horario y profesor"),"Académico","al confirmar la matrícula","Correo y WhatsApp",btn("Editar")],
     [c2("Enlace de clase","Zoom / Teams del curso"),"Académico","Enviar enlace de clase","Correo y WhatsApp",btn("Editar")],
     [c2("Recordatorio de pago","cuota por vencer o vencida, con saldo"),"Cobranza","Cartera y estado de cuenta","Correo y WhatsApp",btn("Editar")],
     [c2("Rematrícula","te faltan X días"),"Comercial","recordatorios automáticos","Correo y WhatsApp",btn("Editar")],
     [c2("Certificado emitido","PDF con código de verificación"),"Académico","al cerrar el nivel","Correo",btn("Editar")],
     [c2("Comunicado general","texto libre"),"Masivo","Correo masivo de Estudiantes y Profesores","Correo",btn("Editar")]],wide=0)+row(btn("Nueva plantilla",None,True)),
  "Sedes": table(["Sede","Ciudad","Dirección","Aulas","Base TeamDesk de origen","Estado"],[["Quito centro","Quito","Av. Amazonas N24-03","6","Cambridge Quito","Activa"],["Valle de los Chillos","Quito","Av. Ilaló 120","7","Cambridge Los Chillos","Activa"],["Ambato","Ambato","Av. Cevallos 08-33","3","Cambridge Ambato","Activa"],["Quito Norte","Quito","—","—","—","Próxima"]])+note("Hoy cada sede es una base TeamDesk independiente. La migración las consolida en una sola base con el campo Sede.")+row(btn("Nueva sede",None,True)),
  "Aulas": filters(sel("Sede",["Todas","Quito","Valle","Ambato"],w="140px",col=False),sel("Tipo",["Todas","Física","Virtual"],w="130px"),actions=btn("Nueva aula",None,True,"Se crea el aula con sus dimensiones; la capacidad se calcula con la norma SETEC (2 m² instructor + 1.5 m² por estudiante).","Configuracion.html"))+table(["Aula","Sede","Tipo","Dimensiones","Área","Capacidad SETEC","Ocupación semanal","Cursos activos","Estado"],[
     ["C-1","Valle","Física","3.40 × 4.30 m","14.62 m²","9 estudiantes","12 h / 60 h","1",badge("Disponible","ok")],
     ["C-2","Valle","Física","3.40 × 3.80 m","12.92 m²","9 estudiantes","0 h / 60 h","0",badge("Libre")],
     ["C-3","Valle","Física","4.65 × 3.85 m","17.90 m²","12 estudiantes","20 h / 60 h","2",badge("Disponible","ok")],
     ["C-5","Valle","Física","4.65 × 3.85 m","17.90 m²","12 estudiantes","8 h / 60 h","1",badge("Disponible","ok")],
     ["C-7","Valle","Física","2.90 × 3.10 m","8.99 m²","5 estudiantes","4 h / 60 h","1",badge("Disponible","ok")],
     ["Q-1","Quito","Física","5.00 × 4.00 m","20.00 m²","12 estudiantes","36 h / 60 h","3",badge("Alta ocupación","warn")],
     ["A-1","Ambato","Física","4.00 × 3.50 m","14.00 m²","8 estudiantes","8 h / 60 h","1",badge("Disponible","ok")],
     ["Zoom 2","Quito","Virtual","—","—","15 estudiantes","8 h / 60 h","1",badge("Disponible","ok")]],sede=1)+note("Capacidad SETEC: 2 m² para el instructor y 1.5 m² por estudiante. Al crear un curso, el cupo no puede superar la capacidad del aula y el horario no puede chocar con otro curso en la misma aula."),
  "Programas y niveles": two(card("Programas", table(["Programa","Módulos","Estado"],[[c2("Cambridge Eaglets (preescolar)","4–5 años · 12 h por módulo · 1 h por sesión"),"4",badge("Activo","ok")],[c2("English for Kids","6–11 años · 16 h por módulo"),"8",badge("Activo","ok")],[c2("English for Teens","12–17 años · 18 h por módulo"),"12",badge("Activo","ok")],[c2("English for Adults (ESL)","18+ años · 18 h por módulo"),"16 (A1–C1)",badge("Activo","ok")],[c2("Business English","Ejecutivos y empresas · one to one o grupal · a medida"),"a medida",badge("Activo","ok")],[c2("Exam Preparation","B2 First, C1 Advanced, A2 Key for Schools · 36 h"),"1 por examen",badge("Activo","ok")],[c2("Listening & Speaking","Complementario · club y refuerzo"),"libre",badge("Activo","ok")],[c2("Spanish","Español para extranjeros · Aula Internacional"),"8 (4 niveles)",badge("Activo","ok")],[c2("Summer for Kids · Preschoolers · Teens","Vacacionales de julio · 2 semanas"),"1",badge("Activo","ok")],[c2("Tailored","Corporativo o individual · a medida"),"a medida",badge("Activo","ok")],[c2("English for Adults Virtual · Online","Legado TeamDesk: ahora English for Adults + modalidad Virtual"),"—",badge("Migrado","neutral")]])+row('<a href="Programas.html" class="btn">Ver jerarquía completa</a>')),
     card("Regla nivel ↔ módulo", note("1 nivel comercial = 2 módulos académicos. Se vende y factura por nivel; se dicta y califica por módulo. Un módulo aprobado consume medio nivel del paquete del estudiante.")+tabla_niveles()))+
     table(["Programa","Nivel","Módulos","Precio virtual","Precio presencial","Vigencia","Estado"],[["Adults",n,m,pv,pp,"2026","Activo"] for (n,m),(pv,pp) in zip(NIVELES,[("$450","$500"),("$450","$500"),("$500","$550"),("$500","$550"),("$550","$600"),("$580","$630")])]+[["Teens","A2","3–6","$420","$470","2026","Activo"],["Kids","Kids 2","3–4","$380","$420","2026","Activo"]])+row(btn("Nuevo nivel",None,True),btn("Editar precios")),
  "Productos y servicios": productos_tab,
  "Empresas y convenios": table(["Empresa","RUC","Convenio","Paga","Vigencia","Acción"],[[c2("Grupo Nova","Ambato · RR. HH."),"1790012345001","15%","Empresa · 30 días","hasta dic 2027",'<a href="DetalleEmpresa.html">Ver</a>'],[c2("Banco del Valle","Quito"),"1790098765001","10%","Empleado","hasta jun 2027",'<a href="DetalleEmpresa.html">Ver</a>'],[c2("Clínica Santa Fe","Quito"),"1790055555001","10%","Empresa · 30 días","hasta mar 2027",'<a href="DetalleEmpresa.html">Ver</a>'],[c2("Colegio Los Andes","Valle · institucional"),"1790077777001","20% · Kids y Teens","Empleado","por renovar · dic 2026",'<a href="DetalleEmpresa.html">Ver</a>']],wide=0)+row(btn("Nueva empresa","NuevaEmpresa.html",True)),
  "Tarifas de profesores": table(["Tipo de contrato","Tarifa base / hora","Modalidad","Vigencia","Estado"],[["Por horas","$7.00","Presencial","2026","Activa"],["Por horas","$6.50","Virtual","2026","Activa"],["Nómina","Salario mensual","Ambas","2026","Activa"]])+note("La tarifa individual se fija en la ficha del profesor y requiere aprobación de Dirección."),
  "Reglas de aprobación": table(["Regla","Condición","Aprueba","Estado"],[["Descuento del asesor sin aprobación","Hasta 10% · con motivo obligatorio","Nadie (se registra y Dirección lo ve)","Activa"],["Descuento fuera de regla","> 10%","Director Comercial","Activa"],["Alta de profesor","Nunca · Coordinación Académica lo crea directamente","— (queda en audit log)","Activa"],["Tarifa de profesor fuera de tabla","Tarifa por hora distinta a la tabla vigente","Dirección","Activa"],["Asignación sin contrato","Profesor sin contrato vigente","Coordinación Académica","Activa"],["Exportar base completa","Siempre","Administrador General","Activa"]])+row(btn("Nueva regla",None,True)),
  "Parámetros": form(title="Generales", fields=[("Moneda","USD",'select',["USD"]),("Zona horaria","America/Guayaquil",'select',["America/Guayaquil"]),("Días de vencimiento de factura a crédito","15",'number'),("Umbral de alerta de stock (mínimo por sede)","6",'number'),("Email de notificaciones del sistema","notificaciones@cambridgesol.edu.ec",'email'),("Proveedor de libros por defecto","Books & Bits",'select',["Books & Bits","Otro"])])
   +form(title="Correo diario de stock negativo", fields=[("Activo","Sí",'select',["Sí","No"]),("Hora de envío","07:00",'time'),("Destinatarios","secretaria.quito@…, secretaria.valle@…, secretaria.ambato@…, admin.sucursal@…, gerencia@…",'textarea'),("Incluir bajo mínimo además de negativo","Sí",'select',["Sí","No"]),("Enviar también cuando no haya novedades","No",'select',["No","Sí"]),("Copiar al asistente de insights","Sí",'select',["Sí","No"])])
   +row(btn("Guardar cambios",None,True)),
 }),
 subtitle="Todo lo que hoy está hardcodeado en TeamDesk, configurable sin desarrollador"),"Configuración")

# 16 Nuevo estudiante
page("NuevoEstudiante.html","Nuevo estudiante",shell("Nuevo estudiante","Estudiantes",
 form(title="Datos de la persona que estudiará", fields=[("Nombres","MARÍA",'text',None,True,"Se escribe en mayúsculas"),("Apellidos","ANDRADE",'text',None,True,"Se escribe en mayúsculas"),("Cédula / ID","1712345678",'text',None,True,"10 dígitos; al guardar se detectan duplicados en las 4 sedes"),("Género","Femenino",'select',["Femenino","Masculino","Otro / prefiere no decir"],True),("Fecha de nacimiento","2001-05-14",'date',None,True,"Edad: se calcula sola; si es menor de 18 el representante es obligatorio"),("Discapacidad","No",'select',["No","Sí · se marca como dato sensible"],True),("Ocupación","Trabaja",'select',["Estudia","Trabaja","Estudia y trabaja","Otra"],True),("Lugar de estudio o trabajo","Banco del Pacífico",'text',None,True,"Según la ocupación elegida"),("Email","maria.andrade@ejemplo.com",'email',None,True),("Teléfono","099 000 0001",'tel',None,True),"@@DIR@@","Sede",("Ocupación / empresa","Ej. Analista · Banco Pichincha"),"@@ORIGEN@@"]),
 two(form(title="Datos de facturación (destinatario de la factura)", fields=[("Tipo de identificación","Cédula",'select',["Cédula","Pasaporte","RUC"],True),("¿Facturar a nombre del estudiante?","Sí · se completa con su ficha",'select',["Sí · se completa con su ficha","No · otra persona o empresa"],True,"Si es Sí, puedes revisar y editar antes de guardar"),("Dirección de facturación","Av. Amazonas y NN. UU.",'text',None,True),("Teléfono de facturación","099 000 0001",'tel',None,True),("Nombre o razón social para la factura","María Andrade"),("CED / RUC de facturación","1712345678"),("Correo para comprobantes SRI","maria.andrade@ejemplo.com",'email')],cols=1),
     form(title="Ubicación y origen", fields=[("Programa de interés","English for Adults (ESL)",'select',["Preescolar","English for Kids","English for Teens","English for Adults (ESL)","Business English"],True),("Examen de ubicación","Agendar",'select',["Agendar","Ya rendido · resultado A2 módulo 3","No aplica · empieza en el módulo 1"],True,"Define el módulo de inicio"),("Asesor asignado","Carla M.",'select',["Carla M.","Diego R.","Sofía L."],True),("Lead de Kommo (origen)","Automático si viene de Leads",'text',None,False,"Automático"),("Consentimiento de datos (LOPDP)","Firmado",'select',["Firmado","Pendiente · se envía al correo"],True)],cols=1))
 +row(btn("Agendar examen de ubicación")),
 '<div id="rep-toggle" class="card" hidden><div class="form-grid cols-2">'+field("¿Alguien se hace cargo del estudiante?","No · es mayor de edad y responde por sí mismo",'select',["No · es mayor de edad y responde por sí mismo","Sí · un representante o quien paga quiere figurar como responsable"],False,"Para mayores de 18 el representante es opcional (por ejemplo, el papá paga y quiere recibir avisos)")+'</div></div>'
 +'<div id="rep-card">'+card("Representante", form([("Nombre del representante","",'text',None,True),("Relación","Madre / padre",'select',["Madre / padre","Tutor legal","Empresa","Otra"],True),("Cédula del representante","",'text',None,True),("Teléfono del representante","099 000 0000",'tel',None,True),("Correo del representante","nombre@ejemplo.com",'email',None,True,"Recibe el contrato para aceptarlo, los recordatorios de cuotas y los avisos académicos"),("Autorización firmada","",'file')])+kv(("Menor de 18",'<span id="rep-why">obligatorio: firma el contrato y recibe las notas y comunicados</span>'),("Dato sensible","menor de edad y discapacidad se marcan en toda exportación (LOPDP)")))+'</div>',
 card("Adjuntos", upload("Contrato de servicios de la primera matrícula","PDF firmado · obligatorio en la primera matrícula")+upload("Condiciones especiales (opcional)","Documentos formales de acuerdos especiales")),
 foot(btn("Guardar y matricular","NuevaVenta.html",True,"Antes de guardar se buscan cédulas iguales en las 4 sedes: si ya existe, se ofrece reutilizar la ficha y actualizar sus datos (reingreso).","NuevaVenta.html",save="estudiantes"),btn("Guardar estudiante","Ficha360.html"),btn("Cancelar","Estudiantes.html")),
 '<script src="assets/matricula.js"></script>',
 subtitle="Estudiante, representante y destinatario de la factura se guardan por separado"),"Nuevo estudiante")

# 17 Importar / exportar
page("ImportExport.html","Importar / exportar",shell("Importar / exportar estudiantes","Estudiantes",
 two(card("Importar", upload("Arrastrar archivo CSV o Excel","Columnas: nombres, apellidos, cédula, fecha de nacimiento, email, teléfono, sede")+kv(("Archivo","estudiantes_valle.xlsx"),("Filas","120"),("Válidas",badge("115","ok")),("Duplicados",badge("3","warn")),("Cédula inválida",badge("2","bad")))+table(["Fila","Nombre","Cédula","Problema"],[["17","Juan Pérez","1712345678","Ya existe (Valle)"],["42","Ana Ruiz","1798765432","Ya existe (Quito)"],["88","Pedro Mora","17-ABC","Cédula inválida"]])+row(btn("Descargar plantilla"),btn("Importar",None,True))),
     card("Exportar", filters(sel("Estado",["Todos","Activo","En transición","Inactivo"],w="150px"),sel("Programa",["Todos","Adults","Teens","Kids"],w="130px"),sel("Columnas",["Básicas (nombre, cédula, sede, nivel)","Completas","Contacto"],w="260px"))+kv(("Registros a exportar",sv(812,420,230,162)),("Incluye menores","sí (marcado sensible)"))+note("La exportación queda registrada en el audit log con tu usuario, filtros y cantidad de registros.","warn")+row(btn("Exportar CSV",None,True)))),
 subtitle="Carga masiva con validación y exportación auditada"),"Importar / exportar")

# 18 Nuevo curso
page("NuevoCurso.html","Nuevo curso",shell("Nuevo curso","Cursos",
 form(title="Datos del curso", fields=["Código (automático: 0001-2026-0773)",("Programa","English for Adults",'select',PROGRAMAS,True,"1º programa"),("Modalidad","Virtual",'select',MODALIDADES,True,"2º modalidad"),("Tipo de clase","Grupal",'select',TIPOS_CLASE,True,"3º tipo · define horas por sesión y precio"),("Nivel","B1 · módulos 7–8",'select',NIVEL_OPC,True),"Sede",("Multisucursal","No",'select',["No","Sí · admite estudiantes de varias sedes"]),("Tarifa especial del profesor","No · tabla vigente",'select',["No · tabla vigente","Sí · tarifa especial para este curso (va a aprobación)"]),("Aula o enlace virtual","Q-1 · Quito · 15 pers.",'select',AULAS,True,"Solo aulas de la sede elegida · capacidad SETEC"),("Horario","Regular noche · Lu-Ma-Mi-Ju 19:00–21:00 · 2 h",'select',PLANTILLAS,True,"Plantilla, o 'Personalizado' para elegir días y horas"),"Fecha inicio","Fecha fin (calculada: horas ÷ horas por sesión · salta feriados de Ecuador)",("Total de horas","36",'number',None,True,"One to one: paquete de 20 o 40 h"),("Equipo de Microsoft Teams","Se crea automáticamente · CSL-2026-0773",'text',None,False,"Solo cursos virtuales"),("Código en el LMS (Cambridge One / Moodle)","CSL-B1-0773",'text',None,False,"El código del curso en la plataforma de aprendizaje; hoy se crea y se copia a mano. Sincronizarlo solo es posible si el LMS expone su API"),("Cupo máximo","15",'number',None,True,"≤ capacidad del aula"),("Estudiantes con este módulo ya pagado","3 · se matriculan al crear el curso","select",["3 · se matriculan al crear el curso","Ninguno · solo crear el curso"],False,"Los que pagaron este módulo por adelantado y esperan el curso (bolsa de módulos)"),("Libro / material del nivel","Empower B1+ Combo B",'text',None,False,"Se descuenta del stock al matricular"),("Precio del nivel","$500 virtual · $550 presencial",'text',None,False,"Desde catálogo")]),
 card("Calendario del curso", calendario_curso(), extra=badge("Feriados de Ecuador cargados","ok")),
 card("Horario personalizado", horario_builder(), extra='<small class="card-hint">Se muestra al elegir "Personalizado" en Horario</small>'),
 card("Profesor", filters(search("Buscar profesor","Nombre, especialidad o sede",w="300px"),sel("Contrato",["Todos","Activo","Vencido"],w="130px"),sel("Disponible en el horario",["Todos","Sí","No"],w="170px"),actions=kv(("Seleccionado",'<b>P. Gómez</b> · contrato activo · 14 de 20 h')))
   +table(["Profesor","Contrato","Carga","Disponible en el horario","Especialidad","Acción"],[
    [c2("P. Gómez","Quito y Valle · CELTA"),"Activo","14 / 20 h","Sí","Adults · B1–C1",badge("Seleccionado","navy")],
    [c2("L. Vega","Quito · TKT"),"Activo","18 / 20 h","Sí","Adults · Teens",btn("Seleccionar")],
    [c2("M. Castro","Ambato · Kids specialist"),"Activo","8 / 20 h","No · dicta Kids 1 a esa hora","Kids · Eaglets",btn("Seleccionar")],
    [c2("D. Paredes","Valle · nueva · tarifa en aprobación"),"Activo","0 / 20 h","Sí","Teens · Adults",btn("Seleccionar")],
    [c2("S. Jiménez","Quito · Business"),"Activo","12 / 20 h","Sí","Business · Exam Preparation",btn("Seleccionar")],
    [c2("R. Salas","Quito"),"Vencido","—","—","Adults",btn("Seleccionar",None,False,"El contrato de este profesor está vencido: la asignación quedará pendiente de aprobación de Coordinación y el curso se creará sin profesor hasta entonces.")]],wide=0)),
 foot(btn("Crear curso","DetalleCurso.html",True,save="cursos"),btn("Cancelar","Cursos.html")),
 subtitle="Al crear el curso se descuenta el stock de libros por cupo (inventario)"),"Nuevo curso")

# 19 Sesiones
cal="".join(f'<div><b>{d}</b><br>{c}</div>' for d,c in [("Lun 5","B1 Virtual 18:00<br>Kids 2 15:00"),("Mar 6","Teens A2 16:00"),("Mié 7","B1 Virtual 18:00<br>Kids 2 15:00"),("Jue 8","Teens A2 16:00"),("Vie 9","B1 Virtual 18:00"),("Sáb 10","Intensivo A1 09:00"),("Dom 11","")])
page("Sesiones.html","Sesiones",shell("Registro de sesiones","Sesiones",
 filters(sel("Período",["Todo el período"]+PERIODOS,w="160px",col="@Fecha"),sel("Profesor",["Todos","P. Gómez","L. Vega","M. Castro","C. Valverde"],w="160px"),sel("Origen",["Todos","Automática (Moodle)","Geolocalización","Manual"],w="170px"),sel("Estado",["Todas","Confirmada","Pendiente","No dictada"],w="140px"),actions=kv(("Sesiones",agg("count","sesiones")),("Confirmadas",agg("count:Estado=Confirmada","sesiones")),("Pendientes",agg("count:Estado=Pendiente","sesiones")),("No dictadas",agg("count:Estado=No dictada","sesiones")),("Horas",agg("sum:Horas","sesiones","int")))+btn("Registrar sesión manual",None,True)),
 table(["Fecha","Curso","Sede","Profesor","Horas","Origen","Marcación","Estado"],[
  ["Lu 5 oct · 18:00","B1 Virtual","Quito","P. Gómez","2","Automática (Moodle)","Moodle · entró 17:58",badge("Pendiente","warn")],
  ["Lu 5 oct · 15:00","Kids 2 Tarde","Valle","L. Vega","2","Geolocalización","En la sede · 14 m · 14:57",badge("Confirmada","ok")],
  ["Ma 6 oct · 16:00","Teens A2","Ambato","M. Castro","2","Geolocalización","En la sede · 9 m · 15:55",badge("Confirmada","ok")],
  ["Mi 7 oct · 18:00","B1 Virtual","Quito","P. Gómez","2","Automática (Moodle)","Moodle · entró 18:01",badge("Confirmada","ok")],
  ["Mi 7 oct · 15:00","Kids 2 Tarde","Valle","L. Vega","2","Geolocalización","Sin marcar",badge("No dictada","bad")],
  ["Ju 8 oct · 16:00","Teens A2","Ambato","M. Castro","2","Geolocalización","Fuera del radio · 4,2 km",badge("Pendiente","warn")],
  ["Vi 9 oct · 18:00","B1 Virtual","Quito","P. Gómez","2","Automática (Moodle)","Moodle · entró 18:00",badge("Pendiente","warn")],
  ["Sa 10 oct · 09:00","Intensivo A1","Quito","L. Vega","4","Geolocalización","En la sede · 22 m · 08:54",badge("Confirmada","ok")],
  ["Ju 22 oct · 19:00","B1 Virtual","Quito","P. Gómez","2","Automática (Moodle)","Moodle · entró 18:59",badge("Confirmada","ok")],
  ["Vi 23 oct · 15:00","Teens A2","Ambato","C. Valverde","2","Automática (Moodle)","Moodle · entró 15:02",badge("Pendiente","warn")],
  ["Vi 23 oct · 18:00","Adults A2","Valle","P. Gómez","2","Geolocalización","En la sede · 12 m · 18:12 · 12 min tarde",badge("Pendiente","warn")],
  ["Vi 23 oct · 10:00","Taller de conversación","Quito","L. Vega","2","Manual","Registrada por Coordinación",badge("Confirmada","ok")]],sede=2,hide=(2,),tid="sesiones"),
 card("Marcaciones por validar",table(["Sesión","Profesor","Qué pasó","Acción"],[
   [c2("Teens A2 · Ambato","Ju 8 oct · 16:00"),"M. Castro",c2("Marcó a 4,2 km de la sede","motivo: clase en la empresa del convenio"),row(btn("Validar marcación",None,True),btn("Rechazar marcación",kind="ghost"),gap=8)],
   [c2("Adults A2 · Valle","Vi 23 oct · 18:00"),"P. Gómez",c2("Inició 12 minutos tarde","dentro de la sede · se descuenta según la política"),row(btn("Validar marcación",None,True),btn("Rechazar marcación",kind="ghost"),gap=8)]],wide=0)
   +kv(("Regla","una clase presencial solo se marca dentro del radio de la sede; lo que queda fuera lo decide Coordinación"),("Ver",'<a href="MarcarClase.html">cómo marca el profesor</a>'),("Estado",badge("Propuesta · fuera del alcance del contrato actual"))),extra=badge("2 por validar","warn")),
 card("Calendario de la semana", f'<div class="cal">{cal}</div>'),
 two(card("Sesión seleccionada", kv(("Curso","B1 Virtual · Quito"),("Fecha","Lun 5 oct · 18:00–20:00"),("Profesor","P. Gómez"),("Horas","2"),("Origen","Automática (Moodle)"),("Asistencia","12/15"),("Estado",badge("Pendiente","warn")))+row(btn("Confirmar sesión",None,True),btn("Marcar no dictada"))),
     card("Alertas", li(["Sesión fuera del horario programado","Profesor con contrato vencido","Curso sin sesiones registradas esta semana"]))),
 subtitle="Las sesiones confirmadas alimentan progreso y payment sheet"),"Registro de sesiones")


# ---- Marcar clase con geolocalización (propuesta, sesión con Contabilidad 24 nov) ----
_MADM="ADM,GER,SUC,COO"
_MARC=[
  [c2("P. Gómez","Valle de los Chillos"),c2("Kids 2 Tarde","15:00–17:00 · aula V-1"),"Valle","14:57","17:01","En la sede · 14 m",badge("Terminada","ok")],
  [c2("P. Gómez","Valle de los Chillos"),c2("Adults A2","18:00–20:00 · aula V-2"),"Valle","18:12","—","En la sede · 12 m · 12 min tarde",badge("Por validar","warn")],
  [c2("L. Vega","Quito"),c2("Adults B1 Intensivo","16:00–18:00 · aula Q-3"),"Quito","15:58","—","En la sede · 9 m",badge("En curso","navy")],
  [c2("R. Salazar","Quito"),c2("Kids 3","15:00–17:00 · aula Q-1"),"Quito","—","—","Sin señal · pidió validación",badge("Por validar","warn")],
  [c2("A. Ortiz","Quito"),c2("Teens B1","17:00–19:00 · aula Q-2"),"Quito","—","—","No ha marcado · 40 min de atraso",badge("Sin marcar","bad")],
  [c2("M. Castro","Ambato"),c2("Teens A2","16:00–18:00 · empresa del convenio"),"Ambato","16:03","—","Fuera del radio · 4,2 km",badge("Por validar","warn")],
  [c2("D. Paredes","Ambato"),c2("Adults A1","14:00–16:00 · aula A-1"),"Ambato","13:55","16:00","En la sede · 21 m",badge("Terminada","ok")],
  [c2("S. Mora","Valle de los Chillos"),c2("Business B2","19:00–21:00 · aula V-3"),"Valle","—","—","Empieza a las 19:00",badge("Programada","neutral")]]
_geo=('<div data-geo data-radio="50"><div class="geo-top">'
  +'<div class="field"><label for="geo-sim">Demo · dónde está el profesor</label><select id="geo-sim" class="ctl" data-geo-sim><option value="12">En el aula · a 12 m de la sede</option><option value="38">En el parqueadero · a 38 m</option><option value="180">A dos cuadras · a 180 m</option><option value="4200">En su casa · a 4,2 km</option></select></div>'
  +'<button type="button" class="btn" data-geo-verificar>Verificar mi ubicación</button></div>'
  +'<p class="field-hint geo-hint">En producción la distancia sale del GPS del celular</p>'
  +'<p class="geo-dist" data-geo-dist hidden></p><p class="cc-res" data-geo-out aria-live="polite"></p>'
  +'<div class="geo-acc"><button type="button" class="btn btn-primary" data-geo-iniciar aria-disabled="true">Iniciar clase</button>'
  +'<button type="button" class="btn btn-primary" data-geo-terminar aria-disabled="true" hidden>Terminar clase</button>'
  +'<span data-geo-ayuda hidden>'+btn("Pedir validación al coordinador",kind="ghost")+'</span></div></div>')
page("MarcarClase.html","Marcar clase",shell("Marcar clase","Marcar clase",
 only("PRO","".join([hero([("Profesor","P. Gómez"),("Clase","Adults A2 · presencial"),("Sede","Valle de los Chillos · aula V-2"),("Horario","Vie 23 oct · 18:00–20:00"),("Radio permitido","50 m alrededor de la sede"),("Ventana para iniciar","de 17:50 a 18:10")],
   tag='<span class="badge badge-neutral" data-geo-estado>Sin iniciar</span>'+badge("Propuesta · fuera del alcance del contrato actual")),
 two(card("Marcar la clase",_geo,extra=badge("Solo dentro de la sede","navy")),
     card("Registro de hoy",'<ol class="proc" data-geo-log><li class="is-done"><span class="p-t">Kids 2 Tarde terminada</span><span class="p-d">17:01 · 2 horas · a 14 m de la sede</span></li><li class="is-done"><span class="p-t">Kids 2 Tarde iniciada</span><span class="p-d">14:57 · a 14 m de la sede</span></li></ol>'),ratio="3fr 2fr"),
 card("Mis clases de hoy",table(["Hora","Curso","Modalidad","Cómo se marca","Estado"],[
   ["15:00–17:00",c2("Kids 2 Tarde","Valle · aula V-1"),"Presencial","Ubicación en la sede",badge("Terminada · 2 h","ok")],
   ["18:00–20:00",c2("Adults A2","Valle · aula V-2"),"Presencial","Ubicación en la sede",'<span data-geo-fila>'+badge("Sin iniciar","neutral")+'</span>'],
   ["20:00–21:00",c2("B1 Virtual","Quito · Moodle"),"Virtual","Sola, al entrar a la clase en Moodle",badge("Programada","neutral")]],wide=1)
   +kv(("Presenciales","se marcan aquí, desde el celular, estando en la sede"),("Virtuales","no se marcan: Moodle registra la entrada y la salida")))])),
 only(_MADM,kpis([("Clases presenciales hoy",agg("count","marc"),"en las sedes"),("En curso",agg("count:Estado=En curso","marc"),"marcadas dentro de la sede",{"fset":"Estado=En curso"}),("Terminadas",agg("count:Estado=Terminada","marc"),"con horas registradas",{"fset":"Estado=Terminada"}),("Por validar",agg("count:Estado=Por validar","marc"),"las decide Coordinación",{"fset":"Estado=Por validar"}),("Sin marcar",agg("count:Estado=Sin marcar","marc"),"ya pasó la hora de inicio",{"fset":"Estado=Sin marcar"})])
  +tabs(["Profesores hoy","Por validar","Alertas","Reglas de la sede","Cómo funciona"],"Profesores hoy",panels={
   "Alertas":table(["Profesor","Alerta","Desde","Acción"],[
     [c2("M. Castro","Ambato · Teens A2"),c2("Contrato del curso sin aceptar","el curso ya empezó: sus sesiones quedan retenidas"),"hace 6 días",btn("Enviar aviso al profesor")],
     [c2("A. Ortiz","Quito · Teens B1"),c2("3 clases sin marcar esta semana","ni inicio ni fin registrados"),"hace 3 días",btn("Enviar aviso al profesor")],
     [c2("R. Salazar","Quito · Kids 3"),c2("5 días sin tomar asistencia de los estudiantes","la clase se marcó, la lista no"),"hace 5 días",btn("Enviar aviso al profesor")]],wide=1)
     +kv(("Quién las recibe","el coordinador de la sede, en Notificaciones y por correo"),("Una sola lista","al marcar la clase el profesor toma la asistencia de los estudiantes en el mismo paso"),("Ventana","la marcación se activa 10 minutos antes y se cierra 10 minutos después de la hora")),
   "Profesores hoy":filters(search("Buscar","Profesor o curso…"),sel("Estado",["Todos","En curso","Terminada","Por validar","Sin marcar","Programada"]),actions=btn("Exportar"))
     +table(["Profesor","Clase","Sede","Inicio","Fin","Ubicación","Estado"],_MARC,sede=2,hide=(2,),tid="marc"),
   "Por validar":table(["Sesión","Profesor","Qué pasó","Acción"],[
     [c2("Teens A2 · Ambato","Vi 23 oct · 16:00"),"M. Castro",c2("Marcó a 4,2 km de la sede","motivo: clase en la empresa del convenio"),row(btn("Validar marcación",None,True),btn("Rechazar marcación",kind="ghost"),gap=8)],
     [c2("Adults A2 · Valle","Vi 23 oct · 18:00"),"P. Gómez",c2("Inició 12 minutos tarde","dentro de la sede · se descuenta según la política"),row(btn("Validar marcación",None,True),btn("Rechazar marcación",kind="ghost"),gap=8)],
     [c2("Kids 3 · Quito","Vi 23 oct · 15:00"),"R. Salazar",c2("Pidió validación: sin señal","no pudo verificar la ubicación al iniciar"),row(btn("Validar marcación",None,True),btn("Rechazar marcación",kind="ghost"),gap=8)]],wide=0),
   "Reglas de la sede":only("ADM,GER,SUC,COO",form([("Sede","Valle de los Chillos","select",["Quito","Valle de los Chillos","Ambato","Cuenca"],True),("Radio permitido","50 m","select",["30 m","50 m","100 m","150 m"],True,"Distancia máxima a la ubicación de la sede"),("Ventana para iniciar","10 min antes y 10 min después","select",["5 min antes y 5 min después","10 min antes y 10 min después","15 min antes y 15 min después"],True),("Ventana para terminar","últimos 10 minutos","select",["últimos 5 minutos","últimos 10 minutos","últimos 15 minutos"],True)],cols=2)+row(btn("Guardar radio de la sede",None,True)))
       +kv(("Ubicación de la sede","la que está registrada en Configuración → Sedes, con Google Maps"),("Privacidad","la ubicación se pide solo al iniciar y al terminar; no hay seguimiento durante la clase ni fuera del horario, y el profesor da su consentimiento (LOPDP)"),
           ("Sin señal o sin celular","el profesor pide validación y Coordinación decide"),("Clases fuera de la sede","empresas y convenios: se registra la ubicación del cliente como punto permitido"),("Fuera de alcance","requiere que el profesor use la plataforma desde el celular y permita la ubicación")),
   "Cómo funciona":flow([("El profesor abre su clase del día","desde el celular, con su usuario"),("La plataforma pide la ubicación del celular","solo en ese momento"),("Compara con la ubicación de la sede","si está dentro del radio, deja iniciar la clase"),("Al terminar, vuelve a verificar","y calcula las horas dictadas y los minutos de atraso"),("Coordinación confirma","las sesiones confirmadas suman a la payment sheet; Contabilidad ya no revisa una por una")],horizontal=False)},counts={"Por validar":3})),
 '<script src="assets/asistencia.js"></script>',
 subtitle="Las clases presenciales se marcan desde el celular y solo cuentan dentro de la sede"),"Marcar clase")

# 20 Ficha profesor
prof_aside=f'''<aside class="profile"><div class="profile-cover"></div><div class="profile-body">{avatar("PG")}<div class="chips" style="justify-content:center;gap:8px"><span class="badge badge-navy">PRO-0042</span>{badge("Activo","ok")}</div><h2>Pablo Gómez</h2><span class="kpi-sub">Profesor por horas · desde feb 2024 · Quito y Valle</span>
    <div class="actions"><button type="button" class="btn" style="flex:0 0 46px" aria-label="Llamar" data-action="Se abre el marcador con el teléfono del profesor.">{ico("phone")}</button><button type="button" class="btn" style="flex:0 0 46px" aria-label="Email" data-action="Se abre un correo al profesor.">{ico("mail")}</button><button type="button" class="btn" style="background:var(--tint-navy);border-color:var(--tint-navy)" data-action="Se abre WhatsApp con el profesor (enlace de clase, recordatorio de sesión por confirmar).">{ico("chat")}&nbsp;WhatsApp</button></div>
    <div class="section"><h3>Contacto</h3><div class="clist"><div><span class="cico">{ico("mail","")}</span><span><b>Email</b>p.gomez@ejemplo.com</span></div><div><span class="cico">{ico("phone","")}</span><span><b>Teléfono</b>099 000 0020</span></div><div><span class="cico">{ico("id","")}</span><span><b>Cédula</b>1709876543</span></div><div><span class="cico">{ico("pin","")}</span><span><b>Dirección</b>Quito · Cumbayá</span></div></div></div>
    <div class="section"><h3>Educación y certificaciones</h3><div class="awards"><div><i></i>Lic. en Lingüística Aplicada · PUCE · 2019</div><div><i></i>CELTA · Cambridge · 2021</div><div><i></i>C2 Proficiency · 2020</div><div><i></i>Teaching Young Learners · 2023</div></div></div>
    {only("ADM,GER,SUC,COO", '<div class="section"><h3>Tarifa y pago</h3><div class="clist"><div><span class="cico">'+ico("coin","")+'</span><span><b>Tarifa por hora</b>$7.00 · dentro de la tabla ($6.50–$7.50)</span></div><div><span class="cico">'+ico("doc","")+'</span><span><b>Contrato</b>Por horas · vigente hasta 31 dic 2026 · máx. 20 h/sem</span></div><div><span class="cico">'+ico("lock","")+'</span><span><b>Pago</b>Transferencia · Banco Pichincha · ahorros ····4821 · quincenal</span></div><div><span class="cico">'+ico("cal","")+'</span><span><b>Factura del profesor</b>Emite factura · RUC 1709876543001</span></div></div></div>')}
    <div class="actions">{only("ADM,GER,SUC,COO",btn("Asignar a curso",None,True,"Se elige un curso sin profesor compatible con su disponibilidad; si el contrato no está vigente la asignación va a aprobación."),True)}{only("ADM,GER,SUC,COO",'<a href="AltaProfesor.html" class="btn">'+ico("edit")+'&nbsp;Editar</a>',True)}</div></div></aside>'''
perf_panel=two(card("Desempeño · últimos 6 meses", '<div class="gauges">'+gauge(88,"Asistencia de sus cursos",CH[2])+gauge(94,"Pass rate",CH[3])+gauge(97,"Sesiones registradas a tiempo",CH[0])+'</div>'+linechart(["May","Jun","Jul","Ago","Sep","Oct"],{"Asistencia":[84,86,85,88,89,88],"Pass rate":[90,92,93,95,94,94]},h=150)),
   card("Comparado con la sede", hbars([("Asistencia · P. Gómez",88),("Asistencia · promedio Quito",84),("Pass rate · P. Gómez",94),("Pass rate · promedio Quito",89),("Retención al siguiente nivel · P. Gómez",78),("Retención · promedio Quito",71)],unit="")+kv(("Cursos dictados","23 desde feb 2024"),("Estudiantes formados","286"),("Horas acumuladas","1,340 h"))))+card("Reconocimientos y observaciones", table(["Fecha","Tipo","Detalle","Registró"],[["sep 2026",badge("Reconocimiento","ok"),"Mejor asistencia de la sede en el trimestre","Coord. Académica"],["jul 2026",badge("Observación","warn"),"2 sesiones registradas fuera de horario; confirmadas luego","Coord. Académica"],["mar 2026",badge("Reconocimiento","ok"),"100% de pass en Adults A2 (0001-2026-0512)","Coord. Académica"]])+only("ADM,GER,SUC,COO",row(btn("Agregar observación",None,False,"Se agrega una observación o reconocimiento al historial del profesor; queda en el audit log."))))
page("FichaProfesor.html","Ficha profesor",shell("P. Gómez","Profesores",
 f'<div class="grid" style="grid-template-columns:320px 1fr">{prof_aside}<div style="display:flex;flex-direction:column;gap:20px;min-width:0">'
 +'<div class="grid" style="grid-template-columns:1.2fr 1fr 1fr 1fr">'+kpi("Dictando ahora","B1 Virtual · Zoom 2","19:00–21:00 · 12 estudiantes conectados")+'<div class="card" style="align-items:center">'+gauge(60,"Carga · 12 de 20 h")+'</div><div class="card" style="align-items:center">'+gauge(88,"Asistencia de sus cursos",CH[2])+'</div><div class="card" style="align-items:center">'+gauge(94,"Pass últimos 3 módulos",CH[3])+'</div></div>'
 +tabs(["Agenda y carga","Desempeño","Datos y educación","Contrato, tarifa y pago","Cursos","Sesiones","Historial de pagos"],"Agenda y carga",roles={"Contrato, tarifa y pago":"ADM,GER,DIR,SUC,COO","Historial de pagos":"ADM,GER,SUC,COO"},panels={
  "Agenda y carga": two(card("Clases de hoy · lunes 19 oct", table(["Hora","Curso","Estado"],[[c2("14:00","16:00"),c2("Adults A2","0001-2026-0620 · C-5 · 9/12 estudiantes"),badge("Confirmada","ok")],[c2("19:00","21:00"),c2("Adults B1 Virtual","0001-2026-0767 · Zoom 2 · 12/15 estudiantes"),badge("En curso ahora","warn")]],wide=1)),
     card("Carga semanal (horas)", vbars([("Lu",[4]),("Ma",[2]),("Mi",[4]),("Ju",[2]),("Vi",[0]),("Sa",[0])],["Horas dictadas"],h=120)+kv(("Total","12 h"),("Máximo contrato","20 h"),("Disponible","Lu-Ma-Mi-Ju 17:00–19:00 · Vi · Sa"))))
     +card("Cursos que dicta ahora", table(["Código","Curso","Sede","Horario","Estudiantes","Asistencia","Avance","Termina","Acción"],[["0001-2026-0767",c2('<a href="DetalleCurso.html">English for Adults B1 Virtual</a>',"0001-2026-0767 · Quito · Zoom 2"),"Quito",c2("Lu-Ma-Mi-Ju","19:00–21:00"),"12/15","90%",progress(60),"20 nov",V],["0001-2026-0620",c2('<a href="DetalleCurso.html">English for Adults A2</a>',"0001-2026-0620 · Valle · C-5"),"Valle",c2("Lu-Mi","14:00–16:00"),"9/12","85%",progress(59),"5 dic",V],["0001-2026-0772",c2('<a href="DetalleCurso.html">English for Teens B1 Virtual</a>',"0001-2026-0772 · propuesto · Valle · Teams 1"),"Valle",c2("Lu-Ma-Mi-Ju","17:00–19:00"),"6/12","—",progress(0),"inicia 20 oct",V]],sede=2,hide=(0,2),wide=1)),
  "Desempeño": perf_panel,
  "Datos y educación": two(form(title="Datos personales", fields=[("Nombres y apellidos","Pablo Gómez"),("Cédula / ID","1709876543"),"Fecha de nacimiento",("Email","p.gomez@ejemplo.com",'email'),("Teléfono","099 000 0020",'tel'),"Sede(s)",("Dirección","Quito · Cumbayá"),"Foto (archivo)"]),
     card("Educación y certificaciones", table(["Título / certificación","Institución","Año","Documento"],[["Lic. en Lingüística Aplicada","PUCE","2019",btn("Ver PDF")],["CELTA","Cambridge Assessment","2021",btn("Ver PDF")],["C2 Proficiency","Cambridge Assessment","2020",btn("Ver PDF")],["Teaching Young Learners","Cambridge Assessment","2023",btn("Ver PDF")]])+only("ADM,GER,SUC,COO",row(btn("Agregar título o certificación",None,False,"Se agrega el título o certificación con su documento adjunto."))))),
  "Contrato, tarifa y pago": two(card("Contrato y tarifa", kv(("Tipo","Por horas · máx. 20 h/semana"),("Tarifa","$7.00/h · dentro de la tabla"),("Vigencia","1 ene – 31 dic 2026"),("Modalidades","Virtual y presencial"),("Creado por","Coord. Académica · 8 ene 2026"),("Cambio de tarifa","pasa por aprobación de Administración y avisa por correo; nadie la cambia directo en la ficha"),("Contratos por curso",'<a href="ContratosDocente.html">2 aceptados · ver todos</a>'))+table(["Documento","Subido por","Fecha"],[["contrato_pgomez_2026.pdf","Coord. Académica","8 ene 2026"],["cedula_pgomez.pdf","Coord. Académica","8 ene 2026"]])+table(["Vigencia","Tipo","Tarifa","Observación"],[["2026","Por horas","$7.00/h","Dentro de tabla"],["2025","Por horas","$6.50/h","Dentro de tabla"],["2024","Por horas","$6.00/h","Dentro de tabla"]])),
     card("Datos de pago", kv(("Forma de pago","Transferencia"),("Banco","Banco Pichincha"),("Cuenta","Ahorros ····4821"),("Titular","Pablo Gómez"),("Frecuencia","Quincenal, contra payment sheet aprobada"),("Emite factura","Sí · RUC 1709876543001"))+row(btn("Editar datos de pago",None,False,"Se editan los datos bancarios del profesor; el cambio queda en el audit log y se notifica a Administración.")))),
  "Cursos": table(["Código","Curso","Sede","Nivel","Modalidad","Horario","Estudiantes","Asistencia","Pass","Estado"],[["0001-2026-0767",c2("English for Adults B1 Virtual","0001-2026-0767 · Quito · Lu-Ma-Mi-Ju 19:00–21:00"),"Quito","B1","Virtual","Lu-Ma-Mi-Ju 19:00–21:00","12","90%","—",badge("En curso","navy")],["0001-2026-0620",c2("English for Adults A2","0001-2026-0620 · Valle · Lu-Mi 14:00–16:00"),"Valle","A2","Presencial","Lu-Mi 14:00–16:00","9","85%","—",badge("En curso","navy")],["0001-2026-0512",c2("English for Adults A2","0001-2026-0512 · Quito · Lu-Mi 18:00–20:00"),"Quito","A2","Presencial","Lu-Mi 18:00–20:00","11","92%","100%",badge("Cerrado")],["0001-2025-0430",c2("English for Adults A1","0001-2025-0430 · Quito · Sa 09:00–13:00"),"Quito","A1","Presencial","Sa 09:00–13:00","14","88%","93%",badge("Cerrado")],["0001-2025-0210",c2("English for Adults B1","0001-2025-0210 · Quito · Lu-Mi 18:00–20:00"),"Quito","B1","Presencial","Lu-Mi 18:00–20:00","13","86%","92%",badge("Cerrado")]],sede=2,hide=(0,2,5),wide=1),
  "Sesiones": table(["Fecha","Curso","Duración","Origen","Estado"],[["05 oct","Adults B1 Virtual","2 h","Automática (Moodle)",badge("Confirmada","ok")],["05 oct","Adults A2","2 h","Manual",badge("Confirmada","ok")],["01 oct","Adults B1 Virtual","2 h","Automática (Moodle)",badge("Pendiente","warn")]])+row(btn("Registrar sesión","Sesiones.html",True)),
  "Historial de pagos": table(["Mes","Horas","Tarifa","Monto","Estado","Acción"],[["Oct 2026","48","$7.00","$336",badge("Borrador"),btn("Ver","PaymentSheet.html")],["Sep 2026","44","$7.00","$308",badge("Pagado","ok"),btn("Ver","PaymentSheet.html")],["Ago 2026","40","$7.00","$280",badge("Pagado","ok"),btn("Ver","PaymentSheet.html")]]),
 })+'</div></div>',
 subtitle="Perfil completo: contacto, educación, tarifa y pago, desempeño, cursos y pagos"),"Ficha del profesor")

# 21 Alta profesor
page("AltaProfesor.html","Alta de profesor",shell("Alta de profesor","Profesores",
 form(title="Datos personales", fields=[("Nombres y apellidos","Daniela Paredes",'text',None,True),("Cédula / ID","1712345679",'text',None,True),"Fecha de nacimiento",("Email","d.paredes@ejemplo.com",'email'),("Teléfono","099 000 0030",'tel'),"Sede(s)","Dirección","Foto (archivo)"]),
 form(title="Educación y certificaciones", fields=[("Título principal","Lic. en Educación · Universidad Central · 2022"),("Certificaciones","TKT · 2023; B2 First"),"Título / certificado (archivo)","Hoja de vida (archivo)"]),
 form(title="Contrato, tarifa y pago", fields=["Tipo de contrato (por horas / nómina)",("Tarifa por hora","9.00",'number',None,True,"Pay scale aprobado: $6.50–$7.50 según sede, título y MOCK; una tarifa distinta pasa a aprobación de Dirección"),("Pay scale aprobado (archivo)","",'file'),("RUC","1712345679001",'text',None,True,"Sin RUC no se emite factura de servicios profesionales"),("Antecedentes penales (archivo)","",'file'),("Resultado del MOCK","C1",'select',["B2","C1","C2"],True),"Vigencia del contrato","Horas máximas por semana","Modalidades (virtual / presencial / ambas)","Contrato firmado (archivo)",("Forma de pago","Transferencia",'select',["Transferencia","Efectivo"]),("Banco y cuenta","Banco Pichincha · ahorros ····"),("Emite factura (sí / no)","Sí",'select',["Sí","No"]),"RUC (si emite factura)"]),
 card("Qué pasa al guardar", flow(["Coordinación Académica guarda","Profesor activo de inmediato","Puede recibir cursos","Aparece en payment sheet","Empieza la hoja de ruta de inducción"])+kv(("Quién puede crear profesores","Coordinación Académica, Administración de sucursal y Administrador General, sin pedir otra autorización"),("Por qué no hace falta","el candidato ya pasó por el proceso de contratación: pay scale aprobado por Coord. Administrativa y contratación aprobada por Dirección Administrativa"),("Lo único que vuelve a aprobación","una tarifa por hora distinta al pay scale aprobado → Dirección"),("Desde un candidato",'<a href="DetalleCandidato.html">María José Vinueza · aprobada · lista para crear perfil</a>: los datos, documentos y pay scale se precargan'),("Siempre queda","en el audit log con quién lo creó, el contrato y los documentos habilitantes adjuntos"))),
 foot(btn("Guardar profesor",None,True,save="profesores"),btn("Cancelar","Profesores.html")),
 subtitle="Coordinación lo crea directamente; cada alta queda registrada con contrato adjunto"),"Alta de profesor")


# ===== Contratación de profesores (manual de contratación de servicios profesionales, BPMN, checklists) =====
VC='<a href="DetalleCandidato.html">Ver</a>'
ETAPAS_CONTRATACION=[
 ("Vacante aprobada","Coordinación Académica detecta la necesidad y Dirección General Académica aprueba abrir el proceso","Coord. Académica · DGA","done"),
 ("Anuncio y recepción de CV","Publicación en LinkedIn y web; los CV llegan a la carpeta compartida de la sede","Asistente de Gerencia","done"),
 ("Revisión de CV y entrevista telefónica","Filtro de perfil (título, experiencia, nivel de inglés) y primera llamada","Coord. Académica","done"),
 ("Referencias","Formato de referencias de empleo: 2 laborales + 1 personal, con cargo, período y motivo de salida","Coord. Académica","done"),
 ("Entrevista de contratación","Informe FT-SGC-002: trayectoria, intereses, conocimiento docente, manejo de clase, enseñanza virtual, desarrollo profesional y expectativas","Coord. Académica","done"),
 ("Clase demostrativa","Rúbrica D-SGC-002: planificación, ambiente, recursos, lenguaje, manejo de clase y evaluación (1 a 5 por aspecto)","Coord. Académica","now"),
 ("MOCK C1","Resultado mínimo B2 para dictar; C1 para niveles altos","Coord. Académica",""),
 ("Entrevista formal","Entrevista con Dirección General Académica y decisión de continuar","DGA",""),
 ("Pay scale","Escala salarial según sede, título y resultado del MOCK; aprobada por Coordinación Administrativa","Coord. Administrativa",""),
 ("Aprobación de contratación","Validación de documentos habilitantes y visto bueno final","Dirección Administrativa",""),
 ("Alta del profesor","Se crea el perfil con contrato, tarifa aprobada y documentos; correo de bienvenida e inducción","Coord. Académica · Asistencia Académica",""),
 ("Hoja de ruta e inducción","Checklist de inducción (plataformas, Moodle New Edge, políticas) y seguimiento del primer curso","Coord. Académica · Coord. Administrativa",""),
]
DOCS_HABILITANTES=[("Hoja de vida",True),("Cédula o pasaporte",True),("Título universitario o certificación docente",True),("Certificado de antecedentes penales",True),("Resultado del MOCK (≥ B2)",True),("Rúbrica de clase demostrativa",True),("Pay scale firmado",True),("RUC activo (servicios profesionales)",True),("Certificaciones internacionales (TKT, CELTA, etc.)",False),("Contrato civil de servicios firmado",True)]
candidatos_tbl=table(["Candidato","Sede","Vacante","Etapa","Último paso","Responsable","Hace","Acción"],[
 [c2('<a href="DetalleCandidato.html" data-row>Daniela Paredes</a>',"Lic. en Educación · TKT · C1"),"Valle","Teens B1 Virtual · Lu-Ju 17:00","Clase demostrativa",badge("Demo agendada · 24 oct 16:00","navy"),"Coord. Académica Valle","2 días",VC],
 [c2("Jorge Andrade","Lic. en Lingüística · CELTA"),"Quito","Adults A1 Sábados","Pay scale",badge("Esperando aprobación de Coord. Administrativa","warn"),"Coord. Administrativa","3 días",VC],
 [c2("Paula Cevallos","Ing. Comercial · B2 First"),"Ambato","Business English · Ma-Ju 07:00","Referencias",badge("1 de 3 referencias recibidas","warn"),"Coord. Académica Ambato","5 días",VC],
 [c2("Esteban Ruiz","Lic. en Idiomas · TKT"),"Quito","Kids 2 Mañana","MOCK C1",badge("Resultado B1 · no cumple el mínimo","bad"),"Coord. Académica Quito","1 día",VC],
 [c2("Carolina Mera","MSc. en Enseñanza de Inglés · CELTA"),"Valle","Exam Preparation · Sa 09:00","Aprobación de contratación",badge("Documentos completos · falta visto bueno","warn"),"Dirección Administrativa","hoy",VC],
 [c2("Andrés Calle","Lic. en Educación"),"Ambato","Kids 1 Tarde","Revisión de CV",badge("Entrevista telefónica pendiente","neutral"),"Coord. Académica Ambato","6 días",VC],
 [c2("María José Vinueza","Lic. en Lingüística · CELTA · C1"),"Quito","Adults B2 Intensivo","Alta del profesor",badge("Aprobada · lista para crear perfil","ok"),"Coord. Académica Quito","hoy",VC],
 [c2("Luis Guamán","Tecnólogo · B2"),"Valle","Teens A2","Descartado",badge("No continúa · referencias","neutral"),"—","12 días",VC]],sede=1,hide=(1,),wide=0)
_OK=badge("Hecho","ok"); _PE=badge("Pendiente","warn")
hoja_ruta=table(["Tarea","Área","Estado"],[
 ["Programa académico e inducción general","Coordinación Académica",_OK],
 ["Correo de inicio para la apertura de cursos","Coordinación Académica",_OK],
 ["Creación y manejo de los grupos de WhatsApp","Coordinación Académica",_PE],
 ["Presentación del primer día","Coordinación Académica",_PE],
 ["Material y plataformas","Coordinación Académica",_PE],
 ["Follow up y End of level report","Coordinación Académica",_PE],
 ["Portafolio","Coordinación Académica",_PE],
 ["Contrato de servicios profesionales y anexo de responsabilidades New Edge","Coordinación Académica",_OK],
 ["Cumplimiento del horario del proyecto académico","Coordinación Académica",_PE],
 ["Project registration form","Asistencia Académica",_OK],
 ["Hojas de pago, forma de facturación y fechas","Asistencia Académica",_PE],
 ["Asignación de locker (opcional)","Asistencia Académica",_PE],
 ["Fotografía de registro","Asistencia Académica",_PE],
 ["Envío del video institucional del primer día","Asistencia Académica",_PE],
 ["Entrega de gafete y obsequio","Asistencia Académica",_PE],
 ["Código de vestimenta sugerido","Asistencia Académica",_PE],
 ["Ficha del profesor creada en la plataforma","Asistencia Académica",_OK],
 ["Verificar la ficha digital","Coordinación Administrativa",_PE],
 ["Entregar los datos de facturación de la empresa","Coordinación Administrativa",_PE],
 ["Revisar el RUC: actividad y porcentaje de retención","Coordinación Administrativa",_PE],
 ["Cuidado de los equipos a su cargo","Coordinación Administrativa",_PE],
 ["Política de protección de datos personales","Coordinación Administrativa",_PE],
 ["Hoja de ruta aceptada por el profesional","Coordinación Administrativa",badge("Al terminar la inducción","neutral")]],wide=0)
fin_contrato=table(["Tarea","Área","Estado"],[
 ["Desvinculación de cursos","Coordinación Académica",_OK],
 ["Baja de la plataforma institucional (automática al quedar sin cursos)","Coordinación Académica",_OK],
 ["Retiro del correo institucional","Coordinación Académica",_PE],
 ["Retiro del acceso a las carpetas compartidas","Coordinación Académica",_PE],
 ["Salida de los grupos de WhatsApp","Coordinación Académica",_PE],
 ["Reporte académico de los cursos asignados, con calificaciones","Coordinación Académica",_PE],
 ["Reportes finales (feedback académico) de los cursos","Coordinación Académica",_PE],
 ["Encuesta final a los estudiantes","Coordinación Académica",_PE],
 ["Validar que terminó el último proyecto asignado","Asistencia Académica",_OK],
 ["Saldo pendiente por facturar","Asistencia Académica",_PE],
 ["Retiro de la llave del locker, el gafete y la vestimenta (si se entregaron)","Asistencia Académica",_PE],
 ["Correo de agradecimiento","Asistencia Académica",_PE],
 ["Pago del saldo pendiente","Coordinación Administrativa y Contabilidad",badge("Bloqueado hasta completar lo anterior","neutral")],
 ["Revisión de la desactivación de accesos","Coordinación Administrativa y Contabilidad",_PE],
 ["Checklist aceptado por el profesional","Coordinación Administrativa y Contabilidad",_PE]],wide=0)
page("ContratacionProfesores.html","Contratación de profesores",shell("Contratación de profesores","Profesores",
 stages('<b>'+sv(8,4,3,1,0)+' candidatos en proceso</b><span class="sync-ok">Manual de contratación de servicios profesionales · 2026</span>',[
   ("Selección",sv(3,1,1,1,0),"CV, llamada, referencias","var(--info)","Selección"),
   ("Evaluación",sv(2,1,1,0,0),"entrevista, demo, MOCK","var(--warn)","Evaluación"),
   ("Aprobaciones",sv(2,1,1,0,0),"pay scale y contratación","var(--warn)","Aprobaciones"),
   ("Alta e inducción",sv(1,1,0,0,0),"perfil creado y hoja de ruta","var(--ok)","Alta")]),
 tabs(["Candidatos","Historial entre sedes","Etapas del proceso","Documentos habilitantes","Hoja de ruta de inducción","Finalización de contrato"],"Candidatos",roles={"Finalización de contrato":"ADM,GER,DIR,SUC"},counts={"Candidatos":8},panels={
  "Candidatos": filters(search("Buscar","Nombre, título o vacante",w="240px"),sel("Etapa",["Todas","Revisión de CV","Referencias","Clase demostrativa","MOCK C1","Pay scale","Aprobación de contratación","Alta del profesor","Descartado"],w="210px"),sel("Vacante",["Todas","Teens B1 Virtual · Lu-Ju 17:00","Adults A1 Sábados","Business English · Ma-Ju 07:00","Kids 2 Mañana","Exam Preparation · Sa 09:00","Kids 1 Tarde","Adults B2 Intensivo","Teens A2"],w="220px"),actions='<span class="result-count" aria-live="polite"></span>'+btn("Nuevo candidato","NuevoCandidato.html",True)+btn("Publicar vacante"))+candidatos_tbl+pager(8),
  "Historial entre sedes": table(["Candidato","Postuló en","Hasta dónde llegó","Por qué no siguió","Fecha"],[
     [c2("Luis Guamán","Tecnólogo · B2"),"Valle · Teens A2","Referencias","Dos referencias laborales desfavorables","2026-10-11"],
     [c2("Esteban Ruiz","Lic. en Idiomas · TKT"),"Quito · Kids 2 Mañana","MOCK C1","Resultado B1: no cumple el mínimo B2","2026-10-22"],
     [c2("Rebeca Ordóñez","Lic. en Educación"),"Ambato · Kids 1 Tarde","Clase demostrativa","No se presentó a la clase demostrativa","2026-08-30"],
     [c2("Hugo Benalcázar","Ing. · C1"),"Quito · Business English","Entrevista formal","Aceptó otra oferta; perfil recomendable","2026-07-14"]],wide=3)
     +kv(("Visible para todas las sedes","si un candidato vuelve a postular en otra sede, el coordinador ve hasta dónde llegó y por qué no siguió"),("Motivo obligatorio","al descartar o al detener el proceso"),("Antes","no quedaba registro: la ficha solo se creaba al contratar")),
  "Etapas del proceso": card("Del anuncio a la primera clase", flow(ETAPAS_CONTRATACION)+kv(("Regla","ningún profesor recibe cursos ni entra a la payment sheet sin pay scale aprobado y documentos habilitantes completos"),("Quién crea el perfil","Coordinación Académica, al llegar a la etapa de alta; la autorización ya ocurrió en las etapas anteriores"),("Formatos","D-SGC-001 banco de preguntas · FT-SGC-002 informe de entrevista · D-SGC-002 rúbrica de clase demostrativa · FM-SGC-003 evaluación de clase demostrativa (mínimo 21 de 30) · SGC-RE referencias de empleo"))),
  "Documentos habilitantes": card("Expediente del profesor", table(["Documento","Obligatorio","Quién lo revisa"],[[d,badge("Sí","navy") if r else badge("Opcional","neutral"),"Coord. Administrativa" if d in ("RUC activo (servicios profesionales)","Pay scale firmado","Contrato civil de servicios firmado") else "Coord. Académica"] for d,r in DOCS_HABILITANTES],wide=0)+kv(("Sin RUC","no se puede emitir la factura de servicios profesionales: la payment sheet queda retenida"),("Antecedentes penales","vigencia máxima 6 meses al momento de la contratación"))),
  "Hoja de ruta de inducción": card("Hoja de ruta · María José Vinueza · Adults B2 Intensivo · Quito", hoja_ruta+kv(("Avance","5 de 23 tareas"),("Primer día","3 nov 2026"),("Responsables","Coord. Académica · Asistencia Académica · Coord. Administrativa"))),
  "Finalización de contrato": card("Checklist de finalización · R. Salas · Ambato", fin_contrato+kv(("Motivo","contrato vencido · no renueva"),("Última sesión","30 sep 2026"),("Regla","el pago final se libera cuando todas las tareas están completas"))),
 }),
 subtitle="Pipeline de selección, evaluación, aprobaciones, alta e inducción; cada etapa con su responsable y formato"),"Contratación de profesores")

rubrica=table(["Aspecto","Puntaje (1–5)","Observación"],[
 ["a) Planificación",'<span class="mono">4</span>',"Objetivos claros alineados al currículo; faltó diferenciar por nivel"],
 ["b) Ambiente de aprendizaje",'<span class="mono">5</span>',"Participación de todos los estudiantes"],
 ["c) Recursos",'<span class="mono">4</span>',"Buen uso de Cambridge One; material impreso justo"],
 ["d) Lenguaje y destrezas",'<span class="mono">4</span>',"Lenguaje claro; retroalimentación oportuna"],
 ["e) Manejo de clase",'<span class="mono">3</span>',"Transiciones lentas entre actividades"],
 ["f) Evaluación y retroalimentación",'<span class="mono">4</span>',"Comprobó comprensión al final de cada actividad"]],wide=0)

# Pay scale: misma estructura de la calculadora que usa hoy Coordinación (criterio, calificación, valor).
_PAY=[("Título",[("t1","Licenciatura en enseñanza de inglés",1.20,True),("t2","Maestría en enseñanza de inglés",1.60,False)]),
 ("Certificados internacionales",[("c1","C2 · TOEFL, IELTS o Cambridge",0.25,False),("c2","C1 · TOEFL, IELTS o Cambridge",0.20,True),("c3","B2 · TOEFL, IELTS o Cambridge",0.15,False),("c4","TKT",0.10,True),("c5","TEFL o TESOL",0.10,False),("c6","CELTA",0.30,False),("c7","DELTA",0.40,False)]),
 ("Experiencia",[("e1","Al menos un año de experiencia docente",0.10,True),("h1","Cada 2.400 horas con nosotros",0.20,False),("h2","Cada 4.800 horas con nosotros",0.20,False)]),
 ("Rendimiento interno",[("r1","Deserción menor a 1 estudiante por nivel",0.10,False),("r2","Evaluación de desempeño mayor a 9,00",0.10,False)])]
def _pay_calc():
    grupos="".join(f'<fieldset class="pay-group"><legend>{g}</legend>'+"".join(f'<label class="pay-item"><input type="checkbox" class="chk" data-crit="{k}" data-v="{v}"{" checked" if on else ""}><span data-crit-label>{l}</span><span class="mono" data-crit-val>+{v:.2f}</span></label>' for k,l,v,on in its)+'</fieldset>' for g,its in _PAY)
    return ('<div data-tar><div class="filters sim-params">'
     '<label class="field">Tabla<select class="ctl" data-t="tabla"><option value="qv" selected>Quito y Valle</option><option value="amb">Ambato</option></select><span class="field-hint">cada tabla tiene su tarifa base</span></label>'
     '<label class="field">Perfil<select class="ctl" data-t="perfil"><option value="cert" selected>Certificado</option><option value="nocert">No certificado</option><option value="nativo">Nativo</option></select></label>'
     '<label class="field">Tarifa base ($/h)<input type="number" class="ctl" data-t="base" value="5.00" step="0.25" min="0"></label>'
     '<label class="field">Negociable<select class="ctl" data-t="pct"><option value="0">0 % menos</option><option value="5" selected>5 % menos</option><option value="10">10 % menos</option></select><span class="field-hint">margen bajo la tarifa calificada</span></label>'
     '<label class="field">Presencial acordada ($/h)<input type="number" class="ctl" data-t-acordada value="6.40" step="0.05" min="0"><span class="field-hint">la virtual es 10 % menos, mínimo $5.00</span></label>'
     '</div><div class="pay-grid">'+grupos+'</div>'
     '<div class="pay-foot"><button type="button" class="btn btn-ghost" data-tar-reset>Reiniciar valores</button>'+badge("Tablas de No certificado, Nativo y Ambato · por validar","warn")+'</div></div>')
page("DetalleCandidato.html","Detalle candidato",shell("Daniela Paredes · candidata","Profesores",
 hero([("Vacante","Teens B1 Virtual · Valle · Lu-Ju 17:00–19:00"),("Perfil","Lic. en Educación · TKT 2023 · B2 First"),("Nivel de inglés","C1 (autoevaluación) · MOCK pendiente"),("Experiencia","3 años · colegio y academia"),("Origen","LinkedIn · 8 oct 2026"),("Responsable","Coord. Académica Valle")],
  btn("Registrar resultado de clase demostrativa",None,True)+btn("Agendar MOCK")+more_menu(btn("Descartar candidato",None,False,kind="danger")+btn("Reprogramar demo")+btn("Descargar expediente")),
  tag=badge("Clase demostrativa · 24 oct 16:00","navy")+badge("Valle","navy")),
 two(card("Etapas", flow(ETAPAS_CONTRATACION[:8])),
     card("Entrevista de contratación · FT-SGC-002", kv(("Fecha","15 oct 2026 · 45 min"),("Entrevistó","Coord. Académica Valle"),("Trayectoria","3 años en colegio bilingüe y academia; Kids y Teens"),("Conocimiento docente","Enfoque comunicativo, TKT; sin experiencia en exámenes internacionales"),("Manejo de clase","Rutinas claras con niños; poca experiencia con adolescentes"),("Enseñanza virtual","Zoom y Teams; usa Kahoot y Wordwall"),("Desarrollo profesional","Quiere CELTA en 2027"),("Expectativas","15–20 h/semana en la tarde; disponible sábados"),("¿Continúa el proceso?",badge("Sí","ok")))
       +table(["Referencia","Llamada","Resultado"],[[c2("Colegio Los Andes · Coordinadora","Laboral · 2023–2025"),c2("16 oct 10:20","Coord. Académica Valle"),badge("Favorable","ok")],[c2("Academia Speak Up · Directora","Laboral · 2021–2023"),c2("16 oct 11:05","Coord. Académica Valle"),badge("Favorable","ok")],[c2("Referencia personal","Personal"),c2("Sin llamar","vence el 24 oct"),badge("Pendiente","warn")]],wide=0)+kv(("Qué se pregunta en la llamada","si las fechas de empleo son correctas, cargo, cumplimiento de obligaciones, valor que aportó, relación con compañeros, puntualidad, fortalezas, debilidades, si lo recomendaría y motivo de salida"),("Banco de preguntas D-SGC-001","2 o 3 preguntas por área: trayectoria, intereses, conocimiento docente, manejo de clase y enseñanza virtual; hay un bloque para candidatos sin experiencia"))+row(btn("Registrar llamada de referencia")))),
 card("Clase demostrativa · rúbrica D-SGC-002", rubrica+kv(("Total","24 / 30 · promedio 4.0"),("Mínimo para continuar","21 de 30 puntos (formato FM-SGC-003) y ningún aspecto en 1"),("¿Continúa el proceso?",badge("Sí","ok")),("Retroalimentación","entregar por escrito al candidato con fortalezas y áreas de mejora"))+'<p class="plain">La rúbrica se llena durante la clase de 30 minutos frente a un grupo real o simulado. El puntaje promedio y las observaciones quedan en el expediente y los ve Dirección General Académica en la entrevista formal.</p>'),
 two(card("Calculadora de tarifa (pay scale)", _pay_calc()
       +kv(("Bonificaciones",'<span class="mono" data-to="bon">—</span>'),("Tarifa calificada",'<b data-to="sug">—</b>'),("Valor negociable",'<span data-to="neg">—</span>'),("Tarifa virtual",'<span data-to="vir">—</span>'),("Tarifa presencial acordada",'<span data-to="est" class="badge badge-neutral">—</span>'))
       +'<div data-tar-ger hidden>'+form([("Motivo de la excepción","","textarea",None,True,"lo escribe quien pide la excepción; lo aprueba Gerencia")],cols=1)+'</div>'
       +flow([("Elabora","Coordinación Académica","","done"),("Revisa","Administrador de la sede","","now"),("Aprueba","Dirección Administrativa","","")],horizontal=True)
       +info_line("Sin la aprobación final de Dirección General Académica y Dirección Administrativa el pago del profesor queda retenido. La tarifa aprobada pasa sola a la ficha y a los contratos.")
       +only("ADM,GER,DIR,SUC",row(btn("Aprobar tarifa",None,True))),extra=badge("Reemplaza la calculadora externa","navy")),
     card("Documentos habilitantes", table(["Documento","Estado"],[["Hoja de vida",badge("Recibido","ok")],["Cédula",badge("Recibido","ok")],["Título universitario",badge("Recibido","ok")],["Antecedentes penales",badge("Pendiente","warn")],["RUC",badge("Pendiente","warn")],["Certificaciones",badge("Recibido","ok")],["Clase demostrativa (rúbrica)",badge("Pendiente","warn")],["Resultado del MOCK",badge("Pendiente","warn")],["Pay scale firmado",badge("Después de la aprobación","neutral")]],wide=0))),
 '<script src="assets/tarifa.js"></script>',
 subtitle="Expediente del candidato: entrevista, referencias, clase demostrativa, MOCK, tarifa y documentos"),"Detalle de candidato")


# ===== Reclutamiento de personal administrativo (proceso ISO 9001) · propuesta fuera del alcance =====
VR='<a href="ReclutamientoAdministrativo.html">Ver</a>'
ETAPAS_RECLUTAMIENTO=[
 ("Vacante aprobada","Necesidad nueva o existente, aprobada por Gerencia General","Gerencia General · Administración","done"),
 ("Perfil del cargo","Funciones, competencias, experiencia y modalidad según el manual de funciones","Administración · Área solicitante","done"),
 ("Publicación de la vacante","LinkedIn, Indeed y sitio web, con presupuesto de publicación aprobado (Anexo 1)","Administración","done"),
 ("Filtración y preselección","Revisión de hojas de vida y pre-screen telefónico de 10 minutos (Anexo 2)","Administración · Talento Humano","done"),
 ("Entrevistas","Presenciales o virtuales: conocimientos, competencias, disponibilidad y encaje","Administración · Gerencia","now"),
 ("Documentación","CV, cédula, papeleta de votación, certificados, cartas de recomendación, antecedentes penales (Anexo 3)","Administración",""),
 ("Verificación de referencias","Referencias personales y laborales: cargo, período, conducta (Anexo 4)","Administración",""),
 ("Evaluaciones y exámenes","Pruebas de habilidades, evaluación psicológica y exámenes médicos preocupacionales (Anexo 5)","Administración · Profesional externo",""),
 ("Oferta laboral y aceptación","Correo de propuesta: cargo, horario, remuneración, beneficios de ley y fecha de ingreso (Anexo 6)","Administración",""),
 ("Inducción","Misión y visión, reglamentos, organigrama, manual de funciones; entrega de equipos con acta","Administración · Área solicitante",""),
 ("Firma del contrato","Contrato bajo relación de dependencia conforme a la legislación vigente","Gerencia General · Administración",""),
 ("Comunicación institucional","Correo al personal con funciones y datos de contacto del nuevo colaborador","Administración",""),
]
postulantes_tbl=table(["Postulante","Sede","Vacante","Etapa","Último paso","Responsable","Hace","Acción"],[
 [c2("Valentina Rojas","Lic. en Administración · 4 años"),"Quito","Secretaría administrativa-académica","Entrevistas",badge("Entrevista con Gerencia · 27 oct 10:00","navy"),"Administración","hoy",VR],
 [c2("Kevin Suárez","Tecnólogo en contabilidad"),"Valle","Asistente contable","Evaluaciones y exámenes",badge("Evaluación psicológica solicitada","warn"),"Profesional externo","2 días",VR],
 [c2("Mónica Terán","Lic. en Marketing · 2 años"),"Ambato","Asesora comercial","Oferta laboral y aceptación",badge("Oferta enviada · responde hasta 28 oct","warn"),"Administración","1 día",VR],
 [c2("Pablo Cárdenas","Bachiller · atención al cliente"),"Quito","Recepción","Filtración y preselección",badge("Pre-screen pendiente","neutral"),"Talento Humano","4 días",VR],
 [c2("Gabriela Ponce","MSc. en Educación · 6 años"),"Valle","Coordinación académica","Inducción",badge("Contrato firmado · inicia 3 nov","ok"),"Administración · Área solicitante","hoy",VR],
 [c2("Diego Rivas","Lic. en Administración"),"Quito","Secretaría administrativa-académica","Verificación de referencias",badge("1 de 4 referencias verificadas","warn"),"Administración","3 días",VR],
 [c2("Carla Moreno","Ing. en Sistemas"),"Ambato","Asistente de administración","Descartado",badge("No seleccionada · correo enviado","neutral"),"—","8 días",VR]],sede=1,hide=(1,),wide=0)
docs_admin=table(["Documento","Obligatorio","Estado · Valentina Rojas"],[
 ["Hoja de vida actualizada",badge("Sí","navy"),badge("Recibido","ok")],["Copia a color de la cédula",badge("Sí","navy"),badge("Recibido","ok")],["Papeleta de votación",badge("Sí","navy"),badge("Recibido","ok")],
 ["Títulos y certificados habilitantes",badge("Sí","navy"),badge("Recibido","ok")],["Cartas de recomendación (2 personales + 2 laborales)",badge("Sí","navy"),badge("3 de 4","warn")],["Certificado de antecedentes penales",badge("Sí","navy"),badge("Pendiente","warn")],
 ["Planilla de servicios básicos",badge("Sí","navy"),badge("Pendiente","warn")],["Exámenes médicos preocupacionales",badge("Según el cargo","neutral"),badge("Después de la oferta","neutral")],["Evaluación psicológica",badge("Según el cargo","neutral"),badge("Después de la oferta","neutral")]],wide=0)
correos_recl=table(["Momento","Correo","Qué incluye","Acción"],[
 [c2("Al descartar","Anexo · aviso no seleccionado"),"Aviso de no selección","Agradecimiento, decisión de avanzar con otro perfil y disposición a futuras oportunidades",btn("Enviar aviso de no selección")],
 [c2("Al seleccionar","Anexo 6"),"Propuesta laboral y bienvenida","Cargo, horario, almuerzo, jornadas adicionales, remuneración menos aporte IESS, décimos, fondos de reserva, utilidades y documentación requerida",btn("Enviar oferta laboral")],
 [c2("Según el cargo","Anexo 5"),"Solicitud de exámenes médicos y psicológicos","Pedido al profesional externo con CV y funciones del cargo, bajo confidencialidad",btn("Solicitar exámenes")],
 [c2("Tras la firma","Inicio de labores"),"Inicio de labores","Misión y visión, reglamentos interno y de estudiantes, funciones, organigrama, consentimiento de datos y manual de funciones",btn("Enviar correo de inicio de labores")],
 [c2("Primer día","Comunicación institucional"),"Comunicación al personal","Nombre, cargo, funciones y datos de contacto del nuevo colaborador",btn("Comunicar ingreso al personal")]],wide=2)
page("ReclutamientoAdministrativo.html","Reclutamiento administrativo",shell("Reclutamiento de personal administrativo","Reclutamiento",
 '<p class="chips">'+badge("Propuesta · fuera del alcance del contrato actual")+'</p>',
 stages('<b>'+sv(7,3,2,2,0)+' postulantes en proceso</b><span class="sync-ok">Proceso de contratación de nuevo personal · ISO 9001</span>',[
   ("Selección",sv(2,1,0,1,0),"vacante, publicación, pre-screen","var(--info)","Selección"),
   ("Entrevistas y documentos",sv(2,1,1,0,0),"entrevistas, referencias","var(--warn)","Entrevistas"),
   ("Evaluaciones y oferta",sv(2,0,1,1,0),"exámenes, oferta laboral","var(--warn)","Oferta"),
   ("Inducción y contrato",sv(1,0,1,0,0),"inducción, firma, comunicación","var(--ok)","Inducción")]),
 tabs(["Postulantes","Etapas del proceso","Documentación","Correos del proceso","Vacantes"],"Postulantes",counts={"Postulantes":7},panels={
  "Postulantes": filters(search("Buscar","Nombre, título o vacante",w="240px"),sel("Etapa",["Todas","Filtración y preselección","Entrevistas","Verificación de referencias","Evaluaciones y exámenes","Oferta laboral y aceptación","Inducción","Descartado"],w="210px"),sel("Vacante",["Todas","Secretaría administrativa-académica","Asistente contable","Asesora comercial","Recepción","Coordinación académica","Asistente de administración"],w="230px"),actions='<span class="result-count" aria-live="polite"></span>'+btn("Nuevo postulante",None,True)+btn("Publicar vacante administrativa"))+postulantes_tbl+pager(7),
  "Etapas del proceso": card("De la vacante a la incorporación", flow(ETAPAS_RECLUTAMIENTO)+kv(("Gerencia General","aprueba vacantes y contrataciones; firma contratos"),("Administración / Talento Humano","ejecuta el proceso, gestiona documentación y coordina evaluaciones"),("Área solicitante","define el perfil, apoya entrevistas y facilita la inducción"),("Diferencia con profesores","los docentes van por el proceso de servicios profesionales en "+'<a href="ContratacionProfesores.html">Contratación de profesores</a>'))),
  "Documentación": card("Documentación habilitante · formulario de solicitud de empleo", docs_admin+kv(("Formulario","datos personales, formación, experiencia, referencias personales y laborales, documentación entregada"),("Protección de datos","la información se usa solo para el proceso y, si hay contratación, para la relación laboral; no se comparte con terceros"))),
  "Correos del proceso": card("Plantillas del proceso", correos_recl+kv(("Pre-screen telefónico","10 minutos: apertura, contexto, filtros excluyentes (formación, idioma, disponibilidad, expectativa salarial), experiencia, manejo de situaciones, motivación y cierre"))),
  "Vacantes": card("Vacantes abiertas", table(["Vacante","Sede","Publicada en","Postulantes","Presupuesto de publicación","Estado"],[
    [c2("Secretaría administrativa-académica","perfil según manual de funciones"),"Quito","LinkedIn · web","2","$40 · aprobado",badge("En entrevistas","navy")],
    [c2("Asistente contable","medio tiempo"),"Valle","Indeed","1","$0",badge("En evaluaciones","warn")],
    [c2("Asesora comercial","comisión por metas"),"Ambato","LinkedIn · Indeed","1","$40 · aprobado",badge("Oferta enviada","warn")],
    [c2("Recepción","jornada completa"),"Quito","web","1","$0",badge("Recibiendo CV","neutral")],
    [c2("Coordinación académica","reemplazo"),"Valle","LinkedIn","1","$40 · aprobado",badge("Cubierta · inicia 3 nov","ok")]],sede=1,hide=(1,),wide=0)+kv(("Anexo 1","texto de publicación: puesto, sede, funciones, requisitos, perfil, qué ofrecemos y aviso de protección de datos"))),
 }),
 subtitle="Proceso de contratación de nuevo personal (ISO 9001): vacante, publicación, pre-screen, entrevistas, documentos, referencias, exámenes, oferta, inducción y contrato"),"Reclutamiento de personal administrativo")

# 22 Facturas
V2='<a href="DetalleFactura.html">Ver</a>'
credito=table(["Vence","Factura","Estudiante","Plazo","Saldo","Estado","Acción"],[
  ["10 oct",c2("000021080","25 sep · Valle · Diego R."),'<a href="Ficha360.html">Pedro Mora</a>',"15 días","$500.00",badge("Vencida · 2 días","bad"),V2],
  ["18 oct",c2("000021074","18 sep · Quito · Carla M."),'<a href="Ficha360.html">Gabriela Núñez</a>',"30 días","$225.00",badge("Por vencer","warn"),V2],
  ["26 oct",c2("000021095","11 oct · Ambato · Sofía L."),'<a href="Ficha360.html">Mateo Salazar (menor)</a>',"15 días","$420.00",badge("Al día","ok"),V2],
  ["11 nov",c2("000021094","12 oct · Ambato · Sofía L."),'<a href="Ficha360.html">Camila Sánchez</a>',"30 días","$475.00",badge("Al día","ok"),V2]],wide=1)
def fsel(n): return f'<input type="checkbox" class="chk" aria-label="Seleccionar factura {n}">'
def fcode(n,f,sd,ase): return c2(f'<a href="DetalleFactura.html" data-row class="mono">{n}</a>',f"{f} · {ase}")
def fmenu(): return rowmenu('<a href="DetalleFactura.html" class="btn" role="menuitem">Ver detalle</a>'+only(COMERCIAL,btn("Registrar pago"),True)+btn("Enviar comprobante")+btn("Ver RIDE (PDF)","RIDE.html")+btn("Descargar XML")+only("ADM,GER,DIR,SUC,SEC",btn("Emitir nota de crédito"),True),"Acciones de la factura")
P_POR_ESTUDIANTE=(
filters(sel("Estudiante",["Pedro Mora","Camila Sánchez","Gabriela Núñez","Mateo Salazar (menor)","María Andrade"],w="260px"),actions=btn("Descargar facturas pendientes",None,True)+btn("Enviar facturas pendientes al estudiante"))
   +table(["Factura","Estudiante","Vence","Total","Pagado","Saldo","Estado","Acción"],[
    [c2("000021080","25 sep · Valle · B1 módulos 7–8 · crédito 15 días"),"Pedro Mora","10 oct","$500.00","$0.00","$500.00",badge("Vencida","bad"),V2],
    [c2("000021012","02 sep · Valle · A2 · anulada con NC-000000311 (pasó a B1)"),"Pedro Mora","—","$250.00","$0.00","$0.00",badge("Anulada","neutral"),V2],
    [c2("000021094","12 oct · Ambato · A2–B1 · crédito 30 días"),"Camila Sánchez","11 nov","$950.00","$475.00","$475.00",badge("Parcial","warn"),V2],
    [c2("000021074","18 sep · Quito · A2 · crédito 30 días"),"Gabriela Núñez","18 oct","$450.00","$225.00","$225.00",badge("Parcial","warn"),V2],
    [c2("000021095","11 oct · Ambato · A1 · crédito 15 días"),"Mateo Salazar (menor)","26 oct","$420.00","$0.00","$420.00",badge("Pendiente","warn"),V2]],wide=0)
   +kv(("Facturas con saldo","2"),("Total adeudado","$750.00"),("Correo del estudiante","p.mora@ejemplo.com"),("Último envío","Nunca")))
_SL=[("000021097","Consumidor final","venta de mostrador","Libro","$45.00","Servicio independiente","no necesita matrícula","ver"),
     ("000021104","Luis Torres","4 h de refuerzo","Tutoría","$60.00","Servicio independiente","ligada a su ficha","ficha"),
     ("000021105","Valeria Cedeño","Mock Test B2","Simulador","$35.00","Servicio independiente","ligada a su ficha","ficha"),
     ("000021106","Isabela Aguirre","3 páginas","Traducción","$45.00","Servicio independiente","ligada a su ficha","ficha"),
     ("000021101","Paula Cárdenas","módulo 5 · Adults A2+","Módulo adelantado","$250.00","Requiere acción","Bolsa de módulos · módulo 5 (coincide valor y fecha)","bolsa"),
     ("000021102","Dana Pérez","módulo 6 · Adults A2+","Módulo adelantado","$250.00","Requiere acción","Bolsa de módulos · módulo 6 (coincide valor y fecha)","bolsa"),
     ("000021071","Andrés Pazmiño","matrícula anulada y vuelta a crear","Matrícula","$195.00","Requiere acción","Matrícula 001-202603265 (misma persona y valor)","mat"),
     ("000021088","Grupo Nova","factura B2B sin estudiantes","Convenio","$1,200.00","Requiere acción","Asignar a los 8 estudiantes del convenio","b2b")]
_ACC_SL={"ver":'<a href="DetalleFactura.html">Ver factura</a>',"ficha":'<a href="Ficha360.html">Ver ficha</a>',"bolsa":btn("Vincular a la bolsa",kind="ghost"),"mat":btn("Vincular a matrícula",kind="ghost"),"b2b":'<a href="DetalleEmpresa.html">Asignar estudiantes</a>'}
P_SIN_VINCULAR=(
kpis([("Facturas sueltas",agg("count","sueltas"),"sin matrícula vinculada"),("Requieren acción",agg("count:Estado=Requiere acción","sueltas"),"módulos y matrículas por vincular",{"fset":"Estado=Requiere acción"}),("Servicios independientes",agg("count:Estado=Servicio independiente","sueltas"),"tutorías, simuladores, traducciones y libros",{"fset":"Estado=Servicio independiente"})])
   +filters(search("Buscar","Factura o cliente",w="240px"),sel("Concepto",["Todos","Módulo adelantado","Matrícula","Convenio","Tutoría","Simulador","Traducción","Libro"],w="190px"),sel("Estado",["Todos","Requiere acción","Servicio independiente"],w="190px"))
   +table(["Factura","Cliente","Concepto","Total","Estado","Sugerencia del sistema","Acción"],[[f'<span class="mono">{f}</span>',c2(cl,d),co,t,badge(es,"warn" if es=="Requiere acción" else "ok"),su,_ACC_SL[ac]] for f,cl,d,co,t,es,su,ac in _SL],wide=1,tid="sueltas")
   +kv(("Para no revisarlas todas","cada factura nace con su concepto (módulo, tutoría, simulador…): solo las que requieren acción quedan pendientes y el sistema sugiere a qué matrícula o módulo de la bolsa pertenecen"),("Servicios adicionales","se ligan a la ficha del estudiante, no a una matrícula, y no hace falta vincularlos"),("Por qué importa","un módulo facturado sin matrícula no descuenta saldo ni paga comisión")))
_SF=[("Renata Salazar","Quito","001-202603270","Adults B1 · 0001-2026-0767","Hoy 09:30","$250.00","Menos de 24 h"),("Tomás Villacrés","Quito","001-202603268","Adults A2 · 0001-2026-0620","Ayer 16:10","$500.00","Menos de 24 h"),
     ("Lucía Benítez","Valle","001-202603255","Kids 2 · 0001-2026-0328","20 oct","$380.00","Más de 24 h"),("Isabela Aguirre","Quito","001-202603259","Adults A1 · 0001-2026-0430","19 oct","$250.00","Más de 24 h")]
P_SINFACT=(
kpis([("Matrículas sin factura",agg("count","sinfact"),"matriculadas, aún sin facturar"),("Valor por facturar",agg("sum:Valor","sinfact","money0"),"servicios y productos"),("Más de 24 h",agg("count:Estado=Más de 24 h","sinfact"),"alerta a Secretaría",{"fset":"Estado=Más de 24 h"})])
   +filters(search("Buscar","Estudiante, matrícula o curso",w="260px"),sel("Estado",["Todos","Menos de 24 h","Más de 24 h"],w="170px"),actions=btn("Exportar Excel"))
   +table(["Estudiante","Matrícula","Curso","Matriculada","Valor","Estado","Acción"],[[c2(f'<a href="Ficha360.html">{e}</a>',sd),m,c,f,v,badge(es,"bad" if "Más" in es else "warn"),'<a href="RematriculaFactura.html">Facturar</a>'] for e,sd,m,c,f,v,es in _SF],wide=0,tid="sinfact")
   +kv(("Cómo se factura","desde aquí, desde el curso o desde la matrícula: los ítems se generan solos con los servicios educativos y los productos de la matrícula"),("Regla","una matrícula sin factura se marca en rojo y a las 24 horas Secretaría recibe una alerta")))
P_PV=(
flow(["Asesor registra el pago y sube el comprobante","Contabilidad valida en el banco","Secretaría confirma en el sistema"])
   +table(["Pago","Estudiante · venta","Monto","Comprobante","Estado","Acción"],[
    [c2('<span class="mono">PG-1093</span>',"19 oct · Carla M. · Quito"),c2('<a href="DetalleVenta.html">María Andrade</a>',"V-2026-0412"),c2("$600.00","Transferencia"),'<a href="#">transferencia_884512.pdf</a>',badge("Por validar","warn"),only("CON,ADM",btn("Validar pago")+btn("Observar pago"),True)],
    [c2('<span class="mono">PG-1091</span>',"18 oct · Diego R. · Valle"),c2('<a href="Ficha360.html">Pedro Mora</a>',"V-2026-0409"),c2("$250.00","Depósito"),'<a href="#">deposito_55120.jpg</a>',badge("Validado por Contabilidad","navy"),only("SEC,ADM",btn("Confirmar en sistema"),True)],
    [c2('<span class="mono">PG-1088</span>',"17 oct · Ana P. · Cuenca"),c2('<a href="Ficha360.html">Martín Ortega</a>',"V-2026-0405"),c2("$400.00","Transferencia"),'<a href="#">transf_77812.pdf</a>',badge("Observado · monto no coincide","bad"),btn("Ver venta","DetalleVenta.html")],
    [c2('<span class="mono">PG-1085</span>',"17 oct · Sofía L. · Ambato"),c2('<a href="Ficha360.html">Camila Sánchez</a>',"V-2026-0401"),c2("$230.00","Efectivo"),c2("Recibo 0429","entregado a Secretaría"),badge("Confirmado","ok"),btn("Ver venta","DetalleVenta.html")]],wide=1)
   +kv(("Efectivo","se entrega a Secretaría y se confirma con el recibo"),("Depósitos y transferencias","quedan 'Por validar' hasta que Contabilidad los revise")))
P_CONT=(
kv(("Quién","Secretaría matricula en el siguiente módulo y aplica el saldo a favor de la venta"),("Regla","aplicar saldo no es una venta nueva ni un cobro nuevo"))
   +table(["Estudiante","Siguiente módulo","Venta original","Saldo a favor","Estado","Acción"],[
    [c2('<a href="Ficha360.html">María Andrade</a>',"asesor original: Carla M."),c2("Módulo 8 · B1","0001-2026-0767 · inicia 3 nov"),"V-2026-0412","$400.00",badge("Lista para aplicar","warn"),'<a href="MatriculaContinuidad.html">Matricular</a>'],
    [c2('<a href="Ficha360.html">Pedro Mora</a>',"asesor original: Diego R."),c2("Módulo 8 · B1","0001-2026-0767 · inicia 3 nov"),"V-2026-0409","$0.00",badge("Sin saldo · nueva venta","neutral"),'<a href="NuevaVenta.html">Vender</a>'],
    [c2('<a href="Ficha360.html">Camila Sánchez</a>',"asesor original: Sofía L."),c2("Módulo 6 · A2","Teens · inicia 10 nov"),"V-2026-0401","$230.00",badge("Lista para aplicar","warn"),'<a href="MatriculaContinuidad.html">Matricular</a>']],wide=0))
P_CART=(
filters(search("Buscar","Estudiante o matrícula",w="220px"),sel("Estado",["Todas","Vencida","Por vencer"],w="150px"))
   +table(["Estudiante","Cuota","Vence","Pendiente","Días vencidos","Estado","Acción"],[
    [c2('<a href="Ficha360.html">Pedro Mora</a>',"001-202602846/847 · B1 módulos 7–8 · llamado 12 oct, promete pagar el 20 · Diego R."),"1 de 1","10 oct","$500.00","9",badge("Vencida","bad"),'<a href="RegistrarPago.html">Cobrar</a>'],
    [c2('<a href="Ficha360.html">Gabriela Núñez</a>',"001-202602863 · 099 000 0004 · Carla M."),"2 de 2","18 oct","$225.00","1",badge("Vencida","bad"),'<a href="RegistrarPago.html">Cobrar</a>'],
    [c2('<a href="Ficha360.html">Camila Sánchez</a>',"000021094 · 099 000 0008 · Sofía L."),"2 de 2","11 nov","$475.00","—",badge("Por vencer","warn"),'<a href="RegistrarPago.html">Cobrar</a>'],
    [c2('<a href="Ficha360.html">Martín Ortega</a>',"000021098 · 099 000 0009 · Carla M."),"2 de 3","25 oct","$160.00","—",badge("Por vencer","warn"),'<a href="RegistrarPago.html">Cobrar</a>']],wide=0)
   +kv(("Cartera vencida","$725 · 2 cuotas"),("Por vencer en 30 días","$635"),("Seguimiento","cada llamada o mensaje queda anotado en la cuota"))+row(btn("Enviar estado de cuenta"),btn("Automatizar cobranza","Automatizaciones.html",kind="ghost"),btn("Exportar")))
_LIQ=[("Lote 0193","Datafast · Banco Pichincha · 23 oct","Visa y Mastercard","3 facturas · 000021113, 000021114, 000021115","$870.00","$39.15","$830.85","$0.00","Cuadra"),
      ("Lote 0192","Datafast · Banco Pichincha · 22 oct","Visa","4 facturas · 000021105 a 000021108","$1,120.00","$50.40","$1,069.60","$0.00","Cuadra"),
      ("Lote 0074","Medianet · Produbanco · 22 oct","Diners Club","2 facturas · 000021109, 000021110","$545.00","$24.53","$495.47","$25.00","Diferencia"),
      ("Ref. 209832","Pago en línea · 23 oct","Link LP-4471","1 factura · 000021121","$545.00","$24.53","$520.47","$0.00","Cuadra"),
      ("Ref. 209835","Pago en línea · 23 oct","Link LP-4475","1 factura · 000021099","$160.00","$7.20","$152.80","$0.00","Cuadra"),
      ("Lote 0191","Datafast · Banco Pichincha · 21 oct","Mastercard","2 facturas · 000021102, 000021103","$480.00","$0.00","$0.00","$480.00","Sin depositar"),
      ("Lote 0189","Datafast · Banco Pichincha · 20 oct","Visa","ninguna factura con este lote","$0.00","$4.50","$95.50","$95.50","Sin venta")]
_LIQ_B={"Cuadra":"ok","Diferencia":"bad","Sin depositar":"warn","Sin venta":"bad"}
P_LIQ=(
 flow(["Contabilidad carga la liquidación del banco o de la pasarela (Excel o CSV)","La plataforma la cruza con las ventas por número de lote o de referencia","Lo que no cuadra queda a la vista, con sus facturas"])
 +kpis([("Lotes y referencias",agg("count","liq"),"de la liquidación cargada"),("Cuadran",agg("count:Resultado=Cuadra","liq"),"depositado = facturado menos lo que descuenta el banco"),("Por revisar",agg("count:Resultado=Diferencia","liq")+" · "+agg("count:Resultado=Sin venta","liq"),"diferencia · sin venta",{"fset":"Resultado=Diferencia"}),("Facturado con tarjeta",agg("sum:Facturado","liq","money"),"según los filtros")])
 +filters(search("Buscar","Lote, referencia o factura",w="240px"),sel("Resultado",["Todos","Cuadra","Diferencia","Sin depositar","Sin venta"],w="170px"),
    actions=only("ADM,GER,CON",btn("Cargar liquidación de tarjetas",None,True),True)+btn("Exportar Excel"))
 +table(["Lote o referencia","Tarjeta","Facturado","Descuentos del banco","Depositado","Diferencia","Resultado"],
   [[c2('<span class="mono">'+l+'</span>',d),c2(t,f),fa,de,dp,di,badge(r,_LIQ_B[r])] for l,d,t,f,fa,de,dp,di,r in _LIQ],wide=1,tid="liq")
 +kv(("Por qué por lote","el banco no deposita factura por factura sino en bloque: por lote del datáfono o por referencia del pago en línea"),("De dónde sale el lote","se pide al registrar el pago con tarjeta, junto con la referencia y el tipo de tarjeta"),("Descuentos del banco","comisión y retenciones que el banco resta antes de depositar"),("Campos definitivos",badge("Por confirmar con Contabilidad","warn"))))
P_CAJA=(
filters(sel("Caja",["Quito","Valle","Ambato"],w="140px",col=False),dates("Día","2026-10-19","2026-10-19"))
   +two(card("Cobros por método", table(["Método","Pagos","Monto"],[["Efectivo","6","$640.00"],["Tarjeta de crédito","3","$870.00"],["Transferencia","5","$1,420.00"],["Depósito","1","$230.00"],["Total del día","15","$3,160.00"]])),
        card("Recibos del día", table(["Recibo","Estudiante","Monto","Acción"],[["0431","Martín Ortega","$230.00",btn("Enviar recibo")],["0430","Camila Sánchez","$475.00",btn("Enviar recibo")],["0429","Sofía Herrera","$250.00",btn("Enviar recibo")]])))
   +kv(("Fecha de cierre de caja","cada pago lleva el día de cierre con el que Contabilidad lo revisa; los comprobantes quedan adjuntos al pago"))+row(btn("Cerrar caja","CierreCaja.html",True),btn("Exportar")))
P_REMAT=(
table(["Estudiante","Siguiente curso","Solicitada","Monto","Pago","Acción"],[[c2('<a href="Ficha360.html">Sofía Herrera</a>',"desde el portal · 12 oct"),c2("ESL · Virtual · Grupal · B1 módulo 7","inicia 3 nov"),"12 oct","$250.00",badge("Transferencia reportada","warn"),row(btn("Confirmar pago",None,True),btn("Ver ficha","Ficha360.html"),gap=8)],[c2('<a href="Ficha360.html">Daniela Ríos</a>',"desde el portal · 11 oct · terminó B1+"),c2("ESL · Presencial · Grupal · B2 módulo 11","inicia 9 ene"),"11 oct","$275.00",badge("Sin pago aún","bad"),row(btn("Enviar recordatorio"),btn("Ver ficha","Ficha360.html"),gap=8)],[c2('<a href="Ficha360.html">Martín Ortega</a>',"desde el portal · 10 oct"),c2("Teens · Virtual · Grupal · A2 módulo 3","inicia 3 nov"),"10 oct","$230.00",badge("Pagado en caja","ok"),row(btn("Confirmar pago",None,True),gap=8)]],wide=0)+kv(("Cómo funciona","el estudiante se rematricula desde el portal cuando el Muro marca avance total y nota ≥ 7; queda 'Pendiente de pago' y Secretaría solo confirma el pago")))
P_NOTAS=(
table(["Nota","Factura origen","Estudiante","Causal","Monto","Fecha","Estado"],[[c2("NC-000000313","Emitida por Secretaría Valle"),"000021091",c2('<a href="Ficha360.html">Juan Pérez</a>',"001-202603216"),c2("Cambio de módulo","presencial → virtual · diferencia a favor"),"$25.00","22 oct",badge("Autorizada","ok")],[c2("NC-000000312","Emitida por Secretaría Quito"),"000021040",c2('<a href="Ficha360.html">Luis Torres</a>',"001-202602601"),c2("Devolución","libro devuelto · volvió al stock de Quito"),"$40.00","08 oct",badge("Autorizada","ok")],[c2("NC-000000311","Emitida por Dir. Comercial"),"000021012",c2('<a href="Ficha360.html">Pedro Mora</a>',"001-202602846"),c2("Cambio de módulo","cambio de curso · refacturada 000021013"),"$250.00","30 sep",badge("Autorizada","ok")],[c2("NC-000000310","Emitida por Secretaría Ambato"),"000021061",c2('<a href="Ficha360.html">Diego Vargas (menor)</a>',"001-202602790"),"Anulación","$380.00","06 sep",badge("Autorizada","ok")]],wide=0)+kv(("Historial","la factura original no se borra: queda 'Ajustada' y enlaza a su nota de crédito y a la factura nueva"),("Causales","solo anulación, devolución y cambio de módulo"),("Cambio de módulo","se calcula la diferencia de valor: nota de crédito si baja, cobro adicional si sube"),("Dónde se emiten","en Dora, que las autoriza en el SRI; aquí se piden y se consultan"),("Qué guarda cada nota","número, fecha, cliente de la factura con cédula o RUC, dirección, teléfono y correo, estudiante, factura que modifica, comentario, ítem (servicios educativos o libro) con cantidad, precio y descuento, total, XML y RIDE"),("Comentarios del sistema anterior","cambio de módulo y cambio de modalidad pasan a la causal Cambio de módulo; los retiros (por enfermedad u otro motivo) a Devolución; el traspaso de valores a otro estudiante o curso, a Anulación con factura nueva "+badge("Por confirmar con Contabilidad","warn")),("Histórico","las notas de crédito emitidas en el sistema anterior se migran solo para consulta, con su comentario original"))+row(btn("Nueva nota de crédito")))
page("Facturas.html","Facturas",shell("Facturación","Facturación",
 kpis([("Facturas en la lista",agg("count","facturas"),"según filtros, período y sede"),("Facturado",agg("sum:Total","facturas","money0"),"total de las facturas visibles"),("Pagadas",agg("pct:Cobro=Pagada","facturas"),agg("count:Cobro=Pagada","facturas")+" facturas"),("Pendientes · vencidas",agg("count:Cobro=Pendiente","facturas")+" · "+agg("count:Cobro=Vencida","facturas"),"por cobrar",{"href":"#go-seg-cartera"}),("Sin autorizar SRI",agg("count:SRI=Sin autorizar","facturas"),"revisar y reenviar",{"fset":"Vista=Sin autorizar SRI"})]),
 tabs(["Facturas","Cobros","Ajustes"],"Facturas",roles={},counts={"Cobros":2,"Ajustes":3},panels={
  "Facturas": seg(["Lista de facturas","Por estudiante","Sin vincular","Matrículas sin factura"],[
   filters(search("Buscar","Nº de factura, estudiante o matrícula",w="280px"),sel("Estado",["Todos","Pagada","Parcial","Pendiente","Vencida","Ajustada","Anulada"],w="150px",col="Cobro"),sel("Vista",["Todas","Por cobrar","Vencidas","Sin autorizar SRI","Anuladas"],w="170px",col="Vista"),sel("SRI",["Todos","En espera","Autorizada","Sin autorizar","Rechazada"],w="150px"),sel("Asesor",["Todos","Carla M.","Diego R.","Sofía L."],w="150px",col="Factura"),sel("Crédito",["Todos","Sí","No"],w="120px"),sel("Período",PERIODOS,w="150px",col="@Factura"),actions='<span class="result-count" aria-live="polite"></span>',show=4)

   +table(["","Factura","Sede","Estudiante","Total","Crédito","SRI","Cobro","Vista",""],[
  [fsel(n),fcode(n,f,sd,ase),sd,est,tot,cr,sri,cob,vis,fmenu()] for n,f,sd,ase,est,tot,cr,sri,cob,vis in [
   ("000021113","Hoy","Quito","Carla M.",c2('<a href="Ficha360.html">Renata Salazar</a>',"001-202603270 · B1"),"$250.00","No",badge("En espera · sale en 1 h","navy"),badge("Pendiente","warn"),"Por cobrar"),
   ("000021090","28 ago","Quito","Carla M.",c2('<a href="Ficha360.html">María Andrade</a>',"001-202602794 a 797 · módulos 7–10"),"$980.00","Sí · 2 cuotas",badge("Autorizada","ok"),badge("Pagada","ok"),"Todas"),
   ("000021091","12 oct","Valle","Diego R.",c2('<a href="Ficha360.html">Juan Pérez</a>',"001-202603216 · A2"),"$280.00","No",badge("Autorizada","ok"),badge("Ajustada · NC-000000313","neutral"),"Todas"),
   ("000021092","12 oct","Quito","Carla M.",c2('<a href="Ficha360.html">Luis Torres</a>',"Libros · sin matrícula"),"$68.00","No",badge("Sin autorizar · sin enviar","warn"),badge("Pagada","ok"),"Sin autorizar SRI"),
   ("000021093","12 oct","Quito","Carla M.",c2('<a href="Ficha360.html">Ana Ruiz (menor)</a>',"001-202603215 · Kids 2"),"$387.50","No",badge("Autorizada","ok"),badge("Pagada","ok"),"Todas"),
   ("000021094","12 oct","Ambato","Sofía L.",c2('<a href="Ficha360.html">Camila Sánchez</a>',"001-202603217 · A2–B1"),"$950.00","Sí · 30 días",badge("Autorizada","ok"),badge("Parcial · $475 pendiente","warn"),"Por cobrar"),
   ("000021095","11 oct","Ambato","Sofía L.",c2('<a href="Ficha360.html">Mateo Salazar (menor)</a>',"001-202603220 · A1"),"$420.00","Sí · 15 días",badge("Sin autorizar · rechazada","bad"),badge("Pendiente","warn"),"Por cobrar · Sin autorizar SRI"),
   ("000021096","11 oct","Quito","Carla M.",c2('<a href="Ficha360.html">Valeria Cedeño</a>',"001-202603221 · B2"),"$495.00","No",badge("Autorizada","ok"),badge("Pagada","ok"),"Todas"),
   ("000021099","15 oct","Cuenca","Ana P.",c2('<a href="Ficha360.html">Martín Ortega</a>',"001-202603229 · A2"),"$480.00","Sí · 3 cuotas",badge("Autorizada","ok"),badge("Parcial · $320 pendiente","warn"),"Por cobrar"),
   ("000021080","25 sep","Valle","Diego R.",c2('<a href="Ficha360.html">Pedro Mora</a>',"001-202602846 · B1"),"$500.00","Sí · 15 días",badge("Autorizada","ok"),badge("Vencida · 9 días","bad"),"Por cobrar · Vencidas"),
   ("000021074","18 sep","Quito","Carla M.",c2('<a href="Ficha360.html">Gabriela Núñez</a>',"001-202602863 · A2"),"$450.00","Sí · 30 días",badge("Autorizada","ok"),badge("Parcial · $225 pendiente","warn"),"Por cobrar"),
   ("000021061","05 sep","Ambato","Sofía L.",c2('<a href="Ficha360.html">Diego Vargas (menor)</a>',"001-202602790 · Kids 1"),"$380.00","No",badge("Anulada","neutral"),badge("Anulada","neutral"),"Anuladas")]],sede=2,hide=(2,8),wide=3,tid="facturas")+pager(sv(76,40,22,14,10)),
   P_POR_ESTUDIANTE, P_SIN_VINCULAR, P_SINFACT],label="Vistas de facturas",counts={"Matrículas sin factura":4}),


  "Cobros": seg(["Pagos por validar","Conciliación bancaria","Liquidación de tarjetas","Caja del día","Cartera","Calendario de crédito"],[P_PV,P_CONC,P_LIQ,P_CAJA,P_CART,credito],label="Vistas de cobros",counts={"Pagos por validar":2,"Conciliación bancaria":3,"Liquidación de tarjetas":3}),
  "Ajustes": seg(["Notas de crédito","Continuidades","Rematrículas por confirmar"],[P_NOTAS,P_CONT,P_REMAT],label="Vistas de ajustes",counts={"Rematrículas por confirmar":3}),
 }),
 ai([("2 facturas de hoy aún no están autorizadas por el SRI: la 000021095 fue rechazada (cédula del cliente inválida) y la 000021092 no se ha enviado.","Ver sin autorizar","Facturas.html"),("La factura 000021080 de Pedro Mora venció hace 2 días con $500 de saldo; su asesor es Diego R.","Ver calendario de crédito","Facturas.html"),("Hoy el 100% de las facturas fueron por transferencia; ninguna en efectivo.","Ver reportes","Reportes.html")],"¿Qué facturas de crédito vencen esta semana?"),
 subtitle="Una factura por venta: la emite Dora, y aquí se ven su pago, la autorización del SRI y el envío del comprobante",
 actions=only(COMERCIAL,'<div class="menu-wrap"><button type="button" class="btn btn-primary" data-menu aria-expanded="false" aria-controls="nf-menu">Nueva factura <span class="chev chev-d" aria-hidden="true"></span></button><div id="nf-menu" class="menu-pop" hidden role="menu"><a class="btn" role="menuitem" href="NuevaVenta.html">Matrícula (módulos u horas)</a><a class="btn" role="menuitem" href="RematriculaFactura.html">Desde una matrícula existente</a><a class="btn" role="menuitem" href="NuevaInscripcionExamen.html">Examen internacional</a><a class="btn" role="menuitem" href="VentaMercaderia.html">Mercadería</a><a class="btn" role="menuitem" href="NuevaVenta.html#solo-facturacion">Solo facturación (simulador, traducción, otro servicio)</a></div></div>',True)+more_menu(btn("Links de pago","LinksPago.html")+btn("Facturación en Dora y SRI","EnviosSRI.html")+only("ADM,GER,CON",btn("Contabilidad · Dora","Dora.html"),True)+btn("Enviar comprobantes pendientes")+btn("Descargar XML del día")+btn("Exportar"))),"Facturas")

# 23 Detalle factura
page("DetalleFactura.html","Detalle factura",shell("Factura 000021090","Facturación",
 hero([("Fecha","28 ago 2026"),("Estudiante",'<a href="Ficha360.html">María Andrade</a>'),("Matrículas",'<a href="DetalleMatricula.html">001-202602794 a 797</a>'),("Venta","Multi-módulo · B1 y B1+ (módulos 7 a 10)"),("Crédito","Sí · 2 cuotas cada 30 días"),("Sede · asesor","Quito · Carla M."),("Pagada el","27 sep 2026"),("Comprobante","Enviado 28 ago 12:14")],
  btn("Enviar comprobante",None,True)+btn("Ver RIDE (PDF)","RIDE.html")+only(COMERCIAL,btn("Registrar pago"),True)+btn("Descargar XML")+only("ADM,GER,DIR,SUC,SEC",btn("Emitir nota de crédito"),True)+only("ADM,GER,DIR",btn("Anular factura"),True),
  tag='<span class="hero-code">000021090</span>'+badge("Pagada","ok")+badge("SRI · Autorizada","ok")),
 two(card("Datos de facturación (cliente)", facts((("Cliente","María Andrade"),("CED / RUC / PAS","CED · 1712345678"),("Dirección","Quito · La Carolina · Av. Amazonas y NN. UU."),("Teléfono","099 000 0001"),("E-mail","maria.andrade@ejemplo.com"),("RUC especial",badge("No","neutral")),("Empresa / convenio","—")))+row(btn("Editar datos del cliente",None,False,"Se editan en esta misma pantalla los datos de facturación (nombre, CED/RUC/PAS, dirección, teléfono y email). Como la factura ya está autorizada por el SRI, el cambio se guarda en la ficha y aplica a las próximas facturas; para corregir esta se emite una nota de crédito y se refactura. "+AUDIT))),
     card("Emitida por Dora", kv(("Estado",badge("Autorizada","ok")),("Emisor","Dora · establecimiento 001 Quito · punto de emisión 001"),("Enviada a Dora","28 ago 2026 · 12:11 · 2 h después de la venta"),("Autorización del SRI","28 ago 2026 · 12:12"),("Clave de acceso","2808202601179234567800110010010000210901234567813"),("Ambiente","Producción"),("Comprobante enviado","Sí · 28 ago 12:14 · maria.andrade@ejemplo.com"))+row(btn("Reintentar autorización"),btn("Enviar comprobante"),btn("Ver facturación en Dora","EnviosSRI.html",kind="ghost")))),
 card("Ítems", table(["Tipo","Código","Ítem","Cant.","Precio","% dcto.","Descuento","Subtotal","IVA"],[
   ["Servicio","00139",c2("Servicios educativos · Nivel B1","Módulos 7–8 · English for Adults"),"1","$500.00","10%","-$50.00","$450.00","$0.00"],
   ["Servicio","00139",c2("Servicios educativos · Nivel B1+","Módulos 9–10 · English for Adults"),"1","$500.00","10%","-$50.00","$450.00","$0.00"],
   ["Producto","1141",c2("Empower B1 Combo A","ISBN 9781108961516 · descontado del stock Quito"),"1","$40.00","0%","$0.00","$40.00","$0.00"],
   ["Producto","1292",c2("Empower B1+ Combo B","ISBN 9781108961523 · reservado en Quito para el módulo 9"),"1","$40.00","0%","$0.00","$40.00","$0.00"]],wide=2,hide=(1,))
   +totals([("Subtotal","$1,080.00"),("Descuento · 10% referido, dentro del límite del asesor","-$100.00"),("IVA · servicios educativos 0%","$0.00"),("Total","$980.00")])),
 two(card("Pagos", table(["Pago","Monto"],[[c2("Cuota 1 · transferencia · 28 ago 2026","Banco Pichincha · ref. 884512"),"$490.00"],[c2("Cuota 2 · tarjeta de crédito · 27 sep 2026","Visa · lote 0188 · ref. 004512 · aut. 55120"),"$490.00"]])+kv(("Total pagado","$980.00"),("Saldo","$0.00"))+only(COMERCIAL,row(btn("Registrar pago",None,False,kind="ghost")))),
     card("Efecto en la matrícula", kv(("Saldo antes de la factura","$980.00"),("Saldo después","$0.00"),("Módulos habilitados","7 a 10 · 4 matrículas"),("Comisión","Carla M. · 2 niveles Adults virtual · $39.00 · cierre de septiembre"))+table(["Movimiento","Monto"],[[c2("Factura emitida y autorizada","28 ago 2026"),"$980.00"],[c2("Pagos · cuota 1 y cuota 2","28 ago y 27 sep 2026"),"$980.00"],[c2("Nota de crédito","Ninguna emitida"),"—"]]))),
 card("Asiento contable en Dora", table(["Cuenta","Centro de costo","Debe","Haber"],[
   [c2("Cuentas por cobrar · clientes","María Andrade · se cancela con cada cuota"),"Quito","$980.00","$0.00"],
   [c2("Ventas · Servicios educativos Adults B1","servicio 00139 · módulos 7–8"),"Quito · Adults","$0.00","$450.00"],
   [c2("Ventas · Servicios educativos Adults B1+","servicio 00139 · módulos 9–10"),"Quito · Adults","$0.00","$450.00"],
   [c2("Ventas · Libros","productos 1141 y 1292 · descargan el inventario"),"Quito · Libros","$0.00","$80.00"]],wide=0)
   +kv(("Antes","toda la factura iba a una sola cuenta de prestación de servicios y había que sacar otro reporte para saber qué se vendió"),("Ahora","cada servicio y cada libro llega a Dora con su cuenta y su centro de costo")),extra=badge("Detalle por servicio","ok")),
 card("Historial", table(["Fecha","Usuario","Evento"],[["27 sep 17:20","Secretaría","Pago de la cuota 2 · $490 · tarjeta de crédito"],["28 ago 12:14","Sistema","Comprobante PDF + XML enviado a maria.andrade@ejemplo.com"],["28 ago 12:12","Dora","Autorizada por el SRI; asiento registrado con la cuenta de cada servicio"],["28 ago 12:11","Sistema","Enviada a Dora, que la emitió con el número 000021090"],["28 ago 10:11","Carla M.","Factura emitida desde Nueva matrícula (venta multi-módulo, 4 matrículas)"]],wide=2)),
 subtitle="Equivale al registro Invoice de TeamDesk: términos, cliente, montos, pagos, ítems y transacción de la matrícula"),"Detalle de factura")

# 24 Solicitud de descuento
page("SolicitudDescuento.html","Solicitud de descuento",shell("Solicitud de descuento","Nueva matrícula",
 f'<div class="card" style="max-width:640px">'+kv(("Venta","Gabriela Núñez · A2 · módulos 5–6"),("Precio lista","$450"),("Asesor","Carla M."))+form([("Descuento solicitado (%)","42","number",None,True),("Monto resultante","$261.00 · -$189.00","text",None,False,"Automático")])+form([("Motivo","Referido","select",["Referido","Promoción vigente","Convenio empresa","Hermano matriculado","Beneficio cancela 2 módulos","Otro"],True,"Lista cerrada")],1)+form([("Justificación","","textarea",None,True,"Por qué este caso necesita más de 10%")],1)+note("Más de 10% requiere aprobación del Director Comercial. El asesor ve el estado de su solicitud en Notificaciones.","warn")+row(btn("Cancelar","NuevaVenta.html"),btn("Enviar solicitud",None,True))+'</div>',
 subtitle="Reemplaza el campo 'Reason' opcional de TeamDesk"),"Solicitud de descuento")

# 25 Detalle comisión por asesor
def calc_rows(rows):
    """Cálculo paso a paso: [(paso, detalle, monto)]; el último es el total."""
    body="".join(f'<div class="calc-row{" total" if i==len(rows)-1 else ""}"><span class="calc-n">{i+1 if i<len(rows)-1 else "="}</span><div class="calc-txt"><b>{p}</b><small>{d}</small></div><span class="calc-amt">{m}</span></div>' for i,(p,d,m) in enumerate(rows))
    return f'<div class="calc">{body}</div>'
def rangos_tbl(filas): return table(["Rango del mes","Virtual","Presencial","Vigencia"],filas,wide=0)
mi_comision=card("Así se calcula tu comisión de septiembre (se paga en octubre)",
  calc_rows([("24 matrículas válidas · base de 15","Cumpliste la meta, así que tu base baja de 30 a 15. Las 15 primeras del mes, en orden de llegada, no comisionan; desde la 16 sí.","9 sobre la base"),
             ("3 módulos sueltos","Adults virtual $10.14 · Teens presencial $10.00 · Kids presencial $12.00","$32.14"),
             ("6 ventas de niveles","según la tabla de niveles por módulos vendidos, programa y modalidad (detalle abajo)","$163.72"),
             ("One to one","1 programa de 30 horas presencial normal · no suma a la base","$19.80"),
             ("Summer camp y meses anteriores","2 summer camp × $6 · 1 matrícula de agosto cobrada en septiembre × $10","$22.00"),
             ("Bono grupal","Quito y Valle llegaron juntos a la meta del mes","+$100.00"),
             ("Tu comisión","Se paga en octubre, después de que Dirección Comercial y Administración aprueban el período.","$337.66")]),
  extra=badge("Meta cumplida · base 15","ok"))
meta_card=card("Tu base y tu meta", progress(100,"24 matrículas válidas · meta cumplida",CH[0])
  +kv(("Base de Quito","30 matrículas · 15 si cumples la meta"),("Ya pasaste la base","desde la matrícula 16 todo comisiona"),("Una venta más de 2 niveles Adults presencial","+$44.00"),("Una venta más de 1 nivel Adults virtual","+$18.72")))
ventas_asesor=table(["N.º","Venta","Programa · modalidad","Módulos","Tabla","Comisión"],[
  ["1 a 15",c2("Base del mes","del 1 al 12 sep · no comisionan"),"varios","—","base","$0.00"],
  ["16",c2('<a href="Ficha360.html">Sofía Herrera</a>',"001-202603218 · rematrícula"),"Adults · virtual","1","módulo suelto","$10.14"],
  ["17",c2('<a href="DetalleMatricula.html">Valeria Cedeño</a>',"001-202603221"),"Adults · presencial","2","1 nivel","$22.00"],
  ["18",c2('<a href="DetalleMatricula.html">Ana Ruiz (menor)</a>',"001-202603215"),"Kids · presencial","2","1 nivel","$32.00"],
  ["19",c2('<a href="DetalleMatricula.html">Gabriela Núñez</a>',"001-202602863"),"Adults · virtual","4","2 niveles","$39.00"],
  ["20",c2('<a href="DetalleMatricula.html">Tomás Guerrero</a>',"001-202603219"),"Teens · presencial","2","1 nivel","$21.00"],
  ["21",c2('<a href="DetalleMatricula.html">Martín Ortega</a>',"001-202603223"),"Teens · presencial","1","módulo suelto","$10.00"],
  ["22",c2('<a href="DetalleMatricula.html">Lucía Paredes</a>',"001-202603230"),"Adults · virtual","2","1 nivel","$18.72"],
  ["23",c2('<a href="DetalleMatricula.html">Daniel Rosero</a>',"001-202603236"),"Teens · virtual","3","3 módulos","$31.00"],
  ["24",c2('<a href="DetalleMatricula.html">Emma Salazar (menor)</a>',"001-202603241"),"Kids · presencial","1","módulo suelto","$12.00"]],wide=1)
page("DetalleComision.html","Detalle comisión",shell("Mi comisión · Septiembre 2026","Comisiones",
 hero([("Asesor","Carla M. · Quito"),("Período","1 – 30 sep 2026 · se paga en octubre"),("Matrículas válidas","24 · base 15"),("Meta","cumplida"),("Comisión","$337.66"),("Estado","en revisión")],
   btn("Exportar detalle")+btn("Ver reglas de comisión","ReglasComision.html"),
   tag='<span class="hero-code">Carla M.</span>'+badge("Meta cumplida","ok")+badge("En revisión · Dir. Comercial","warn")),
 two(mi_comision, meta_card, ratio="1.3fr 1fr"),
 card("Tus matrículas del mes en orden de llegada", ventas_asesor+kv(("Módulos sueltos","$32.14"),("Niveles","$163.72"),("Fuera de la tabla","one to one $19.80 · summer camp $12.00 · meses anteriores $10.00 · bono $100.00"))),
 two(card("Tu historial", vbars([("Jun",[290]),("Jul",[154]),("Ago",[157]),("Sep",[338])],["Comisión"],h=140)), card("Preguntas frecuentes", li(["¿Qué es la base? Las primeras 30 matrículas del mes en Quito y Valle (12 en Ambato) no comisionan; si cumples la meta, la base baja a la mitad.","¿Cuándo se paga? El mes siguiente, después de que Dirección Comercial y Administración revisan y aprueban el período.","¿Por qué un monto fijo? Cada venta paga según cuántos módulos tiene, el programa y la modalidad; no es un porcentaje.","¿El one to one suma a la base? No: se paga aparte por horas; solo los de menos de 20 horas suman a la base."]))),
 subtitle="Cada paso del cálculo con tus números; sin fórmulas ocultas"),"Mi comisión")

# 26 Reglas de comisión
# ===== Comisiones: tablas reales de Cambridge (R-09 · tabla de cálculo de julio 2026 y videos del proceso) =====
COM_FILAS=["1 nivel (2 módulos)","3 módulos","2 niveles (4 módulos)","5 módulos","3 niveles (6 módulos)","7 módulos","4 niveles (8 módulos)","9 módulos","5 niveles (10 módulos)","11 módulos","6 niveles (12 módulos)","13 módulos"]
COM_NIV={
 "Presencial":{"Preschool":[33,62],"Kids":[32,53,79,109,142,166],"Teens":[21,32,43,55,66,79,90,104,115,134,148],"Adults":[22,33,44,57,68,81,93,107,118,136,151,175]},
 "Virtual":{"Teens":[20,31,42,55,66,79,90.72,106,118,136,150],"Adults":[18.72,28.08,39,48.75,60.84,70.98,84.24,94.77,109.2,122.08,139.78,158.05]},
 "Online":{"Teens y Adults":[16.2,25.38,33.84,44.1,52.92,63,72,84.24,93.6,106.92,116.64,128.7]}}
COM_MOD=[("Presencial","Preschool",12),("Presencial","Kids",12),("Presencial","Teens",10),("Presencial","Adults",10),("Virtual","Teens",10),("Virtual","Adults",10.14),("Online","Teens y Adults",8.10)]
COM_O2O=[20,30,40,45,50,60,70,80,90]
COM_O2O_V={"Presencial normal":[13.2,19.8,26.4,29.7,41.25,49.5,57.75,66,89.1],"Presencial preparatoria":[14.4,21.6,28.8,32.4,45,54,63,72,97.2],"Virtual normal":[11.6,17.4,23.2,26.1,36.25,43.5,50.75,58,78.3],"Virtual preparatoria":[12.96,19.44,25.92,29.16,40.5,48.6,56.7,64.8,87.48]}
def _m(v): return f"${v:,.2f}" if v is not None else "—"
def com_niveles_tbl(mod):
    progs=COM_NIV[mod]; n=max(len(v) for v in progs.values())
    return table(["Módulos vendidos en la venta"]+list(progs),[[COM_FILAS[i]]+[_m(v[i]) if i<len(v) else "—" for v in progs.values()] for i in range(n)],wide=0)
# ===== Simulador de comisiones (datos ficticios en orden de llegada; misma regla que Reglas de comisión y assets/simulador.js) =====
import random as _rnd
SIM_BASE={"Quito":30,"Valle":30,"Ambato":12}
def _sim_rand_sale(r):
    k=r.random()
    if k<0.3:
        mod,prog,_=r.choice(COM_MOD); return ["m",mod,prog,1]
    mod=r.choice(["Presencial","Presencial","Virtual","Online"]); prog=r.choice(list(COM_NIV[mod])); n=len(COM_NIV[mod][prog])
    return ["n",mod,prog,2+r.choice([o for o in (0,0,0,1,2,2,4) if o<n])]
def _sim_fill(r,n): return [_sim_rand_sale(r) for _ in range(n)]
_r=_rnd.Random(11)
SIM_DATA={
 "Septiembre 2026":[
  {"asesor":"Carla M.","sede":"Quito","meta":True,"bono":True,"ventas":_sim_fill(_r,15)+[["m","Virtual","Adults",1],["n","Presencial","Adults",2],["n","Presencial","Kids",2],["n","Virtual","Adults",4],["n","Presencial","Teens",2],["m","Presencial","Teens",1],["n","Virtual","Adults",2],["n","Virtual","Teens",3],["m","Presencial","Kids",1],["o","Presencial normal",30],["s"],["s"],["a"]]},
  {"asesor":"Diego R.","sede":"Valle","meta":False,"bono":True,"ventas":_sim_fill(_r,25)+[["o","Virtual normal",30],["o","Presencial preparatoria",20],["s"],["a"]]},
  {"asesor":"Sofía L.","sede":"Ambato","meta":True,"bono":False,"ventas":_sim_fill(_r,6)+[["n","Presencial","Kids",2],["n","Presencial","Teens",2],["m","Presencial","Preschool",1],["n","Online","Teens y Adults",2],["n","Presencial","Adults",4],["m","Presencial","Kids",1],["n","Presencial","Teens",3],["n","Virtual","Adults",2],["o","Presencial preparatoria",40],["s"],["s"]]}],
 "Agosto 2026":[
  {"asesor":"Carla M.","sede":"Quito","meta":False,"bono":False,"ventas":_sim_fill(_r,34)+[["o","Virtual normal",40],["s"],["a"],["a"]]},
  {"asesor":"Diego R.","sede":"Valle","meta":True,"bono":False,"ventas":_sim_fill(_r,22)+[["s"],["s"],["s"]]},
  {"asesor":"Sofía L.","sede":"Ambato","meta":False,"bono":False,"ventas":_sim_fill(_r,16)+[["o","Presencial normal",30]]}],
 "Julio 2026":[
  {"asesor":"Carla M.","sede":"Quito","meta":False,"bono":True,"ventas":_sim_fill(_r,26)+[["o","Presencial normal",45],["s"],["s"],["s"],["s"]]},
  {"asesor":"Diego R.","sede":"Valle","meta":True,"bono":True,"ventas":_sim_fill(_r,21)+[["a"]]},
  {"asesor":"Sofía L.","sede":"Ambato","meta":True,"bono":False,"ventas":_sim_fill(_r,11)+[["s"]]}]}
SIM_DEF={"baseQV":30,"baseA":12,"metaPct":50,"ajNiv":0,"ajMod":0,"bono":100,"summer":6,"ant":10}
def sim_calc(a, p=SIM_DEF):
    base0=p["baseA"] if a["sede"]=="Ambato" else p["baseQV"]
    base=int(round(base0*(p["metaPct"]/100))) if a["meta"] else base0
    valid=0; tot=0.0; sobre=0
    for v in a["ventas"]:
        t=v[0]
        if t in ("m","n"):
            valid+=1
            if valid<=base: continue
            sobre+=1
            if t=="m": tot+=next(c for m,pr,c in COM_MOD if m==v[1] and pr==v[2])*(1+p["ajMod"]/100)
            else: tot+=COM_NIV[v[1]][v[2]][v[3]-2]*(1+p["ajNiv"]/100)
        elif t=="o": tot+=COM_O2O_V[v[1]][COM_O2O.index(v[2])]
        elif t=="s": tot+=p["summer"]
        elif t=="a": tot+=p["ant"]
    if a["bono"]: tot+=p["bono"]
    return {"valid":valid,"base":base,"sobre":sobre,"tot":round(tot+1e-9,2)}
def simulador_panel():
    import json as _j
    data=_j.dumps({"niv":COM_NIV,"mod":[[m,p,c] for m,p,c in COM_MOD],"o2oH":COM_O2O,"o2o":COM_O2O_V,"data":SIM_DATA,"def":SIM_DEF},ensure_ascii=False)
    per=list(SIM_DATA)[0]; rows=[]
    for i,a in enumerate(SIM_DATA[per]):
        c=sim_calc(a)
        rows.append([c2(a["asesor"],a["sede"]),f'<span data-s="{i}-valid">{c["valid"]}</span>',f'<span data-s="{i}-base">{c["base"]}</span>',f'<span data-s="{i}-sobre">{c["sobre"]}</span>',f'<span data-s="{i}-vig">${c["tot"]:,.2f}</span>',f'<span data-s="{i}-sim">${c["tot"]:,.2f}</span>',f'<span data-s="{i}-dif">$0.00</span>'])
    def num(lbl,key,val,hint,step="1"):
        return f'<label class="field" style="width:170px">{lbl}<input type="number" class="ctl" data-p="{key}" value="{val}" step="{step}"><span class="field-hint">{hint}</span></label>'
    tv=sum(sim_calc(a)["tot"] for a in SIM_DATA[per])
    return (f'<div data-sim><script type="application/json" class="sim-data">{data}</script>'
      +card("Qué quieres probar",'<div class="filters sim-params">'
        +f'<label class="field" style="width:170px">Período<select class="ctl" data-p="per">{"".join(f"<option>{k}</option>" for k in SIM_DATA)}</select><span class="field-hint">matrículas en orden de llegada</span></label>'
        +num("Base Quito y Valle","baseQV",30,"vigente: 30")+num("Base Ambato","baseA",12,"vigente: 12")+num("Base con meta (%)","metaPct",50,"vigente: 50 %")
        +num("Ajuste a niveles (%)","ajNiv",0,"0 = tabla vigente")+num("Ajuste a módulos (%)","ajMod",0,"0 = tabla vigente")+num("Bono grupal ($)","bono",100,"vigente: $100")
        +num("Summer camp ($)","summer",6,"vigente: $6")+num("Meses anteriores ($)","ant",10,"vigente: $10")
        +'</div>'+row('<button type="button" class="btn btn-ghost" data-sim-reset>Restablecer valores vigentes</button>'))
      +kpis([("Total con las tablas vigentes",f'<span data-s="tv">${tv:,.2f}</span>',"período elegido"),("Total con tus cambios",f'<span data-s="ts">${tv:,.2f}</span>',"se recalcula al cambiar un valor"),("Diferencia",f'<span data-s="td">$0.00</span>',f'<span data-s="tdp">sin cambios</span>')])
      +card("Resultado por asesor",table(["Asesor","Matrículas válidas","Base","Sobre la base","Tablas vigentes","Con tus cambios","Diferencia"],rows,wide=0)
        +kv(("No se guarda nada","el simulador solo sirve para decidir; para aplicar un cambio, edita la tabla en su pestaña (queda en el audit log)"),("Fuera de la base","one to one de 20 horas o más, summer camp, meses anteriores y bono grupal se pagan aparte de la base")))
      +'<script src="assets/simulador.js"></script></div>')

reglas_com=shell("Reglas de comisión","Comisiones",
 only("ADM,GER,DIR",kv(("Quién configura","Administración (Estefanía) · los asesores solo consultan sus comisiones y las exportan a Excel"),("Modelo","montos fijos por venta según módulos vendidos, programa y modalidad; nunca porcentajes (salvo la Dirección Comercial, que cobra sobre el crecimiento)"),("Fuente","R-09 · tabla de cálculo de comisiones de julio 2026 y videos del proceso"),("Cuándo se paga","el mes siguiente: en octubre se pagan las matrículas nuevas de septiembre"))),
 tabs(["Niveles por venta","Módulo suelto","One to one por horas","Base y bonos","Dirección Comercial","Simulador"],"Niveles por venta",maxvis=5,panels={
  "Niveles por venta": seg(["Presencial y híbrido","Virtual","Online"],[com_niveles_tbl("Presencial"),com_niveles_tbl("Virtual"),com_niveles_tbl("Online")],label="Modalidad")
     +kv(("Cómo se lee","una venta de 2 niveles de Adults presencial paga $44.00; el monto depende de cuántos módulos tiene esa venta, no del total del mes"),("Business corporativo","no comisiona en esta tabla"),("Cuenca","lleva su propio cálculo"))+only("ADM,GER,DIR",row(btn("Editar tabla"))),
  "Módulo suelto": table(["Modalidad","Programa","Comisión por matrícula de 1 módulo"],[[a,b,_m(c)] for a,b,c in COM_MOD],wide=0)
     +kv(("Cuenta separada","cada venta de un solo módulo se paga aparte, por encima de la base"),("Menos de 20 horas","las ventas de one to one de menos de 20 horas se cuentan aquí y suman a la base"))+only("ADM,GER,DIR",row(btn("Editar tabla"))),
  "One to one por horas": table(["Horas vendidas"]+list(COM_O2O_V),[[f"{h} h"]+[_m(v[i]) for v in COM_O2O_V.values()] for i,h in enumerate(COM_O2O)],wide=0)
     +kv(("No suma a la base","el one to one se paga aparte, por programa vendido"),("Preparatoria","programas de preparación para exámenes internacionales"))+only("ADM,GER,DIR",row(btn("Editar tabla"))),
  "Base y bonos": table(["Regla","Quito","Valle de los Chillos","Ambato"],[
       [c2("Base sin comisión","primeras matrículas del mes, en orden de llegada, contando módulos y niveles"),"30","30","12"],
       [c2("Base si el asesor cumple la meta","la base baja a la mitad"),"15","15","6"],
       [c2("Bono grupal","si Quito y Valle llegan juntos a la meta del mes"),"$100 por asesor","$100 por asesor","—"],
       [c2("Summer camp","por matrícula"),"$6","$6","$6"],
       [c2("Matrículas de meses anteriores","cobradas en este mes"),"$10 c/u","$10 c/u","$10 c/u"]],wide=0)
     +kv(("Fórmula del mes","módulos sobre la base × su monto + niveles según la tabla + one to one + summer camp + meses anteriores + bono grupal"),("Cruce de control","la plataforma compara sus matrículas con el reporte comercial; las que no cruzan se revisan una por una antes de aprobar"))+only("ADM,GER,DIR",row(btn("Editar tabla"))),
  "Dirección Comercial": kv(("Base comercial","ingreso por matrículas nuevas del mismo mes, promedio de los últimos tres años, por sede"),("Se paga sobre","el excedente: venta real del mes − base comercial; no sobre la venta total"),("Sin crecimiento","no hay comisión"))
     +table(["Crecimiento sobre la base","Comisión sobre el excedente"],[["0 % a 4.99 %","sin comisión"],["5 % a 9.99 %","1 %"],["10 % a 14.99 %","2 %"],["15 % a 19.99 %","3 %"],["20 % o más","4 % · máximo"]],wide=0)
     +table(["Sede","Base comercial","Venta real","Crecimiento","Excedente","Comisión"],[["Quito","$15,000","$25,880","73 %","$10,880","$435.20"],["Valle","$9,500","$11,200","18 %","$1,700",c2("$51.00","3 %")],["Ambato","$5,200","$5,050","−3 %","$0","$0.00"]],wide=0),
  "Simulador": simulador_panel(),
 }),
 subtitle="Montos fijos por venta según módulos, programa y modalidad; cada cambio queda en el audit log")
page("ReglasComision.html","Reglas de comisión",reglas_com,"Reglas de comisión")

# 27 Inventario
page("Inventario.html","Inventario",shell("Inventario de libros","Inventario",
 filters(search("Buscar","Título o nivel",w="240px"),sel("Programa",["Todos","Adults","Teens","Kids"],w="130px"),sel("Estado",["Todos","Negativo","Bajo mínimo","OK"],w="150px"),actions=btn("Nuevo pedido a proveedor","NuevoPedido.html",True)+btn("Recibir pedido","RecepcionPedido.html")),
 kpis([("Ítems en la lista",agg("count","stock"),"según filtros"),("Con stock negativo",agg("count:Estado=Negativo","stock"),"requieren pedido"),("Bajo mínimo",agg("count:Estado=Bajo mínimo","stock"),"pedir pronto"),("Comprometidos",agg("sum:Comprometido","stock","int"),"reservados en matrículas"),("Códigos de activación pendientes",agg("sum:Códigos pendientes","stock","int"),"comprados, sin asignar")]),
 table(["Producto","Programa","Nivel","Stock por sede","Comprometido","Códigos pendientes","Estado","Acción"],[
  [c2("Empower B1+ Intermediate Combo B (digital pack)","Cód. 1141 · ISBN 9781108961523 · Adults B1+"),"Adults","B1+",c2("4 / -2 / 1","Quito / Valle / Ambato"),"5","1",badge("Negativo","bad"),'<a href="NuevoPedido.html">Pedir 6</a>'],
  [c2("Super Minds 2Ed Level 3 WB with Digital Pack","Cód. 1293 · ISBN 9781108909303 · Kids Kids 2"),"Kids","Kids 2",c2("0 / 3 / -1","Quito / Valle / Ambato"),"4","0",badge("Negativo","bad"),'<a href="NuevoPedido.html">Pedir 4</a>'],
  [c2("Prepare 3 SB with eBook 2E","Cód. 1115 · ISBN 9781009029780 · Teens A2"),"Teens","A2",c2("8 / 2 / 5","Quito / Valle / Ambato"),"3","0",badge("OK","ok"),'—'],
  [c2("Empower A1 Starter SB with digital pack","Cód. 1132 · ISBN 9781108961691 · Adults A1"),"Adults","A1",c2("2 / 1 / 0","Quito / Valle / Ambato"),"6","2",badge("Bajo mínimo","warn"),'<a href="NuevoPedido.html">Pedir 5</a>'],
  [c2("Four Corners 2ED L4 ESB with DP","Cód. 1271 · ISBN 9781009293891 · Adults B2"),"Adults","B2",c2("6 / 4 / 2","Quito / Valle / Ambato"),"2","0",badge("OK","ok"),'—'],
  [c2("Super Minds 2Ed Level 3 SB with eBook","Cód. 1292 · ISBN 9781108812276 · Kids Kids 2"),"Kids","Kids 2",c2("3 / 0 / -2","Quito / Valle / Ambato"),"4","0",badge("Negativo","bad"),'<a href="NuevoPedido.html">Pedir 6</a>'],
  [c2("Prepare 3 WB with Digital Pack 2E","Cód. 1116 · ISBN 9781009030502 · Teens A2"),"Teens","A2",c2("1 / 1 / 1","Quito / Valle / Ambato"),"6","10",badge("Bajo mínimo","warn"),'<a href="NuevoPedido.html">Pedir 4</a>'],
  [c2("Libreta Superpower","Cód. 1999 · ISBN — · — —"),"—","—",c2("25 / 10 / 8","Quito / Valle / Ambato"),"0","—",badge("OK","ok"),'—']],hide=(1,2),wide=0,tid="stock"),
 card("Lista de compra de esta semana", table(["Libro","Sede","Stock","Vendidos sin stock","A comprar"],[
   [c2("Empower B1+ Intermediate Combo B (digital pack)","Cód. 1141 · Adults B1+"),"Valle","-2","2","6"],
   [c2("Super Minds 2Ed Level 3 WB with Digital Pack","Cód. 1293 · Kids 2"),"Ambato","-1","1","4"],
   [c2("Super Minds 2Ed Level 3 SB with eBook","Cód. 1292 · Kids 2"),"Ambato","-2","2","6"]],sede=1,hide=(1,),wide=0)
   +kv(("Qué significa el negativo","libros ya vendidos (en línea o en matrícula) que todavía no están en la sede: es lo que hay que comprar"),("Cuándo se compra","los viernes, a Books & Bits"),("Total","16 libros · 3 títulos"))
   +row(btn("Crear pedido con esta lista",None,True),btn("Recibir pedido","RecepcionPedido.html",kind="ghost")),extra=badge("Se arma sola desde los negativos","navy")),
 two(card("Correo diario de stock negativo", kv(("Se envía","todos los días a las 07:00"),("Destinatarios","Secretaría de cada sede, Administración de sucursal y Gerencia"),("Incluye","ítems con stock negativo y bajo mínimo por sede, pedidos en camino y códigos digitales sin asignar"),("Último envío",sv("Hoy 07:00 · 3 negativos · 4 bajo mínimo","Hoy 07:00 · 0 negativos · 2 bajo mínimo","Hoy 07:00 · 1 negativo · 1 bajo mínimo","Hoy 07:00 · 2 negativos · 1 bajo mínimo")),("Si no hay novedades","no se envía nada"))+row(btn("Enviar resumen ahora",None,True),btn("Editar destinatarios y hora")),extra=badge("Activo","ok")),
     card("Últimos envíos", table(["Fecha","Negativos","Bajo mínimo","Enviado a","Estado"],[["Hoy 07:00","3","4","5 personas",badge("Enviado","ok")],["Ayer 07:00","2","4","5 personas",badge("Enviado","ok")],["10 oct 07:00","0","3","5 personas",badge("Enviado","ok")],["09 oct","0","0","—",badge("Sin novedades","neutral")]]))),
 card("Activos fijos por sede", filters(sel("Categoría",["Todas","Equipos de cómputo","Mobiliario","Audio y video","Climatización"],w="180px"),sel("Estado",["Todos","En uso","En traspaso","Dado de baja"],w="150px"),actions=btn("Nueva solicitud de activo",None,True)+btn("Registrar traspaso"))
   +table(["Código","Activo","Sede","Categoría","Custodio","Valor","Estado"],[
    [c2('<span class="mono">EQ.01.ACCO.000014</span>',"12 mar 2026 · acta A.E.R. 00031"),c2("Laptop 14'' · 16 GB","Quito · Coord. Académica"),"Quito","Equipos de cómputo","Coord. Académica Quito","$980.00",badge("En uso","ok")],
    [c2('<span class="mono">MB.02.ACCO.000112</span>',"5 ene 2025"),c2("Mesa de trabajo 6 puestos","Valle · aula C-3 · Administración"),"Valle","Mobiliario","Administración Valle","$320.00",badge("En uso","ok")],
    [c2('<span class="mono">AV.03.ACCO.000027</span>',"20 jun 2026 · acta C.T.I. 00007"),c2("Proyector 3500 lm","Ambato · aula A-1 · Coord. Académica"),"Ambato","Audio y video","Coord. Académica Ambato","$640.00",badge("En traspaso · desde Quito","warn")],
    [c2('<span class="mono">EQ.01.ACCO.000009</span>',"2 feb 2023"),c2("Tablet reloj de asistencia","Quito · recepción · CAMB-CLOCK"),"Quito","Equipos de cómputo","Recepción Quito","$210.00",badge("En uso","ok")],
    [c2('<span class="mono">CL.04.ACCO.000003</span>',"9 sep 2021 · vida útil cumplida"),c2("Aire acondicionado 18000 BTU","Quito · aula Q-4 · Administración"),"Quito","Climatización","Administración Quito","$0.00",badge("Dado de baja","neutral")]],sede=2,hide=(2,3,4),wide=1)
   +flow(["Solicitud de activo","Aprobación de Gerencia","2 o 3 cotizaciones · cuadro comparativo","Orden de compra","Acta de entrega y recepción","Factura y registro contable","Inventario · código, ubicación, custodio","Etiqueta y asignación"],horizontal=False)
   +kv(("Traspaso entre sedes","acta de traspaso interno con fecha de salida, fecha de ingreso, nueva ubicación y custodio"),("Baja","al cumplir la vida útil o por daño, con informe y aprobación de Gerencia")),
   extra=badge("Propuesta · fuera del alcance del contrato actual")),
 card("Mercadería", filters(sel("Período",["Este mes","Mes anterior","Este año"],w="140px",col=False),actions=btn("Nueva venta de mercadería","VentaMercaderia.html",True))+table(["Producto","Sede","Existencias","Vendidas en el mes","Importe vendido"],[["Tomatodo Cambridge","Quito","18","11","$132"],["Tomatodo Cambridge","Valle","6","7","$84"],["Camiseta Summer Camp","Quito","4","9","$135"],["Cuaderno Cambridge","Cuenca","0","5","$22.50"],["Peluche Cambridge","Quito","19","2","$30"],["Gift card de referidos","Quito","14","3","$0"],["Gift card de referidos","Ambato","6","1","$0"]],sede=1)
   +kv(("Un solo inventario","libros, mercadería y gift cards se controlan aquí; ya no hay tablas aparte"),("Entradas y salidas","cada venta, regalo o entrega descuenta el stock de la sede y deja el movimiento"),("Cambio de modalidad o de libro","el libro físico devuelto vuelve solo al stock y la licencia sale; nadie ajusta a mano"),("Conteo físico","la diferencia se registra como ajuste con motivo"))),
 subtitle="Stock por sede con alertas; el resumen de stock negativo llega por correo cada mañana"),"Inventario de libros")

# 28 Movimientos
page("Movimientos.html","Movimientos",shell("Movimientos y pedidos","Movimientos y pedidos",
 tabs(["Ingresos de proveedor","Movimientos","Pedidos a proveedor","Códigos de activación","Notas de crédito"],"Ingresos de proveedor",{
  "Ingresos de proveedor": filters(search("Buscar","Nº de factura del proveedor",w="220px"),sel("Proveedor",["Todos","Books & Bits","Otro"],w="150px"),sel("Estado",["Todos","Recibido","Con pendientes"],w="150px"),dates(),actions=btn("Recibir pedido","RecepcionPedido.html",True))+table(["Ingreso","Proveedor","Sede","Ítems y total","Pendientes","Estado"],[
     [c2("IM202610-02","04 oct · factura 000815787 · Books & Bits · Valle"),"Books & Bits","Valle",c2("4 ítems · $145.30","Comprobante: comprobante_2026-10-04.pdf"),c2("0 libros · 0 códigos","pendientes de entrega"),badge("Recibido","ok")],
     [c2("IM202610-01","01 oct · factura 000814675 · Books & Bits · Valle"),"Books & Bits","Valle",c2("14 ítems · $456.71","Comprobante: comprobante_2026-10-01.pdf"),c2("0 libros · 0 códigos","pendientes de entrega"),badge("Recibido","ok")],
     [c2("IM202609-12","30 sep · factura 000813312 · Books & Bits · Quito"),"Books & Bits","Quito",c2("22 ítems · $772.29","Comprobante: comprobante_2026-09-30.pdf"),c2("0 libros · 0 códigos","pendientes de entrega"),badge("Recibido","ok")],
     [c2("IM202609-11","30 sep · factura Anulación 002-002-000020971 · Books & Bits · Quito"),"Books & Bits","Quito",c2("1 ítems · $85.00","sin comprobante"),c2("1 libros · 0 códigos","pendientes de entrega"),badge("Con pendientes","warn")],
     [c2("IM202609-10","25 sep · factura Libretas Superpower · Otro · Ambato"),"Otro","Ambato",c2("10 ítems · $79.92","sin comprobante"),c2("10 libros · 0 códigos","pendientes de entrega"),badge("Con pendientes","warn")],
     [c2("IM202609-09","24 sep · factura 000809715 · Books & Bits · Ambato"),"Books & Bits","Ambato",c2("9 ítems · $333.03","Comprobante: comprobante_2026-09-24.pdf"),c2("0 libros · 0 códigos","pendientes de entrega"),badge("Recibido","ok")]],sede=2,hide=(1,2),wide=0)
     +card("Detalle del ingreso IM202610-01", kv(("Fecha","1 oct 2026"),("Proveedor","Books & Bits"),("Factura","000814675"),("Subtotal","$456.71"),("Descuento","$0.00"),("Total","$456.71"),("Comprobante","comprobante_books_and_bits_2026-10-01.pdf"))+table(["Código","ISBN","Ítem","Cantidad","Precio","Subtotal"],[["1115","9781009029780","Prepare 3 SB with eBook 2E","3","$34.89","$104.67"],["1116","9781009030502","Prepare 3 WB with Digital Pack 2E","3","$20.03","$60.09"],["1132","9781108961691","Empower A1 Starter SB with digital pack 2nd Ed","1","$62.15","$62.15"],["1141","9781108961523","Empower B1+ Intermediate Combo B with digital pack","1","$35.98","$35.98"],["1292","9781108812276","Super Minds 2Ed Level 3 SB with eBook","1","$31.37","$31.37"],["1271","9781009293891","Four Corners 2ED L4 ESB with DP","2","$35.46","$70.92"]],wide=2)+kv(("Ítems","14"),("Total","$456.71"))+note("Equivale a 'Inventory Management' de TeamDesk: cada ingreso del proveedor con su factura, comprobante de pago, ítems por ISBN y los libros o códigos que quedaron pendientes de entrega.")),
  "Movimientos": filters(search("Buscar","Libro, factura o pedido",w="220px"),sel("Tipo",["Todos","Ingreso","Salida","Traslado","Devolución"],w="140px"),sel("Usuario",["Todos","Carla M.","Secretaría","Diego R."],w="140px"),sel("Período",["Todo el período"]+PERIODOS,w="150px",col="@Fecha"),actions=btn("Registrar movimiento",None,True)+btn("Exportar"))+table(["Fecha","Tipo","Libro","Cantidad","Sede","Vinculado a","Usuario"],[["04 oct","Salida","Adults B1 Student Book","1","Quito","Factura #1234","Carla M."],["03 oct","Ingreso","Kids 2 Workbook","8","Valle","Pedido #P-040","Secretaría"],["02 oct","Devolución","Teens A2 Student Book","1","Ambato","NC-07","Secretaría"],["01 oct","Traslado","Adults B1 Student Book","3","Quito → Valle","—","Secretaría"],["30 sep","Salida","Adults B2 Student Book","1","Quito","Factura #1240","Carla M."],["29 sep","Salida","Teens A2 Student Book","2","Ambato","Factura #1238","Diego R."],["25 sep","Ingreso","Adults A1 Student Book","10","Quito","Pedido #P-039","Secretaría"]],sede=4)
    +two(form(title="Ingreso o salida manual",fields=[("Fecha","2026-12-10","date",None,True),("Acción","Salida","select",["Ingreso","Salida"],True),("Proveedor","","text",None,False,"solo en ingresos"),("Comisión (%)","","number",None,False,"si el proveedor la aplica"),("Notas","Factura No. 001-001-000004512","textarea",None,True,"número de factura o motivo del movimiento"),"Documento (archivo)"],cols=2)
        +table(["Ítem","Cantidad","Precio","Subtotal"],[[c2("Gift Card Diners Club","no es libro: no lleva código de activación"),"1","$20.00","$20.00"],[c2("Empower A1 Starter SB with digital pack","ISBN 9781108961691 · con código de activación"),"2","$85.00","$170.00"]],wide=0)
        +row(btn("Registrar movimiento",None,True)),
      card("Cómo queda el movimiento",kv(("Número","se asigna solo, con año, mes y secuencia: IM202612-10"),("Totales","subtotal, descuento, impuesto y total, calculados de los ítems"),("Ítems","cualquier producto del catálogo: libros, licencias, tarjetas de regalo y material"),("Códigos de activación","si el ítem es una licencia, sus códigos se cargan en el mismo movimiento"),("Libros pendientes","cuántos libros del movimiento faltan por recibir o entregar"),("Auditoría","quién lo creó y quién lo modificó, con fecha y hora"),("Cuándo se usa","solo para lo que no entra por un pedido al proveedor ni sale por una factura o una entrega: ajustes, obsequios y bajas")))),
  "Pedidos a proveedor": table(["Pedido","Proveedor","Ítems","Total","Fecha","Estado","Acción"],[["#P-041","Books & Bits","12","$480","02 oct",badge("En camino","navy"),'<a href="RecepcionPedido.html">Recibir</a>'],["#P-040","Books & Bits","8","$320","25 sep",badge("Recibido","ok"),"—"],["#P-039","Books & Bits","20","$800","10 sep",badge("Recibido","ok"),"—"]])+
     two(card("Registrar ingreso", form(["Pedido","Cantidad recibida"])+row(btn("Registrar ingreso",None,True))), card("Forecast de libros (noviembre)", table(["Libro","Cursos por abrir","Cupo","Necesarios","Stock","Pedir"],[["Adults B1 Student Book","2","30","30","3","27"],["Kids 2 Workbook","1","10","10","2","8"],["Teens A2","1","10","10","15","0"]])+note("Cursos que abren el próximo mes × cupo = libros necesarios por sede."))),
  "Códigos de activación": filters(sel("Estado",["Todos","Disponible","Asignado","Vencido"],w="140px"),sel("Producto",["Todos","Empower B1+ digital pack","Prepare 3 WB Digital Pack","Empower A1 digital pack"],w="240px"),actions=btn("Asignar código",None,True))+table(["Producto","ISBN","Código","Ingreso","Sede","Estudiante","Estado"],[["Empower B1+ digital pack","9781108961523","EMP-B1-7K2Q-••••","IM202610-01","Valle","María Andrade",badge("Asignado","ok")],["Prepare 3 WB Digital Pack","9781009030502","PRE-3W-91XA-••••","IM202610-01","Valle","—",badge("Disponible")],["Prepare 3 WB Digital Pack","9781009030502","PRE-3W-91XB-••••","IM202610-01","Valle","—",badge("Disponible")],["Empower A1 digital pack","9781108961691","EMP-A1-22QD-••••","IM202609-12","Quito","—",badge("Disponible")],["Empower A1 digital pack","9781108961691","EMP-A1-18ZZ-••••","IM202508-03","Quito","—",badge("Vencido","bad")]],sede=4)+note("Reemplaza 'Purchased Book Codes' y 'Pending codes' de TeamDesk: el código entra con el ingreso del proveedor y se asigna al estudiante al entregar el material."),
  "Notas de crédito": table(["Nota","Factura origen","Estudiante","Causal","Monto","Fecha","Estado"],[["NC-07","#1234","María Andrade","Devolución","$45","02 oct","Aplicada"],["NC-06","#1180","Juan Pérez","Cambio de módulo","$50","20 sep","Aplicada"],["NC-05","#1102","Ana Ruiz","Devolución","$45","05 sep","Pendiente"]])+row(btn("Nueva nota de crédito",None,True),btn("Ver facturas","Facturas.html")),
 }),
 subtitle="Entradas, salidas y devoluciones vinculadas a cursos y facturas"),"Movimientos de inventario")

guardados=[("Estudiantes nuevos por mes","Cuántos entraron, por sede y asesor","Dirección Comercial · cada lunes","New Students Report"),
           ("Quiénes deben dinero","Facturas con saldo y días de atraso","Secretaría · diario","Matrículas con saldos · Saldos negativos"),
           ("Facturación del mes","Facturas, pagos, notas de crédito y XML por sede","Contabilidad · fin de mes","Today's Invoices · Download XML Files · List of Payments"),
           ("Facturas sin autorizar o sin enviar","Estado SRI y comprobantes pendientes","Secretaría · diario","sin enviar"),
           ("Ventas por asesor","Niveles vendidos vs meta y comisión","Dirección Comercial · fin de mes","Commissions Report · Sales Summary"),
           ("Descuentos por asesor","% promedio, monto, motivos y aprobaciones","Dirección Comercial · semanal","Discount (campo Reason de Invoice)"),
           ("Este mes vs el anterior","Ventas, matrículas y cobros comparados","Gerencia · fin de mes","Current Month vs Last Month"),
           ("Cursos terminados sin calificar","Bloquean certificados y rematrícula","Coordinación · semanal","Finished courses with ungraded students"),
           ("Horas y pago por profesor","Sesiones confirmadas y payment sheet","Coordinación · fin de mes","Teachers payment sheet"),
           ("Libros que faltan","Stock por sede y pedidos en camino","Secretaría · semanal","Inventory Management"),
           ("Compras por proveedor","Ingresos, egresos y notas de crédito","Administración · mensual","Product revenue query"),
           ("Reporte anual por sede","Estudiantes, matrículas, ingresos y retención del año","Gerencia · anual","INFO REPORTE ANUAL 2023 / 2024"),
           ("Aprobación vs pérdida de niveles","Aprobados y reprobados por módulo, profesor y sede","Coordinación · al cerrar cada módulo","Aprobación VS Pérdida de niveles"),
           ("Inscripciones: este año vs el anterior","Matrículas nuevas mes a mes comparadas","Gerencia · mensual","Inscripciones Año Actual / Año Pasado · Now vs Then"),
           ("Asistentes por fecha","Quiénes asistieron cada día, por curso y sede","Coordinación · diario","Total Attendees by [Date]"),
           ("Caja del día y pagos","Cobros por método y recibos","Secretaría · diario","1. Cash · List of Payments"),
           ("Cartera por cuotas","Cuotas vencidas y por vencer con seguimiento","Secretaría · semanal","Portfolio (Expired / Unexpired)")]
REP_COMERCIALES={"Quiénes deben dinero","Facturación del mes","Facturas sin autorizar o sin enviar","Ventas por asesor","Descuentos por asesor","Este mes vs el anterior","Reporte anual por sede","Caja del día y pagos","Cartera por cuotas","Estudiantes nuevos por mes","Inscripciones: este año vs el anterior","Compras por proveedor"}
def _rep_rl(t): return ' data-roles="ADM,GER,DIR,SUC"' if t in REP_COMERCIALES else ""
saved_cards="".join(f'<a class="saved" href="ConstructorReportes.html"{_rep_rl(t)}><b>{t}</b><small>{d}</small><span class="saved-meta">{ico("user","nav-ico")} {u}</span><span class="saved-old">Antes en TeamDesk: {o}</span></a>' for t,d,u,o in guardados)
page("ConstructorReportes.html","Reportes self-service",shell("Arma tu reporte","Reportes",
 rep_tabs("Reportes self-service"),
 card("", step(1,"¿Qué quieres saber?",picker_areas(PREG_AREAS,(0,0)),"Elige una pregunta; no necesitas saber nombres de tablas ni columnas")
  +step(2,"¿De cuándo y de dónde?",'<div class="pill-row"><span>Período</span>'+pills(["Este mes","Mes pasado","Últimos 3 meses","Este año","Elegir fechas…"],0)+'</div><div class="pill-row"><span>Sede</span>'+pills(["Todas","Quito","Valle","Ambato"],0)+'</div>')
  +step(3,"¿Cómo lo quieres ver?",'<div class="pill-row"><span>Vista</span>'+pills(["Por mes","Por sede","Por asesor","Lista de estudiantes"],0)+'</div><div class="pill-row"><span>Agregar</span>'+pills(["Teléfono de contacto","Asesor","Programa y nivel","Saldo"],[1],multi=True)+'</div>',"Puedes cambiarlo después sin volver a empezar")
  +row('<button type="button" class="btn btn-primary" data-rep-run>Ver resultado</button>',btn("Guardar como reporte"))),
 card("Resultado · Estudiantes nuevos · este mes · todas las sedes",
   '<div data-rep-body><p class="plain">Este mes entraron <b>52 estudiantes nuevos</b>: 28 en Quito, 15 en Valle y 9 en Ambato. Es <b>8% más</b> que el mes pasado.'+only("ADM,GER,DIR,SUC",' Carla M. trajo 21, Diego R. 17 y Sofía L. 14.',True)+'</p>'
   +two(vbars([("Ago",[32,18,11]),("Sep",[40,22,14]),("Oct",[28,15,9])],["Quito","Valle","Ambato"],h=160),
        table(["Mes","Quito","Valle","Ambato","Total"],[["Agosto","32","18","11","61"],["Septiembre","40","22","14","76"],["Octubre (en curso)","28","15","9","52"]]))+'</div>'
   +row(btn("Exportar Excel"),btn("Exportar PDF"),btn("Enviar por correo"),btn("Ver la lista de estudiantes","Estudiantes.html"))),
 card("Reportes guardados", '<div class="saved-grid">'+saved_cards+'</div>',extra=btn("Nuevo reporte","ConstructorReportes.html")),
 '<script src="assets/reportes.js"></script>',
 subtitle="Pregunta en tus palabras, elige período y sede, y listo"),"Arma tu reporte")

# 30 Dashboard ejecutivo
def dash_lines(labels, series, h=250, W=600):
    """Líneas con área suave, rejilla discreta y etiqueta directa (nombre y valor) al final de cada serie."""
    mx=max(v for vs in series.values() for v in vs); top=(int(mx/5)+1)*5; n=len(labels)
    x0,x1,y0,y1=34,W-78,h-26,12; xs=[x0+i*(x1-x0)/(n-1) for i in range(n)]
    Y=lambda v:y0-(v/top)*(y0-y1)
    grid="".join(f'<line x1="{x0}" x2="{x1+8}" y1="{Y(g):.0f}" y2="{Y(g):.0f}" stroke="{LINE}" stroke-dasharray="{"" if g==0 else "3 4"}"/><text x="{x0-8}" y="{Y(g)+4:.0f}" font-size="11" text-anchor="end" fill="{MUTE}">${g}k</text>' for g in range(0,top+1,5))
    axis="".join(f'<text x="{xs[i]:.0f}" y="{h-6}" font-size="11" text-anchor="middle" fill="{MUTE}">{l}</text>' for i,l in enumerate(labels))
    body=""
    for k,(name,vs) in enumerate(series.items()):
        c=CH[k%4]; pts=[(xs[i],Y(v)) for i,v in enumerate(vs)]; ln=" ".join(f"{x:.0f},{y:.0f}" for x,y in pts)
        area=f"{pts[0][0]:.0f},{y0} "+ln+f" {pts[-1][0]:.0f},{y0}"
        lx,ly=pts[-1]
        body+=f'<polygon points="{area}" fill="{c}" fill-opacity=".07"/><polyline fill="none" stroke="{c}" stroke-width="2.25" stroke-linejoin="round" stroke-linecap="round" points="{ln}"/><circle cx="{lx:.0f}" cy="{ly:.0f}" r="4.5" fill="{c}" stroke="#fff" stroke-width="2"/><text x="{lx+10:.0f}" y="{ly+4:.0f}" font-size="12" font-weight="600" fill="{c}">{name} ${vs[-1]}k</text>'
    return f'<div class="chart"><svg viewBox="0 0 {W} {h}" style="width:100%;height:auto" role="img" aria-label="Ingresos mensuales por sede">{grid}{body}{axis}</svg></div>'
def dash_share(items):
    tot=sum(v for _,v,_ in items)
    rows="".join(f'<div class="share"><div class="share-top"><span><i style="background:{c}"></i>{n}</span><b>${v:,}</b></div><div class="share-track"><div style="width:{v/tot*100:.0f}%;background:{c}"></div></div><span class="share-pct">{v/tot*100:.0f}% del total</span></div>' for n,v,c in items)
    return f'<div class="shares">{rows}</div>'
_IND=[("Liquidez corriente","1,75","Activo corriente ÷ Pasivo corriente","$412,000 ÷ $236,000","Mayor a 1,0 · ideal 1,5 a 2,0","Dentro del ideal","ok","Capacidad de cubrir las deudas de corto plazo con los activos más líquidos"),
      ("Capital de trabajo","$176,000","Activo corriente − Pasivo corriente","$412,000 − $236,000","Positivo","Positivo","ok","Dinero operativo disponible después de pagar las obligaciones inmediatas"),
      ("Margen bruto por centro de costo","54,4%","(Ingresos CC − Costos directos CC) ÷ Ingresos CC × 100","($218,000 − $99,500) ÷ $218,000","Lo más alto posible según el sector","Cuenca por debajo del resto","warn","Rentabilidad directa de cada sede o línea, antes de los gastos administrativos generales"),
      ("OPEX · gastos operativos","$74,000","Gastos administrativos + de ventas + generales","$38,400 + $21,600 + $14,000 · 33,9% de las ventas","Controlado y estable frente a las ventas","Estable","ok","Lo que cuesta mantener el negocio en marcha, sin el costo directo del servicio"),
      ("ROA · rentabilidad sobre activos","9,0%","Utilidad neta ÷ Activo total × 100","$61,500 ÷ $684,000","Mayor a 5%","Sobre el mínimo","ok","Eficiencia para generar utilidad con todos los activos")]
_CCM=[("Quito","$98,000.00","$41,200.00","$56,800.00","58,0%"),("Valle de los Chillos","$62,000.00","$27,900.00","$34,100.00","55,0%"),("Ambato","$38,000.00","$19,000.00","$19,000.00","50,0%"),("Cuenca","$20,000.00","$11,400.00","$8,600.00","43,0%")]
def indices_fin():
    """Índices financieros pedidos por Contabilidad (3 dic): cifras de ejemplo; en producción se leen de Dora."""
    return (kpis([(n,v,r) for n,v,f,c,ideal,r,k,q in _IND])
      +card("Índices financieros",table(["Indicador","Valor","Fórmula","Cálculo del período","Resultado ideal","Lectura"],[[c2(n,q),v,f,c,ideal,badge(r,k)] for n,v,f,c,ideal,r,k,q in _IND],wide=0)
        +kv(("De dónde salen","de los saldos contables de Dora; la plataforma no lleva contabilidad"),("Estado",badge("Ejemplo · depende de la API de Dora","warn")+'<small> · las cifras son ficticias</small>')),extra=badge("Definidos por Contabilidad · 3 dic","ok"))
      +card("Margen bruto por centro de costo",table(["Centro de costo","Ingresos","Costos directos","Margen bruto","Margen %"],[list(r) for r in _CCM],wide=0)
        +kv(("Centro de costo","sede o línea de negocio; cada línea de factura ya lleva el suyo"),("Costos directos","profesores y libros del centro de costo")),extra=badge("Octubre 2026","navy")))
page("DashboardEjecutivo.html","Dashboard ejecutivo",shell("Dashboard ejecutivo","Dashboard ejecutivo",
 rep_tabs("Dashboard ejecutivo"),
 filters(sel("Período",["2026 (ene–oct)","2025","Último trimestre"],w="170px"),sel("Comparar con",["2025","Sin comparación"],w="160px"),sel("Programa",["Todos","Adults","Teens","Kids"],w="130px")),
 kpis([("Ingresos del año (ene a oct 2026)",sv("$386,400","$204,800","$116,900","$64,700","$22,300"),'<span class="d-up">+12%</span> vs mismo período de 2025'),("Estudiantes activos",sv(812,420,230,162,38),'<span class="d-up">+3%</span> vs 2025'),("Ticket promedio por venta",sv("$915","$940","$890","$880","$860"),"2.1 niveles por venta"),("Margen después de profesores y libros",sv("34%","38%","31%","27%","25%"),"por sede")]),
 two(card("Ingresos mensuales por sede",dash_lines(["Ene","Feb","Mar","Abr","May","Jun","Jul","Ago","Sep","Oct"],{"Quito":[18,19,21,20,22,21,19,20,23,24],"Valle":[10,11,12,11,13,12,11,12,13,14],"Ambato":[6,6,7,6,7,7,6,6,7,8]})),
 card("Aporte por sede al ingreso del año",dash_share([("Quito",204800,CH[0]),("Valle",116900,CH[1]),("Ambato",64700,CH[2])])+'<p class="share-note">Quito explica el 53% de los ingresos y crece 9%. Ambato necesita 2 cursos nuevos para llegar a la meta.</p>'),ratio="2fr 1fr"),
 two(card("Mix por programa y modalidad", stacked([("Adults",58),("Teens",24),("Kids",18)])+stacked([("Presencial",63),("Virtual",37)])),
 card("Funnel comercial (2026)", funnel([("Leads Kommo",2840),("Cotizaciones",1120),("Ventas",640),("Matriculados",598)]))),
 only("ADM,GER",card("Índices financieros",table(["Indicador","Valor","Resultado ideal","Lectura"],[[n,v,ideal,badge(r,k)] for n,v,f,c,ideal,r,k,q in _IND],wide=0)+row(btn("Ver fórmulas y margen por centro de costo","Dora.html",kind="ghost")),extra=badge("Ejemplo · depende de la API de Dora","warn"))),
 card("Retención y avance de niveles", hbars([("Continúan al siguiente nivel",71),("Pausan (vuelven en 6 meses)",14),("Abandonan",15)],"")+progress(71,"Retención objetivo 2026: 75%")),
 subtitle="Vista gerencial, distinta de la reportería operativa"),"Dashboard ejecutivo")

# 31 Chatbot
chat='<div class="chat"><div class="chat-log">'+ \
 '<div class="msg me">¿Cuántos estudiantes activos tiene Valle en nivel B1?</div>'+ \
 '<div class="msg bot">Valle tiene 23 estudiantes activos en B1, repartidos en 2 cursos (P. Gómez y L. Vega). ¿Quieres ver el listado?</div>'+ \
 '<div class="msg me">¿Qué pagos a profesores están pendientes de aprobar?</div>'+ \
 '<div class="msg bot">La payment sheet de octubre está en borrador con 3 alertas. Solo puedes ver pagos de las sedes que tu rol permite.</div>'+ \
 f'</div><div class="chat-in"><label for="msg" class="sr">Mensaje</label><input id="msg" class="ctl" placeholder="Pregunta sobre estudiantes, cursos, pagos o reportes">{btn("Enviar",None,True)}</div></div>'
page("Chatbot.html","Asistente interno",shell("Asistente interno","Inicio",chat,
 two(card("Qué puede responder", li(["Consultas sobre estudiantes, cursos, profesores, facturas y stock","Estado de aprobaciones y payment sheet","Resúmenes: '¿cuántos estudiantes activos tiene Valle en B1?'"])), card("Límites", li(["Responde solo con datos de la plataforma","Respeta el rol y las sedes del usuario (RBAC)","No modifica datos: para eso enlaza a la pantalla correspondiente"]))),
 subtitle="Consulta ágil para el equipo, sin armar un reporte"),"Asistente interno")

# 32 Integraciones
page("Integraciones.html","Integraciones",shell("Integraciones","Integraciones",
 table(["Sistema","Uso","Estado","Última sincronización","Acción"],[["Kommo (CRM)",c2("Leads → estudiantes · walk-in → Kommo","un usuario de Kommo por secretaría de sede (hoy solo Quito); el catálogo de orígenes y la etiqueta '¿cómo nos conoció?' se comparten"),"Conectado","Hoy 09:00",btn("Configurar")],["Firma electrónica del contrato",c2("Contrato + Reglamento del Estudiante","enlace de aceptación por correo y WhatsApp al confirmar la matrícula; firma el representante si es menor de 18"),"Proveedor por definir · ver documento de requerimientos","—",btn("Configurar")],["Moodle (LMS)","Matrícula → curso virtual · notas y asistencia","Pendiente de API del proveedor","—",btn("Configurar")],["Datafast (pagos en línea)",c2("Links de pago y su historial","los links nacen ligados a la factura o matrícula; al pagarse, el pago se registra solo con su código de autorización y su comprobante"),"Pendiente · sujeto a lo que Datafast exponga","—",btn("Configurar")],["Dora",c2("Factura, autoriza en el SRI y lleva la contabilidad","la plataforma le envía cada venta con sus servicios, sede y forma de pago; Dora emite facturas y notas de crédito, y devuelve número, clave de acceso, RIDE y retenciones"),"Por validar · API de Dora (M11)","—",btn("Ver detalle","Dora.html")],["Microsoft 365 (Teams / cuentas)","Enlace de clase virtual y cuenta del estudiante","Fuera del contrato · se evalúa en Fase 1","—",btn("Configurar")],["Email / WhatsApp (plantillas)","Notificaciones a estudiantes (enlace de clase, saldos)","Plantillas migradas de TeamDesk","—",btn("Configurar")],["Google Maps Platform","Dirección del estudiante: autocompletado (Places), posición exacta y provincia/cantón/parroquia por geocodificación inversa (Geocoding), mapa en la ficha (Maps Embed)","Requiere clave de API y facturación de Google (uso bajo: ~1.000 direcciones/mes)","—",btn("Configurar")]]),
 note("Las tablas 'Microsoft Accounts', 'Email Templates', 'Companies' y 'Portfolio' de TeamDesk no están en los 11 módulos del contrato. Se migran como datos y su gestión se confirma con el cliente (Cláusula Tercera, 3.2)."),
 two(card("API keys y webhooks", table(["Clave","Sistema","Creada","Último uso","Estado"],[["kommo-prod-••••7f2a","Kommo","12 ene","Hoy 09:00",badge("Activa","ok")],["moodle-test-••••91c0","Moodle","20 sep","—",badge("Pendiente","warn")]])+table(["Webhook","Evento","URL"],[["Nuevo lead","lead.created","https://api.cambridge.../kommo"],["Matrícula","enrollment.created","https://moodle.cambridge.../enrol"]])+row('<a href="#" style="font-size:13px">Documentación OpenAPI</a>')), card("Log de sincronización", table(["Fecha","Sistema","Resultado"],[["04 oct","Kommo","12 leads importados"],["03 oct","Kommo","1 error: email duplicado"]]))),
 subtitle="Sujeto al esquema de apificación disponible en cada proveedor"),"Integraciones")

# 33 Notificaciones
page("Notificaciones.html","Notificaciones",shell("Notificaciones","Inicio",
 card("Tus avisos", "".join(only(c, notif_table(c)) for c,_,_ in ROLES), extra='<small class="card-hint">Solo ves los avisos de tu rol</small>'),
 card("Preferencias por rol", table(["Notificación","Admin","Dir. Comercial","Coord. Académica","Asesor","Secretaría","Canal"],[["Aprobación pendiente","✓","✓","✓","—","—","Plataforma + email"],["Descuento aprobado / rechazado","—","—","—","✓","—","Plataforma + email"],["Stock negativo","✓","—","—","—","✓","Plataforma"],["Payment sheet lista","✓","—","✓","—","—","Email"],["Profesor aprobado","—","—","✓","—","—","Plataforma"]])),
 subtitle="Centro de avisos que mueve los flujos de aprobación"),"Notificaciones")

# ---------- Pantallas de formulario y acción (todo botón lleva a algún lado) ----------
# 34 Recuperar contraseña
ver=f'''<div class="auth">
<form>
  {logo()}
  <h1 style="margin:0;font-size:22px">Verificar un certificado</h1>
  <label for="cod">Código de verificación</label>
  <input id="cod" type="text" placeholder="CSL-B1-2026-7K2Q" class="ctl">
  {btn("Verificar",None,True)}
  <div class="card">{kv(("Resultado",badge("Certificado válido","ok")),("Titular","María Andrade"),("Nivel","A2 · módulos 3–6"),("Programa","English for Adults (ESL)"),("Emitido","30 jun 2026 · Quito"))}</div>
  <a href="Main.html" style="font-size:13px;text-align:center">Volver al ingreso</a>
</form>
</div>'''
page("VerificarCertificado.html","Verificar certificado",ver,"Verificar certificado")
rec=f'''<div class="auth">
<form>
  {logo()}
  <h1 style="margin:0;font-size:22px">Recuperar contraseña</h1>
  <p style="margin:0;font-size:14px;color:{MUTE}">Te enviamos un enlace temporal al correo registrado. Caduca en 30 minutos.</p>
  <label for="email">Correo</label>
  <input id="email" type="email" placeholder="nombre@cambridge.edu.ec" class="ctl">
  {btn("Enviar enlace",None,True,"Si el correo existe se envía el enlace de recuperación. El intento queda en el audit log.","Main.html")}
  <a href="Main.html" style="font-size:13px;text-align:center">Volver al login</a>
</form>
</div>'''
page("RecuperarContrasena.html","Recuperar contraseña",rec,"Recuperar contraseña")

# 35 Registrar sesión manual
page("RegistrarSesion.html","Registrar sesión",shell("Registrar sesión manual","Sesiones",
 form(title="Sesión", fields=[("Curso","0001-2026-0767 · Adults B1 Virtual",'select',["0001-2026-0767 · Adults B1 Virtual","0001-2026-0620 · Adults A2","0001-2026-0328 · Kids 2 Tarde"],True),("Profesor","P. Gómez · contrato activo",'select',["P. Gómez · contrato activo","L. Vega · contrato activo","R. Salas · contrato vencido"],True,"Se valida contrato activo"),("Fecha","",'date',None,True),("Hora inicio","",'time',None,True),("Hora fin","",'time',None,True),"Horas (calculado)",("Tipo de sesión","Regular",'select',["Regular","Reposición","Clase individual","Día libre del profesor (no suma horas)"]),("Profesor sustituto","— (dicta el titular)",'select',["— (dicta el titular)","L. Vega","M. Castro","S. Jiménez"],False,"Las horas van a la payment sheet de quien dictó"),("Minutos de atraso","0",'number'),("Aula / enlace","Zoom 2")]),
 card("Asistencia", table(["Estudiante","Presente","Observación"],[["María Andrade","☑","—"],["Pedro Mora","☑","—"],["Sofía Herrera","☐","Aviso previo"],["Andrés Pazmiño","☐","—"]])),
 note("Si la fecha u hora no coinciden con el horario del curso, la sesión se marca 'fuera de horario' y pide confirmación de Coordinación.","warn"),
 foot(btn("Guardar sesión",None,True,"La sesión queda registrada como manual, pendiente de confirmación. Al confirmarse suma horas a la payment sheet.","Sesiones.html"),btn("Cancelar","Sesiones.html")),
 subtitle="Para clases que no entran por Moodle: presenciales, reposiciones, individuales"),"Registrar sesión manual")

# 36 Registrar pago
page("RegistrarPago.html","Registrar pago",shell("Registrar pago","Facturación",
 hero([("Estudiante",'<a href="Ficha360.html">Camila Sánchez</a>'),("Factura",'<a href="DetalleFactura.html">000021094</a>'),("Venta","A2–B1 · Ambato"),("Total","$950.00"),("Pagado","$475.00"),("Saldo","$475.00"),("Crédito","Sí · 30 días"),("Vence","11 nov 2026")],tag='<span class="hero-code">000021094</span>'+badge("Parcial","warn")),
 card("Pagos de esta factura",pagos_bloque("475.00"),extra=badge("Saldo $475.00","warn")),
 card("Resultado", flow(["Pago registrado","Cubre el saldo → Pagada","Parcial → Pendiente con nuevo saldo","Notificación al asesor"])),
 foot(btn("Registrar pago",None,True,"Se registra el pago, se actualiza el estado de cobro y queda en el audit log.","DetalleFactura.html"),btn("Cancelar","DetalleFactura.html")),
 subtitle="Estado de cobro por factura, no por módulo"),"Registrar pago")

# 37 Nota de crédito
_nc_calc=('<div class="nc" data-nc>'
  +form([("Modalidad actual del módulo","Presencial · $275","select",["Virtual · $250","Presencial · $275"],True),("Nueva modalidad o curso","Virtual · $250","select",["Virtual · $250","Presencial · $275"],True,"Si solo cambia de curso u horario, deja la misma modalidad"),("Módulos afectados","1","number",None,True,"Solo los que aún no se han dictado")],cols=3)
  +'<div class="nc-out" aria-live="polite"><div><span>Valor pagado</span><b data-nc-pagado>—</b></div><div><span>Valor nuevo</span><b data-nc-nuevo>—</b></div><div class="nc-res"><span>Qué corresponde</span><b data-nc-resultado>—</b></div></div></div>'
  +'<script src="assets/ajustes.js"></script>')
page("NotaCredito.html","Nota de crédito",shell("Nueva nota de crédito","Facturación",
 form(title="Datos", fields=[("Factura origen","000021091 · Juan Pérez · $280.00",'select',["000021091 · Juan Pérez · $280.00","000021092 · Luis Torres · $68.00","000021094 · Camila Sánchez · $950.00","000021080 · Pedro Mora · $500.00"],True),"Estudiante (automático: Juan Pérez)",
   ("Causal","Cambio de módulo",'select',["Anulación","Devolución","Cambio de módulo"],True,"Solo estas tres. En un cambio de módulo (modalidad, curso u horario) el valor puede variar: se calcula abajo"),
   ("Monto de la nota de crédito","25.00",'number',None,True,"Se calcula solo en los cambios de modalidad; hasta el total de la factura"),
   ("¿Se vuelve a facturar?","Sí · nueva factura por el valor nuevo",'select',["Sí · nueva factura por el valor nuevo","No · queda como saldo a favor","No aplica"],True),"Devolver libro al stock (sí / no)",("Justificación","Cambio de presencial a virtual a pedido del estudiante","textarea",None,True,"Obligatoria. No se puede emitir otra nota de crédito por la misma factura y causal")]),
 card("Cambio de módulo · modalidad, curso u horario",_nc_calc,extra=badge("Se calcula solo","ok")),
 two(card("Qué pasa con la factura original", flow([("La factura original no se borra","queda en el historial del estudiante con el estado 'Ajustada'"),("La nota de crédito se liga a ella","con su causal y monto; Dora la emite y la autoriza en el SRI, nadie la sube a mano"),("Si corresponde, se emite la factura nueva","solo por la diferencia cuando el valor sube; si baja, una sola nota de crédito por la diferencia"),("La matrícula cambia de curso","y si se devuelve un libro, vuelve solo al stock de la sede"),("Audit log","quién, cuándo y por qué")],horizontal=False)),
     card("Reglas del contrato de servicios educativos", table(["Caso","Qué aplica"],[["Inscripción (derecho de matrícula)","No se devuelve"],["Devolución antes de iniciar","Se retiene el 10% del valor del curso; el resto se devuelve en hasta 45 días"],["Curso iniciado","No hay devolución en dinero: cambio de horario o modalidad, o nota de crédito"],["Nota de crédito","Vigencia 12 meses desde su emisión"],["Interrupción de 2 meses","Puede retomar con cambio de horario o modalidad o nota de crédito"],["Interrupción de 6 meses o más","Nuevo contrato y prueba de ubicación"],["Reclamos","Por escrito a Coordinación Administrativa de la sede"]],wide=0))),
 foot(btn("Emitir nota de crédito",None,True,"Dora emite la nota de crédito vinculada a la factura origen y la autoriza en el SRI; la factura queda en el historial como Ajustada. Si elegiste refacturar, se emite la factura nueva con el valor nuevo y se mueve la matrícula; si marcaste devolución de libro, el stock de la sede se actualiza.","DetalleFactura.html"),btn("Cancelar","DetalleFactura.html")),
 subtitle="Toda devolución o cambio deja rastro contable"),"Nota de crédito")

# 38 Registrar movimiento de inventario
_REC=[("Empower B1+ Intermediate Combo B","9781108961523",3,3),("Super Minds 2Ed Level 3 WB with Digital Pack","9781108909303",2,2),("Super Minds 2Ed Level 3 SB with eBook","9781108812276",3,3),
      ("Empower A1 Starter SB with digital pack","9781108961691",2,2),("Prepare 3 WB with Digital Pack 2E","9781009030502",1,0),("Four Corners 2ED L4 ESB with DP","9781009293891",1,1)]
def _rec_row(n,isbn,ped,rec):
    d=rec-ped; k="ok" if d==0 else ("warn" if d<0 else "bad"); t="Completo" if d==0 else (f"Faltan {-d}" if d<0 else f"Sobran {d}")
    return [c2(n,f"ISBN {isbn}"),str(ped),f'<div class="rec-step"><button type="button" class="btn btn-ghost" data-rec-minus aria-label="Quitar uno de {n}">−</button><input type="number" min="0" class="ctl rec-in" value="{rec}" data-rec data-pedido="{ped}" data-isbn="{isbn}" data-nombre="{n}" aria-label="Recibidos de {n}"><button type="button" class="btn btn-ghost" data-rec-plus aria-label="Sumar uno de {n}">+</button></div>',f'<span data-rec-dif>{"0" if d==0 else (f"+{d}" if d>0 else str(d))}</span>',f'<span class="badge badge-{k}" data-rec-est>{t}</span>']
_rec_tbl=table(["Libro","Pedido","Recibido","Diferencia","Estado"],[_rec_row(*r) for r in _REC],wide=0)
page("RecepcionPedido.html","Recibir pedido",shell("Recibir pedido #P-041","Movimientos y pedidos",
 card("Pedido",facts([("Pedido",'<span class="mono">#P-041</span> '+badge("En camino","navy")),("Proveedor","Books & Bits"),("Sede que recibe","Valle"),("Comprado el","2 oct 2026"),("Llegó","hoy · 23 oct"),("Recibe","Secretaría Valle")]))
 +card("1 · Documento del proveedor",form([("Factura o guía del proveedor","000815900","text",None,True,"El número del documento con que llegan los libros"),("Total del documento","$480.00","text",None,False,"Se compara con el valor del pedido"),("Adjuntar el documento","","file",None,True,"Foto o PDF de la factura o guía")],cols=3)
       +kv(("Coincide con el pedido",badge("Pedido #P-041 · $480.00","ok")),("Por qué","así queda el respaldo de lo recibido junto al pedido, sin papel")))
 +card("2 · Cuenta los libros",
   '<div class="rec-tools"><button type="button" class="btn" data-rec-all>Marcar todo como recibido</button><span>Cuenta con + y −. Los libros no traen código de barras.</span></div>'
   +_rec_tbl
   +'<div class="rec-sum" aria-live="polite"><b data-rec-total>Recibidos 11 de 12</b><span data-rec-hint></span></div>',extra=badge("Cuenta contra el pedido","navy"))
 +card("3 · Qué pasa al recibirlo",flow([("El stock de Valle sube","con lo que llegó; los saldos negativos se cubren"),("Los libros ya vendidos se asignan solos","a su entrega digital: pasan de 'Sin stock' a 'Lista para entregar' y se avisa a Secretaría"),("No se imprimen etiquetas","la tablet muestra a quién va cada libro al entregarlo"),("Queda el respaldo","documento del proveedor, quién recibió y cuándo, en el audit log")],horizontal=False))
 +card("A quién corresponde cada libro",table(["Libro","Para","Origen","Al recibirlo"],[
    [c2("Empower B1+ Intermediate Combo B","stock negativo en Valle: -2"),c2('<a href="Ficha360.html">Pedro Mora</a>',"001-202602846"),c2("Entrega EN-2026-0428","matrícula del módulo 9"),badge("Pasa a Lista para entregar","ok")],
    [c2("Empower B1+ Intermediate Combo B","stock negativo en Valle: -2"),c2("Tienda en línea","pedido #WC-10490"),"Venta en línea",badge("Se separa para el pedido","ok")],
    [c2("Super Minds 2Ed Level 3 WB with Digital Pack","reposición de stock"),"Stock de la sede","Pedido de compra",badge("Entra al stock","neutral")]],wide=0)
   +row(btn("Ver entregas de libros","EntregasLibros.html",kind="ghost")),extra=badge("Sin etiquetas","ok"))
 +'<script src="assets/recepcion.js"></script>',
 foot('<button type="button" class="btn btn-primary" data-rec-confirm data-next="Movimientos.html" aria-disabled="false">Marcar como recibido</button>',btn("Registrar recepción parcial",kind="ghost"),btn("Cancelar","Movimientos.html",kind="ghost")),
 subtitle="Cuenta lo que llegó contra lo pedido y, si está completo, márcalo como recibido: el stock y las entregas se actualizan solos"),"Recibir pedido")

_REGLAS=[  # (área, regla, cuándo, qué hace, canal, activa)
 ("Aperturas","Crear el curso en el LMS","72 h antes del inicio","Recuerda a Coordinación crear el curso en Cambridge One y GradeKeeper","Notificación",True),
 ("Aperturas","Correo informativo de inicio","48 h antes del inicio","Envía horario, aula o enlace, libro y profesor a los estudiantes","Correo",True),
 ("Aperturas","Bienvenida al matricularse","al confirmar la matrícula","Envía el curso, horarios, taller de inducción y contactos de soporte","WhatsApp (propuesta) y correo",True),
 ("Aperturas","Grupo y mensaje de apertura","48 h antes del inicio","Académico agrega al grupo de WhatsApp y envía el mensaje de apertura; si entra con el curso iniciado, avisa de inmediato y pide libro y licencia","WhatsApp (propuesta) y tarea",True),
 ("Aperturas","Alerta de ocupación baja","14 días antes · menos del 50 % de ocupación proyectada","Avisa a Secretaría y Coordinación para reforzar el contacto o decidir si abre","Notificación y correo",True),
 ("Aperturas","Curso por abrir sin profesor","14 días antes del inicio","Avisa a Coordinación para asignar profesor","Notificación",True),
 ("Reaperturas","Contacto al llegar al 75 % del curso","cuando el grupo llega al 75 % de avance","Crea la tarea de contacto: mensaje, llamada y nota de voz, con la plantilla de rematrícula","Tarea y WhatsApp (propuesta)",True),
 ("Reaperturas","Reporte semanal de reaperturas","jueves 08:00","Envía el cuadro de reaperturas: contactados, confirmados y perdidos","Correo",True),
 ("Cobranza","Cuota por vencer","3 días antes del vencimiento","Recuerda el pago al estudiante o a su representante, con copia al asesor","Correo y WhatsApp (propuesta)",True),
 ("Cobranza","Cuota vencida","a los 1, 7 y 15 días","Mensajes de cobro; a los 15 días avisa al asesor y a los 30 a Dirección Comercial","Correo y WhatsApp (propuesta)",True),
 ("Cobranza","Saldo con el curso en marcha","cuando el estudiante cursa con saldo pendiente","Alerta a Secretaría para cobrar antes de la rematrícula","Notificación",False),
 ("Notas","Fin de módulo: aviso del siguiente curso","al cerrar las notas del módulo","Avisa al estudiante cuál es su siguiente curso y cómo matricularse; baja las consultas repetidas a Secretaría","Correo y WhatsApp (propuesta)",True),
 ("Notas","Notas pendientes","72 h después de la última clase","Recuerda al profesor cerrar notas; a las 48 h más avisa a Coordinación","Correo y notificación",True),
 ("Exámenes","Certificado recibido","al registrar que llegó el certificado","Avisa al candidato por correo: dónde y cuándo retirarlo y qué traer (cédula o pasaporte)","Correo",True)]
def _sw(i,activa,nombre):
    return ('<label class="switch"><input type="checkbox" role="switch" data-regla aria-label="Activar la regla '+nombre+'"'+(' checked' if activa else '')+'><span aria-hidden="true"></span></label> '
            +'<span class="badge badge-'+('ok' if activa else 'neutral')+'" data-regla-estado>'+('Activa' if activa else 'Apagada')+'</span>')
_reglas_tbl=table(["Área","Regla","Cuándo se dispara","Qué hace","Canal","Estado","Acción"],[[a,c2(r,""),cu,q,ca,_sw(i,ac,r),btn("Editar regla",kind="ghost")] for i,(a,r,cu,q,ca,ac) in enumerate(_REGLAS)],hide=(0,),wide=3,tid="reglas")
def _pl(cuerpo,vars_,cuando,canal,estado):
    chips="".join('<span class="msg-file">'+v+'</span> ' for v in vars_)
    return ('<div class="msg-prev"><small>Vista previa · '+canal+'</small><p>'+cuerpo+'</p></div>'
            +kv(("Variables",chips),("Cuándo se usa",cuando),("Estado",estado))+row(btn("Editar regla",kind="ghost")))
_ok=badge("Lista","ok"); _wa=badge("Propuesta · fuera del alcance del contrato actual")+'<small> · Meta debe aprobar cada plantilla</small>'
_plantillas=seg(["Rematrícula","Cuota por vencer","Cuota vencida","Bienvenida","Inicio de curso","Recordatorio al grupo","Fin de módulo","Pocas inscripciones"],[
  _pl("¡Hola {nombre}! Bienvenido(a) a Cambridge. Te matriculaste en {curso}. Horario: {horario}. Inicia el {fecha}. Si tienes dudas escribe a {contacto}.",["{nombre}","{curso}","{horario}","{fecha}","{contacto}"],"al confirmar la matrícula","WhatsApp o correo",_wa),

  _pl("Hola {nombre}, te vas acercando al final de {curso}. Tu siguiente módulo empieza el {fecha} y te reservamos el cupo. Si pagas los dos módulos tienes descuento. ¿Te ayudamos a matricularte?",["{nombre}","{curso}","{fecha}"],"al llegar al 75 % del curso","WhatsApp o correo",_wa),
  _pl("Hola {nombre}, te recordamos que tu cuota de {saldo} vence el {fecha}. Puedes pagar por transferencia o con el link de pago. Gracias.",["{nombre}","{saldo}","{fecha}"],"3 días antes del vencimiento","WhatsApp o correo",_wa),
  _pl("Hola {nombre}, tu cuota de {saldo} venció el {fecha}. Si ya pagaste, envíanos el comprobante; si necesitas acordar una fecha, respóndenos este mensaje.",["{nombre}","{saldo}","{fecha}"],"a los 1, 7 y 15 días de vencida","WhatsApp o correo",_wa),
  _pl("Hola {nombre}, tu curso {curso} empieza el {fecha}. Horario: {horario}. Aula o enlace: {aula}. Profesor: {profesor}. Recuerda retirar tu libro en la sede.",["{nombre}","{curso}","{fecha}","{horario}","{aula}","{profesor}"],"48 h antes del inicio","Correo",_ok),
  _pl("Hola {nombre}, mañana empieza {curso} a las {hora}. Ya te agregamos al grupo de tu clase. Tu enlace o aula: {aula}. Recuerda tu libro y tu licencia digital.",["{nombre}","{curso}","{hora}","{aula}"],"48 h antes del inicio, desde el área académica","WhatsApp o correo",_wa),
  _pl("Hola {nombre}, terminaste {curso}. Tu siguiente módulo es {siguiente} y empieza el {fecha}. Puedes matricularte aquí: {enlace}.",["{nombre}","{curso}","{siguiente}","{fecha}","{enlace}"],"al cerrar las notas del módulo","WhatsApp o correo",_wa),
  _pl("Alerta: el curso {curso} ({sede}) empieza el {fecha} y tiene {inscritos} de {capacidad} cupos ({ocupacion}). Revisa si reforzar el contacto o decidir la apertura.",["{curso}","{sede}","{fecha}","{inscritos}","{capacidad}","{ocupacion}"],"14 días antes · ocupación baja","Notificación interna",_ok)],label="Plantilla")
_LOG=[("23 oct 09:10","Rematrícula al cerrar notas","María Andrade","Correo","Enviado"),("23 oct 09:10","Rematrícula al cerrar notas","Sofía Herrera","Correo","Enviado"),("23 oct 08:00","Cuota por vencer","Camila Sánchez","Correo","Enviado"),
      ("23 oct 08:00","Cuota por vencer","Martín Ortega","Correo","Rebotó"),("23 oct 08:00","Cuota vencida · 7 días","Pedro Mora","Correo","Enviado"),("23 oct 08:00","Cuota vencida · 7 días","Gabriela Núñez","Correo","Omitido"),
      ("23 oct 07:00","Alerta de ocupación baja","Secretaría Ambato","Notificación","Enviado"),("20 oct 08:00","Resumen semanal","Coordinación","Correo","Enviado")]
_bl={"Enviado":badge("Enviado","ok"),"Rebotó":badge("Rebotó","bad"),"Omitido":badge("Omitido","warn")}
_nota_log={"Omitido":"promesa de pago hasta el 25 oct","Rebotó":"correo inválido"}
_registro=(kpis([("Avisos de hoy",agg("count","autolog"),"enviados por las reglas"),("Enviados",agg("count:Resultado=Enviado","autolog"),"sin intervención"),("Rebotaron",agg("count:Resultado=Rebotó","autolog"),"Secretaría corrige el dato",{"fset":"Resultado=Rebotó"}),("Omitidos",agg("count:Resultado=Omitido","autolog"),"por una regla (promesa de pago)",{"fset":"Resultado=Omitido"})])
  +filters(search("Buscar","Regla o destinatario",w="260px"),sel("Resultado",["Todos","Enviado","Rebotó","Omitido"],w="150px"),actions=btn("Exportar Excel"))
  +table(["Hora","Regla","Destinatario","Canal","Resultado"],[[h,r,c2(d,_nota_log.get(re,"")),ca,_bl[re]] for h,r,d,ca,re in _LOG],wide=1,tid="autolog")
  +kv(("Para qué sirve","ver qué avisos salieron solos, a quién y cuáles no llegaron, sin revisar a mano"),("Omitidos","una regla puede saltarse un aviso, por ejemplo si el estudiante prometió pagar en una fecha")))
_semana=(card("Resumen semanal · sale cada lunes 08:00",table(["Grupo que termina","Termina","Notas","Ocupación del siguiente curso","Acción"],[
    [c2("Adults A1 Sábados","0001-2026-0430 · Quito"),"terminó hace 5 días",badge("Notas pendientes","bad"),progress(87,"B2 · 13 de 15"),btn("Recordar al profesor",kind="ghost")],
    [c2("Adults B1 Virtual","0001-2026-0767 · Quito"),"20 nov",badge("En curso","neutral"),progress(87,"B1+ · 13 de 15"),'<a href="Rematricula.html">Ver rematrícula</a>'],
    [c2("Kids 2 Tarde","0001-2026-0328 · Valle"),"28 nov",badge("En curso","neutral"),progress(80,"Kids 3 · 8 de 10"),'<a href="Rematricula.html">Ver rematrícula</a>'],
    [c2("Adults A2","0001-2026-0620 · Valle"),"4 dic",badge("En curso","neutral"),progress(50,"B1 · 6 de 12",color="var(--warn)"),'<a href="Rematricula.html">Ver rematrícula</a>'],
    [c2("Kids 1 Mañana","0001-2026-0518 · Ambato"),"12 dic",badge("En curso","neutral"),progress(30,"Kids 2 · 3 de 10",color="var(--bad)"),'<a href="Cursos.html">Ver capacidad</a>']],wide=0)
  +kv(("Para quién","Secretaría, Coordinación y Dirección Comercial"),("Qué reemplaza","la revisión manual semana a semana de los grupos que terminan y sus notas pendientes"))
  +row(btn("Enviar resumen ahora",None,True)),extra=badge("Automático","ok"))
  +card("Parámetros",form([("Capacidad estándar por aula","12","number",None,True,"Se usa cuando el aula no tiene una capacidad propia"),("Mínimo de inscritos para abrir","6","number",None,True),("Alerta de ocupación baja (%)","50","number",None,True,"Por debajo de este porcentaje se avisa"),
        ("Anticipación de la alerta de apertura (días)","14","number",None,True),("Resumen semanal","Lunes · 08:00","select",["Lunes · 08:00","Lunes · 07:00","Viernes · 17:00"],True),("Destinatarios","Secretaría, Coordinación y Dirección Comercial","text",None,False)],cols=3)
        +row(btn("Guardar parámetros",None,True)),extra=badge("Se usan en todas las alertas","navy")))
_wa_sim=(card("Conexión con WhatsApp Business",kv(("Proveedor","API de WhatsApp Business (Meta) · simulada"),("Número","+593 99 000 0000 · ejemplo"),("Estado",badge("Conectado · simulación","ok")),("Calidad del número",badge("Alta","ok")),("Mensajes de hoy",'<span data-wa-sent>0</span> enviados · <span data-wa-resp>0</span> respuestas'))
    +kv(("Importante",badge("Propuesta · fuera del alcance del contrato actual")+"<small> · esta pantalla simula la integración; no envía nada real</small>")),extra=badge("Simulación","warn"))
  +card("Plantillas aprobadas por Meta",table(["Plantilla","Categoría","Estado en Meta","Cuándo se usa"],[
    ["Bienvenida al matricularse","Utilidad",badge("Aprobada","ok"),"al confirmar la matrícula"],["Mensaje de apertura","Utilidad",badge("Aprobada","ok"),"48 h antes del inicio"],
    ["Fin de módulo","Utilidad",badge("Aprobada","ok"),"al cerrar las notas"],["Cuota por vencer","Utilidad",badge("En revisión","warn"),"3 días antes del vencimiento"],["Promoción de rematrícula","Marketing",badge("Rechazada","bad"),"se debe reescribir"]],wide=0)
    +kv(("Cómo funciona","cada plantilla la aprueba Meta antes de usarla; fuera de las 24 h de una conversación solo se pueden enviar plantillas aprobadas"),("Cuestan","Meta cobra por conversación; el valor depende del país y la categoría")))
  +card("Probar el envío",'<div class="wa-grid"><div class="wa-controls">'
    +'<label class="field">Estudiante<select class="ctl" data-wa-est><option>María Andrade</option><option>Pedro Mora</option></select></label>'
    +'<label class="field">Plantilla<select class="ctl" data-wa-plan><option>Bienvenida al matricularse</option><option>Mensaje de apertura (48 h antes)</option><option>Fin de módulo</option><option>Cuota por vencer</option></select></label>'
    +'<div class="msg-prev"><small>Lo que se enviará</small><p data-wa-prev></p></div>'
    +'<div class="row"><button type="button" class="btn btn-primary" data-wa-send>Enviar mensaje de prueba</button><button type="button" class="btn btn-ghost" data-wa-clear>Limpiar chat</button></div>'
    +'<ul class="timeline" data-wa-log></ul></div>'
    +'<div class="wa-phone" role="img" aria-label="Chat de WhatsApp de ejemplo"><div class="wa-top"><b>Cambridge School of Languages</b><small>cuenta de empresa · en línea</small></div><div class="wa-chat" data-wa-chat></div></div></div>',extra=badge("Simulación","warn")))
page("Automatizaciones.html","Automatizaciones",shell("Automatizaciones","Automatizaciones",
 kpis([("Reglas activas",'<span data-reglas-activas>13</span> de <span data-reglas-total>14</span>',"aperturas, reaperturas, cobranza y notas"),("Avisos esta semana","46","enviados sin intervención"),("Cobranza gestionada","$1,360","saldos con aviso automático"),("Notas pendientes","1","grupo por cerrar")]),
 tabs(["Reglas","Plantillas","Registro de envíos","Resumen semanal y parámetros","WhatsApp"],"Reglas",panels={
  "WhatsApp": _wa_sim,
  "Reglas": filters(search("Buscar","Regla o área",w="240px"),sel("Área",["Todas","Aperturas","Reaperturas","Cobranza","Notas","Exámenes"],w="160px"),actions=btn("Nueva regla de automatización",None,True))+_reglas_tbl
       +kv(("Cómo funcionan","cada regla se dispara sola por un evento o por un momento; puedes apagarla sin borrarla"),("WhatsApp",badge("Propuesta · fuera del alcance del contrato actual")+'<small> · hoy los avisos salen por correo y notificación interna</small>')),
  "Plantillas": card("Mensajes que usan las reglas",_plantillas+kv(("Dónde se editan","en Configuración → Plantillas de correo")),extra=badge("Con variables","navy")),
  "Registro de envíos": _registro,
  "Resumen semanal y parámetros": _semana}),
 '<script src="assets/automatizaciones.js"></script><script src="assets/whatsapp.js"></script>',
 subtitle="Aperturas, reaperturas, cobranza y notas: avisos que salen solos, con su plantilla y su registro"),"Automatizaciones")

_ENV=[  # (factura, emitida, cliente, detalle, total, estado, segundos, nota, acción)
 ("000021113","Hoy 10:25","Renata Salazar","001-202603270 · Quito","$250.00","En espera",4680,"","esp"),
 ("000021112","Hoy 09:40","Sebastián Ríos","examen externo · Quito","$235.00","En espera",1980,"","esp"),
 ("000021118","Hoy 08:40","Valeria Cedeño","B2 · Quito","$495.00","Error de envío",0,"el servicio del SRI no respondió; se reintenta solo (2 intentos)","err"),
 ("000021117","Hoy 06:10","Paula Cárdenas","Valle","$250.00","Rechazada",0,"secuencial ya registrado: posible duplicado, no reintentar","dup"),
 ("000021111","Hoy 08:05","Dana Pérez","Valle","$250.00","Enviada",0,"Dora la emitió a las 10:05; esperando la autorización del SRI","ok"),
 ("000021110","Ayer 15:20","Juan Pérez","refactura por cambio de modalidad · Valle","$255.00","Autorizada",0,"Dora la autorizó en el SRI y registró su asiento contable","ok"),
 ("000021095","11 oct","Mateo Salazar (menor)","Ambato","$420.00","Rechazada",0,"el SRI la rechazó: identificación del comprador inválida","rech"),
 ("000021092","12 oct","Luis Torres","libros · Quito","$68.00","Error de envío",0,"Dora no respondió; no se ha reintentado","err")]
_BE={"En espera":badge("En espera","navy"),"Enviada":badge("Enviada","navy"),"Autorizada":badge("Autorizada","ok"),"Rechazada":badge("Rechazada","bad"),"Error de envío":badge("Error de envío","bad")}
def _acc_env(a):
    if a=="esp": return '<a class="btn btn-ghost" data-envio-corregir href="DetalleFactura.html">Corregir</a><button type="button" class="btn btn-ghost" data-envio-ahora>Enviar ahora</button>'
    if a=="rech": return btn("Corregir y reenviar",kind="ghost")
    if a=="dup": return btn("Consultar estado en el SRI",kind="ghost")
    if a=="err": return btn("Reintentar envío",kind="ghost")
    return '<a href="DetalleFactura.html">Ver factura</a>'
def _est_cell(es):
    return '<span class="badge badge-navy" data-cd-estado>En espera</span>' if es=="En espera" else _BE[es]
def _env_row(f,em,cl,d,t,es,seg,nota,ac):
    det='<span class="mono" data-cd="'+str(seg)+'">Sube en '+f"{seg//3600:02d}:{(seg%3600)//60:02d}:{seg%60:02d}"+'</span>' if es=="En espera" else nota
    return [c2('<span class="mono">'+f+'</span>',em),c2(cl,d),t,_est_cell(es),det,_acc_env(ac)]
_env_tbl=table(["Factura","Cliente","Total","Estado","Emisión en Dora y SRI","Acción"],[_env_row(*r) for r in _ENV],wide=1,tid="envios")
# Facturas retenidas: motivo, tiempo, intentos y lo que hay que revisar para no dejar inconsistencias
_RET=[("000021095","Mateo Salazar (menor)","Identificación del comprador inválida","12 días","1","Matrícula habilitada · sin pago","Corregir y reenviar","corr"),
      ("000021092","Luis Torres","Dora no respondió","11 días","3","Pagada $68 · libro entregado sin comprobante autorizado","Consultar estado y reintentar","cons"),
      ("000021117","Paula Cárdenas","Secuencial ya registrado","5 h","1","Posible duplicado: revisar antes de reintentar","Consultar estado en el SRI","cons"),
      ("000021118","Valeria Cedeño","Servicio del SRI no disponible","3 h","2","Sin pago aún","Se reintenta sola","auto")]
def _acc_ret(a,t):
    return {"corr":btn("Corregir y reenviar",kind="ghost"),"cons":btn("Consultar estado en el SRI",kind="ghost"),"auto":"<small>reintento automático</small>"}[a]
_ret_tbl=table(["Factura","Cliente","Motivo","Retenida hace","Intentos","Qué revisar","Acción"],[[ '<span class="mono">'+f+'</span>',c,m,h,i,badge(r,"bad" if ("sin comprobante" in r or "duplicado" in r) else ("warn" if "habilitada" in r else "neutral")),_acc_ret(a,t)] for f,c,m,h,i,r,t,a in _RET],wide=1,tid="retenidas")
_retenidas=(kpis([("Retenidas",agg("count","retenidas"),"sin autorización del SRI"),("Más de 24 h",agg("count:Retenida hace=días","retenidas"),"hay que revisarlas hoy",{"fset":"Retenida hace=días"}),("Inconsistencias",'2',"cobradas o entregadas sin autorizar"),("Posible duplicado",'1',"consultar antes de reintentar")])
  +card("Facturas retenidas",_ret_tbl+kv(("Por qué hay que mirarlas bien","una factura sin autorizar puede estar cobrada, con el libro entregado o con la comisión generada: si no se resuelve, queda una inconsistencia contable")),extra=badge("Revisión manual","warn"))
  +card("Antes de reintentar",flow([("¿Ya existe en el SRI?","consultar por la clave de acceso: si el SRI ya la tiene, se trae su autorización y no se reenvía (evita duplicados)"),("¿El dato es corregible?","identificación, RUC o correo del comprador: se corrige y se reenvía"),("¿Hay un pago cobrado?","el cliente debe recibir el comprobante en cuanto se autorice"),("¿Hay comisión o entrega de libro?","quedan marcadas como 'pendientes de autorización' hasta que se resuelva"),("¿Hay un salto en la numeración?","Contabilidad lo documenta")],horizontal=False))
  +card("Inconsistencias detectadas",table(["Tipo","Detalle","Facturas","Acción"],[
      ["Pagada y entregada sin autorizar","el cliente pagó y retiró su libro, pero la factura no tiene autorización","1",btn("Marcar como revisada",kind="ghost")],
      ["Comisión generada con factura sin autorizar","la comisión del asesor quedó calculada sobre una factura retenida","1",btn("Marcar como revisada",kind="ghost")],
      ["Posible duplicado","el SRI informa que el secuencial ya está registrado","1",btn("Consultar estado en el SRI",kind="ghost")],
      ["Saltos de numeración","secuenciales que faltan entre facturas emitidas","0","—"]],wide=0))
  +card("Si el SRI no responde: plan B",flow(["Se reintenta sola, 3 veces cada 30 minutos","Si sigue, se avisa a Secretaría y a Contabilidad","Si pasan 24 horas, Contabilidad la emite directamente en Dora","Aquí se registra el número, la clave de acceso y la fecha de autorización","La factura queda marcada 'Emitida fuera de la plataforma' y Contabilidad la revisa"],horizontal=False)
        +row(btn("Emitir en contingencia",kind="ghost")),extra=badge("Como hacían antes, pero registrado","navy")))
_salud=(kpis([("Autorizadas a la primera",'94%',"últimos 30 días"),("De la emisión a la autorización",'2 h 06 min',"promedio · incluye la espera de 2 h"),("Caídas del SRI",'3',"esta semana · lun, mié y vie"),("Retenidas más de 24 h",'2',"ahora")])
  +two(card("Por qué se retienen (30 días)",table(["Motivo","Facturas"],[["Datos del comprador inválidos","6"],["Servicio del SRI no disponible","4"],["Dora no respondió","2"],["Posible duplicado","1"]],wide=0)),
       card("Qué significa",kv(("Datos del comprador","los corrige Secretaría; se previenen validando la cédula o el RUC al facturar"),("SRI no disponible","intermitente: el sistema reintenta solo y no hace falta avisar"),("Dora no respondió","revisar la conexión; consultar el estado antes de reintentar"),("Posible duplicado","nunca se reenvía sin consultar primero"))))
  +kv(("API de Dora",badge("Por validar","warn")+'<small> · la validación técnica quedó pendiente en la sesión con Contabilidad (24 nov)</small>'),("Ver",'<a href="Dora.html">Contabilidad · Dora</a>')))
# ---- Contabilidad · Dora: Dora factura (sesión con Contabilidad, 24 nov 2026) ----
_DS=[("Módulo Adults · presencial","Servicio","00139","Ventas · Servicios educativos Adults presencial","Adults","0%","Vinculado"),
     ("Módulo Adults · virtual","Servicio","00140","Ventas · Servicios educativos Adults virtual","Adults","0%","Vinculado"),
     ("Módulo Kids","Servicio","00151","Ventas · Servicios educativos Kids","Kids","0%","Vinculado"),
     ("Módulo Teens","Servicio","00152","Ventas · Servicios educativos Teens","Teens","0%","Vinculado"),
     ("Hora one to one","Servicio","—","Ventas · Servicios educativos one to one","One to one","0%","Falta crear en Dora"),
     ("Business · grupo de empresa","Servicio","—","Ventas · Servicios educativos Business","Business","0%","Falta crear en Dora"),
     ("Inscripción a examen internacional","Servicio","00210","Ventas · Exámenes internacionales","Exámenes","0%","Vinculado"),
     ("Traducción","Servicio","00230","Ventas · Traducciones","Traducciones","15%","Vinculado"),
     ("Simulador de examen","Servicio","—","Ventas · Otros servicios","Exámenes","15%","Falta crear en Dora"),
     ("Empower B1 Combo A","Producto","1141","Ventas · Libros (descarga inventario)","Libros","0%","Vinculado"),
     ("Empower B1+ Combo B","Producto","1292","Ventas · Libros (descarga inventario)","Libros","0%","Vinculado"),
     ("Taza Cambridge","Producto","—","Ventas · Mercadería","Mercadería","15%","Falta crear en Dora")]
_ds_tbl=table(["Ítem en la plataforma","Tipo","Código en Dora","Cuenta contable en Dora","Centro de costo","IVA","Estado"],
   [[n,t,'<span class="mono">'+c+'</span>',cu,cc,iv,badge(e,"ok" if e=="Vinculado" else "warn")] for n,t,c,cu,cc,iv,e in _DS],wide=0,tid="doraserv")
_dora_serv=(filters(search("Buscar","Servicio, libro o cuenta",w="260px"),sel("Tipo",["Todos","Servicio","Producto"],w="150px"),sel("Estado",["Todos","Vinculado","Falta crear en Dora"],w="200px"),
     actions=btn("Sincronizar catálogo con Dora",None,True)+btn("Exportar Excel"))+_ds_tbl
   +kv(("Para qué","hoy toda factura llega a una sola cuenta de prestación de servicios; con cada ítem anclado a su servicio de Dora, la contabilidad sabe qué módulo o libro se vendió sin sacar otro reporte"),
       ("Carga masiva","el Excel exportado sirve para que el proveedor de Dora cargue todos los servicios y productos de una vez"),
       ("Regla","un ítem sin vincular no se puede facturar"),("Cuentas y códigos",badge("Ejemplo · el plan de cuentas lo define Contabilidad","warn"))))
_dora_pago=(table(["Forma de pago","Datos que se piden al cobrar","Cuenta en Dora","Cómo se confirma"],[
     ["Efectivo","valor, fecha, recibo de caja y persona que entrega","Caja de la sede","conteo en el cierre de caja"],
     ["Depósito","valor, fecha, número de documento, persona que deposita y cuenta de destino","Bancos","Contabilidad lo confirma contra el banco"],
     ["Transferencia","valor, fecha de la transferencia, número de documento, persona que transfiere y cuenta de destino","Bancos","Contabilidad la confirma contra el banco"],
     ["Tarjeta en físico (datáfono)","valor, fecha de pago, nombre de tarjeta, últimos 4 dígitos, lote y referencia","Tarjetas de crédito por cobrar","liquidación del banco, por lote"],
     ["Pago en línea (Bendo, Nuvei)","valor, fecha de pago, tipo, nombre del pagador, nombre de tarjeta, últimos 4 dígitos, autorización y recibo","Tarjetas de crédito por cobrar","liquidación de la pasarela, por autorización"],
     ["Retención del cliente","comprobante de retención","Retenciones recibidas","Dora la baja del SRI"],
     ["Crédito","plazo y cuotas","Cuentas por cobrar · clientes","se cancela con cada cobro"],
     ["Nota de crédito","la nota que se aplica","Cuentas por cobrar · clientes","queda ligada a la factura"]],wide=1)
   +kv(("Qué resuelve","si faltan los datos obligatorios el cobro no se guarda: ya no llegan tarjetas o transferencias registradas como efectivo y Contabilidad no corrige a mano"),
       ("Lista de campos",badge("Definida por Contabilidad · 3 dic","ok")),("Tarjetas","solo se guardan los últimos 4 dígitos, nunca el número completo"),("Cuentas contables",badge("Ejemplo · el plan de cuentas lo define Contabilidad","warn"))))
_dora_sedes=(table(["Sede","Establecimiento SRI","Punto de emisión","Centro de costo","Estado"],[
     ["Quito",'<span class="mono">001</span>','<span class="mono">001</span>',"Quito",badge("Configurado","ok")],
     ["Valle de los Chillos",'<span class="mono">002</span>','<span class="mono">001</span>',"Valle",badge("Configurado","ok")],
     ["Ambato",'<span class="mono">003</span>','<span class="mono">001</span>',"Ambato",badge("Configurado","ok")],
     ["Cuenca",'<span class="mono">004</span>','<span class="mono">001</span>',"Cuenca",badge("Por confirmar","warn")]],wide=0)
   +kv(("Una sola Dora","las sedes facturan con su propio establecimiento dentro de la misma empresa; ya no hay que abrir un sistema por sede"),
       ("Centro de costo","cada línea de la factura lleva la sede y la línea de negocio, para el estado de pérdidas y ganancias por centro de costo"),
       ("Usuarios","Secretaría y los asesores no entran a Dora: facturan desde la plataforma")))
_dora_ret=(table(["Retención","Cliente","Factura","Renta","IVA","Total retenido","Aplicada"],[
     ['<span class="mono">001-001-000004521</span>',"Andes Logística S.A.",'<a href="DetalleFactura.html">000021084</a>',"$9.80","$0.00","$9.80",badge("Aplicada al cobro","ok")],
     ['<span class="mono">001-002-000000877</span>',"Textiles del Valle Cía. Ltda.",'<a href="DetalleFactura.html">000021079</a>',"$17.50","$0.00","$17.50",badge("Por aplicar","warn")],
     ['<span class="mono">001-001-000001203</span>',"Constructora Sierra Norte",'<a href="DetalleFactura.html">000021066</a>',"$24.00","$0.00","$24.00",badge("Aplicada al cobro","ok")]],wide=1)
   +kv(("Quién las registra","Dora las baja del SRI y las aplica a la factura; nadie las envía por correo a Secretaría"),
       ("En la plataforma","solo se leen: el saldo por cobrar y el cierre de caja ya descuentan lo retenido"),
       ("Se quedan en Dora","retenciones emitidas a proveedores, liquidaciones de compra, facturas de proveedores, egresos y nómina")))
_dora_rep=(table(["Reporte","De dónde sale","Estado"],[
     ["Ventas por servicio y por libro","plataforma · mismo detalle que llega a Dora",badge("Disponible","ok")],
     ["Ventas con tarjeta por lote y referencia","plataforma · cobros",badge("Disponible","ok")],
     ["Traducciones facturadas y cobradas por período","plataforma · para pagar al traductor",badge("Disponible","ok")],
     ["Horas y pagos a profesores, por mes y por año","plataforma · payment sheet",badge("Disponible","ok")],
     ["Inventario de libros y mercadería","plataforma · stock por sede",badge("Disponible","ok")],
     ["Liquidez corriente, capital de trabajo, margen bruto por centro de costo, OPEX y ROA","Dora · pestaña Índices financieros",badge("Definidos · por validar la API","warn")]],wide=0)
   +row(btn("Arma tu reporte","ConstructorReportes.html"))
   +kv(("Reportes financieros","se leen de Dora; Contabilidad definió cinco índices (3 dic)"),("Depende de",badge("Por validar","warn")+'<small> · lo que la API de Dora permita consultar</small>')))
_dora_inicio=(two(card("Quién hace qué",table(["Tarea","Dónde"],[
       ["Vender, matricular y cobrar","Plataforma"],["Emitir facturas y notas de crédito","Dora, con los datos que le envía la plataforma"],["Autorizar en el SRI","Dora"],
       ["Cierre de caja y confirmación de transferencias","Plataforma · Contabilidad revisa y da el acuse"],["Cruce de tarjetas con la liquidación del banco","Plataforma"],
       ["Retenciones, liquidaciones, proveedores, egresos y nómina","Dora"],["Asientos y estados financieros","Dora"]],wide=0),extra=badge("Dora es el sistema contable oficial","navy")),
     card("Puesta en marcha",flow([
       ("Validar la API de Dora","formas de pago, retenciones y cierres de caja: qué se puede enviar y leer","Pendiente","now"),
       ("Lista de formas de pago y sus campos","enviada por Contabilidad el 3 dic y aplicada al cobro","Recibida","done"),
       ("Crear los servicios y productos en Dora","carga masiva con el proveedor de Dora, desde diciembre","Pendiente"),
       ("Corte de inventario al 31 de diciembre","se carga en el sistema desde el 1 de enero","Pendiente"),
       ("Índices financieros","cinco índices definidos por Contabilidad el 3 dic","Recibida","done"),
       ("Arranque de la facturación desde la plataforma","febrero de 2027, después de validar el prototipo","Previsto")],horizontal=False)))
   +card("Conexión",kv(("Estado",badge("Por validar · API de Dora","warn")),("Qué se envía a Dora","cliente, ítems con su servicio, sede (establecimiento y centro de costo), forma de pago con lote y referencia, y la causal en las notas de crédito"),
       ("Qué se recibe de Dora","número de la factura, clave de acceso, autorización del SRI, RIDE y XML, y las retenciones de clientes"),("Credenciales","las guarda el administrador; no se muestran en pantalla"))
       +row(btn("Probar conexión con Dora"),btn("Facturación en Dora y SRI","EnviosSRI.html",kind="ghost"))))
page("Dora.html","Contabilidad · Dora",shell("Contabilidad · Dora","Contabilidad · Dora",
 kpis([("Ítems del catálogo",agg("count","doraserv"),"servicios y productos que se facturan"),("Vinculados con Dora",agg("count:Estado=Vinculado","doraserv"),"con código y cuenta contable"),("Falta crear en Dora",agg("count:Estado=Falta crear en Dora","doraserv"),"no se pueden facturar todavía",{"fset":"Estado=Falta crear en Dora"}),("API de Dora","Por validar","pendiente de la revisión técnica")]),
 tabs(["Catálogo","Formas de pago","Sedes","Índices financieros","Retenciones","Reportes","Puesta en marcha"],"Catálogo",counts={"Retenciones":1},panels={
  "Índices financieros":indices_fin(),"Catálogo":_dora_serv,"Formas de pago":_dora_pago,"Sedes":_dora_sedes,"Retenciones":_dora_ret,"Reportes":_dora_rep,"Puesta en marcha":_dora_inicio}),
 subtitle="Dora factura y lleva la contabilidad; aquí se ancla cada servicio, forma de pago y sede a lo que Dora necesita"),"Contabilidad · Dora")
page("EnviosSRI.html","Envíos al SRI",shell("Facturación en Dora y SRI","Facturación",
 kpis([("En espera de envío",agg("count:Estado=En espera","envios"),"ventana de corrección de 2 h",{"fset":"Estado=En espera"}),("Sin subir",'<span data-cd-total>2</span>',"normalmente en 0: facturas que aún no salen"),
       ("Autorizadas",agg("count:Estado=Autorizada","envios"),"emitidas por Dora, con su asiento"),("Rechazadas · con error",agg("count:Estado=Rechazada","envios")+" · "+agg("count:Estado=Error de envío","envios"),"revisar y reenviar",{"fset":"Estado=Rechazada"})]),
 tabs(["Estado de las facturas","Retenidas y revisión","Salud del envío","Parámetros"],"Estado de las facturas",panels={
  "Estado de las facturas": card("Cómo sale una factura",flow([("Se confirma la venta en la plataforma","la factura queda preparada con cada servicio y libro, la sede y la forma de pago; todavía no existe en Dora ni en el SRI"),("Ventana de corrección de 2 horas","puedes corregir los datos o anularla sin dejar rastro en el SRI"),("Sale sola a Dora","pasadas las 2 horas, sin que nadie la envíe"),("Dora factura","la emite con el establecimiento de la sede, la numera, la autoriza en el SRI y registra el asiento con la cuenta de cada servicio"),("La plataforma recibe el número, la clave de acceso y el RIDE","el contador de 'sin subir' vuelve a 0 y el comprobante se envía al cliente"),("Si algo falla","se avisa a Secretaría con el motivo y se puede reintentar")],horizontal=False),extra=badge("Automático","ok"))
     +card("Estado de las facturas",filters(search("Buscar","Factura o cliente",w="240px"),sel("Estado",["Todos","En espera","Enviada","Autorizada","Rechazada","Error de envío"],w="190px"),actions=btn("Exportar Excel"))+_env_tbl
       +kv(("Ya salió","para cambiar algo se emite una nota de crédito y se refactura"),("Si el SRI la rechaza o no responde","queda retenida: ver la pestaña Retenidas y revisión"),
           ("Quién factura",'Dora, el sistema contable oficial; la plataforma ya no emite ni sube nada al SRI · <a href="Dora.html">ver catálogo y cuentas</a>'))),
  "Retenidas y revisión": _retenidas,
  "Salud del envío": _salud,
  "Parámetros": card("Parámetros del envío",form([("Ventana de corrección antes de enviar","2 horas","select",["Sin espera","1 hora","2 horas","4 horas"],True,"Tiempo para corregir o anular antes de que la factura salga"),("Reintentos automáticos","3 veces · cada 30 min","select",["No reintentar","1 vez","3 veces · cada 30 min","5 veces · cada hora"],True),("Alerta si no se autoriza en","24 horas","select",["12 horas","24 horas","48 horas"],True),("Avisar a","Secretaría y Contabilidad","text",None,False)],cols=2)+row(btn("Guardar ventana de envío",None,True)),extra=badge("Se aplica a facturas nuevas","navy"))}),
 '<script src="assets/envios.js"></script>',
 subtitle="Dora emite y autoriza cada factura; la plataforma se la envía sola 2 horas después de la venta y aquí se ve cuáles esperan, cuáles emitió Dora y cuáles quedaron retenidas"),"Envíos al SRI")

_CP=[("08:10","Camila Sánchez","Efectivo","Recibo 0427","$100.00","Conciliado"),("08:45","Martín Ortega","Efectivo","Recibo 0428","$120.00","Conciliado"),("09:20","Sofía Herrera","Efectivo","Recibo 0429","$80.00","Conciliado"),
     ("10:05","Pedro Mora","Efectivo","Recibo 0430","$150.00","Conciliado"),("11:30","Valeria Cedeño","Efectivo","Recibo 0431","$90.00","Conciliado"),("12:40","Luis Torres","Efectivo","Recibo 0432","$100.00","Conciliado"),
     ("09:00","Renata Salazar","Tarjeta de crédito","Lote 0193 · aut. 310451","$450.00","Conciliado"),("13:15","Tomás Villacrés","Tarjeta de crédito","Lote 0193 · aut. 310452","$220.00","Conciliado"),("15:00","Lucía Benítez","Tarjeta de crédito","Lote 0193 · aut. 310453","$200.00","Conciliado"),
     ("09:40","Sebastián Ríos","Transferencia","Comprobante 928390","$450.00","Conciliado"),("10:50","Isabela Aguirre","Transferencia","Comprobante 928391","$280.00","Conciliado"),("11:15","Gabriela Núñez","Transferencia","Otro banco · IB-90312","$330.00","Diferencia"),
     ("14:20","Dana Pérez","Transferencia","Comprobante 928392","$200.00","Conciliado"),("16:05","Daniela Ríos","Transferencia","Comprobante 928393","$160.00","Conciliado"),("16:50","Andrés Pazmiño","Depósito","Papeleta 55120","$230.00","Conciliado")]
_bp={"Conciliado":badge("Conciliado","ok"),"Diferencia":badge("Diferencia","bad")}
_cc_pagos=(kpis([("Pagos del día",agg("count","cc_pagos"),"15 en total · $3,160.00"),("Conciliados",agg("count:Verificación=Conciliado","cc_pagos"),"coinciden con el banco o el datáfono"),("Con diferencia",agg("count:Verificación=Diferencia","cc_pagos"),"revisar antes de cerrar",{"fset":"Verificación=Diferencia"})])
   +filters(search("Buscar","Estudiante o comprobante",w="260px"),sel("Método",["Todos","Efectivo","Tarjeta de crédito","Transferencia","Depósito"],w="190px"),actions=btn("Exportar Excel"))
   +table(["Hora","Estudiante","Método","Comprobante","Monto","Verificación"],[[h,e,m,c,mo,_bp[v]] for h,e,m,c,mo,v in _CP],wide=1,tid="cc_pagos")
   +kv(("Cada pago","lleva su comprobante adjunto y su fecha de cierre; ya no se imprime ni se pega en una hoja"),("Verificación","cada transferencia se compara con el extracto del banco; la interbancaria se concilia por monto y fecha"))+row(btn("Verificar transferencias","VerificarTransferencias.html",kind="ghost")))
_cc_ventas=(table(["Factura","Cliente","Total","Crédito","Cobrado hoy","Saldo"],[
   ['<span class="mono">000021113</span>',"Renata Salazar","$250.00","No","$250.00","$0.00"],['<span class="mono">000021112</span>',"Sebastián Ríos","$235.00","No","$235.00","$0.00"],
   ['<span class="mono">000021114</span>',"Tomás Villacrés","$500.00",badge("Sí · 30 días","navy"),"$250.00","$250.00"],['<span class="mono">000021115</span>',"Lucía Benítez","$380.00",badge("Sí · 15 días","navy"),"$190.00","$190.00"],
   ['<span class="mono">000021116</span>',"Isabela Aguirre","$250.00","No","$250.00","$0.00"],['<span class="mono">000021120</span>',"Daniela Ríos","$495.00","No","$495.00","$0.00"]],wide=0)
   +kv(("Facturado hoy","$2,110.00 · 6 facturas"),("A crédito","2 facturas · saldo $440.00"),("Cobros de ventas de hoy","$1,470.00"),("Cuotas de ventas anteriores","$1,690.00 · completan los $3,160.00 de la lista de pagos")))
_cc_mat=(table(["Matrícula","Estudiante","Curso","Valor","Factura","Asesor"],[
   ['<span class="mono">001-202603270</span>',"Renata Salazar","Adults B1 · 0001-2026-0767","$250.00","000021113","Carla M."],['<span class="mono">001-202603271</span>',"Sebastián Ríos","Cambridge B1 Preliminary · examen","$235.00","000021112","Carla M."],
   ['<span class="mono">001-202603272</span>',"Tomás Villacrés","Adults A2 · 0001-2026-0620","$500.00","000021114","Andrea S."],['<span class="mono">001-202603273</span>',"Lucía Benítez","Kids 2 · 0001-2026-0328","$380.00","000021115","Luis P."],
   ['<span class="mono">001-202603274</span>',"Isabela Aguirre","Adults A1 · 0001-2026-0430","$250.00","000021116","Carla M."],['<span class="mono">001-202603275</span>',"Daniela Ríos","Adults B2 · 0001-2026-0838","$495.00","000021120","Andrea S."]],wide=0)
   +kv(("Matrículas del día","6"),("Cada matrícula","ligada a su factura; las que no tienen factura aparecen en rojo en 'Matrículas sin factura'")))
_VCH=[("Renata Salazar","000021113","310451","450.00","310451","450.00","voucher_310451.jpg",True),
      ("Tomás Villacrés","000021114","310452","220.00","310425","220.00","voucher_310452.jpg",True),
      ("Lucía Benítez","000021115","310453","200.00","310453","200.00","Falta",False)]
def _vch_row(n,f,sa,sv,va,vv,adj,ok):
    return [c2(n,"factura "+f+" · anexada"),
            '<span class="nowrap"><span class="mono" data-vch-sis-aut>'+sa+'</span> · $<span data-vch-sis-val>'+sv+'</span></span>',
            '<div class="vch-in"><input class="ctl rec-in" data-vch-aut value="'+va+'" aria-label="Autorización del voucher de '+n+'"><input class="ctl rec-in" data-vch-val value="'+vv+'" aria-label="Valor del voucher de '+n+'"></div>',
            '<span data-vch-adj data-adjunto="'+("1" if ok else "0")+'">'+adj+'</span> <label class="btn btn-ghost vch-file">'+("Cambiar" if ok else "Adjuntar")+'<input type="file" accept="image/*,application/pdf" hidden data-vch-file></label>',
            '<span class="badge badge-neutral" data-vch-res>—</span>',
            '<button type="button" class="btn btn-ghost" data-vch-fix hidden>Corregir en el sistema</button>']
_cc_tarj=(card("Cierre de lote del datáfono",table(["Datáfono y lote","Vouchers","Total del cierre de lote","Total en el sistema","Diferencia","Foto del cierre de lote"],[
      ["Datafast · Banco Pichincha · lote 0193","3",'<input type="number" step="0.01" class="ctl rec-in" data-lote-in value="870.00" aria-label="Total del cierre de lote">','<span data-lote-sis>$870.00</span>','<span class="badge badge-ok" data-lote-dif>Cuadra</span>',
       '<span data-lote-adj data-adjunto="1">cierre_lote_0193.jpg</span> <label class="btn btn-ghost vch-file">Cambiar<input type="file" accept="image/*,application/pdf" hidden data-lote-file></label>']],wide=0)
     +kv(("Qué se hace","se escribe el total que imprime el datáfono al cerrar el lote y se adjunta su foto; la plataforma lo compara con la suma de los vouchers")),extra=badge("Reemplaza la hoja con vouchers pegados","navy"))
   +card("Vouchers de tarjeta",table(["Cliente y factura","En el sistema (autorización · valor)","Lo que dice el voucher","Voucher adjunto","Verificación","Acción"],[_vch_row(*r) for r in _VCH],wide=0)
     +'<p class="cc-res" data-vch-resumen aria-live="polite"></p>'
     +kv(("Qué se verifica","que el valor y la referencia (autorización) del voucher sean los del sistema; el voucher se adjunta como foto"),("Anexo","cada voucher queda ligado a su factura y al cierre de lote; ya no se pega nada en una hoja"),("Copia amarilla y recibos","se guardan como archivo en el pago, junto al voucher"),
         ("Respaldo","el archivo digital reemplaza la copia física que se conservaba; el plazo de conservación lo define Contabilidad")),extra=badge("Valor y referencia","ok")))
_cc_obs=(kpis([("Observaciones abiertas",'<span data-cc-abiertas>1</span>',"de Contabilidad, sobre la versión enviada"),("Versión enviada",'v1',"23 oct 17:40"),("Plazo de revisión","1 día","Contabilidad responde con un acuse"),])
   +table(["Observación","Documento","Quién","Estado","Acción"],[
     [c2("La referencia del comprobante no coincide con el extracto (otro banco)","pago de Gabriela Núñez · transferencia $330.00"),"Lista de pagos",c2("Contabilidad","23 oct 17:52"),'<span class="badge badge-warn" data-obs-estado data-obs>Abierta</span>','<button type="button" class="btn" data-obs-corregir>Corregir solo este pago</button>'],
     [c2("Falta el plazo del crédito","factura 000021115 · Lucía Benítez"),"Lista de ventas",c2("Contabilidad","23 oct 17:52"),badge("Resuelta","ok"),"—"]],wide=0,hide=())
   +kv(("Antes","cualquier error obligaba a reimprimir toda la caja"),("Ahora","se corrige solo el ítem observado y se reenvía una versión nueva; el resto no cambia y queda el rastro de cada versión")))
_cc_hist=('<ol class="proc" data-cc-log>'
   +'<li class="is-done"><span class="p-t">Contabilidad observó el pago de Gabriela Núñez</span><span class="p-d">23 oct 17:52 · La referencia no coincide con el extracto</span></li>'
   +'<li class="is-done"><span class="p-t">Caja cerrada y enviada a Contabilidad (v1)</span><span class="p-d">23 oct 17:40 · Secretaría Quito · listas de pagos, ventas y matrículas</span></li>'
   +'<li class="is-done"><span class="p-t">Cuadre verificado</span><span class="p-d">23 oct 17:35 · efectivo, tarjetas y transferencias contra el sistema</span></li></ol>')
_cc_cuadre=card("Cuadre de caja",table(["Método","En el sistema","Contado o confirmado","Diferencia"],[
   ["Efectivo","$640.00",'<input type="number" step="0.01" class="ctl rec-in" value="640.00" data-cuadre-in aria-label="Efectivo contado">','<span class="badge badge-ok" data-cuadre-dif data-sis="640">Cuadra</span>'],
   ["Tarjeta de crédito","$870.00",'<span data-cuadre-val="870">$870.00 · cierre del lote 0193</span>','<span class="badge badge-ok" data-cuadre-dif data-sis="870">Cuadra</span>'],
   ["Transferencias y depósitos","$1,650.00",'<span data-cuadre-val="1650">$1,650.00 · extracto del banco</span>','<span class="badge badge-ok" data-cuadre-dif data-sis="1650">Cuadra</span>']],wide=0)
   +'<p class="cc-res is-ok" data-cuadre-res aria-live="polite"></p>',extra=badge("Cambia el efectivo y verás la diferencia","navy"))
page("CierreCaja.html","Cierre de caja",shell("Cierre de caja · Quito · 23 oct","Facturación",
 hero([("Caja","Quito"),("Fecha de cierre","23 oct 2026"),("Responsable","Secretaría Quito"),("Versión",'<span data-cc-ver>v1</span>'),("Estado",'<span class="badge badge-warn" data-cc-estado>Con observaciones</span>'),("Acuse de Contabilidad",'<span data-cc-acuse>Pendiente</span>')],
   '<button type="button" class="btn btn-primary" data-cc-enviar aria-disabled="true">Reenviar a Contabilidad</button>'+btn("Descargar paquete PDF")+btn("Exportar Excel"),
   tag='<span class="hero-code">CC-2026-1023-Q</span>'+badge("Sin papel","ok")),
 _cc_cuadre,
 card("Qué reemplaza",flow([("Se arman solas las tres listas","pagos, ventas (con las facturas a crédito) y matrículas del día"),("Se verifica el cuadre","efectivo contra lo contado; tarjetas y transferencias contra el datáfono y el banco"),("Tarjetas: voucher, cierre de lote y factura juntos","cada voucher se adjunta como foto, se compara con el sistema y queda anexado a su factura; ya no se pegan en una hoja"),("Se cierra y se envía a Contabilidad","con su versión; no se imprime nada ni se arman copias"),("Contabilidad revisa y confirma","el acuse digital reemplaza la copia que regresaba firmada"),("Queda el respaldo","para la auditoría: cada versión, quién cambió qué y el acuse")],horizontal=False),extra=badge("Reemplaza las impresiones","navy")),
 tabs(["Lista de pagos","Lista de ventas","Lista de matrículas","Tarjetas y vouchers","Revisión de Contabilidad","Historial"],"Lista de pagos",counts={"Revisión de Contabilidad":1,"Tarjetas y vouchers":2},panels={
   "Tarjetas y vouchers":_cc_tarj,
   "Lista de pagos":_cc_pagos,"Lista de ventas":_cc_ventas,"Lista de matrículas":_cc_mat,"Revisión de Contabilidad":_cc_obs,"Historial":card("Historial de versiones",_cc_hist)}),
 '<script src="assets/cierre.js"></script>',
 subtitle="Las listas de pagos, ventas y matrículas se entregan a Contabilidad en digital, con versión, correcciones solo de lo observado y acuse"),"Cierre de caja")

_VTD=json.loads(r'''{"PG-1101": {"estudiante": "Sebastián Ríos", "factura": "000021112", "banco": "Banco Pichincha", "valor": "$450.00", "fecha": "23 oct", "sistema": "928390", "lista": "928390", "conf": "928390", "conf_fecha": "23 oct"}, "PG-1102": {"estudiante": "Isabela Aguirre", "factura": "000021116", "banco": "Banco Pichincha", "valor": "$280.00", "fecha": "23 oct", "sistema": "928391", "lista": "928391", "conf": "928391", "conf_fecha": "23 oct"}, "PG-1103": {"estudiante": "Gabriela Núñez", "factura": "000021074", "banco": "Otro banco (interbancaria)", "valor": "$330.00", "fecha": "23 oct", "sistema": "IB-90312", "lista": "IB-90312", "conf": "6720458", "conf_fecha": "23 oct"}, "PG-1104": {"estudiante": "Dana Pérez", "factura": "000021111", "banco": "Banco Pichincha", "valor": "$200.00", "fecha": "23 oct", "sistema": "928392", "lista": "928392", "conf": "928392", "conf_fecha": "23 oct"}, "PG-1105": {"estudiante": "Daniela Ríos", "factura": "000021120", "banco": "Banco Pichincha", "valor": "$160.00", "fecha": "23 oct", "sistema": "928393", "lista": "928393", "conf": "928393", "conf_fecha": "23 oct"}}''')
def _vt_ok(d): return d["sistema"]==d["lista"]==d["conf"] and d["fecha"]==d["conf_fecha"]
_vt_tbl=table(["Pago","Estudiante","Banco","Valor","Comprobante en el sistema","Confirmación de Contabilidad","Resultado"],[
   ['<span class="mono">'+k+'</span>',d["estudiante"],d["banco"],d["valor"],'<span class="mono" data-vt-sis="'+k+'">'+d["sistema"]+'</span>','<span class="mono">'+d["conf"]+'</span>','<span class="badge badge-'+("ok" if _vt_ok(d) else "bad")+'" data-vt-res="'+k+'">'+("Coincide" if _vt_ok(d) else "Diferencia")+'</span>'] for k,d in _VTD.items()],hide=(2,),wide=1,tid="vt")
_vt_opts="".join('<option value="'+k+'">'+k+' · '+d["estudiante"]+' · '+d["valor"]+'</option>' for k,d in _VTD.items())
_vt_mail=('<article class="mail" aria-label="Confirmación de pago de Contabilidad"><dl class="mail-head"><div><dt>De</dt><dd>Contabilidad · Cambridge School of Languages</dd></div><div><dt>Asunto</dt><dd><b data-vt-mail-asunto>Confirmación de pago</b></dd></div></dl>'
          '<div class="mail-body"><p>Se confirmó el pago en el banco con estos datos:</p>'
          '<dl class="mail-data"><div><dt>Número de factura</dt><dd data-vt-mail-factura>—</dd></div><div><dt>Valor pagado</dt><dd data-vt-mail-valor>—</dd></div><div><dt>Forma de pago</dt><dd data-vt-mail-pago>—</dd></div><div><dt>Detalle</dt><dd data-vt-mail-detalle>—</dd></div><div><dt>Comprobante</dt><dd data-vt-mail-comprobante>—</dd></div></dl>'
          '<small>Así llegaba por correo y había que buscarlo con el número de comprobante. Ahora la plataforma lo compara sola.</small></div></article>')
page("VerificarTransferencias.html","Verificar transferencias",shell("Verificar transferencias · 23 oct","Facturación",
 kpis([("Transferencias del día",agg("count","vt"),"del cierre de caja de Quito"),("Coinciden en todo",agg("count:Resultado=Coincide","vt"),"sistema, lista de pagos y Contabilidad"),("Con diferencia",agg("count:Resultado=Diferencia","vt"),"revisar y corregir",{"fset":"Resultado=Diferencia"})]),
 card("Qué cambia",flow([("Contabilidad confirma el pago en la plataforma","registra el número oficial, el valor y la fecha del banco"),("La plataforma compara sola","lo registrado, la lista de pagos y la confirmación: valor, fecha y detalles"),("Si coincide, queda verificado","sin buscar el correo ni imprimir nada"),("Si no coincide, se corrige solo ese dato","queda en el audit log y la lista de pagos y el cierre de caja se actualizan solos")],horizontal=False),extra=badge("Reemplaza buscar el correo","navy")),
 card("Transferencias del día",filters(search("Buscar","Nº de comprobante o estudiante",w="280px"),sel("Resultado",["Todos","Coincide","Diferencia"],w="170px"),actions=btn("Exportar Excel"))+_vt_tbl
   +kv(("Búsqueda","escribe parte del número de comprobante (por ejemplo 92839) y aparecen todos los que lo contienen"),("Interbancarias","su número suele ser distinto al documento oficial del banco; aquí se ve la diferencia y se corrige"))),
 card("Comparar un pago",'<div class="field vt-pick"><label for="vt-sel">Pago a comparar</label><select id="vt-sel" class="ctl" data-vt-select>'+_vt_opts+'</select></div>'
   +'<div class="vt-grid" data-vt-detalle role="table" aria-label="Comparación campo por campo"></div>'
   +'<p class="cc-res is-ok" data-vt-resultado aria-live="polite"></p>'
   +row('<button type="button" class="btn btn-primary" data-vt-corregir>Corregir en el sistema</button>',btn("Validar pago",kind="ghost")),extra=badge("Campo por campo","navy"))
 +two(card("Confirmación de Contabilidad",_vt_mail),
      card("Por qué pasa con las interbancarias",kv(("Qué ocurre","en una transferencia de otro banco el número del comprobante del cliente es distinto al documento oficial del banco"),("Qué se hace","se registra el número oficial y el del cliente queda como referencia"),("Antes","había que modificar el sistema y reimprimir los comprobantes de la caja"),("Ahora","se corrige en el pago; la lista de pagos y el cierre de caja se actualizan solos")
         )+'<h4 class="section-title">Cambios de esta sesión</h4><ol class="proc" data-vt-log><li class="is-done"><span class="p-t">Sin correcciones todavía</span><span class="p-d">Pulsa "Corregir en el sistema" en el pago con diferencia</span></li></ol>'))
 +'<script type="application/json" id="vt-data">'+json.dumps(_VTD,ensure_ascii=False)+'</script><script src="assets/verificar.js"></script>',
 subtitle="Contabilidad confirma el pago en la plataforma y esta compara sola con lo registrado y con la lista de pagos"),"Verificar transferencias")

_LP=[("LP-4471","Carla M.","Quito","Andrea Villacís","Matrícula 001-202603224 · factura 000021121","$545.00","Pagado","209832","Registrado en caja · 23 oct 10:21","ver"),
     ("LP-4472","Diego R.","Valle","Roberto Salgado","Kids · módulo 1 · factura 000021122","$225.00","Pagado","209833","Registrado en caja · 23 oct 11:05","ver"),
     ("LP-4475","Ana P.","Cuenca","Martín Ortega","Cuota 3 · factura 000021099","$160.00","Pagado","209835","Falta conciliar con Datafast","conc"),
     ("LP-4473","Sofía L.","Ambato","Camila Sánchez","Cuota 2 · factura 000021094","$475.00","Pendiente","—","—","reen"),
     ("LP-4476","Carla M.","Quito","Daniela Ríos","Módulo 11 · matrícula 001-202603275","$250.00","Pendiente","—","—","reen"),
     ("LP-4474","Carla M.","Quito","Luis Torres","Tutoría 4 h · factura 000021104","$60.00","Vencido","—","—","nuevo")]
_EL={"Pagado":badge("Pagado","ok"),"Pendiente":badge("Pendiente","warn"),"Vencido":badge("Vencido","neutral")}
def _acc_lp(a):
    return {"ver":btn("Ver comprobante",kind="ghost"),"conc":btn("Conciliar con Datafast",kind="ghost"),"reen":btn("Reenviar link",kind="ghost"),"nuevo":btn("Generar de nuevo",kind="ghost")}[a]
_lp_tbl=table(["Link","Creado por","Cliente","Concepto","Monto","Estado","Autorización","En caja","Acción"],[
   ['<span class="mono">'+i+'</span>',c2(cr,sd),cl,co,mo,_EL[es],'<span class="mono">'+au+'</span>',cj,_acc_lp(ac)] for i,cr,sd,cl,co,mo,es,au,cj,ac in _LP],hide=(),wide=3,tid="links")
page("LinksPago.html","Links de pago",shell("Links de pago · Datafast","Facturación",
 kpis([("Links generados",agg("count","links"),"del 19 al 23 oct"),("Pagados",agg("count:Estado=Pagado","links"),"con código de autorización"),("Pendientes",agg("count:Estado=Pendiente","links"),"esperando el pago",{"fset":"Estado=Pendiente"}),("Falta conciliar",agg("count:En caja=Falta","links"),"pagados sin confirmar en Datafast",{"fset":"En caja=Falta"})]),
 card("Qué cambia",flow([("Comercial genera el link ligado a la factura o matrícula","ya no queda suelto: el link sabe a qué pago corresponde"),("El cliente paga","Datafast devuelve el código de autorización y el comprobante"),("El pago se registra solo","en la factura, con su autorización y su comprobante; Secretaría lo ve en la Caja del día"),("Se verifica con el historial","buscando por el código de autorización (por ejemplo 209832), sin entrar a la factura ni imprimir nada")],horizontal=False),extra=badge("Antes: sacar el comprobante de la factura e imprimirlo","warn")),
 card("Historial de links",filters(search("Buscar","Código de autorización, cliente o link",w="300px"),sel("Estado",["Todos","Pagado","Pendiente","Vencido"],w="150px"),sel("Sede",["Todas","Quito","Valle","Ambato","Cuenca"],w="140px",col=False),actions=btn("Importar historial de Datafast")+btn("Exportar Excel"))+_lp_tbl
   +kv(("Búsqueda","escribe el código de autorización, por ejemplo 209832, y aparece el link, la factura y el comprobante"),("Quién ve qué","cada asesor ve sus links; Secretaría y Contabilidad ven los de su sede aunque los haya creado Comercial"),("Datafast",badge("Propuesta · sujeto a lo que Datafast exponga")+'<small> · sin conexión directa, se importa su reporte de transacciones</small>'))),
 two(card("Comprobante del link LP-4471",kv(("Cliente","Andrea Villacís"),("Concepto","Matrícula 001-202603224 · factura 000021121"),("Monto","$545.00"),("Código de autorización",'<span class="mono">209832</span>'),("Lote","0193"),("Tarjeta","Visa · terminada en 4242"),("Fecha","23 oct 2026 · 10:21"),("Estado de Datafast",badge("Aprobada","ok")),("Registrado por","la plataforma, al recibir el aviso de Datafast"))
       +row(btn("Descargar comprobante PDF",kind="ghost")),extra=badge("Guardado en la factura y en el pago","ok")),
     card("Generar un link de pago",form([("Cliente","Camila Sánchez","select",["Camila Sánchez","Daniela Ríos","Luis Torres"],True),("Ligar a","Cuota 2 · factura 000021094 · $475.00","select",["Cuota 2 · factura 000021094 · $475.00","Módulo 11 · matrícula 001-202603275 · $250.00","Tutoría 4 h · factura 000021104 · $60.00"],True,"Obligatorio: así el pago se registra solo en la factura"),("Monto","475.00","number",None,True),("Vence en","7 días","select",["3 días","7 días","15 días"],True),("Enviar por","Correo","select",["Correo","Correo y WhatsApp"],True,"WhatsApp es una propuesta aparte")],cols=2)+row(btn("Generar link de pago",None,True))))
 ,
 subtitle="Los links nacen ligados a la factura; al pagarse, el pago se registra solo con su autorización y su comprobante"),"Links de pago")

DOC_SVG="data:image/svg+xml;utf8,"+urllib.parse.quote('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 260 160"><rect x="4" y="4" width="252" height="152" rx="10" fill="#F7F7F5" stroke="#8A93A6" stroke-width="2"/><rect x="20" y="30" width="62" height="78" rx="6" fill="#D6DCEA"/><g fill="#8A93A6"><rect x="100" y="34" width="130" height="10" rx="4"/><rect x="100" y="56" width="104" height="10" rx="4"/><rect x="100" y="78" width="118" height="10" rx="4"/><rect x="100" y="100" width="80" height="10" rx="4"/></g><text x="20" y="136" font-family="monospace" font-size="12" fill="#5E6573">Documento de identidad · imagen adjunta</text></svg>')
page("EntregaCertificado.html","Entregar certificado",shell("Entregar certificado","Exámenes",
 '<div class="deliver"><div class="deliver-main">'
 +card("1 · Identifica al candidato",
   form([("Candidato","Paula Ortiz · PAS AB123456 · TOEFL iBT","select",["Paula Ortiz · PAS AB123456 · TOEFL iBT"],True,"Solo aparecen los que tienen el certificado listo para retirar")],cols=1)
   +facts([("Candidato",'<a href="Ficha360.html">Paula Ortiz</a>'),("Documento",'<span class="mono">PAS AB123456</span>'),("Examen","TOEFL iBT · 26 sep 2026"),("Factura",'<a href="DetalleFactura.html">000021020</a> · pagada'),("Sede","Valle"),("Certificado","recibido en la sede el 22 oct")]))
 +card("2 · Resultado y certificado",
   form([("Puntaje obtenido","96","number",None,True),("Nivel","B2","select",["A2","B1","B2","C1","C2"],True),("Número del certificado","TOEFL-2026-77412","text",None,True),("Fecha de emisión","2026-10-15","date",None,True)],cols=4)
   +'<div class="checks"><label class="check"><input type="checkbox" data-check><span><b>El nombre y el examen del certificado coinciden con el candidato</b><small>Se compara con la inscripción y la factura</small></span></label>'
   '<label class="check"><input type="checkbox" data-check><span><b>El certificado original está completo y en buen estado</b><small>Es el documento físico que se entrega al candidato</small></span></label></div>')
 +card("3 · Identificación del candidato",
   '<div class="doc-req" data-cert-doc>'+field("Documento de identidad (foto o PDF)","","file",None,True,"Cédula o pasaporte. Reemplaza la fotocopia")
   +'<div class="doc-status" data-doc-status role="status"><b>Falta la identificación del candidato</b><span>Cédula o pasaporte, en foto o PDF</span></div></div>'
   +'<div class="checks"><label class="check"><input type="checkbox" data-check><span><b>El documento corresponde a quien retira el certificado</b><small>Se compara la foto y el nombre con la persona que está en la sede</small></span></label></div>')
 +card("4 · Firma de recepción",'<div data-signer-wrap>'+form([("¿Quién firma?","El candidato","select",["El candidato","Un representante autorizado"],True,"Si firma otra persona debe traer una autorización")],cols=1)+'</div>'+seg(["En esta tablet","Desde el celular (QR)"],[_firma_tab,_firma_qr],label="Cómo firma"))
 +'</div><aside class="deliver-aside">'
 +card("Al confirmar",flow([("Se guarda la firma","con fecha, hora y quién entregó"),("Se genera el acta en PDF","con el certificado, la identificación y la firma"),("Se archiva en el expediente","del candidato, junto con la imagen de su documento"),("Sale por correo","el acta, para que el candidato la conserve"),("El examen pasa a Entregado","y queda el comprobante ante un reclamo")],horizontal=False))
 +card("Quién entrega",kv(("Entrega","Secretaría Valle"),("Fecha y hora","23 oct 2026 · se toma al confirmar"),("Papel","ninguno: sin fotocopia de la cédula ni copia firmada")))
 +'</aside></div><script src="assets/entregas.js"></script><script src="assets/certificado.js"></script>',
 foot('<button type="button" class="btn btn-primary" data-sig-confirm data-next="ActaCertificado.html">Confirmar entrega y generar acta</button>',btn("Volver a exámenes","ExamenesInternacionales.html",kind="ghost")),
 subtitle="Verifica el certificado y la identificación, y recoge la firma: todo queda archivado en digital"),"Entregar certificado")

page("ActaCertificado.html","Acta de entrega de certificado",shell("Acta de entrega CE-2026-0107","Exámenes",
 two('<article class="receipt" aria-label="Acta de entrega de certificado">'
   '<header class="receipt-head"><img src="assets/logo.webp" alt="Cambridge School of Languages"><div class="rc-num"><span class="mono">CE-2026-0107</span><small>Acta de entrega de certificado</small></div></header>'
   '<h2>Acta de entrega de certificado internacional</h2>'
   '<dl><dt>Candidato</dt><dd>Paula Ortiz</dd><dt>Documento</dt><dd class="mono">Pasaporte AB123456</dd><dt>Examen</dt><dd>TOEFL iBT · 26 de septiembre de 2026</dd><dt>Resultado</dt><dd>96 puntos · nivel B2</dd>'
   '<dt>Certificado</dt><dd class="mono">TOEFL-2026-77412</dd><dt>Fecha y hora</dt><dd>23 de octubre de 2026 · 11:20</dd><dt>Sede</dt><dd>Valle</dd><dt>Entregó</dt><dd>Secretaría Valle</dd><dt>Recibió</dt><dd data-sig-por>El candidato</dd></dl>'
   '<div class="receipt-sign"><div><div class="sig-line"><img data-sig-img src="'+SIGN_SVG+'" alt="Firma de quien recibe"></div><span>Firma de quien recibe</span><small data-sig-via>Firmado en la tablet de la sede</small></div>'
   '<div><div class="sig-line"><img data-cert-doc-img src="'+DOC_SVG+'" alt="Identificación del candidato"></div><span>Identificación presentada</span><small>archivada en el expediente</small></div></div>'
   '<footer class="receipt-foot"><span>Código de verificación <span class="mono">CE0107-4M8Z</span></span><span>Documento digital · comprobante de entrega</span></footer></article>',
   card("Qué pasó al confirmar",flow([("Firma capturada","en la tablet · 23 oct 11:20","Hecho","done"),("Acta generada y archivada","en el expediente de Paula Ortiz · Exámenes internacionales","Hecho","done"),("Identificación archivada","imagen del documento junto al acta; sin fotocopia","Hecho","done"),("Enviada por correo","al candidato · 11:20","Hecho","done"),("Examen marcado como Entregado","con el puntaje y el nivel registrados","Hecho","done"),("Audit log","quién entregó, cuándo y con qué documento","Hecho","done")],horizontal=False)
      +kv(("Ante un reclamo","esta acta, con la firma y la identificación, prueba que el certificado se entregó a quien correspondía"),("Datos personales",badge("A confirmar")+'<small> · la imagen de la identificación es un dato sensible: acceso restringido y plazo de conservación por definir</small>'))
      +row(btn("Descargar acta PDF",None,True),btn("Reenviar acta por correo"),btn("Volver a exámenes","ExamenesInternacionales.html",kind="ghost")),extra=badge("Entregado","ok")),ratio="7fr 5fr")
 +'<script src="assets/entregas.js"></script><script src="assets/certificado.js"></script>',
 subtitle="Comprobante digital de la entrega, con la firma y la identificación del candidato"),"Acta de entrega de certificado")


# Cambio de curso, horario o modalidad: la matrícula se conserva (no se borra y se vuelve a crear)
_cb_cursos=[("0001-2026-0983 · Virtual · Lu-Ma-Mi-Ju 07:00–09:00 · inicia 26 oct","Virtual",0),("0001-2026-0985 · Virtual · Sábados 14:00–18:00 · inicia 31 oct","Virtual",0),("0001-2026-0990 · Presencial Quito · Sábados 09:00–13:00 · inicia 31 oct","Presencial",30),("0001-2026-0991 · Presencial Quito · Lu-Mi 18:00–21:00 · inicia 2 nov","Presencial",45)]
_cb_ops="".join(f'<option value="{t}" data-mod="{m}" data-diff="{d}">{t}</option>' for t,m,d in _cb_cursos)
def _cb_sel(label, attr, opts, hint=""):
    i=_nid(); return f'<div class="field"><label for="{i}">{label}</label><select id="{i}" class="ctl" {attr}>{opts}</select>{f"<small class=field-hint>{hint}</small>" if hint else ""}</div>'
_cb_form=('<div data-cambio><div class="form-grid cols-2">'
  +_cb_sel("Nuevo curso u horario","data-cb-curso",_cb_ops,"Si cambia de Virtual a Presencial es un cambio de modalidad")
  +_cb_sel("Avance del curso actual","data-cb-avance","<option>El curso no ha iniciado</option><option>Menos del 50 %</option><option>Entre 50 % y 79 %</option><option>80 % o más</option>","Lo calcula el sistema con las sesiones dictadas")
  +_cb_sel("Clasificación del estudiante","data-cb-clas","<option>Nueva</option><option>Reingreso (exestudiante)</option><option>Continuidad</option>","Viene de la matrícula")
  +'</div><div class="field" data-cb-justif hidden><label for="cbj">Justificación académica<em>*</em></label><textarea id="cbj" class="ctl" rows="3" placeholder="Motivo del cambio: obligatorio cuando lo autoriza Académico"></textarea></div></div>')
_cb_res=(kv(("Tipo",'<span data-cb-tipo></span>'),("Quién decide",'<span data-cb-decide></span>'),("Quién mueve al estudiante",'<span data-cb-mueve></span>'),("Nota de crédito y refactura",'<span data-cb-nc></span>'))
  +'<p class="plan-nota" data-cb-rol></p>'
  +row('<button type="button" class="btn btn-primary" data-cb-aprobar>Registrar el cambio</button>',btn("Cancelar","DetalleMatricula.html",kind="ghost")))
_cb_antes=card("Antes y después",table(["","Antes","Después"],[["Matrícula","001-202602794","001-202602794 · se conserva"],["Fecha de venta","28 ago 2026","28 ago 2026 · se conserva"],["Curso y horario",'<span data-cb-ant></span>','<span data-cb-des></span>'],["Comisión","Carla M. · 4 % virtual","Sin cambio: es la misma venta"]],wide=0)
  +kv(("Reporte de nuevos estudiantes · octubre",'<b>68</b> en la plataforma · <small>en TeamDesk bajaba a 67 porque la matrícula se borraba y se volvía a crear (por eso 64 frente a 68)</small>'),("Por qué","el cambio queda como un movimiento dentro de la misma matrícula, así los reportes y las comisiones no se descuadran y el asesor ya no lleva un Excel aparte")),extra=badge("La matrícula no se borra","ok"))
_cb_hist=card("Movimientos de la matrícula",'<ul class="timeline" data-cb-hist><li class="is-done"><span class="p-t">Matrícula creada</span><span class="p-d">28 ago 2026 · Carla M. · curso 0001-2026-0767</span></li></ul>')
page("CambioMatricula.html","Cambio de matrícula",shell("Cambio de curso, horario o modalidad","Estudiantes",
 hero([("Estudiante",'<a href="Ficha360.html">María Andrade</a>'),("Matrícula",'<a href="DetalleMatricula.html">001-202602794</a>'),("Curso actual","0001-2026-0767 · Virtual"),("Horario actual","Lu-Ma-Mi-Ju 19:00–21:00"),("Módulo","7 · B1"),("Asesor","Carla M.")],tag=badge("En curso","navy")),
 two(card("Qué quieres cambiar",_cb_form),card("Quién lo autoriza y qué pasa",_cb_res)),
 _cb_antes,_cb_hist,
 '<script src="assets/cambio.js"></script>',
 subtitle="Comercial solo gestiona el cambio si el estudiante es nuevo y el curso no ha iniciado; después decide Académico"),"Cambio de curso, horario o modalidad")

# RIDE: representación impresa de la factura electrónica, en PDF con diseño (antes se enviaba en Word)
_ride_items=[("00139","1","Servicios educativos · Nivel B1 · módulos 7–8","500.00","50.00","450.00"),("00139","1","Servicios educativos · Nivel B1+ · módulos 9–10","500.00","50.00","450.00"),("1141","1","Empower B1 Combo A","40.00","0.00","40.00"),("1292","1","Empower B1+ Combo B","40.00","0.00","40.00")]
_ride_rows="".join(f'<tr><td class="mono">{c}</td><td class="n">{q}</td><td>{d}</td><td class="n">{pu}</td><td class="n">{dc}</td><td class="n">{t}</td></tr>' for c,q,d,pu,dc,t in _ride_items)
_ride=f'''<div class="ride" id="ride-doc">
<div class="ride-head"><div><img src="assets/logo.webp" alt="Cambridge School of Languages" class="ride-logo"><p><b>CAMBRIDGE SCHOOL OF LANGUAGES</b><br>RUC 1790000000001 · Quito · Av. Amazonas y NN. UU.<br>Obligado a llevar contabilidad: SÍ</p></div>
 <div class="ride-box"><b>FACTURA</b><span class="mono">No. 001-001-000021090</span><small>Ambiente: Producción · Emisión: Normal</small></div></div>
<div class="ride-auth"><div><small>Número de autorización</small><span class="mono">2808202601179234567800110010010000210901234567813</span></div><div><small>Fecha y hora de autorización</small><b>28 ago 2026 · 12:12</b></div></div>
<div class="ride-cli"><div><small>Cliente</small><b>María Andrade</b></div><div><small>Identificación</small><b>1712345678</b></div><div><small>Fecha de emisión</small><b>28 ago 2026</b></div><div><small>Correo</small><b>maria.andrade@ejemplo.com</b></div></div>
<table class="ride-t"><thead><tr><th>Código</th><th class="n">Cant.</th><th>Descripción</th><th class="n">P. unitario</th><th class="n">Descuento</th><th class="n">Total</th></tr></thead><tbody>{_ride_rows}</tbody></table>
<div class="ride-foot"><div><small>Forma de pago</small><p>Transferencia $490.00 · Tarjeta de crédito $490.00</p><small>Información adicional</small><p>Venta multi-módulo · matrículas 001-202602794 a 797 · Quito</p></div>
 <table class="ride-tot"><tr><td>Subtotal 0 %</td><td class="n">$1,080.00</td></tr><tr><td>Descuento</td><td class="n">-$100.00</td></tr><tr><td>IVA</td><td class="n">$0.00</td></tr><tr><th>Valor total</th><th class="n">$980.00</th></tr></table></div>
<p class="ride-note">Representación impresa del comprobante electrónico autorizado por el SRI. Se genera como PDF con el XML autorizado.</p></div>'''
page("RIDE.html","RIDE de la factura",shell("RIDE de la factura 000021090","Facturación",
 kv(("Formato","PDF con diseño (antes se enviaba en Word y se veía mal)"),("Incluye","clave de acceso, autorización del SRI, ítems con su código, totales y forma de pago"),("Se envía","por correo junto con el XML, al emitirse y cuando se reenvía"))
 +row(btn("Descargar RIDE en PDF",None,True),btn("Enviar RIDE por correo"),btn("Volver a la factura","DetalleFactura.html",kind="ghost")),
 _ride,
 subtitle="Vista previa de lo que recibe el cliente"),"RIDE de la factura")

page("RegistrarMovimiento.html","Registrar movimiento",shell("Registrar movimiento de inventario","Movimientos y pedidos",
 form(title="Datos", fields=["Tipo (ingreso / salida / traslado / devolución)","Libro","Cantidad","Sede origen","Sede destino (solo traslado)","Vinculado a (factura / curso / pedido / nota de crédito)","Observación"]),
 note("Una salida sin factura o curso vinculado pide justificación y se marca para revisión.","warn"),
 foot(btn("Registrar movimiento",None,True,"Se actualiza el stock de la sede y el movimiento queda en el historial con tu usuario.","Movimientos.html"),btn("Cancelar","Movimientos.html")),
 subtitle="Reemplaza los ajustes a mano en TeamDesk"),"Registrar movimiento")

# 39 Nuevo pedido a proveedor
page("NuevoPedido.html","Nuevo pedido",shell("Nuevo pedido a proveedor","Movimientos y pedidos",
 form(title="Datos", fields=["Proveedor (Books & Bits)","Sede destino","Fecha estimada de entrega"]),
 card("Ítems", table(["Libro","Stock actual","Comprometido","Sugerido","Cantidad a pedir"],[["Adults B1 Student Book","-2","5","6","6"],["Kids 2 Workbook","-1","4","4","4"],["Teens A2","5","3","—","0"]])+note("Sugerido = comprometido por cursos que abren − stock disponible.")),
 foot(btn("Enviar pedido",None,True,"El pedido queda En camino y se notifica a Secretaría de la sede para registrar el ingreso cuando llegue.","Movimientos.html"),btn("Cancelar","Movimientos.html")),
 subtitle="Pedido con cantidades sugeridas por el forecast de cursos"),"Nuevo pedido a proveedor")

# 40 Nuevo usuario
page("NuevoUsuario.html","Nuevo usuario",shell("Nuevo usuario","Usuarios y roles",
 form(title="Datos", fields=["Nombres y apellidos","Email","Rol (Admin / Dir. Comercial / Coord. Académica / Asesor / Secretaría / Profesor)","Sedes visibles","Estado","2FA obligatorio (sí / no)"]),
 card("Permisos del rol elegido", li(["Crear estudiante · Aplicar descuento hasta 10% · Ver solo su sede","No puede: aprobar profesores, exportar base completa, ver otras sedes"])+note("La matriz completa se edita en Usuarios y roles → Matriz de permisos.")),
 foot(btn("Guardar usuario",None,True,"Se crea el usuario y recibe un correo para definir su contraseña. El alta queda en el audit log.","Usuarios.html",save="usuarios"),btn("Cancelar","Usuarios.html")),
 subtitle="Un usuario, un rol, las sedes que le corresponden"),"Nuevo usuario")

# 41 Nueva sede
page("NuevaSede.html","Nueva sede",shell("Nueva sede","Configuración",
 form(title="Datos", fields=["Nombre","Ciudad","Dirección","Teléfono","Aulas","Responsable","Estado (activa / próxima)"]),
 note("Al crear la sede aparece en el selector global, en filtros y en la matriz de visibilidad por rol. Inventario arranca en cero."),
 foot(btn("Guardar sede",None,True,"La sede queda disponible en toda la plataforma. "+AUDIT,"Configuracion.html"),btn("Cancelar","Configuracion.html")),
 subtitle="Preparado para Quito Norte y las que vengan"),"Nueva sede")

# 42 Nuevo nivel
page("NuevoNivel.html","Nuevo nivel",shell("Nuevo nivel del catálogo","Configuración",
 two(form(title="Datos", fields=[("Programa","English for Adults (ESL)",'select',PROGRAMAS,True),("Nivel","C1",'select',[n for n,_ in NIVELES],True,"Según la tabla nivel ↔ módulo"),("Módulos que lo componen","15–16",'text',None,True,"Automático desde la tabla"),("Horas totales","36",'number',None,True,"18 h por módulo"),("Precio virtual","580",'number',None,True),("Precio presencial","630",'number',None,True),("Libro asociado","Empower C1 Advanced",'text'),"Vigencia del precio"]),
     card("Tabla nivel ↔ módulo vigente", tabla_niveles())),
 note("Los precios tienen vigencia: una venta usa el precio vigente a su fecha. Cambiar el precio no altera facturas emitidas."),
 foot(btn("Guardar nivel",None,True,"El nivel queda disponible para nuevas ventas y cursos. "+AUDIT,"Configuracion.html"),btn("Cancelar","Configuracion.html")),
 subtitle="Catálogo configurable sin desarrollador"),"Nuevo nivel")

# 43 Nueva regla de aprobación
page("NuevaRegla.html","Nueva regla",shell("Nueva regla de aprobación","Configuración",
 form(title="Datos", fields=["Nombre de la regla","Entidad (descuento / profesor / asignación / exportación / tarifa)","Condición (ej. descuento > 10%)","Quién aprueba (rol)","Notificar a","Vigencia","Estado"]),
 note("Toda acción que cumpla la condición queda bloqueada hasta que el rol aprobador decida en la bandeja de aprobaciones."),
 foot(btn("Guardar regla",None,True,"La regla queda activa y se aplica desde ahora. "+AUDIT,"Configuracion.html"),btn("Cancelar","Configuracion.html")),
 subtitle="Las reglas de negocio viven en configuración, no en código"),"Nueva regla de aprobación")

# ===== Sesión administrativa (3 dic 2026): personal y horas extras, contratos docentes por curso, precios y márgenes,
# indexados entre sedes, presupuestos y compromisos. Todos los datos son ficticios. =====
_PROP=badge("Propuesta · fuera del alcance del contrato actual")
_REQ3=badge("Requerimiento · 3 dic · alcance por validar")
def _apr(a,b): return row(btn(a,None,True),btn(b,kind="ghost"),gap=8)

# --- Personal y horas extras ---
_HEX=[
 [c2("Lorena Paz","Secretaría académica"),"Quito","Sá 17 oct",c2("Lu–Vi","08:00–17:00"),"4",c2("Jornada de exámenes","08:00–12:00 · autorizó Coord. Académica"),badge("Por aprobar","warn"),_apr("Aprobar horas extras","Rechazar horas extras")],
 [c2("Mateo Cárdenas","Asistente administrativo"),"Quito","Mi 21 oct",c2("Lu–Vi","09:00–18:00"),"2",c2("Cierre de caja con diferencia","18:00–20:00 · autorizó Administración"),badge("Por aprobar","warn"),_apr("Aprobar horas extras","Rechazar horas extras")],
 [c2("Daniela Ríos","Asesora comercial"),"Valle","Ju 15 oct",c2("Lu–Vi","10:00–19:00"),"3",c2("Feria en centro comercial","19:00–22:00 · autorizó Dirección Comercial"),badge("Aprobada","ok"),"—"],
 [c2("Fernando Lema","Mantenimiento"),"Ambato","Do 11 oct",c2("Lu–Sá","07:00–15:00"),"5",c2("Adecuación de aulas","08:00–13:00 · autorizó Administración"),badge("Aprobada","ok"),"—"],
 [c2("Lorena Paz","Secretaría académica"),"Quito","Ma 6 oct",c2("Lu–Vi","08:00–17:00"),"1",c2("Entrega de certificados","17:00–18:00 · autorizó Coord. Académica"),badge("Aprobada","ok"),"—"],
 [c2("Sara Quishpe","Recepción"),"Ambato","Vi 9 oct",c2("Lu–Vi","08:00–17:00"),"2",c2("Sin motivo registrado","17:00–19:00 · nadie autorizó"),badge("Rechazada","bad"),"—"],
 [c2("Iván Torres","Coordinación académica"),"Valle","Sá 24 oct",c2("Lu–Vi","09:00–18:00"),"4",c2("Clase abierta para padres","09:00–13:00 · autorizó Gerencia"),badge("Por aprobar","warn"),_apr("Aprobar horas extras","Rechazar horas extras")]]
_hex_ap=(filters(search("Buscar","Colaborador o motivo…"),sel("Estado",["Todos","Por aprobar","Aprobada","Rechazada"]),sel("Mes",["Octubre 2026","Septiembre 2026"],col=False),actions=btn("Exportar"))
 +table(["Colaborador","Sede","Fecha","Horario habitual","Horas","Motivo","Estado","Acción"],_HEX,sede=1,hide=(1,),wide=5,tid="hex"))
_hex_qr=two(card("Código QR de la sede",'<div class="qrbox">'+qr_svg(11)+'<div class="qr-side"><b>Un código por sede</b><p>Está impreso en la cartelera del personal. Al escanearlo se abre este formulario con el nombre y el horario habitual del colaborador ya cargados.</p></div></div>'
   +kv(("Quién registra","el propio colaborador, con su usuario, el mismo día en que hace las horas extras: el registro es personal e intransferible"),("Verificación","Administración verifica cada registro contra el horario ordinario y contra quien aprobó"),("Quién aprueba","Administración, comparando con el horario habitual y con quién autorizó"),("Ambato","deja el reporte en papel y PDF: registra igual que Quito y Valle"),("Reemplaza","el formulario de Google y la hoja de respuestas que Contabilidad separa por mes y calcula a mano"))),
  form(title="Registrar horas extras",fields=[("Colaborador","Lorena Paz · Secretaría académica · Quito","text",None,True),("Sede (automático)","Quito"),("Horario ordinario","Lu–Vi 08:00–17:00","select",["Lu–Vi 08:00–17:00","Lu–Vi 09:00–18:00","Lu–Vi 06:30–16:00","Lu–Vi 07:15–12:15","Sábado · jornada ordinaria"],True,"se precarga desde la ficha; se puede cambiar si ese día tuvo otro horario"),("Día en que hizo las horas extras","2026-10-24","date",None,True),("Desde","08:00","time",None,True),("Hasta","12:00","time",None,True),
     ("Aprobado por","Coord. Académica","select",["Coord. Académica","Administración","Dirección Comercial","Gerencia"],True,"quien autorizó antes de hacerlas; recibe un aviso"),("Día y duración (calculado)","Sábado · 4 h 00 min"),("Trabajo realizado","Jornada de exámenes","textarea",None,True,"Obligatorio: Administración lo revisa al aprobar")],cols=2)
   +row(btn("Registrar horas extras",None,True)))
_hex_rep=(kpis([("Horas aprobadas en octubre","11","4 colaboradores"),("Mes anterior","7","+4 horas"),("Con recargo del 50 %","3","entre semana, después de la jornada"),("Con recargo del 100 %","8","sábados, domingos y feriados")])
 +card("Reporte para Contabilidad · octubre 2026",table(["Colaborador","Sede","Recargo 50 %","Recargo 100 %","Total horas","Mes anterior","Motivos"],[
   [c2("Lorena Paz","Secretaría académica"),"Quito","1","0","1","3","Entrega de certificados"],
   [c2("Daniela Ríos","Asesora comercial"),"Valle","3","0","3","2","Feria en centro comercial"],
   [c2("Fernando Lema","Mantenimiento"),"Ambato","0","5","5","2","Adecuación de aulas"],
   [c2("Mateo Cárdenas","Asistente administrativo"),"Quito","2","0","2","0","Por aprobar · no entra todavía"]],sede=1,hide=(1,),wide=6)
   +kv(("Qué recibe Contabilidad","solo las horas aprobadas, por colaborador y por tipo"),("Quién calcula y paga","Contabilidad, en el rol de Dora; la plataforma no calcula el valor de la hora"),("Observación de Contabilidad","cada registro queda en OK o con la corrección que hizo Contabilidad, como en la hoja mensual actual"),("Permisos","los permisos aprobados con descuento del rol van en el mismo reporte"),("Variación","se compara con el mes anterior para explicar por qué subió la nómina"),("Corte","el 25 de cada mes"))
   +row(btn("Enviar reporte de horas extras a Contabilidad",None,True),btn("Exportar Excel")),extra=badge("3 de 4 listas","navy")))
_REQ14=badge("Requerimiento · 14 dic · alcance por validar")
_PER=[
 [c2("Sara Quishpe","Recepción"),"Ambato",c2("Solicitud","Enfermedad o cita médica"),c2("Ma 27 oct","08:00–11:00 · 3 horas"),c2("No requiere","—"),c2("Certificado médico","validado por el IESS"),badge("Por aprobar","warn"),_apr("Aprobar permiso","Negar permiso")],
 [c2("Mateo Cárdenas","Asistente administrativo"),"Quito",c2("Solicitud","Asuntos personales"),c2("Vi 30 oct","1 día"),c2("Lorena Paz","con planificación adjunta"),c2("Documento de respaldo","adjunto"),badge("Por aprobar","warn"),_apr("Aprobar permiso","Negar permiso")],
 [c2("Daniela Ríos","Asesora comercial"),"Valle",c2("Justificación","Calamidad doméstica"),c2("Lu 19 oct","1 día"),c2("No requiere","—"),c2("Sin respaldo","pedido el 20 oct"),badge("Falta el respaldo","bad"),"—"],
 [c2("Iván Torres","Coordinación académica"),"Valle",c2("Solicitud","Fallecimiento de un familiar"),c2("14–16 oct","3 días"),c2("Coord. Académica Quito","con planificación adjunta"),c2("Acta de defunción","adjunta"),badge("Procede","ok"),c2("Sin descuento","licencia de ley")],
 [c2("Lorena Paz","Secretaría académica"),"Quito",c2("Solicitud","Asuntos personales"),c2("Ju 8 oct","14:00–17:00 · 3 horas"),c2("No requiere","—"),c2("Documento de respaldo","adjunto"),badge("Procede","ok"),c2("Cargo a vacaciones","3 horas")],
 [c2("Fernando Lema","Mantenimiento"),"Ambato",c2("Solicitud","Asuntos personales"),c2("Sá 3 oct","1 día"),c2("Sin reemplazo","no adjuntó planificación"),c2("Sin respaldo","—"),badge("No procede","neutral"),c2("—","pedido con 12 horas de anticipación")]]
_hex_per=(kpis([("Solicitudes del mes",agg("count","per"),"octubre 2026"),("Por aprobar",agg("count:Estado=Por aprobar","per"),"Administración y Gerencia General",{"fset":"Estado=Por aprobar"}),("Falta el respaldo",agg("count:Estado=Falta el respaldo","per"),"no se puede resolver",{"fset":"Estado=Falta el respaldo"})])
 +filters(search("Buscar","Colaborador o motivo…"),sel("Estado",["Todos","Por aprobar","Falta el respaldo","Procede","No procede"]),actions=btn("Exportar"))
 +table(["Colaborador","Sede","Asunto y motivo","Cuándo","Reemplazo","Respaldo","Estado","Resolución"],_PER,sede=1,hide=(1,),wide=2,tid="per")
 +two(form(title="Solicitud de permiso, licencia o justificación",fields=[("Colaborador","Mateo Cárdenas · Asistente administrativo · Quito","text",None,True),("Cédula y cargo (automático)","1700000035 · Asistente administrativo"),
     ("Asunto","Solicitud","select",["Solicitud","Justificación"],True,"justificación: la ausencia ya ocurrió"),("Motivo","Asuntos personales","select",["Calamidad doméstica","Asuntos personales","Enfermedad o cita médica","Maternidad","Fallecimiento","Otros"],True),
     ("Por","Días","select",["Horas","Días"],True),("Desde","2026-10-30","date",None,True),("Hasta","2026-10-30","date",None,True),("Tiempo pedido (calculado)","1 día"),
     ("Reemplazo autorizado","Lorena Paz · Secretaría académica","text",None,False,"quien cubre sus actividades; queda avisado"),("Planificación para el reemplazo (archivo)","","file",None,False,"obligatoria si necesita reemplazo"),
     ("Respaldo (archivo)","","file",None,True,"certificado médico, acta de defunción, nacido vivo u otro documento"),("Detalle","Trámite personal en el Registro Civil","textarea",None,False)],cols=2)
     +row(btn("Solicitar permiso",None,True)),
   card("Reglas del registro",kv(("Anticipación","la solicitud se presenta con 48 horas de anticipación; después de ese plazo entra como justificación"),("Respaldo por motivo","enfermedad: certificado o permiso médico; maternidad: certificado de nacido vivo; fallecimiento: acta de defunción; asuntos personales y otros: documento de respaldo"),("Certificado médico de reposo","debe estar validado por el IESS"),("Reemplazo","si necesita reemplazo, adjunta la planificación y la persona queda avisada"),("Quién resuelve","Administración y Gerencia General: Procede o No procede, con observaciones"),("Cómo se descuenta","lo define Gerencia o Administración al aprobar: cargo a vacaciones, sin descuento o descuento del rol"),("Reemplaza","el registro en papel de solicitud de permiso, licencia o justificación de personal"))
     +flow([("Solicita","el colaborador","","done"),("Revisa","Administración","","now"),("Resuelve","Gerencia General","","")],horizontal=True),extra=_REQ14)))
_hex_col=(filters(search("Buscar","Nombre o cargo…"),sel("Estado",["Todos","Activo","Ex colaborador"]),actions=btn("Exportar"))
 +table(["Colaborador","Sede","Cargo","Ingreso","Horario habitual","Estado"],[
   [c2("Lorena Paz","cumpleaños 14 mar"),"Quito","Secretaría académica","2022-02-01","Lu–Vi 08:00–17:00",badge("Activo","ok")],
   [c2("Mateo Cárdenas","cumpleaños 2 ago"),"Quito","Asistente administrativo","2024-06-17","Lu–Vi 09:00–18:00",badge("Activo","ok")],
   [c2("Daniela Ríos","cumpleaños 30 nov"),"Valle","Asesora comercial","2023-09-04","Lu–Vi 10:00–19:00",badge("Activo","ok")],
   [c2("Iván Torres","cumpleaños 9 ene"),"Valle","Coordinación académica","2021-01-11","Lu–Vi 09:00–18:00",badge("Activo","ok")],
   [c2("Fernando Lema","cumpleaños 21 jul"),"Ambato","Mantenimiento","2020-03-02","Lu–Sá 07:00–15:00",badge("Activo","ok")],
   [c2("Sara Quishpe","cumpleaños 5 may"),"Ambato","Recepción","2025-01-13","Lu–Vi 08:00–17:00",badge("Activo","ok")],
   [c2("Renata Viteri","salió en ago 2026"),"Quito","Asesora comercial","2022-05-09","—",badge("Ex colaborador","neutral")]],sede=1,hide=(1,),wide=0,tid="colab")
 +kv(("Ficha","foto, cédula, fecha de nacimiento y edad, celular, cargo y sede, contacto de emergencia, horario habitual, documentos y fecha de ingreso y salida"),("Tipo de vínculo","en nómina o por servicios, y si trabaja de forma presencial: de ahí sale el conteo por sede"),("Para qué se exporta","eventos, desayunos y comunicados: cuántas personas participan por sede"),("Se conecta con","horas extras, reclutamiento administrativo y usuarios de la plataforma")))
page("HorasExtras.html","Personal y horas extras",shell("Personal y horas extras","Personal y horas extras",
 '<p class="chips">'+_PROP+'</p>',
 kpis([("Registros del mes",agg("count","hex"),"octubre 2026"),("Por aprobar",agg("count:Estado=Por aprobar","hex"),"esperan a Administración",{"fset":"Estado=Por aprobar"}),("Horas registradas",agg("sum:Horas","hex","int"),"según filtros"),("Rechazadas",agg("count:Estado=Rechazada","hex"),"sin motivo o sin autorización",{"fset":"Estado=Rechazada"})]),
 tabs(["Por aprobar","Registro por QR","Permisos y licencias","Reporte a Contabilidad","Colaboradores"],"Por aprobar",panels={"Por aprobar":_hex_ap,"Registro por QR":_hex_qr,"Permisos y licencias":_hex_per,"Reporte a Contabilidad":_hex_rep,"Colaboradores":_hex_col},counts={"Por aprobar":3,"Permisos y licencias":2}),
 subtitle="Horas extras y permisos: el colaborador registra, Administración aprueba y Contabilidad recibe el reporte para el rol"),"Personal y horas extras")

# --- Contratos docentes por curso ---
_CTR=[
 [c2("P. Gómez","Quito · $7.00/h"),c2("Adults B1 Virtual","0001-2026-0767 · virtual · Lu-Ma-Mi-Ju 19:00–21:00"),"Quito",c2("5 oct – 20 nov","36 h"),"$252.00",badge("Aceptado","ok"),c2("3 oct 09:14","código A7K2-91QF")],
 [c2("P. Gómez","Quito · $7.00/h"),c2("Adults A2","0001-2026-0620 · presencial · Lu-Mi 14:00–16:00"),"Valle",c2("14 oct – 5 dic","60 h"),"$420.00",badge("Aceptado","ok"),c2("12 oct 18:40","código K3M8-22ZT")],
 [c2("L. Vega","Valle · $6.50/h"),c2("Kids 2 Tarde","0001-2026-0655 · presencial · Ma-Ju 15:00–17:00"),"Valle",c2("27 oct – 17 dic","48 h"),"$312.00",badge("Pendiente de aceptar","warn"),c2("enviado hace 2 días","2 recordatorios")],
 [c2("M. Castro","Ambato · $6.50/h"),c2("Teens A2","0001-2026-0701 · presencial · Lu-Mi 16:00–18:00"),"Ambato",c2("19 oct – 9 dic","48 h"),"$312.00",badge("Sin aceptar · curso iniciado","bad"),c2("enviado hace 6 días","aviso al coordinador")],
 [c2("A. Ruiz","Quito · $6.50/h"),c2("One to one · Grupo Nova","0001-2026-0810 · one to one Business · 10 h"),"Quito",c2("26 oct – 27 nov","10 h"),"$65.00",badge("Pendiente de aceptar","warn"),c2("enviado hoy","—")],
 [c2("C. Valverde","Ambato · $7.00/h"),c2("Adults A1","0001-2026-0688 · presencial · Ma-Ju 18:00–20:00"),"Ambato",c2("1 sep – 22 oct","60 h"),"$420.00",badge("Terminado","neutral"),c2("29 ago 11:02","código P9D4-07RB")],
 [c2("T. Tinoco","Cuenca · $6.50/h"),c2("Adults B1","0001-2026-0745 · virtual · Lu-Mi 09:00–11:00"),"Cuenca",c2("12 oct – 2 dic","48 h"),"$312.00",badge("Aceptado","ok"),c2("10 oct 08:31","código T1V6-58HC")]]
_ctr_doc=('<div class="plain"><p><b>Contrato civil de prestación de servicios profesionales</b></p>'
 '<p>Entre Cambridge School of Languages y <b>«Nombres del profesor»</b>, con cédula <b>«Cédula»</b>, se acuerda la prestación de servicios de enseñanza para el curso <b>«Código y nombre del curso»</b>, sede <b>«Sede»</b>, modalidad <b>«Modalidad»</b>, del <b>«Fecha de inicio»</b> al <b>«Fecha de fin»</b>, en el horario <b>«Días y horas»</b>, por <b>«Horas del curso»</b> horas a <b>«Tarifa por hora»</b> por hora.</p>'
 '<p>Las horas se pagan contra la payment sheet aprobada del mes y la factura del profesor, que se entrega dentro de los cinco primeros días de cada mes. Las sesiones fuera de estas fechas o por encima de estas horas no se pagan sin un contrato nuevo.</p></div>')
_NE=[["Implementación pedagógica","Clases dinámicas y centradas en el estudiante, predominio del inglés, materiales institucionales y terminar el contenido del módulo en las horas asignadas","Sesiones y observación de clase"],
 ["Seguimiento académico y evaluación","Asistencia y notas al día, evaluaciones según el cronograma, seguimiento a estudiantes con dificultades, follow up intermedio, reporte final y encuesta de cierre","Notas, asistencia y seguimiento del curso"],
 ["Comunicación académica","Comunicación permanente con Coordinación, reportar novedades a tiempo y responder los mensajes institucionales","Novedades del curso"],
 ["Grupo de comunicación del curso","Crear el grupo oficial con la nomenclatura institucional, mensaje de bienvenida, recordatorios y comunicados","Curso · grupo de Teams"],
 ["Cumplimiento administrativo","Contrato aceptado, factura y documentos a tiempo, payment sheet por el canal oficial, pedir materiales con anticipación, cumplir el horario y marcar entrada y salida","Contratos docentes y payment sheet"],
 ["Ambiente de aprendizaje","Usar el aula asignada, cuidar mobiliario y equipos, supervisar recreos y controlar el uso de dispositivos","Reporte de novedades de la sede"]]
_ctr_adm=(kpis([("Contratos",agg("count","ctr"),"cursos de este período"),("Aceptados",agg("count:Estado=Aceptado","ctr"),"firmados en el portal",{"fset":"Estado=Aceptado"}),("Pendientes de aceptar",agg("count:Estado=Pendiente de aceptar","ctr"),"con recordatorio diario",{"fset":"Estado=Pendiente de aceptar"}),("Sin aceptar con curso iniciado",agg("count:Estado=Sin aceptar · curso iniciado","ctr"),"sus sesiones no entran al pago",{"fset":"Estado=Sin aceptar · curso iniciado"})])
 +tabs(["Contratos","Plantilla y datos","Reglas y recordatorios","Responsabilidades docentes"],"Contratos",panels={
  "Contratos":filters(search("Buscar","Profesor o curso…"),sel("Estado",["Todos","Aceptado","Pendiente de aceptar","Sin aceptar · curso iniciado","Terminado"],w="230px"),actions=btn("Enviar recordatorio de contrato")+btn("Exportar"))
    +table(["Profesor","Curso","Sede","Vigencia","Valor del contrato","Estado","Aceptación"],_CTR,sede=2,hide=(2,),wide=1,tid="ctr"),
  "Plantilla y datos":two(card("Plantilla del contrato",_ctr_doc+row(btn("Editar plantilla de contrato")),extra=badge("Se llena sola","ok")),
     card("De dónde sale cada dato",table(["Dato","Sale de"],[["Nombres, cédula y RUC","Ficha del profesor"],["Tarifa por hora","Tarifa aprobada con la calculadora"],["Curso, código, sede y modalidad","Curso asignado"],["Fechas, horario y horas","Sesiones generadas del curso, sin feriados"],["Valor del contrato","Horas del curso × tarifa"]],wide=0)
       +kv(("Nadie escribe el contrato","se genera al asignar el profesor al curso; no se imprime"),("Histórico","todos los contratos quedan en la ficha del profesor, con el PDF aceptado")))),
  "Reglas y recordatorios":two(card("Del curso asignado al pago",flow([("Coordinación asigna el profesor al curso","grupal de 48 a 60 horas u one to one desde 10 horas"),("Se genera el contrato del curso","con los datos del curso y la tarifa aprobada"),("El profesor recibe el aviso","correo y notificación en su portal"),("El profesor acepta en el portal","queda fecha, hora y código de verificación"),("Las sesiones entran a la payment sheet","solo las que caen dentro de las fechas y horas del contrato")],horizontal=False)),
     card("Reglas",kv(("Un contrato por curso","un profesor con seis cursos tiene seis contratos; también el one to one"),("Aceptar en el portal","equivale a la firma: reemplaza imprimir, firmar y archivar"),("Firma electrónica con proveedor externo",badge("Por definir","warn")),("Recordatorio","cada 24 horas al profesor hasta que acepte"),("A los 3 días","aviso al coordinador de la sede"),("Curso iniciado sin aceptar","las sesiones se registran pero quedan retenidas en la payment sheet"),("Sesiones fuera del contrato","no se pueden registrar después de la fecha de fin ni por encima de las horas; hace falta una adenda"),("Cambio de tarifa","genera contrato nuevo para los cursos que aún no empiezan"),("Factura del profesor","la emite y la entrega dentro de los cinco primeros días de cada mes; el pago sale con las retenciones de ley"),("Horas que no se pagan","las inasistencias que cubrió un reemplazo y las horas que se recortan si cambia la planificación del curso"),("Si no va a continuar","avisa por escrito con al menos diez días de anticipación"),("Cláusulas fijas","derechos de autor del material, confidencialidad, relación civil, protección de datos, videovigilancia y arbitraje: van en la plantilla y no se editan por curso")))),
  "Responsabilidades docentes":two(card("Responsabilidades dentro del modelo Cambridge New Edge",table(["Ámbito","Qué se espera del profesor","Dónde se ve"],_NE,wide=1)
       +kv(("Anexo del contrato","el profesor las lee y las acepta junto con el contrato del curso"),("Seguimiento","lo que la plataforma ya registra se marca solo; lo demás lo confirma Coordinación"))),
     card("Autoevaluación del profesor",li(["Planifico clases dinámicas y comunicativas","Uso materiales institucionales y recursos digitales","Promuevo el uso predominante del inglés","Monitoreo y doy retroalimentación constante","Cubro el contenido del módulo dentro del tiempo asignado","Registro asistencia y calificaciones en la plataforma","Entrego el follow up y el reporte final del curso"])
       +kv(("Cuándo","al cierre de cada curso, en el portal del profesor"),("Para qué","Coordinación la compara con la observación de clase y la encuesta de los estudiantes")),extra=_REQ14)),
 },counts={"Contratos":7}))
_ctr_pro="".join([
 card("Contratos por aceptar",table(["Curso","Fechas","Horas y tarifa","Valor","Acción"],[
   [c2("Kids 2 Tarde","0001-2026-0655 · Valle · presencial · Ma-Ju 15:00–17:00"),"27 oct – 17 dic",c2("48 h","$6.50 por hora"),"$312.00",btn("Aceptar contrato",None,True)]],wide=0)
   +info_line("Al aceptar confirmas las fechas, el horario, las horas y la tarifa de este curso. Queda registrado con fecha, hora y un código de verificación."),extra=badge("1 pendiente","warn")),
 card("Contrato del curso · Kids 2 Tarde",_ctr_doc.replace("«Nombres del profesor»","Lucía Vega").replace("«Cédula»","1700000021").replace("«Código y nombre del curso»","0001-2026-0655 · Kids 2 Tarde").replace("«Sede»","Valle de los Chillos").replace("«Modalidad»","presencial").replace("«Fecha de inicio»","27 oct 2026").replace("«Fecha de fin»","17 dic 2026").replace("«Días y horas»","martes y jueves de 15:00 a 17:00").replace("«Horas del curso»","48").replace("«Tarifa por hora»","$6.50")+row(btn("Descargar contrato en PDF"))),
 card("Mis contratos anteriores",table(["Curso","Fechas","Horas","Valor","Estado"],[
   [c2("Kids 2 Tarde","0001-2026-0590 · Valle"),"1 sep – 22 oct","48","$312.00",badge("Terminado","neutral")],
   [c2("Kids 1 Mañana","0001-2026-0511 · Valle"),"6 jul – 27 ago","48","$312.00",badge("Terminado","neutral")]],wide=0))])
page("ContratosDocente.html","Contratos docentes",shell("Contratos docentes por curso","Contratos docentes",
 only("PRO",_ctr_pro),only("ADM,GER,DIR,SUC,COO",_ctr_adm),
 subtitle="Un contrato por cada curso asignado: se llena solo, el profesor lo acepta en su portal y sin aceptación no hay pago"),"Contratos docentes")

# --- Nuevo candidato: la contratación empieza con la ficha ---
page("NuevoCandidato.html","Nuevo candidato",shell("Nuevo candidato","Contratación",
 form(title="Datos del candidato",fields=[("Nombres y apellidos","Tomás Herrera","text",None,True),("Cédula o pasaporte","1700000048","text",None,True,"Si ya postuló en otra sede, se muestra su historial antes de crear la ficha"),("Email","t.herrera@ejemplo.com","email",None,True),("Teléfono","099 000 0048","tel"),
   ("Sede","Quito","select",["Quito","Valle de los Chillos","Ambato","Cuenca"],True),("Vacante","Adults A1 Sábados","select",["Adults A1 Sábados","Kids 2 Mañana","Teens B1 Virtual · Lu-Ju 17:00","Business English · Ma-Ju 07:00"],True),
   ("Origen","LinkedIn","select",["LinkedIn","Sitio web","Referido","Bolsa de empleo","Otro"]),("Perfil","Certificado","select",["No certificado","Certificado","Nativo"],True,"Define la base de la calculadora de tarifa")]),
 form(title="Documentos obligatorios para crear la ficha",fields=[("Hoja de vida (archivo)","","file",None,True,"Sin este documento no se puede crear la ficha"),("Certificado de antecedentes penales (archivo)","","file",None,True,"Sin este documento no se puede crear la ficha; vigencia máxima 30 días"),("Cédula o pasaporte (archivo)","","file",None,True,""),("Título o certificación (archivo)","","file",None,False,"Se puede subir después, antes de la clase demostrativa")]),
 card("Qué pasa al crear la ficha",flow([("Queda el registro del candidato","aunque el proceso se detenga, con el motivo"),("Todas las sedes lo ven","si vuelve a postular en otra sede, aparece su historial"),("Empieza el flujo","referencias, entrevista, clase demostrativa, MOCK, calculadora de tarifa y aprobaciones"),("Sin documentos obligatorios","el botón de crear queda bloqueado")],horizontal=False)),
 foot(btn("Crear ficha del candidato",None,True),btn("Cancelar","ContratacionProfesores.html")),
 subtitle="La contratación empieza con la ficha: ningún candidato queda sin registro"),"Nuevo candidato")

# --- Precios y márgenes ---
# PVP públicos; los costos del proveedor son de ejemplo (no se publican los reales).
_LIB=[("Empower A1 SB with digital pack 2nd Ed","61691 · ISBN 9781108961691","Adults",62.00,83.00),("Empower Digital Pack with eBook 2nd Ed","61523 · ISBN 9781108961523","Adults",49.60,68.00),("Complete Advanced SB with digital pack 3rd Ed","93891 · ISBN 9781009293891","Adults",62.50,83.00),
      ("Prepare 5 SB with eBook 2E","29780 · ISBN 9781009029780","Teens",34.70,47.50),("Prepare 5 WB with Digital Pack 2E","30502 · ISBN 9781009030502","Teens",20.10,27.50),("Super Minds 2Ed Level 3 SB with eBook","12276 · ISBN 9781108812276","Kids",31.40,41.00),("Super Minds 2Ed Level 3 WB with Digital Pack","09303 · ISBN 9781108909303","Kids",20.60,27.00),
      ("Pippa and Pop 2 Pupil's Book with Digital Pack","78401 · ISBN 9781108978401","Eaglets",25.30,34.00),("Pippa and Pop 2 Activity Book","78425 · ISBN 9781108978425","Eaglets",17.30,23.75)]
def _mlib(n,cod,prog,costo,precio):
    import math
    m=(precio-costo)/precio*100; need=math.ceil(costo/0.73*4)/4
    ok=m>=26.95
    return [c2(n,"Cód. "+cod),prog,f"${costo:,.2f}",f"${precio:,.2f}",f"{m:.1f}%","—" if ok else f"${need:,.2f}","—" if ok else f"${need-precio:,.2f}",badge("Cumple","ok") if ok else badge("Bajo el objetivo","bad")]
_pm_lib=(kpis([("Libros en el catálogo",agg("count","mlib"),"con costo cargado"),("Bajo el objetivo",agg("count:Estado=Bajo el objetivo","mlib"),"margen menor al 27 %",{"fset":"Estado=Bajo el objetivo"}),("Margen promedio",agg("avg:Margen","mlib","pct"),"objetivo: 27 %")])
 +filters(search("Buscar","Título, código o ISBN…"),sel("Programa",["Todos","Adults","Teens","Kids","Eaglets"]),sel("Estado",["Todos","Cumple","Bajo el objetivo"]),actions=btn("Exportar"))
 +table(["Libro","Programa","Costo del proveedor","Precio de venta","Margen","Nuevo precio","Incremento","Estado"],[_mlib(*l) for l in _LIB],hide=(1,),wide=0,tid="mlib")
 +kv(("Costo","lo carga Contabilidad con cada factura del proveedor; ya no se cruza en Excel"),("Margen","(precio de venta − costo del proveedor) ÷ precio de venta"),("Objetivo","27 % en todos los libros; el nuevo precio se redondea a 25 centavos"),("Margen anterior y margen nuevo","se guardan los dos, con el incremento en dólares, como en el análisis de precios 2026"),("Libros nuevos","entran sin precio anterior: se marcan como nuevos y solo muestran el margen con el precio propuesto"),("Precio de venta actual","el del catálogo de la plataforma: ya no se busca por ISBN en otro archivo"),("Alerta","al recibir un pedido con costo nuevo, se avisa si algún libro queda bajo el objetivo")))
_REN=[("Adults B1 Virtual","0001-2026-0767 · virtual · 46 h","Quito",12,205,7.00,46,0.05),("Adults A2","0001-2026-0620 · presencial · 60 h","Valle",9,262,7.00,60,0.12),("Kids 2 Tarde","0001-2026-0655 · presencial · 80 h","Valle",5,405,6.50,80,0.12),
      ("Teens A2","0001-2026-0701 · presencial · 54 h","Ambato",2,193,4.50,54,0.12),("Adults A1 Sábados","0001-2026-0430 · presencial · 60 h","Quito",14,272,7.00,60,0.12),("Listening & Speaking B2","0001-2026-0822 · presencial · 46 h","Valle",2,213,7.50,46,0.12)]
def _rent(n,d,sede,est,precio,tar,horas,gf):
    import math
    ing=est*precio; prof=horas*tar; fijos=ing*gf; ut=ing-prof-fijos; m=ut/ing*100; pe=math.ceil(prof/(precio*(1-gf)))
    return [c2(n,d),sede,str(est),f"${ing:,.0f}",f"${prof:,.0f}",f"${fijos:,.0f}",f"{m:.1f}%",c2(f"{pe} estudiantes",f"tiene {est}"),badge("Rentable","ok") if est>pe else (badge("En el límite","warn") if est==pe else badge("Bajo el punto de equilibrio","bad"))]
_pm_ren=(kpis([("Cursos",agg("count","rent"),"en curso"),("Bajo el punto de equilibrio",agg("count:Estado=Bajo el punto de equilibrio","rent"),"pierden dinero",{"fset":"Estado=Bajo el punto de equilibrio"}),("Margen promedio",agg("avg:Margen","rent","pct"),"después de profesor y gastos fijos")])
 +filters(search("Buscar","Curso o código…"),sel("Estado",["Todos","Rentable","En el límite","Bajo el punto de equilibrio"],w="230px"),actions=btn("Exportar"))
 +table(["Curso","Sede","Estudiantes","Ingreso","Costo del profesor","Gastos fijos","Margen","Punto de equilibrio","Estado"],[_rent(*r) for r in _REN],sede=1,hide=(1,),wide=0,tid="rent")
 +kv(("Ingreso","lo facturado por el curso, con descuentos"),("Costo del profesor","horas del curso × tarifa de su contrato"),("Gastos fijos","porcentaje por modalidad, calculado con los centros de costo de Dora "+badge("Por validar","warn")),("Punto de equilibrio","estudiantes que pagan el costo del curso")))
def _pnum(lbl,key,val,hint="",step="1"):
    return f'<label class="field" style="width:180px">{lbl}<input type="number" class="ctl" data-c="{key}" value="{val}" step="{step}" min="0"><span class="field-hint">{hint}</span></label>'
_pm_sim=('<div data-pre>'+card("Datos del curso u oferta",'<div class="filters sim-params">'
   +'<label class="field" style="width:180px">Modalidad<select class="ctl" data-c="gf"><option value="12">Presencial</option><option value="5">Virtual</option><option value="8">En la empresa</option></select><span class="field-hint">define los gastos fijos</span></label>'
   +'<label class="field" style="width:180px">Programa<select class="ctl" data-c="prog"><option value="60,52,46" selected>Adultos presencial</option><option value="46,38,34">Adultos virtual</option><option value="54,54,54">Teens</option><option value="80,70,60">Kids y Eaglets</option></select><span class="field-hint">define la política de horas</span></label>'
   +_pnum("Horas del curso","horas",60,"según la política")+_pnum("Tarifa del profesor ($/h)","tarifa","7.00","de su contrato","0.25")+_pnum("Estudiantes","est",4,"que pagan")
   +_pnum("Precio por módulo ($)","precio",262,"por estudiante","1")+_pnum("Descuento (%)","dcto",0,"peor caso: 25, el máximo","5")+_pnum("Costo del libro ($)","clibro","31.00","de Contabilidad","0.10")+_pnum("Precio del libro ($)","plibro","42.50","material del módulo","0.25")+_pnum("Margen objetivo (%)","meta",50,"lo fija Gerencia")
   +'</div>'+row('<button type="button" class="btn btn-ghost" data-pre-reset>Restablecer</button>'),extra=_REQ3)
 +kpis([("Ingreso total",'<span data-o="ing">—</span>',"curso y libros"),("Utilidad",'<span data-o="ut">—</span>','<span data-o="utd">—</span>'),("Margen",'<span data-o="mar">—</span>','<span data-o="mard">—</span>'),("Punto de equilibrio",'<span data-o="pe">—</span>',"estudiantes para no perder"),("Precio por hora",'<span data-o="ph">—</span>',"por estudiante")])
 +two(card("Desglose",table(["Concepto","Valor"],[["Ingreso por cursos",'<span data-o="icur">—</span>'],["Ingreso por libros",'<span data-o="ilib">—</span>'],["Costo del profesor",'<span data-o="cprof">—</span>'],["Costo de los libros",'<span data-o="clib">—</span>'],["Gastos fijos de la modalidad",'<span data-o="fij">—</span>'],["Utilidad",'<span data-o="ut2">—</span>']],wide=0)),
   card("Qué recomienda",kv(("Precio para el margen objetivo",'<span data-o="psug">—</span>'),("Margen del libro",'<span data-o="mlib">—</span>'),("Horas según la política de apertura",'<span data-o="pol">—</span>'),("Resultado",'<span data-o="res" class="badge badge-neutral">—</span>'))
     +info_line("Para ver el peor caso, como en el simulador de Excel, pon el descuento máximo (25 %): el punto de equilibrio sube. El Excel calcula lo mismo: costo del profesor del curso dividido para el precio con descuento da los estudiantes que hacen falta para cubrirlo. Sirve para cursos regulares y para ofertas corporativas a la medida. No guarda nada: la cotización se envía a aprobación desde Empresas.")+row(btn("Enviar cotización a aprobación",None,True))))
 +'<script src="assets/precios.js"></script></div>')
_pm_ape=two(card("Horas del curso según los estudiantes que pagan",table(["Programa","4 o más","3 estudiantes","2 estudiantes"],[
   [c2("Adultos presencial","regular"),"60 h","52 h","46 h"],
   [c2("Adultos virtual","regular"),"46 h","38 h","34 h"],
   [c2("Adultos New Edge","sílabo con horas asíncronas"),"56 h + 12 asíncronas","52 h + 12 asíncronas","—"],
   [c2("Teens virtual","Shining Lights"),"54 h","44 h + 14 asíncronas","44 h + 14 asíncronas"],
   [c2("Kids","presencial o virtual"),"80 h","70 h","60 h"],
   [c2("Eaglets","preescolar"),"80 h","70 h","60 h"]],wide=0)
   +kv(("Por qué","con menos estudiantes se dictan menos horas para cubrir el costo del profesor; el precio no cambia"),("Dónde se aplica","al abrir el curso: la plataforma propone las horas según los matriculados y el contrato del profesor sale con esas horas"),("Un estudiante","no abre como grupo: se ofrece one to one, con sus propias horas por módulo"),("New Edge y Teens presencial",badge("Por validar","warn")))),
  card("Autorización para abrir con menos",flow([("Comercial pide abrir con 2 o 3 estudiantes","desde el curso por abrir"),("La plataforma muestra el punto de equilibrio","con la tarifa del profesor y los gastos fijos"),("Gerencia aprueba o pide subir el precio","en la bandeja de Aprobaciones"),("El curso abre con las horas aprobadas","y el contrato del profesor sale con esas horas")],horizontal=False)+row(btn("Ver aprobaciones","Aprobaciones.html"))))
def _ptab(prog,det,mod,lista,hor,precio,horas,insc,mat,o2o,o2oh):
    return [c2(prog,det),mod,lista,hor,f"${precio:,.2f}",f"{horas} h",f"${precio/horas:,.2f}",f"${precio+mat+insc:,.2f}",f"${precio*2+mat+insc:,.2f}",c2(f"${o2o*o2oh:,.2f}",f"{o2oh} h × ${o2o:,.2f}")]
_PTAB=[("Adults · A1 a B2","módulos 1 a 10 · Empower","Presencial","Quito y Valle","Lunes a jueves",262,60,35,85,16.5,46),
 ("Adults · A1 a B2","módulos 1 a 10 · Empower","Presencial","Quito y Valle","Sábado",272,60,35,85,16.5,46),
 ("Adults · Preparación B2","módulos 11 y 12 · Complete First","Presencial","Quito y Valle","Lunes a jueves",325,70,35,108,18.5,60),
 ("Adults · Preparación C1","módulos 13 y 14 · Complete Advanced","Presencial","Quito y Valle","Lunes a sábado",360,70,35,127,18.5,60),
 ("Adults · A1 a B2","módulos 1 a 10","Virtual","Quito y Valle","Lunes a sábado",205,46,15,64,15,30),
 ("Teens · A1 a B1+","módulos 1 a 10 · Prepare","Presencial","Quito y Valle","Lunes a jueves",239,54,35,75,16.5,40),
 ("Teens · A1 a B1+","módulos 1 a 10 · Prepare","Presencial","Quito y Valle","Sábado",247,54,35,75,16.5,40),
 ("Teens · A1 a B1+","módulos 1 a 10","Virtual","Quito y Valle","Lunes a jueves",218,54,35,75,15,44),
 ("Kids","módulos 1 a 7 · Super Minds","Presencial","Quito y Valle","Lunes a sábado",405,80,35,71.25,16.5,60),
 ("Eaglets","Eaglets 1 a 3 · Pippa and Pop","Presencial","Quito y Valle","Martes y jueves o sábado",422,80,35,58.25,16.5,60),
 ("Adults · A1 a B2","módulos 1 a 10 · Empower","Presencial","Ambato","Lunes a jueves",193,60,35,85,14,46),
 ("Adults · A1 a B2","módulos 1 a 10 · Empower","Presencial","Ambato","Sábado",215,60,35,85,14,46)]
_SRV=[("01101","Certificación de habilidades del idioma","Certificados","Quito y Valle",120,4,125),("00148","Certificado de exalumno","Certificados","Quito y Valle",10,4,10.5),
 ("00142","Hora de nivelación o tutoría · alumno Cambridge","Clases por horas","Quito y Valle",8,4,8.5),("00161","Hora de inglés one to one · presencial","Clases por horas","Quito y Valle",16,4,16.5),
 ("01179","Hora de inglés one to two · presencial","Clases por horas","Quito y Valle",21,4,21.5),("01180","Hora de inglés one to one · virtual","Clases por horas","Quito y Valle",14.5,4,15),
 ("00164","Hora one to one · preparación de examen internacional","Clases por horas","Quito y Valle",18,4,18.5),("00137","Módulo de inglés · adultos presencial","Cursos grupales presenciales","Quito y Valle",252,4,262),
 ("01173","Módulo de inglés · adultos sábados presencial","Cursos grupales presenciales","Quito y Valle",265,3,272),("00136","Módulo de inglés · jóvenes presencial","Cursos grupales presenciales","Quito y Valle",230,4,239),
 ("00138","Módulo de inglés · niños presencial","Cursos grupales presenciales","Quito y Valle",395,3,405),("00147","Módulo de inglés · preescolares presencial","Cursos grupales presenciales","Quito y Valle",412,3,422),
 ("01175","Módulo de inglés · adultos virtual","Cursos grupales virtuales","Quito y Valle",195,3,199),("01176","Módulo de inglés · jóvenes virtual","Cursos grupales virtuales","Quito y Valle",210,4,218),
 ("00158","Cambridge B2 First · derecho de examen","Exámenes internacionales","Quito y Valle",179,0,189),("00160","Mock test","Tests y exámenes","Quito y Valle",35,4,36),
 ("00140","Traducción inglés – español · con IVA","Traducciones","Quito y Valle",15,4,15.5),
 ("01101","Certificación de habilidades del idioma","Certificados","Ambato",95,2,97),("00161","Hora de inglés one to one · presencial","Clases por horas","Ambato",12,2,12.5),("01179","Hora de inglés one to two · presencial","Clases por horas","Ambato",16,2,16.5)]
def _srv(cod,n,grupo,lista,ant,pct,nuevo):
    return [c2(n,"Cód. "+cod),grupo,lista,f"${ant:,.2f}","Ya publicado" if not pct else f"{pct} %",f"${nuevo:,.2f}",f"${nuevo-ant:,.2f}"]
_pm_srv=(kpis([("Servicios en la lista",agg("count","srv"),"según filtros"),("Incremento promedio",agg("avg:Incremento real","srv","money"),"por servicio")])
 +filters(search("Buscar","Servicio o código…"),sel("Grupo",["Todos","Certificados","Clases por horas","Cursos grupales presenciales","Cursos grupales virtuales","Exámenes internacionales","Tests y exámenes","Traducciones"],w="230px"),sel("Lista",["Todas","Quito y Valle","Ambato"]),actions=btn("Exportar"))
 +table(["Servicio","Grupo","Lista","Precio anterior","Incremento","Precio 2026","Incremento real"],[_srv(*r) for r in _SRV],hide=(2,),wide=0,tid="srv")
 +kv(("Catálogo","los mismos códigos de servicio del sistema actual: certificados, clases por horas, cursos grupales, exámenes internacionales, tests, traducciones y otros"),("Cómo se sube el precio","se propone un porcentaje por servicio (4 % o 3 % en Quito y Valle; 2 % en Ambato), la plataforma calcula el valor y Administración lo redondea"),("Incremento real","precio nuevo menos precio anterior, después del redondeo"),("Exámenes internacionales","su precio lo fija el proveedor del examen: no siguen el porcentaje"),("Precio por hora","en los cursos grupales se guarda también el precio por hora anterior y el nuevo"),("IVA","solo las traducciones lo llevan"),("Vigencia","la lista nueva se publica con fecha de inicio; las matrículas anteriores conservan su precio")))
_pm_tab=(filters(search("Buscar","Programa o nivel…"),sel("Modalidad",["Todas","Presencial","Virtual"]),sel("Sede",["Todas","Quito y Valle","Ambato"],col="Lista"),actions=btn("Exportar"))
 +table(["Programa","Modalidad","Lista","Horario","Módulo","Horas","Precio por hora","Módulo con material","Nivel con material","One to one"],[_ptab(*r) for r in _PTAB],hide=(1,2),wide=0,tid="precios")
 +kv(("Una sola tabla","la misma que usa la matrícula; reemplaza las tablas de Excel de cada área"),("Precio por hora","precio del módulo ÷ horas sincrónicas: el indicador que se revisa al fijar precios"),("Con material","módulo + inscripción ($35; $15 en adultos virtual) + material, que se cobra una vez por nivel (dos módulos)"),("One to one","tarifa por hora × horas del módulo, menos horas que el grupal"),("Incremento anual","se propone por porcentaje (4 %; 3 % en Kids y Eaglets) y Administración redondea el precio antes de publicarlo"),("One to one en Ambato",badge("Por validar","warn")),("Quién la edita","Administración y Gerencia; cada cambio queda en el audit log")))
page("PreciosMargenes.html","Precios y márgenes",shell("Precios, costos y márgenes","Precios y márgenes",
 tabs(["Margen de libros","Rentabilidad por curso","Simulador de precio","Apertura de cursos","Tabla de precios","Servicios 2026"],"Margen de libros",panels={"Margen de libros":_pm_lib,"Rentabilidad por curso":_pm_ren,"Simulador de precio":_pm_sim,"Apertura de cursos":_pm_ape,"Tabla de precios":_pm_tab,"Servicios 2026":_pm_srv}),
 subtitle="Cuánto cuesta y cuánto deja cada libro y cada curso, con el punto de equilibrio y un simulador para cotizar"),"Precios y márgenes")

# --- Indexados entre sedes (cuentas cruzadas) ---
_PCT_ADM=20
def _idx(est,origen,curso,det,dicta,prof,tar,horas,ncur,cobrado,cruz=True):
    pro=horas*tar/ncur; adm=cobrado*_PCT_ADM/100
    return [c2(est,"vendió "+origen),c2(curso,det),dicta,c2(prof,f"${tar:,.2f}/h · {horas} h"),f"1 de {ncur}",f"${pro:,.2f}",c2(f"${cobrado:,.2f}",f"{_PCT_ADM} % = ${adm:,.2f}"),f"${pro+adm:,.2f}",badge("Cruzado","ok") if cruz else badge("Por cruzar","warn")]
_IDX_A=[("Valeria Gómez","Cuenca","Adults B1 Virtual","0001-2026-0767 · módulo 7","Quito","P. Gómez",6.50,48,11,185.25),("Ricardo Peña","Cuenca","Teens A2 Virtual","0001-2026-0772 · módulo 3","Valle","L. Vega",6.75,54,5,203.00),
        ("Noemí Salas","Cuenca","Adults C1 Virtual","0001-2026-0799 · módulo 13","Quito","S. Jiménez",5.60,70,5,270.00),("Andrea Luna","Cuenca","Adults A2 Virtual","0001-2026-0781 · módulo 4","Ambato","C. Valverde",4.50,48,8,195.00),
        ("Esteban Mora","Cuenca","Adults A2 Virtual","0001-2026-0781 · módulo 4","Ambato","C. Valverde",4.50,48,8,146.25,False)]
_IDX_B=[("Martín Rosero","Quito","Adults B1 Virtual","0003-2026-0112 · módulo 8","Cuenca","T. Tinoco",5.50,48,11,156.00),("Camila Bravo","Valle","Adults A2 Virtual","0003-2026-0120 · módulo 2","Cuenca","T. Tinoco",6.50,56,4,230.00),("Paúl Andrade","Ambato","Adults B1 Virtual","0003-2026-0112 · módulo 8","Cuenca","T. Tinoco",5.50,48,11,175.50,False)]
_idx_cols=["Estudiante","Curso","Sede que dicta","Profesor","Proporción","Parte del profesor","Cobró la sede que vendió","A cobrar","Cruce"]
def _idx_tot(L): return sum(r[7]*r[6]/r[8]+r[9]*_PCT_ADM/100 for r in L)
_ia=_idx_tot(_IDX_A); _ib=_idx_tot(_IDX_B)
page("IndexadosSedes.html","Indexados entre sedes",shell("Indexados entre sedes","Indexados entre sedes",
 kpis([("Indexados del corte",str(len(_IDX_A)+len(_IDX_B)),"julio a diciembre 2026 · 2 por cruzar"),("Nosotros cobramos a Cuenca",f"${_ia:,.2f}",f"{len(_IDX_A)} estudiantes en cursos de Quito, Valle y Ambato"),("Cuenca nos cobra",f"${_ib:,.2f}",f"{len(_IDX_B)} estudiantes en cursos de Cuenca"),("Saldo a nuestro favor",f"${_ia-_ib:,.2f}","se liquida al cierre del semestre")]),
 tabs(["Nosotros dictamos","Cuenca dicta","Liquidación","Fórmula"],"Nosotros dictamos",panels={
  "Nosotros dictamos":filters(search("Buscar","Estudiante o curso…"),sel("Sede que dicta",["Todas","Quito","Valle","Ambato"]),sel("Cruce",["Todos","Cruzado","Por cruzar"]),sel("Corte",["Jul–dic 2026","Ene–jun 2026"],col=False),actions=btn("Exportar"))
    +table(_idx_cols,[_idx(*r) for r in _IDX_A],wide=1,tid="idxa"),
  "Cuenca dicta":filters(search("Buscar","Estudiante o curso…"),actions=btn("Exportar"))+table(_idx_cols,[_idx(*r) for r in _IDX_B],wide=1,tid="idxb"),
  "Liquidación":two(card("Liquidación · julio a diciembre 2026",kv(("Nosotros cobramos a Cuenca",f"${_ia:,.2f}"),("Cuenca nos cobra",f"${_ib:,.2f}"),("Saldo a nuestro favor",f"<b>${_ia-_ib:,.2f}</b>"),("Estado",badge("Borrador · por revisar con Cuenca","warn")),("Última liquidación","junio 2026"))
       +row(btn("Enviar liquidación de indexados a Cuenca",None,True),btn("Exportar Excel"))),
     card("Cómo se cierra",flow([("La plataforma arma las dos tablas","con los indexados activos del semestre"),("Cada sede revisa la suya","Cuenca confirma sus tarifas y lo que cobró"),("Se calcula el saldo","la diferencia entre lo que cobramos y lo que nos cobran"),("Contabilidad factura el saldo","en Dora")],horizontal=False))),
  "Fórmula":two(card("Cómo se calcula cada fila",table(["Paso","Dato","De dónde sale"],[["1","Horas del curso y tarifa del profesor","Curso y contrato del profesor: la tarifa de la modalidad del curso (virtual = presencial menos 10 %)"],["2","Estudiantes del curso e indexados","Matrículas del curso"],["3","Parte del profesor","Tarifa por hora × horas del curso ÷ estudiantes del curso"],["4","Lo que cobró la sede que vendió","Matrícula de origen: solo el curso, con descuentos; sin inscripción ni material"],["5","Comisión","20 % de lo que cobró la sede que vendió"],["6","A cobrar","Parte del profesor + comisión"]],wide=2)
       +kv(("Comisión",f"{_PCT_ADM} % · parámetro editable por Gerencia"),("Ejemplo","$6.50 × 48 h ÷ 11 estudiantes = $28.36; más 20 % de $185.25 = $37.05; a cobrar $65.41"),("Tarifa","la de la modalidad en que se dicta el curso; casi todos los indexados son virtuales, por eso no coincide con la tarifa presencial de la ficha"),("Subtotales","por sede que dicta y total por dirección; la liquidación es la diferencia"),("Materiales e inscripción","no entran: solo se considera el curso"))),
     card("Qué deja de hacerse a mano",kv(("Antes","exportar los indexados de cada sede, abrir cada curso, cada profesor y cada matrícula de origen, y armar dos tablas en Excel: dos días de trabajo"),("Matrícula espejo","hoy el indexado se vuelve a matricular en la sede que dicta con 100 % de descuento y un profesor genérico; en la plataforma es una sola matrícula con sede que vendió y sede que dicta"),("Por cruzar","un indexado queda por cruzar hasta que tiene curso, profesor y valor cobrado; los incompletos se ven primero"),("Ahora","las dos tablas se arman solas con los datos que ya están en la plataforma"),("Cuenca","carga sus cursos y tarifas en la plataforma; mientras no migre, envía su tabla y se importa"),("Indexados dentro de Quito, Valle y Ambato","no generan cobro entre sedes: son la misma empresa"))+row(btn("Importar tabla de Cuenca","ImportExport.html"))))}),
 subtitle="Lo que una sede le cobra a otra por los estudiantes que estudian en sus cursos, calculado con los datos de la plataforma"),"Indexados entre sedes")

# --- Presupuestos y compromisos ---
_PRE=[("Agencia de marketing","Marketing",14400,12000),("Pauta digital","Marketing",18000,15650),("Ferias y activaciones","Comercial",6000,4380),("Fiestas de Quito","Eventos",1200,1081),("Día de la Madre","Eventos",900,870),
      ("Summer Camp · actividades","Académico",3500,3920),("Capacitación docente","Académico",2400,1150),("Mantenimiento de sedes","Administración",7200,5410),("Servicios básicos","Administración",9600,7990)]
def _pres(r,a,p,e):
    u=round(e/p*100)
    return [r,a,f"${p:,.0f}",f"${e:,.0f}",f"${p-e:,.0f}",progress(min(u,100),f"{u}%"),badge("Excedido","bad") if u>100 else (badge("Cerca del tope","warn") if u>=90 else badge("Dentro del tope","ok"))]
_pr_tab=(kpis([("Rubros",agg("count","pres"),"presupuesto 2026"),("Excedidos",agg("count:Estado=Excedido","pres"),"pasaron el tope",{"fset":"Estado=Excedido"}),("Cerca del tope",agg("count:Estado=Cerca del tope","pres"),"90 % o más",{"fset":"Estado=Cerca del tope"})])
 +filters(search("Buscar","Rubro…"),sel("Área",["Todas","Marketing","Comercial","Eventos","Académico","Administración"]),sel("Estado",["Todos","Dentro del tope","Cerca del tope","Excedido"]),actions=btn("Nuevo rubro de presupuesto")+btn("Exportar"))
 +table(["Rubro","Área","Presupuesto","Ejecutado","Disponible","Uso","Estado"],[_pres(*r) for r in _PRE],wide=0,tid="pres")
 +kv(("Presupuesto","lo aprueba Gerencia una vez al año, con el histórico"),("Ejecutado","se lee de los centros de costo de Dora "+badge("Por validar","warn")),("Un solo formato","todas las áreas piden y reportan igual; reemplaza las matrices de Excel de cada una"),("Total de una solicitud","cantidad × monto × veces al año (anual 1, trimestral 4, mensual 12): todas las áreas calculan igual"),("Indicador de ejecución","gasto real ejecutado ÷ presupuesto aprobado × 100, por rubro, área y sede"),("Registro de gastos","cada gasto se registra una vez, con su rubro y su mes; el ejecutado y el semáforo se arman solos"),("Sobre-ejecución","un rubro puede pasar del 100 %: queda en rojo y pide aprobación")))
# Cuentas reales del presupuesto del cliente; los montos son de ejemplo.
_FLU=[("Ventas de servicios educativos","Ingresos","meta comercial por mes",1480000),("Otros ingresos","Ingresos","valor fijo",12000),
 ("Nómina mensual","Salarios","por colaborador, desde la ficha",214000),("Comisiones","Salarios","promedio del año anterior",18600),("Beneficios sociales","Salarios","calculado sobre la nómina",28300),("IESS","Salarios","calculado sobre la nómina",47800),
 ("Agencia de marketing","Gastos comerciales","valor fijo mensual",12000),("Pauta digital","Gastos comerciales","valor fijo mensual",15600),("Pauta radial","Gastos comerciales","valor fijo mensual",7200),("Ferias y stands","Gastos comerciales","por evento",9800),("Merchandising","Gastos comerciales","trimestral",6000),("CRM","Gastos comerciales","pago anual",3600),
 ("Summer camp · materiales, salidas y personal","Summer camp","junio a agosto",24000),
 ("Eventos académicos del año","Eventos académicos","por fecha: Día del Maestro, Día de la Madre, Halloween, Navidad y otros",5400),
 ("Servicios educativos · honorarios docentes","Gastos administrativos","valor mensual con incremento",298000),("Libros y textos","Gastos administrativos","porcentaje de las ventas",148000),("Comisiones en ventas","Gastos administrativos","porcentaje de las ventas",44400),("Arriendos","Gastos administrativos","valor fijo mensual",54000),("Mantenimiento y adecuaciones","Gastos administrativos","plan de obras",62000),
 ("Exámenes internacionales","Gastos administrativos","valor mensual con incremento",38400),("Impuestos y contribuciones","Gastos administrativos","valor fijo mensual",51600),("Servicios básicos","Gastos administrativos","valor fijo mensual",19200),("Seguridad, vigilancia y monitoreo","Gastos administrativos","valor fijo mensual",18900),("Equipamiento tecnológico y mobiliario","Gastos administrativos","plan de compras",21000),
 ("Suministros de oficina, limpieza y cafetería","Suministros y materiales","valor fijo mensual",17400)]
_fi=sum(r[3] for r in _FLU if r[1]=="Ingresos"); _fe=sum(r[3] for r in _FLU if r[1]!="Ingresos"); _fs=95000
_pr_flu=(kpis([("Saldo inicial",f"${_fs:,.0f}","enero 2026"),("Ingresos del año",f"${_fi:,.0f}","operativos"),("Egresos del año",f"${_fe:,.0f}","operativos"),("Flujo operativo",f"${_fi-_fe:,.0f}","ingresos menos egresos"),("Flujo de caja acumulado",f"${_fs+_fi-_fe:,.0f}","a diciembre")])
 +filters(search("Buscar","Cuenta…"),sel("Grupo",["Todos","Ingresos","Salarios","Gastos comerciales","Summer camp","Eventos académicos","Gastos administrativos","Suministros y materiales"],w="220px"),actions=btn("Exportar Excel"))
 +table(["Cuenta","Grupo","Cómo se presupuesta","Presupuesto del año","Promedio mensual"],[[c,g,m,f"${v:,.0f}",f"${v/12:,.0f}"] for c,g,m,v in _FLU],wide=0,tid="flu")
 +kv(("Formato","el mismo del presupuesto anual actual: saldo inicial, ingresos, egresos por grupo, flujo operativo, ingresos y egresos no operativos, flujo de caja neto y acumulado, mes a mes"),("Cuentas calculadas","libros y textos y comisiones en ventas salen como porcentaje de las ventas del mes; al cambiar la meta de ventas se recalculan"),("Salarios","la nómina, los beneficios y el IESS se proyectan desde la ficha de cada colaborador; el detalle por persona solo lo ven Gerencia y Contabilidad"),("No operativos","venta de activos fijos, préstamos recibidos, pago de deudas bancarias y otros pagos"),("Saldo inicial de cada mes","el flujo acumulado del mes anterior"),("Ejecutado","se compara contra los centros de costo de Dora "+badge("Por validar","warn")),("Solicitudes","una solicitud aprobada suma a su cuenta en el mes pedido")))
_pr_sol=(table(["Solicitud","Área","Cuándo","Total","Disponible del rubro","Estado","Acción"],[
   [c2("Fiestas de Quito · chiva y música","Eventos · pidió Administración · 28 nov"),"Administración",c2("Diciembre","anual · 1 × $420"),"$420","$119",badge("Excede el disponible","bad"),_apr("Aprobar presupuesto","Rechazar presupuesto")],
   [c2("Summer Camp · insumos, salidas y cierre","Eventos · pidió Coord. Académica Valle · 20 nov"),"Académica",c2("Julio","anual · 35 estudiantes"),"$1,081","-$420",badge("Excede el disponible","bad"),_apr("Aprobar presupuesto","Rechazar presupuesto")],
   [c2("Feria universitaria · stand","Eventos · pidió Dirección Comercial · 1 dic"),"Comercial",c2("Marzo","anual · 1 × $650"),"$650","$1,620",badge("Por aprobar","warn"),_apr("Aprobar presupuesto","Rechazar presupuesto")],
   [c2("Cumpleaños de docentes · taza con marca","Material POP · pidió Coord. Académica Quito · 18 nov"),"Académica",c2("Todo el año","mensual · 4 × $5 × 12"),"$240","$310",badge("Por aprobar","warn"),_apr("Aprobar presupuesto","Rechazar presupuesto")],
   [c2("Día de la Mujer · detalles","Eventos · pidió Administración · 15 nov"),"Administración",c2("Marzo","anual · 1 × $180"),"$180","$300",badge("Aprobada","ok"),"—"]],wide=0)
 +form(title="Nueva solicitud de presupuesto",fields=[("Área","Académica","select",["Académica","Administración","Comercial","Marketing"],True),("Sede","Quito","select",["Todas","Quito","Valle","Ambato","Cuenca"],True),("Periodicidad","Recurrente","select",["Recurrente","Única"],True),("Tipo de actividad","Eventos","select",["Eventos","Materiales","Material POP","Ceremonia","Otros"],True),
    ("Actividad o requerimiento","Día del maestro","text",None,True),("Mes","Abril","select",["Enero","Febrero","Marzo","Abril","Mayo","Junio","Julio","Agosto","Septiembre","Octubre","Noviembre","Diciembre","Todo el año"],True),("Frecuencia","Anual","select",["Anual","Trimestral","Mensual"],True),("Cantidad","1","number",None,True,"por cada vez"),("Monto solicitado ($)","336","number",None,True,"valor unitario"),("Veces al año (calculado)","1 · anual"),("Total del año (calculado)","$336.00"),
    ("Descripción detallada","Almuerzo y reconocimiento a docentes de la sede","textarea",None,True),("Justificación académica, comercial u operativa","Lineamiento enviado por Dirección General Académica; planificación por sede","textarea",None,True),"Respaldo (archivo)"],cols=2)
 +row(btn("Enviar solicitud de presupuesto",None,True)))
# Control de gastos (video del 14 dic): portal de gastos por aprobar, gasto del mes, historial y renovaciones. Datos de ejemplo.
_GAS=[("Hosting del sitio web","Renovación anual del plan de alojamiento","Marketing","Software y licencias","21 oct","Sin registrar","Anual",239.76,"Por aprobar","Plataforma","Sin comprobante"),
 ("Pauta en redes · campaña de noviembre","Cobro automático por consumo","Marketing","Publicidad","20 oct","Tarjeta ··4410","Mensual",98.23,"Aprobado","Plataforma","Sin comprobante"),
 ("Pauta en redes · campaña Kids","Cobro automático por consumo","Marketing","Publicidad","20 oct","Tarjeta ··7302","Mensual",16.89,"Aprobado","Plataforma","Sin comprobante"),
 ("Pauta en video corto","Cobro automático por consumo","Marketing","Publicidad","19 oct","Tarjeta ··4410","Mensual",11.00,"Pagado","Correo","Con comprobante"),
 ("Asistente de inteligencia artificial","Licencia de un usuario","Dirección","Software y licencias","19 oct","Tarjeta ··2718","Mensual",20.00,"Aprobado","Plataforma","Sin comprobante"),
 ("Plantilla de la tienda en línea","Licencia y soporte","Marketing","Software y licencias","16 oct","Tarjeta ··2718","Anual",69.00,"Pagado","Correo","Con comprobante"),
 ("Plataforma de práctica de exámenes","Licencias para docentes","Académica","Plataformas educativas","15 oct","Transferencia","Trimestral",29.00,"Aprobado","Correo","Sin comprobante"),
 ("Videollamadas · plan profesional","Licencia de la sede","Administración","Software y licencias","14 oct","Tarjeta ··7302","Mensual",15.99,"Pagado","Plataforma","Con comprobante"),
 ("Banco de imágenes","Suscripción para piezas de campaña","Marketing","Software y licencias","12 oct","Tarjeta ··4410","Mensual",12.00,"Denegado","Correo","Sin comprobante"),
 ("Impresión de volantes · feria","Compra única","Comercial","Publicidad","9 oct","Transferencia","Única",140.00,"Pagado","Plataforma","Con comprobante")]
_GE={"Por aprobar":"warn","Aprobado":"navy","Pagado":"ok","Denegado":"bad"}
def _gsum(i,vals=("Aprobado","Pagado")):
    d={}
    for r in _GAS:
        if r[8] in vals: d[r[i]]=d.get(r[i],0)+r[7]
    return sorted(((k,round(v)) for k,v in d.items()),key=lambda x:-x[1])
_REN=[("Pauta en redes","Mensual · cobro automático por consumo","20 nov 2026","$98.23","Tarjeta ··4410"),("Asistente de inteligencia artificial","Mensual","19 nov 2026","$20.00","Tarjeta ··2718"),("Videollamadas · plan profesional","Mensual","14 nov 2026","$15.99","Tarjeta ··7302"),
 ("Plataforma de práctica de exámenes","Trimestral","15 ene 2027","$29.00","Transferencia"),("Plantilla de la tienda en línea","Anual","16 oct 2027","$69.00","Tarjeta ··2718"),("Hosting del sitio web","Anual","14 feb 2027","$239.76","Sin registrar")]
_pr_gas=('<p class="chips">'+_REQ14+'</p>'
 +kpis([("Por aprobar",agg("count:Estado=Por aprobar","gas"),"gastos esperan tu decisión",{"fset":"Estado=Por aprobar"}),("Pendiente","$240","monto por aprobar"),("Aprobado",f"${sum(r[7] for r in _GAS if r[8] in ('Aprobado','Pagado')):,.0f}","octubre 2026"),("Recurrente al mes",f"${sum(r[7] for r in _GAS if r[6]=='Mensual' and r[8] in ('Aprobado','Pagado')):,.0f}","suscripciones y pauta"),("Sin comprobante",agg("count:Comprobante=Sin comprobante","gas"),"falta el respaldo",{"fset":"Comprobante=Sin comprobante"})])
 +card("Gasto del mes · octubre 2026",seg(["Categoría","Comercio","Área","Forma de pago"],[hbars(_gsum(3),unit="$"),hbars(_gsum(0)[:6],unit="$"),hbars(_gsum(2),unit="$"),hbars(_gsum(5),unit="$")],label="Gasto del mes por")
   +kv(("Qué suma","lo aprobado y lo pagado del mes; lo denegado y lo pendiente no entran"),("Comparativo","el mismo corte de los seis meses anteriores, para ver si un área gasta más de lo habitual")))
 +filters(search("Buscar","Gasto, comercio o tarjeta…"),sel("Área",["Todas","Marketing","Comercial","Académica","Administración","Dirección"]),sel("Estado",["Todos","Por aprobar","Aprobado","Pagado","Denegado"]),sel("Periodicidad",["Todas","Única","Mensual","Trimestral","Anual"]),sel("Comprobante",["Todos","Con comprobante","Sin comprobante"]),sel("Llegó por",["Todos","Plataforma","Correo"]),actions=btn("Exportar"),target="gas")
 +table(["Gasto","Área","Categoría","Fecha","Forma de pago","Periodicidad","Monto","Estado","Llegó por","Comprobante","Acción"],
   [[c2(g,f"{f} · {per} · {d}"),a,cat,f,fp,per,f"${m:,.2f}",badge(e,_GE[e]),org,badge(cp,"ok" if cp.startswith("Con") else "warn"),(btn("Aprobar gasto",None,True) if e=="Por aprobar" else (btn("Adjuntar comprobante") if cp.startswith("Sin") and e!="Denegado" else "—"))] for g,d,a,cat,f,fp,per,m,e,org,cp in _GAS],wide=0,hide=(2,3,5,8),tid="gas")
 +two(card("Detalle del gasto por aprobar · Hosting del sitio web",kv(("Monto","$239.76 · USD"),("Concepto","renovación anual del plan de alojamiento del sitio web; se renueva sola el 14 feb 2027"),("Periodicidad","Anual"),("Área","Marketing · Web"),("Responsable","Coordinación de Marketing"),("Justificación","alojamiento del sitio web principal"),("Forma de pago","Sin registrar"),("Cuenta del servicio","la cuenta institucional del proveedor"),("Próximo cobro","14 feb 2027"),("Soporte","aviso de renovación del proveedor"),("Llegó por","registro manual en la plataforma"),("Recibida","21 oct, 20:58"),("Rubro del presupuesto","Software y licencias · disponible $1,460"))
   +form(fields=[("Comentario","","textarea",None,False,"opcional; lo ve quien pidió el gasto")],cols=1)+_apr("Aprobar gasto","Denegar gasto")),
  card("Renovaciones que vienen",table(["Servicio","Próximo cobro","Monto"],[[c2(a,b+" · "+e),c,d] for a,b,c,d,e in _REN],wide=0)
   +kv(("Aviso","la plataforma avisa a quien aprueba antes de cada renovación, para decidir si se mantiene"),("Cobro por consumo","la pauta se cobra sola según lo consumido; queda registrada con el monto real del mes"))))
 +form(title="Nueva solicitud de gasto",fields=[("Área","Marketing","select",["Marketing","Comercial","Académica","Administración","Dirección"],True),("Sede","Todas","select",["Todas","Quito","Valle","Ambato","Cuenca"],True),("Comercio o proveedor","Imprenta del centro","text",None,True),("Categoría","Publicidad","select",["Publicidad","Software y licencias","Plataformas educativas","Eventos","Materiales","Mantenimiento","Otros"],True),
    ("Concepto","Volantes para la feria universitaria","text",None,True),("Monto","140","number",None,True),("Moneda","USD","select",["USD","EUR"],True),("Periodicidad","Única","select",["Única","Mensual","Trimestral","Anual"],True),("Forma de pago","Transferencia","select",["Tarjeta ··4410","Tarjeta ··7302","Tarjeta ··2718","Transferencia","Sin registrar"],True),("Próximo cobro","2026-11-20","date",None,False,"si se renueva sola"),
    ("Rubro del presupuesto","Ferias y activaciones","select",[r[0] for r in _PRE],True),("Justificación","Material para el stand de la feria de marzo","textarea",None,True),"Comprobante o respaldo (archivo)"],cols=2)
 +row(btn("Enviar solicitud de gasto",None,True))
 +kv(("Para todas las áreas","académica, administrativa, comercial y marketing piden y reportan en el mismo lugar; reemplaza las matrices y los enlaces sueltos de cada área"),("Dos formas de aprobar","en la plataforma o respondiendo el correo de la solicitud; las dos quedan sincronizadas y con el mismo historial "+badge("Por validar","warn")),("Quién aprueba","la Dirección Administrativa; se puede definir un aprobador por área y un monto desde el que sube a Gerencia"),("Historial","cada gasto guarda quién lo pidió, quién lo aprobó o denegó, cuándo, por dónde y con qué comentario"),("Tarjetas","solo se guardan los últimos cuatro dígitos, para saber con qué tarjeta se pagó cada gasto"),("Comprobante","un gasto aprobado sin comprobante queda marcado hasta que se adjunte la factura o el recibo"),("Relación con el presupuesto","cada gasto aprobado suma al ejecutado de su rubro; si el rubro no alcanza, la solicitud lo avisa antes de aprobar"),("Otras monedas","un gasto en otra moneda guarda el valor original y su equivalente en dólares")))
_TIPOS_ACTA=["Informativa","Resolutiva","Consultiva","De seguimiento","Directiva o comité"]
_PROC_ACTA=["Gestión Estratégica y de Calidad","Gobierno Institucional y Dirección General","Gestión Académica","Gestión de Apertura y reapertura de cursos","Gestión de cierre de cursos","Proceso de contratación de docentes","Gestión Comercial","Gestión de Marketing","Gestión Administrativa y Financiera","Gestión de Talento Humano"]
_pr_com=(card("Actas de reunión",filters(search("Buscar","Acta, código o palabra clave…"),sel("Tipo",["Todos"]+_TIPOS_ACTA),sel("Estado",["Todos","Borrador","Documento de trabajo","Publicada"]),sel("Aprobación",["Todas","No requiere","Por aprobar","Aprobada"]),actions=btn("Exportar"))
   +table(["Acta","Sede","Inicio","Tipo","Proceso","Compromisos","Estado","Aprobación"],[
   [c2("Reunión recurrente · equipo administrativo de sedes","GAF-Q-14 · plantilla: acta de reunión · elaboró Asistente Administrativa"),"Quito","2026-11-24 09:00","De seguimiento","Gestión Administrativa y Financiera","3 · 1 vencido",badge("Publicada","ok"),"No requiere"],
   [c2("Reunión de aperturas · sede Valle","GARC-V-11 · plantilla: acta express · elaboró Coord. Académica Valle"),"Valle","2026-11-30 11:00","Informativa","Gestión de Apertura y reapertura de cursos","2",badge("Documento de trabajo","warn"),"No requiere"],
   [c2("Retiro de estudiantes · noviembre","GA-Q-27 · plantilla: acta de reunión · elaboró Coord. Académico Quito"),"Quito","2026-11-27 15:00","De seguimiento","Gestión Académica","4 · 2 vencidos",badge("Publicada","ok"),badge("Aprobada","ok")],
   [c2("Comité de dirección · cierre de año","CEO-Q-3 · plantilla: acta de reunión · confidencial"),"Quito","2026-12-01 08:30","Directiva o comité","Gobierno Institucional y Dirección General","5",badge("Publicada","ok"),badge("Por aprobar","warn")],
   [c2("Revisión administrativa","sin código hasta elegir proceso y sede · elaboró Administración"),"Ambato","2026-12-03 10:00","Resolutiva","Gestión Administrativa y Financiera","1",badge("Borrador","neutral"),"No requiere"]],sede=1,hide=(1,),wide=0,tid="actas")
   +kv(("Código","se arma solo: código del proceso, letra de la sede y consecutivo (GARC-A-10)"),("Datos del acta","nombre, tipo, proceso, sede, fecha y hora de inicio y fin, lugar o enlace de la reunión virtual, quién cita, quién elabora, área y palabras clave"),("Convocados","lista con asistió o no asistió, quién debe aprobar y asistentes externos; se agregan por persona o por grupo de sede"),("Cuerpo","objetivo de la reunión, temas tratados, acuerdos, observaciones, próximos pasos y conclusión; el acta express solo lleva objetivo, temas y conclusiones"),("Acuerdos","se escriben una sola vez: cada acuerdo es un compromiso con responsable y fecha, no un texto que luego hay que volver a cargar"),("Quién la ve","pública, solo convocados, por persona, por cargo o por grupo; un acta confidencial no la ven otros administradores"),("Aprobación","opcional por acta: los convocados marcados aprueban con un código de verificación; firma electrónica con proveedor externo "+badge("Por definir","warn")),("Acta publicada","queda de solo lectura y con historial de cambios; para corregirla se reabre y queda registrado quién y cuándo"),("Envío","por correo en PDF a asistentes, convocados, quien cita o a otros correos"))
   +row(btn("Nueva acta de reunión",None,True)))
 +form(title="Nueva acta de reunión",fields=[("Plantilla","Acta de reunión","select",["Acta de reunión","Acta express","Desde cero"],True),("Nombre","Reunión de aperturas · enero","text",None,True),("Tipo de acta","Informativa","select",_TIPOS_ACTA,True),("Proceso","Gestión de Apertura y reapertura de cursos","select",_PROC_ACTA,True,"catálogo de procesos por macroproceso: estratégico, misional y de apoyo"),
    ("Sede","Ambato","select",["Quito","Valle","Ambato","Cuenca"],True),("Área o dependencia","Académica","select",["Académica","Comercial","Administrativa"],False),("Inicio","2026-12-10","date",None,True),("Hora de inicio","11:00","time",None,True),("Hora final","12:00","time",None,True),("Lugar","Virtual","text",None,False),("Enlace de la reunión","","text",None,False,"al guardarlo se puede avisar a los convocados"),
    ("Quién cita","Coord. Académica Ambato","text",None,True),("Elaborador","Coord. Académica Ambato","text",None,True),("Convocados","Coordinaciones académicas de las cuatro sedes","text",None,True,"por persona o por grupo de sede"),("¿Requiere aprobación?","No","select",["No","Sí · los convocados marcados aprueban"],False),("¿Acta confidencial?","No","select",["No","Sí"],False),("Palabras clave","aperturas, indexados","text",None,False)],cols=2)
 +kpis([("Compromisos",agg("count","comp"),"de todas las actas"),("Vencidos",agg("count:Estado=Vencido","comp"),"pasó la fecha límite",{"fset":"Estado=Vencido"}),("Por visto bueno",agg("count:Estado=Por visto bueno","comp"),"ejecutados, espera al supervisor",{"fset":"Estado=Por visto bueno"}),("Ejecutados",agg("count:Estado=Ejecutado","comp"),"con visto bueno",{"fset":"Estado=Ejecutado"})])
 +filters(search("Buscar","Compromiso o responsable…"),sel("Estado",["Todos","Pendiente","Vencido","Por visto bueno","Ejecutado"]),actions=btn("Registrar seguimiento de compromiso")+btn("Nuevo compromiso",None,True))
 +table(["Compromiso","Acta","Responsables","Supervisor","Fecha límite","Estado"],[
   [c2("Matricular 10 estudiantes del convenio","recursos aprobados: ninguno · tarea grupal"),"GAF-Q-14 · 24 nov",c2("Administración Valle","y Dirección Comercial"),"Dirección Administrativa","2026-12-01",badge("Vencido","bad")],
   [c2("Elaborar el plan de cobranza","cartera mayor a 60 días · último seguimiento 5 dic: avance del 60 %"),"GAF-Q-14 · 24 nov","Coord. Administrativa Ambato","Dirección Administrativa","2026-12-10",badge("Pendiente","warn")],
   [c2("Enviar tabla de precios y costos","para la maquetación · adjuntó el archivo"),"Revisión administrativa · 3 dic","Administración","Gerencia","2026-12-04",badge("Ejecutado","ok")],
   [c2("Llamar a los estudiantes retirados por motivo económico","ofrecer plan de pagos · tarea individual"),"GA-Q-27 · 27 nov","Secretaría Quito","Coord. Académico Quito","2026-12-02",badge("Vencido","bad")],
   [c2("Enviar los indexados de enero a la sede que dicta","recursos aprobados: ninguno"),"GARC-V-11 · 30 nov","Coord. Académica Valle","Coord. Académica Valle","2026-12-12",badge("Por visto bueno","navy")],
   [c2("Negociar cobros pendientes","alianza institucional · recursos aprobados: $300 de viáticos"),"CEO-Q-3 · 1 dic","Gerencia","Gerencia","2026-12-15",badge("Pendiente","warn")]],wide=0,tid="comp")
 +kv(("Compromiso","tarea, recursos aprobados, uno o varios responsables y fecha límite; individual (cada responsable lleva su estado) o grupal (un solo estado)"),("Seguimiento","el responsable lo marca pendiente o ejecutado, con comentario obligatorio y archivo adjunto"),("Visto bueno","lo da el supervisor, que es quien citó la reunión; sin visto bueno el compromiso no se cierra"),("Heredar","los compromisos abiertos de un acta anterior se traen a la siguiente reunión"),("Recordatorios","3 días antes, el día que vence y cada 2 días si está vencido; a los 7 días de vencido se avisa al supervisor"),("Dónde se ven","cada responsable ve los suyos en Inicio; Gerencia ve este tablero con todos"),("Reemplaza","la herramienta externa de actas, donde los compromisos se ven acta por acta y vencen sin que nadie se entere")))
_pr_inf=(filters(search("Buscar","Informe o responsable…"),sel("Proceso",["Todos","Gestión Académica","Gestión Comercial","Gestión Administrativa y Financiera"]),sel("Estado",["Todos","En definición","Generado"]),actions=btn("Exportar"))
 +table(["Informe","Proceso","Sede","Responsables","Vistos buenos","Estado","Acción"],[
   [c2("Informe anual académico · Quito","plantilla 2026 · entrega 18 dic"),"Gestión Académica","Quito","Coord. Académica Quito","0 de 1",badge("En definición","warn"),btn("Enviar recordatorio de informe")],
   [c2("Informe anual académico · Valle","plantilla 2026 · entrega 18 dic"),"Gestión Académica","Valle","Coord. Académica Valle","1 de 1",badge("Generado","ok"),btn("Descargar informe en PDF")],
   [c2("Informe de gestión comercial","plantilla 2026 · entrega 18 dic"),"Gestión Comercial","Quito","Dirección Comercial","1 de 1",badge("Generado","ok"),btn("Descargar informe en PDF")],
   [c2("Informe administrativo · Ambato","plantilla 2026 · entrega 18 dic"),"Gestión Administrativa y Financiera","Ambato","Coord. Administrativa Ambato","0 de 1",badge("En definición","warn"),btn("Enviar recordatorio de informe")],
   [c2("Informe de gestión de Contabilidad","plantilla 2026 · entrega 18 dic"),"Gestión Administrativa y Financiera","Quito","Contabilidad · Dirección Administrativa","1 de 2",badge("En definición","warn"),btn("Enviar recordatorio de informe")]],sede=2,hide=(2,),wide=0,tid="inf")
 +kv(("Un informe","por área, sede y año, con uno o dos responsables"),("Datos del informe","nombre, procesos, responsables, quiénes pueden editarlo y quiénes pueden verlo (por persona, cargo o grupo de sede), período y fecha de entrega"),("Contenido por bloques","portada, título, subtítulo, párrafo y gráfica; la tabla de contenido se arma sola y el informe sale en PDF"),("Informe de revisión por la dirección","consolida los informes del año, con fecha de inicio, fecha de fin y quién consolida"),("Plantilla","objetivos y resumen ejecutivo, indicadores de gestión, avance de proyectos, plan de mejora (mantener, eliminar, reducir, incrementar), conclusiones y proyección"),("Indicadores","se llenan solos con los datos de la plataforma; el responsable escribe el análisis"),("Indicadores del informe académico","población por modalidad y programa, comparativo con el año anterior, crecimiento, deserción, causas de retiro, graduación, satisfacción estudiantil y evaluación docente, reclamos y capacitaciones"),("Cierre","queda generado cuando todos los responsables dan su visto bueno; cada cambio queda en el control de cambios")))
page("Presupuestos.html","Presupuestos y compromisos",shell("Presupuestos y compromisos","Presupuestos",
 '<p class="chips">'+_PROP+'</p>',
 tabs(["Presupuesto","Control de gastos","Flujo de caja anual","Solicitudes","Compromisos de reuniones","Informes de fin de año"],"Presupuesto",panels={"Presupuesto":_pr_tab,"Control de gastos":_pr_gas,"Flujo de caja anual":_pr_flu,"Solicitudes":_pr_sol,"Compromisos de reuniones":_pr_com,"Informes de fin de año":_pr_inf},counts={"Solicitudes":3,"Control de gastos":1}),
 subtitle="Topes de gasto por rubro, control de gastos con aprobación, solicitudes y seguimiento de los compromisos de cada reunión"),"Presupuestos y compromisos")


rows=[
 ("Acceso y transversales · todos los roles",[("Main.html","Login"),("RecuperarContrasena.html","Recuperar contraseña"),("VerificarCertificado.html","Verificar certificado (público)"),("PortalEstudiante.html","Portal del estudiante (propuesta fuera de alcance)"),("Home.html","Inicio por rol"),("Notificaciones.html","Notificaciones"),("Chatbot.html","Asistente interno")],"Login → Inicio por rol. El menú, las pestañas y los accesos cambian con el tipo de usuario ('Ver como' en la barra superior). Notificaciones y asistente acompañan todos los flujos."),
 ("Académico · Coordinación, profesores, secretaría",[("Programas.html","Programas, modalidades y tipos de clase"),("MarcarClase.html","Marcar clase con geolocalización (propuesta)"),("Estudiantes.html","Estudiantes"),("NuevoEstudiante.html","Nuevo estudiante"),("Ficha360.html","Ficha 360°"),("DetalleMatricula.html","Detalle de matrícula"),("CambioMatricula.html","Cambio de curso, horario o modalidad"),("ImportExport.html","Importar / exportar"),("Cursos.html","Cursos"),("Rematricula.html","Rematrícula (del cierre de notas a la matrícula)"),("RematriculaFactura.html","Matrícula y factura en una pantalla"),("NuevoCurso.html","Nuevo curso"),("DetalleCurso.html","Detalle de curso"),("CalificarCurso.html","Calificar curso (cierre de módulo)"),("ExamenesInternacionales.html","Exámenes internacionales (propuesta)"),("EntregaCertificado.html","Entregar certificado (identificación, firma y acta)"),("ActaCertificado.html","Acta de entrega de certificado"),("Sesiones.html","Registro de sesiones"),("RegistrarSesion.html","Sesión manual"),("Profesores.html","Profesores"),("FichaProfesor.html","Perfil del profesor"),("AltaProfesor.html","Alta de profesor"),("ContratacionProfesores.html","Contratación de profesores (pipeline)"),("NuevoCandidato.html","Nuevo candidato (ficha con documentos obligatorios)"),("ContratosDocente.html","Contratos docentes por curso (aceptación en el portal)"),("DetalleCandidato.html","Detalle de candidato"),("PaymentSheet.html","Payment sheet")],"Estudiantes → matrículas → cursos con código, aula y profesor validado → sesiones → progreso, pass/fail y certificados. Perfil del profesor con agenda, carga y payment sheet."),
 ("Comercial · Asesores, Dirección Comercial, secretaría",[("Leads.html","Leads y conversión (Kommo)"),("RegistrarWalkIn.html","Registrar walk-in (origen y cómo nos conoció)"),("Pedidos.html","Tienda en línea · pedidos WooCommerce"),("DetallePedido.html","Detalle de pedido (seguimiento)"),("TableroComercial.html","Tablero comercial (diario y mensual)"),("DetalleVenta.html","Detalle de venta (compra completa)"),("MatriculaContinuidad.html","Matrícula de continuidad (saldo a favor)"),("NuevaInscripcionExamen.html","Inscripción a examen internacional"),("VentaMercaderia.html","Venta de mercadería"),("InformeComisiones.html","Informe de comisiones del asesor"),("NuevaVenta.html","Nueva matrícula (por módulo)"),("MatriculaLead.html","Matrícula desde un lead (datos precargados)"),("Empresas.html","Empresas y grupos B2B"),("DetalleEmpresa.html","Detalle de empresa B2B"),("NuevaEmpresa.html","Nueva empresa y convenio"),("SolicitudDescuento.html","Solicitud de descuento"),("Aprobaciones.html","Bandeja de aprobaciones"),("Facturas.html","Facturas"),("DetalleFactura.html","Detalle de factura"),("RIDE.html","RIDE de la factura (PDF)"),("RegistrarPago.html","Registrar pago"),("NotaCredito.html","Nota de crédito"),("CierreCaja.html","Cierre de caja digital (listas para Contabilidad)"),("VerificarTransferencias.html","Verificar transferencias (sistema, lista de pagos y Contabilidad)"),("LinksPago.html","Links de pago (Datafast) y su historial"),("EnviosSRI.html","Envíos a Dora y al SRI (espera de 2 horas)"),("Comisiones.html","Período de comisiones"),("DetalleComision.html","Detalle por asesor"),("ReglasComision.html","Reglas de comisión")],"Venta por paquete de niveles → descuento fuera de regla pasa por aprobación → comisión del asesor calculada por reglas y pagada al cobrar."),
 ("Inventario · Secretaría, Administración de sucursal",[("Inventario.html","Stock por sede"),("EntregasLibros.html","Entregas de libros (digitales)"),("EntregarLibro.html","Entregar libro (tablet, firma y QR)"),("ReciboEntrega.html","Recibo de entrega en PDF"),("Movimientos.html","Ingresos, movimientos y pedidos"),("RecepcionPedido.html","Recibir pedido del proveedor (conteo y documento)"),("NuevoPedido.html","Nuevo pedido"),("RegistrarMovimiento.html","Registrar movimiento")],"Stock por sede y por ISBN, ingresos del proveedor con factura y comprobante, códigos de activación, pedidos con forecast."),
 ("Dirección · Gerencia, Dirección Comercial",[("Insights.html","Insights de IA"),("Reportes.html","Dashboard por rol"),("ConstructorReportes.html","Constructor de reportes"),("DashboardEjecutivo.html","Dashboard ejecutivo"),("PreciosMargenes.html","Precios, costos y márgenes (simulador y punto de equilibrio)"),("Automatizaciones.html","Automatizaciones (reglas, plantillas y registro)")],"Reportería self-service que reemplaza las vistas de TeamDesk y vista gerencial separada."),
 ("Administración · Administrador General",[("Usuarios.html","Usuarios y roles"),("NuevoUsuario.html","Nuevo usuario"),("Configuracion.html","Configuración"),("DetalleProducto.html","Detalle de producto o servicio"),("NuevaSede.html","Nueva sede"),("NuevoNivel.html","Nuevo nivel"),("NuevaRegla.html","Nueva regla"),("AuditLog.html","Audit log"),("Integraciones.html","Integraciones"),("Dora.html","Contabilidad · Dora (quién factura, catálogo, cuentas y puesta en marcha)"),("ReclutamientoAdministrativo.html","Reclutamiento de personal administrativo (propuesta)"),("IndexadosSedes.html","Indexados entre sedes (cuentas cruzadas)"),("HorasExtras.html","Personal y horas extras (propuesta)"),("Presupuestos.html","Presupuestos y compromisos (propuesta)")],"RBAC, catálogos (sedes, aulas, programas, productos, empresas), reglas configurables, trazabilidad completa e integraciones."),
]
rows=[(t,[(f,n) for f,n in files if f not in HIDDEN],d) for t,files,d in rows]
rows=[r for r in rows if r[1]]
sec=""
N=0
TOTAL=sum(len(f) for _,f,_ in rows)
for t,files,desc in rows:
    cards=""
    for f,n in files:
        N+=1; cards+=f'<a class="card" href="{f}"><span class="num">{N:02d}</span><span>{n}</span></a>'
    arrows=f'<div class="flow">{cards}</div>'
    sec+=f'<section><h2>{t}</h2><p>{desc}</p>{arrows}</section>'
idx=f'''<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="icon" href="assets/favicon.ico" sizes="any"><link rel="icon" type="image/png" sizes="32x32" href="assets/favicon-32.png"><link rel="apple-touch-icon" href="assets/apple-touch-icon.png">
<title>Wireframes Plataforma Cambridge</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700&display=swap">
<link rel="stylesheet" href="style.css">
</head>
<body class="hub">
<header class="hub-head">
<h1>Plataforma Cambridge · Mapa de pantallas</h1>
<p><a href="Main.html">← Entrar al mockup</a> · Mockup navegable con la identidad de Cambridge y datos ficticios. Cada pantalla es navegable: los botones y enlaces llevan a la siguiente pantalla del flujo. {TOTAL} pantallas que cubren los 11 módulos del contrato. Los botones de acción (guardar, aprobar, exportar…) muestran qué pasaría al confirmar. El selector de sede filtra cifras y tablas, y 'Ver como' cambia el tipo de usuario: menú, pestañas y accesos cambian según el rol.</p>
</header>
{sec}
<footer class="hub-foot">Orkesta · Cambridge School of Languages · Fase 0 Discovery y Diseño</footer>
</body>
</html>'''
open(os.path.join(ROOT,"Mapa.html"),"w").write(idx)
open(os.path.join(ROOT,"index.html"),"w").write('''<!doctype html>
<html lang="es"><head><meta charset="utf-8"><meta http-equiv="refresh" content="0; url=Main.html"><title>Plataforma Cambridge</title><link rel="icon" href="assets/favicon.ico" sizes="any"><link rel="icon" type="image/png" sizes="32x32" href="assets/favicon-32.png"><link rel="canonical" href="Main.html"></head>
<body style="font-family:sans-serif;padding:24px">Abriendo la plataforma… <a href="Main.html">Entrar</a></body></html>''')
css='''*{box-sizing:border-box}
:root{
  --bg:#F7F7F5;--surface:#FFFFFF;--surface-2:#F1F1EE;
  --ink:#16181D;--ink-2:#3D4350;--mute:#5E6573;
  --line:#E3E5E9;--line-strong:#8A909C;
  --navy:#1D3F8F;--navy-700:#152F6B;--navy-50:#EAF0FB;--ch1:#1D3F8F;--ch2:#4A68B8;--ch3:#7F97D3;--ch4:#B3C2E8;
  --red:#C4202F;--yellow:#F6C21C;--yellow-50:#FEF6D8;
  --ok:#1E7A4F;--ok-50:#EAF4EE;--warn:#9A5B00;--warn-50:#FDF3E1;--bad:#B42318;--bad-50:#FCEBEA;--info:#1D3F8F;--info-50:#EAF0FB;
  --font-ui:'IBM Plex Sans',system-ui,sans-serif;--font-mono:'IBM Plex Mono',ui-monospace,monospace;--font-display:'Source Serif 4',Georgia,serif;
  --t-12:12px;--t-13:13px;--t-14:14px;--t-16:16px;--t-20:20px;--t-24:24px;--t-32:32px;--lh-tight:1.2;--lh:1.5;
  --s-1:4px;--s-2:8px;--s-3:12px;--s-4:16px;--s-5:24px;--s-6:32px;--s-7:48px;--s-8:64px;
  --r-sm:4px;--r:6px;--r-lg:10px;
  --shadow-pop:0 8px 24px rgba(22,24,29,.12),0 1px 2px rgba(22,24,29,.08);
  --focus:0 0 0 2px #FFFFFF,0 0 0 4px var(--navy);
  --ease:cubic-bezier(.2,.8,.2,1);--dur-1:120ms;--dur-2:200ms;--hit:44px;
  /* alias de compatibilidad */
  --fill:var(--surface-2);--navy2:var(--navy-700);--tint-navy:var(--navy-50);--tint-red:var(--bad-50);--tint-yellow:var(--yellow-50);--tint-sky:var(--info-50);--tint-green:var(--ok-50);--sky:#4FA3DC
}
@media (prefers-reduced-motion:reduce){*{transition:none!important;animation:none!important}}
html{-webkit-text-size-adjust:100%}
[hidden]{display:none!important}
body{margin:0;font-family:var(--font-ui);color:var(--ink);background:var(--bg);font-size:var(--t-14);line-height:var(--lh)}
a{color:var(--navy);text-underline-offset:2px}a:hover{color:var(--navy-700)}
.wf-table .td a:not(.btn){text-decoration:none}.wf-table .td a:not(.btn):hover{text-decoration:underline}
:focus-visible{outline:none;box-shadow:var(--focus);border-radius:var(--r-sm)}
.sr{position:absolute!important;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
h1,h2,h3,h4{font-weight:600;line-height:var(--lh-tight)}
.mono,.code{font-family:var(--font-mono);font-variant-numeric:tabular-nums}
.num{font-variant-numeric:tabular-nums}

/* ===== shell ===== */
.app{display:flex;min-height:100vh}
.sidebar{width:232px;flex:none;background:var(--surface);border-right:1px solid var(--line);display:flex;flex-direction:column;padding:16px 12px;gap:4px;position:sticky;top:0;height:100vh;overflow:hidden}
.brand{display:flex;align-items:center;padding:4px 8px 16px;text-decoration:none}.brand img{width:100%;max-width:180px;height:auto;display:block}
.brand-dark{justify-content:center}
.sidebar nav{flex:1;overflow-y:auto;min-height:0;scrollbar-width:none;-ms-overflow-style:none;padding-bottom:12px}
.sidebar nav::-webkit-scrollbar{display:none}
.nav-area{display:flex;align-items:center;justify-content:space-between;min-height:34px;padding:8px 10px 4px;font-size:var(--t-12);letter-spacing:.05em;text-transform:uppercase;color:var(--ink-2);font-weight:600;cursor:pointer;list-style:none;user-select:none}.nav-area::-webkit-details-marker{display:none}.nav-area:hover{color:var(--ink)}
.nav-caret{width:12px;height:12px;transform:rotate(90deg);transition:transform var(--dur-1) var(--ease);color:var(--mute)}details.nav-group:not([open]) .nav-caret{transform:rotate(0)}
.nav-link{display:flex;align-items:center;gap:10px;min-height:40px;padding:0 10px;border-radius:var(--r);color:var(--ink-2);text-decoration:none;font-size:var(--t-14);font-weight:500;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;border-left:2px solid transparent;transition:background var(--dur-1) var(--ease)}
.nav-link:hover{background:var(--surface-2);color:var(--ink)}.nav-link.active{background:var(--navy-50);color:var(--navy);font-weight:600;border-left-color:var(--navy);border-radius:0 var(--r) var(--r) 0}
.nav-ico{width:18px;height:18px;flex:none;display:inline-flex}.nav-ico svg{width:18px;height:18px;stroke:currentColor;fill:none;stroke-width:1.6;stroke-linecap:round;stroke-linejoin:round}
.sidebar-more{position:absolute;left:0;right:0;bottom:0;height:56px;pointer-events:none;background:linear-gradient(to bottom,rgba(255,255,255,0),#fff 70%);opacity:0;transition:opacity var(--dur-2);display:flex;align-items:flex-end;justify-content:center;padding-bottom:8px;font-size:var(--t-12);color:var(--mute)}.sidebar-more::after{content:"Más opciones"}.sidebar.has-more .sidebar-more{opacity:1}
.sidebar-sede{display:none}
/* Menú lateral oscuro (16 nov, referencia del cliente) */
.sidebar{background:#10214A;border-right:0;color:#D5DEF2}
.sidebar .nav-area{color:#8FA3CF}.sidebar .nav-area:hover,.sidebar .nav-caret{color:#C9D4EE}
.sidebar .nav-link{color:#D5DEF2;border-left-color:transparent}.sidebar .nav-link:hover{background:rgba(255,255,255,.08);color:#fff}
.sidebar .nav-link.active{background:#2E57C2;color:#fff;border-left-color:transparent;border-radius:var(--r)}
.sidebar .nav-find{background:rgba(255,255,255,.07);border-color:rgba(255,255,255,.14);color:#9FB0D6}.sidebar .nav-find input{color:#fff}.sidebar .nav-find input::placeholder{color:#9FB0D6}
.sidebar .nav-find:focus-within{border-color:#8FB0F5;background:rgba(255,255,255,.12)}
.sidebar details.nav-group+details.nav-group{border-top-color:rgba(255,255,255,.1)}
.sidebar .sidebar-more{background:linear-gradient(to bottom,rgba(16,33,74,0),#10214A 70%);color:#9FB0D6}
/* Inicio */
.main:has(.hm)>.page-head{display:none}
.hm{display:flex;flex-direction:column;gap:20px}
.hm-hero{position:relative;overflow:hidden;border-radius:14px;background:linear-gradient(120deg,#10214A 0%,#1D3F8F 70%,#2E57C2 100%);color:#fff;padding:28px 32px;display:flex;align-items:center;gap:20px;min-height:150px}
.hm-hero::after{content:"";position:absolute;left:0;right:0;bottom:0;height:4px;background:linear-gradient(90deg,#C8202F 0 33%,#fff 33% 66%,#8FB0F5 66%)}
.hm-photo{position:absolute;top:0;right:0;bottom:0;width:54%;background:url(assets/home-banner.jpg) right center/cover no-repeat;-webkit-mask-image:linear-gradient(90deg,transparent 0,#000 38%);mask-image:linear-gradient(90deg,transparent 0,#000 38%)}
.hm-photo::after,.hm-promo::after{content:"";position:absolute;inset:0;pointer-events:none;background:rgba(16,33,74,.12)}
.hm-promo-tx{z-index:1}.hm-promo::after{left:40%;-webkit-mask-image:linear-gradient(90deg,transparent 0,#000 40%);mask-image:linear-gradient(90deg,transparent 0,#000 40%)}
.hm-hero-tx{position:relative;display:flex;flex-direction:column;gap:6px;flex:1;min-width:0}
.hm-hero h2{margin:0;font-family:var(--font-display);font-size:30px;font-weight:600;letter-spacing:-.01em}
.hm-hero p{margin:0;color:#D5DEF2;font-size:var(--t-16)}
.hm-date{align-self:flex-start;display:inline-flex;align-items:center;gap:8px;margin-top:6px;padding:6px 12px;border-radius:99px;background:rgba(255,255,255,.12);font-size:var(--t-13);font-weight:500}
.hm-cta{position:relative;background:#fff!important;color:#1D3F8F!important;border-color:#fff!important;font-weight:600}
.hm-ico-i,.hm-ico-i svg{width:18px;height:18px;display:inline-flex}.hm-ico-i svg{stroke:currentColor;fill:none;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}
.hm-kpis{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:16px}
.hm-kpi{background:var(--surface);border:1px solid var(--line);border-radius:12px;padding:18px;display:grid;grid-template-columns:auto 1fr;grid-template-rows:auto auto;gap:6px 14px;position:relative;overflow:hidden;min-width:0}
.hm-ico{display:inline-flex;align-items:center;justify-content:center;width:46px;height:46px;border-radius:50%;color:var(--c);background:color-mix(in srgb,var(--c) 12%,transparent);flex:none}
.hm-ico.sm{width:38px;height:38px;border-radius:10px}
.hm-kv{display:flex;flex-direction:column;gap:2px;min-width:0}.hm-kv b,.hm-kv b *{font-size:26px;font-weight:600;line-height:1.1;font-variant-numeric:tabular-nums;color:var(--ink)}.hm-kv>span{font-size:var(--t-13);color:var(--mute)}
.hm-trend{font-style:normal;font-size:12px;font-weight:600;align-self:flex-start;margin-top:4px;padding:2px 8px;border-radius:99px}
.hm-trend.up{color:var(--ok);background:var(--ok-50)}.hm-trend.down{color:var(--warn);background:var(--warn-50)}
.hm-spark{grid-column:1/-1;width:100%;height:42px;display:block}
.hm-row{display:grid;gap:20px}.hm-r1{grid-template-columns:minmax(0,1.15fr) minmax(0,1fr)}.hm-r2{grid-template-columns:minmax(0,1.2fr) minmax(0,.55fr) minmax(0,1.1fr)}
.hm-card{border-radius:12px}.hm-card .card-head h2{display:flex;align-items:center;gap:10px}
.hm-ico-h,.hm-ico-h svg{width:18px;height:18px;display:inline-flex;color:var(--navy)}.hm-ico-h svg{stroke:currentColor;fill:none;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}
.hm-tasks{list-style:none;margin:0;padding:0;display:flex;flex-direction:column}
.hm-tasks li{display:flex;align-items:center;gap:14px;padding:12px 0;border-top:1px solid var(--line)}.hm-tasks li:first-child{border-top:0}
.hm-tt{display:flex;flex-direction:column;flex:1;min-width:0}.hm-tt a{font-weight:600;color:var(--ink);text-decoration:none}.hm-tt a:hover{color:var(--navy);text-decoration:underline}.hm-tt small{color:var(--mute);font-size:var(--t-13)}
.hm-pill{font-size:12px;font-weight:600;padding:4px 10px;border-radius:99px;white-space:nowrap}.hm-pill.warn{color:var(--warn);background:var(--warn-50)}.hm-pill.bad{color:var(--bad);background:var(--bad-50)}
.hm-seg{display:inline-flex;gap:4px;padding:3px;border-radius:99px;background:var(--surface-2)}
.hm-seg button{font:inherit;font-size:var(--t-13);font-weight:600;border:0;background:none;color:var(--mute);padding:4px 12px;border-radius:99px;cursor:pointer;min-height:30px}
.hm-seg button[aria-pressed=true]{background:#1D3F8F;color:#fff}
.hm-line{width:100%;height:auto;display:block}.hm-line text{fill:var(--mute);font-size:11px;font-family:var(--font-ui)}.hm-line[hidden]{display:none}
.hm-bars{display:flex;flex-direction:column;gap:10px}.hm-sep{border-top:1px solid var(--line);padding-top:12px}
.hm-bar{display:grid;grid-template-columns:84px 1fr 44px;align-items:center;gap:12px;font-size:var(--t-14)}.hm-bar b{text-align:right;font-variant-numeric:tabular-nums}
.hm-track{height:10px;border-radius:99px;background:var(--surface-2);overflow:hidden}.hm-track i{display:block;height:100%;border-radius:99px}
.hm-grow{align-items:center;justify-content:center;text-align:center;gap:4px;background:var(--navy-50);border-color:transparent}
.hm-ico-big,.hm-ico-big svg{width:34px;height:34px;display:inline-flex;color:var(--navy)}.hm-ico-big svg{stroke:currentColor;fill:none;stroke-width:1.8}
.hm-grow b{font-size:34px;font-weight:600;color:var(--navy);line-height:1.1}.hm-grow span{font-size:var(--t-14);color:var(--ink-2)}.hm-grow small{color:var(--ok);font-weight:600;font-size:12px}
.hm-promo{position:relative;overflow:hidden;border-radius:12px;background:linear-gradient(135deg,#1D3F8F,#2E57C2);color:#fff;padding:24px;display:flex;align-items:center;min-height:200px}
.hm-promo-tx{position:relative;max-width:56%}
.hm-stud{position:absolute;right:0;bottom:0;height:100%;width:auto;max-width:50%;object-fit:cover;object-position:center top;-webkit-mask-image:linear-gradient(90deg,transparent 0,#000 30%);mask-image:linear-gradient(90deg,transparent 0,#000 30%)}
.hm-promo h2{margin:0 0 6px;font-family:var(--font-display);font-size:22px;font-weight:600}.hm-promo p{margin:0 0 14px;color:#D5DEF2;font-size:var(--t-14)}

@media (max-width:1280px){.hm-kpis{grid-template-columns:repeat(3,minmax(0,1fr))}.hm-r2{grid-template-columns:1fr 1fr}.hm-promo{grid-column:1/-1}}
@media (max-width:900px){.hm-r1{grid-template-columns:1fr}.hm-kpis{grid-template-columns:repeat(2,minmax(0,1fr))}.hm-photo{width:75%;opacity:.55}}
@media (max-width:600px){
  .hm-kpis{grid-template-columns:1fr 1fr;gap:10px}.hm-kpi:last-child{grid-column:1/-1}.hm-kpi{padding:14px;grid-template-columns:1fr;gap:8px}.hm-kpi .hm-ico{width:36px;height:36px}.hm-kv b,.hm-kv b *{font-size:22px}.hm-spark{height:32px}
  .hm-r2{grid-template-columns:1fr}.hm-hero{flex-direction:column;align-items:flex-start;padding:22px}.hm-hero h2{font-size:24px}.hm-promo-tx{max-width:62%}.hm-stud{max-width:48%}
  .hm-tasks li{display:grid;grid-template-columns:38px minmax(0,1fr) 24px;gap:6px 12px;align-items:start}.hm-tasks .hm-pill{grid-column:2;grid-row:2;justify-self:start}.hm-tasks .row-go{grid-column:3;grid-row:1}}

.tab .t-ico{display:inline-flex;width:16px;height:16px;flex:none;margin-right:8px;opacity:.75}.tab .t-ico svg{width:16px;height:16px;stroke:currentColor;fill:none;stroke-width:1.7;stroke-linecap:round;stroke-linejoin:round}
.tab.on .t-ico,.tab[aria-selected=true] .t-ico{opacity:1}
.tab{display:inline-flex;align-items:center}
.sidebar.has-more nav{padding-bottom:48px}
.nav-find{display:flex;align-items:center;gap:8px;margin:0 2px 8px;padding:0 10px;height:36px;border:1px solid var(--line);border-radius:var(--r);background:var(--surface-2);color:var(--mute);flex:none}
.nav-find .nav-ico,.nav-find .nav-ico svg{width:16px;height:16px}
.nav-find input{border:0;background:none;font:inherit;font-size:var(--t-13);flex:1;min-width:0;outline:none;color:var(--ink)}
.nav-find input::-webkit-search-cancel-button{display:none}
.nav-find:focus-within{box-shadow:var(--focus);background:var(--surface);border-color:var(--navy)}
.nav-link.nf-hide,details.nav-group.nf-hide{display:none!important}
details.nav-group+details.nav-group{border-top:1px solid var(--line);margin-top:4px}
@media (pointer:fine){.nav-link{min-height:34px}}
.shell-main{flex:1;min-width:0;display:flex;flex-direction:column}
.topbar{display:flex;align-items:center;gap:12px;min-height:60px;padding:8px 32px;background:var(--surface);border-bottom:1px solid var(--line);position:sticky;top:0;z-index:20}
.topbar-right{display:flex;align-items:center;gap:8px;margin-left:auto;flex:none}
.topbar .menu-btn{display:none}
.crumbs{display:flex;align-items:center;gap:8px;min-width:0;flex:1 1 auto;font-size:var(--t-13);color:var(--mute)}
.crumbs a{color:var(--ink-2);text-decoration:none}.crumbs a:hover{color:var(--navy);text-decoration:underline}
.crumbs .sep{color:var(--line-strong)}.crumbs .here{color:var(--ink);font-weight:500;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.back{width:36px;height:36px;border-radius:var(--r);border:1px solid var(--line);display:inline-flex;align-items:center;justify-content:center;color:var(--ink);text-decoration:none;flex:none}.back:hover{background:var(--surface-2)}
.search{display:flex;align-items:center;gap:8px;width:250px;background:var(--surface);border:1px solid var(--line-strong);border-radius:var(--r);padding:0 12px;height:40px;color:var(--mute)}
.search input{border:0;background:none;font:inherit;flex:1;outline:none;color:var(--ink);min-width:0}.search:focus-within{box-shadow:var(--focus)}.search svg{width:16px;height:16px;stroke:currentColor;fill:none;stroke-width:2}
.ctx-sede{display:inline-flex;align-items:center;gap:6px;height:40px;padding:0 4px 0 10px;border:1px solid var(--line-strong);border-radius:var(--r);color:var(--mute);background:var(--surface)}
.ctx-sede select{border:0;background:transparent;font:inherit;font-size:var(--t-14);color:var(--ink);height:38px}.ctx-sede select:focus{outline:none}.ctx-sede:focus-within{box-shadow:var(--focus)}
.icon-btn{position:relative;width:40px;height:40px;border-radius:var(--r);display:inline-flex;align-items:center;justify-content:center;background:transparent;border:1px solid transparent;text-decoration:none;color:var(--ink-2);cursor:pointer;font:inherit}
.icon-btn:hover{background:var(--surface-2)}.icon-btn svg{width:20px;height:20px;stroke:currentColor;fill:none;stroke-width:1.6;stroke-linecap:round;stroke-linejoin:round}
.icon-btn .dot{position:absolute;top:4px;right:2px;min-width:18px;height:18px;background:var(--red);color:#fff;font-size:12px;font-weight:600;border-radius:9px;padding:0 5px;display:inline-flex;align-items:center;justify-content:center}
.user{display:flex;align-items:center;gap:10px;font-size:var(--t-13);color:var(--ink);white-space:nowrap;background:none;border:0;font:inherit;cursor:pointer;padding:4px 8px;min-height:40px;border-radius:var(--r)}.user:hover{background:var(--surface-2)}.user .nav-caret{transform:rotate(90deg)}
.user #rol-user{display:flex;flex-direction:column;line-height:1.25;max-width:180px;overflow:hidden;text-overflow:ellipsis}.user #rol-user small{color:var(--mute);font-size:var(--t-12)}
.user-menu{position:relative}
.user-pop,.notif-pop,.menu-pop{position:absolute;right:0;top:calc(100% + 8px);background:var(--surface);border-radius:var(--r-lg);box-shadow:var(--shadow-pop);border:1px solid var(--line);z-index:30}
.user-pop{width:260px;padding:12px;display:flex;flex-direction:column;gap:8px;font-size:var(--t-14)}.user-pop[hidden],.notif-pop[hidden],.menu-pop[hidden]{display:none}
.user-pop-title{font-size:var(--t-12);letter-spacing:.04em;text-transform:uppercase;color:var(--mute);font-weight:600}
.user-pop label{display:flex;flex-direction:column;gap:4px;font-size:var(--t-13);color:var(--ink-2);font-weight:500}.user-pop select{height:40px;border:1px solid var(--line-strong);border-radius:var(--r);background:#fff;font:inherit;color:var(--ink);padding:0 8px}
.user-pop a{color:var(--ink);text-decoration:none;padding:10px 8px;border-radius:var(--r)}.user-pop a:hover{background:var(--surface-2)}.user-pop-foot{font-size:var(--t-12);color:var(--mute);padding:6px 8px 0;border-top:1px solid var(--line)}
.avatar{display:inline-flex;align-items:center;justify-content:center;border-radius:50%;background:var(--navy-50);color:var(--navy);font-weight:600;flex:none}
.avatar.sm{width:32px;height:32px;font-size:var(--t-13)}.avatar.lg{width:72px;height:72px;font-size:24px}
.main{padding:24px 32px 120px;display:flex;flex-direction:column;gap:32px;min-width:0;width:100%}
.page-head{display:flex;align-items:flex-start;gap:16px;flex-wrap:wrap}.page-head>div:first-child{flex:1 1 360px;min-width:0}
.page-head h1{margin:0;font-family:var(--font-display);font-size:var(--t-24);font-weight:600;letter-spacing:-.01em;color:var(--ink)}
.page-head p{margin:4px 0 0;color:var(--mute);font-size:var(--t-14);max-width:760px}
.page-head-actions{margin-left:auto;display:flex;gap:8px;align-items:center;flex-wrap:wrap;flex:0 1 auto;justify-content:flex-end}
.scrim{display:none}

/* ===== componentes base ===== */
.grid{display:grid;gap:24px}.g-cell{min-width:0;display:flex;flex-direction:column;gap:16px}.grid-2{grid-template-columns:repeat(2,minmax(0,1fr))}.grid-r{grid-template-columns:var(--cols)}
.row{display:flex;flex-wrap:wrap;align-items:center;gap:8px}
.card{background:var(--surface);border:1px solid var(--line);border-radius:var(--r);padding:24px;display:flex;flex-direction:column;gap:16px;min-width:0}
.card-head{display:flex;align-items:center;gap:12px;flex-wrap:wrap}.card-head h2{margin:0;font-size:var(--t-16);font-weight:600}.card-head>*:last-child:not(h2){margin-left:auto}
.card-hint{font-size:var(--t-13);color:var(--mute);margin-left:auto}
.btn{display:inline-flex;align-items:center;justify-content:center;gap:8px;min-height:var(--hit);padding:0 16px;border-radius:var(--r);border:1px solid var(--line-strong);background:var(--surface);color:var(--ink);font:inherit;font-size:var(--t-14);font-weight:500;text-decoration:none;cursor:pointer;white-space:nowrap;transition:background var(--dur-1) var(--ease),border-color var(--dur-1) var(--ease)}
a.btn:hover,.btn:hover{background:var(--surface-2);color:var(--ink)}.btn:active{background:var(--surface-2);border-color:var(--ink-2)}
.btn-primary{background:var(--navy);color:#fff;border-color:var(--navy)}a.btn-primary:hover,.btn-primary:hover{background:var(--navy-700);border-color:var(--navy-700);color:#fff}
.btn-ghost{border-color:transparent;background:transparent;color:var(--navy)}a.btn-ghost:hover,.btn-ghost:hover{background:var(--navy-50);color:var(--navy)}
.btn-danger{color:var(--red)}a.btn-danger:hover,.btn-danger:hover{background:var(--bad-50);color:var(--red)}
.btn[aria-disabled=true],.btn:disabled{background:var(--surface-2);color:var(--mute);border-color:var(--line);cursor:not-allowed}
.btn .nav-ico,.btn .nav-ico svg{width:16px;height:16px}
@media (pointer:fine){.filters .btn,.tbl .btn,.hero-actions .btn,.page-head-actions .btn{min-height:40px}}
.more{position:relative;display:inline-flex}
.menu-pop{min-width:220px;padding:6px;display:flex;flex-direction:column}
.menu-pop>*{width:100%;justify-content:flex-start;border:0!important;background:none;min-height:var(--hit);text-align:left}
.menu-pop>*:hover{background:var(--surface-2)}
.menu-pop [data-roles]{display:flex}
.kebab{width:var(--hit);height:var(--hit);padding:0;border-color:transparent;background:transparent;font-size:20px;line-height:1;color:var(--ink-2)}
.chev{display:inline-block;width:14px;height:14px;flex:none;background:currentColor;-webkit-mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath d='M9 5l7 7-7 7' fill='none' stroke='%23000' stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E") center/contain no-repeat;mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath d='M9 5l7 7-7 7' fill='none' stroke='%23000' stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E") center/contain no-repeat}
.chev-l{transform:rotate(180deg)}.chev-d{transform:rotate(90deg)}

/* estado: punto + texto */
.badge{display:inline-flex;align-items:flex-start;gap:6px;font-size:var(--t-13);font-weight:500;line-height:1.3;color:var(--ink-2);white-space:normal;text-align:left}
.badge::before{content:"";width:8px;height:8px;border-radius:50%;background:currentColor;flex:none;margin-top:.33em}
.b-t{display:flex;flex-direction:column}.b-d{color:var(--mute);font-weight:400;font-size:var(--t-12)}
.badge-ok{color:var(--ok)}.badge-warn{color:var(--warn)}.badge-bad{color:var(--bad)}.badge-navy,.badge-info{color:var(--info)}.badge-neutral{color:var(--mute)}
.tag{display:inline-flex;align-items:center;padding:2px 8px;border-radius:var(--r-sm);font-size:var(--t-12);font-weight:600;background:var(--surface-2);color:var(--ink-2);border:1px solid var(--line);white-space:normal;max-width:100%;overflow-wrap:anywhere}
.tag-warn{background:var(--warn-50);color:var(--warn);border-color:transparent}.tag-info{background:var(--info-50);color:var(--info);border-color:transparent}
.count{display:inline-flex;align-items:center;justify-content:center;min-width:20px;height:20px;padding:0 6px;border-radius:var(--r-sm);background:var(--surface-2);color:var(--ink-2);font-size:var(--t-12);font-weight:600}
.tab.on .count,[aria-selected=true] .count{background:var(--navy-50);color:var(--navy)}

/* franja de resumen */
.summary{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));background:var(--surface);border:1px solid var(--line);border-radius:var(--r)}
.sum-item{display:flex;flex-direction:column;gap:2px;padding:16px 20px;border-left:1px solid var(--line);min-width:0;text-align:left;font:inherit;color:inherit;background:none;border-top:0;border-right:0;border-bottom:0;text-decoration:none}
.sum-item:first-child{border-left:0}
button.sum-item,a.sum-item{cursor:pointer;transition:background var(--dur-1) var(--ease)}button.sum-item:hover,a.sum-item:hover{background:var(--surface-2);color:inherit}
.sum-item[aria-pressed=true]{background:var(--navy-50);box-shadow:inset 0 -2px 0 var(--navy)}
.sum-label{font-size:var(--t-13);color:var(--mute);font-weight:500}
.sum-value{font-size:var(--t-24);font-weight:500;font-variant-numeric:tabular-nums;line-height:1.25;color:var(--ink);overflow-wrap:anywhere}
.sum-sub{font-size:var(--t-13);color:var(--mute)}.sum-sub.is-bad{color:var(--bad)}.sum-sub.is-warn{color:var(--warn)}
.sum-sub.is-bad::before,.sum-sub.is-warn::before{content:"";display:inline-block;width:8px;height:8px;border-radius:50%;background:currentColor;margin-right:6px;vertical-align:1px}
/* compatibilidad: kpi suelto */
.kpi-label{font-size:var(--t-13);color:var(--mute)}.kpi-value{font-size:var(--t-24);font-weight:500;font-variant-numeric:tabular-nums}.kpi-sub{font-size:var(--t-13);color:var(--mute)}

/* formularios */
.field{display:flex;flex-direction:column;gap:6px;font-size:var(--t-13);color:var(--ink-2);font-weight:500;min-width:0}
.field label{font-weight:500;color:var(--ink);font-size:var(--t-13)}.field label em{color:var(--red);font-style:normal;margin-left:2px}
.field-head{display:flex;flex-direction:column;gap:2px}
/* dirección con Google Maps */
.field-span{grid-column:1/-1}
.gmap{border:1px solid var(--line);border-radius:var(--r);background:var(--surface);overflow:hidden;display:flex;flex-direction:column}
.gmap-search{display:flex;gap:8px;align-items:center;padding:10px;border-bottom:1px solid var(--line)}.gmap-search .ctl{flex:1;min-width:0}.gmap-search .cico{flex:0 0 auto}
.gmap-canvas{position:relative;height:220px;background:#EEF0EA;overflow:hidden}
.gmap-road{position:absolute;background:#fff;border:1px solid #E1E3DC}
.gmap-road.r1{left:0;right:0;top:48%;height:14px}.gmap-road.r2{top:0;bottom:0;left:38%;width:12px}.gmap-road.r3{top:0;bottom:0;left:72%;width:8px}
.gmap-park{position:absolute;left:44%;top:12%;width:24%;height:34%;background:#D9E8CF;border-radius:6px}
.gmap-pin{position:absolute;left:55%;top:52%;transform:translate(-50%,-100%);color:var(--navy);cursor:grab}.gmap-pin svg{width:32px;height:32px}
.gmap-label{position:absolute;left:46%;top:16%;font-size:var(--t-13);color:var(--mute)}
.gmap-attrib{position:absolute;right:8px;bottom:6px;font-size:11px;color:var(--mute)}
.gmap-foot{display:flex;flex-wrap:wrap;gap:8px 12px;align-items:center;padding:10px;font-size:var(--t-13)}.gmap-foot .field-hint{flex:1 1 240px}
@media (max-width:600px){.gmap-canvas{height:160px}}
.mod.is-new{animation:wizin var(--dur-2) var(--ease)}
.field-hint.is-warn{color:var(--warn)}
.review-facts{padding:4px 0}
.wf-row.is-new{background:var(--ok-50)}
@media print{.sidebar,.topbar,.ai-fab,.ai-panel,.form-foot,.filters,.filters-actions,.back,#wf-toast,dialog,.page-actions,.btn,.seg,.tabs{display:none !important}.main{padding:0}.card,.tbl-wrap{break-inside:avoid;border:0}body{background:#fff}.wf-table{font-size:11px}.panel[hidden]{display:none}}
.dep-group{display:contents}.dep-group[hidden]{display:none}
.field-hint{font-size:var(--t-13);color:var(--mute);font-weight:400;order:3}
.ctl{min-height:var(--hit);padding:0 12px;border:1px solid var(--line-strong);border-radius:var(--r);font:inherit;font-size:var(--t-14);font-weight:400;background:var(--surface);color:var(--ink);width:100%;transition:box-shadow var(--dur-1) var(--ease)}
.ctl:focus{outline:none;box-shadow:var(--focus)}.ctl[aria-invalid=true]{border-color:var(--bad)}
.field-error{color:var(--bad);font-size:var(--t-13);font-weight:400}
textarea.ctl{padding:10px 12px;resize:vertical;min-height:88px}select.ctl{appearance:auto}
.ctl-file{display:flex;align-items:center;justify-content:space-between;gap:12px;cursor:pointer;color:var(--mute)}.ctl-file b{font-weight:500;color:var(--navy)}
.form-grid{display:grid;gap:16px 24px;align-items:start}.cols-1{grid-template-columns:minmax(0,1fr)}.cols-2{grid-template-columns:repeat(2,minmax(0,1fr))}.cols-3{grid-template-columns:repeat(3,minmax(0,1fr))}.cols-4{grid-template-columns:repeat(4,minmax(0,1fr))}
.form-foot{display:flex;gap:8px;align-items:center;flex-wrap:wrap;position:sticky;bottom:0;background:var(--surface);border-top:1px solid var(--line);padding:12px 24px;margin:0 -32px -120px;z-index:15;box-shadow:0 -8px 24px rgba(22,24,29,.06)}
.form-foot .btn-primary{order:10;margin-left:auto}
.upload{border:1px dashed var(--line-strong);border-radius:var(--r);padding:20px;display:flex;flex-direction:column;align-items:flex-start;gap:6px;font-size:var(--t-14);width:100%;background:var(--surface)}.upload label{font-weight:500}
.upload .kpi-sub{font-size:var(--t-13)}

/* filtros */
.filters{display:flex;flex-wrap:wrap;gap:12px;align-items:flex-end;position:relative}
.filters>.field{min-width:160px}
.filters>.field:has(input[type=search]){flex:1 1 240px;min-width:240px;max-width:420px}
.filters-actions{margin-left:auto;display:flex;flex-wrap:wrap;gap:8px;align-items:center}
.btn-more{align-self:flex-end}
.btn-more[aria-expanded=true]{background:var(--navy-50);border-color:var(--navy);color:var(--navy)}
.filters-more{position:absolute;top:calc(100% + 8px);left:0;z-index:25;background:var(--surface);border:1px solid var(--line);border-radius:var(--r-lg);box-shadow:var(--shadow-pop);padding:16px;display:flex;flex-wrap:wrap;gap:12px;align-items:flex-end;max-width:min(720px,calc(100vw - 32px))}
.filters-more[hidden]{display:none}
.chips-active{flex-basis:100%;display:flex;flex-wrap:wrap;gap:8px;align-items:center;min-height:0}
.chips-active:empty{display:none}
.fchip{display:inline-flex;align-items:center;gap:6px;min-height:32px;padding:0 4px 0 10px;border:1px solid var(--line-strong);border-radius:var(--r-sm);background:var(--surface);font:inherit;font-size:var(--t-13);color:var(--ink);cursor:pointer}
.fchip b{font-weight:600}.fchip span{display:inline-flex;width:24px;height:24px;align-items:center;justify-content:center;color:var(--mute);font-size:16px}
.fchip:hover{background:var(--surface-2)}
.fclear{background:none;border:0;color:var(--navy);font:inherit;font-size:var(--t-13);cursor:pointer;min-height:32px;text-decoration:underline}
.result-count{font-size:var(--t-13);color:var(--mute)}

/* tablas */
.tbl-wrap{overflow-x:auto;border:1px solid var(--line);border-radius:var(--r);background:var(--surface)}
.tbl{display:grid;min-width:min(100%,640px)}
.wf-row{display:contents}.wf-row[hidden]{display:none}
.td-hide{display:none!important}
.th-num{justify-content:flex-end;text-align:right;white-space:nowrap}
.th{padding:0 16px;min-height:40px;display:flex;align-items:center;text-wrap:balance;font-weight:600;font-size:var(--t-12);color:var(--mute);text-transform:uppercase;letter-spacing:.02em;line-height:1.25;border-bottom:1px solid var(--line);background:var(--surface)}
.td{padding:12px 16px;min-height:48px;font-size:var(--t-14);border-bottom:1px solid var(--line);display:flex;align-items:center;min-width:0;overflow-wrap:normal;word-break:normal;transition:background var(--dur-1) var(--ease)}
.td.td-wide{overflow-wrap:anywhere}
.wf-row:hover .td{background:var(--surface-2)}
.wf-row[data-href] .td{cursor:pointer}
.wf-row[data-href]:focus-within .td{background:var(--navy-50)}
.wf-row:last-of-type .td{border-bottom:0}
.td.is-num{justify-content:flex-end;font-family:var(--font-mono);font-size:var(--t-13)}
.c2{display:flex;flex-direction:column;gap:2px;min-width:0}.c2>span{font-weight:500}.c2 small{color:var(--mute);font-size:var(--t-13);line-height:1.4}
.row-go{display:inline-flex;align-items:center;justify-content:center;width:32px;height:32px;border-radius:var(--r);color:var(--mute);text-decoration:none}
.row-go:hover{background:var(--navy-50);color:var(--navy)}
.td[data-label="Acción"]>.btn:not(.btn-primary):not(.kebab):not([data-menu]){border:0;background:none;padding:0;min-height:0;height:auto;color:var(--navy);font-weight:500;white-space:nowrap}
.td[data-label="Acción"]>.btn:not(.btn-primary):not(.kebab):not([data-menu]):hover{text-decoration:underline;background:none}
.row-link{display:inline-flex;align-items:center;gap:6px;font-weight:500;text-decoration:none;white-space:nowrap}.row-link:hover{text-decoration:underline}
.wf-empty{padding:24px;text-align:center;color:var(--mute)}
.pager{display:flex;align-items:center;gap:12px;font-size:var(--t-13);color:var(--mute);flex-wrap:wrap}.pages{margin-left:auto;display:flex;gap:4px}
.pg{min-width:40px;min-height:40px;padding:0 8px;border:1px solid var(--line);border-radius:var(--r);text-decoration:none;color:var(--ink);background:var(--surface);display:inline-flex;align-items:center;justify-content:center}.pg.on{background:var(--navy-50);color:var(--navy);border-color:var(--navy);font-weight:600}
.chk{width:18px;height:18px;accent-color:var(--navy)}

/* pestañas */
.tabs{display:flex;flex-wrap:wrap;gap:4px;border-bottom:1px solid var(--line);align-items:flex-end;position:relative}
.tab{display:inline-flex;align-items:center;gap:8px;min-height:var(--hit);padding:0 12px;font:inherit;font-size:var(--t-14);color:var(--ink-2);background:none;border:0;border-bottom:2px solid transparent;margin-bottom:-1px;cursor:pointer;text-decoration:none;font-weight:500;white-space:nowrap;transition:color var(--dur-1) var(--ease)}
.tab:hover{color:var(--ink)}.tab.on{color:var(--navy);border-bottom-color:var(--navy);font-weight:600}
.tab-more{position:relative;display:inline-flex}.tab-more .menu-pop{left:auto;right:0}
.panel{flex-direction:column;gap:24px}
.seg{display:inline-flex;align-self:flex-start;max-width:100%;flex-wrap:wrap;border:1px solid var(--line-strong);border-radius:var(--r);overflow:hidden;background:var(--surface)}
.seg button{min-height:40px;padding:0 14px;border:0;border-left:1px solid var(--line);background:none;font:inherit;font-size:var(--t-14);color:var(--ink-2);cursor:pointer;display:inline-flex;align-items:center;gap:6px}
.seg button:first-child{border-left:0}.seg button[aria-checked=true]{background:var(--navy-50);color:var(--navy);font-weight:600}
.seg-panel[hidden]{display:none}
.goto{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px}
.goto a{display:flex;flex-direction:column;gap:2px;padding:10px 12px;min-height:44px;border:1px solid var(--line-strong);border-radius:var(--r-sm);text-decoration:none;color:var(--ink)}
.goto a b{font-size:var(--t-14);font-weight:600;color:var(--navy)}.goto a small{font-size:var(--t-13);color:var(--mute)}
.goto a:hover{background:var(--navy-50);border-color:var(--navy)}
@media(max-width:1100px){.goto{grid-template-columns:repeat(2,minmax(0,1fr))}}@media(max-width:560px){.goto{grid-template-columns:1fr}}
.card[id]{scroll-margin-top:84px}.tab[id]{scroll-margin-top:84px}
.plan-sec[hidden]{display:none}.plan-vistas{margin:4px 0 16px}
@media (prefers-reduced-motion:no-preference){.panel,.plan-sec{animation:wf-in .22s ease-out}}
@keyframes wf-in{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:none}}
.search{position:relative}.search-pop{position:absolute;left:0;top:calc(100% + 8px);width:340px;max-width:calc(100vw - 32px);padding:6px;display:flex;flex-direction:column;background:var(--surface);border:1px solid var(--line);border-radius:var(--r-lg);box-shadow:var(--shadow-pop);z-index:40}
.search-pop[hidden]{display:none}.search-pop a{display:flex;flex-direction:column;gap:1px;padding:8px 10px;border-radius:var(--r-sm);text-decoration:none;color:var(--ink)}
.search-pop a b{font-size:var(--t-14);font-weight:600}.search-pop a small{font-size:var(--t-12);color:var(--mute)}.search-pop a:hover,.search-pop a:focus{background:var(--navy-50);outline:0}
.quick{display:flex;align-self:flex-start;flex-wrap:wrap;gap:8px;align-items:center}
.quick .q{min-height:40px;padding:0 12px;border:1px solid var(--line-strong);border-radius:var(--r-sm);background:var(--surface);font:inherit;font-size:var(--t-13);color:var(--ink-2);cursor:pointer}
.quick .q[aria-pressed=true]{background:var(--navy-50);border-color:var(--navy);color:var(--navy);font-weight:600}
.bulk{display:flex;align-items:center;gap:12px;flex-wrap:wrap;font-size:var(--t-13);color:var(--mute)}

/* kv y cabecera de detalle */
.kv{display:flex;flex-wrap:wrap;gap:8px 24px;font-size:var(--t-14);align-items:baseline}.kv .k{color:var(--mute)}.kv b{font-weight:500;overflow-wrap:anywhere}.kv>span{min-width:0;max-width:100%}
.hero{gap:20px}
.hero-top{display:flex;flex-wrap:wrap;align-items:center;gap:12px 16px}
.hero-tag{display:flex;align-items:center;gap:12px;flex-wrap:wrap}
.hero-code{font-family:var(--font-mono);font-weight:500;font-size:var(--t-16);color:var(--ink)}
.hero-actions{display:flex;flex-wrap:wrap;gap:8px;margin-left:auto;align-items:center}
.facts{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:16px 24px;margin:0}
.fact{min-width:0;margin:0}.fact dt{font-size:var(--t-13);color:var(--mute);margin-bottom:2px}.fact dd{margin:0;font-weight:500;font-size:var(--t-14);overflow-wrap:break-word;max-width:60ch}
.prog{display:flex;flex-direction:column;gap:6px;font-size:var(--t-13);color:var(--ink-2)}.prog-head{display:flex;justify-content:space-between;gap:12px}.prog-head b{font-weight:500;font-variant-numeric:tabular-nums}
.prog-track{height:6px;background:var(--surface-2);border-radius:3px;overflow:hidden}.prog-fill{height:100%;border-radius:3px;transition:width var(--dur-2) var(--ease)}
.td .prog{min-width:90px;width:100%}
.list{margin:0;padding-left:18px;font-size:var(--t-14);line-height:1.8}
.note{display:none}

/* pasos de proceso (reemplaza pastillas con flechas) */
.proc{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;counter-reset:proc}
.proc li{position:relative;display:grid;grid-template-columns:28px 1fr auto;gap:2px 12px;padding:0 0 16px;counter-increment:proc;align-items:start}
.proc li::before{content:counter(proc);width:28px;height:28px;border-radius:50%;border:1px solid var(--line-strong);background:var(--surface);color:var(--ink-2);font-size:var(--t-13);font-weight:600;display:inline-flex;align-items:center;justify-content:center;grid-row:span 2;position:relative;z-index:1}
.proc li:not(:last-child)::after{content:"";position:absolute;left:13.5px;top:28px;bottom:0;width:1px;background:var(--line)}
.proc li:last-child{padding-bottom:0}
.proc .p-t{font-weight:600;font-size:var(--t-14);padding-top:3px}.proc .p-d{grid-column:2;font-size:var(--t-13);color:var(--mute)}.proc .p-s{grid-row:1;grid-column:3;font-size:var(--t-13);padding-top:3px}
.proc li.is-done::before{content:"✓";background:var(--ok-50);border-color:var(--ok);color:var(--ok)}
.proc li.is-now::before{border:2px solid var(--navy);color:var(--navy)}
.proc-h{flex-direction:row;gap:0}.proc-h li{flex:1;min-width:0;display:flex;flex-direction:column;align-items:flex-start;gap:2px;padding:0 24px 0 0}
.proc-h li::before{flex:none;margin-bottom:8px}
.proc-h li:not(:last-child)::after{left:36px;right:8px;top:14px;bottom:auto;width:auto;height:1px}
.proc-h .p-t{padding-top:0}.proc-h .p-s{font-size:var(--t-12);color:var(--mute);padding-top:0}

/* asistente de pasos (wizard) */
.wizard{display:grid;grid-template-columns:minmax(0,1fr) 300px;gap:24px;align-items:start}
.wizard>.wiz-main{min-width:0;display:flex;flex-direction:column;gap:24px}
.stepper{list-style:none;margin:0;padding:0;display:grid;grid-auto-flow:column;grid-auto-columns:1fr;gap:0}
.stepper li{position:relative}
.stepper li:not(:last-child)::after{content:"";position:absolute;top:22px;left:calc(50% + 22px);right:calc(-50% + 22px);height:2px;background:var(--line)}
.stepper li.is-done:not(:last-child)::after{background:var(--navy)}
.stepper button{display:flex;flex-direction:column;align-items:center;gap:8px;width:100%;background:none;border:0;font:inherit;color:var(--mute);cursor:pointer;padding:0 4px;min-height:var(--hit)}
.stepper button:disabled{cursor:default}
.stepper .s-n{width:44px;height:44px;border-radius:50%;border:1px solid var(--line-strong);background:var(--surface);display:inline-flex;align-items:center;justify-content:center;font-weight:600;font-size:var(--t-14);color:var(--mute);position:relative;z-index:1;transition:all var(--dur-2) var(--ease)}
.stepper .s-n svg{width:20px;height:20px;stroke:#fff;fill:none;stroke-width:2.4;stroke-linecap:round;stroke-linejoin:round}
.stepper .s-t{font-size:var(--t-13);text-align:center;line-height:1.3;font-weight:500}
.stepper li.is-done .s-n{background:var(--navy);border-color:var(--navy)}
.stepper li.is-done .s-t{color:var(--ink-2)}
.stepper li[aria-current=step] .s-n{border:2px solid var(--navy);background:var(--navy);color:#fff}
.stepper li[aria-current=step] .s-t{color:var(--ink);font-weight:600}
.stepper li.is-error .s-n{border:2px solid var(--bad);color:var(--bad)}
.stepper li.is-error .s-t::after{content:" · Revisar";color:var(--bad)}
.wiz-progress{height:3px;margin-top:14px;background:var(--surface-2);border-radius:2px;overflow:hidden}.wiz-progress i{display:block;height:100%;background:var(--navy);transition:width var(--dur-2) var(--ease)}
.wiz-mobile{display:none;align-items:center;gap:12px;font-size:var(--t-14)}.wiz-mobile b{font-weight:600}
.wiz-step{background:var(--surface);border:1px solid var(--line);border-radius:var(--r);padding:24px;display:flex;flex-direction:column;gap:24px}
.wizard.is-on .wiz-step{display:none}.wizard.is-on .wiz-step.on{display:flex;animation:wizin var(--dur-2) var(--ease)}
@keyframes wizin{from{opacity:0;transform:translateY(4px)}to{opacity:1;transform:none}}
.wiz-step>h3{margin:0;font-size:var(--t-20);font-weight:600;outline:none}
.wiz-step>h3 small{display:block;font-size:var(--t-14);color:var(--mute);font-weight:400;margin-top:4px}
.wiz-summary{position:sticky;top:84px;background:var(--surface);border:1px solid var(--line);border-radius:var(--r);padding:0}
.wiz-summary>summary{list-style:none;padding:16px 20px;font-weight:600;font-size:var(--t-16);cursor:default;display:flex;justify-content:space-between;gap:8px}
.wiz-summary>summary::-webkit-details-marker{display:none}
.wiz-sum-body{padding:0 20px 20px;display:flex;flex-direction:column;gap:12px;font-size:var(--t-14)}
.wiz-sum-body dl{margin:0;display:grid;grid-template-columns:1fr auto;gap:6px 12px}.wiz-sum-body dt{color:var(--mute)}.wiz-sum-body dd{margin:0;text-align:right;font-weight:500;font-variant-numeric:tabular-nums}
.wiz-sum-body hr{border:0;border-top:1px solid var(--line);margin:4px 0}
.wiz-sum-body .tot dd{font-size:var(--t-20)}
.wiz-saved{font-size:var(--t-13);color:var(--mute)}
.review{display:flex;flex-direction:column}.review>div{display:grid;grid-template-columns:200px 1fr auto;gap:12px;padding:12px 0;border-bottom:1px solid var(--line);align-items:start}.review>div:last-child{border-bottom:0}.review dt{color:var(--mute);font-size:var(--t-13)}.review dd{margin:0}
/* paso clásico (lista vertical, p. ej. constructor de reportes) */
.step{display:flex;gap:16px;padding:20px 0;border-top:1px solid var(--line)}.step:first-child{border-top:0;padding-top:0}
.step-n{flex:none;width:28px;height:28px;border-radius:50%;border:1px solid var(--navy);color:var(--navy);font-weight:600;display:inline-flex;align-items:center;justify-content:center;font-size:var(--t-13)}
.step-body{flex:1;min-width:0;display:flex;flex-direction:column;gap:16px}.step-body h3{margin:0;font-size:var(--t-16);display:flex;align-items:baseline;gap:10px;flex-wrap:wrap}.step-body h3 small{font-size:var(--t-13);color:var(--mute);font-weight:400}
/* módulos seleccionables (paso 2) */
.mod-group{border:1px solid var(--line);border-radius:var(--r);overflow:hidden}
.mod-group>header{padding:10px 16px;background:var(--surface-2);font-size:var(--t-13);font-weight:600;color:var(--ink-2)}
.mod{display:grid;grid-template-columns:110px minmax(0,1fr) auto;gap:4px 16px;align-items:start;min-height:68px;padding:12px 16px;border-top:1px solid var(--line)}
.mod>:nth-child(1){grid-row:span 2}.mod>:nth-child(3){grid-column:2;grid-row:2}.mod>:nth-child(4){grid-column:3;grid-row:2;text-align:right}.mod>:nth-child(5){grid-column:3;grid-row:1;text-align:right}
.mod .mono{white-space:nowrap}.mod>:nth-child(3) small,.mod>:nth-child(4) small{display:inline;margin-left:6px}
.mod:first-of-type{border-top:0}
.mod .m-n b{display:block;font-weight:600}.mod .m-n small,.mod small{color:var(--mute);font-size:var(--t-13);display:block}
.mod .code{font-size:var(--t-13)}
/* libro contable */
.ledger{display:grid;grid-template-columns:minmax(180px,1fr) max-content max-content max-content;border:1px solid var(--line);border-radius:var(--r);overflow:hidden;background:var(--surface)}
.ledger>div{padding:12px 16px;border-bottom:1px solid var(--line);font-size:var(--t-14)}
.ledger .lh{font-size:var(--t-12);font-weight:600;color:var(--mute);text-transform:uppercase;letter-spacing:.04em;padding-top:10px;padding-bottom:10px}
.ledger .n{text-align:right;font-family:var(--font-mono);font-size:var(--t-13);white-space:nowrap}
.ledger .lt{border-top:3px double var(--ink-2);border-bottom:0;font-weight:600}
.ledger small{display:block;color:var(--mute);font-size:var(--t-13)}

/* franja de etapas (embudo) */
.stages{display:grid;grid-template-columns:repeat(var(--n,4),minmax(0,1fr));background:var(--surface);border:1px solid var(--line);border-radius:var(--r)}
.stages-head{grid-column:1/-1;display:flex;align-items:center;gap:12px;flex-wrap:wrap;padding:12px 20px;border-bottom:1px solid var(--line);font-size:var(--t-14)}
.stages-head b{font-weight:600}
.stage{display:flex;flex-direction:column;gap:4px;padding:16px 20px;border:0;border-left:1px solid var(--line);background:none;font:inherit;color:inherit;text-align:left;cursor:pointer;min-height:var(--hit)}
.stages-head+.stage{border-left:0}
.stage:hover{background:var(--surface-2)}.stage[aria-pressed=true]{background:var(--navy-50);box-shadow:inset 0 -2px 0 var(--navy)}
.stage .st-name{display:inline-flex;align-items:center;gap:8px;font-weight:500;font-size:var(--t-14)}
.stage .st-name i{width:8px;height:8px;border-radius:50%;background:var(--sc,var(--mute))}
.stage .st-count{font-size:var(--t-24);font-weight:500;font-variant-numeric:tabular-nums}
.stage .st-rate{font-size:var(--t-13);color:var(--mute)}
.stages-head .sync-ok{flex:1 1 280px;color:var(--mute)}.stages-head .sync-ok::before{background:var(--ok)}.stages-head>span:last-child{flex:none}
.kpi-2x2{grid-template-columns:1fr 1fr}
.totals{margin:0 0 0 auto;display:flex;flex-direction:column;gap:6px;min-width:min(100%,380px);font-size:var(--t-14)}
.totals>div{display:flex;justify-content:space-between;gap:24px;align-items:baseline}
.totals dt{color:var(--mute)}.totals dd{margin:0;font-family:var(--font-mono);font-variant-numeric:tabular-nums;white-space:nowrap}
.totals .t-total{border-top:3px double var(--ink-2);padding-top:8px;margin-top:2px}.totals .t-total dt{color:var(--ink);font-weight:600}.totals .t-total dd{font-weight:600;font-size:var(--t-16)}
.sync-ok{display:inline-flex;align-items:center;gap:6px;color:var(--ok);font-size:var(--t-13)}.sync-ok::before{content:"";width:8px;height:8px;border-radius:50%;background:currentColor}

/* gráficos */
.hbars{display:flex;flex-direction:column;gap:10px}.hbar{display:grid;grid-template-columns:minmax(100px,160px) 1fr 56px;gap:12px;align-items:center;font-size:var(--t-14)}.hbar-track{height:8px;background:var(--surface-2);border-radius:2px;overflow:hidden}.hbar-fill{height:100%;background:var(--navy);border-radius:2px}.hbar b{text-align:right;font-weight:500;font-variant-numeric:tabular-nums}
.chart{display:flex;flex-direction:column;gap:10px}.vbars{display:flex;gap:8px;padding:18px 0 6px;position:relative;align-items:flex-end}
.yaxis{position:absolute;left:0;top:18px;bottom:28px;display:flex;flex-direction:column;justify-content:space-between;font-size:var(--t-12);color:var(--mute)}.vbars.axed{padding-left:32px}
.vgroup{display:flex;flex-direction:column;align-items:center;gap:8px;flex:1;min-width:0}.vbars-stack{display:flex;align-items:flex-end;gap:4px}.vbar{width:22px;border-radius:2px 2px 0 0;position:relative}.vbar span{position:absolute;top:-18px;left:50%;transform:translateX(-50%);font-size:var(--t-12);color:var(--mute)}
.vlabel{font-size:var(--t-12);color:var(--mute);text-align:center}
.sbar{position:relative;width:26px}.sbar-track{position:absolute;inset:0;background:var(--surface-2);border-radius:2px}.sbar-fill{position:absolute;left:0;right:0;bottom:0;display:flex;flex-direction:column-reverse;gap:1px;overflow:hidden;border-radius:2px}
.legend{display:flex;flex-wrap:wrap;gap:16px;font-size:var(--t-13);color:var(--mute)}.leg{display:inline-flex;align-items:center;gap:6px}.leg i{width:10px;height:10px;border-radius:2px;display:inline-block}
.funnel{display:flex;flex-direction:column;gap:8px}.funnel-row{display:flex;align-items:center;gap:12px;font-size:var(--t-14)}.shares{display:flex;flex-direction:column;gap:16px}.share-top{display:flex;justify-content:space-between;align-items:baseline;font-size:var(--t-14)}.share-top i{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:8px}.share-top b{font-weight:500;font-variant-numeric:tabular-nums}.share-track{height:8px;background:var(--line);border-radius:4px;margin:6px 0 4px;overflow:hidden}.share-track div{height:100%;border-radius:4px}.share-pct{font-size:var(--t-13);color:var(--mute)}.share-note{margin:16px 0 0;padding-top:12px;border-top:1px solid var(--line);font-size:var(--t-13);color:var(--mute)}.d-up{color:var(--ok);font-weight:500}
.funnel-row>span{flex:none;white-space:nowrap}.funnel-bar{min-width:72px;color:#fff;padding:8px 12px;font-weight:500;border-radius:var(--r-sm);font-variant-numeric:tabular-nums}
.stack{display:flex;height:10px;border-radius:2px;overflow:hidden;gap:2px;background:var(--surface-2)}
.gauge{display:flex;flex-direction:column;align-items:center;gap:2px;min-width:0}.gauge svg{max-width:100%}.gauges{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;margin-top:6px}

/* ruta de niveles (portal) */
.route{list-style:none;margin:0;padding:0;display:flex;gap:6px}
.route li{display:flex;flex-direction:column;gap:6px;min-width:0}
.route .r-bar{height:8px;border-radius:2px;background:var(--line);overflow:hidden;position:relative}
.route .r-bar i{display:block;height:100%;background:var(--navy)}
.route .is-done .r-bar{background:var(--ok)}
.route .is-paid .r-bar{background:none;border:1px dashed var(--line-strong);height:8px}
.route .r-name{display:flex;align-items:center;gap:6px;font-weight:600;font-size:var(--t-14)}
.route .r-name svg{width:14px;height:14px;stroke:var(--ok);fill:none;stroke-width:2.6;stroke-linecap:round;stroke-linejoin:round}
.route .r-det{font-size:var(--t-13);color:var(--mute)}
.route .is-now .r-name{color:var(--navy)}
.route .r-here{font-size:var(--t-12);font-weight:600;color:var(--navy);text-transform:uppercase;letter-spacing:.04em}
.route .is-todo .r-name{color:var(--mute);font-weight:500}
.route .r-paid{color:var(--ink-2)}
.level-big{font-family:var(--font-display);font-size:var(--t-32);font-weight:600;line-height:1;color:var(--navy)}
.prog-top{display:grid;grid-template-columns:minmax(0,1fr) 300px;gap:32px;align-items:start}
.prog-who{display:flex;align-items:baseline;gap:16px;flex-wrap:wrap;margin-bottom:20px}
.prog-who .p-prog{font-size:var(--t-14);color:var(--mute)}
.stat-line{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:16px;margin-top:20px;padding-top:16px;border-top:1px solid var(--line)}
.stat-line div{display:flex;flex-direction:column}.stat-line span{font-size:var(--t-13);color:var(--mute)}.stat-line b{font-size:var(--t-20);font-weight:500;font-variant-numeric:tabular-nums}
.next-class{border-left:1px solid var(--line);padding-left:32px;display:flex;flex-direction:column;gap:8px}
.next-class .nc-when{font-family:var(--font-display);font-size:var(--t-24);font-weight:600}
.checklist{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:8px}
.checklist li{display:flex;align-items:center;gap:10px;font-size:var(--t-14)}
.checklist svg{width:18px;height:18px;stroke:var(--ok);fill:none;stroke-width:2.4;stroke-linecap:round;stroke-linejoin:round;flex:none}
.opts{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:12px;border:0;margin:0;padding:0}
.opt{display:flex;gap:12px;align-items:flex-start;padding:16px;border:1px solid var(--line-strong);border-radius:var(--r);background:var(--surface);cursor:pointer;min-height:var(--hit)}
.opt input{margin-top:3px;accent-color:var(--navy);width:18px;height:18px}
.opt b{display:block;font-weight:600}.opt small{display:block;color:var(--mute);font-size:var(--t-13)}
.opts[disabled] .opt,.opt.is-disabled{background:var(--surface-2);color:var(--mute);cursor:not-allowed;border-color:var(--line)}
.why{font-size:var(--t-13);color:var(--mute)}

/* tareas (inicio) */
.tasks{list-style:none;margin:0;padding:0;border:1px solid var(--line);border-radius:var(--r);background:var(--surface)}
.tasks li{display:grid;grid-template-columns:minmax(0,1fr) auto auto;gap:16px;align-items:center;padding:12px 20px;border-top:1px solid var(--line);min-height:56px}
.tasks li:first-child{border-top:0}
.tasks a{font-weight:500;text-decoration:none}.tasks a:hover{text-decoration:underline}.tasks small{display:block;color:var(--mute);font-size:var(--t-13)}
.hero-number{display:flex;flex-direction:column;gap:4px}.hero-number .hn-label{font-size:var(--t-14);color:var(--mute)}.hero-number .hn-value{font-size:40px;font-weight:500;font-variant-numeric:tabular-nums;line-height:1.1}.hero-number .hn-sub{font-size:var(--t-14);color:var(--ok)}

/* ficha / perfil */
.profile{background:var(--surface);border:1px solid var(--line);border-radius:var(--r);overflow:hidden;display:flex;flex-direction:column;position:sticky;top:16px;align-self:start}
@media (max-width:1024px){.profile{position:static}}
.profile-cover{display:none}
.profile-body{padding:24px;display:flex;flex-direction:column;align-items:flex-start;gap:8px;text-align:left}
.profile h2{margin:6px 0 0;font-size:var(--t-20);font-family:var(--font-display)}.profile .actions{display:flex;gap:8px;width:100%;margin-top:6px;flex-wrap:wrap}.profile .actions .btn{flex:1}
.profile .section{width:100%;text-align:left;margin-top:12px;padding-top:16px;border-top:1px solid var(--line)}.profile .section h3{margin:0 0 10px;font-size:var(--t-14)}
.clist{display:flex;flex-direction:column;gap:10px;font-size:var(--t-14)}.clist div{display:flex;gap:12px;align-items:center}
.cico{width:32px;height:32px;border-radius:var(--r);background:var(--surface-2);color:var(--ink-2);display:inline-flex;align-items:center;justify-content:center;flex:none}.cico svg{width:16px;height:16px;stroke:currentColor;fill:none;stroke-width:1.6;stroke-linecap:round;stroke-linejoin:round}.clist b{display:block;color:var(--mute);font-weight:400;font-size:var(--t-13)}
.awards{display:flex;flex-direction:column;gap:8px;font-size:var(--t-14)}.awards div{display:flex;gap:10px;align-items:center}.awards i{width:8px;height:8px;border-radius:50%;background:var(--ok);flex:none;font-size:0}
.hours{display:flex;align-items:baseline;gap:6px}.hours b{font-size:28px;font-weight:500}.hours span{color:var(--mute);font-size:var(--t-14)}
.chips{display:flex;flex-wrap:wrap;gap:12px}.chip{padding:10px 12px;border:1px solid var(--line);border-radius:var(--r);font-size:var(--t-13);color:var(--mute);flex:1;min-width:120px;background:var(--surface)!important}.chip b{display:block;font-size:var(--t-14);color:var(--ink)}
.perf{display:flex;gap:20px;align-items:center;flex-wrap:wrap}.perf-legend{display:flex;flex-direction:column;gap:8px;font-size:var(--t-14);flex:1;min-width:180px}.perf-legend div{display:flex;align-items:center;gap:8px}.perf-legend i{width:8px;height:8px;border-radius:50%;display:inline-block}.perf-legend b{margin-left:auto;font-weight:500;color:var(--ink-2)}
.trend{position:relative;border-top:1px solid var(--line);padding:48px 0 0}.trend .big{position:absolute;left:0;top:12px;font-size:var(--t-13);color:var(--mute)}.trend .big b{font-size:var(--t-20);color:var(--ink);font-weight:500}.trend .big .up{color:var(--ok);font-size:var(--t-13);margin-left:6px;font-weight:500}
.quote{border-left:2px solid var(--line-strong);padding:4px 0 4px 14px;font-size:var(--t-14);line-height:1.5;color:var(--ink-2)}
.course{display:grid;grid-template-columns:40px minmax(170px,2fr) 90px 52px max-content 64px;gap:16px;align-items:center;padding:12px 0;border-bottom:1px solid var(--line);font-size:var(--t-14)}.course:last-child{border-bottom:0}
.course-ico{width:40px;height:40px;border-radius:var(--r);display:inline-flex;align-items:center;justify-content:center;background:var(--surface-2)!important;color:var(--ink-2)!important}.course-ico svg{width:20px;height:20px;stroke:currentColor;fill:none;stroke-width:1.6;stroke-linecap:round;stroke-linejoin:round}
.course-name a{font-weight:600;text-decoration:none}.course-name small{display:block;color:var(--mute);margin-top:2px;font-size:var(--t-13)}
.course-meta{display:flex;flex-direction:column;gap:4px;color:var(--mute);font-size:var(--t-13)}.course-meta span{display:inline-flex;align-items:center;gap:5px}.course-meta svg{width:14px;height:14px;stroke:currentColor;fill:none;stroke-width:2}
.course-state{display:flex;flex-direction:column;align-items:flex-start;gap:4px}.course-state small{color:var(--mute);font-size:var(--t-12);text-transform:uppercase;letter-spacing:.04em;margin-top:2px}
.course-grade{font-size:var(--t-16);font-weight:500;font-variant-numeric:tabular-nums}.course-grade small{color:var(--mute);font-weight:400;font-size:var(--t-13)}
.journey-stats .kv{display:grid;grid-template-columns:repeat(4,minmax(0,1fr))}

/* constructor de reportes */
.picker-areas{display:flex;flex-direction:column;gap:16px}.pick-area h4{margin:0 0 8px;font-size:var(--t-12);letter-spacing:.04em;text-transform:uppercase;color:var(--mute);font-weight:600}
.picker{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:12px}
.pick{display:flex;flex-direction:column;align-items:flex-start;gap:6px;text-align:left;padding:14px 16px;border-radius:var(--r);border:1px solid var(--line-strong);background:var(--surface);font:inherit;cursor:pointer;color:var(--ink);min-height:104px}
.pick b{font-size:var(--t-14);line-height:1.3}.pick small{font-size:var(--t-13);color:var(--mute);line-height:1.4}.pick:hover{background:var(--surface-2)}.pick.on{border-color:var(--navy);background:var(--navy-50);box-shadow:inset 0 0 0 1px var(--navy)}
.pick-ico{width:20px;height:20px;color:var(--navy)}.pick-ico svg{width:20px;height:20px;stroke:currentColor;fill:none;stroke-width:1.6;stroke-linecap:round;stroke-linejoin:round}
.pills{display:inline-flex;flex-wrap:wrap;border:1px solid var(--line-strong);border-radius:var(--r);overflow:hidden}
.pill{min-height:40px;padding:0 14px;border:0;border-left:1px solid var(--line);background:var(--surface);font:inherit;font-size:var(--t-14);color:var(--ink-2);cursor:pointer}.pill:first-child{border-left:0}.pill:hover{background:var(--surface-2)}.pill.on{background:var(--navy-50);color:var(--navy);font-weight:600}
.pill-row{display:flex;align-items:center;gap:16px;flex-wrap:wrap;margin-top:12px}.pill-row>span{font-size:var(--t-13);color:var(--mute);min-width:64px}
.plain{margin:0;font-size:var(--t-16);line-height:1.6;border-left:2px solid var(--navy);padding:4px 0 4px 16px}
.saved-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:12px}
.saved{display:flex;flex-direction:column;gap:4px;padding:16px;border-radius:var(--r);border:1px solid var(--line);text-decoration:none;color:var(--ink);background:var(--surface)}.saved:hover{border-color:var(--navy);background:var(--surface-2)}
.saved b{font-size:var(--t-14)}.saved small{font-size:var(--t-13);color:var(--mute)}.saved-meta{display:inline-flex;align-items:center;gap:6px;font-size:var(--t-13);color:var(--navy);margin-top:6px}.saved-meta .nav-ico,.saved-meta .nav-ico svg{width:14px;height:14px}.saved-old{font-size:var(--t-12);color:var(--mute)}
.calc{display:flex;flex-direction:column}.calc-row{display:flex;align-items:center;gap:16px;padding:12px 0;border-bottom:1px solid var(--line)}.calc-row:last-child{border-bottom:0}
.calc-n{flex:none;width:28px;height:28px;border-radius:50%;border:1px solid var(--line-strong);color:var(--ink-2);font-weight:600;font-size:var(--t-13);display:inline-flex;align-items:center;justify-content:center}
.calc-txt{flex:1;min-width:0}.calc-txt b{display:block;font-size:var(--t-14)}.calc-txt small{display:block;color:var(--mute);font-size:var(--t-13);line-height:1.45;margin-top:2px}
.calc-amt{flex:none;font-family:var(--font-mono);font-size:var(--t-14);min-width:96px;text-align:right}
.calc-row.total{border-top:3px double var(--ink-2);border-bottom:0;margin-top:4px;padding-top:14px}.calc-row.total .calc-n{background:var(--navy);border-color:var(--navy);color:#fff}.calc-row.total .calc-amt{font-size:var(--t-20);color:var(--ink);font-weight:500}
.tree,.tree ul{list-style:none;margin:0;padding:0}.tree ul{margin-left:16px;border-left:1px solid var(--line);padding-left:16px}.tree li{margin:6px 0}
.tree-node{display:inline-flex;flex-direction:column;padding:8px 12px;border-radius:var(--r);border:1px solid var(--line);background:var(--surface);min-width:260px}.tree-node b{font-size:var(--t-14)}.tree-node small{color:var(--mute);font-size:var(--t-13)}
.tree>li>.tree-node{border-color:var(--navy);color:var(--navy)}
.cal{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:1px;background:var(--line);border:1px solid var(--line);border-radius:var(--r);overflow:hidden}.cal div{min-height:90px;padding:10px;font-size:var(--t-13);background:var(--surface)}

/* asistente */
.sched{display:flex;flex-direction:column;gap:12px}.ai-fab{position:fixed;right:24px;bottom:84px;width:52px;height:52px;border-radius:50%;border:0;background:var(--navy);color:#fff;box-shadow:var(--shadow-pop);cursor:pointer;display:flex;align-items:center;justify-content:center;z-index:40}
.ai-fab .nav-ico,.ai-fab .nav-ico svg{width:22px;height:22px}.ai-fab:hover{background:var(--navy-700)}.ai-fab.on{background:var(--ink)}
.ai-fab-dot{position:absolute;top:4px;right:4px;width:10px;height:10px;border-radius:50%;background:var(--yellow);border:2px solid #fff}
.ai-panel{position:fixed;right:24px;bottom:148px;width:380px;max-width:calc(100vw - 32px);max-height:min(620px,calc(100vh - 170px));background:var(--surface);border-radius:var(--r-lg);box-shadow:var(--shadow-pop);display:flex;flex-direction:column;z-index:40;overflow:hidden;border:1px solid var(--line)}
.ai-panel[hidden]{display:none}
.ai-panel-head{display:flex;align-items:center;gap:10px;padding:12px 16px;border-bottom:1px solid var(--line)}.ai-panel-head b{display:block;font-size:var(--t-14)}.ai-panel-head small{color:var(--mute);font-size:var(--t-13)}.ai-panel-head .icon-btn{margin-left:auto;font-size:20px}
.ai-spark{width:32px;height:32px;border-radius:var(--r);background:var(--navy-50);color:var(--navy);display:inline-flex;align-items:center;justify-content:center;flex:none}.ai-spark .nav-ico,.ai-spark svg{width:18px;height:18px}
.ai-log{flex:1;overflow:auto;padding:14px;display:flex;flex-direction:column;gap:10px;min-height:160px}.ai-log .msg{max-width:88%}.typing{color:var(--mute)}
.ai-chips{display:flex;flex-wrap:wrap;gap:6px;padding:0 14px 10px}
.chipq{border:1px solid var(--line-strong);background:var(--surface);border-radius:var(--r-sm);padding:6px 10px;font:inherit;font-size:var(--t-13);color:var(--ink-2);cursor:pointer;text-align:left;min-height:32px}.chipq:hover{background:var(--surface-2)}
.chipq-main{background:var(--navy)!important;color:#fff!important;border-color:var(--navy)!important;display:inline-flex;align-items:center;gap:6px}.chipq-main .nav-ico,.chipq-main .nav-ico svg{width:14px;height:14px}
.ai-in{display:flex;gap:8px;padding:12px 14px;border-top:1px solid var(--line)}
.btn-ask{border-style:dashed}
.chat{width:100%;background:var(--surface);border:1px solid var(--line);border-radius:var(--r);display:flex;flex-direction:column;height:calc(100vh - 220px);min-height:480px}.chat-log{flex:1;padding:18px;display:flex;flex-direction:column;gap:12px;overflow:auto}
.msg{max-width:min(70%,720px);padding:10px 14px;border-radius:var(--r-lg);font-size:var(--t-14);line-height:1.5}.msg.me{align-self:flex-end;background:var(--navy);color:#fff}.msg.bot{align-self:flex-start;background:var(--surface-2)}.chat-in{display:flex;gap:8px;padding:12px;border-top:1px solid var(--line)}

/* insights */
.insights{display:flex;flex-direction:column;border:1px solid var(--line);border-radius:var(--r);background:var(--surface)}
.insight{display:grid;grid-template-columns:140px 1fr;gap:16px;padding:16px 20px;border-top:1px solid var(--line)}.insight:first-child{border-top:0}
.insight-side{display:flex;flex-direction:column;gap:6px;align-items:flex-start}.insight-side small{color:var(--mute);font-size:var(--t-13)}
.insight-area{display:block;color:var(--mute);font-size:var(--t-12);text-transform:uppercase;letter-spacing:.04em;margin-bottom:4px;font-weight:600}
.insight-body b{display:block;font-size:var(--t-16);margin-bottom:4px;font-weight:600}.insight-body p{margin:0 0 12px;color:var(--ink-2);font-size:var(--t-14);line-height:1.55}
.insight-actions{display:flex;flex-wrap:wrap;gap:8px}

/* notificaciones */
.notif{position:relative}.notif-pop{width:360px;overflow:hidden}
.notif-head{display:flex;align-items:center;justify-content:space-between;padding:12px 16px;border-bottom:1px solid var(--line);font-size:var(--t-14)}.notif-head a{font-size:var(--t-13);text-decoration:none;font-weight:600}
.notif-item{display:flex;gap:12px;align-items:flex-start;padding:12px 16px;text-decoration:none;color:var(--ink);border-bottom:1px solid var(--line)}.notif-item:last-child{border-bottom:0}.notif-item:hover{background:var(--surface-2)}.notif-item.read{color:var(--ink-2)}.notif-item.read b{font-weight:500}
.notif-item b{display:block;font-size:var(--t-14);font-weight:600;line-height:1.35}.notif-item small{color:var(--mute);font-size:var(--t-13)}
.notif-ico{flex:none;width:8px;height:8px;margin-top:7px;border-radius:50%;background:var(--mute)}
.notif-ico.nt-red{background:var(--bad)}.notif-ico.nt-yellow{background:var(--warn)}.notif-ico.nt-navy{background:var(--info)}.notif-ico.nt-green{background:var(--ok)}

/* diálogo, toast */
#wf-dialog{border:1px solid var(--line);border-radius:var(--r-lg);box-shadow:var(--shadow-pop);padding:24px;max-width:480px;font-family:var(--font-ui);color:var(--ink)}#wf-dialog::backdrop{background:rgba(22,24,29,.4)}
#wf-dialog h2{font-size:var(--t-20)!important}#wf-dialog p{color:var(--ink-2)!important}
#wf-toast{position:fixed;left:50%;bottom:24px;transform:translateX(-50%);background:var(--ink);color:#fff;padding:12px 20px;border-radius:var(--r);font-size:var(--t-14);display:none;z-index:60;box-shadow:var(--shadow-pop)}

/* acceso y portal */
.auth{min-height:100vh;display:flex;align-items:center;justify-content:center;background:var(--bg);padding:24px}
.auth form{width:100%;max-width:420px;background:var(--surface);border:1px solid var(--line);border-radius:var(--r);padding:32px;display:flex;flex-direction:column;gap:14px}
.auth h1{margin:4px 0 0;font-size:var(--t-24)!important;font-family:var(--font-display)}.auth label{font-size:var(--t-13);font-weight:500}
.auth .card{padding:16px}
.portal{min-height:100vh;background:var(--bg)}
.portal-top{display:flex;align-items:center;gap:16px;flex-wrap:wrap;padding:10px 32px;background:var(--surface);border-bottom:1px solid var(--line);position:sticky;top:0;z-index:5}
.portal-top img{height:36px;display:block}.portal-title{display:flex;flex-direction:column;min-width:0}.portal-title b{font-size:var(--t-16);font-family:var(--font-display)}.portal-title small{font-size:var(--t-13);color:var(--mute)}
.portal-user{margin-left:auto;display:flex;align-items:center;gap:10px;font-size:var(--t-14);flex-wrap:wrap;min-width:0}.portal-user span{display:flex;flex-direction:column;line-height:1.25}.portal-user small{color:var(--mute);font-size:var(--t-13)}
.portal-main{padding:24px 32px 80px;display:flex;flex-direction:column;gap:24px}
.dash{display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:20px}
.dash-cell{min-width:0;display:flex;flex-direction:column}.dash-cell>.card{flex:1}
.dash-cell.s7{grid-column:span 7}.dash-cell.s12{grid-column:span 12}.home-dash .dash-cell>section{height:100%}
.dash-cell.s3{grid-column:span 3}.dash-cell.s4{grid-column:span 4}.dash-cell.s5{grid-column:span 5}.dash-cell.s6{grid-column:span 6}.dash-cell.s8{grid-column:span 8}
.dash-next{justify-content:center;gap:8px}.dash-big{margin:0;font-family:var(--font-display);font-size:var(--t-24);font-weight:600;color:var(--navy)}.dash-sub{margin:0;color:var(--mute);font-size:var(--t-14)}
.level-inline{font-size:var(--t-24)!important;line-height:1}
@media (max-width:1100px){.dash-cell.s3,.dash-cell.s4,.dash-cell.s5{grid-column:span 6}.dash-cell.s8{grid-column:span 12}.home-dash .dash-cell{grid-column:span 12}}
.bottom-nav,.mobile-only{display:none}
.portal-me{display:inline-flex;border-radius:50%;text-decoration:none}.portal-me:focus-visible{outline:2px solid var(--navy);outline-offset:2px}
@media (max-width:700px){
  .dash-cell{grid-column:span 12!important}
  .portal-main{padding:16px 16px calc(96px + env(safe-area-inset-bottom,0px))}
  .portal-main>.tabs{display:none}
  .portal-top{padding:8px max(16px,env(safe-area-inset-right,0px)) 8px max(16px,env(safe-area-inset-left,0px));flex-wrap:nowrap;gap:10px}
  .portal-top img{height:28px;flex:none}.portal-top>a{flex:none}.portal-title{flex:1 1 auto;min-width:0}.portal-title b{display:none}
  .portal-title .tag{display:block;font-size:11px;padding:2px 6px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:100%}
  .portal-user{flex:none;flex-wrap:nowrap;margin-left:0}.portal-user>span,.portal-logout{display:none}
  .mobile-only{display:block}
  .bottom-nav{display:grid;grid-template-columns:repeat(5,1fr);position:fixed;left:0;right:0;bottom:0;z-index:20;background:var(--surface);border-top:1px solid var(--line);padding:6px max(8px,env(safe-area-inset-right,0px)) calc(6px + env(safe-area-inset-bottom,0px)) max(8px,env(safe-area-inset-left,0px));box-shadow:0 -4px 16px rgba(22,24,29,.06)}
  .bottom-nav a{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:3px;min-height:52px;border-radius:var(--r);text-decoration:none;color:var(--mute);font-size:11px;font-weight:500}
  .bottom-nav a[aria-current=page]{color:var(--navy);font-weight:600}
  .bottom-nav a[aria-current=page] .bn-ico{background:var(--navy-50)}
  .bottom-nav .bn-ico{display:inline-flex;align-items:center;justify-content:center;width:44px;height:26px;border-radius:13px}
  .bottom-nav .bn-ico svg{width:20px;height:20px;stroke:currentColor;fill:none;stroke-width:1.7;stroke-linecap:round;stroke-linejoin:round}
}
.section-title{margin:0;font-size:var(--t-16);font-weight:600}

/* entrega digital de libros */
.deliver{display:grid;grid-template-columns:minmax(0,1fr) 360px;gap:24px;align-items:start}
.deliver-main{display:flex;flex-direction:column;gap:16px;min-width:0}
.deliver-aside{position:sticky;top:88px;display:flex;flex-direction:column;gap:16px;min-width:0}
.scan{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:16px}
.scan .ctl{flex:1 1 240px;min-height:var(--hit);font-family:var(--font-mono);font-size:var(--t-16)}
.scan .btn{min-height:var(--hit)}
.checks{display:flex;flex-direction:column;border:1px solid var(--line);border-radius:var(--r);overflow:hidden}
.check{display:flex;gap:14px;align-items:flex-start;padding:14px 16px;min-height:var(--hit);border-top:1px solid var(--line);cursor:pointer;font-size:var(--t-14)}
.check:first-child{border-top:0}.check:hover{background:var(--surface-2)}
.check input{width:24px;height:24px;margin-top:1px;flex:none;accent-color:var(--navy)}
.check b{display:block;font-weight:600}.check small{display:block;color:var(--mute);font-size:var(--t-13);margin-top:2px}
.sigpad{position:relative;border:1.5px dashed var(--line-strong);border-radius:var(--r);background:var(--surface);height:230px;touch-action:none}
.sigpad canvas{position:absolute;inset:0;width:100%;height:100%;touch-action:none;cursor:crosshair}
.sigpad .sig-hint{position:absolute;left:20px;right:20px;bottom:36px;border-bottom:1px solid var(--line-strong);padding-bottom:4px;color:var(--mute);font-size:var(--t-13);pointer-events:none}
.sigpad.is-signed{border-style:solid;border-color:var(--ok)}
.sig-bar{display:flex;gap:12px;align-items:center;flex-wrap:wrap;margin-top:10px}
.sig-status{font-size:var(--t-13);color:var(--mute)}.sig-status.is-ok{color:var(--ok);font-weight:600}
.qrbox{display:grid;grid-template-columns:176px minmax(0,1fr);gap:24px;align-items:center;margin-bottom:12px}
.qrbox svg{width:176px;height:176px;border:1px solid var(--line);border-radius:var(--r);padding:8px;background:#fff}
.qr-side{display:flex;flex-direction:column;gap:10px;align-items:flex-start}.qr-side p{margin:0;color:var(--ink-2);font-size:var(--t-14);line-height:1.5}
.receipt{background:#fff;color:var(--ink);border:1px solid var(--line-strong);border-radius:var(--r-sm);padding:40px 44px;max-width:720px;display:flex;flex-direction:column;gap:20px}
.receipt-head{display:flex;justify-content:space-between;align-items:flex-start;gap:16px;border-bottom:2px solid var(--ink);padding-bottom:16px}
.receipt-head img{height:40px;display:block}.rc-num{display:flex;flex-direction:column;align-items:flex-end;gap:2px;font-size:var(--t-14)}.rc-num small{color:var(--mute)}
.receipt h2{font-family:var(--font-display);font-size:var(--t-24);margin:0}
.receipt dl{display:grid;grid-template-columns:150px minmax(0,1fr);gap:8px 16px;margin:0;font-size:var(--t-14)}.receipt dt{color:var(--mute)}.receipt dd{margin:0;font-weight:500}
.receipt-sign{display:grid;grid-template-columns:1fr 1fr;gap:32px;margin-top:8px}
.receipt-sign>div{display:flex;flex-direction:column;gap:2px;font-size:var(--t-13);color:var(--mute)}.sig-line{display:flex;align-items:flex-end;min-height:88px;border-bottom:1px solid var(--ink);padding-bottom:4px;margin-bottom:4px}
.receipt-sign img{display:block;max-height:80px;max-width:100%}.receipt-sign b{color:var(--ink);font-size:var(--t-14)}
.receipt-foot{display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap;border-top:1px solid var(--line);padding-top:12px;font-size:var(--t-12);color:var(--mute)}
@media (max-width:1180px){.deliver{grid-template-columns:minmax(0,1fr)}.deliver-aside{position:static}}
@media (max-width:600px){.qrbox{grid-template-columns:1fr}.qrbox svg{width:100%;max-width:220px;height:auto}.receipt{padding:24px 18px}.receipt dl{grid-template-columns:1fr}.receipt-sign{grid-template-columns:1fr}}
@media print{.receipt{border:0;padding:0;max-width:none}}

/* ocupación proyectada */
.occ{display:flex;flex-direction:column;gap:8px;min-width:280px;padding:10px 0}
.occ-top{display:flex;align-items:center;justify-content:space-between;gap:24px}
.occ-n{display:flex;align-items:baseline;gap:10px}
.occ-n b{font-family:var(--font-mono);font-size:var(--t-20);line-height:1;font-weight:600;color:var(--ink)}
.occ-n span{font-size:var(--t-13);color:var(--mute)}
.occ-pct{font-family:var(--font-mono);font-size:var(--t-13);font-weight:600;line-height:1;color:var(--ink-2)}
.occ-bar{position:relative;display:flex;height:8px;border-radius:99px;background:var(--surface-2);box-shadow:inset 0 0 0 1px var(--line)}
.occ-bar i{display:block;height:100%}.occ-bar i:first-child{border-radius:99px 0 0 99px}
.occ-in{background:var(--navy)}
.occ-ex{background:var(--ch4);border-radius:0 99px 99px 0}
.occ-min{position:absolute;top:-6px;bottom:-6px;width:2px;margin-left:-1px;background:var(--ink);border-radius:1px}
.occ-ok{--occ:var(--ok)}.occ-warn{--occ:var(--warn)}.occ-bad{--occ:var(--bad)}
.occ-line{font-size:var(--t-13);color:var(--mute);font-variant-numeric:tabular-nums}
.occ-key{display:flex;flex-wrap:wrap;gap:4px 16px;margin:0}
.occ-key>div{display:flex;flex-direction:row-reverse;align-items:baseline;gap:4px}
.occ-key dd{margin:0;font-family:var(--font-mono);font-size:var(--t-13);font-weight:600;color:var(--ink)}
.occ-key dt{display:flex;align-items:center;gap:6px;font-size:var(--t-13);color:var(--mute);white-space:nowrap}
.occ-key dt::before{content:"";flex:none;width:8px;height:8px;border-radius:2px;background:var(--navy)}
.occ-key .k-ex dt::before{background:var(--ch4)}.occ-key .k-free dt::before{background:var(--surface-2);box-shadow:inset 0 0 0 1px var(--line-strong)}
@media (max-width:600px){.occ{min-width:0}.occ-key>div{padding:10px}}
[data-canal-wrap] .seg-panel{margin-top:16px}
.tbl .mono{white-space:nowrap}
/* verificación de transferencias */
.vt-pick{max-width:420px;margin-bottom:12px}
.vt-grid{display:flex;flex-direction:column;border:1px solid var(--line);border-radius:var(--r);overflow:hidden}
.vt-row{display:grid;grid-template-columns:1.3fr 1fr 1fr 1.3fr .9fr;gap:12px;align-items:center;padding:12px 16px;border-top:1px solid var(--line);font-size:var(--t-14)}
.vt-row:first-child{border-top:0}.vt-head{background:var(--surface-2);font-size:var(--t-12);color:var(--mute);text-transform:uppercase;letter-spacing:.04em}
.vt-row.is-diff{background:var(--bad-50)}.vt-row span{min-width:0;word-break:break-word}
.mail-data{display:grid;grid-template-columns:150px minmax(0,1fr);gap:6px 12px;margin:0;font-size:var(--t-14)}.mail-data dt{color:var(--mute)}.mail-data dd{margin:0;font-weight:500}
@media (max-width:600px){.vt-row{grid-template-columns:1fr 1fr}.vt-head{display:none}.vt-row b{grid-column:1/-1}}
/* vouchers de tarjeta */
.nowrap{white-space:nowrap}
.vch-in{display:flex;gap:6px;flex-wrap:wrap}.vch-file{cursor:pointer;margin-left:6px}
/* cierre de caja */
.pay-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:16px;margin:16px 0}.pay-group{border:1px solid var(--line);border-radius:8px;padding:8px 12px 10px;margin:0;min-width:0}.pay-group legend{font-size:var(--t-13);font-weight:600;color:var(--mute);padding:0 6px}
.pay-item{display:flex;align-items:center;gap:10px;min-height:36px;font-size:var(--t-14);cursor:pointer}.pay-item span:first-of-type{flex:1;min-width:0}.pay-item .mono{color:var(--mute)}.pay-foot{display:flex;flex-wrap:wrap;gap:12px;align-items:center;margin-bottom:16px}.sim-params .field{flex:1 1 170px;margin:0}
.geo-top{display:flex;flex-wrap:wrap;gap:12px;align-items:flex-end}.geo-top .field{flex:1 1 260px;margin:0}.geo-top .btn{flex:none}.geo-hint{margin:6px 0 0}.geo-dist{margin:12px 0 0}.geo-dist[hidden]{display:none}[data-geo] .cc-res{margin-top:12px}
@media(max-width:600px){.geo-top .btn,.geo-acc .btn{width:100%}}
.geo-dist{font-size:var(--t-14);font-weight:600;color:var(--ink)}.geo-acc{display:flex;flex-wrap:wrap;gap:12px;margin-top:16px}
.cc-res{margin:12px 0 0;padding:10px 14px;border-radius:var(--r);font-size:var(--t-14);font-weight:600;background:var(--surface-2);border:1px solid var(--line)}
.cc-res.is-ok{color:var(--ok);background:var(--ok-50);border-color:var(--ok)}.cc-res.is-bad{color:var(--bad);background:var(--bad-50);border-color:var(--bad)}
/* automatizaciones */
.switch{position:relative;display:inline-block;width:44px;height:26px;vertical-align:middle;margin-right:8px}
.switch input{position:absolute;inset:0;opacity:0;width:100%;height:100%;margin:0;cursor:pointer}
.switch span{position:absolute;inset:0;border-radius:99px;background:var(--line-strong);transition:background .15s}
.switch span::after{content:"";position:absolute;left:3px;top:3px;width:20px;height:20px;border-radius:50%;background:#fff;transition:transform .15s}
.switch input:checked+span{background:var(--ok)}.switch input:checked+span::after{transform:translateX(18px)}
.switch input:focus-visible+span{outline:2px solid var(--focus);outline-offset:2px}
/* pagos con varios métodos */
.pago-line{display:flex;flex-direction:column;gap:12px;margin-bottom:14px;padding:16px;border:1px solid var(--line);border-radius:var(--r);background:var(--surface)}
.pago-line[hidden]{display:none}.pago-head{display:flex;align-items:center;justify-content:space-between;gap:12px;font-size:var(--t-14)}
.pago-bar{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;padding:12px 16px;border:1px solid var(--line);border-radius:var(--r);background:var(--surface-2)}
.pagos-sum{font-size:var(--t-14);font-weight:600;color:var(--mute)}.pagos-sum.is-ok{color:var(--ok)}.pagos-sum.is-warn{color:var(--warn)}.pagos-sum.is-bad{color:var(--bad)}
/* inscripción a exámenes: documento obligatorio */
.doc-req{display:flex;flex-direction:column;gap:10px;margin:12px 0;padding:14px 16px;border:1px solid var(--line);border-left:3px solid var(--bad);border-radius:var(--r);background:var(--bad-50)}
.doc-req.is-ok{border-left-color:var(--ok);background:var(--ok-50)}.doc-req.is-missing{box-shadow:0 0 0 2px var(--bad)}
.doc-status{display:flex;flex-direction:column;gap:2px;font-size:var(--t-14)}.doc-status span{color:var(--ink-2);font-size:var(--t-13)}
/* recepción de pedidos */
.rec-step{display:inline-flex;align-items:center;gap:6px}.rec-step .btn{min-width:var(--hit);padding:0;font-size:var(--t-16)}
.rec-tools{display:flex;align-items:center;gap:12px;flex-wrap:wrap;margin-bottom:12px}.rec-tools span{font-size:var(--t-13);color:var(--mute)}
.rec-in{width:96px;min-height:var(--hit);text-align:right;font-family:var(--font-mono)}
.rec-sum{display:flex;flex-direction:column;gap:2px;margin-top:12px;padding:12px 16px;border:1px solid var(--line);border-radius:var(--r);background:var(--surface-2)}
.rec-sum b{font-size:var(--t-16)}.rec-sum span{font-size:var(--t-13);color:var(--ink-2)}
/* ajustes: cambio de modalidad o de curso */
.nc{display:flex;flex-direction:column;gap:12px}
.nc-out{display:grid;grid-template-columns:1fr 1fr 2fr;border:1px solid var(--line);border-radius:var(--r);background:var(--surface-2);overflow:hidden}
.nc-out>div{display:flex;flex-direction:column;gap:4px;padding:12px 16px;border-left:1px solid var(--line)}.nc-out>div:first-child{border-left:0}
.nc-out span{font-size:var(--t-12);color:var(--mute);text-transform:uppercase;letter-spacing:.04em}.nc-out b{font-size:var(--t-14);color:var(--ink)}
.nc[data-nc-tipo="nc"] [data-nc-resultado]{color:var(--ok)}.nc[data-nc-tipo="cobro"] [data-nc-resultado]{color:var(--warn)}
@media (max-width:600px){.nc-out{grid-template-columns:1fr}.nc-out>div{border-left:0;border-top:1px solid var(--line)}.nc-out>div:first-child{border-top:0}}
/* calendario del curso */
.cal{display:flex;flex-direction:column;gap:14px}
.cal-in{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:14px;align-items:start}
.lbl{display:block;font-size:var(--t-13);font-weight:500;margin-bottom:6px}
.daychips{display:flex;gap:6px;flex-wrap:wrap}.daychip{position:relative}.daychip input{position:absolute;opacity:0;inset:0;cursor:pointer}
.daychip span{display:inline-flex;align-items:center;justify-content:center;min-width:40px;min-height:var(--hit);padding:0 8px;border:1px solid var(--line-strong);border-radius:var(--r);background:var(--surface);font-size:var(--t-14);font-weight:500;color:var(--ink-2)}
.daychip input:checked+span{background:var(--navy);border-color:var(--navy);color:#fff}.daychip input:focus-visible+span{outline:2px solid var(--focus);outline-offset:2px}
.cal-out{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:0;margin:0;border:1px solid var(--line);border-radius:var(--r);background:var(--surface-2);overflow:hidden}
@media (max-width:600px){.cal-out{grid-template-columns:1fr}.cal-out>div{border-left:0;border-top:1px solid var(--line)}.cal-out>div:first-child{border-top:0}}
.cal-out>div{display:flex;flex-direction:column;gap:4px;padding:12px 16px;border-left:1px solid var(--line)}.cal-out>div:first-child{border-left:0}
.cal-out dt{font-size:var(--t-12);color:var(--mute);text-transform:uppercase;letter-spacing:.04em}.cal-out dd{margin:0;font-size:var(--t-14);font-weight:600;color:var(--ink)}
.cal-out .cal-skip{grid-column:1/-1;border-left:0;border-top:1px solid var(--line)}.cal.has-skipped .cal-skip dd{color:var(--warn)}
/* factura vinculada a la matrícula */
.linked{display:flex;align-items:center;justify-content:space-between;gap:16px;flex-wrap:wrap;padding:12px 16px;margin-bottom:12px;border:1px solid var(--line);border-left:3px solid var(--navy);border-radius:var(--r);background:var(--surface-2)}
.linked>div{display:flex;flex-direction:column;gap:2px;font-size:var(--t-14);min-width:0}.linked span{color:var(--mute);font-size:var(--t-13)}
/* aprobación de descuentos */
.appr{display:flex;flex-direction:column;gap:12px;margin:12px 0;padding:14px 16px;border:1px solid var(--line);border-left:3px solid var(--warn);border-radius:var(--r);background:var(--warn-50)}
.appr[hidden]{display:none}.appr-head{display:flex;flex-direction:column;gap:2px;font-size:var(--t-14)}.appr-head span{color:var(--ink-2);font-size:var(--t-13)}
.appr .form-grid{grid-template-columns:repeat(auto-fit,minmax(190px,1fr))}
.appr.is-missing{border-left-color:var(--bad);background:var(--bad-50)}
.policy{margin:12px 0;border:1px solid var(--line);border-radius:var(--r);background:var(--surface)}
.policy>summary{cursor:pointer;padding:12px 16px;font-size:var(--t-14);font-weight:600;color:var(--navy);min-height:var(--hit);display:flex;align-items:center}
.policy[open]>summary{border-bottom:1px solid var(--line)}.policy>*:not(summary){margin:12px 16px}
/* vista previa de correo */
.mail{max-width:560px;border:1px solid var(--line-strong);border-radius:var(--r);background:#fff;overflow:hidden}
.mail-head{margin:0;padding:14px 18px;background:var(--surface-2);border-bottom:1px solid var(--line);display:flex;flex-direction:column;gap:6px;font-size:var(--t-13)}
.mail-head>div{display:grid;grid-template-columns:56px minmax(0,1fr);gap:8px}.mail-head dt{color:var(--mute)}.mail-head dd{margin:0;color:var(--ink)}
.mail-body{padding:20px 22px;display:flex;flex-direction:column;gap:12px;font-size:var(--t-14);line-height:1.55;color:var(--ink-2)}.mail-body p{margin:0}
.mail-body .btn{align-self:flex-start}.mail-body small{color:var(--mute);font-size:var(--t-13)}
/* vista previa de mensaje */
.msg-prev{display:flex;flex-direction:column;gap:6px;max-width:440px;padding:12px 14px;border:1px solid var(--line);border-left:3px solid var(--navy);border-radius:var(--r);background:var(--surface-2);font-size:var(--t-14)}
.msg-prev small{color:var(--mute);font-size:var(--t-12);text-transform:uppercase;letter-spacing:.04em}.msg-prev p{margin:0;line-height:1.5;color:var(--ink-2)}
.msg-file{align-self:flex-start;font-family:var(--font-mono);font-size:var(--t-13);padding:4px 8px;border:1px solid var(--line-strong);border-radius:var(--r-sm);background:var(--surface)}
/* plan estratégico */
.plan-filters{margin-bottom:12px}.plan-ctx{margin:0 0 16px;font-size:var(--t-14);color:var(--mute)}.plan-ctx b{color:var(--ink);font-weight:600}
.plan-sec{display:flex;flex-direction:column;gap:20px;margin-top:20px}[data-plan-out=todo]>.plan-sec{margin-top:0}
.plan-empty{margin:0;padding:24px 0;text-align:center;color:var(--mute);font-size:var(--t-14)}
.plan-nota{margin:0;font-size:var(--t-13);color:var(--mute)}
.plan-kv{display:flex;flex-wrap:wrap;gap:8px 28px;font-size:var(--t-14);color:var(--mute);margin:12px 0}.plan-kv b{color:var(--ink);font-size:var(--t-16);font-variant-numeric:tabular-nums}
.plan-tools{display:flex;flex-wrap:wrap;gap:16px;align-items:flex-end;margin-bottom:12px}
.plan-dims{display:flex;flex-wrap:wrap;gap:6px 16px;align-items:center;min-height:40px}.chk-inline{display:inline-flex;align-items:center;gap:6px;font-size:var(--t-14)}
.pie-wrap{display:flex;flex-wrap:wrap;gap:20px;align-items:center}.pie{width:132px;height:132px;border-radius:50%;flex:none;-webkit-mask:radial-gradient(circle 38px at center,transparent 97%,#000 100%);mask:radial-gradient(circle 38px at center,transparent 97%,#000 100%)}
.pie-leg{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:6px;font-size:var(--t-14);min-width:0}.pie-leg li{display:flex;align-items:center;gap:8px}.pie-leg i{width:10px;height:10px;border-radius:2px;flex:none}.pie-leg b{font-variant-numeric:tabular-nums}.pie-leg small{color:var(--mute)}
/* whatsapp simulado */
.wa-grid{display:grid;grid-template-columns:minmax(0,1fr) 340px;gap:24px;align-items:start}.wa-controls{display:flex;flex-direction:column;gap:14px;min-width:0}
.wa-phone{border:1px solid var(--line-strong);border-radius:var(--r-lg);overflow:hidden;background:#ECE5DD;display:flex;flex-direction:column;height:430px}
.wa-top{background:#075E54;color:#fff;padding:10px 14px;display:flex;flex-direction:column}.wa-top small{opacity:.8}
.wa-chat{flex:1;overflow-y:auto;padding:12px;display:flex;flex-direction:column;gap:8px}
.wa-msg{max-width:84%;padding:8px 10px;border-radius:8px;font-size:var(--t-14);box-shadow:0 1px 1px rgba(0,0,0,.08)}.wa-msg p{margin:0 0 4px}.wa-msg small{display:block;text-align:right;color:var(--mute);font-size:11px}
.wa-out{align-self:flex-end;background:#DCF8C6}.wa-out.is-read small{color:#1D3F8F}.wa-in{align-self:flex-start;background:#fff}
@media(max-width:900px){.wa-grid{grid-template-columns:1fr}}
.profile .actions .btn.btn-portal{flex:1 1 100%;flex-direction:column;align-items:flex-start;gap:2px;height:auto;padding:10px 14px;text-align:left}.btn-portal small{font-weight:400;color:var(--mute);font-size:var(--t-13)}
.rep-flash{animation:repflash .9s ease}@keyframes repflash{from{background:var(--navy-50)}to{background:transparent}}
/* cambio de matrícula y RIDE */
.ctl.is-invalid,.is-invalid{border-color:var(--bad)!important;box-shadow:0 0 0 2px var(--bad-50)}
.plan-nota.is-warn{color:var(--warn)}.plan-nota.is-bad{color:var(--bad)}.plan-nota.is-ok{color:var(--mute)}
.ride{background:#fff;border:1px solid var(--line-strong);border-radius:var(--r);padding:28px;max-width:860px;display:flex;flex-direction:column;gap:16px;font-size:var(--t-14)}
.ride-head{display:flex;justify-content:space-between;gap:20px;flex-wrap:wrap}.ride-logo{height:44px;width:auto}.ride-head p{margin:8px 0 0;line-height:1.5}
.ride-box{border:1px solid var(--ink);padding:12px 16px;display:flex;flex-direction:column;gap:4px;min-width:240px}.ride-box b{font-size:var(--t-20)}
.ride-auth,.ride-cli{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:12px;border-top:1px solid var(--line);padding-top:12px}.ride-auth small,.ride-cli small,.ride-foot small{display:block;color:var(--mute)}
.ride-auth .mono{word-break:break-all;font-size:12px}
.ride-t,.ride-tot{width:100%;border-collapse:collapse}.ride-t th,.ride-t td{padding:8px;border-bottom:1px solid var(--line);text-align:left}.ride-t th{border-bottom:2px solid var(--ink)}.ride-t .n,.ride-tot .n{text-align:right;font-variant-numeric:tabular-nums}
.ride-foot{display:grid;grid-template-columns:1fr 280px;gap:24px;align-items:start}.ride-foot p{margin:2px 0 10px}.ride-tot td,.ride-tot th{padding:6px 8px;border-bottom:1px solid var(--line);text-align:left}.ride-tot th{border-bottom:0;border-top:2px solid var(--ink)}
.ride-note{margin:0;color:var(--mute);font-size:var(--t-13)}
@media(max-width:700px){.ride-foot{grid-template-columns:1fr}.ride{padding:16px}}
@media print{.ride{border:0;max-width:none;padding:0}}
/* hub */
.hub{max-width:1100px;margin:0 auto;padding:40px 24px}.hub h1{font-family:var(--font-display)}.hub-head p{color:var(--mute);font-size:var(--t-16);line-height:1.6;max-width:820px}
.hub section{margin-top:40px;border-top:1px solid var(--line);padding-top:24px}.hub h2{margin:0 0 4px;font-size:var(--t-20);color:var(--ink)}.hub section p{margin:0 0 16px;color:var(--mute);font-size:var(--t-14);max-width:820px}
.flow{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:0;border:1px solid var(--line);border-radius:var(--r);background:var(--surface);overflow:hidden}
.hub .card{border:0;border-radius:0;border-bottom:1px solid var(--line);border-right:1px solid var(--line);padding:14px 16px;gap:2px;text-decoration:none;color:var(--ink);font-weight:500;min-height:0}
.hub .card .num{font-size:var(--t-12);color:var(--mute);font-weight:400;font-family:var(--font-mono)}.hub .card:hover{background:var(--surface-2)}
.hub-foot{margin-top:60px;color:var(--mute);font-size:var(--t-13)}

/* ===== responsive ===== */
@media (max-width:1280px){.search{width:180px}}
@media (max-width:1180px){.user #rol-user{display:none}.wizard{grid-template-columns:minmax(0,1fr)}.wiz-summary{position:static}.wiz-summary>summary{cursor:pointer}.wiz-summary>summary::after{content:"Ver";color:var(--navy);font-weight:500;font-size:var(--t-14)}.wiz-summary[open]>summary::after{content:"Ocultar"}.prog-top{grid-template-columns:1fr}.next-class{border-left:0;padding-left:0;border-top:1px solid var(--line);padding-top:16px}}
@media (max-width:1024px){
  .topbar .menu-btn{display:inline-flex}
  .sidebar{position:fixed;left:0;top:0;bottom:0;z-index:50;transform:translateX(-105%);transition:transform var(--dur-2) var(--ease);box-shadow:var(--shadow-pop);width:280px}
  body.nav-open .sidebar{transform:none}
  body.nav-open .scrim{display:block;position:fixed;inset:0;background:rgba(22,24,29,.4);z-index:45}
  .search{width:auto;padding:0;border:0;background:none}.search input{display:none}.search svg{width:20px;height:20px}
  .search{width:40px;height:40px;justify-content:center;border-radius:var(--r)}.search:hover{background:var(--surface-2)}
  .topbar{padding:8px 24px}.main{padding:24px 24px 120px}.form-foot{margin:0 -24px -120px}
  .grid-2,.grid-r,.grid[style]{grid-template-columns:1fr!important}
  .cols-3,.cols-4{grid-template-columns:repeat(2,minmax(0,1fr))}
  .summary{grid-template-columns:repeat(2,minmax(0,1fr))}.sum-item{border-top:1px solid var(--line)}.sum-item:nth-child(-n+2){border-top:0}.sum-item:nth-child(odd){border-left:0}
  .course{grid-template-columns:40px 1fr 70px}.course>*:nth-child(n+4):not(.course-grade){display:none}
  .stat-line{grid-template-columns:repeat(2,minmax(0,1fr))}
}
@media (max-width:600px){
  .topbar{padding:8px 12px;gap:4px}.crumbs .back,.crumbs .sep,.crumbs .crumb-parent{display:none}
  .topbar .ctx-sede,.topbar .search,.topbar a.icon-btn{display:none}
  .sidebar-sede{display:flex;margin:0 0 12px}.sidebar-sede .ctx-sede{width:100%}.sidebar-sede select{flex:1}
  .main{padding:16px 16px 140px;gap:24px}.form-foot{margin:0 -16px -140px;padding:12px 16px}
  .form-foot .btn{flex:1 1 100%}.form-foot .btn-primary{order:-1;margin-left:0}
  .page-head-actions{margin-left:0;width:100%}.page-head-actions .btn{flex:1}
  .card{padding:16px}.wiz-step{padding:16px}
  .cols-2,.cols-3,.cols-4{grid-template-columns:1fr}
  .summary{display:flex;flex-direction:column}.sum-item{border-left:0!important;border-top:1px solid var(--line);flex-direction:row;flex-wrap:wrap;align-items:baseline;justify-content:space-between;gap:4px 12px;padding:12px 16px}.sum-item:first-child{border-top:0}
  .sum-value{font-size:var(--t-20)}.sum-sub{flex-basis:100%}
  .filters>.field,.filters>.field:has(input[type=search]){flex:1 1 100%;width:100%!important;max-width:none}
  .filters-actions{margin-left:0;width:100%}
  .tabs{overflow-x:auto;scroll-snap-type:x mandatory;scrollbar-width:none;flex-wrap:nowrap;-webkit-mask:linear-gradient(90deg,#000 85%,transparent)}
  .tabs::-webkit-scrollbar{display:none}.tab{scroll-snap-align:start}
  .tab-more>.btn{display:none}.tab-more .menu-pop{display:contents!important}.tab-more .menu-pop>*{width:auto;min-height:var(--hit)}
  .tbl-wrap{border:0;background:none;overflow:visible}
  .tbl{display:block;min-width:0}.tbl .th{display:none}
  .wf-row{display:flex;flex-direction:column;gap:4px;background:var(--surface);border:1px solid var(--line);border-radius:var(--r);padding:12px 16px;margin-bottom:8px;position:relative}
  .wf-row .td{display:flex;padding:0;min-height:0;border:0;background:none!important;gap:8px;font-size:var(--t-14)}
  .wf-row .td:not(.td-wide):not(:last-child)::before{content:attr(data-label);color:var(--mute);font-size:var(--t-13);min-width:96px;flex:none}
  .wf-row .td.td-wide{order:-1;font-size:var(--t-16);padding-right:40px}
  .wf-row .td.is-num{justify-content:flex-start}.wf-row .td[data-label=""]::before{display:none}.wf-row .td[data-label=""]:has(.chk){order:-2}
  .wf-row .td:last-child{position:absolute;right:8px;top:8px}
  .wf-row .td:last-child:not(:has(.row-go)):not(:has(.kebab)){position:static}
  .wf-empty{background:var(--surface);border:1px solid var(--line);border-radius:var(--r)}
  .icon-btn{width:44px;height:44px}.user{min-height:44px}.quick .q,.pg,.seg button,.pill,.fchip,.fclear{min-height:44px}.ctx-sede{height:44px}.ctx-sede select{height:42px}
  .tabs{flex-wrap:nowrap}
  .stepper{display:none}.stepper.is-open{display:grid;grid-auto-flow:row;gap:8px}.stepper.is-open li::after{display:none}
  .stepper.is-open button{flex-direction:row;justify-content:flex-start}.stepper.is-open .s-n{width:32px;height:32px}
  .wiz-mobile{display:flex}
  .mod{grid-template-columns:1fr auto;gap:4px 12px}.mod>:nth-child(1){grid-row:auto;grid-column:1}.mod>:nth-child(2),.mod>:nth-child(3){grid-column:1/-1;grid-row:auto}.mod>:nth-child(4){grid-column:1;grid-row:auto;text-align:left}.mod>:nth-child(5){grid-column:2;grid-row:1}
  .ledger{grid-template-columns:minmax(0,1fr) auto}.ledger .ld{display:none}
  .review>div{grid-template-columns:1fr auto}.review dd{grid-column:1}
  .route{flex-direction:column;gap:12px}.route li{flex:none!important;display:grid;grid-template-columns:72px 1fr;gap:4px 12px;align-items:center}.route .r-bar{grid-column:1/-1;order:3}
  .stat-line{grid-template-columns:repeat(2,minmax(0,1fr))}
  .stages{grid-template-columns:1fr}.stage{border-left:0;border-top:1px solid var(--line);flex-direction:row;flex-wrap:wrap;align-items:baseline;gap:4px 12px}.stage .st-count{font-size:var(--t-20);margin-left:auto}.stage .st-rate{flex-basis:100%}
  .tasks li{grid-template-columns:1fr auto;padding:12px 16px}.tasks li>:nth-child(3){grid-column:1/-1}
  .insight{grid-template-columns:1fr}
  .portal-top{padding:10px 16px}.portal-main{padding:16px 16px calc(96px + env(safe-area-inset-bottom,0px))}.portal-user>span{display:none}
  .portal-title small{white-space:normal}
  .hbar{grid-template-columns:100px 1fr 48px}
  .proc-h{flex-direction:column}.proc-h li{grid-template-columns:28px 1fr;padding:0 0 16px}.proc-h li:not(:last-child)::after{display:none}
  .perf{flex-direction:column;align-items:flex-start}
  .ai-fab,.ai-panel{display:none!important}
  .notif-pop{position:fixed;left:8px;right:8px;top:60px;width:auto}
  .user-pop{position:fixed;right:8px;top:60px}
  .hub{padding:24px 16px}
  .pager .pages{margin-left:0}
  .chat{height:calc(100vh - 200px)}
  .msg{max-width:90%}
}
/* ===== Rediseño 16 nov · referencia "Nueva matrícula" del cliente: tarjetas suaves, h1 sans, asistente en línea ===== */
:root{--r:8px;--r-lg:14px;--ink-head:#0F1E45;--shadow-card:0 1px 2px rgba(16,24,40,.04),0 6px 20px rgba(16,24,40,.05);--field-line:#C9CFD8}
.page-crumb{display:flex;gap:8px;align-items:center;flex-wrap:wrap;font-size:var(--t-14);color:var(--ink-2);margin-bottom:6px}
.page-crumb a{color:var(--navy);font-weight:600;text-decoration:none}.page-crumb a:hover{text-decoration:underline}.page-crumb>span[aria-hidden]{color:var(--mute)}
.topbar .crumbs .crumb-parent,.topbar .crumbs .sep,.topbar .crumbs .here{display:none}
.page-head{align-items:center}
.page-head h1{font-family:var(--font-ui);font-weight:700;font-size:var(--t-24);letter-spacing:-.015em;color:var(--ink-head)}
.page-head p{font-size:var(--t-14);color:var(--ink-2);margin-top:4px}
.card{border-radius:12px;box-shadow:var(--shadow-card);border-color:#E6E8EC;padding:24px}
.card-head h2{font-size:var(--t-16);font-weight:700;color:var(--ink-head)}
.section-title{font-size:var(--t-16);font-weight:700;color:var(--ink-head)}
.btn{font-weight:600}.btn:not(.btn-primary):not(.btn-ghost):not(.btn-danger){border-color:#AEB5C1}
.field label{font-weight:600;font-size:var(--t-13)}
.field input:not([type=checkbox]):not([type=radio]),.field select,.field textarea{border-radius:var(--r);border-color:var(--field-line)}
.seg button[aria-checked=true]{background:var(--navy);color:#fff}
.btn .arr{width:18px;height:18px;stroke:currentColor;fill:none;stroke-width:2;stroke-linecap:round;stroke-linejoin:round}
/* asistente */
.wizard{grid-template-columns:minmax(0,1fr) 340px;gap:24px}
.wizard:not(.has-sum){grid-template-columns:minmax(0,1fr)}
@media (max-width:1360px){.wizard.has-sum{grid-template-columns:minmax(0,1fr) 300px;gap:20px}}
.wiz-head{grid-column:1/-1}
.stepper{display:flex;align-items:center}
.stepper li{flex:0 0 auto;display:flex;align-items:center}
.stepper li:not(:last-child){flex:1 1 auto}
.stepper li:not(:last-child)::after{position:static;flex:1 1 auto;height:1px;min-width:12px;margin:0 8px;background:#C9CFD8}
.stepper li.is-done:not(:last-child)::after{background:var(--navy)}
.stepper button{flex-direction:row;gap:8px;width:auto;min-height:40px;padding:4px 12px 4px 4px;border-radius:999px;color:var(--ink-2)}
.stepper .s-n{width:32px;height:32px;border:1.5px solid #AEB5C1;color:var(--ink-2);font-size:var(--t-13)}
.stepper .s-t{font-size:var(--t-14);font-weight:500;white-space:nowrap;text-align:left}
.stepper li[aria-current=step] button{background:var(--navy-50)}
.stepper li[aria-current=step] .s-t{color:var(--navy);font-weight:600}
.wiz-progress{display:none}
.wiz-step{border-radius:12px;box-shadow:var(--shadow-card);border-color:#E6E8EC;padding:24px;gap:18px}
.wiz-step>h3{font-size:var(--t-20);font-weight:700;color:var(--ink-head);letter-spacing:-.01em}
.wiz-step>h3 small{font-size:var(--t-14);color:var(--ink-2);margin-top:4px}
.wiz-step .section-title{margin-top:4px}
.wiz-saved{display:inline-flex;align-items:center;gap:8px;margin:0;padding:6px 12px;border-radius:8px;background:var(--ok-50);color:var(--ok);font-weight:500;font-size:var(--t-13);white-space:nowrap}
.wiz-saved .nav-ico{display:inline-flex;width:18px;height:18px;border-radius:50%;background:var(--ok);align-items:center;justify-content:center}
.wiz-saved svg{width:12px;height:12px;stroke:#fff;fill:none;stroke-width:3.5}
.wiz-summary{border-radius:12px;box-shadow:var(--shadow-card);border-color:#E6E8EC}
.wiz-summary>summary{padding:20px 20px 8px;font-size:var(--t-16);white-space:nowrap;font-weight:700;color:var(--ink-head);align-items:center}
.sum-tag{font-size:var(--t-12);font-weight:600;color:var(--navy);background:var(--navy-50);padding:4px 10px;border-radius:6px}
.wiz-sum-body{padding:6px 20px 20px;gap:10px;font-size:var(--t-14)}
.wiz-sum-body dt{color:var(--ink-2)}.wiz-sum-body dd{font-weight:600;color:var(--ink)}
.wiz-sum-body dl.neg dd{color:var(--ok)}
.wiz-sum-body dl.tot{background:var(--navy-50);margin:2px -8px;padding:10px 12px;border-radius:10px;align-items:center}
.wiz-sum-body dl.tot dt{color:var(--ink-head);font-weight:700;font-size:var(--t-16)}
.wiz-sum-body dl.tot dd{font-size:var(--t-24);font-weight:700;color:var(--navy)}
.sum-who{display:flex;gap:12px;align-items:center;padding-bottom:14px;border-bottom:1px solid var(--line)}
.sum-who .avatar.lg{width:44px;height:44px;font-size:var(--t-14)}
.sum-who b{display:block;font-size:var(--t-16);color:var(--ink-head)}.sum-who small{font-size:var(--t-13);color:var(--mute)}
.sum-chips{display:grid;grid-template-columns:1fr 1fr;padding-bottom:12px;border-bottom:1px solid var(--line)}
.sum-chips>div+div{border-left:1px solid var(--line);padding-left:16px}.sum-chips>div:first-child{padding-right:12px}
.sum-chips h4{margin:0 0 8px;font-size:var(--t-13);font-weight:600}
.sum-chips p{margin:0;display:flex;flex-wrap:wrap;gap:6px}
.sum-chips .chip{flex:none;min-width:0;padding:3px 9px;border:0;border-radius:999px;background:var(--surface-2)!important;color:var(--ink-2);font-size:var(--t-12);font-weight:600}
.sum-chips .chip.is-on{background:var(--navy-50)!important;color:var(--navy)}
.sum-chips small{display:block;margin-top:8px;color:var(--mute);font-size:var(--t-12)}
/* selector de estudiante y avisos */
.pick-seg{display:inline-flex;align-self:flex-start;max-width:100%;border:1px solid var(--field-line);border-radius:var(--r);overflow:hidden}
.pick-seg>*{min-height:40px;padding:0 20px;display:inline-flex;align-items:center;justify-content:center;font:inherit;font-weight:600;font-size:var(--t-14);border:0;background:var(--surface);color:var(--ink);text-decoration:none;cursor:pointer}
.pick-seg .is-on{background:var(--navy);color:#fff}.pick-seg a:hover{background:var(--surface-2);color:var(--ink)}
.pick-search{display:flex;align-items:center;gap:10px;border:1px solid var(--field-line);border-radius:var(--r);padding:0 12px;background:var(--surface)}
.pick-search svg{width:18px;height:18px;stroke:var(--ink-2);fill:none;stroke-width:2;flex:none}
.pick-search input{border:0;outline:0;flex:1;min-width:0;font:inherit;font-size:var(--t-14);min-height:42px;background:transparent}
.pick-search:focus-within{box-shadow:var(--focus)}
.pick-card{display:flex;align-items:center;gap:10px 14px;padding:10px 16px;background:var(--navy-50);border-radius:8px;flex-wrap:wrap}
.pick-card .avatar.lg{width:40px;height:40px;font-size:var(--t-14);background:#D5E1F7}
.pick-who{padding-right:16px;border-right:1px solid #C9D3E6}.pick-who b{display:block;font-size:var(--t-14)}.pick-who small{color:var(--mute);font-size:var(--t-13)}
.pick-ok{display:inline-flex;align-items:center;gap:8px;color:var(--ok);font-weight:500;font-size:var(--t-13)}
.pick-ok svg{width:22px;height:22px;padding:5px;border-radius:50%;background:#D7EEDF;stroke:var(--ok);fill:none;stroke-width:3}
.pick-change{margin-left:auto;background:none;border:0;color:var(--navy);font:inherit;font-weight:600;cursor:pointer;min-height:40px;padding:0 4px}
.info-line{display:flex;align-items:center;gap:10px;margin:0;padding:10px 14px;border-radius:8px;font-size:var(--t-13);background:var(--navy-50);color:var(--ink-2)}
.info-line svg{width:18px;height:18px;flex:none;stroke:var(--navy);fill:none;stroke-width:1.8;stroke-linecap:round}
.more-fields{border-top:1px solid var(--line);padding-top:6px}.more-fields>summary{cursor:pointer;color:var(--navy);font-weight:600;min-height:44px;display:flex;align-items:center}
.more-fields[open]>summary{margin-bottom:12px}
/* pie de formulario */
.form-foot{padding:12px 32px;gap:8px}
.main:has(.form-foot){min-height:calc(100vh - 60px)}.main>.form-foot{margin-top:auto}
.form-foot .btn{min-height:var(--hit);font-size:var(--t-14)}
.form-foot .btn-ghost{order:-1}
.form-foot .wiz-prev{order:9;margin-left:auto}.form-foot .wiz-prev:not([hidden])~.btn-primary{margin-left:0}
.form-foot .btn-primary{padding:0 20px}
/* listados y bloques comunes con el mismo acabado de Nueva matrícula */
.main{gap:24px}
.list-panel{background:var(--surface);border:1px solid #E6E8EC;border-radius:12px;box-shadow:var(--shadow-card);display:flex;flex-direction:column;min-width:0}
.wf-filters{background:var(--surface);border:1px solid #E6E8EC;border-radius:12px;box-shadow:var(--shadow-card);padding:16px 20px;gap:10px 12px}
.list-panel>.wf-filters{border:0;border-bottom:1px solid var(--line);border-radius:12px 12px 0 0;box-shadow:none}
.wf-filters .field label{font-size:var(--t-12);font-weight:600;color:var(--ink-2)}
.list-panel>.tbl-wrap{border:0;border-radius:0 0 12px 12px;box-shadow:none;background:transparent}
.list-panel>.wf-pager{padding:10px 20px;border-top:1px solid var(--line);margin:0}
.list-panel .wf-filters .field label,.list-panel .wf-filters>label{font-size:var(--t-12);font-weight:600;color:var(--ink-2)}
.tbl-wrap{border-radius:12px;border-color:#E6E8EC;box-shadow:var(--shadow-card)}
.wf-table .th{font-size:11px;letter-spacing:.04em;color:var(--mute);background:#FAFAF9}
.summary{border-radius:12px;border-color:#E6E8EC;box-shadow:var(--shadow-card)}
.sum-item{padding:14px 18px}
.sum-item b,.sum-item strong{color:var(--ink-head)}
.hero{gap:14px}
.tabs{margin-bottom:-4px}
[data-sim]{display:flex;flex-direction:column;gap:24px}.sim-up{color:var(--warn);font-weight:600}.sim-down{color:var(--ok);font-weight:600}.sim-params{align-items:flex-start}.sim-params .field-hint{font-size:var(--t-12);color:var(--mute)}
.tabs .tab-more>.tab.btn{background:none;border:0;border-bottom:2px solid transparent;border-radius:0;box-shadow:none;min-height:var(--hit);padding:0 12px;font-weight:500;color:var(--ink-2);margin-bottom:-1px}.tabs .tab-more>.tab.btn:hover{background:none;color:var(--ink)}.tabs .tab-more>.tab.btn[aria-expanded=true]{color:var(--ink);background:none}.tabs .tab-more>.tab.btn.on{color:var(--navy);border-bottom-color:var(--navy);font-weight:600}.tabs .tab-more>.tab.btn .chev{margin-left:2px}
.grid-3{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:24px;align-items:start}@media (max-width:1180px){.grid-3{grid-template-columns:minmax(0,1fr)}}
.card .tbl-wrap,.list-panel .tbl-wrap{box-shadow:none}
.wf-table .btn.kebab{min-height:36px;width:36px;padding:0;border-color:transparent;background:transparent;color:var(--ink-2);font-size:18px}.wf-table .btn.kebab:hover,.wf-table .btn.kebab[aria-expanded=true]{background:var(--surface-2);border-color:var(--line)}
@media (max-width:1360px){.stepper li:not([aria-current]) .s-t{display:none}.stepper button{padding-right:4px}.stepper li[aria-current=step] button{padding-right:18px}}
@media (max-width:1180px){.wizard{grid-template-columns:minmax(0,1fr)}.wiz-summary>summary{padding:16px 20px}.wiz-sum-body{padding:4px 20px 20px}}
@media (max-width:600px){.stepper{display:none}.stepper.is-open{display:flex;flex-direction:column;align-items:stretch;gap:6px}.stepper.is-open li::after{display:none}.stepper.is-open .s-t{display:inline!important}.page-head h1{font-size:var(--t-20)}.wiz-step{padding:16px}.wiz-step>h3{font-size:var(--t-16)}.card{padding:16px}
  .pick-seg{display:flex}.pick-seg>*{flex:1;padding:0 8px;font-size:var(--t-14);white-space:nowrap}.pick-who{border-right:0;padding-right:0}.pick-card{padding:14px}
  .sum-chips{grid-template-columns:1fr;gap:14px}.sum-chips>div+div{border-left:0;padding-left:0}
  .form-foot .btn-ghost{order:20}.form-foot .btn{white-space:normal;text-align:center;line-height:1.25;padding-top:8px;padding-bottom:8px}.wiz-saved{font-size:var(--t-13)}}
'''
open(os.path.join(ROOT,"style.css"),"w").write(css)
open(os.path.join(ROOT,".nojekyll"),"w").write("")
open(os.path.join(ROOT,"README.md"),"w").write("# Wireframes Plataforma Cambridge\n\nWireframes estáticos de alto nivel (HTML/CSS, sin build) publicados con GitHub Pages.\n\n- `index.html`: mapa de pantallas por flujo\n- Una página por pantalla (`Main.html` = login)\n\nPublicación: GitHub Pages desde `main` / root (Settings → Pages → Deploy from a branch) o con el workflow `.github/workflows/pages.yml` (Source: GitHub Actions). URL: https://crpozo.github.io/cambridge-wireframes/\n")

if __name__=="__main__" and os.environ.get("PARTES_LOG"):
    for t,g in _PARTS_LOG: print("PARTES",t,"→"," | ".join(g))
