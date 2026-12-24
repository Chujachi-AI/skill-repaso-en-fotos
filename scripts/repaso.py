#!/usr/bin/env python3
"""Repaso en fotos: 38 fotos que aparecen al ritmo de los clics, se amontonan y se van para dejar tu frase.

  python repaso.py revisar  config.json          valida todo y dice que falta
  python repaso.py contacto config.json          hoja numerada con todas las fotos
  python repaso.py orden    config.json          propone el orden por fecha y lo escribe en el config
  python repaso.py hoja     config.json          4 cuadros clave en un JPG (muestra)
  python repaso.py video    config.json          video final (4:3, 3456x2592)
  python repaso.py video    config.json --ancho 1440   version ligera
"""
import argparse, json, shutil, subprocess, sys, tempfile, wave
from pathlib import Path

try:
    import cv2
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont, ImageOps
except ImportError as e:
    sys.exit(f"Falta instalar algo ({e.name}). Corre: pip install numpy pillow opencv-python-headless imageio-ffmpeg")
try:
    from pillow_heif import register_heif_opener
    register_heif_opener()
    HEIC = True
except ImportError:
    HEIC = False

RAIZ = Path(__file__).resolve().parent.parent
ACOMODO = json.loads((RAIZ / "assets/acomodo.json").read_text(encoding="utf-8"))
LUGARES, NF, FPS = ACOMODO["lugares"], ACOMODO["cuadros"], ACOMODO["fps"]
TXT0, TXT1 = ACOMODO["texto"]
N = len(LUGARES)
PRINCIPAL = next(i for i, l in enumerate(LUGARES) if l.get("principal"))
EXT = {".jpg", ".jpeg", ".png", ".webp", ".heic", ".heif"}
FONDO = (3, 7, 8)
CREMA = (243, 236, 221)


def ffmpeg():
    if shutil.which("ffmpeg"):
        return "ffmpeg"
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        sys.exit("Falta ffmpeg. Corre: pip install imageio-ffmpeg")


def abrir(p):
    return ImageOps.exif_transpose(Image.open(p)).convert("RGB")


def fecha(p):
    try:
        x = Image.open(p).getexif()
        return str(x.get_ifd(0x8769).get(36867) or x.get(306) or "")
    except Exception:
        return ""


class Proyecto:
    def __init__(self, ruta):
        self.ruta = Path(ruta).resolve()
        if not self.ruta.exists():
            sys.exit(f"No existe {self.ruta}. Copia assets/config_ejemplo.json y editalo.")
        self.c = json.loads(self.ruta.read_text(encoding="utf-8"))
        self.base = self.ruta.parent
        self.carpeta = self.base / self.c.get("carpeta_fotos", "fotos")
        self.salida = self.base / self.c.get("salida", "salida")
        self.salida.mkdir(parents=True, exist_ok=True)

    def disponibles(self):
        if not self.carpeta.is_dir():
            return []
        return sorted(p.name for p in self.carpeta.iterdir() if p.suffix.lower() in EXT)

    def orden(self):
        """38 nombres, uno por lugar; la principal en su lugar del centro."""
        o = list(self.c.get("orden") or [])
        o.insert(PRINCIPAL, self.c.get("principal"))
        return o

    def errores(self):
        e, hay = [], self.disponibles()
        if any(n.lower().endswith((".heic", ".heif")) for n in hay) and not HEIC:
            e.append("hay fotos HEIC de iPhone: corre pip install pillow-heif")
        if len(hay) < N:
            e.append(f"hay {len(hay)} fotos y se necesitan {N}: faltan {N - len(hay)}")
        if not self.c.get("principal"):
            e.append("falta «principal»: la foto mas importante, la que queda grande al centro")
        elif self.c["principal"] not in hay:
            e.append(f"no encuentro la principal: {self.c['principal']}")
        o = self.c.get("orden") or []
        if len(o) != N - 1:
            e.append(f"«orden» tiene {len(o)} fotos y deben ser {N - 1} (sin contar la principal)")
        todas = o + [self.c.get("principal")]
        rep = sorted({x for x in todas if x and todas.count(x) > 1})
        if rep:
            e.append(f"fotos repetidas: {', '.join(rep)}")
        perdidas = [x for x in o if x not in hay]
        if perdidas:
            e.append(f"no encuentro: {', '.join(perdidas)}")
        t = self.c.get("texto") or {}
        if not (t.get("frase_ligera", "") + t.get("frase_fuerte", "")).strip():
            e.append("falta la FRASE del final: preguntasela a la persona, no la inventes sin su OK")
        if not t.get("nombre", "").strip() and not t.get("firma_png"):
            e.append("falta la FIRMA: pregunta como se llama (o pide un PNG de su firma)")
        for k in ("firma_png", "logo_png"):
            if t.get(k) and not (self.base / t[k]).exists():
                e.append(f"no encuentro {k}: {t[k]}")
        if self.c.get("audio") and not (self.base / self.c["audio"]).exists():
            e.append(f"no encuentro el audio: {self.c['audio']}")
        return e

    def avisos(self):
        a, por_dia = [], {}
        for n in [x for x in self.orden() if x and (self.carpeta / x).exists()]:
            w, h = abrir(self.carpeta / n).size
            if min(w, h) < 700:
                a.append(f"{n} es chica ({w}x{h}): se vera menos nitida, pide la original")
            d = fecha(self.carpeta / n)[:10]
            if d:
                por_dia.setdefault(d, []).append(n)
        a += [f"{len(v)} fotos del mismo dia ({d}): {', '.join(v)}" for d, v in sorted(por_dia.items()) if len(v) > 3]
        return a

    def exigir(self):
        e = self.errores()
        if e:
            sys.exit("\n".join("ERROR: " + x for x in e))


def recorte(im, w, h, rec):
    """rec = [centro_x, centro_y, ancho_usado], todo de 0 a 1."""
    ih, iw = im.shape[:2]
    cx, cy, f = rec or ((.5, .5, 1) if iw >= ih else (.5, .45, 1))
    cw = iw * f
    ch = cw * h / w
    if ch > ih:
        ch, cw = ih, ih * w / h
    x, y = min(max(0, cx * iw - cw / 2), iw - cw), min(max(0, cy * ih - ch / 2), ih - ch)
    o = cv2.resize(im[int(y):int(y + ch), int(x):int(x + cw)], (w, h),
                   interpolation=cv2.INTER_AREA if cw > w else cv2.INTER_LANCZOS4)
    return cv2.addWeighted(o, 1.45, cv2.GaussianBlur(o, (0, 0), 1.3), -.45, 0)


def look(im, rng):
    """Flash directo de camara compacta: contraste, color un poco lavado, halo suave y grano fino. im = BGR."""
    a = im.astype(np.float32) / 255
    lw = np.float32([.0722, .7152, .2126])
    m = a.reshape(-1, 3).mean(0)
    a = a * (1 + (m.mean() / np.maximum(m, .02) - 1) * .55)
    L = a @ lw
    lo, hi = np.percentile(L, [2, 96])
    a = np.clip((a - lo) / max(hi - lo, .35), 0, 1)
    hh, ww = a.shape[:2]
    yy, xx = np.mgrid[-1:1:hh * 1j, -1:1:ww * 1j]
    a = a * (1 - .30 * np.clip((xx ** 2 + yy ** 2) / 1.6, 0, 1) ** 1.2)[..., None].astype(np.float32)
    a = a ** float(np.clip(np.log(.43) / np.log(min(max(float((a @ lw).mean()), .05), .95)), 1.0, 1.7))
    a = a * .35 + (a * a * (3 - 2 * a)) * .65
    L = (a @ lw)[..., None]
    a = L + (a - L) * .84
    b = np.clip((L - .72) / .28, 0, 1) * a
    g1, g2 = cv2.GaussianBlur(b, (0, 0), ww * .012), cv2.GaussianBlur(b, (0, 0), ww * .05)
    a = 1 - (1 - a) * (1 - g1 * .38) * (1 - g2 * np.float32([.10, .14, .34]))
    a = a * np.float32([.985, .985, 1.0])
    L = (a @ lw)[..., None]
    a = a * (1 - .13 * np.clip((L - .55) / .45, 0, 1) ** 1.3)
    hs = cv2.cvtColor(np.clip(a, 0, 1).astype(np.float32), cv2.COLOR_BGR2HSV)
    piel = (np.exp(-((hs[..., 0] - 20) / 14) ** 2) * np.clip((hs[..., 1] - .08) / .15, 0, 1)
            * np.clip((.85 - hs[..., 1]) / .2, 0, 1) * np.clip((hs[..., 2] - .15) / .2, 0, 1))
    piel = cv2.GaussianBlur(piel.astype(np.float32), (0, 0), 2)[..., None]
    a = a * (1 + piel * np.float32([-.10, -.015, .025]))
    a = a * .955 + np.float32([.032, .026, .018])
    n = cv2.GaussianBlur(rng.normal(0, 1, a.shape[:2]).astype(np.float32), (0, 0), .9)[..., None]
    a = a + n * .024 * (1 - np.abs(2 * L - 1) * .6)
    return (np.clip(a, 0, 1) * 255).astype(np.uint8)


class Video:
    def __init__(self, p, ancho):
        self.p, self.W = p, int(ancho) // 4 * 4
        self.H = self.W * 3 // 4 // 2 * 2
        self.s = self.W / ACOMODO["unidades"][0]
        rng, rec = np.random.default_rng(3), p.c.get("recortes") or {}
        mov = p.c.get("mover") or {}
        self.fotos = []
        for l, n in zip(LUGARES, p.orden()):
            im = np.array(abrir(p.carpeta / n))[:, :, ::-1]
            w, h = round(l["w"] * self.s), round(l["h"] * self.s)
            dx, dy = mov.get(n, (0, 0))
            x = min(max(0, round((l["x"] + dx) * self.s)), self.W - w)
            y = min(max(0, round((l["y"] + dy) * self.s)), self.H - h)
            t = recorte(im, w, h, rec.get(n))
            self.fotos.append((l["entra"], l["sale"], x, y, look(t, rng) if p.c.get("look", True) else t))
        self.negro = np.full((self.H, self.W, 3), FONDO[::-1], np.uint8)
        self.texto = self.hacer_texto()

    def fuente(self, clave, defecto, px):
        ruta = (self.p.c.get("texto") or {}).get(clave)
        return ImageFont.truetype(str(self.p.base / ruta if ruta else RAIZ / "assets/fuentes" / defecto), max(4, int(px)))

    def tramo(self, d, partes, em, base, color=CREMA):
        g = [(ch, f) for s, f in partes for ch in s]
        if not g:
            return
        sep = em * g[0][1].size
        x = self.W / 2 - (sum(f.getlength(ch) + sep for ch, f in g) - sep) / 2
        for ch, f in g:
            d.text((x, base), ch, font=f, fill=color, anchor="ls")
            x += f.getlength(ch) + sep

    def hacer_texto(self):
        t, q = self.p.c["texto"], self.s * 1.35
        im = Image.new("RGB", (self.W, self.H), FONDO)
        d = ImageDraw.Draw(im)
        Y = lambda v: 540 * self.s + (v - 540) * q
        if t.get("arriba"):
            self.tramo(d, [(t["arriba"].upper(), self.fuente("fuente_etiqueta", "Figtree-SemiBold.ttf", 30 * q))], .15, Y(425))
        lig, fue, tam = t.get("frase_ligera", ""), t.get("frase_fuerte", ""), 84.0
        if lig and fue and not lig.endswith(" "):
            lig += " "
        while True:                                       # la frase nunca se sale del cuadro
            a, b = self.fuente("fuente_ligera", "Manrope-Light.ttf", tam * q), self.fuente("fuente_fuerte", "Manrope-ExtraBold.ttf", tam * q)
            if sum(a.getlength(c) for c in lig) + sum(b.getlength(c) for c in fue) - .05 * tam * q * len(lig + fue) < self.W * .88 or tam < 30:
                break
            tam -= 2
        self.tramo(d, [(lig, a), (fue, b)], -.05, Y(551))
        piezas = []                                       # logo (opcional) + firma o nombre
        def png(ruta, alto, ancho):
            z = Image.open(self.p.base / ruta).convert("RGBA")
            z = z.crop(z.getbbox())
            k = min(alto * q / z.height, ancho * q / z.width)
            return z.resize((max(1, int(z.width * k)), max(1, int(z.height * k))), Image.LANCZOS)
        if t.get("logo_png"):
            piezas.append(png(t["logo_png"], 106, 200))
        if t.get("firma_png"):
            piezas.append(png(t["firma_png"], 100, 310))
        elif t.get("nombre"):
            f = self.fuente("fuente_firma", "Manrope-Light.ttf", 40 * q)
            z = Image.new("RGBA", (int(f.getlength(t["nombre"]) + 8), int(56 * q)), (0, 0, 0, 0))
            ImageDraw.Draw(z).text((4, z.height / 2), t["nombre"], font=f, fill=CREMA + (255,), anchor="lm")
            piezas.append(z)
        g = int(22 * q)
        x = int(self.W / 2 - (sum(z.width for z in piezas) + g * (len(piezas) - 1)) / 2)
        for z in piezas:
            im.paste(z, (x, int(Y(677) - z.height / 2)), z)
            x += z.width + g
        return np.array(im)[:, :, ::-1].copy()

    def clave(self, f):
        return tuple(i for i, z in enumerate(self.fotos) if z[0] <= f < z[1]), TXT0 <= f < TXT1

    def cuadro(self, f):
        vis, txt = self.clave(f)
        c = (self.texto if txt else self.negro).copy()
        for i in vis:
            _, _, x, y, t = self.fotos[i]
            c[y:y + t.shape[0], x:x + t.shape[1]] = t
        return c


def clics(ruta, sr=48000):
    """Sonido propio, hecho por codigo: un clic por foto que entra, uno mas suave por foto que sale y un golpe al final."""
    rng, a = np.random.default_rng(7), np.zeros(int(NF / FPS * sr) + sr, np.float32)

    def pon(f, s, vol):
        i = int(f / FPS * sr)
        a[i:i + len(s)] += s * vol

    def clic(tono):
        t = np.arange(int(.045 * sr)) / sr
        ruido = np.diff(rng.normal(0, 1, len(t) + 1)) * np.exp(-t * 520)
        return (ruido * .5 + np.sin(2 * np.pi * tono * t) * np.exp(-t * 190) * .7).astype(np.float32)

    for i, l in enumerate(LUGARES):
        pon(l["entra"], clic(1500 + 60 * (i % 5)), .75 if i == PRINCIPAL else .5)
        if i == PRINCIPAL:
            t = np.arange(int(.35 * sr)) / sr
            pon(l["entra"], (np.sin(2 * np.pi * 62 * t) * np.exp(-t * 13)).astype(np.float32), .5)
        pon(l["sale"], clic(950 + 40 * (i % 4)), .26)
    t = np.arange(int(.5 * sr)) / sr
    pon(TXT1, (np.sin(2 * np.pi * (48 * t + 5 * (1 - np.exp(-t * 18)))) * np.exp(-t * 9) + rng.normal(0, 1, len(t)) * np.exp(-t * 90) * .35).astype(np.float32), .8)
    a = np.tanh(a[:int(NF / FPS * sr)] * 1.2) * .8
    with wave.open(str(ruta), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((np.repeat(a[:, None], 2, 1) * 32767).astype("<i2").tobytes())


def hacer_video(p, ancho, salida):
    v = Video(p, ancho)
    with tempfile.TemporaryDirectory() as tmp:
        audio = p.base / p.c["audio"] if p.c.get("audio") else Path(tmp) / "clics.wav"
        if not p.c.get("audio"):
            clics(audio)
        cmd = [ffmpeg(), "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{v.W}x{v.H}", "-r", str(FPS),
               "-i", "-", "-i", str(audio), "-map", "0:v", "-map", "1:a:0", "-c:v", "libx264", "-preset", "medium", "-crf", "17",
               "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-pix_fmt", "yuv420p", "-colorspace", "bt709",
               "-color_primaries", "bt709", "-color_trc", "bt709", "-c:a", "aac", "-b:a", "256k", "-af", "apad",
               "-t", f"{NF / FPS:.4f}", "-movflags", "+faststart", str(salida)]
        pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        antes = datos = None
        try:
            for f in range(NF):
                k = v.clave(f)
                if k != antes:
                    datos, antes = v.cuadro(f).tobytes(), k
                pr.stdin.write(datos)
            pr.stdin.close()
        except (BrokenPipeError, OSError):
            pass
        if pr.wait():
            sys.exit("ffmpeg fallo: revisa el mensaje de arriba")
    print(f"listo: {salida}  ({v.W}x{v.H}, {NF / FPS:.1f} s)")


def rejilla(p, nombres, salida, cols=8, w=300, h=225):
    filas = -(-len(nombres) // cols)
    im = Image.new("RGB", (cols * w, filas * (h + 34)), (20, 20, 20))
    d, f = ImageDraw.Draw(im), ImageFont.truetype(str(RAIZ / "assets/fuentes/Figtree-SemiBold.ttf"), 17)
    for i, n in enumerate(nombres):
        z = abrir(p.carpeta / n)
        z.thumbnail((w - 6, h))
        x, y = i % cols * w, i // cols * (h + 34)
        im.paste(z, (x + (w - z.width) // 2, y + (h - z.height) // 2))
        d.text((x + 6, y + h + 6), f"{i + 1} · {n[-26:]}", font=f, fill=(255, 255, 255))
    im.save(salida, quality=88)
    print(f"listo: {salida}")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("accion", choices=["revisar", "contacto", "orden", "hoja", "video"])
    ap.add_argument("config")
    ap.add_argument("--ancho", type=int, help="ancho en pixeles (final 3456, ligera 1440)")
    a = ap.parse_args()
    p = Proyecto(a.config)
    if a.accion == "contacto":
        n = p.disponibles()
        if not n:
            sys.exit(f"ERROR: no hay fotos en {p.carpeta}")
        rejilla(p, n, p.salida / "contacto.jpg")
        print(f"{len(n)} fotos; se necesitan {N}")
    elif a.accion == "orden":
        hay, pr = p.disponibles(), p.c.get("principal")
        if pr not in hay:
            sys.exit("ERROR: primero escribe «principal» en el config")
        resto = [n for n in hay if n != pr]
        if len(resto) != N - 1:
            sys.exit(f"ERROR: deben quedar {N} fotos exactas en la carpeta y hay {len(hay)}")
        p.c["orden"] = sorted(resto, key=lambda n: (fecha(p.carpeta / n) or "9999", n))
        p.ruta.write_text(json.dumps(p.c, ensure_ascii=False, indent=2), encoding="utf-8")
        print("orden por fecha escrito en", p.ruta.name, "·", sum(not fecha(p.carpeta / n) for n in resto), "sin fecha (van al final)")
    elif a.accion == "revisar":
        e = p.errores()
        for x in e:
            print("ERROR:", x)
        for x in p.avisos():
            print("aviso:", x)
        print("todo listo" if not e else f"{len(e)} cosas por arreglar")
        sys.exit(1 if e else 0)
    elif a.accion == "hoja":
        p.exigir()
        v = Video(p, a.ancho or 1440)
        q = [v.cuadro(f) for f in (60, 190, 230, 365)]
        cv2.imencode(".jpg", np.vstack([np.hstack(q[:2]), np.hstack(q[2:])]), [1, 90])[1].tofile(str(p.salida / "hoja.jpg"))
        print("listo:", p.salida / "hoja.jpg")
    else:
        p.exigir()
        ancho = a.ancho or 3456
        hacer_video(p, ancho, p.salida / ("repaso.mp4" if ancho >= 3000 else f"repaso_{ancho}.mp4"))


if __name__ == "__main__":
    main()
