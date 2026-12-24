# repaso-en-fotos · skill para Claude

Convierte **38 fotos** en un video de repaso del año: aparecen rapidísimo al ritmo de clics, se amontonan alrededor de tu foto principal, se van una por una y dejan **tu frase y tu firma**. Horizontal 4:3, 13 segundos, hasta 4K.

Hecha por [@elchuja](https://instagram.com/elchuja).

## Qué necesitas
- **38 fotos exactas**: 1 principal (queda grande al centro) y 37 más. Mejor originales, con gente y de días distintos.
- **Tu frase** para el final, de 2 a 5 palabras. Si no tienes, Claude te propone.
- **Tu nombre** o tu firma en PNG transparente.

No hace falta conectar iCloud ni Google Fotos: tú adjuntas las fotos y ya.

## En claude.ai (sin instalar programas)
1. Baja [`repaso-en-fotos.zip`](https://github.com/Chujachi-AI/skill-repaso-en-fotos/releases/latest/download/repaso-en-fotos.zip).
2. En la configuración de Claude, activa la ejecución de código y sube ese `.zip` en la sección de Skills.
3. Junta tus 38 fotos en otro `.zip`, adjúntalo en un chat nuevo y escribe: *«hazme mi repaso en fotos»*. Si pesa demasiado, reduce las fotos a unos 2,000 px de ancho.
4. Claude te pregunta tu foto principal, tu frase y cómo te llamas. Te enseña una muestra y luego hace el video.

## En Claude Code
```bash
git clone https://github.com/Chujachi-AI/skill-repaso-en-fotos ~/.claude/skills/repaso-en-fotos
pip install numpy pillow opencv-python-headless imageio-ffmpeg pillow-heif
```
Abre Claude Code en la carpeta de tus fotos y pide: *«hazme mi repaso en fotos»*.

## Sonido
El video sale con clics hechos por código, uno por foto. No incluye música: si quieres otro audio, dale a Claude un archivo que tengas derecho a usar o agrégalo desde Instagram.

## Tus fotos
El programa no sube tus fotos a ningún lado; en claude.ai se quedan en tu chat. Antes de publicar, pide permiso a quien salga en ellas.

Código con licencia MIT. Las tipografías Manrope y Figtree tienen licencia OFL (`assets/fuentes/OFL-Manrope-Figtree.txt`).
