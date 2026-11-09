# 0001. Escaneo con fotos y eval con quejas públicas

Estado: reemplazada por 0002

## Contexto

En la lluvia de ideas salió escanear el motor con WiFi (ESP32/CSI) o con arcos de visión, y correrlo en una Jetson Orin. La investigación de escaneo 3D descarta WiFi: a 2.4 GHz la longitud de onda es de unos 12.5 cm, el metal la refleja y 20 MHz de ancho de banda da unos 7.5 m de resolución en profundidad. Lo que sí funciona para ver piezas (LiDAR, fotogrametría, CT industrial) requiere desarmar el motor o equipo que no tenemos. Además, el brief pide evals con tareas dev y test, varias corridas y evidencia de mejora en cinco horas. Con sensores no hay forma de juntar cientos de casos con verdad conocida hoy.

El producto sigue siendo "escaneas el auto y te da el % que se puede prestar", así que necesitamos algún escaneo en la demo.

## Decisión

El escaneo es con fotos de celular y un modelo de visión que saca la ficha del auto. El riesgo se predice desde esa ficha y se evalúa contra las quejas públicas de NHTSA. El eval arranca desde la ficha, no desde las fotos. WiFi, LiDAR y CT quedan fuera.

## Consecuencias

- Tenemos cientos de tareas con verdad conocida desde la primera hora, lo que permite el split dev/test y el ciclo de RSI medible.
- El dato es de EE. UU. y de quejas, no de fallas confirmadas en autos de Kavak. Lo decimos en el pitch y lo presentamos como el lugar donde enchufar los datos de retornos y garantías de Kavak.
- El escaneo en vivo da la demo; la curva de mejora da la evidencia. Si la visión falla en el escenario, el resto del sistema no se cae porque la ficha se puede capturar a mano.
