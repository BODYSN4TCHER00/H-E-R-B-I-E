# Canal de audio

Especificación del paquete `cara.audio`: cómo el sonido se convierte en los números que
consume la cara (`AudioFeatures`) y en la señal de activación por doble aplauso.

- Código: `cara/audio/` · Pruebas: `tests/audio/` · Parámetros: `cara/audio/config.py`
- Dependencias: `cara.core` (solo el contrato `AudioFeatures`) y `numpy`.

## 1. Visión general

```
 PipeWire / PulseAudio
        │  PCM s16le, mono, 16 kHz
        ▼
 ParecCapture ── hilo de captura ── trozos de HOP = 256 muestras (16 ms)
        │
        ▼
 AudioInput._on_chunk
        ├──► listeners ──► ClapDetector.feed(trozo)            (modo espera)
        └──► ventana deslizante de WINDOW = 1024 muestras (64 ms)
                      ▼
               SpectrumAnalyzer.process
                      ▼
          bands[24] · level · bass · clipping
                      ▼                       (hilo principal, 60 FPS)
          AudioInput.features() ──► AudioFeatures ──► FaceModel
```

| Magnitud | Valor | Origen |
|---|---|---|
| Frecuencia de muestreo | 16 000 Hz | `SAMPLE_RATE` |
| Trozo (hop) | 256 muestras = 16 ms | `HOP` |
| Ventana de análisis | 1 024 muestras = 64 ms | `WINDOW` |
| Solapamiento entre ventanas | 75 % | 1 − HOP/WINDOW |
| Tasa de análisis | 62,5 Hz | SAMPLE_RATE/HOP |
| Resolución de la FFT | 15,625 Hz por bin (513 bins) | SAMPLE_RATE/WINDOW |
| Rango analizado | 90 – 6 500 Hz (Nyquist: 8 000 Hz) | `FREQ_MIN`, `FREQ_MAX` |

## 2. Adquisición (`capture.py`)

`ParecCapture` lanza un subproceso y lee su salida en un hilo demonio:

```
parec -d <fuente> --format=s16le --rate=16000 --channels=1 --latency-msec=20
```

- **Fuentes** (`config.SOURCES`): `mic` → `@DEFAULT_SOURCE@`; `system` → `@DEFAULT_MONITOR@`
  (lo que suena por los altavoces). Cualquier otro texto se pasa tal cual a `parec`
  (nombres de `pactl list short sources`).
- **Lectura**: bloques de 512 bytes (256 muestras × 2 bytes). Cada bloque se convierte con
  `int16 / 32768`, es decir, a [−1, 1).
- **Errores**: si `parec` no se puede lanzar, `error = "no pude lanzar parec: …"`. Si la
  lectura devuelve menos bytes de los pedidos sin que se haya pedido parar,
  `error = "la captura de audio se cerró"`. `stderr` de `parec` se descarta; para
  diagnosticar hay que ejecutarlo a mano (ver [development.md](development.md)).
- **Parada**: se activa un `Event`, se mata el subproceso y se suelta el hilo.

## 3. Ventaneo (`input.py`)

`AudioInput._on_chunk` mantiene un búfer de 1 024 muestras. Con cada trozo lo desplaza
256 muestras (`np.roll`) y escribe el trozo nuevo al final. Los tres primeros trozos tras
un `reset()` se descartan, porque el búfer aún contiene ceros; el primer análisis ocurre
con el cuarto.

## 4. Análisis espectral (`analyzer.py`)

Para cada ventana:

1. **Ventana de Hann** y transformada real: `X = |rFFT(x · hann)| / (WINDOW / 4)`.
   La normalización hace que una senoidal de amplitud A dé `X = A` (la ganancia coherente de
   Hann es 0,5 y el espectro es unilateral). **Medido**: una senoidal de 1 kHz y amplitud 1
   da −0,01 dB.
2. **Agrupación en 24 bandas** de ancho logarítmico entre 90 y 6 500 Hz. Los bordes son
   `f_i = 90 · (6500/90)^(i/24)`; cada banda es 1,1952 veces más ancha que la anterior
   (≈ 3,1 semitonos, una tercera menor).
3. **Valor de banda** = máximo de los bins de la banda, en dB:
   `dB_b = 20·log10(max X_k + 1e-7)`, con suelo en −90 dB (`SILENCE_DB`).
   Se usa el máximo y no la media para que un tono puro no se diluya en una banda ancha.

| Banda | Hz | Bins | Banda | Hz | Bins | Banda | Hz | Bins |
|---|---|---|---|---|---|---|---|---|
| 0 | 90–108 | 1 | 8 | 375–448 | 5 | 16 | 1561–1866 | 20 |
| 1 | 108–129 | 2 | 9 | 448–535 | 6 | 17 | 1866–2230 | 23 |
| 2 | 129–154 | 1 | 10 | 535–640 | 6 | 18 | 2230–2665 | 28 |
| 3 | 154–184 | 2 | 11 | 640–765 | 8 | 19 | 2665–3185 | 33 |
| 4 | 184–220 | 3 | 12 | 765–914 | 10 | 20 | 3185–3807 | 40 |
| 5 | 220–262 | 2 | 13 | 914–1093 | 11 | 21 | 3807–4550 | 48 |
| 6 | 262–314 | 4 | 14 | 1093–1306 | 14 | 22 | 4550–5438 | 57 |
| 7 | 314–375 | 3 | 15 | 1306–1561 | 16 | 23 | 5438–6500 | 67 |

*(Datos medidos con `SpectrumAnalyzer`.)* Las bandas graves tienen entre 1 y 3 bins: con
una ventana de 64 ms no se resuelven diferencias menores de 15,6 Hz. Es una limitación de
la resolución elegida, no un error.

## 5. Ruido de fondo adaptativo

Cada banda mantiene su propio suelo `floor_b` (en dB), de modo que el silencio queda quieto
sin importar la ganancia del micrófono.

- **Inicio**: en el primer análisis, `floor = dB`.
- **Calibración** (66 trozos desde el `reset`, ≈ 1,0 s de análisis): el suelo sigue a la
  señal en ambos sentidos, `floor += 0,2 · (dB − floor)`.
- **Régimen normal**:
  - si `dB < floor`: baja deprisa, `floor += 0,25 · (dB − floor)` (τ ≈ 56 ms);
  - si no: sube despacio, `floor += 0,25 dB/s · dt` (0,004 dB por trozo).

Consecuencias: (a) un sonido sostenido tarda minutos en «absorberse» (para pasar de
43 dB a 13 dB sobre el suelo hacen falta ≈ 120 s, **derivado**); (b) lo que suene durante
la calibración se aprende como silencio; (c) la tecla `R` (o `AudioInput.reset`) repite la
calibración.

## 6. Puerta y normalización

```
target_b = clip((dB_b − floor_b − GATE_DB) / RANGE_DB, 0, 1)      GATE_DB = 13, RANGE_DB = 30
```

Una banda vale 0 hasta 13 dB sobre su suelo y llega a 1 a 43 dB sobre él.

## 7. Suavizado y descriptores

Suavizado asimétrico por banda: `s += (target − s) · r`, con `r = 0,65` si el objetivo sube
y `r = 0,14` si baja. Equivale a τ de ataque ≈ 15 ms y de caída ≈ 106 ms (**derivado**).

| Descriptor | Definición | Cobertura |
|---|---|---|
| `bands` | las 24 `s_b`, de 0 a 1 | 90–6 500 Hz |
| `level` | `clip(2 · media(s[0:16]), 0, 1)` | bandas 0–15: 90–1 561 Hz |
| `bass` | `clip(1,6 · media(s[0:5]), 0, 1)` | bandas 0–4: 90–220 Hz |
| `clipping` | media móvil (α = 0,02) de `[max\|x\| del trozo > 0,98]` | 0..1 |

`clipping` supera 0,5 tras ≈ 0,55 s de saturación continua (**derivado**: `ln 0,5 / ln 0,98`
= 34 trozos). La aplicación lo usa como umbral de aviso (`app/controller.py`,
`app/wake.py`).

## 8. Detector de doble aplauso (`claps.py`)

Opera sobre los trozos crudos, sin pasar por la FFT. Por cada trozo:

```
pico        = max |x|
umbral      = max(fondo · RATIO / sensibilidad, MIN_PEAK)
es_golpe    = ¬calibrando
              ∧ pico > umbral                         (1) más fuerte que el fondo
              ∧ pico > JUMP · pico_anterior           (2) llega de golpe
              ∧ ahora − último_golpe > REFRACTORY     (3) no es la cola del anterior
              ∧ agudeza(x) ≥ SHARPNESS                (4) es seco y agudo
si es_golpe: registrar(ahora)

seguir = pico            si calibrando
         min(pico, umbral)   en otro caso
fondo += (seguir − fondo) · (0,15 si seguir < fondo, si no 0,02)
pico_anterior = pico

registrar(t): último_golpe = t
              si primer_aplauso ≠ ∅ ∧ t − primer_aplauso ≤ MAX_GAP → terminado
              si no: primer_aplauso = t
```

| Constante | Valor | Función |
|---|---|---|
| `RATIO` | 5,0 | factor sobre el fondo (se divide entre la sensibilidad) |
| `MIN_PEAK` | 0,02 (−34 dBFS) | volumen absoluto mínimo; **no** depende de la sensibilidad |
| `JUMP` | 3,0 | el pico debe triplicar el del trozo anterior |
| `SHARPNESS` | 0,35 | agudeza mínima |
| `REFRACTORY` | 0,15 s | separación mínima entre dos golpes |
| `MAX_GAP` | 1,0 s | tiempo máximo entre el primer y el segundo aplauso |
| `CALIBRATION_FRAMES` | 40 (640 ms) | trozos iniciales que solo aprenden el fondo |

**Agudeza.** `agudeza = rms(Δx) / rms(x)`, donde `Δx` es la diferencia entre muestras
consecutivas. Para una senoidal de frecuencia f vale `2·sin(π·f/fs)`, de modo que 0,35
equivale a un tono de ≈ 896 Hz (**derivado**). Valores **medidos** con trozos de 256 muestras:

| Señal | Agudeza |
|---|---|
| senoidal 100 Hz | 0,041 |
| senoidal 300 Hz | 0,117 |
| senoidal 900 Hz | 0,350 |
| senoidal 1 000 Hz | 0,389 |
| senoidal 2 000 Hz | 0,764 |
| senoidal 4 000 Hz | 1,414 |
| ruido blanco | 1,389 |

Un golpe sordo se parece a las filas de arriba (contenido grave); un aplauso, a las de abajo.

**Estimador de fondo.** Sube con τ ≈ 0,8 s y baja con τ ≈ 0,1 s (**derivado**). Al seguir
`min(pico, umbral)`, un aplauso nunca arrastra el fondo por encima del umbral.

**Efecto de la sensibilidad** (fondo = 0,01, **derivado** de la fórmula del umbral):

| `--clap-sensitivity` | Razón | Umbral (pico) | dBFS |
|---|---|---|---|
| 0,5 | 10,00 | 0,100 | −20 |
| 1 (por defecto) | 5,00 | 0,050 | −26 |
| 2 | 2,50 | 0,025 | −32 |
| 4 | 1,25 | 0,020 | −34 (lo frena `MIN_PEAK`) |

Por encima de ≈ 2 la sensibilidad deja de bajar el umbral en un entorno silencioso: el
mínimo absoluto de 0,02 manda.

**Temporización.** El segundo aplauso debe llegar entre 0,15 s y 1,0 s después del primero.
Si pasa más de 1,0 s, el primero caduca (`claps` vuelve a 0) y el siguiente cuenta como
primero. Hay 640 ms iniciales de calibración durante los que no se aceptan aplausos.

## 9. Concurrencia

| Hilo | Ejecuta | Escribe |
|---|---|---|
| Captura (demonio) | `_on_chunk`: búfer, `listeners` (`ClapDetector.feed`), `SpectrumAnalyzer.process` | `bands`, `level`, `bass`, `clipping`, estado del detector |
| Principal | modo espera o bucle de la ventana (60 FPS) | solo llama a `reset()`, `start()`, `stop()` |

- La única primitiva de sincronización es `ClapDetector.done` (`threading.Event`).
- El resto de lecturas desde el hilo principal (`features()`, `claps`, `threshold`, `peak`)
  **no usan cerrojos**: dependen de que asignar un atributo es atómico en CPython y de que
  `bands` se sustituye por una lista nueva en cada análisis (nunca se modifica en sitio);
  `features()` la copia a una tupla.
- `reset()` desde el hilo principal puede intercalarse con un análisis en curso; el efecto
  peor es un trozo con el estado anterior.
- `listeners` se recorre sobre una copia (`tuple(...)`), así que añadir o quitar uno mientras
  se captura es seguro.

El diseño **supone el GIL**. En una compilación de Python sin GIL habría que revisar estas
lecturas.

## 10. Latencia

Contribuciones (**estimadas**, sin medir con instrumentos):

| Etapa | Aporte |
|---|---|
| Búfer de `parec` | 20 ms |
| Acumular un trozo | 16 ms |
| Centro de la ventana de Hann | ≈ 32 ms |
| Ataque del suavizado de bandas | τ ≈ 15 ms |
| Suavizado del modelo (`AUDIO_EASE_RATE = 40`) | τ ≈ 25 ms |
| Periodo de fotograma a 60 FPS | ≈ 17 ms |

Para la boca el orden de magnitud es de ≈ 100 ms. El detector de aplausos solo acumula
búfer y trozo (≈ 36 ms), y el modo espera se despierta al instante porque espera sobre el
`Event`.

## 11. Limitaciones conocidas

1. **Solo Linux con PipeWire o PulseAudio** (depende del programa `parec`).
2. **Un solo canal** (mono).
3. **Detección heurística**: reconoce transitorios secos y agudos, no «aplausos» como tal.
   Chasquidos o golpes de objetos duros pueden contar.
4. **Calibración sensible al entorno**: ruido o música durante el primer segundo se aprenden
   como silencio.
5. **Resolución en graves** limitada a 15,6 Hz (sección 4).
6. **Micrófono saturado**: con la señal recortada no hay información útil. Se detecta con
   `clipping` y se avisa en pantalla.
7. **Sin validar con micrófono real** sin saturar (ver [README](README.md)).
8. **Fallo silencioso del hilo de captura**: si una excepción se escapa de un `listener` o del
   analizador, el hilo termina sin establecer `error`; `running` pasa a `False` pero el modo
   espera no lo detecta y sigue esperando.

## 12. Ganancia del micrófono

Si la pantalla de espera avisa de saturación, baja la ganancia de captura:

```bash
amixer -c 0 sset 'Internal Mic Boost' 1
amixer -c 0 sset 'Capture' 40%
```

Los nombres de los controles dependen de la tarjeta de sonido (`amixer -c 0 scontrols`).
