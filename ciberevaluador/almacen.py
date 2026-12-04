"""Persistencia de evaluaciones en archivos JSON.

Cada evaluación se guarda en ``<carpeta de datos>/<id>.json``, donde ``id`` son 32
caracteres hexadecimales en minúscula (``uuid4().hex``). El identificador se valida
siempre con una expresión regular antes de construir cualquier ruta, lo que impide
el *path traversal*. Las escrituras son atómicas: se escribe un archivo temporal en
la misma carpeta y después se sustituye con ``os.replace``.
"""

from __future__ import annotations

import datetime as _dt
import json
import os
import re
import sys
import tempfile
import threading
import uuid
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional

from . import puntuacion

#: Identificador del formato de archivo de una evaluación.
FORMATO = "ciberevaluador/1"

#: Expresión regular que debe cumplir el identificador de una evaluación.
PATRON_ID = re.compile(r"^[0-9a-f]{32}$")

_PATRON_FECHA = re.compile(r"^\d{4}-\d{2}-\d{2}$")

#: Campos de texto de la cabecera de una evaluación y su longitud máxima.
CAMPOS_TEXTO = {
    "nombre": 200,
    "organizacion": 200,
    "evaluador": 200,
    "notas_generales": 20000,
}

#: Longitud máxima de las notas de una salvaguarda.
MAX_NOTAS = 10000

#: Nombre por defecto de una evaluación nueva.
NOMBRE_POR_DEFECTO = "Evaluación sin nombre"


class ErrorValidacion(ValueError):
    """Los datos recibidos no tienen el formato esperado."""


class EvaluacionNoEncontrada(LookupError):
    """No existe ninguna evaluación con ese identificador."""


def carpeta_por_defecto() -> Path:
    """Carpeta de datos por defecto según el sistema operativo.

    Windows: ``%APPDATA%\\ciberevaluador\\evaluaciones``; otros sistemas:
    ``~/.ciberevaluador/evaluaciones``.
    """
    if sys.platform.startswith("win"):
        appdata = os.environ.get("APPDATA")
        base = Path(appdata) if appdata else Path.home() / "AppData" / "Roaming"
        return base / "ciberevaluador" / "evaluaciones"
    return Path.home() / ".ciberevaluador" / "evaluaciones"


def ahora_iso() -> str:
    """Fecha y hora actual en UTC con formato ISO-8601."""
    return _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="microseconds")


def hoy_iso() -> str:
    """Fecha local de hoy en formato ``AAAA-MM-DD``."""
    return _dt.date.today().isoformat()


def id_valido(id_evaluacion: Any) -> bool:
    """Indica si ``id_evaluacion`` es un identificador con el formato correcto."""
    return isinstance(id_evaluacion, str) and PATRON_ID.fullmatch(id_evaluacion) is not None


def _texto(valor: Any, campo: str, maximo: int) -> str:
    if valor is None:
        return ""
    if not isinstance(valor, str):
        raise ErrorValidacion(f"El campo «{campo}» debe ser un texto.")
    if len(valor) > maximo:
        raise ErrorValidacion(f"El campo «{campo}» supera los {maximo} caracteres permitidos.")
    return valor


def _fecha(valor: Any) -> str:
    if valor is None or valor == "":
        return ""
    if not isinstance(valor, str) or not _PATRON_FECHA.fullmatch(valor):
        raise ErrorValidacion("El campo «fecha» debe tener el formato AAAA-MM-DD.")
    try:
        _dt.date.fromisoformat(valor)
    except ValueError:
        raise ErrorValidacion("El campo «fecha» no es una fecha válida.") from None
    return valor


def _normalizar_respuesta(id_salvaguarda: str, valor: Any) -> Dict[str, Any]:
    if not isinstance(valor, Mapping):
        raise ErrorValidacion(f"La respuesta de la salvaguarda {id_salvaguarda} debe ser un objeto.")
    resultado: Dict[str, Any] = {}
    for dim in puntuacion.DIMENSIONES:
        indice = valor.get(dim, 0)
        if (
            isinstance(indice, bool)
            or not isinstance(indice, int)
            or not 0 <= indice <= puntuacion.INDICE_MAXIMO
        ):
            raise ErrorValidacion(
                f"El valor de «{dim}» en la salvaguarda {id_salvaguarda} debe ser un entero entre 0 y "
                f"{puntuacion.INDICE_MAXIMO}."
            )
        resultado[dim] = indice
    resultado["notas"] = _texto(valor.get("notas"), f"notas ({id_salvaguarda})", MAX_NOTAS)
    revisada = valor.get("revisada", False)
    if not isinstance(revisada, bool):
        raise ErrorValidacion(f"El campo «revisada» de la salvaguarda {id_salvaguarda} debe ser verdadero o falso.")
    resultado["revisada"] = revisada
    return resultado


def ids_salvaguardas(datos: Mapping[str, Any]) -> List[str]:
    """Lista de identificadores de salvaguarda del catálogo, en orden."""
    return [s["id"] for c in datos["controles"] for s in c["salvaguardas"]]


def normalizar(entrada: Any, ids_validos: Optional[set] = None) -> Dict[str, Any]:
    """Valida y limpia los campos editables de una evaluación.

    Devuelve un diccionario solo con los campos conocidos. Las respuestas de
    salvaguardas desconocidas (si se indica ``ids_validos``) se descartan.

    :raises ErrorValidacion: si algún campo tiene un tipo o valor no válido.
    """
    if entrada is None:
        entrada = {}
    if not isinstance(entrada, Mapping):
        raise ErrorValidacion("La evaluación debe ser un objeto JSON.")
    resultado: Dict[str, Any] = {}
    for campo, maximo in CAMPOS_TEXTO.items():
        resultado[campo] = _texto(entrada.get(campo), campo, maximo)
    resultado["nombre"] = resultado["nombre"].strip() or NOMBRE_POR_DEFECTO
    resultado["fecha"] = _fecha(entrada.get("fecha"))

    respuestas_entrada = entrada.get("respuestas")
    if respuestas_entrada is None:
        respuestas_entrada = {}
    if not isinstance(respuestas_entrada, Mapping):
        raise ErrorValidacion("El campo «respuestas» debe ser un objeto.")
    respuestas: Dict[str, Any] = {}
    for clave, valor in respuestas_entrada.items():
        if not isinstance(clave, str):
            continue
        if ids_validos is not None and clave not in ids_validos:
            continue
        respuestas[clave] = _normalizar_respuesta(clave, valor)
    resultado["respuestas"] = respuestas
    return resultado


class Almacen:
    """Repositorio de evaluaciones guardadas en una carpeta del disco."""

    def __init__(self, carpeta: os.PathLike | str, datos: Optional[Mapping[str, Any]] = None):
        """
        :param carpeta: carpeta donde se guardan los archivos ``<id>.json``; se crea
            si no existe.
        :param datos: catálogo de controles (opcional). Si se indica, se descartan
            las respuestas de salvaguardas desconocidas y ``listar`` incluye la madurez.
        """
        self.carpeta = Path(carpeta)
        self.carpeta.mkdir(parents=True, exist_ok=True)
        self.datos = datos
        self._ids_validos = set(ids_salvaguardas(datos)) if datos else None
        self._cerrojo = threading.RLock()

    # -- utilidades internas ------------------------------------------------

    def _ruta(self, id_evaluacion: Any) -> Path:
        if not id_valido(id_evaluacion):
            raise EvaluacionNoEncontrada("Identificador de evaluación no válido.")
        return self.carpeta / f"{id_evaluacion}.json"

    def _escribir(self, evaluacion: Dict[str, Any]) -> None:
        ruta = self._ruta(evaluacion["id"])
        contenido = json.dumps(evaluacion, ensure_ascii=False, indent=2)
        descriptor, temporal = tempfile.mkstemp(dir=str(self.carpeta), prefix=".tmp-", suffix=".json")
        try:
            with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as archivo:
                archivo.write(contenido)
                archivo.flush()
                os.fsync(archivo.fileno())
            os.replace(temporal, ruta)
        except BaseException:
            try:
                os.unlink(temporal)
            except OSError:
                pass
            raise

    def _componer(self, campos: Dict[str, Any], id_evaluacion: str, creada: str) -> Dict[str, Any]:
        return {
            "formato": FORMATO,
            "id": id_evaluacion,
            "nombre": campos["nombre"],
            "organizacion": campos["organizacion"],
            "evaluador": campos["evaluador"],
            "fecha": campos["fecha"],
            "notas_generales": campos["notas_generales"],
            "creada": creada,
            "modificada": ahora_iso(),
            "respuestas": campos["respuestas"],
        }

    # -- operaciones públicas -----------------------------------------------

    def crear(self, entrada: Any = None) -> Dict[str, Any]:
        """Crea una evaluación nueva con los campos opcionales de ``entrada``."""
        campos = normalizar(entrada, self._ids_validos)
        if not campos["fecha"]:
            campos["fecha"] = hoy_iso()
        evaluacion = self._componer(campos, uuid.uuid4().hex, ahora_iso())
        with self._cerrojo:
            self._escribir(evaluacion)
        return evaluacion

    def leer(self, id_evaluacion: Any) -> Dict[str, Any]:
        """Lee una evaluación.

        :raises EvaluacionNoEncontrada: si el id no es válido o no existe.
        """
        ruta = self._ruta(id_evaluacion)
        try:
            with open(ruta, encoding="utf-8") as archivo:
                return json.load(archivo)
        except FileNotFoundError:
            raise EvaluacionNoEncontrada("No existe ninguna evaluación con ese identificador.") from None

    def existe(self, id_evaluacion: Any) -> bool:
        """Indica si existe una evaluación con ese identificador."""
        return id_valido(id_evaluacion) and self._ruta(id_evaluacion).is_file()

    def reemplazar(self, id_evaluacion: Any, entrada: Any) -> Dict[str, Any]:
        """Sustituye los campos editables de una evaluación existente.

        Se conservan ``id`` y ``creada``; ``modificada`` se actualiza.
        """
        campos = normalizar(entrada, self._ids_validos)
        with self._cerrojo:
            anterior = self.leer(id_evaluacion)
            creada = anterior.get("creada") if isinstance(anterior.get("creada"), str) else ahora_iso()
            evaluacion = self._componer(campos, id_evaluacion, creada)
            self._escribir(evaluacion)
        return evaluacion

    def borrar(self, id_evaluacion: Any) -> None:
        """Borra una evaluación.

        :raises EvaluacionNoEncontrada: si el id no es válido o no existe.
        """
        ruta = self._ruta(id_evaluacion)
        with self._cerrojo:
            try:
                ruta.unlink()
            except FileNotFoundError:
                raise EvaluacionNoEncontrada("No existe ninguna evaluación con ese identificador.") from None

    def importar(self, entrada: Any) -> Dict[str, Any]:
        """Importa una evaluación exportada en JSON, asignándole un id nuevo.

        :raises ErrorValidacion: si el formato no es ``ciberevaluador/1`` o los datos no son válidos.
        """
        if not isinstance(entrada, Mapping) or entrada.get("formato") != FORMATO:
            raise ErrorValidacion(
                f"El archivo no es una evaluación válida de CiberEvaluador (se esperaba el formato «{FORMATO}»)."
            )
        campos = normalizar(entrada, self._ids_validos)
        evaluacion = self._componer(campos, uuid.uuid4().hex, ahora_iso())
        with self._cerrojo:
            self._escribir(evaluacion)
        return evaluacion

    def listar(self) -> List[Dict[str, Any]]:
        """Resumen de todas las evaluaciones, ordenado por ``modificada`` descendente.

        Los archivos dañados o ajenos se ignoran.
        """
        resumen = []
        for ruta in self.carpeta.glob("*.json"):
            id_evaluacion = ruta.stem
            if not id_valido(id_evaluacion):
                continue
            try:
                with open(ruta, encoding="utf-8") as archivo:
                    evaluacion = json.load(archivo)
            except (OSError, ValueError):
                continue
            if not isinstance(evaluacion, dict):
                continue
            madurez = None
            if self.datos is not None:
                madurez = puntuacion.calcular(self.datos, evaluacion.get("respuestas"))["madurez"]
            resumen.append(
                {
                    "id": id_evaluacion,
                    "nombre": evaluacion.get("nombre", ""),
                    "organizacion": evaluacion.get("organizacion", ""),
                    "fecha": evaluacion.get("fecha", ""),
                    "modificada": evaluacion.get("modificada", ""),
                    "madurez": madurez,
                }
            )
        resumen.sort(key=lambda e: str(e["modificada"]), reverse=True)
        return resumen
