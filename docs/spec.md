# Spec: Escaneo de auto para KAVAKPRÉSTAMO

Estado: propuesta, 9 nov 2026.

## Producto objetivo

KAVAKPRÉSTAMO (kavak.com/mx/obten-un-credito): préstamo con tu propio auto como garantía, sin venderlo. Según la página: "hasta el 65% del valor de tu auto", hasta $600,000, tasa desde 21.99%, plazo hasta 60 meses. Requisitos del auto: modelo 2012 o posterior, menos de 160,000 km, libre de adeudos. El flujo hoy es: datos del auto, pre-oferta, solicitud. La página no dice cómo se ajusta el % por estado mecánico.

Ahí entramos: hoy el tope es 65% parejo. Nosotros proponemos que el % salga del riesgo mecánico de *ese* auto, que es la garantía.

## Problema

Kavak vende autos usados que fallan a las pocas semanas de la compra. Internamente les dicen "autos cangrejo": se venden, se devuelven y vuelven a salir a la venta. Las quejas públicas (Profeco, Reclame Aqui, reclamos.cl, X) repiten lo mismo: luz de aceite, suspensión, frenos, motor que se apaga, transmisión. Después vienen reparaciones de 30 a 60 días mientras el cliente sigue pagando el crédito. Entre 60 y 65% de las ventas de Kavak van financiadas, así que una falla temprana también le pega a la cartera.

Una inspección genérica revisa lo mismo en todos los autos. Pero cada modelo y año falla en sitios distintos: una CVT de cierta generación, el airbag de otra. Para un préstamo con garantía esto importa doble: si el auto falla, el cliente gasta en taller en vez de pagar la mensualidad, y la garantía vale menos si hay que recuperarla. Si Kavak supiera qué tan probable es que ese auto falle y en qué, prestaría distinto sobre él.

## Qué construimos

El cliente escanea su auto en el paso de pre-oferta y el sistema regresa qué porcentaje de su valor se le puede prestar (loan-to-value, LTV), con 65% como tope.

1. **Escaneo**: fotos con el celular (frente, placa o VIN, tablero con odómetro, motor). Un modelo de visión saca marca, modelo, año, km y daños visibles. Si el auto es anterior a 2012 o pasa de 160,000 km, se rechaza ahí mismo.
2. **Riesgo**: un agente predice los 5 componentes con más probabilidad de fallar y arma un checklist de inspección dirigida.
3. **Préstamo**: una política fija convierte ese riesgo en LTV. Monto = LTV x valor del auto, con tope de $600,000. Ejemplo: "te prestamos hasta 58% del valor, $87,000". El valor del auto lo da el avalúo de Kavak; no lo calculamos.

El sistema aprende de sus propias corridas y, con lo aprendido, genera un sistema nuevo. Lo que mejora es el paso 2; el paso 3 es una fórmula fija para que nadie la pueda acomodar.

Cómo se ve cada entregable del brief:

1. **Sistema funcionando**: escaneo de un auto real en vivo, agente v1 que regresa top 5 componentes en riesgo, checklist y LTV.
2. **Evidencia de aprendizaje**: tras cada ronda sobre tareas dev, un reflector compara predicción contra realidad y escribe lecciones en un playbook. Mostramos la curva de recall en test por ronda, con varias corridas, contra v1 sin memoria.
3. **Sistema nuevo**: un builder lee el playbook y la tabla de errores y genera v2: un scorer determinista más un generador de checklist por modelo, sin LLM en el camino caliente. Lo comparamos con v1 en las mismas tareas test y con el mismo presupuesto.

## Datos

- **Verdad de referencia**: quejas de NHTSA por vehículo (`api.nhtsa.gov/complaints/complaintsByVehicle`). Son públicas, traen el componente que falló y cubren muchos modelos que se venden en México (Versa, Sentra, Jetta, Aveo, Mazda 3, CR-V, etc.). Por auto calculamos la distribución de quejas por componente.
- **Taxonomía cerrada**: los componentes top-level de NHTSA (ENGINE, POWER TRAIN, BRAKES, SUSPENSION, ELECTRICAL SYSTEM, AIR BAGS, STEERING, ...). El agente solo elige de esa lista.
- **Contexto de negocio**: las quejas de clientes de Kavak (Gemini, Grok, El CEO, Profeco) sirven para el pitch y para priorizar componentes. No entran al eval.

Por qué no datos de Kavak: no los tenemos hoy. Por qué no escaneo físico: ver `docs/adr/0001-datos-publicos-no-sensores.md`.

## Tarea y métrica

- Tarea: `(marca, modelo, año, km)` y el agente regresa 5 componentes ordenados.
- Métrica principal: **recall@5 ponderado**, la suma de la fracción de quejas que caen en los 5 componentes predichos. Va de 0 a 1.
- Secundarias: costo en tokens/USD por tarea y duración.
- Derivada: **error de LTV**, diferencia absoluta entre el LTV que sale de la predicción y el LTV que sale de la distribución real de quejas, con la misma política.
- `success` en el log es `recall@5 >= 0.6` (umbral fijo, decidido antes de correr).

### Política de LTV

`riesgo = suma(prob_componente * severidad_componente)` sobre el top 5, con severidad de una tabla fija (ENGINE y POWER TRAIN altas, AIR BAGS y BRAKES medias, ELECTRICAL SYSTEM baja, etc.). `LTV = clamp(LTV_BASE - K * riesgo, LTV_MIN, LTV_MAX)`. Tabla y constantes viven en `eval/config.py`. `LTV_MAX = 65%` sale de la página de Kavak. `LTV_MIN` y `K` son placeholder (por ejemplo 35% y 40 puntos) hasta hablar con el equipo de Kavak.

El escaneo no entra al eval: las tareas eval ya traen marca, modelo, año y km. Lo que se mide es el razonamiento de riesgo, que es lo que aprende.

## Reglas de evaluación

- Split dev/test por hash de `(marca, modelo, año)`, fijado en un archivo versionado antes de la primera corrida. El reflector y el builder solo ven dev.
- Mismo modelo de lenguaje y mismo tope de tokens por tarea para v1, v1+playbook y v2. El playbook tiene tope de tamaño (2k tokens) para que la memoria no compre ventaja con contexto ilimitado.
- Al menos 3 corridas por versión con semillas distintas. Reportamos media y rango, no la mejor.
- El evaluador (`eval/`) y sus tests quedan fuera de lo que los agentes pueden escribir. Ver arquitectura.
- Cada tarea corrida va a `runs/` como JSONL.

## Ciclo de RSI que se muestra en vivo

1. Reset: playbook vacío.
2. v1 corre en test. Línea base.
3. Rondas en dev: predecir, evaluar, reflexionar, actualizar playbook. Tras cada ronda, checkpoint en test (solo medir, nunca aprender de ahí).
4. El builder genera v2 desde el playbook final.
5. v2 corre en test con el mismo presupuesto. Comparamos.

## Fuera de alcance

- Escaneo 3D, WiFi CSI y LiDAR. El escaneo es con fotos de celular. Jetson solo si sobra tiempo, para correr el paso de visión local.
- Modelo financiero real (tasa, plazo, historial del cliente). El LTV sale solo del riesgo mecánico.
- UI de producto. La demo es una página que lee `runs/`.

## Anti-metas

Cosas que hacen fallar el proyecto aunque el código funcione:

- Mejora que solo aparece en dev o en una sola corrida.
- v2 que gana porque usó más tokens o más llamadas.
- Lecciones del playbook que mencionan vehículos del split test.

## Riesgos y qué recortar

| Riesgo | Plan B |
|---|---|
| La API de NHTSA es lenta o limita | Bajar una vez a `data/raw/` al arrancar; si falla, usar el flat file de quejas |
| Pocas quejas por vehículo, la métrica hace ruido | Filtrar autos con al menos 30 quejas |
| El builder genera código que no corre | v2 queda como v1 + playbook congelado, y el builder solo genera el checklist |
| La visión lee mal placa u odómetro | En la demo se corrige a mano el campo; el eval no depende de esto |
| Vamos tarde | Recortar en este orden: checklist bonito, página de demo (usar tabla en terminal), número de rondas. El escaneo en vivo es lo último que se corta |

## Preguntas abiertas para el equipo

- Lista final de ~60 vehículos (priorizar los más vendidos por Kavak MX).
- Qué modelo de OpenAI y cuántos créditos tenemos.
- Piso de LTV y cuánto castigar por riesgo. Preguntar en el evento al equipo de Kavak.
