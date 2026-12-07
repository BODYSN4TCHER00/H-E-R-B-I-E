# Decisiones de diseño

Cada decisión se resume con su contexto, la elección y sus consecuencias, incluidos los
costes. Las alternativas que se citan son las que se consideraron al diseñar, no un estudio
exhaustivo.

## D1. Capas con dependencias solo hacia abajo

- **Contexto.** La primera versión era un único archivo de 658 líneas donde dibujo, audio y
  ventana se mezclaban; una segunda, una carpeta plana de archivos sueltos, seguía sin
  separar responsabilidades.
- **Decisión.** Cuatro capas (`core`, `audio`, `render`, `app`); cada una solo importa las de
  debajo. La regla se hace cumplir con una prueba, no con disciplina.
- **Consecuencias.** `core` se prueba sin pygame, numpy ni dispositivos. A cambio hay más
  piezas de enlace (`Settings`, `AudioFeatures`, el controlador) y un `import` fuera de lugar
  rompe las pruebas.

## D2. Poses inmutables con una mezcla genérica

- **Contexto.** Las expresiones eran diccionarios con claves de texto (`"L.rx"`, `"m.len"`).
- **Decisión.** `EyePose`, `MouthPose` y `Pose` son dataclasses `frozen`; `blend` mezcla
  cualquier estructura de dataclasses y tuplas recursivamente.
- **Consecuencias.** Un nombre mal escrito falla al importar (`TypeError`); un campo nuevo con
  valor por defecto se mezcla y se anima sin más código. El precio es que `blend` se tipa con
  `Any` (mypy no verifica que `a` y `b` sean del mismo tipo) y que todos los campos se
  mezclan de forma lineal, incluso los que no lo piden (`squareness`).

## D3. El audio llega al dominio como `AudioFeatures`

- **Decisión.** El dominio solo conoce una instantánea (`bands`, `level`, `bass`, `active`).
  Quién la produce y cómo es asunto de `cara.audio`.
- **Consecuencias.** Se puede cambiar la fuente de sonido, el análisis o el número de bandas
  sin tocar `core`, y se puede probar el modelo con audio inventado. La interfaz es
  deliberadamente estrecha: un efecto que necesite otro dato exige ampliarla.

## D4. Captura con un subproceso `parec`

- **Contexto.** Hacía falta leer micrófono y audio del sistema en Linux (PipeWire).
- **Decisión.** Lanzar `parec` y leer PCM de su salida, en lugar de una biblioteca de audio
  con extensiones nativas.
- **Consecuencias.** Cero dependencias nativas de Python (solo numpy) y acceso al monitor del
  sistema con un nombre (`@DEFAULT_MONITOR@`). A cambio, el programa solo funciona donde
  exista `parec`, depende de otro proceso, y `stderr` se descarta, lo que dificulta el
  diagnóstico.

## D5. Dos rutas de audio: pico crudo para aplausos, FFT para la cara

- **Decisión.** El detector de aplausos mira el pico de cada trozo de 16 ms; la cara usa un
  análisis espectral con ventana de 64 ms.
- **Consecuencias.** Un aplauso dura decenas de milisegundos: la resolución temporal del
  pico crudo es mayor que la de la ventana de 64 ms. Además el detector no depende de la
  calibración del analizador. El coste es mantener dos estimadores de ruido de fondo.

## D6. Ruido de fondo aprendido por banda, y máximo por banda

- **Decisión.** Cada banda lleva su propio suelo (sube 0,25 dB/s, baja con τ ≈ 56 ms) y su
  valor es el máximo de sus bins, no la media.
- **Consecuencias.** Los niveles se expresan respecto al silencio de cada banda, así que
  funcionan con ganancias distintas sin ajuste manual y un tono puro destaca aunque la banda
  sea ancha. Los sonidos continuos se absorben muy despacio (minutos) y lo que suene durante
  el primer segundo se aprende como silencio; para eso existe la recalibración (`R`).

## D7. Detector de aplausos basado en reglas

- **Decisión.** Cuatro criterios (pico sobre el fondo, salto brusco, agudeza, periodo
  refractario) más una ventana de 1 s para el segundo golpe, en lugar de un clasificador
  entrenado.
- **Consecuencias.** Es pequeño, sin dependencias y cada parámetro se puede interpretar y
  ajustar. No distingue un aplauso de otro transitorio agudo, y los umbrales se fijaron con
  señales sintéticas: faltan datos de micrófono real (ver [README](README.md)).

## D8. Hilos sin cerrojos

- **Decisión.** El hilo de captura escribe el estado del análisis y el principal lo lee sin
  `Lock`; la única primitiva compartida es un `Event`.
- **Consecuencias.** Código simple y sin contención, válido porque la asignación de
  atributos es atómica con el GIL y las listas publicadas no se modifican en sitio
  ([audio-pipeline.md](audio-pipeline.md), sección 9). No es portable a un intérprete sin
  GIL sin revisar esas lecturas.

## D9. Estilo a mano alzada con supermuestreo

- **Decisión.** Los contornos se dibujan como trazos con ruido y semilla renovada cada
  0,14 s; la superficie de trabajo es el doble de la ventana y se reduce con `smoothscale`.
- **Consecuencias.** El dibujo parece hecho a mano y «tiembla» como una animación en
  fotogramas, con bordes suaves aunque `pygame.draw` no suavice. A cambio, el coste de
  dibujo crece con el cuadrado del tamaño de la ventana y la salida depende del generador
  aleatorio global (reproducible solo con `random.seed`).

## D10. Controlador sin pygame y ventana delgada

- **Decisión.** `FaceController` guarda el estado de la sesión (expresión, ciclo, avisos) y no
  importa pygame; `FaceWindow` solo traduce eventos a llamadas.
- **Consecuencias.** La lógica de sesión (selección, ciclo automático, avisos únicos) se
  prueba sin ventana. El título de la ventana y los avisos se obtienen del controlador.

## D11. `Settings` en lugar de pasar `argparse.Namespace`

- **Decisión.** `cli.py` traduce los argumentos a un dataclass inmutable que es lo único que
  recibe el resto del programa.
- **Consecuencias.** El programa se puede arrancar desde código (pruebas, otro lanzador) sin
  simular una línea de comandos, y añadir una opción exige tocar un solo punto de traducción.

## D12. Paquete instalable con `pyproject.toml`

- **Decisión.** Se reemplazó `requirements.txt` por `pyproject.toml` (setuptools), con la
  versión en `cara.__version__`, extras de desarrollo y un script `cara`. `face.py` queda
  como lanzador mínimo.
- **Consecuencias.** `pip install -e .` deja el paquete importable desde cualquier directorio.
  `face.py` depende de un shebang con la ruta de un entorno virtual concreto, por lo que no es
  portable entre máquinas; `python -m cara` sí lo es.

## D13. Pruebas con `unittest`

- **Decisión.** Se usa la biblioteca estándar en lugar de un framework externo.
- **Consecuencias.** Ninguna dependencia de prueba más allá de lo que ya se instala. A cambio
  se renuncia a las facilidades de un framework externo (fixtures, parametrización); las
  pruebas con varios casos recorren una lista dentro de la propia prueba.
