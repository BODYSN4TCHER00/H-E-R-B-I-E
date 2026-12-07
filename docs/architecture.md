# Arquitectura

El proyecto es pequeño, pero está dividido en capas con una regla simple:
**las dependencias van siempre hacia abajo**. Así cada parte se puede entender,
probar y cambiar sin tocar las demás.

```
            ┌───────────────────────────────┐
            │  cli.py  →  app/              │  orquesta: ventana, espera, arranque
            └──────┬─────────┬──────────┬───┘
                   │         │          │
            ┌──────▼───┐ ┌───▼─────┐ ┌──▼───────┐
            │  audio/  │ │ render/ │ │ settings │
            └──────┬───┘ └───┬─────┘ └──────────┘
                   │         │
            ┌──────▼─────────▼──────┐
            │         core/         │  dominio puro: sin pygame, numpy ni dispositivos
            └───────────────────────┘
```

| Capa | Responsabilidad | Puede importar |
|---|---|---|
| `core` | Qué es la cara: poses, expresiones, comportamientos y geometría. | solo la biblioteca estándar |
| `audio` | Captura el sonido y lo reduce a números (frecuencias, aplausos). | `core`, numpy |
| `render` | Dibuja un modelo de cara en una superficie de pygame. | `core`, pygame |
| `app` | Une todo: ventana, teclado, modo espera, arranque. | todas las capas, pygame |
| `settings.py` | Opciones de una ejecución (un dataclass). | solo la biblioteca estándar |
| `cli.py` | Traduce la línea de comandos a `Settings`. | todo |

`tests/test_architecture.py` revisa estas reglas leyendo los `import` de cada
archivo, además de exigir docstrings y un máximo de 300 líneas por archivo.

## Conceptos clave

**Pose.** `core/poses.py` define `EyePose`, `MouthPose` y `Pose` como dataclasses
inmutables. Una expresión es simplemente una `Pose` con nombre
(`core/expressions.py`). La cara nunca modifica una pose: cada fotograma calcula
una nueva con `blend(actual, objetivo, t)`, que mezcla todos los campos. Por eso
las transiciones entre expresiones son suaves sin código específico para cada par.

**Modelo.** `FaceModel` (`core/model.py`) guarda la pose actual, los comportamientos
vivos (`Blink`, `Gaze`, `Noise`) y el sonido suavizado. No dibuja ni escucha nada:
solo recibe `update(dt, audio)`.

**Puerto de audio.** `core/features.py` define `AudioFeatures`, lo único que el
dominio sabe del sonido. El paquete `audio` lo produce y el modelo lo consume, sin
que ninguno conozca al otro. Reemplazar `parec` por otra fuente (un archivo, otra
librería) solo afecta a `audio/capture.py`.

**Geometría separada del dibujo.** `core/geometry/` convierte pose + estado en
puntos del panel (contorno de los ojos, línea de la boca). `render/` solo pinta esos
puntos, así la forma se puede probar sin pantalla.

**Controlador sin pygame.** `app/controller.py` guarda qué expresión se ve, el ciclo
automático y los avisos de audio. `app/window.py` solo traduce teclado a llamadas
del controlador, así que la lógica de la sesión se prueba sin ventana.

## Flujo de un fotograma

```
parec ──► ParecCapture ──► AudioInput ──► ClapDetector   (modo espera)
                              │
                              └─► SpectrumAnalyzer ──► AudioInput.features()
                                                              │
teclado ─► FaceWindow ─► FaceController.tick(dt) ─────────────┤
                              │                               ▼
                              └────────────► FaceModel.update(dt, features)
                                                              │
                         eye_outline / mouth_line ◄───────────┘
                                   │
                          FaceRenderer ─► View ─► ventana
```

## Cómo extender

**Una expresión nueva.** Agrégala a `EXPRESSIONS` en `core/expressions.py`
(ver el README). Si necesita un rasgo que no existe, añade un campo con valor por
defecto a `EyePose` o `MouthPose`, úsalo en `core/geometry/` y se mezclará solo.

**Un efecto de audio nuevo.** Calcula el dato en `audio/analyzer.py`, agrégalo a
`AudioFeatures` (con valor por defecto) y úsalo desde el modelo o la geometría.

**Otra fuente de sonido.** Añade su nombre a `SOURCES` en `audio/config.py`, o
sustituye `ParecCapture` por otra clase que llame a `on_chunk` con trozos de
`HOP` muestras en [-1, 1].

**Algo nuevo que dibujar.** Un método más en `FaceRenderer`, con sus colores en
`render/theme.py`.

## Convenciones

- Docstrings en español en todo módulo, clase y función pública; el código y los
  identificadores van en inglés.
- Anotaciones de tipo en todo `cara/` (se comprueban con `mypy`, modo estricto).
- Los números con significado van en constantes con nombre y comentario.
- Ningún archivo pasa de 300 líneas; si crece, se divide por responsabilidad.
- Cada módulo de `cara/` tiene su prueba en la carpeta equivalente de `tests/`.
- Estilo con `ruff` (línea de 120 caracteres, imports ordenados).

## Documentación relacionada

| Tema | Documento |
|---|---|
| Audio: captura, FFT, ruido de fondo, aplausos, concurrencia | [audio-pipeline.md](audio-pipeline.md) |
| Poses, expresiones, comportamientos y geometría | [face-model.md](face-model.md) |
| Dibujo, supermuestreo, trazo a mano alzada, paleta | [rendering.md](rendering.md) |
| Opciones, teclas, ajustes y constantes | [reference.md](reference.md) |
| Entorno, pruebas, procedimientos y diagnóstico | [development.md](development.md) |
| Decisiones de diseño y sus consecuencias | [decisions.md](decisions.md) |
