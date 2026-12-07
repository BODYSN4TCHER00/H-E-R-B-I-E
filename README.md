# Cara animada

Un panel negro con dos ojos naranjas y una línea-boca entre ellos. Cambia de
expresión con transiciones suaves, parpadea, mueve la mirada y reacciona al
sonido: la boca se anima con las frecuencias que escucha. Se activa con
**dos aplausos**.

## Instalación

```bash
python -m venv ~/.venvs/face
~/.venvs/face/bin/pip install -e ".[dev]"
```

Requiere Python 3.12 o superior. Para escuchar audio hace falta `parec`, que
viene con PipeWire/PulseAudio.

## Uso

Al ejecutarlo, la cara **no aparece de inmediato**: el programa escucha el
micrófono, muestra su estado en la terminal y espera dos aplausos para abrir
el panel. Al cerrar la ventana vuelve a esperar; `Ctrl+C` lo termina.

```
Cara animada · en espera
  ▸ Fuente de audio: micrófono
  ▸ Ruido de fondo calibrado
  ▸ Aplaude dos veces para mostrar la cara · Ctrl+C para salir
  nivel ███░░░░░░░░░░░  -46 dB · aplauso > -31 dB · aplausos 0/2
```

La última línea se actualiza en vivo: el nivel que oye, el volumen que debe
superar un aplauso y cuántos lleva contados.

```bash
./face.py                          # espera dos aplausos y abre el panel
./face.py --now                    # abre el panel de inmediato, sin aplausos
./face.py --now -m                 # ... y escuchando el micrófono
./face.py --clap-sensitivity 2     # detecta aplausos más suaves
./face.py --source system          # escucha lo que suena en tus altavoces
./face.py -e feliz -s 3            # empieza en "feliz", ventana 3× más grande
./face.py -a -i 3                  # cambia de expresión sola cada 3 s
./face.py --help                   # todas las opciones
```

`./face.py`, `python -m cara` y el comando `cara` (tras instalar) son
equivalentes. `face.py` usa el Python del entorno virtual indicado en su
primera línea; si lo creaste en otra ruta, cámbiala.

## Teclas

| Tecla | Acción |
|---|---|
| `1`–`9`, `0` | elegir expresión |
| `Espacio` / `→` / `←` | siguiente / anterior |
| `S` | escuchar sí/no |
| `M` | micrófono ↔ audio del sistema |
| `R` | recalibrar el ruido de fondo |
| `A` | ciclo automático |
| `G` | mirada aleatoria sí/no |
| `F` / `F11` | pantalla completa |
| `Esc` / `Q` | cerrar la ventana |

Expresiones: neutral, calma, hablando, esceptico, plano, muerto, feliz, triste,
enojado, sorprendido.

## Estructura

```
cara/
├── core/      dominio puro: poses, expresiones, comportamientos, geometría
├── audio/     entrada de sonido: captura, frecuencias, aplausos
├── render/    dibujo con pygame
├── app/       ventana, modo espera y arranque
├── settings.py   opciones de una ejecución
└── cli.py        línea de comandos
```

Las dependencias van de arriba hacia abajo y una prueba lo comprueba. El
detalle, los flujos de datos y cómo extender el proyecto están en
[docs/architecture.md](docs/architecture.md).

## Documentación

La documentación técnica está en [docs/](docs/README.md):

| Documento | Contenido |
|---|---|
| [architecture.md](docs/architecture.md) | capas, regla de dependencias, flujo de un fotograma |
| [audio-pipeline.md](docs/audio-pipeline.md) | captura, FFT, ruido de fondo, detector de aplausos |
| [face-model.md](docs/face-model.md) | poses, expresiones, comportamientos y geometría |
| [rendering.md](docs/rendering.md) | supermuestreo, trazo a mano alzada, paleta |
| [reference.md](docs/reference.md) | opciones, teclas, ajustes y constantes |
| [development.md](docs/development.md) | entorno, pruebas, procedimientos y diagnóstico |
| [decisions.md](docs/decisions.md) | decisiones de diseño y sus consecuencias |

## Añadir una expresión

En `cara/core/expressions.py`, agrega una entrada a `EXPRESSIONS`; solo hay
que indicar lo que cambia respecto a los valores por defecto:

```python
"guiño": build(right=dict(openness=0.07), mouth=dict(curve=10, dip=0)),
```

Aparece sola en el teclado (las diez primeras) y en `--expression`. Un nombre
de parámetro mal escrito falla al importar.

## Desarrollo

```bash
~/.venvs/face/bin/python -m unittest      # pruebas
~/.venvs/face/bin/ruff check .            # estilo y docstrings
~/.venvs/face/bin/mypy                    # tipos (modo estricto)
./face.py --snapshot /tmp/caras -s 1      # un PNG por expresión, sin ventana
```

## Si el micrófono se ve saturado

La pantalla de espera avisa cuando la señal llega recortada: en ese estado no
se distinguen aplausos ni frecuencias. Baja la ganancia:

```bash
amixer -c 0 sset 'Internal Mic Boost' 1
amixer -c 0 sset 'Capture' 40%
```
