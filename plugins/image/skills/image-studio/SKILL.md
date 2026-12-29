---
name: image-studio
description: >
  Maneja la app Image Studio sin abrir su ventana: mejorar calidad, quitar fondos, recortar,
  cambiar colores y tamano, semitonos para DTF, vectorizar y exportar el PNG. Usar cuando piden preparar, limpiar o
  editar una imagen o diseno para imprimir. No para disenar algoritmos ni generar imagenes.
argument-hint: "[ruta de la imagen y que se quiere lograr]"
---

# Image Studio - Manejo por comandos

## Objetivo

Entregar el mismo archivo que saldria de la ventana de Image Studio, a partir de una imagen y un
pedido en palabras. El agente decide los ajustes, muestra una vista previa y entrega solo cuando la
persona aprueba.

## Reglas

- **Una imagen a la vez.** Si piden varias, terminar una, con su aprobacion, antes de la siguiente.
  No escribir bucles sobre carpetas.
- **Nunca modificar el original** ni reemplazar un archivo existente. `--reemplazar` se usa solo si la
  persona lo pidio para ese archivo.
- **Entregar siempre PNG**, salvo que pidan otro formato o un SVG.
- **Mirar antes de afirmar.** Abrir las vistas y leer el informe; no declarar que quedo bien por el
  codigo de salida.
- **Privacidad.** La app trabaja en el equipo, pero cada imagen que el agente abre llega al proveedor
  de su modelo. Abrir solo las vistas necesarias y avisarlo antes si hay personas o material
  confidencial. No copiar imagenes a repositorios.
- Si falta la app o un comando, decirlo. No simular el resultado con otras herramientas.

## Paso 1: Localizar los comandos

Ejecutable instalado en Windows:

```powershell
& "$env:LOCALAPPDATA\Programs\Image Studio\image-studio-cli.exe" opciones
```

Debe responder un JSON con `version` 0.16.0 o superior. Si `opciones` no existe, la app instalada es
anterior: pedir que la actualicen. Para mejorar la calidad, `opciones` debe listar el paso
`mejorar`. Dentro del repositorio de la app tambien sirve
`.\.venv\Scripts\python.exe -X utf8 -m image_studio`.

`opciones` es la fuente de verdad de pasos, ajustes, rangos y presets, incluidos los propios de la
persona. Consultarla antes de escribir la primera receta en vez de recordar nombres.

| Comando | Uso |
|---|---|
| `opciones` | Que admite una receta |
| `inspeccionar IMAGEN --trabajo CARPETA` | Medidas, alfa, color del borde, avisos y `entrada.png` reducida |
| `inspeccionar IMAGEN --punto 0.5,0.25` | Color exacto de un punto |
| `procesar RECETA --trabajo CARPETA` | Calcula el resultado, las vistas y el informe |
| `guardar CARPETA DESTINO` | Entrega el resultado revisado, byte por byte |
| `carta DESTINO` | Carta de calibracion de la impresora |

Todos responden JSON. Codigo 0: correcto. 1: fallo al ejecutar. 2: receta o argumentos invalidos; el
campo `donde` senala el lugar exacto.

## Paso 2: Inspeccionar

Crear una carpeta de trabajo temporal, vacia, fuera del repositorio y de la carpeta del diseno. Usar
la misma durante todo el trabajo: guarda lo que detecto la IA y los ajustes siguientes son rapidos.

Ejecutar `inspeccionar` con `--trabajo` y abrir `entrada.png`, nunca el original si es grande. Anotar:

- medidas en px y en cm, y si el alfa tiene pixeles semitransparentes
- si el borde es de un solo color (`fraccion_de_ese_color` cerca de 1)
- si `tablero_dibujado` es verdadero: el fondo falso se imprimiria
- donde estan el texto, el sujeto y los detalles finos, en fracciones de 0 a 1

## Paso 3: Preguntar solo lo que falta

Para imprimir hacen falta el **ancho en cm** y el **color de la prenda**. Si el pedido no los trae,
preguntarlos juntos en un solo mensaje. No preguntar por LPI, umbrales ni presets: decidirlos.

## Paso 4: Escribir la receta

Elegir la que corresponde en [references/recetas.md](references/recetas.md). Guardarla en un archivo
JSON UTF-8 fuera de la carpeta de trabajo.

```json
{
  "entrada": "C:/disenos/arte.png",
  "pasos": [{"paso": "quitar_fondo", "preset": "persona"}],
  "salida": {"modo": "semitonos", "preset": "Camiseta negra", "ancho_cm": 30},
  "vistas": {"camiseta": [0, 0, 0], "detalles": [[0.2, 0.7, 0.5, 0.85]]}
}
```

- `pasos` se aplican en orden y pueden repetirse o faltar. `salida` es una sola.
- Las posiciones son fracciones de 0 a 1 de la imagen **en ese paso**: tras un recorte, se miden sobre
  lo recortado. En una vista de 1600 px, x = 400 es 0.25.
- El ancho en cm cuenta tambien el margen vacio alrededor del diseno. El paso 5 lo corrige.
- `ajustes` contiene solo lo que cambia respecto del preset.
- En `vistas`, poner el color real de la prenda y detalles sobre texto, bordes y caras.

## Paso 5: Procesar y revisar

Ejecutar `procesar` y abrir `vista.png` y los `detalle-N.png`, que estan a tamano real. En semitonos,
`distancia.png` muestra como se percibe a 1 o 1,5 m. Comprobar:

- texto y logotipos solidos, con bordes limpios
- sujeto completo, sin huecos ni partes comidas
- sin restos del fondo, halos ni zonas que debian ser prenda
- medidas y DPI pedidos: quien pide 28 cm habla del diseno, no del lienzo. Con `alfa.contenido` =
  `[x0, y0, x1, y1]`, el diseno mide `ancho_cm * (x1 - x0)`. Si no es lo pedido, usar como ancho
  `pedido / (x1 - x0)` y volver a procesar. Si esa zona es mayor que el arte, hay motas sueltas:
  quitarlas primero
- `alfa.binario` verdadero si es para DTF
- cada texto de `avisos`: corregirlo o explicarlo

Corregir la receta y repetir hasta que quede bien. Para fallos frecuentes, ver
[references/problemas.md](references/problemas.md).

## Paso 6: Pedir la aprobacion

Mostrar la vista previa y decir, en pocas lineas: que se hizo, medidas en cm, avisos pendientes y
donde se guardara. Proponer un nombre nuevo junto al original, por ejemplo `arte-dtf.png`. Esperar un
si explicito. Si piden cambios, volver al paso 4.

## Paso 7: Entregar

Ejecutar `guardar` e `inspeccionar` el archivo entregado. Informar la ruta, las medidas y si el alfa es
binario. La receta no se guarda junto al diseno: ofrecer variantes mientras dure la carpeta de
trabajo.
