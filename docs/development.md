# Guía de desarrollo

## 1. Entorno

```bash
python -m venv ~/.venvs/face
~/.venvs/face/bin/pip install -e ".[dev]"
```

La instalación editable deja disponibles `python -m cara` y el comando `cara`. La versión
tiene una única fuente, `cara.__version__` (`pyproject.toml` la lee con `dynamic`).

## 2. Controles de calidad

Todos deben pasar antes de dar un cambio por bueno:

| Comando | Qué comprueba |
|---|---|
| `python -m unittest` | las 64 pruebas |
| `ruff check .` | estilo, imports ordenados, nombres, sintaxis moderna, simplificaciones y **docstrings obligatorios** |
| `mypy` | tipos en modo estricto sobre `cara/` |

Configuración (en `pyproject.toml`):

- **ruff**: línea de 120 caracteres, destino Python 3.12, reglas `E W F I N UP B SIM C4 D1`.
  Se ignoran `D105` y `D107` (docstrings en métodos mágicos y `__init__`) y `C408` (el
  catálogo usa `dict(lid=0.2)` a propósito). En `tests/` no se exigen docstrings; en
  `cara/*/__init__.py` se permiten reexportaciones (`F401`).
- **mypy**: `strict = true`, solo sobre `cara/`. `pygame` no trae tipos, por lo que se
  ignoran sus imports faltantes.

## 3. Pruebas

Se usa `unittest` de la biblioteca estándar; no hay dependencias de prueba adicionales. La
carpeta `tests/` replica la estructura de `cara/`.

| Carpeta | Archivo | Pruebas | Qué cubre |
|---|---|---|---|
| `core/` | `test_poses.py` | 6 | mezcla, inmutabilidad, acceso por lado |
| | `test_expressions.py` | 4 | catálogo, orden, `build`, error por nombre mal escrito |
| | `test_model.py` | 5 | convergencia, gradualidad, expresión desconocida, audio |
| | `test_geometry.py` | 7 | contornos completos, simetría, boca oculta/visible, efecto del audio |
| `audio/` | `test_analyzer.py` | 7 | silencio, tonos grave y agudo en su banda, regreso al silencio, saturación, normalización, reinicio |
| | `test_claps.py` | 9 | dos aplausos, uno solo, aplausos muy separados, golpes sordos, ruido fuerte sostenido, sala ruidosa, sensibilidad, calibración, reinicio |
| `render/` | `test_render.py` | 5 | cada expresión dibuja, cambio de tamaño, panel, `mix`, imágenes |
| `app/` | `test_cli.py` | 4 | valores por defecto, `--now`, traducción de opciones a `Settings`, expresión desconocida |
| | `test_controller.py` | 10 | expresión inicial, vuelta en los extremos, selección, escucha y fuente, título, ciclo automático, avisos únicos, recalibración |
| | `test_wake.py` | 3 | dos aplausos y estado, fallo de audio, entrada saturada |
| raíz | `test_architecture.py` | 4 | reglas de arquitectura (sección 4) |

**Dobles de prueba** (`tests/fakes.py`):

- `FakeAudio` sustituye a `AudioInput` sin dispositivos. Puede reproducir una señal sintética
  a ritmo real (en un hilo, trozo a trozo) para probar el flujo de espera de extremo a
  extremo.
- `two_claps()` genera ruido de fondo y dos ráfagas de ruido de 0,3 s que decaen con
  τ = 15 ms.

**Técnicas.**

- *Tiempo inyectable*: `ClapDetector` acepta `clock` y `feed(..., now=)`, de modo que las
  pruebas simulan segundos sin esperar.
- *Sin pantalla*: las pruebas de render fijan `SDL_VIDEODRIVER=dummy` antes de importar pygame.
- *Señales sintéticas*: el analizador se prueba con silencio, tonos puros y ruido generados
  con `numpy`.

## 4. Reglas de arquitectura (`tests/test_architecture.py`)

El proyecto hace cumplir sus propias reglas leyendo el AST de cada archivo:

| Prueba | Regla |
|---|---|
| Capas e imports | `core` solo importa `core`; `audio` → `core`, `numpy`; `render` → `core`, `pygame`; `app` puede importar todas las capas y `pygame`; `settings` no importa nada del proyecto. Toda otra librería externa es un error. |
| Nada importa `app` | `core`, `audio` y `render` no pueden depender de `app`. |
| Documentación | todo módulo, clase y función pública tiene docstring. |
| Tamaño | ningún archivo de `cara/` ni de `tests/` supera 300 líneas. |

`cli.py`, `__init__.py` y `__main__.py` están exentos de la regla de capas porque unen todo.

## 5. Convenciones

- **Idioma**: docstrings, comentarios y documentación en español; identificadores en inglés.
- **Docstrings**: estilo Google (`Args`, `Returns`, `Attributes`). Los atributos públicos de
  una clase se documentan en su docstring.
- **Tipos**: anotaciones en toda la API; `mypy --strict` debe pasar.
- **Constantes**: los números con significado van en una constante con nombre y un comentario
  con su unidad (ver «literales pendientes» en [reference.md](reference.md)).
- **Tamaño**: máximo 300 líneas por archivo; al crecer, se divide por responsabilidad. El
  mayor tiene 105.
- **Inmutabilidad**: los modelos de datos del dominio son `frozen=True, slots=True`.

## 6. Procedimientos

### Añadir una expresión
1. Agrega una entrada a `EXPRESSIONS` en `core/expressions.py` con `build(...)`.
2. Verifica con `./face.py --snapshot /tmp/caras -s 1` y revisa el PNG.
3. Ajusta las pruebas que dependan del número de expresiones (`test_expressions.py`); las
   diez primeras reciben tecla automáticamente (`1`–`9`, `0`).

### Añadir un rasgo a los ojos o a la boca
1. Añade el campo con **valor por defecto** a `EyePose` o `MouthPose` (`core/poses.py`) y
   documéntalo en el docstring de la clase.
2. Úsalo en `core/geometry/eyes.py` o `mouth.py`. La mezcla de poses ya lo cubre.
3. Dale valor en las expresiones que lo necesiten y añade una prueba en `test_geometry.py`.

### Añadir un descriptor de audio
1. Calcúlalo en `audio/analyzer.py` (atributo público con docstring).
2. Añádelo a `AudioFeatures` (`core/features.py`) con valor por defecto, y rellénalo en
   `AudioInput.features()`.
3. Consúmelo en `FaceModel._follow_audio` y úsalo en la geometría.
4. Prueba el cálculo con una señal sintética en `test_analyzer.py`.

### Añadir una fuente de audio
Agrega su nombre y su identificador de `parec` a `SOURCES` (`audio/config.py`). Para una
tecnología distinta de `parec`, escribe otra clase con la interfaz de `ParecCapture`
(`start`, `stop`, `alive`, `error`, y llamar a `on_chunk` con trozos de `HOP` muestras en
[−1, 1]) y úsala en `AudioInput`.

### Cambiar el número de bandas
Cambia `BANDS` en `audio/config.py`. El dominio acepta cualquier número de bandas. Revisa los
rangos fijos de `level` (`BANDS * 2 // 3`) y `bass` (`[:5]`) en `analyzer.py`, que son
relativos al índice y no a la frecuencia.

### Añadir algo que dibujar
Un método en `FaceRenderer` con sus colores en `render/theme.py`; la geometría que dependa del
estado va en `core/geometry/`.

## 7. Diagnóstico

```bash
./face.py --snapshot /tmp/caras -s 1     # un PNG por expresión, sin ventana
./face.py --now -m                       # probar la reacción al micrófono sin aplausos
./face.py --now --source system -m       # probar con la música del sistema
pactl list short sources                 # fuentes disponibles para --source
parec -d @DEFAULT_SOURCE@ --format=s16le --rate=16000 --channels=1 > /dev/null   # ¿captura?
```

Para depurar con una animación reproducible, fija la semilla: `random.seed(1)` antes de crear
el modelo (ver [rendering.md](rendering.md), sección 8).

## 8. Solución de problemas

| Síntoma | Causa probable | Qué hacer |
|---|---|---|
| «⚠ El micrófono está saturado» o umbral `imposible` | ganancia de captura demasiado alta; la señal llega recortada | bajar la ganancia ([audio-pipeline.md](audio-pipeline.md), sección 12) |
| «Audio: no pude lanzar parec» | `parec` no está instalado o no está en el `PATH` | instalar el cliente de PulseAudio/PipeWire |
| «Audio: la captura de audio se cerró» | la fuente no existe o el servidor de sonido se reinició | revisar `pactl list short sources` y relanzar |
| Los aplausos no abren la ventana | calibración en curso, aplauso poco agudo o sensibilidad baja | mirar la línea `nivel`; probar `--clap-sensitivity 2`; se necesita ≈ 1 s de silencio al arrancar |
| La boca no reacciona al sonido | no se está escuchando o el ruido de fondo se aprendió mal | comprobar «escuchando» en el título; `S` para activar; `R` para recalibrar |
| `./face.py: command not found` o falla al ejecutarlo | la primera línea no es un shebang válido (`#!/ruta/al/python`) o apunta a un entorno que no existe | usar `python -m cara` o corregir la primera línea |
| «No available video device» | no hay servidor gráfico | las ventanas necesitan sesión gráfica; solo las pruebas y `--snapshot` usan el controlador `dummy` |

## 9. Publicación

El repositorio no define aún un proceso de publicación ni licencia. El paquete es instalable
(`pip install -e .`) y declara el script `cara`. Antes de distribuirlo hay que decidir una
licencia y subir `cara.__version__`.
