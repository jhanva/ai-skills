# Problemas frecuentes

## Errores de los comandos

| Mensaje | Que hacer |
|---|---|
| `Clave desconocida` o `Valor no admitido` | Corregir el campo de `donde`; consultar `opciones` |
| `Esa carpeta tiene otros archivos` | Usar una carpeta vacia. No borrar los de la persona |
| `Ya existe ...` | Proponer otro nombre. `--reemplazar` solo si lo piden |
| `El resultado cambio despues de procesarlo` | Volver a ejecutar `procesar` |
| Memoria insuficiente | Cerrar otras aplicaciones con permiso de la persona, o reducir el ancho |
| `No se pudo descargar` el modelo | Hace falta internet la primera vez que se usa un modelo |

El primer uso con matting puede tardar cerca de un minuto mientras se compila el motor, y cargar el
modelo de IA, varios segundos en cada ejecucion. No interrumpirlo ni lanzar dos procesos con IA a la
vez.

En PowerShell 5.1, escribir la receta con `Set-Content -Encoding UTF8`: los presets llevan tildes.

## El resultado no convence

| Se ve | Cambio |
|---|---|
| Falta parte del sujeto | Pincel `conservar` sobre esa zona, u otro preset |
| Restos de fondo entre el pelo | Pincel `refinar` por el borde del pelo |
| Restos de fondo sueltos | Pincel `borrar`; para DTF, `motas_mm` |
| Halo claro alrededor | `contraer_px` en 2 o 3 con `alfa_dtf`; en semitonos, `encoger_px` |
| El sujeto sale con puntos | `proteger_sujeto`, con `margen_mm` positivo si falta el borde |
| El texto sale con puntos | Pincel `proteger` sobre la linea |
| El humo sale como mancha solida | Un trazo de `proteger` lo toca: acortarlo o afinarlo |
| Desaparecen zonas oscuras del arte | Bajar `alcance`, o proteger el sujeto |
| Casi no hay tinta | El color eliminado es el del arte: revisar `knockout` y el preset |
| Puntos sueltos y debiles | Subir `descartar` o `punto_minimo_mm` |

## Avisos del informe

- **Resolucion baja**: la imagen no tiene pixeles para ese ancho; ofrecer el paso `mejorar`. Decir el ancho maximo razonable
  (`ancho_px / 150 * 2,54` cm) y ofrecerlo; en un logotipo, vectorizar.
- **Trazos o huecos finos**: pueden no imprimirse o cerrarse. Agrandar el diseno o avisar.
- **Revisar el recorte**: el modelo dudo. Mirar el borde con `detalles` antes de pedir aprobacion.
- **No tiene tinta**: no entregar; revisar el color que se elimina.
