<p align="center"><img src="docs/portada.png" alt="Firma de correo animada para cualquier organización" width="100%"></p>

# Firma de correo animada

Crea una firma de correo profesional y animada con el logo de tu organización. No necesitas saber diseño ni programación: respondes unas preguntas y recibes la firma lista para copiar en Outlook.

Muchas organizaciones no tienen quien les diseñe sus firmas, y cada persona termina armando la suya. Este proyecto comparte el generador que usamos en Grupotech para que cualquiera pueda crear la firma de su equipo, adaptarla a su marca y mejorarla.

<p align="center"><img src="docs/demo-tu-empresa.gif" width="500" alt="Firma animada de una empresa de ejemplo"></p>

## Crea tu firma en Windows, sin comandos

1. Instala [Python](https://www.python.org/downloads/). También necesitas Chrome o Edge.
2. En esta página, presiona **Code** y luego **Download ZIP**. Descomprime el archivo.
3. Abre **Crear mi firma.bat** con doble clic.
4. Arrastra tu logo a la ventana, presiona Enter y responde las preguntas.
5. Se abre la carpeta `salida` con tu firma.

La primera vez se descargan los componentes que faltan y puede tardar unos minutos. Tus datos y tu logo no salen de tu computador.

## Crea tu firma con comandos

Funciona en Windows, Mac y Linux, con Python 3.10 o superior y Chrome o Edge.

```
git clone https://github.com/SICG1/firma-correo-grupotech.git
cd firma-correo-grupotech
pip install -r requirements.txt
python firma.py
```

Sin opciones, el programa pregunta los datos. También puedes entregarlos en una sola línea:

```
python firma.py --logo "mi logo.png" --empresa "Mi Empresa" --web www.miempresa.com --nombre "Ana" --apellido "Pérez" --cargo "Ventas" --correo ana@miempresa.com --telefono "+56 2 2345 6789"
```

En la carpeta `salida` quedan:

| Archivo | Para qué sirve |
|---|---|
| `Firma para copiar en Outlook <persona>.html` | La firma lista para copiar y pegar |
| `Firma de correo <persona>.gif` | La firma animada |
| `Firma de correo <persona>.png` | La misma firma, fija |
| `Base de la firma <persona>.png` | El fondo sin logo, para revisar los datos |

## Instala la firma en Outlook

1. Abre `Firma para copiar en Outlook <persona>.html` en el navegador.
2. Selecciona todo (Ctrl+A) y copia (Ctrl+C).
3. En Outlook, entra a Configuración, Cuentas, Firmas. Crea una firma nueva y pega (Ctrl+V).
4. Márcala como predeterminada y prueba con un correo nuevo.

Si la imagen no se pega, arrastra el GIF al editor de firmas.

## Adáptala a tu organización

El color del arco sale solo de tu logo. Usa un logo que se lea bien sobre fondo blanco, de 330 px de ancho o más.

| Opción | Qué cambia |
|---|---|
| `--acento "#0E7C66"` | El color del arco, los iconos y los enlaces |
| `--panel "#111833"` | El fondo de los datos. Usa un color oscuro, porque la letra es blanca |
| `--ancho 600` | El ancho final, entre 100 y 1000 px. El alto se ajusta solo |
| `--2x` | Guarda además una copia al doble de resolución |

### Guarda tu marca para todo el equipo

Copia tu logo en `logos/` y agrega tu marca en `marcas.json`:

```json
"miempresa": {"nombre": "Mi Empresa", "logo": "logos/miempresa.png", "web": "www.miempresa.com", "prefijo": "56", "animacion": "entero"}
```

Desde entonces basta con `--marca miempresa` y los datos de cada persona. `prefijo` es el código del país y se usa cuando el teléfono no lo trae.

### Cambia el diseño

| Qué cambiar | Dónde |
|---|---|
| Colores, sitio web o logo de una marca | `marcas.json` |
| Letra, tamaños, iconos y forma del panel | `plantilla.html` |
| Tiempos y orden de la animación | `firma.py` |

Después de un cambio, ejecuta `python probar.py`. Crea dos firmas y revisa su tamaño, su peso y sus datos.

## Cómo lo hacemos en Grupotech

Las cuatro empresas del grupo comparten el mismo diseño, y cada una mantiene su logo y su color. En estas marcas el logo se arma pieza por pieza: primero el arco, después las letras.

| Cut Security | Aiem |
|---|---|
| <img src="docs/demo-cutsecurity.gif" width="400" alt="Firma de Cut Security"> | <img src="docs/demo-aiem.gif" width="400" alt="Firma de Aiem"> |
| **Hazlo** | **Devits** |
| <img src="docs/demo-hazlo.gif" width="400" alt="Firma de Hazlo"> | <img src="docs/demo-devits.gif" width="400" alt="Firma de Devits"> |

Aprendimos tres cosas que conviene mantener:

- **El primer cuadro trae la firma completa.** Algunas versiones de Outlook de escritorio muestran solo ese cuadro.
- **El correo, el teléfono y el sitio web van también como texto.** Así se pueden copiar y abrir aunque la imagen esté bloqueada.
- **El archivo pesa poco.** Los ejemplos pesan entre 48 y 107 KB.

## Si algo falla

| Problema | Solución |
|---|---|
| No encuentra Chrome ni Edge | Indica la ruta del navegador en la variable de entorno `NAVEGADOR` |
| El navegador se queda pegado (pasa en algunos servidores Linux) | El programa prueba solo con el siguiente. Puedes agregar uno de respaldo con `pip install playwright` y `python -m playwright install --only-shell chromium` |
| El GIF se ve poco nítido | Instala `gifski` y `gifsicle`. Son opcionales: el programa los usa si los encuentra |
| Un nombre o cargo muy largo | La letra se achica sola. Si aun así no cabe, acorta el cargo |

## Quiénes lo hacen

| | Persona | Aporte |
|---|---|---|
| <img src="https://github.com/SICG1.png?size=80" width="48" alt=""> | [Sebastián Cifuentes](https://github.com/SICG1) | Autor. Generador, diseño y mantención |
| <img src="https://github.com/AlexisJesus.png?size=80" width="48" alt=""> | [Alexis Jesús](https://github.com/AlexisJesus) | Ritmo de la animación, tamaño listo para el correo, paleta de color y cambio automático de navegador ([aporte n.º 1](https://github.com/SICG1/firma-correo-grupotech/pull/1)) |

¿Quieres sumarte? Cuéntanos tu idea en [Issues](https://github.com/SICG1/firma-correo-grupotech/issues) o envía un *pull request*. Agrega una captura del resultado y ejecuta antes `python probar.py`.

## Licencia

El código tiene [licencia MIT](LICENSE): puedes usarlo, cambiarlo y compartirlo, también en tu empresa. Solo debes conservar el aviso de autoría.

**La licencia no cubre los logos.** Los logos y nombres de Cut Security, Aiem, Hazlo, Devits y Grupotech pertenecen a Grupotech, incluidas las imágenes de `docs/` y `ejemplos/` que los muestran. Están aquí solo como ejemplo: usa siempre los de tu organización.

Las tipografías Sora e Inter tienen licencia SIL Open Font. Su texto está en `fonts/`.

Si usas Claude, `SKILL.md` trae las instrucciones para pedir la firma en una conversación. Copia esta carpeta en `~/.claude/skills/firma-de-correo/`.
