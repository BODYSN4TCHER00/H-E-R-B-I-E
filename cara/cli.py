"""Línea de comandos: traduce los argumentos a :class:`Settings` y arranca el programa."""
import argparse
from collections.abc import Sequence

from cara.core.expressions import EXPRESSION_NAMES
from cara.core.layout import PANEL_HEIGHT, PANEL_WIDTH
from cara.settings import Settings


def build_parser() -> argparse.ArgumentParser:
    """Define los argumentos de la línea de comandos."""
    parser = argparse.ArgumentParser(
        prog="face.py", description="Cara animada con expresiones y reacción al sonido."
    )
    parser.add_argument("-e", "--expression", default="neutral", choices=EXPRESSION_NAMES)
    parser.add_argument("-s", "--scale", type=float, default=2.0,
                        help=f"tamaño inicial de la ventana (1 = {PANEL_WIDTH}x{PANEL_HEIGHT})")
    parser.add_argument("-a", "--auto", action="store_true", help="cambiar de expresión automáticamente")
    parser.add_argument("-i", "--interval", type=float, default=4.0,
                        help="segundos entre expresiones en el modo automático")
    parser.add_argument("-q", "--quiet", action="store_true", help="sin movimiento aleatorio de la mirada")
    parser.add_argument("--now", action="store_true",
                        help="mostrar la cara de inmediato, sin esperar los dos aplausos")
    parser.add_argument("-m", "--audio", action="store_true",
                        help="con --now: empezar escuchando el sonido (sin --now ya se escucha)")
    parser.add_argument("--clap-sensitivity", type=float, default=1.0, metavar="X",
                        help="sensibilidad al aplauso: más de 1 detecta aplausos más suaves")
    parser.add_argument("--source", default="mic",
                        help="mic (micrófono), system (lo que suena en tus altavoces) "
                             "o el nombre de una fuente de pactl")
    parser.add_argument("--snapshot", metavar="DIR", help="guardar un PNG por expresión y salir")
    return parser


def settings_from(args: argparse.Namespace) -> Settings:
    """Convierte los argumentos ya interpretados en :class:`Settings`."""
    return Settings(
        expression=args.expression, scale=args.scale, auto_cycle=args.auto,
        cycle_seconds=args.interval, calm_gaze=args.quiet, wait_for_claps=not args.now,
        listen=args.audio, clap_sensitivity=args.clap_sensitivity, source=args.source,
    )


def main(argv: Sequence[str] | None = None) -> int:
    """Punto de entrada. Devuelve el código de salida del programa."""
    args = build_parser().parse_args(argv)
    if args.snapshot:
        from cara.render.snapshots import save_expression_images
        paths = save_expression_images(args.snapshot, args.scale)
        print(f"{len(paths)} imágenes en {args.snapshot}")
        return 0
    from cara.app import launch
    return launch(settings_from(args))
