---
name: repaso-en-fotos
description: 'Arma por código (Python + ffmpeg) un video de repaso del año con 38 fotos del usuario: aparecen rapidísimo al ritmo de clics, se amontonan alrededor de una foto principal, se van una por una y dejan su frase y su firma. Horizontal 4:3, 13 s, hasta 4K. Úsala cuando digan «repaso en fotos», «repaso del año», «video con mis fotos», «haz el edit de las fotos», «collage animado de fotos», «photo recap», «year recap with my photos», «photo dump video». No sirve para clips de video ni para vlogs.'
---

# Repaso en fotos

**Lo esencial**
- Se necesitan **exactamente 38 fotos**: 1 principal (queda grande al centro) y 37 más.
- **Antes de armar nada, pregunta la frase, el nombre y la firma** (paso 1). No los inventes ni uses los de otra persona.
- 13 s, horizontal 4:3, 30 fps. Las fotos entran en corte seco, sin deslizarse ni crecer.
- **Muestra antes del final**: enseña la hoja y espera el OK.

Todo lo arma `scripts/repaso.py` desde un config JSON. Tú ayudas a elegir, escribes el config y revisas.

## 0 · Verifica el entorno
```bash
pip install numpy pillow opencv-python-headless imageio-ffmpeg pillow-heif
```
`pillow-heif` solo hace falta con fotos HEIC de iPhone. Si `python` no existe, usa `python3`.

## 1 · Pregunta esto primero, en un solo mensaje
1. **Tus fotos.** 38 exactas, adjuntas en un `.zip` o en una carpeta. Si manda más, ayúdale a escoger; si manda menos, dile cuántas faltan. No repitas fotos para completar.
2. **¿Cuál es la principal?** La que resume su año.
3. **¿Cuál es tu frase para el final?** Corta, de 2 a 5 palabras, y cuál palabra va en grueso. Si no tiene, ofrécele 5 opciones que jueguen con doble sentido entre las fotos y la vida, y que elija.
4. **¿Cómo te llamas?** Así, con ese nombre, se firma el video. Si tiene su firma a mano en PNG transparente, mejor: que la adjunte. El logo es opcional.
5. **¿Qué va arriba de la frase?** Por defecto, «REPASO» y el año.

No sigas al paso 3 sin la frase y el nombre (o la firma): el programa tampoco corre sin ellos.

## 2 · Revisa las fotos
Crea una carpeta de trabajo con `fotos/` y copia ahí `assets/config_ejemplo.json` como `config.json`.
```bash
python scripts/repaso.py contacto config.json    # salida/contacto.jpg, numerada
```
Mira la hoja y avísale si algo no cumple lo de `references/fotos.md`: repetidas, muy chicas, muchas del mismo día o capturas de pantalla.

## 3 · Llena el config
- `principal`: nombre del archivo.
- `texto`: `arriba`, `frase_ligera` + `frase_fuerte` (la parte gruesa), `nombre`, y `firma_png` / `logo_png` si los dio.
- Luego el orden del año:
```bash
python scripts/repaso.py orden config.json       # ordena las otras 37 por fecha
python scripts/repaso.py revisar config.json     # corrige cada ERROR y lee los avisos
```
Las que mejor se ven son las últimas, lugares 27 al 38: quedan encima. Pon ahí las que más le importen moviéndolas dentro de `orden`. Detalle en `references/ajustes.md`.

## 4 · Muestra → final
```bash
python scripts/repaso.py hoja config.json                  # 4 momentos en un JPG
python scripts/repaso.py video config.json --ancho 1440    # versión ligera para revisar
python scripts/repaso.py video config.json                 # final 3456x2592
```
Mira tú la hoja antes de enseñarla: que ninguna cara importante quede cortada o tapada. Se arregla con `recortes` y `mover`.

## 5 · Audio
Sin audio propio, el video lleva clics hechos por código, que caen en cada foto. Si la persona pone el suyo en `audio`, los tiempos de las fotos no cambian. Usa solo audio que tenga derecho a publicar; en Instagram también puede agregar uno desde la app.

## 6 · Antes de entregar
- Las 38 fotos son distintas y la principal está al centro.
- La frase y la firma son las suyas y están bien escritas.
- Recuérdale pedir permiso a quien salga, sobre todo si hay menores de edad.
- Al subirlo a Instagram: activar «Subir en la máxima calidad».
