# -*- coding: utf-8 -*-
"""Comprueba el generador: dos firmas a la vez, una con logo propio y otra con una marca guardada. Uso: python probar.py"""
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

from firma import AQUI, enlace_telefono, logo_entero

assert enlace_telefono("+34 600 000 000") == "+34600000000"
assert enlace_telefono("+56 9 1234 5678", "56") == "+56912345678", "no debe repetir el prefijo"
assert enlace_telefono("22 869 1746", "56") == "+56228691746"
assert enlace_telefono("600 000 000") == "600000000"
r, g, b = logo_entero(AQUI / "logos/ejemplo.png")["acento"]
assert g > r and g > b, "el acento debe salir del verde del logo de ejemplo"

PERSONA = ["--nombre", "Ana", "--apellido", "Pérez Soto", "--cargo", "Ventas"]
CASOS = {"propio": ["--logo", str(AQUI / "logos/ejemplo.png"), "--empresa", "Tu Empresa", "--web", "https://www.example.com/",
                    "--correo", "ana@example.com", "--telefono", "+34 600 000 000"],
         "marca": ["--marca", "hazlo", "--correo", "nombre@hazlo.cl", "--telefono", "22 869 1746"]}
with tempfile.TemporaryDirectory() as d:
    en_curso = {k: subprocess.Popen([sys.executable, "-X", "utf8", str(AQUI / "firma.py"), *PERSONA, *v, "--salida", str(Path(d) / k)])
                for k, v in CASOS.items()}
    for k, p in en_curso.items():
        assert p.wait(120) == 0, f"falló el caso «{k}»"
    paneles = {}
    for k in CASOS:
        with Image.open(Path(d) / k / "Firma de correo Ana Pérez Soto.gif") as gif:
            assert gif.size == (500, 145) and gif.n_frames > 20, (gif.size, gif.n_frames)
            cuadro = np.array(gif.convert("RGB"), dtype=int)
        assert (cuadro[20:125, 17:207] < 200).any(axis=-1).mean() > .02, "el primer cuadro debe traer el logo"
        paneles[k] = cuadro[:, 280:]
        assert (Path(d) / k / "Firma de correo Ana Pérez Soto.gif").stat().st_size < 300 * 1024, "el GIF debe pesar menos de 300 KB"
    assert np.abs(paneles["propio"] - paneles["marca"]).mean() > 1, "dos firmas a la vez no deben mezclar sus datos"
    texto = (Path(d) / "propio" / "Firma para copiar en Outlook Ana Pérez Soto.html").read_text(encoding="utf-8")
    assert "tel:+34600000000" in texto and "https://www.example.com\"" in texto
assert not list(AQUI.glob("_base-*.html")), "quedó un archivo temporal"
print("Todo bien.")
