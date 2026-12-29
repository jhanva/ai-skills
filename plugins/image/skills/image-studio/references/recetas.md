# Recetas por tipo de diseno

Los nombres y rangos vigentes estan en `opciones`. Aqui va que elegir y por que.

## Criterio para DTF

La impresora DTF pone una base blanca bajo todo pixel con algo de opacidad, asi que no sabe imprimir
"medio transparente": el humo o un borde suave salen como neblina o halo. El archivo final necesita
**alfa binario** (cada pixel es tinta o nada) y **300 DPI** al tamano real. Las transiciones se
convierten en puntos solidos: semitonos.

| Elemento | Como debe salir |
|---|---|
| Texto, logotipos, contornos | Solido |
| Sujeto principal | Solido |
| Humo, resplandor, sombra, degradado hacia la prenda | Puntos |
| Fondo del color de la prenda | Sin tinta |
| Punteado dibujado por el artista | Conservarlo; no superponer otra trama |

## Elegir

| La imagen | Receta |
|---|---|
| Foto o producto con fondo cualquiera | 1 |
| Arte sobre fondo de un solo color | 2 |
| Arte con fondo ya transparente, prenda oscura | 3 |
| Humo, luces o sombras con transparencia real | 4 |
| Una tinta con punteado propio | 5 |
| Logotipo pequeno, pixelado o con ruido de JPG | 6 |
| Solo editar, sin preparar impresion | 7 |
| Pequena, borrosa o con ruido de compresion | 8 |

### 1. Quitar el fondo y exportar solido

```json
"pasos": [
  {"paso": "quitar_fondo", "preset": "persona"},
  {"paso": "tamano", "ancho": 28, "unidad": "cm", "dpi": 300}
],
"salida": {"modo": "imagen", "ajustes": {"alfa_dtf": true}}
```

`persona` calcula pelo y pelaje; `producto` deja bordes duros y evita que los reflejos queden
semitransparentes.

Procesar primero sin `"recortar": true` y corregir el ancho segun el paso 5 de la skill. Ya con ese
ancho, agregar `"recortar": true` a los ajustes de la salida para quitar el margen.

### 2. Fondo de un solo color

```json
"salida": {"modo": "semitonos", "preset": "Fondo automático", "ancho_cm": 28}
```

Quita el fondo desde el borde y trama hacia negro o blanco segun ese fondo. Restos dentro de letras
cerradas: `"ajustes": {"fondo_interior": true}`. Si la prenda no es del color del fondo, no conviene
que el arte se degrade hacia el: usar la receta 1.

### 3. Fondo transparente, prenda oscura

```json
"salida": {"modo": "semitonos", "preset": "Camiseta negra", "ancho_cm": 28, "proteger_sujeto": {}}
```

`proteger_sujeto` detecta el sujeto con IA y lo deja solido. Para prenda blanca, `Camiseta blanca`.
Para otro color: `"ajustes": {"knockout": "elegido", "color_elegido": [20, 40, 90]}`.

### 4. Humo y transparencias

```json
"salida": {"modo": "semitonos", "preset": "Humo y transparencias", "ancho_cm": 28}
```

Lo opaco ya sale solido, asi que el texto opaco no necesita Proteger. Si se protege, el pincel vuelve
solido tambien el humo que toque: usarlo solo donde no haya transparencias alrededor.

### 5. Una tinta con punteado propio

```json
"salida": {"modo": "semitonos", "preset": "Humo y transparencias",
           "ajustes": {"semitransparencia": "cortar"}, "ancho_cm": 28}
```

El corte conserva el punteado del artista y deja nitido el texto. Tramarlo superpondria una rejilla.

### 6. Vectorizar un logotipo

```json
"salida": {"modo": "vector", "ancho_cm": 12, "ajustes": {"colores": 3}}
```

`colores` cuenta los del logotipo, sin el fondo. Si la `paleta` del informe trae un color intermedio
del borde, bajar `colores` o absorberlo con `"fusiones": {"3": 1}` (el 3 pasa a ser el 1).
`"reemplazos": {"0": [255, 255, 255]}` cambia un color. Con `"formato": "svg"` sale para corte o
bordado. No sirve para fotos.

### 7. Solo editar

```json
"pasos": [
  {"paso": "quitar_tablero"},
  {"paso": "recortar", "zona": [0.1, 0, 0.9, 1], "enderezar": [[0.2, 0.52], [0.8, 0.5]]},
  {"paso": "tono_saturacion", "gamas": {"azules": {"tono": 40}, "todos": {"saturacion": 10}}}
],
"salida": {"modo": "imagen"}
```

`quitar_tablero` falla si no hay un tablero dibujado: usarlo solo cuando `inspeccionar` lo indique.
Para recortar a una medida, agregar `"medida": {"ancho": 10, "alto": 15, "unidad": "cm"}`: la zona se
ajusta a esa proporcion sin deformar.

### 8. Mejorar la calidad

```json
"pasos": [{"paso": "mejorar", "tipo": "dibujo", "intensidad": "media", "escala": 2}],
"salida": {"modo": "imagen"}
```

`tipo`: `dibujo` para ilustraciones y logotipos, `foto` para fotografias. `intensidad`: `suave`,
`media` o `fuerte` (por defecto); cuanto mas fuerte, mas se reconstruye y mas puede alejarse del
original. Mirar caras, texto y detalles finos; si cambiaron, bajar la intensidad.

Para el tamano, una sola opcion: `escala` 2 o 4, `ancho` o `alto` en px; sin ninguna, el original.
No cambia los DPI. Ponerlo antes de los demas pasos. La primera vez descarga el modelo.

## Ancho real del diseno

Un arte de 1500 px con margenes puede tener solo 800 px de dibujo. Ejemplo: piden 28 cm, se procesa
con 28 y `contenido` va de 0.22 a 0.78. El dibujo mide 15,7 cm, asi que el ancho de la receta debe ser
28 / 0.56 = 50 cm. No recortar pegado al arte para lograrlo: Semitonos y Vectorizar reconocen el fondo
por el borde y podrian quitar parte del diseno.

Revisar tambien la resolucion. En las recetas con `ancho_cm` el informe la avisa; en la receta 1 hay
que calcularla, porque `tamano` fija 300 DPI aunque amplie: `ancho_px original / ancho en cm * 2,54`.
Por debajo de 150, avisar que se vera suave.

## Pinceles

- **Quitar fondo**: `conservar` recupera, `borrar` quita y `refinar` recalcula el borde de pelo o
  zonas suaves. Tamano en px de la imagen (`radio_px`).
- **Semitonos**: `proteger` deja solido, `borrar` quita la tinta y `quitar` anula lo anterior,
  incluida la proteccion de la IA. Tamano en cm de impresion (`tamano_cm`).

Un trazo es una lista de puntos; con uno solo es un toque. Para una linea de texto, una pasada
horizontal con un pincel algo mas alto que la letra. Proteger solo actua donde ya hay algo visible.

## Trama

Partir de los valores del preset (35 LPI). Bajar `lpi` a 25 da puntos mas grandes y resistentes; subir
a 45 da mas detalle si la impresora lo sostiene. `peso` positivo pone mas tinta. Si no conocen su
impresora, ofrecer la `carta` de calibracion: se imprime y se elige la fila que mejor iguala la
referencia solida vista a 1 o 1,5 m.
