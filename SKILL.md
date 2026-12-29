---
name: firma-de-correo
description: Genera una firma de correo animada (GIF de 500 x 145) con el logo de cualquier organización, o con las marcas de Grupotech (Cut Security, Aiem, Hazlo y Devits), a partir del nombre, el cargo, el correo y el teléfono de una persona. Úsala cuando alguien pida crear, cambiar, replicar o mejorar una firma de correo, o instalarla en Outlook.
---

# Firma de correo animada

Esta skill crea la firma con un solo comando. El resultado es un GIF: el logo de la marca se arma a la izquierda y los datos de la persona quedan fijos en un panel oscuro a la derecha.

## Qué pedirle a la persona

1. Su logo en PNG o JPG, el nombre de la empresa y el sitio web. Si es de Grupotech, basta la marca: `cutsecurity`, `aiem`, `hazlo` o `devits`.
2. Nombre y apellido, tal como deben verse.
3. Cargo.
4. Correo y teléfono, con el código del país.

No inventes ningún dato. Si falta uno, pregúntalo.

## Cómo se genera

```
pip install -r requirements.txt
python firma.py --logo "mi logo.png" --empresa "Mi Empresa" --web www.miempresa.com --nombre "Ana" --apellido "Pérez" --cargo "Ventas" --correo ana@miempresa.com --telefono "+56 2 2345 6789"
python firma.py --marca aiem --nombre "Ana" --apellido "Pérez" --cargo "Soporte TI" --correo ana@aiem.cl --telefono "22 869 1746"
```

Los archivos quedan en `salida/` (o en la carpeta de `--salida`):

- `Firma de correo <persona>.gif`: la firma animada.
- `Firma de correo <persona>.png`: la misma firma fija, para clientes de correo que no aceptan GIF.
- `Firma para copiar en Outlook <persona>.html`: la firma lista para copiar.
- `Base de la firma <persona>.png`: el fondo sin logo, que sirve para revisar el texto.

Necesita Chrome o Edge instalado. Si no lo encuentra, se indica la ruta en la variable de entorno `NAVEGADOR`. Si el navegador se queda pegado, el guion prueba con el siguiente, incluido el `chrome-headless-shell` de Playwright.
Con `gifski` y `gifsicle` en el PATH el GIF sale más nítido y liviano. Sin ellos el guion usa Pillow y avisa.

## Antes de entregar

1. Abre el GIF y mira el primer cuadro: debe traer el logo completo y todos los datos. Outlook de escritorio antiguo muestra solo ese cuadro.
2. Revisa que el nombre, el cargo y el correo no queden cortados. Los textos largos se achican solos hasta 12 px; si aun así no caben, acorta el cargo.
3. Comprueba que el GIF pese menos de 300 KB.

## Cómo se instala en Outlook

1. Abre `Firma para copiar en Outlook <persona>.html` en el navegador.
2. Selecciona todo (Ctrl+A) y copia (Ctrl+C).
3. En Outlook: Configuración, Cuentas, Firmas. Crea una firma nueva y pega (Ctrl+V).
4. Márcala como predeterminada para mensajes nuevos y para respuestas.
5. Prueba con el botón «Nuevo correo» y envíate un mensaje a una cuenta externa.

Si la imagen no se pega, arrastra el GIF al editor de firmas o usa el botón de imagen.

## Cómo se mejora

| Qué cambiar | Dónde |
|---|---|
| Colores, sitio web o logo de una marca | `marcas.json` |
| Agregar una marca | Una entrada nueva en `marcas.json`, con `"animacion": "entero"`, y su logo en `logos/` |
| Tipografía, tamaños, iconos y forma del panel | `plantilla.html` |
| Tiempos y orden de la animación | Funciones `animar`, `animar_entero` y `montar` en `firma.py` |

Reglas que conviene respetar:

- El primer cuadro siempre trae el logo completo.
- El texto alternativo de la imagen va sin web, correo ni teléfono. Algunos clientes de correo rompen la imagen si los trae.
- La firma se dibuja a 1000 x 290 y se entrega achicada a 500 x 145, lista para el correo. `--ancho` cambia el ancho final y `--2x` guarda además una copia al doble.
- El ritmo de la animación toma como referencia el logo de Grupotech: el arco se barre a la misma velocidad de punta en todas las marcas y las letras de cada renglón se reparten en una ventana fija.
- Con `--logo` o `"animacion": "entero"` sirve cualquier logo que se lea sobre blanco: aparece de izquierda a derecha.
- Sin `"animacion": "entero"`, el logo se arma por piezas y debe tener tres colores: el del texto, el de acento (arco y punto) y el gris de «by Grupotech». El guion separa las piezas por color.
- Si `acento`, `iconos` o `halo` van en `null` en `marcas.json`, el guion los calcula a partir del color del arco del logo.

Después de cada cambio, ejecuta `python probar.py`, regenera las firmas de `ejemplos/` y míralas.
