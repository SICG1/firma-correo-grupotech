# -*- coding: utf-8 -*-
"""Genera una firma de correo animada con el logo de cualquier organización.

    python firma.py                                    pregunta los datos uno por uno
    python firma.py --logo "mi logo.png" --empresa "Mi Empresa" --web www.miempresa.com --nombre Ana --apellido "Pérez Soto" \
        --cargo Ventas --correo ana@miempresa.com --telefono "+34 600 000 000"
    python firma.py --marca cutsecurity --nombre Ana …   usa una marca ya guardada en marcas.json

Pasos: 1) llena plantilla.html con los datos; 2) la captura a PNG con Chrome o Edge sin ventana; 3) separa el logo en
piezas y lo anima sobre esa base; 4) escribe el GIF y el HTML para pegar en Outlook.
El primer cuadro trae el logo completo, porque Outlook de escritorio antiguo muestra solo ese cuadro.
La firma se dibuja a 1000 x 290 y se entrega achicada a 500 x 145, lista para el correo (--ancho cambia ese tamaño y
--2x guarda además una copia al doble de resolución).
Requiere: pip install pillow numpy opencv-python. Opcional (mejor color y menos peso): gifski y gifsicle en el PATH.
"""
import argparse
import glob
import html
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, UnidentifiedImageError

AQUI = Path(__file__).resolve().parent
ANCHO, ALTO = 1000, 290                             # tamaño de dibujo; la salida se achica a --ancho
ANCHO_CORREO = 500                                  # ancho estándar de una firma de correo: 500 x 145
AREA_X, AREA_Y, AREA_W, AREA_H = 34, 40, 380, 210   # zona blanca donde vive el logo, antes del arco
ANCHO_LOGO = 330
FPS = 14
# Ritmo de referencia: el del logo de Grupotech, un anillo de 52 px de radio que se barre en 1,1 s.
RADIO_REF, BARRIDO_REF = 52, 1.1
# En Linux, el navegador de Playwright no parte en un contenedor o como root si no se le quita el aislamiento.
SIN_AISLAR = ["--no-sandbox"] if sys.platform.startswith("linux") else []


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def hexa(c):
    return "#%02X%02X%02X" % tuple(int(round(v)) for v in c)


def mezcla(c, blanco):
    return tuple(v + (255 - v) * blanco for v in c)


def navegadores():
    """Candidatos en orden: NAVEGADOR, Chrome o Edge del sistema y, de respaldo, el chrome-headless-shell de Playwright."""
    rutas = [os.environ.get("NAVEGADOR", ""), shutil.which("chrome") or "", shutil.which("msedge") or "",
             shutil.which("google-chrome") or "", shutil.which("chromium") or "",
             r"C:\Program Files\Google\Chrome\Application\chrome.exe",
             r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
             r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
             "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
             "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"]
    # Algunos Chrome se quedan pegados sin ventana; el chrome-headless-shell de Playwright no tiene ese problema.
    for cache in (Path.home() / ".cache", Path.home() / "Library" / "Caches", Path(os.environ.get("LOCALAPPDATA", "/nada"))):
        rutas += sorted(glob.glob(str(cache / "ms-playwright" / "chromium_headless_shell-*" / "*" / "chrome-headless-shell*")),
                        reverse=True)
    vistos = []
    for r in rutas:
        if r and Path(r).is_file() and r not in vistos:
            vistos.append(r)
    return vistos


def capturar(pagina, png):
    """Captura la página a PNG. Si un navegador falla o se queda pegado, prueba con el siguiente."""
    candidatos = navegadores()
    if not candidatos:
        sys.exit("No encontré Chrome ni Edge. Indica la ruta en la variable de entorno NAVEGADOR "
                 "o instala uno con: python -m playwright install --only-shell chromium")
    for nav in candidatos:
        solo_captura = "headless-shell" in Path(nav).name     # ya es sin ventana: no lleva --headless
        orden = [nav, *(SIN_AISLAR if solo_captura else ["--headless=new"]), "--disable-gpu", "--hide-scrollbars",
                 "--force-device-scale-factor=1", f"--window-size={ANCHO},{ALTO}", "--virtual-time-budget=3000",
                 f"--screenshot={png}", pagina.as_uri()]
        Path(png).unlink(missing_ok=True)
        try:
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as perfil:
                subprocess.run(orden[:1] + [f"--user-data-dir={perfil}"] + orden[1:], check=True, capture_output=True,
                               timeout=60)
            if Path(png).exists():
                return nav
        except (subprocess.TimeoutExpired, subprocess.CalledProcessError) as e:
            print(f"Aviso: {Path(nav).name} no pudo capturar la firma ({type(e).__name__}); pruebo con otro navegador.")
    sys.exit("Ningún navegador pudo capturar la firma. Indica uno que funcione en la variable de entorno NAVEGADOR.")


def logo_entero(ruta):
    """Devuelve cualquier logo listo para la zona blanca, sin separarlo en piezas, y su color más característico."""
    try:
        logo = Image.open(ruta).convert("RGBA")
    except FileNotFoundError:
        sys.exit(f"No encontré el logo: {ruta}")
    except UnidentifiedImageError:
        sys.exit("No pude leer el logo. Guárdalo como PNG o JPG y prueba de nuevo.")
    logo = Image.alpha_composite(Image.new("RGBA", logo.size, "white"), logo).convert("RGB")
    visible = 255 - np.array(logo, dtype=int).min(axis=-1) > 12
    if not visible.any():
        sys.exit("El logo no se ve sobre fondo blanco. Usa su versión a color o en negro.")
    ys, xs = np.nonzero(visible)
    logo = logo.crop((int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1))
    escala = min(ANCHO_LOGO / logo.width, AREA_H / logo.height)
    if escala > 1.5:
        print(f"Aviso: el logo es pequeño ({logo.width} x {logo.height} px) y puede verse borroso. Usa uno de {ANCHO_LOGO} px o más.")
    px = np.array(logo).reshape(-1, 3).astype(int)
    vivos = px[(px.max(1) - px.min(1) > 60) & (px.min(1) < 200)]      # sin blancos, grises ni negros
    vivos = vivos if len(vivos) > len(px) * .002 else px[px.max(1) < 200]
    vivos = vivos if len(vivos) else px
    grupos, cuantos = np.unique(vivos // 32, axis=0, return_counts=True)
    acento = np.median(vivos[(vivos // 32 == grupos[cuantos.argmax()]).all(1)], axis=0)
    logo = logo.resize((max(round(logo.width * escala), 1), max(round(logo.height * escala), 1)), Image.LANCZOS)
    return {"imagen": np.array(logo, dtype=np.float32), "acento": tuple(acento)}


def separar_logo(ruta):
    """Devuelve el logo ya escalado y sus piezas, clasificadas por color: texto, acento (arco y punto) y gris."""
    logo = Image.open(ruta).convert("RGBA")
    logo = logo.crop(logo.getchannel("A").getbbox())
    alto = round(logo.height * ANCHO_LOGO / logo.width)
    assert alto <= AREA_H, f"el logo queda de {alto} px de alto y la zona tiene {AREA_H}"
    logo = logo.resize((ANCHO_LOGO, alto), Image.LANCZOS)
    color_px = np.array(logo.convert("RGB"), dtype=np.float32)
    alfa = np.array(logo.getchannel("A"), dtype=np.float32) / 255
    solidos = alfa > .6
    cv2.setRNGSeed(7)   # mismo resultado en cada ejecución
    _, _, centros_k = cv2.kmeans(color_px[solidos], 3, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 40, .5), 5,
                                 cv2.KMEANS_PP_CENTERS)
    clase = np.linalg.norm(color_px[..., None, :] - centros_k[None, None], axis=-1).argmin(-1)   # también los bordes suaves
    gris = int(centros_k.min(axis=1).argmax())                                                    # el gris es el más claro
    marcas = np.zeros(alfa.shape, dtype=np.int32)
    piezas, sig = {}, 1
    for k in range(3):
        n, m, st, ce = cv2.connectedComponentsWithStats(((alfa > .08) & (clase == k)).astype(np.uint8), connectivity=8)
        for i in range(1, n):
            if st[i, cv2.CC_STAT_AREA] > 8:
                marcas[m == i] = sig
                piezas[sig] = {"clase": k, "area": int(st[i, cv2.CC_STAT_AREA]),
                               "caja": int(st[i, cv2.CC_STAT_WIDTH] * st[i, cv2.CC_STAT_HEIGHT]),
                               "cx": float(ce[i][0]), "cy": float(ce[i][1])}
                sig += 1
    for i, p in piezas.items():
        px = color_px[(marcas == i) & solidos]
        p["color"] = np.median(px, axis=0) if len(px) else centros_k[p["clase"]]
    arco = max((i for i in piezas if piezas[i]["clase"] != gris), key=lambda i: piezas[i]["caja"])
    acento = piezas[arco]["clase"]
    de_acento = [i for i in piezas if piezas[i]["clase"] == acento and i != arco and piezas[i]["area"] > 60]
    punto = min(de_acento, key=lambda i: piezas[i]["cy"]) if de_acento else None
    extra = [i for i in piezas if piezas[i]["clase"] == acento and i not in (arco, punto)]
    grupo = sorted((i for i in piezas if piezas[i]["clase"] == gris), key=lambda i: piezas[i]["cx"])
    texto = [i for i in piezas if piezas[i]["clase"] not in (gris, acento)]
    # Renglones del texto: se cortan en el mayor salto vertical entre letras grandes.
    grandes = sorted(piezas[i]["cy"] for i in texto if piezas[i]["area"] > 60)
    saltos = [(b - a, (a + b) / 2) for a, b in zip(grandes, grandes[1:])]
    corte = max(saltos)[1] if saltos and max(saltos)[0] > alto * .12 else alto
    fila1 = sorted((i for i in texto if piezas[i]["cy"] < corte), key=lambda i: piezas[i]["cx"])
    fila2 = sorted((i for i in texto if piezas[i]["cy"] >= corte), key=lambda i: piezas[i]["cx"])
    if len(fila1) < 2 or len(fila2) < 2:     # un punto de la «i» suelto no es un renglón
        fila1, fila2 = sorted(texto, key=lambda i: piezas[i]["cx"]), []
    assert len(texto) >= 3 and grupo, f"el logo no se separó bien: {len(texto)} letras y {len(grupo)} piezas grises"
    return {"alto": alto, "alfa": alfa, "marcas": marcas, "piezas": piezas, "arco": arco, "punto": punto, "extra": extra,
            "fila1": fila1, "fila2": fila2, "grupo": grupo, "acento": tuple(piezas[arco]["color"])}


def suave(t):
    t = min(max(t, 0), 1)
    return t * t * (3 - 2 * t)


def leer_base(base_png):
    base = np.array(Image.open(base_png).convert("RGB"), dtype=np.float32)
    assert base.shape[:2] == (ALTO, ANCHO), f"la captura mide {base.shape[1]} x {base.shape[0]}; debe medir {ANCHO} x {ALTO}"
    return base


def animar_entero(base_png, L):
    """Para cualquier logo: aparece de izquierda a derecha con un borde suave. Devuelve lo mismo que animar()."""
    base, logo = leer_base(base_png), L["imagen"]
    alto, ancho = logo.shape[:2]
    ox, oy = AREA_X + (AREA_W - ancho) // 2, AREA_Y + (AREA_H - alto) // 2
    BORDE, DURA = 90, 1.3
    xs = np.arange(ancho)

    def cuadro(t, brillo=0.0):
        arr = base.copy()
        frente = suave(1 if t is None else t / DURA) * (ancho + BORDE)
        a = np.clip((frente - xs) / BORDE, 0, 1)[None, :, None]
        region = arr[oy:oy + alto, ox:ox + ancho]
        region[...] = region * (1 - a) + logo * a
        return Image.fromarray(np.round(arr).astype(np.uint8))

    return montar(cuadro, DURA + .1)


def animar(base_png, L, halo_rgb):
    """Devuelve los fotogramas a tamaño de dibujo (1000 x 290) y sus duraciones en milisegundos."""
    base = leer_base(base_png)
    alto, alfa, marcas, P, arco = L["alto"], L["alfa"], L["marcas"], L["piezas"], L["arco"]
    ox, oy = AREA_X + (AREA_W - ANCHO_LOGO) // 2, AREA_Y + (AREA_H - alto) // 2
    tinte = np.array(halo_rgb, dtype=np.float32)

    # El arco se dibuja barriendo su ángulo. Parte en un extremo del arco: el final del mayor hueco angular.
    ys, xs = np.nonzero(marcas == arco)
    cx, cy, c0 = np.linalg.lstsq(np.c_[2 * xs, 2 * ys, np.ones(len(xs))], xs ** 2 + ys ** 2, rcond=None)[0]
    radio = math.sqrt(max(c0 + cx * cx + cy * cy, 1))
    yy, xx = np.indices(alfa.shape)
    angulo = np.arctan2(yy - cy, xx - cx) % (math.pi * 2)
    del_arco = np.sort(angulo[ys, xs])
    huecos = np.diff(np.r_[del_arco, del_arco[0] + math.pi * 2])
    inicio = del_arco[(huecos.argmax() + 1) % len(del_arco)]
    ang_rel = (angulo - inicio) % (math.pi * 2)
    fin = ang_rel[marcas == arco].max()

    M = 30   # halo del arco para el pulso, en una zona mayor que el logo
    halo = np.zeros((alto + 2 * M, ANCHO_LOGO + 2 * M), dtype=np.float32)
    halo[M:M + alto, M:M + ANCHO_LOGO] = alfa * (marcas == arco)
    halo = cv2.GaussianBlur(halo, (0, 0), 9)
    halo = np.clip(halo / halo.max() * 1.2, 0, 1)

    # Ritmo de Grupotech para todas las marcas. Un anillo más grande barre un poco más lento, para que la punta avance
    # a la misma velocidad, y las letras de cada renglón se reparten en una ventana fija, sin importar cuántas sean.
    esc_t = min(max(radio / RADIO_REF, 1), 1.3)
    barrido_dur = BARRIDO_REF * esc_t

    def paso(n, ventana, minimo, maximo):
        return min(max(ventana / max(n - 1, 1), minimo), maximo)

    ritmo = {"fila1": (.75, paso(len(L["fila1"]), .72, .09, .14), 10),
             "fila2": (1.15, paso(len(L["fila2"]), .6, .06, .09), 8),
             "grupo": (1.75, paso(len(L["grupo"]), .29, .018, .03), 0),
             "extra": (1.0 * esc_t, .1, 0)}
    APARECE, PUNTO = .35, .3
    termina = max([barrido_dur, 1.05 * esc_t + PUNTO] +
                  [t0 + (len(L[f]) - 1) * p + APARECE for f, (t0, p, _) in ritmo.items() if L[f]])
    total = termina + .1     # un respiro con el logo completo antes de volver a empezar

    def cuadro(t, brillo=0.0):
        """t en segundos desde que empieza el armado; None = logo completo. brillo de 0 a 1 = pulso del arco."""
        capas = []

        def agrega(i, v=1.0, sube=0.0, esc=1.0):
            m = (alfa * (marcas == i)).astype(np.float32)
            T = np.float32([[esc, 0, P[i]["cx"] * (1 - esc)], [0, esc, P[i]["cy"] * (1 - esc) + sube]])
            capas.append((cv2.warpAffine(m, T, m.shape[::-1]) * v, P[i]["color"]))

        if t is None:
            for i in P:
                agrega(i)
        else:
            barrido = suave(t / barrido_dur) * fin
            capas.append((alfa * (marcas == arco) * np.clip((barrido - ang_rel) / .05 + 1, 0, 1), P[arco]["color"]))

            for f, (t0, p, sube) in ritmo.items():
                for k, i in enumerate(L[f]):
                    v = suave((t - t0 - k * p) / APARECE)
                    if v > 0:
                        agrega(i, v, (1 - v) * sube)
            v = suave((t - 1.05 * esc_t) / PUNTO)
            if v > 0 and L["punto"]:
                agrega(L["punto"], v, esc=v + .35 * math.sin(v * math.pi))

        arr = base.copy()
        h = halo * brillo
        zona = arr[oy - M:oy - M + halo.shape[0], ox - M:ox - M + halo.shape[1]]
        zona[...] = zona * (1 - h[..., None]) + tinte * h[..., None]
        region = arr[oy:oy + alto, ox:ox + ANCHO_LOGO]
        for a, c in capas:
            a = np.clip(a, 0, 1)[..., None]
            region[...] = region * (1 - a) + c * a
        return Image.fromarray(np.round(arr).astype(np.uint8))

    return montar(cuadro, total)


def montar(cuadro, total):
    """Ordena los cuadros: logo completo, pausa, desvanecimiento y armado. cuadro(None) trae el logo entero; cuadro(-1), nada."""
    fotogramas, duraciones = [cuadro(None)], [200]
    PULSO = 13   # pausa de 1,5 s en total: primer cuadro y pulso
    for k in range(1, PULSO + 1):
        fotogramas.append(cuadro(None, .9 * math.sin(math.pi * k / (PULSO + 1)) ** 2))
        duraciones.append(100)
    completo, vacio = np.array(fotogramas[0], dtype=np.float32), np.array(cuadro(-1), dtype=np.float32)
    for k in range(1, 5):
        fotogramas.append(Image.fromarray((completo * (1 - k / 4) + vacio * k / 4).astype(np.uint8)))
        duraciones.append(50)
    fotogramas.append(cuadro(-1))
    duraciones.append(280)
    for k in range(1, math.ceil(total * FPS) + 1):
        fotogramas.append(cuadro(k / FPS))
        duraciones.append(round(1000 / FPS))

    return fotogramas, duraciones


def guardar(fotogramas, duraciones, salida, ancho):
    """Escribe el GIF al ancho pedido y su versión fija en PNG. Devuelve cuadros y KB."""
    alto = round(ALTO * ancho / ANCHO)
    if ancho != ANCHO:
        fotogramas = [f.resize((ancho, alto), Image.LANCZOS) for f in fotogramas]
    gifski, gifsicle = shutil.which("gifski"), shutil.which("gifsicle")
    if gifski and gifsicle:
        # gifski usa una sola velocidad: los tiempos se repiten a 20 cuadros por segundo.
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            lista, acumulado = [], 0
            for f, ms in zip(fotogramas, duraciones):
                acumulado += ms
                while len(lista) * 50 < acumulado:
                    r = d / f"c{len(lista):04d}.png"
                    f.save(r)
                    lista.append(r)
            subprocess.run([gifski, "--fps", "20", "--quality", "90", "--repeat", "0", "-o", str(d / "g.gif"), *map(str, lista)],
                           check=True, capture_output=True)
            subprocess.run([gifsicle, "-O3", str(d / "g.gif"), "-o", str(salida)], check=True, capture_output=True)
    else:
        # Sin gifski: una sola paleta de 256 colores, sacada de un mosaico de 8 cuadros repartidos por toda la animación,
        # para que el pulso y el armado no cambien de color; sin tramado, para que el texto quede limpio.
        muestras = fotogramas[::max(len(fotogramas) // 8, 1)][:8]
        mosaico = Image.new("RGB", (ancho, alto * len(muestras)))
        for k, f in enumerate(muestras):
            mosaico.paste(f, (0, alto * k))
        paleta = mosaico.quantize(256, method=Image.FASTOCTREE, dither=Image.NONE)   # la más fiel al primer cuadro
        cuant = [f.quantize(palette=paleta, dither=Image.NONE) for f in fotogramas]
        cuant[0].save(salida, save_all=True, append_images=cuant[1:], duration=duraciones, loop=0, optimize=True)
    final = Image.open(salida)
    primero = np.array(final.convert("RGB"), dtype=int)
    assert np.abs(primero - np.array(fotogramas[0], dtype=int)).mean() < 2, "el primer cuadro debe traer el logo completo"
    fotogramas[0].save(Path(salida).with_suffix(".png"))   # imagen fija, por si un cliente de correo no acepta GIF
    return final.n_frames, round(Path(salida).stat().st_size / 1024)


def color(v):
    if not re.fullmatch(r"#[0-9A-Fa-f]{6}", v):
        raise argparse.ArgumentTypeError("debe tener la forma #1B2240")
    return v


def preguntar(o, marcas):
    """Pide los datos que falten. Con Enter se deja vacío un dato opcional."""
    def pide(texto, opcional=False):
        while True:
            v = input(f"{texto}: ").strip().strip("\"'")
            if v or opcional:
                return v
            print("  Este dato es necesario.")

    print("Crea tu firma de correo. Responde y presiona Enter.\n")
    if not o.marca and not o.logo:
        v = pide(f"Logo en PNG o JPG (arrastra el archivo a esta ventana), o una marca guardada ({', '.join(marcas)})")
        if v.lower() in marcas:
            o.marca = v.lower()
        else:
            o.logo = v
    if o.logo:
        o.empresa = o.empresa or pide("Nombre de la empresa")
        o.web = o.web or pide("Sitio web")
    o.nombre = o.nombre or pide("Nombre")
    o.apellido = o.apellido or pide("Apellido")
    o.cargo = o.cargo or pide("Cargo")
    o.correo = o.correo or pide("Correo")
    o.telefono = o.telefono or pide("Teléfono, con el código del país (ejemplo: +56 2 2869 1746)")


def enlace_telefono(telefono, prefijo=""):
    """Número para el enlace tel:. Si no trae «+», se antepone el prefijo del país de la marca, si lo tiene."""
    digitos = "".join(c for c in telefono if c in "0123456789")
    return "+" + digitos if telefono.strip().startswith("+") else f"+{prefijo}{digitos}" if prefijo else digitos


def main():
    marcas = json.loads((AQUI / "marcas.json").read_text(encoding="utf-8"))
    a = argparse.ArgumentParser(description="Crea una firma de correo animada con el logo de tu organización. "
                                            "Sin opciones, pregunta los datos uno por uno.")
    a.add_argument("--marca", choices=sorted(marcas), help="una marca guardada en marcas.json")
    a.add_argument("--logo", help="tu logo en PNG o JPG, si no usas --marca")
    a.add_argument("--empresa", help="nombre de tu empresa, si usas --logo")
    a.add_argument("--nombre")
    a.add_argument("--apellido")
    a.add_argument("--cargo")
    a.add_argument("--correo")
    a.add_argument("--telefono", help="con el código del país: +56 2 2869 1746")
    a.add_argument("--web", help="sitio web; por defecto, el de la marca")
    a.add_argument("--acento", type=color, help="color del arco, como #0E7C66; por defecto sale del logo")
    a.add_argument("--panel", type=color, help="color de fondo de los datos, como #111833; usa uno oscuro")
    a.add_argument("--salida", default=str(AQUI / "salida"), help="carpeta donde quedan los archivos")
    a.add_argument("--ancho", type=int, default=ANCHO_CORREO,
                   help=f"ancho final en píxeles del GIF y el PNG (por defecto {ANCHO_CORREO}, el estándar para correo)")
    a.add_argument("--2x", dest="doble", action="store_true",
                   help="guarda además una copia al doble del ancho, para pantallas de alta densidad")
    o = a.parse_args()
    if not 100 <= o.ancho <= ANCHO:
        a.error(f"--ancho debe estar entre 100 y {ANCHO}")
    if o.marca and o.logo:
        a.error("usa --marca o --logo, no los dos")
    if len(sys.argv) == 1:
        preguntar(o, marcas)
    faltan = [f"--{k}" for k in ("nombre", "apellido", "cargo", "correo", "telefono") if not getattr(o, k)]
    faltan += [] if o.marca or o.logo else ["--marca o --logo"]
    faltan += [f"--{k}" for k in ("empresa", "web") if o.logo and not getattr(o, k)]
    if faltan:
        a.error("falta: " + ", ".join(faltan))

    m = marcas[o.marca] if o.marca else {"nombre": o.empresa, "logo": Path(o.logo).resolve(), "web": o.web, "animacion": "entero"}
    alto_final = round(ALTO * o.ancho / ANCHO)
    web = re.sub(r"^https?://", "", o.web or m["web"]).rstrip("/")
    entero = m.get("animacion") == "entero"
    L = (logo_entero if entero else separar_logo)(AQUI / m["logo"])
    fijo = o.acento or m.get("acento")
    acento = rgb(fijo) if fijo else L["acento"]
    iconos = (not o.acento and m.get("iconos")) or hexa(mezcla(acento, .55))
    halo = rgb(m["halo"]) if m.get("halo") else mezcla(acento, .8)
    persona = f"{o.nombre} {o.apellido}"
    en_archivo = re.sub(r'[\\/:*?"<>|]', "", persona).strip()
    dest = Path(o.salida).resolve()
    dest.mkdir(parents=True, exist_ok=True)

    dominio = web[4:] if web.startswith("www.") else web
    datos = {"PANEL": o.panel or m.get("panel") or "#111833", "ACENTO": hexa(acento), "ICONOS": iconos,
             "NOMBRE": html.escape(o.nombre), "APELLIDO": html.escape(o.apellido), "CARGO": html.escape(o.cargo),
             "CORREO": html.escape(o.correo), "TELEFONO": html.escape(o.telefono),
             "WEB": ("www.<b>%s</b>" % html.escape(dominio)) if web.startswith("www.") else html.escape(web)}
    pagina = (AQUI / "plantilla.html").read_text(encoding="utf-8")
    pagina = re.sub(r"\{\{(\w+)\}\}", lambda x: datos[x[1]], pagina)
    base_png = dest / f"Base de la firma {en_archivo}.png"
    # Junto a fonts/, para que las rutas relativas funcionen, y con nombre propio, para poder crear varias firmas a la vez.
    with tempfile.NamedTemporaryFile("w", dir=AQUI, prefix="_base-", suffix=".html", encoding="utf-8", delete=False) as f:
        f.write(pagina)
    base_html = Path(f.name)
    try:
        capturar(base_html, base_png)
    finally:
        base_html.unlink(missing_ok=True)
    captura = Image.open(base_png)
    if captura.size != (ANCHO, ALTO):        # algunos navegadores agregan o quitan unos píxeles de alto
        captura.crop((0, 0, ANCHO, ALTO)).save(base_png)

    gif = dest / f"Firma de correo {en_archivo}.gif"
    fotogramas, duraciones = animar_entero(base_png, L) if entero else animar(base_png, L, halo)
    cuadros, kb = guardar(fotogramas, duraciones, gif, o.ancho)
    if o.doble:
        guardar(fotogramas, duraciones, gif.with_name(f"{gif.stem} @2x.gif"), min(o.ancho * 2, ANCHO))
    tel = enlace_telefono(o.telefono, m.get("prefijo", ""))
    c_enlace = hexa(acento)
    outlook = dest / f"Firma para copiar en Outlook {en_archivo}.html"
    # El texto alternativo va sin web, correo ni teléfono: algunos clientes de correo rompen la imagen si los trae.
    outlook.write_text(f"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8"><title>Firma para copiar en Outlook</title></head>
<body style="margin:16px;background:#ffffff">
<table cellpadding="0" cellspacing="0" border="0" role="presentation" style="border-collapse:collapse">
  <tr><td><a href="https://{html.escape(web)}" style="text-decoration:none">
    <img src="{html.escape(gif.name)}" width="{o.ancho}" height="{alto_final}" border="0" style="display:block;width:{o.ancho}px;height:{alto_final}px"
         alt="{html.escape(persona)}, {html.escape(o.cargo)}. {html.escape(m['nombre'])}."></a></td></tr>
  <tr><td style="padding-top:8px;font:12px Arial,sans-serif;color:{c_enlace}">
    <a href="mailto:{html.escape(o.correo)}" style="color:{c_enlace};text-decoration:none">{html.escape(o.correo)}</a>
    &nbsp;·&nbsp; <a href="tel:{tel}" style="color:{c_enlace};text-decoration:none">{html.escape(o.telefono)}</a>
    &nbsp;·&nbsp; <a href="https://{html.escape(web)}" style="color:{c_enlace};text-decoration:none">{html.escape(web)}</a>
  </td></tr>
</table>
</body></html>
""", encoding="utf-8")
    print(f"\nLista: {gif}\nPara instalarla, abre: {outlook}\n{o.ancho} x {alto_final} px, {cuadros} cuadros, {kb} KB, acento {hexa(acento)}")


if __name__ == "__main__":
    main()
