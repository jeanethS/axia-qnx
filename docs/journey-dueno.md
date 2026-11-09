# Journey del dueño: pre-inspección con el teléfono

Estado: propuesta del 9 de noviembre de 2026. Lo que ya corre y lo que falta está marcado abajo.

## Quién es y qué quiere

Una persona que quiere vender su auto a Kavak, o pedir un préstamo con el auto como garantía. No sabe de mecánica. Quiere saber cuánto le van a dar antes de invertir una tarde en la inspección.

## Qué pasa hoy

Según el flujo público de Kavak (kavak.com/mx/vender-mi-auto):

1. Captura año, marca, modelo y kilometraje. Recibe una cotización al instante.
2. Agenda una inspección en sede o a domicilio.
3. En la inspección se revisa el auto y se fija el precio final, con los descuentos que apliquen.

El hueco está entre el paso 1 y el 3: la cotización no ha visto el auto. El dueño llega con un número en la cabeza y sale con otro.

## El journey propuesto

1. Recibe la cotización de Kavak, igual que hoy.
2. La app le pide fotos guiadas con su teléfono: frente, costado izquierdo, costado derecho, parte trasera y un acercamiento de cada golpe que él conozca.
3. El inspector revisa cada foto y arma un solo dictamen: pieza, daño y costo de reparación.
4. Ve un rango: "tu cotización es de 250,000; por los daños que vimos, espera entre 238,000 y 244,000".
5. Puede oírlo en voz y preguntar por un renglón ("¿por qué la fascia?").
6. Decide con ese número si agenda la inspección.
7. En la inspección, la persona de Kavak confirma o corrige el dictamen, también por voz.
8. La diferencia entre lo que estimó el teléfono y lo que encontró la inspección es el caso con el que aprende la siguiente versión.

El paso 8 es el mismo loop del proyecto. Cambia la fuente de la verdad: en vez de etiquetas de un dataset, la inspección real de Kavak.

## Qué gana cada quien

- El dueño llega sin sorpresas y decide antes de perder la tarde.
- Kavak agenda menos inspecciones que terminan en "no acepto", y recibe fotos antes de mandar a alguien.
- El inspector aprende con cada auto inspeccionado, sin etiquetar a mano.

## Límites que no se esconden

- Es un estimado preliminar, no una oferta. El precio lo fija la inspección.
- El sistema no valúa el auto. Parte de la cotización de Kavak y solo estima el descuento por daños visibles.
- Monto del préstamo: depende de reglas de Kavak que no conocemos. No se calcula.
- Solo ve carrocería en fotos. Motor, interiores, adeudos y papeles quedan fuera.
- La tabla de costos (`data/precios.csv`) es sintética.
- La detección todavía falla: en test, v1 con gpt-4.1-mini tiene macro-F1 entre 0.45 y 0.51, contra 0.36 de la base constante. Por eso se muestra un rango y no una cifra.
- El dueño tiene incentivo a minimizar. Sus correcciones no mueven el precio; las que cuentan para aprender son las de la inspección.

## Qué existe y qué falta

| Paso | Estado |
| --- | --- |
| Dictamen por foto (pieza, daño, costo) | Existe: `inspector/run.py` |
| Lectura del dictamen en voz | Existe: `demo/voz.py` |
| Corrección por voz en la inspección | Existe: `demo/voz.py --escucha` |
| Modelo local primero y nube de respaldo | Existe: `inspector/run.py --local-first` |
| Juntar varias fotos en un dictamen y dar el rango | En construcción: `demo/escaneo.py` |
| Captura guiada en el teléfono | Falta |
| Correcciones de la inspección como casos dev del auditor | Falta |
| Cotización real de Kavak como entrada | Falta: hoy se teclea a mano |
