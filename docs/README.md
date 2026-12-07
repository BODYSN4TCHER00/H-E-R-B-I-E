# Documentación técnica

Este directorio describe cómo está construido **Cara**: el diseño, los algoritmos, los
parámetros y los procedimientos de desarrollo. La guía de uso está en el
[README](../README.md) de la raíz.

## Índice

| Documento | Contenido | Léelo si... |
|---|---|---|
| [architecture.md](architecture.md) | Capas, regla de dependencias, flujo de un fotograma, cómo extender. | quieres entender dónde va cada cosa. |
| [audio-pipeline.md](audio-pipeline.md) | Captura, ventaneo, FFT, bandas, ruido de fondo, detector de aplausos, concurrencia. | tocas el audio o ajustas la detección. |
| [face-model.md](face-model.md) | Modelo de poses, mezcla, comportamientos, geometría de ojos y boca, catálogo. | añades o cambias expresiones. |
| [rendering.md](rendering.md) | Sistemas de coordenadas, supermuestreo, trazo a mano alzada, paleta, panel. | cambias el aspecto o el rendimiento. |
| [reference.md](reference.md) | Opciones de la línea de comandos, teclas, ajustes y todas las constantes. | necesitas un dato exacto. |
| [development.md](development.md) | Entorno, controles de calidad, pruebas, procedimientos y diagnóstico. | vas a contribuir o depurar. |
| [decisions.md](decisions.md) | Decisiones de diseño con su contexto y sus consecuencias. | te preguntas «¿por qué así?». |

## Convenciones de esta documentación

- **Unidades.** Los niveles en dB son **dBFS** (0 dB = una senoidal de amplitud 1). Las
  longitudes del dibujo están en **unidades del panel** (el panel mide 468 × 135) salvo que
  se diga «píxeles». Los tiempos están en segundos o milisegundos.
- **Referencias al código.** `archivo.py:CONSTANTE` o `módulo.Clase.método`. Las rutas son
  relativas a la raíz del repositorio.
- **Estado de una afirmación.** Cuando un dato no sale de leer el código se indica su
  origen: **medido** (se ejecutó y se observó), **derivado** (sale de una fórmula) o
  **estimado** (orden de magnitud sin medir).

## Estado de validación

| Qué | Cómo se comprobó | Estado |
|---|---|---|
| Lógica de dominio, audio sintético, CLI, controlador, render | 64 pruebas unitarias (`python -m unittest`) | verificado |
| Reglas de arquitectura, docstrings, tamaño de archivo | `tests/test_architecture.py` | verificado |
| Estilo y tipos | `ruff check .` y `mypy` en modo estricto | verificado |
| Flujo completo (aplausos → ventana → espera) | simulación con audio sintético a ritmo real | verificado |
| Captura desde el sistema (`--source system`) | ejecución real | verificado |
| **Detección de aplausos con micrófono real** | — | **pendiente**: el micrófono de la máquina de desarrollo llega saturado |
| **Reacción de la boca a audio real del micrófono** | — | **pendiente**, por el mismo motivo |

Los parámetros del detector de aplausos se fijaron con señales sintéticas. Hasta que se
valide con un micrófono sin saturar, conviene tratarlos como valores iniciales y ajustarlos
con `--clap-sensitivity` (ver [audio-pipeline.md](audio-pipeline.md), sección 8).
