"""Interfaz de línea de comandos de CiberEvaluador.

Uso::

    ciberevaluador [--puerto N] [--no-navegador] [--datos RUTA] [--version]

También se puede ejecutar con ``python -m ciberevaluador``.
"""

from __future__ import annotations

import argparse
import sys
import threading
import webbrowser
from pathlib import Path
from typing import List, Optional

from . import __version__, almacen, servidor


class _FormateadorAyuda(argparse.HelpFormatter):
    """Formateador de ayuda con los textos fijos de argparse en español."""

    def add_usage(self, usage, actions, groups, prefix=None):
        return super().add_usage(usage, actions, groups, prefix if prefix is not None else "uso: ")


def _puerto(texto: str) -> int:
    try:
        valor = int(texto)
    except ValueError:
        raise argparse.ArgumentTypeError(f"«{texto}» no es un número de puerto válido") from None
    if not 0 <= valor <= 65535:
        raise argparse.ArgumentTypeError("el puerto debe estar entre 0 y 65535")
    return valor


def crear_analizador() -> argparse.ArgumentParser:
    """Construye el analizador de argumentos."""
    analizador = argparse.ArgumentParser(
        prog="ciberevaluador",
        description=(
            "Autoevaluación local de madurez en ciberseguridad basada en los "
            "CIS Critical Security Controls® v8. Abre una interfaz web en tu navegador; "
            "los datos se guardan solo en tu equipo."
        ),
        epilog=(
            "Herramienta independiente. No está afiliada ni respaldada por el Center for "
            "Internet Security® ni por AuditScripts."
        ),
        formatter_class=_FormateadorAyuda,
        add_help=False,
    )
    analizador._positionals.title = "argumentos posicionales"
    analizador._optionals.title = "opciones"
    analizador.add_argument("-h", "--help", action="help", help="muestra esta ayuda y termina")
    analizador.add_argument(
        "--puerto",
        type=_puerto,
        default=servidor.PUERTO_POR_DEFECTO,
        metavar="N",
        help=(
            f"puerto local (por defecto {servidor.PUERTO_POR_DEFECTO}; si está ocupado se prueban "
            "los 20 siguientes)"
        ),
    )
    analizador.add_argument(
        "--no-navegador",
        action="store_true",
        help="no abrir el navegador automáticamente",
    )
    analizador.add_argument(
        "--datos",
        metavar="RUTA",
        type=Path,
        help=f"carpeta donde guardar las evaluaciones (por defecto {almacen.carpeta_por_defecto()})",
    )
    analizador.add_argument(
        "--version",
        action="version",
        version=f"ciberevaluador {__version__}",
        help="muestra la versión y termina",
    )
    return analizador


def _preparar_consola() -> None:
    """Evita errores de codificación al imprimir en consolas antiguas de Windows."""
    for flujo in (sys.stdout, sys.stderr):
        reconfigurar = getattr(flujo, "reconfigure", None)
        if reconfigurar is not None:
            try:
                reconfigurar(errors="replace")
            except (OSError, ValueError):
                pass


def main(argv: Optional[List[str]] = None) -> int:
    """Punto de entrada del comando ``ciberevaluador``."""
    _preparar_consola()
    argumentos = crear_analizador().parse_args(argv)

    try:
        servidor_http = servidor.crear_servidor(argumentos.puerto, argumentos.datos)
    except OSError as error:
        print(f"Error: no se pudo iniciar el servidor. {error}", file=sys.stderr)
        return 1

    url = servidor_http.url_acceso
    print(f"CiberEvaluador {__version__}")
    print(f"Interfaz web:      {url}")
    print("                   (enlace personal de un solo uso: no lo compartas)")
    print(f"Carpeta de datos:  {servidor_http.almacen.carpeta}")
    print("Pulsa Ctrl+C para salir.")
    sys.stdout.flush()

    if not argumentos.no_navegador:
        # Se abre en otro hilo para no retrasar el arranque si el navegador tarda.
        temporizador = threading.Timer(0.5, webbrowser.open, args=(url,))
        temporizador.daemon = True
        temporizador.start()

    try:
        servidor_http.serve_forever(poll_interval=0.5)
    except KeyboardInterrupt:
        print("\nCerrando CiberEvaluador... ¡Hasta pronto!")
    finally:
        servidor_http.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
