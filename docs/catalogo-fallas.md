# Catálogo inicial de fallas: cerámicas y puertas

**Estado:** propuesta inicial, pendiente de validación con negocio.
**Alcance:** etapa `postventa`. Solo se clasifican cerámicas y puertas.
**Uso:** el agente asigna a cada foto un código de este catálogo. El riesgo de escalamiento inicial es una sugerencia que el administrador puede confirmar.

**Criterio del riesgo de escalamiento:**
- **Alto:** puede dañar otro departamento o la estructura, por ejemplo por filtraciones.
- **Medio:** puede agravarse o afectar la seguridad de quien la usa.
- **Bajo:** causa molestia, sin daño progresivo visible.

## Cerámicas

| Código | Falla | Señal visible en la foto | Riesgo de escalamiento inicial |
|---|---|---|---|
| CER-01 | Pieza despegada o hueca | Pieza levantada, junta abierta o sonido hueco al golpear | Medio |
| CER-02 | Pieza quebrada o astillada | Fractura o borde saltado | Bajo |
| CER-03 | Pieza con grieta | Línea fina que recorre la pieza | Medio |
| CER-04 | Junta de lechada agrietada o desprendida | Fisura o falta de material en la junta | Bajo |
| CER-05 | Humedad o mancha en cerámica o junta | Manchas oscuras, eflorescencia o moho | Alto |
| CER-06 | Desnivel entre piezas | Resalto visible entre piezas contiguas | Bajo |
| CER-07 | Defecto de fabricación | Esmalte dañado, o color o tamaño distinto dentro del mismo lote | Bajo |
| CER-08 | Juntas irregulares | Ancho de junta desigual o piezas desalineadas | Bajo |

## Puertas

| Código | Falla | Señal visible en la foto | Riesgo de escalamiento inicial |
|---|---|---|---|
| PUE-01 | Puerta que roza o no cierra | Roce contra el marco o hoja que no encaja | Bajo |
| PUE-02 | Bisagra suelta o dañada | Tornillos salidos o bisagra torcida | Bajo |
| PUE-03 | Cerradura o picaporte defectuoso | Cerradura que no traba o picaporte flojo | Medio |
| PUE-04 | Hoja alabeada o hinchada | Hoja deformada, chapa despegada o hinchazón | Alto |
| PUE-05 | Marco fisurado o despegado del muro | Grieta o separación entre marco y muro | Medio |
| PUE-06 | Rendija excesiva bajo la puerta | Separación visible entre hoja y piso | Bajo |
| PUE-07 | Vidrio o panel agrietado | Fisura o rotura en vidrio o panel | Medio |
| PUE-08 | Pintura o barniz descascarado | Capa desprendida, sin humedad visible | Bajo |

## Pendiente

- Validar la lista y los riesgos con negocio antes de usarla en el agente.
- Definir cómo se registra una falla que no esté en el catálogo.
