# Journey del mecánico: inspección con voz

Estado: propuesta del 9 de noviembre de 2026. Es el segundo usuario del producto; el primero es el dueño del auto (`journey-dueno.md`).

## Quién es y qué quiere

La persona que inspecciona el auto para Kavak, en sede o a domicilio. Sabe de autos. Tiene las manos ocupadas y varios autos en fila. Quiere dictar un dictamen correcto rápido, y que no dependa de quién lo haga ni de qué día.

## Qué pasa hoy

Revisa el auto y captura los daños a mano. Dos inspectores pueden dar dictámenes distintos del mismo auto. Ese es el problema de origen del proyecto.

## Mapa del journey

Persona: Raúl, inspector, revisa unos diez autos al día.

Objetivo del mapa: que corregir al sistema le tome menos que dictar desde cero.

| Etapa | Recibe el auto | Fotografía | Oye el dictamen | Corrige | Cierra |
| --- | --- | --- | --- | --- | --- |
| Qué hace | Abre el caso; si el dueño escaneó antes, ya trae fotos y un estimado | Toma las fotos que faltan | Escucha pieza, daño y costo sin soltar el auto | Dice lo que sobra, lo que falta o lo que está mal | Confirma el dictamen final |
| Dónde | Teléfono o tableta | Cámara | Voz | Voz | Pantalla |
| Qué siente | Prisa | Rutina | Desconfianza si el sistema inventa daños | Control: él tiene la última palabra | Tranquilidad si quedó registro de lo que cambió |
| Dónde se rompe hoy | Empieza de cero en cada auto | Sin guía de qué tomar | No existe este paso | Captura a mano | El criterio se queda en su cabeza |
| Qué medir | Casos que llegan con escaneo previo | Fotos por auto | Daños omitidos por el sistema (recall por clase) | Correcciones por auto y tiempo en corregir | Diferencia entre dos inspectores sobre el mismo auto |
| Qué gana Kavak | Contexto antes de empezar | Evidencia | Un primer dictamen igual para todos | Etiquetas reales sin costo extra | Dictámenes consistentes |

Las métricas están nombradas, no medidas.

Prioridad: "Corrige". Si corregir cuesta más que dictar, no lo usa. Para él pesa más un daño omitido que uno inventado: el inventado lo quita en un segundo, el omitido puede que nadie lo vea.

## Cómo se conecta con el dueño

1. El dueño escanea y recibe un rango.
2. El mecánico inspecciona y deja el dictamen final.
3. La diferencia entre los dos es el caso con el que aprende la siguiente versión del inspector.

Las correcciones que cuentan para aprender son las del mecánico. Las del dueño no mueven el precio.

## Qué existe y qué falta

| Paso | Estado |
| --- | --- |
| Dictamen por foto | Existe: `inspector/run.py` |
| Lectura en voz con nombres de taller | Existe: `demo/voz.py` |
| Corrección por voz (quita, agrega o falta, cambia) | Existe: `demo/voz.py --escucha` |
| Registro de cada corrección | Existe: `demo/correcciones.jsonl` |
| Correcciones como casos dev del auditor | Falta |
| Órdenes en lenguaje libre de taller | Falta: hoy es una gramática fija |
| Probado con micrófono y ruido de taller | Falta |
