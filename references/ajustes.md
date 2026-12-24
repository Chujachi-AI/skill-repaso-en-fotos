# Ajustes del config

| Clave | Qué hace |
|---|---|
| `orden` | 37 nombres de archivo en orden de aparición, **sin** la principal |
| `recortes` | `{"foto.jpg": [centro_x, centro_y, ancho_usado]}`, de 0 a 1. Ejemplo: `[0.5, 0.35, 0.8]` sube el encuadre y acerca |
| `mover` | `{"foto.jpg": [dx, dy]}` en unidades de un cuadro de 1440×1080. Para destapar una cara |
| `look` | `false` deja las fotos con su color original |
| `texto.fuente_ligera`, `fuente_fuerte`, `fuente_etiqueta`, `fuente_firma` | Ruta a un `.ttf`/`.otf` propio. Por defecto Manrope y Figtree |
| `audio` | Archivo de audio propio; vacío = clics generados |

## Lugares
- La principal es siempre el lugar 36. Las primeras 35 de `orden` ocupan los lugares 1 al 35; las dos últimas, el 37 y el 38.
- Del 27 al 35 quedan alrededor de la principal y casi completas.
- **37 y 38 son las dos últimas en entrar**: abajo a la derecha y a la izquierda, encima de todo.
- Del 1 al 26 se van tapando: ahí van las menos importantes.

## Ritmo (30 cuadros por segundo)
- Al principio entra una foto cada 2 o 3 cuadros y se va frenando hasta 18.
- La principal entra en el segundo 6.3; las dos últimas, en el 6.8 y el 7.4.
- Desde el 8.1 se quitan de una en una, siempre la de encima, unas 10 por segundo.
- La frase queda sola desde el 11.8 y se apaga en el 12.4.

Los tiempos viven en `assets/acomodo.json` (`entra` y `sale`, en cuadros).
