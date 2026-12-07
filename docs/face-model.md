# Modelo de la cara

Especificación del paquete `cara.core`: qué es una expresión, cómo evoluciona en el tiempo
y cómo se convierte en puntos del panel. Es **dominio puro**: solo biblioteca estándar, sin
pygame, numpy ni dispositivos.

- Código: `cara/core/` · Pruebas: `tests/core/`

## 1. Sistema de coordenadas

Todo se expresa en **unidades del panel** (`core/layout.py`): 468 de ancho × 135 de alto, con
el origen arriba a la izquierda, `x` hacia la derecha e `y` hacia abajo.

| Constante | Valor | Significado |
|---|---|---|
| `PANEL_WIDTH`, `PANEL_HEIGHT` | 468, 135 | tamaño lógico |
| `CENTER_X` | 234 | eje de simetría |
| `EYE_Y` | 63 | altura de los ojos en reposo |
| `EYE_HALF_GAP` | 62,5 | distancia de cada ojo al eje, en reposo |
| `EYE_RADIUS` | 38 | radio de un ojo de tamaño relativo 1,0 |

`Side.LEFT` (ojo izquierdo del dibujo) tiene `inner = +1`: su lado interior (hacia la nariz)
queda hacia `+x`. `Side.RIGHT` tiene `inner = −1`. Esta convención evita duplicar las
fórmulas para cada ojo.

## 2. Poses

Una expresión es una `Pose` inmutable (`@dataclass(frozen=True, slots=True)`) compuesta por
dos `EyePose`, una `MouthPose`, una mirada fija y un temblor.

### `EyePose`

| Campo | Defecto | Efecto |
|---|---|---|
| `width`, `height` | 1,0 | tamaño relativo al radio base |
| `offset_y` | 0 | desplazamiento vertical (+ baja el ojo) |
| `lid` | 0 | fracción tapada por el párpado superior (0 abierto, 1 cerrado) |
| `tilt` | 0 | inclinación del párpado; >0 baja el lado interior (enojo), <0 lo sube (tristeza) |
| `happy` | 0 | recorte curvo inferior en «^» (0..1) |
| `openness` | 1,0 | apertura vertical (valores bajos dan una raya) |
| `spread` | 0 | separación hacia fuera del centro, en unidades del panel |
| `roll` | 0 | giro en grados; >0 sube el lado interior |
| `squareness` | 2,0 | exponente de la superelipse: 2 = elipse; mayor = más rectangular |
| `crossed` | 0 | 0..1: convierte el ojo en un aro con una X |

### `MouthPose`

| Campo | Defecto | Efecto |
|---|---|---|
| `length` | 1,0 | fracción visible de la línea (por debajo de 0,03 no se dibuja) |
| `dip` | 17,0 | profundidad de la «V» central |
| `curve` | 0 | curvatura parabólica; >0 sonrisa, <0 ceño |
| `attach_y` | 0 | altura, respecto al centro del ojo, donde la línea se une a él |
| `voice_amp` | 0 | amplitud de la voz **simulada** (solo sin audio real) |
| `reactivity` | 12,0 | amplitud máxima de la reacción al audio **real** |
| `zigzag` | 0 | amplitud de un zigzag regular |
| `idle_motion` | 1,0 | factor del movimiento de reposo |
| `ring` | 0 | 0..1: boca redonda «o» |
| `tongue` | 0 | 0..1: lengüita |

`Pose` añade `gaze` (desplazamiento fijo de la mirada, `(x, y)`) y `shake` (amplitud del
temblor de toda la cara).

### Mezcla

```python
blend(a, b, t)        # a con t=0, b con t=1
```

`blend` recorre la estructura recursivamente: en un dataclass mezcla cada campo, en una
tupla mezcla cada elemento y en un número aplica `lerp`. Por eso una transición entre
**cualquier** par de expresiones funciona sin código específico, y un campo nuevo con valor
por defecto se mezcla solo.

Propiedades: `blend(a, b, 0) = a`, `blend(a, b, 1) = b` y el punto medio de cada campo
(comprobados en `tests/core/test_poses.py`), y `blend(a, a, t) = a` (se sigue de la
definición). La mezcla **no recorta** valores; quien los usa (la geometría) aplica `clamp`
donde hace falta. `squareness` se mezcla linealmente en el
exponente, lo que no es perceptualmente uniforme.

## 3. Evolución temporal

`FaceModel.update(dt, audio)` hace, en orden:

1. `pose ← blend(pose, EXPRESSIONS[objetivo], 1 − e^(−dt·11))`
2. avanza `Blink`, `Gaze` y `Noise`
3. suaviza el sonido recibido con `k = 1 − e^(−dt·40)`

La forma `1 − e^(−dt/τ)` es **independiente de la tasa de fotogramas**: el mismo tiempo real
da la misma transición a 30 o a 144 FPS.

| Proceso | Constante | τ (**derivado**) |
|---|---|---|
| Transición entre expresiones | `EASE_RATE = 11` | 91 ms |
| Suavizado del sonido en el modelo | `AUDIO_EASE_RATE = 40` | 25 ms |
| Desplazamiento de la mirada | 6 | 167 ms |
| Nivel de la voz simulada | 18 | 56 ms |

### Comportamientos (`behaviors.py`)

| Clase | Comportamiento |
|---|---|
| `Blink` | Primer parpadeo a los 1,5–4 s; después cada 2–6 s. Dura 0,18 s con perfil `sin(π·t/0,18)`. |
| `Gaze` | Nuevo destino cada 1,5–4 s (el primero tras 2 s): x ∈ [−7, 7], y ∈ [−4, 4]. Desactivado, vuelve al centro. |
| `Noise` | Semilla del trazo cada 0,14 s (≈ 7 Hz); temblor de la cara cada 50 ms con amplitud `shake`; 16 picos de la onda cada 75 ms; objetivo de la voz simulada cada 0,1–0,45 s. |

`Every` (`timers.py`) implementa los intervalos fijos o aleatorios. Los comportamientos usan
`time.time()` para sus plazos y `dt` para suavizar.

## 4. Geometría de los ojos (`geometry/eyes.py`)

`eye_outline(model, side, points=64)` devuelve un polígono de 64 puntos y un `EyeGeometry`
(`cx, cy, rx, ry, inner`).

**Tamaño y posición**

```
parpadeo'  = blink · (1 − happy) · (1 − crossed)        (los ojos felices y tachados no parpadean)
apertura   = max(0,07, openness · (1 − 0,93 · parpadeo'))
pulso      = 1 + 0,07 · level
rx = 38 · width · pulso ;  ry = 38 · height · apertura · pulso

cx = base_x − inner·spread + pose.gaze.x + gaze.x + jitter.x
cy = base_y + offset_y   + pose.gaze.y + gaze.y + jitter.y − 2,4 · bass
```

**Contorno.** Para θ_i = 2π·i/64, con n = max(2, `squareness`):

```
x = rx · sgn(cos θ) · |cos θ|^(2/n)
y = ry · sgn(sin θ) · |sin θ|^(2/n)        ⇒   |x/rx|ⁿ + |y/ry|ⁿ = 1   (superelipse)
```

**Párpados.** Con `u = x/rx` y `borde = ry·√(1 − u²)`:

```
techo = min(−ry + 2·lid·ry + tilt·ry·inner·u, borde)
y     = max(y, techo)                                         # párpado superior
corte = max(0,62·ry·happy − 1,08·ry·happy·(1 − u²), −borde)
y     = min(y, corte)                                         # «^» si happy > 0,01
```

Ambos recortes usan el borde de la **elipse** aunque `squareness > 2`; para formas muy
rectangulares es una aproximación. Por último se gira el punto `−inner·roll` grados alrededor
del centro.

## 5. Geometría de la boca (`geometry/mouth.py`)

`mouth_line(model, left, right, samples=60)` devuelve 61 puntos o `None` si la boca no se ve.

**Extremos.** La línea nace en el borde interior de cada ojo, a la altura `attach_y`
(limitada a ±0,9·ry): `dx = rx·√(1 − (dy/ry)²)`, punto `(cx + inner·dx, cy + dy)`.

**Perfil.** Para `u` de −1 a 1 y `envolvente = smoothstep(0, 0,18, 1 − |u|)` (vale 0 en los
extremos y 1 a partir de |u| = 0,82):

```
x(u) = mid_x + u · half · length
y(u) = mid_y + (by − ay)/2 · u
     + (dip·(1 − |u|) + curve·(1 − u²)) · (1 + 0,10·sin(1,7·t))      # forma y «respiración»
     + idle_motion · (ondas_reposo(u, t) + envolvente · temblor)      # movimiento propio
     + voz_o_reacción                                                  # ver abajo
     + zigzag · envolvente · (|fase − redondeo(fase)|·4 − 1)           # fase = 6·(u+1)/2
```

`ondas_reposo = envolvente · (1,5·sin(2π(1,3u − 0,55t)) + 0,8·sin(2π(2,9u + 0,8t + 0,3)))`:
dos ondas lentas que viajan por la línea, de modo que nunca esté quieta.

**Voz o reacción** (excluyentes, según `model.listening`):

| Situación | Término añadido a `y` |
|---|---|
| Sin audio real | `voice_amp · voz · envolvente · pico(u)`, con `voz` la sílaba simulada |
| Con audio real | `reactivity · envolvente · pico(u) · espectro(|u|^0,85 · 23)` |

`pico(u)` interpola linealmente los 16 picos de `Noise.spikes` (signos alternados, módulo
0,3–1, o 0,1 con probabilidad 0,15). `espectro(...)` interpola las 24 bandas suavizadas: el
centro de la línea (u = 0) responde a los **graves** y los extremos (|u| = 1) a los
**agudos**. Con audio real `voice_amp` no interviene; sin él `reactivity` tampoco.

La boca redonda (`ring`) y la lengua (`tongue`) no son parte de esta línea: las dibuja el
renderizador ([rendering.md](rendering.md)).

## 6. Contrato con el audio

`core/features.py` define el único dato de audio que el dominio conoce:

```python
@dataclass(frozen=True, slots=True)
class AudioFeatures:
    bands: Sequence[float] = ()   # energía por banda, 0..1, de graves a agudos
    level: float = 0.0            # volumen general
    bass: float = 0.0             # energía de graves
    active: bool = False          # False: no se escucha; el resto se ignora
```

El modelo acepta cualquier número de bandas (la boca interpola sobre `len(spectrum)`), así
que cambiar `BANDS` en `cara.audio` no obliga a tocar el dominio. Si `active` es `False`, el
espectro decae a cero y la boca pasa a la voz simulada.

## 7. Catálogo de expresiones

Definido en `core/expressions.py` con `build(eyes=, left=, right=, mouth=, gaze=, shake=)`.
Solo se indican los valores que difieren del defecto; un nombre de campo erróneo lanza
`TypeError` al importar. Orden y tecla:

| Tecla | Nombre | Ojos | Boca |
|---|---|---|---|
| 1 | `neutral` | por defecto | `reactivity` 14 |
| 2 | `calma` | `width` 1,05 · `openness` 0,2 · `squareness` 6 · `roll` 7 · `offset_y` 2 | oculta |
| 3 | `hablando` | `spread` 62 | `dip` 0 · `voice_amp` 26 · `reactivity` 28 · `idle_motion` 0,5 |
| 4 | `esceptico` | `spread` 6 · izq.: `lid` 0,22, `tilt` −1, `offset_y` 3 · der.: `lid` 0,38, `offset_y` 4 | oculta |
| 5 | `plano` | `spread` 70 · tamaño 1,08 | `dip` 0 · `reactivity` 20 |
| 6 | `muerto` | `crossed` 1 · `spread` 14 | oculta · `tongue` 1 |
| 7 | `feliz` | `happy` 1 · `offset_y` −3 · `spread` 24 | `dip` 0 · `curve` 15 · `attach_y` 2 · `reactivity` 8 |
| 8 | `triste` | `lid` 0,18 · `tilt` −0,65 · `offset_y` 4 · `spread` 16 | `dip` 0 · `curve` −13 · `attach_y` 16 · `reactivity` 8 |
| 9 | `enojado` | `lid` 0,16 · `tilt` 0,8 · `offset_y` 2 · `spread` 12 · `shake` 0,9 | `dip` 0 · `zigzag` 9 · `attach_y` 10 · `reactivity` 12 |
| 0 | `sorprendido` | `width` 1,1 · `height` 1,22 · `offset_y` −3 · `spread` 12 | oculta · `ring` 1 |

## 8. Coste

Cada fotograma evalúa 2 × 64 puntos de ojo y 61 de boca, es decir, del orden de 190 puntos
con unas pocas operaciones trigonométricas cada uno. El coste del modelo es despreciable
frente al dibujo ([rendering.md](rendering.md)).
