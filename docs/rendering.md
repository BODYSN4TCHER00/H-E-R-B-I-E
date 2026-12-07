# Renderizado

Especificación del paquete `cara.render`: cómo un `FaceModel` se convierte en píxeles.
Depende de `cara.core` y `pygame`; no conoce el audio ni la ventana.

- Código: `cara/render/` · Pruebas: `tests/render/`

## 1. Sistemas de coordenadas

| Sistema | Unidad | Dónde se usa |
|---|---|---|
| Lógico | unidades del panel (468 × 135) | `core`: poses y geometría |
| Ventana | píxeles de la pantalla | `View`, tamaño real de la ventana |
| De trabajo | píxeles de la superficie interna, 2× la ventana | `FaceRenderer` y primitivas |

`View.resize(screen)` calcula, para una ventana de `W × H` píxeles:

```
escala            = min(W / 468, H / 135)              # conserva la proporción
tamaño_ajustado   = (int(468·escala), int(135·escala))
desplazamiento    = ((W − ancho_ajustado)//2, (H − alto_ajustado)//2)    # centrado
píxeles_por_unidad = SUPERSAMPLE · escala              # SUPERSAMPLE = 2
superficie_trabajo = (int(468·ppu), int(135·ppu))
```

Con el tamaño por defecto (`--scale 2`) la ventana es de 936 × 270, la superficie de trabajo
de 1 872 × 540 (≈ 3,9 MiB a 4 bytes por píxel, **medido**) y cada unidad lógica ocupa 4
píxeles de trabajo. Las bandas negras que sobran al cambiar la proporción de la ventana
quedan fuera del panel.

## 2. Canalización de un fotograma (`view.py`)

```
1. screen.fill(negro)
2. FaceRenderer.draw(capa)        capa: superficie con alfa, se borra y se dibuja la cara
3. cuadro = panel.copy()          panel: fondo precalculado
4. cuadro.blit(capa)
5. smoothscale(cuadro → tamaño_ajustado) y blit en `screen` con el desplazamiento
```

El panel (fondo) se construye una vez por tamaño y se reutiliza; se recrea en `resize`.
El **supermuestreo** (dibujar a 2× y reducir con `smoothscale`) existe porque las primitivas de
`pygame.draw` no hacen suavizado de bordes en líneas gruesas.

## 3. Primitivas (`primitives.py`)

Todas reciben `scale` (píxeles por unidad lógica) y puntos en unidades lógicas.

**`stroke(surface, points, scale, color, width, closed=False)`.** Polilínea gruesa. Si el
grosor en píxeles supera 2, añade un círculo en cada vértice para redondear uniones y puntas.

**`sketch(surface, points, scale, seed, color, width, closed=False)`.** Contorno a mano
alzada. Con un `random.Random(seed)`:

1. empieza en un punto al azar del contorno;
2. recorre `n · U(0,93, 1,04)` puntos (`1,04·n` si `closed`), de modo que el trazo se solapa o
   queda sin cerrar, como una línea dibujada a mano;
3. desplaza cada punto con ruido `U(−0,55, 0,55)` (el mismo valor en `x` e `y`);
4. expande el trazo desde su centroide hasta un `4,5 % · U(0,6, 1,4)` hacia el final.

La misma `seed` produce el mismo trazo. `Noise.seed` se renueva cada 0,14 s, de modo que el
contorno «tiembla» ≈ 7 veces por segundo.

**`circle_points(cx, cy, radius, count=40)`.** `count` puntos equiespaciados de un círculo.

## 4. Composición de la cara (`face_renderer.py`)

`FaceRenderer.draw(superficie, modelo)` limpia la capa a transparente y dibuja en este orden.

**Ojos** (por cada lado):

1. polígono relleno con el contorno de `eye_outline`;
2. dos contornos a mano alzada encima: `EYE_DARK` (grosor 1,3) y `EYE` (1,1), con semillas
   distintas (`seed + índice` y `seed + 10 + índice`);
3. si `crossed > 0,03`, un aro con una X: aro de radio `1,05·rx`, grosor 3,0, y dos trazos
   de grosor 4,6 con un pequeño desvío aleatorio para que no sean exactos.

**Boca.** Dos trazos con la misma polilínea (`mouth_line`): una sombra `MOUTH_DARK`
desplazada 1,4 unidades hacia abajo (grosor 1,2) y la línea `MOUTH` (grosor `MOUTH_WIDTH` =
3,2). El grosor es **el mismo en todas las expresiones**; solo cambia la forma.

**Extras.** La boca redonda es un contorno a mano alzada de radio `14·(0,4 + 0,6·ring) + 7·level`
centrado 17 unidades bajo el punto medio de los ojos; la lengua es un polígono de 5 puntos
escalado `1,5·tongue`, 22 unidades bajo ese punto.

**Desvanecido.** Para que ojos, aro, boca redonda y lengua aparezcan y desaparezcan al
mezclar poses, su color se interpola hacia el del panel (`theme.mix`) en lugar de usar alfa:
la capa se dibuja siempre con colores opacos y la transparencia se simula con el color de
fondo.

## 5. Tema (`theme.py`)

| Elemento | RGB | Hex |
|---|---|---|
| `PANEL` (fondo) | (29, 32, 30) | `#1D201E` |
| `EYE` | (247, 175, 6) | `#F7AF06` |
| `EYE_DARK` (contorno) | (214, 140, 4) | `#D68C04` |
| `MOUTH` | (255, 212, 61) | `#FFD43D` |
| `MOUTH_DARK` (sombra) | (222, 170, 30) | `#DEAA1E` |

`CORNER_RADIUS` = 26 unidades (esquinas del panel). `mix(a, b, t)` interpola dos colores con
`t` recortado a [0, 1].

## 6. Fondo del panel (`panel.py`)

Rectángulo redondeado del color `PANEL` con una **textura vertical** muy tenue: una línea
cada `max(2, int(2,2·escala))` píxeles, cada una clara (alfa 2–5) u oscura (alfa 6–15) al
azar. Se recorta con una máscara del mismo rectángulo (`BLEND_RGBA_MIN`) para que no salga de
las esquinas redondeadas. La semilla es fija (`TEXTURE_SEED = 7`), así que el fondo es
idéntico entre ejecuciones.

## 7. Ejecución sin pantalla

`render/snapshots.py:save_expression_images` fija `SDL_VIDEODRIVER=dummy`, desactiva el
parpadeo y la mirada, y guarda un PNG por expresión. Se usa desde `--snapshot DIR` y en las
pruebas, que por eso funcionan sin servidor gráfico.

## 8. Determinismo

La aleatoriedad de la animación (parpadeo, mirada, ruido, semillas de los trazos) sale del
generador **global** de `random`. **Medido**: con `random.seed(1)` antes de generar las
imágenes, dos ejecuciones producen archivos idénticos byte a byte; sin semilla, no. Para
reproducir un fotograma, fija la semilla antes de crear el `FaceModel`.

## 9. Rendimiento

El tope es 60 FPS (`pygame.time.Clock.tick(60)` en `app/window.py`). Las operaciones sobre
la superficie de trabajo (borrar la capa, copiar el panel, componer y reducir con
`smoothscale`) trabajan sobre todos sus píxeles, así que su coste crece con el cuadrado de
`--scale`; frente a eso, el modelo y la geometría pesan muy poco
([face-model.md](face-model.md), sección 8). Es previsible que esa parte domine en ventanas
grandes o en pantalla completa y sea la primera a optimizar, pero **no hay mediciones de
FPS** en este repositorio que lo confirmen.
