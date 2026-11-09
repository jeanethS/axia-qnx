# LiDAR: profundidad para abolladuras dudosas

Extra de demo, sin eval: no existe un dataset público de daños escaneados con LiDAR y etiquetados, así que no hay número que reportar. Lo que sí se mide está en `docs/spec.md`.

## Cuándo se pide

`demo/lidar/needs_depth.py` lee la salida del inspector (`InspectionResult`) y marca cada `Dent` con confianza menor a 0.6. Una abolladura poco clara en una foto plana es justo donde dos inspectores no coinciden; la malla 3D decide si existe y qué tan profunda es.

```bash
uv run python inspector/run.py --version v2 --image <foto> > /tmp/resultado.json
uv run python demo/lidar/needs_depth.py /tmp/resultado.json
```

Sale una lista de pedidos (`request: lidar`) con la pieza, la confianza y el motivo. Lista vacía: no hace falta escanear.

## Cómo se toma

1. iPhone Pro (12 Pro o posterior, tiene LiDAR) con Scaniverse o Polycam.
2. Modo LiDAR o Object, a 30–50 cm de la pieza, recorriendo la abolladura y unos 30 cm alrededor para tener referencia plana.
3. Luz uniforme; evitar reflejos directos en la pintura.
4. Exportar en GLB y guardar como `demo/lidar/<pieza>-<fecha>.glb`.

## Registro de la toma

| Campo | Valor |
|---|---|
| Auto y pieza | `<por llenar al escanear>` |
| Hallazgo que la pidió | `<salida de needs_depth.py>` |
| App y dispositivo | `<Scaniverse / Polycam · modelo de iPhone>` |
| Archivo | `demo/lidar/<archivo>.glb` |
| Qué mostró la malla | `<profundidad aproximada o "sin abolladura">` |
