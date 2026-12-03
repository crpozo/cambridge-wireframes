# Sesión con Contabilidad · 24 nov 2026 · Dora factura

Resumen sin datos personales de la revisión del proceso contable y de lo que cambió en el prototipo. La grabación y la transcripción no se suben al repo.

## Idea central
Antes facturaba TeamDesk y solo "subía" la factura a Dora. Ahora **Dora factura**: la plataforma vende, matricula y cobra; le envía a Dora cada venta y Dora emite la factura o la nota de crédito, la autoriza en el SRI y registra el asiento. La plataforma recibe de vuelta el número, la clave de acceso, el RIDE/XML y las retenciones. Dora sigue siendo el sistema contable oficial.

## Dolores que contó Contabilidad
| Dolor | Dónde se resuelve |
|---|---|
| Toda factura llega a una sola cuenta (prestación de servicios); no se sabe qué módulo o libro se vendió | `Dora.html` → Catálogo (cada ítem anclado a su servicio y cuenta de Dora) y `DetalleFactura.html` → Asiento contable en Dora |
| Formas de pago mal ingresadas (tarjeta o transferencia como efectivo) y corrección manual | Datos obligatorios por forma de pago en `RegistrarPago.html` y matrícula (`pago_linea`); mapa a cuentas en `Dora.html` → Formas de pago |
| Facturas y notas de crédito que quedan sin autorizar en el SRI y hay que autorizar a mano | `EnviosSRI.html` (Facturación en Dora y SRI): Dora autoriza; retenidas y reintentos a la vista |
| Tres instancias, una por sede | Una sola Dora con un establecimiento por sede: `Dora.html` → Sedes |
| Tarjetas: el banco deposita por lote y no hay reporte factura ↔ lote | Tipo de tarjeta, lote y referencia al cobrar; `Facturas.html` → Cobros → Liquidación de tarjetas (carga y cruce) |
| Retenciones de clientes que se reenvían por correo a Secretaría | `Dora.html` → Retenciones (Dora las baja del SRI; la plataforma solo las lee) y forma de pago "Retención del cliente" |
| Notas de crédito con cualquier motivo; dos notas por un cambio de módulo | Causales limitadas a anulación, devolución y cambio de módulo (`NotaCredito.html`); en el cambio de módulo solo se ajusta la diferencia |
| El libro devuelto no vuelve al stock contable | La devolución devuelve el libro al stock de la sede |
| Cierre de caja en papel | `CierreCaja.html` (ya estaba): Contabilidad revisa y da el acuse |
| Pago a profesores: revisar uno por uno, sin histórico | `PaymentSheet.html`: columna Pago y "Marcar como pagado" (Contabilidad), histórico por mes y año |
| Traducciones: verificar que estén facturadas y cobradas antes de pagar al traductor | Pregunta nueva en `ConstructorReportes.html` |

## Acuerdos
- Dora se mantiene para retenciones, liquidaciones de compra, proveedores, egresos y nómina.
- Causales de nota de crédito: anulación, devolución y cambio de módulo.
- Corte de inventario al 31 de diciembre y carga desde el 1 de enero.
- Campo para cargar la liquidación de tarjetas y cruce con las ventas por número de lote.
- Arranque previsto: febrero de 2027, tras validar el prototipo.

## Pendientes
| Pendiente | Responsable |
|---|---|
| Validar la API de Dora (formas de pago, retenciones, cierres de caja; emisión de facturas y notas de crédito) | Orkesta |
| ~~Lista de formas de pago y campos de cada una~~ | Contabilidad · **recibida el 3 dic y aplicada** |
| Carga masiva de servicios y productos en Dora con su proveedor | Contabilidad |
| ~~Lista de métricas financieras~~ | Contabilidad · **recibida el 3 dic y aplicada** (cinco índices) |
| Inventario al 31 de diciembre | Contabilidad |
| Próxima sesión: nómina y parte administrativa (datos de colaboradores y alertas; sin automatizar pagos) | — |

## Supuestos del prototipo (por confirmar)
- La API de Dora permite crear facturas y notas de crédito y leer su autorización; no se pudo revisar la documentación de Dora desde el entorno de trabajo. Mientras no se valide, todo lo de Dora lleva la marca "Por validar".
- Los códigos de servicio, cuentas contables, establecimientos y centros de costo que se ven son ejemplos; el plan de cuentas lo define Contabilidad.
- Se conserva la ventana de corrección de 2 horas antes de enviar la venta a Dora.
- Asistencia de profesores: se modeló con **geolocalización de la sede** (`MarcarClase.html`, propuesta fuera del alcance del contrato): el profesor inicia y termina la clase presencial desde el celular solo si está dentro del radio de la sede (50 m por defecto, configurable), con ventana de 10 minutos; las virtuales las registra Moodle; lo que queda fuera del radio lo valida Coordinación en `Sesiones.html`. La ubicación se pide solo al marcar (sin seguimiento) y requiere el consentimiento del profesor. La opción de tablet no se modeló.
- Reportes financieros leídos de Dora: modelados con los cinco índices del documento del 3 dic, con cifras ficticias y la marca "Ejemplo · depende de la API de Dora".

## Documento de Contabilidad · 3 dic 2026 · "Indicadores y lista de pagos"

### Campos por forma de pago (aplicados en `pago_linea()` y en `Dora.html` → Formas de pago)
| Forma de pago | Campos |
|---|---|
| Efectivo, depósito y transferencia | valor, fecha de transferencia, número de documento, persona que realiza el depósito, cuenta donde se realiza el depósito o la transferencia |
| Tarjeta en físico cobrada con el datáfono | valor, nombre de tarjeta (Diners, Visa, American Express…), últimos 4 dígitos, fecha de pago, lote, referencia |
| Pago en línea (Bendo, Nuvei) | valor, tipo (Bendo o Nuvei), nombre del pagador, fecha de pago, nombre de tarjeta, últimos 4 dígitos, autorización, recibo |

Decisiones al aplicarlo: el campo "Monto" pasa a llamarse "Valor"; de la tarjeta solo se guardan los últimos 4 dígitos; en efectivo se pide quién entrega y el recibo de caja (no hay número de documento ni cuenta); se conserva "Datafast" como tercer tipo de pago en línea porque los links de pago del prototipo son de Datafast (confirmar si se retira); el número de autorización del voucher queda opcional en tarjeta física.

### Índices financieros (`indices_fin()`, `_IND`, `_CCM`: `Dora.html` → Índices financieros y tarjeta en `DashboardEjecutivo.html`)
| Indicador | Fórmula | Resultado ideal |
|---|---|---|
| Liquidez corriente | Activo corriente ÷ Pasivo corriente | Mayor a 1,0 (ideal 1,5 a 2,0) |
| Capital de trabajo | Activo corriente − Pasivo corriente | Positivo |
| Margen bruto por centro de costo | (Ingresos CC − Costos directos CC) ÷ Ingresos CC × 100 | Lo más alto posible según el sector |
| OPEX | Gastos administrativos + de ventas + generales; ratio = OPEX ÷ Ventas × 100 | Controlado y estable frente a las ventas |
| ROA | Utilidad neta ÷ Activo total × 100 | Mayor a 5 % |

Las cifras del prototipo son ficticias y cuadran entre sí (ingresos por centro de costo = ventas del OPEX). En producción salen de los saldos de Dora, sujeto a su API.
