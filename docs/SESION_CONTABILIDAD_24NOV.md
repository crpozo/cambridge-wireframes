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
| Lista de formas de pago y campos de cada una | Contabilidad |
| Carga masiva de servicios y productos en Dora con su proveedor | Contabilidad |
| Lista de métricas y estados financieros (pérdidas y ganancias por centro de costo, índices) | Contabilidad |
| Inventario al 31 de diciembre | Contabilidad |
| Próxima sesión: nómina y parte administrativa (datos de colaboradores y alertas; sin automatizar pagos) | — |

## Supuestos del prototipo (por confirmar)
- La API de Dora permite crear facturas y notas de crédito y leer su autorización; no se pudo revisar la documentación de Dora desde el entorno de trabajo. Mientras no se valide, todo lo de Dora lleva la marca "Por validar".
- Los códigos de servicio, cuentas contables, establecimientos y centros de costo que se ven son ejemplos; el plan de cuentas lo define Contabilidad.
- Se conserva la ventana de corrección de 2 horas antes de enviar la venta a Dora.
- Asistencia de profesores: se modeló con **geolocalización de la sede** (`MarcarClase.html`, propuesta fuera del alcance del contrato): el profesor inicia y termina la clase presencial desde el celular solo si está dentro del radio de la sede (50 m por defecto, configurable), con ventana de 10 minutos; las virtuales las registra Moodle; lo que queda fuera del radio lo valida Coordinación en `Sesiones.html`. La ubicación se pide solo al marcar (sin seguimiento) y requiere el consentimiento del profesor. La opción de tablet no se modeló.
- Reportes financieros leídos de Dora (pérdidas y ganancias por centro de costo, índices): no se modelaron; quedan por definir cuando Contabilidad envíe su lista.
