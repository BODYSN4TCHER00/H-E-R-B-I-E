# Referencia

Datos exactos para consulta: opciones, teclas, ajustes, parámetros y puntos de entrada.

## 1. Requisitos

| Componente | Requisito |
|---|---|
| Python | ≥ 3.12 (desarrollado con 3.14) |
| Bibliotecas | `pygame-ce` ≥ 2.5, `numpy` ≥ 1.26 |
| Sistema | Linux con PipeWire o PulseAudio; el programa `parec` (lo aporta el cliente de PulseAudio/PipeWire de tu distribución) |
| Desarrollo | `ruff`, `mypy` (extra `dev`) |

El audio solo se usa en modo de escucha: con `--now` y sin `-m` el programa no toca el
micrófono hasta que se pulsa `S` o `M`. Probado en Arch Linux con Hyprland, pygame-ce 2.5.8 y numpy 2.5.5.

## 2. Línea de comandos

`./face.py`, `python -m cara` y el comando `cara` (tras `pip install -e .`) son equivalentes.

| Opción | Tipo · defecto | Descripción |
|---|---|---|
| `-e`, `--expression` | una de las 10 · `neutral` | expresión inicial |
| `-s`, `--scale` | número · `2.0` | tamaño inicial de la ventana (1 = 468 × 135 px) |
| `-a`, `--auto` | bandera | cambiar de expresión automáticamente |
| `-i`, `--interval` | segundos · `4.0` | tiempo entre expresiones con `--auto` |
| `-q`, `--quiet` | bandera | sin movimiento aleatorio de la mirada |
| `--now` | bandera | mostrar la cara de inmediato, sin esperar los dos aplausos |
| `-m`, `--audio` | bandera | con `--now`: empezar escuchando (sin `--now` ya se escucha) |
| `--clap-sensitivity` | número · `1.0` | más de 1 detecta aplausos más suaves (ver [audio-pipeline.md](audio-pipeline.md), sección 8) |
| `--source` | texto · `mic` | `mic`, `system` o un nombre de fuente de `pactl` |
| `--snapshot DIR` | ruta | guardar un PNG por expresión en `DIR` y salir |

**Códigos de salida.** `0`: salida normal, `Ctrl+C`, `--snapshot` correcto. `1`: en modo de
espera, la captura de audio falló (se imprime el motivo y la alternativa `--now`). `2`:
argumentos inválidos (lo emite `argparse`).

**Ejemplos.**

```bash
./face.py                          # espera dos aplausos y abre el panel
./face.py --now                    # abre el panel sin aplausos ni micrófono
./face.py --now -m                 # ... y reaccionando al micrófono
./face.py --source system          # espera y reacciona al audio de los altavoces
./face.py --clap-sensitivity 2     # detecta aplausos más suaves
./face.py -e feliz -s 3 -a -i 3    # empieza en «feliz», ventana 3×, cambia cada 3 s
./face.py --snapshot out -s 1      # una imagen por expresión en ./out
```

## 3. Salida del modo de espera

```
Cara animada · en espera
  ▸ Fuente de audio: micrófono
  ▸ Ruido de fondo calibrado
  ▸ Aplaude dos veces para mostrar la cara · Ctrl+C para salir
  nivel ███░░░░░░░░░░░  -46 dB · aplauso > -31 dB · aplausos 0/2
```

La última línea se reescribe en el sitio con cada lectura (cada 50 ms):

| Campo | Significado |
|---|---|
| `nivel` | pico del último trozo, en dBFS; la barra va de −60 dB (vacía) a 0 dB y cae 3 dB por actualización |
| `aplauso > X dB` | umbral actual del detector; `imposible` si supera el máximo posible (señal saturada) |
| `aplausos N/2` | aplausos contados; el primero caduca a 1 s |

## 4. Teclas de la ventana

| Tecla | Acción |
|---|---|
| `1`–`9`, `0` | elegir expresión (en el orden del catálogo) |
| `Espacio`, `→` / `←` | siguiente / anterior |
| `S` | escuchar sí/no |
| `M` | alternar micrófono ↔ audio del sistema (y empezar a escuchar) |
| `R` | recalibrar el ruido de fondo |
| `A` | ciclo automático sí/no |
| `G` | mirada aleatoria sí/no |
| `F`, `F11` | pantalla completa |
| `Esc`, `Q`, cerrar | cerrar la ventana (con aplausos activos, vuelve a esperar) |

El título de la ventana muestra la expresión y, si hay captura, la fuente.

## 5. `Settings` (`cara/settings.py`)

Dataclass inmutable que desacopla el programa de `argparse`. Se puede construir desde código
sin pasar por la línea de comandos.

| Campo | Tipo | Defecto | Opción equivalente |
|---|---|---|---|
| `expression` | `str` | `"neutral"` | `--expression` |
| `scale` | `float` | `2.0` | `--scale` |
| `auto_cycle` | `bool` | `False` | `--auto` |
| `cycle_seconds` | `float` | `4.0` | `--interval` |
| `calm_gaze` | `bool` | `False` | `--quiet` |
| `wait_for_claps` | `bool` | `True` | negación de `--now` |
| `listen` | `bool` | `False` | `--audio` |
| `clap_sensitivity` | `float` | `1.0` | `--clap-sensitivity` |
| `source` | `str` | `"mic"` | `--source` |

## 6. API pública de cada paquete

| Paquete | Exporta | Uso |
|---|---|---|
| `cara.app` | `launch(settings) -> int` | arrancar el programa completo |
| `cara.audio` | `AudioInput`, `ClapDetector` | escuchar y detectar aplausos |
| `cara.render` | `View` | dibujar un `FaceModel` en una superficie |
| `cara.core` | sin reexportaciones; se importa por módulo | `core.model.FaceModel`, `core.expressions.EXPRESSIONS`, `core.poses.*`, `core.features.AudioFeatures` |

Ejemplo mínimo (sin ventana ni audio):

```python
from cara.core.model import FaceModel
from cara.core.geometry import eye_outline, mouth_line
from cara.core.layout import Side

model = FaceModel("feliz")
model.update(1 / 60)
(left, g_left), (right, g_right) = eye_outline(model, Side.LEFT), eye_outline(model, Side.RIGHT)
line = mouth_line(model, g_left, g_right)       # 61 puntos, o None si no hay boca
```

## 7. Parámetros ajustables

Las constantes con nombre están agrupadas por módulo. Los efectos están explicados en el
documento indicado.

### Audio (`cara/audio/config.py`) → [audio-pipeline.md](audio-pipeline.md)

| Constante | Valor | Unidad |
|---|---|---|
| `SAMPLE_RATE` | 16 000 | Hz |
| `WINDOW` / `HOP` | 1 024 / 256 | muestras |
| `BANDS` | 24 | bandas |
| `FREQ_MIN` / `FREQ_MAX` | 90 / 6 500 | Hz |
| `GATE_DB` | 13 | dB sobre el ruido de fondo |
| `RANGE_DB` | 30 | dB |
| `FLOOR_RISE_DB_PER_S` | 0,25 | dB/s |
| `CALIBRATION_S` | 1,0 | s |

### Analizador y detector

| Constante | Valor | Módulo |
|---|---|---|
| `SILENCE_DB` | −90 | `audio/analyzer.py` |
| `CLIP_PEAK` | 0,98 | `audio/analyzer.py` |
| `RATIO`, `MIN_PEAK`, `JUMP`, `SHARPNESS` | 5,0 · 0,02 · 3,0 · 0,35 | `audio/claps.py` |
| `REFRACTORY`, `MAX_GAP`, `CALIBRATION_FRAMES` | 0,15 s · 1,0 s · 40 | `audio/claps.py` |

### Modelo y geometría → [face-model.md](face-model.md)

| Constante | Valor | Módulo |
|---|---|---|
| `EASE_RATE`, `AUDIO_EASE_RATE` | 11, 40 | `core/model.py` |
| `BLINK_CLOSE`, `MIN_OPENNESS` | 0,93 · 0,07 | `core/geometry/eyes.py` |
| `LEVEL_PULSE`, `BASS_LIFT` | 0,07 · 2,4 | `core/geometry/eyes.py` |
| `MIN_LENGTH`, `MIN_EFFECT`, `EDGE_FLAT` | 0,03 · 0,05 · 0,18 | `core/geometry/mouth.py` |
| `BREATH_RATE`, `TREMOR`, `ZIGZAG_TEETH` | 1,7 · 0,35 · 6 | `core/geometry/mouth.py` |
| `Blink.DURATION`, `SPIKE_KNOTS` | 0,18 s · 16 | `core/behaviors.py` |

### Dibujo y aplicación → [rendering.md](rendering.md)

| Constante | Valor | Módulo |
|---|---|---|
| `SUPERSAMPLE` | 2 | `render/view.py` |
| `MOUTH_WIDTH`, `CORNER_RADIUS` | 3,2 · 26 | `render/theme.py` |
| `RING_RADIUS`, `TONGUE_SCALE` | 14 · 1,5 | `render/face_renderer.py` |
| `FPS` | 60 | `app/window.py` |
| `FLOOR_DB`, `BAR_WIDTH`, `POLL_SECONDS` | −60 · 14 · 0,05 | `app/wake.py` |

### Valores que todavía son literales en el código

No tienen constante con nombre y conviene extraerlos si se van a ajustar a menudo:
los factores de suavizado de bandas (0,65 de ataque y 0,14 de caída) y del suelo
(0,2 en calibración, 0,25 al bajar) y el 0,02 del indicador de saturación en
`audio/analyzer.py`; los multiplicadores de `level` (2,0) y `bass` (1,6) y su número de
bandas (16 y 5); el umbral de aviso de saturación 0,5 en `app/controller.py` y
`app/wake.py`; y las velocidades 6 (mirada) y 18 (voz simulada) en `core/behaviors.py`.
