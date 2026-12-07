"""Parámetros de la captura y el análisis de audio."""

SAMPLE_RATE = 16_000            # Hz; suficiente para voz y aplausos, y barato de analizar
WINDOW = 1024                   # muestras que ve cada análisis (64 ms)
HOP = 256                       # muestras nuevas por análisis (16 ms)

BANDS = 24                      # bandas de frecuencia, de graves a agudos
FREQ_MIN = 90.0                 # Hz, límite inferior de la primera banda
FREQ_MAX = 6500.0               # Hz, límite superior de la última

GATE_DB = 13.0                  # margen sobre el ruido de fondo para que una banda cuente
RANGE_DB = 30.0                 # rango dinámico: de "apenas se oye" a banda llena
FLOOR_RISE_DB_PER_S = 0.25      # el ruido de fondo sube despacio si el sonido es continuo
CALIBRATION_S = 1.0             # el primer segundo se toma como silencio

#: Fuentes de audio con nombre amigable (PipeWire/PulseAudio).
SOURCES = {
    "mic": "@DEFAULT_SOURCE@",
    "system": "@DEFAULT_MONITOR@",     # lo que suena por los altavoces
}
