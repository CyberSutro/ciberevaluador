"""Servidor HTTP local de CiberEvaluador (solo librería estándar).

Escucha únicamente en ``127.0.0.1`` y sirve la interfaz web (``static/``) y una API
JSON para gestionar evaluaciones. Medidas de seguridad aplicadas:

* Validación de la cabecera ``Host`` (protección frente a *DNS rebinding*).
* En métodos que modifican datos: ``Content-Type: application/json`` obligatorio
  cuando hay cuerpo y, si llega cabecera ``Origin``, debe ser la propia aplicación.
* Límite de 5 MB para el cuerpo de las peticiones.
* Identificadores validados con ``^[0-9a-f]{32}$`` y archivos estáticos confinados
  a la carpeta ``static``.
* Cabeceras CSP, ``X-Content-Type-Options``, ``Referrer-Policy`` y ``Cache-Control``.
"""

from __future__ import annotations

import hmac
import json
import re
import secrets
import socketserver
import sys
import threading
import traceback
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, Optional, Tuple
from urllib.parse import quote, unquote, urlsplit

from . import __version__, almacen, exportar, exportar_pdf

#: Carpeta del paquete.
RAIZ_PAQUETE = Path(__file__).resolve().parent

#: Carpeta de los archivos estáticos de la interfaz.
CARPETA_STATIC = RAIZ_PAQUETE / "static"

#: Catálogo de controles CIS v8.
RUTA_CONTROLES = RAIZ_PAQUETE / "data" / "controles_v8.json"
RUTA_RESUMENES = RAIZ_PAQUETE / "data" / "resumenes_es.json"

#: Dirección en la que escucha el servidor (nunca se expone a la red).
HOST = "127.0.0.1"

#: Puerto por defecto.
PUERTO_POR_DEFECTO = 8765

#: Tamaño máximo del cuerpo de una petición (5 MB).
MAX_CUERPO = 5 * 1024 * 1024

#: Política de seguridad de contenidos.
#: Cabecera con la clave de sesión que exige toda ruta ``/api/`` (salvo ``/api/sesion``).
CABECERA_TOKEN = "X-CiberEvaluador-Token"

MENSAJE_SIN_ACCESO = (
    "Acceso no autorizado. Abre CiberEvaluador con el enlace que aparece en la ventana "
    "de comandos al iniciarlo."
)
MENSAJE_CODIGO_NO_VALIDO = (
    "El enlace de acceso no es válido o ya se usó. Cierra CiberEvaluador (Ctrl+C) y "
    "vuelve a iniciarlo para obtener un enlace nuevo."
)

#: Rutas que no exigen la clave de sesión: la interfaz (código abierto, sin datos)
#: y el canje del código de un solo uso por la clave.
RUTAS_PUBLICAS = frozenset({"index", "static", "sesion"})

CSP = (
    "default-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'self'; "
    "object-src 'none'; frame-ancestors 'none'"
)

#: Tipos MIME de los archivos estáticos.
TIPOS_MIME = {
    ".html": "text/html; charset=utf-8",
    ".htm": "text/html; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".mjs": "text/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".gif": "image/gif",
    ".webp": "image/webp",
    ".ico": "image/x-icon",
    ".woff": "font/woff",
    ".woff2": "font/woff2",
    ".txt": "text/plain; charset=utf-8",
    ".map": "application/json; charset=utf-8",
}

TIPO_JSON = "application/json; charset=utf-8"
TIPO_XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
TIPO_PDF = "application/pdf"

#: Mensajes de error en español para los códigos HTTP habituales.
MENSAJES = {
    400: "Petición no válida.",
    401: "Acceso no autorizado.",
    403: "Acceso denegado.",
    404: "Recurso no encontrado.",
    405: "Método no permitido para este recurso.",
    408: "Tiempo de espera agotado.",
    411: "Falta la cabecera Content-Length.",
    413: "El cuerpo de la petición supera el límite de 5 MB.",
    414: "La dirección solicitada es demasiado larga.",
    415: "El cuerpo de la petición debe ser JSON (Content-Type: application/json).",
    431: "Las cabeceras de la petición son demasiado grandes.",
    500: "Error interno del servidor.",
    501: "Método no soportado.",
    505: "Versión de HTTP no soportada.",
}

_RUTA_EVALUACION = re.compile(r"^/api/evaluaciones/([^/]+)$")
_RUTA_EXPORTAR = re.compile(r"^/api/evaluaciones/([^/]+)/exportar\.(xlsx|json|pdf)$")

#: Métodos permitidos en cada ruta.
_METODOS = {
    "index": ("GET",),
    "static": ("GET",),
    "controles": ("GET",),
    "info": ("GET",),
    "evaluaciones": ("GET", "POST"),
    "evaluacion": ("GET", "PUT", "DELETE"),
    "exportar": ("GET",),
    "importar": ("POST",),
    "sesion": ("POST",),
}


class ErrorHttp(Exception):
    """Error que se convierte en una respuesta ``{"error": ...}``."""

    def __init__(self, codigo: int, mensaje: Optional[str] = None, cabeceras: Optional[Dict[str, str]] = None):
        super().__init__(mensaje or MENSAJES.get(codigo, ""))
        self.codigo = codigo
        self.mensaje = mensaje or MENSAJES.get(codigo, HTTPStatus(codigo).phrase)
        self.cabeceras = cabeceras or {}


def cargar_controles(ruta: Path = RUTA_CONTROLES, ruta_resumenes: Path = RUTA_RESUMENES) -> Dict[str, Any]:
    """Carga el catálogo de controles CIS v8 y le añade los resúmenes propios en español
    (``resumen_es`` en controles y salvaguardas). El texto original de CIS no se modifica."""
    with open(ruta, encoding="utf-8") as archivo:
        datos = json.load(archivo)
    try:
        with open(ruta_resumenes, encoding="utf-8") as archivo:
            resumenes = json.load(archivo)
    except FileNotFoundError:
        return datos
    for control in datos.get("controles", []):
        resumen = resumenes.get("controles", {}).get(str(control.get("numero")))
        if resumen:
            control["resumen_es"] = resumen
        for salvaguarda in control.get("salvaguardas", []):
            resumen = resumenes.get("salvaguardas", {}).get(salvaguarda.get("id"))
            if resumen:
                salvaguarda["resumen_es"] = resumen
    return datos


def _resolver_ruta(ruta: str) -> Tuple[Optional[str], Dict[str, str]]:
    """Identifica la ruta solicitada. Devuelve ``(nombre, parámetros)``."""
    if ruta == "/" or ruta == "/index.html":
        return "index", {}
    if ruta.startswith("/static/"):
        return "static", {"archivo": ruta[len("/static/"):]}
    fijas = {
        "/api/controles": "controles",
        "/api/info": "info",
        "/api/evaluaciones": "evaluaciones",
        "/api/importar": "importar",
        "/api/sesion": "sesion",
    }
    if ruta in fijas:
        return fijas[ruta], {}
    coincidencia = _RUTA_EXPORTAR.match(ruta)
    if coincidencia:
        return "exportar", {"id": coincidencia.group(1), "formato": coincidencia.group(2)}
    coincidencia = _RUTA_EVALUACION.match(ruta)
    if coincidencia:
        return "evaluacion", {"id": coincidencia.group(1)}
    return None, {}


class ManejadorPeticiones(BaseHTTPRequestHandler):
    """Atiende cada petición HTTP."""

    server: "ServidorCiberevaluador"
    server_version = "CiberEvaluador/" + __version__
    sys_version = ""
    protocol_version = "HTTP/1.1"

    def version_string(self) -> str:
        return self.server_version

    # -- registro -------------------------------------------------------------

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002 (firma heredada)
        if self.server.detallado:
            sys.stderr.write("[%s] %s\n" % (self.log_date_time_string(), format % args))

    # -- respuestas -------------------------------------------------------------

    def _cabeceras_seguridad(self, api: bool) -> None:
        self.send_header("Content-Security-Policy", CSP)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("Cache-Control", "no-store" if api else "no-cache")

    def _enviar(
        self,
        codigo: int,
        cuerpo: bytes = b"",
        tipo: Optional[str] = None,
        cabeceras: Optional[Dict[str, str]] = None,
        api: bool = True,
    ) -> None:
        if getattr(self, "_cuerpo_pendiente", False):
            # Si el cuerpo de la petición no se ha leído (p. ej. se rechazó antes),
            # sus bytes quedarían en el socket y se interpretarían como otra
            # petición: se cierra la conexión tras responder.
            self.close_connection = True
        self.send_response(codigo)
        self._cabeceras_seguridad(api)
        if tipo:
            self.send_header("Content-Type", tipo)
        for nombre, valor in (cabeceras or {}).items():
            self.send_header(nombre, valor)
        if codigo != 204:
            self.send_header("Content-Length", str(len(cuerpo)))
        if self.close_connection:
            self.send_header("Connection", "close")
        self.end_headers()
        if self.command != "HEAD" and codigo != 204 and cuerpo:
            self.wfile.write(cuerpo)

    def _enviar_json(self, codigo: int, objeto: Any, cabeceras: Optional[Dict[str, str]] = None) -> None:
        cuerpo = json.dumps(objeto, ensure_ascii=False).encode("utf-8")
        self._enviar(codigo, cuerpo, TIPO_JSON, cabeceras)

    def _enviar_error(self, codigo: int, mensaje: str, cabeceras: Optional[Dict[str, str]] = None) -> None:
        self._enviar_json(codigo, {"error": mensaje}, cabeceras)

    def send_error(self, code: int, message: Optional[str] = None, explain: Optional[str] = None) -> None:
        """Sustituye la página de error HTML por una respuesta JSON en español
        (se usa para errores detectados por ``http.server``, p. ej. peticiones mal formadas)."""
        self.close_connection = True
        try:
            self._enviar_error(code, MENSAJES.get(code, message or "Error."))
        except OSError:
            pass

    # -- comprobaciones de seguridad ------------------------------------------

    def _comprobar_host(self) -> None:
        if self.headers.get("Host", "") not in self.server.hosts_permitidos:
            raise ErrorHttp(403, "Cabecera Host no permitida.")

    def _comprobar_token(self) -> None:
        """Exige la clave de sesión: sin ella, otro usuario o proceso del mismo equipo
        podría leer o modificar las evaluaciones a través de 127.0.0.1."""
        recibido = self.headers.get(CABECERA_TOKEN, "")
        if not hmac.compare_digest(recibido.encode("utf-8", "replace"), self.server.token.encode("ascii")):
            raise ErrorHttp(401, MENSAJE_SIN_ACCESO)

    def _comprobar_origen(self) -> None:
        origen = self.headers.get("Origin")
        if origen is not None and origen not in self.server.origenes_permitidos:
            raise ErrorHttp(403, "Origen no permitido.")

    def _leer_json(self) -> Any:
        """Lee y decodifica el cuerpo JSON. Devuelve ``None`` si no hay cuerpo."""
        if self.headers.get("Transfer-Encoding"):
            self.close_connection = True
            raise ErrorHttp(411)
        longitud_texto = self.headers.get("Content-Length")
        if longitud_texto is None:
            return None
        try:
            longitud = int(longitud_texto)
            if longitud < 0:
                raise ValueError
        except ValueError:
            self.close_connection = True
            raise ErrorHttp(400, "Cabecera Content-Length no válida.") from None
        if longitud > MAX_CUERPO:
            self.close_connection = True
            raise ErrorHttp(413)
        if longitud == 0:
            return None
        tipo = self.headers.get("Content-Type", "").split(";", 1)[0].strip().lower()
        if tipo != "application/json":
            self.close_connection = True
            raise ErrorHttp(415)
        datos = self.rfile.read(longitud)
        self._cuerpo_pendiente = False
        try:
            return json.loads(datos.decode("utf-8"))
        except (UnicodeDecodeError, ValueError):
            raise ErrorHttp(400, "El cuerpo de la petición no es un JSON válido.") from None

    # -- despacho -------------------------------------------------------------

    def do_GET(self) -> None:  # noqa: N802 (nombre impuesto por http.server)
        self._despachar("GET")

    def do_POST(self) -> None:  # noqa: N802
        self._despachar("POST")

    def do_PUT(self) -> None:  # noqa: N802
        self._despachar("PUT")

    def do_DELETE(self) -> None:  # noqa: N802
        self._despachar("DELETE")

    def do_PATCH(self) -> None:  # noqa: N802
        self._despachar("PATCH")

    def do_HEAD(self) -> None:  # noqa: N802
        self._despachar("HEAD")

    def do_OPTIONS(self) -> None:  # noqa: N802
        self._despachar("OPTIONS")

    def _despachar(self, metodo: str) -> None:
        longitud = self.headers.get("Content-Length", "").strip()
        self._cuerpo_pendiente = bool(self.headers.get("Transfer-Encoding")) or longitud not in ("", "0")
        try:
            self._comprobar_host()
            ruta = urlsplit(self.path).path
            nombre, parametros = _resolver_ruta(ruta)
            if nombre is None:
                raise ErrorHttp(404)
            permitidos = _METODOS[nombre]
            if metodo not in permitidos:
                raise ErrorHttp(405, cabeceras={"Allow": ", ".join(permitidos)})
            if nombre not in RUTAS_PUBLICAS:
                self._comprobar_token()
            cuerpo = None
            if metodo in ("POST", "PUT", "DELETE"):
                self._comprobar_origen()
                cuerpo = self._leer_json()
            getattr(self, "_ruta_" + nombre)(metodo, parametros, cuerpo)
        except ErrorHttp as error:
            self._enviar_error(error.codigo, error.mensaje, error.cabeceras)
        except almacen.ErrorValidacion as error:
            self._enviar_error(400, str(error))
        except almacen.EvaluacionNoEncontrada:
            self._enviar_error(404, "No existe ninguna evaluación con ese identificador.")
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            self.close_connection = True
        except Exception:  # noqa: BLE001 (cualquier fallo inesperado se notifica como 500)
            traceback.print_exc(file=sys.stderr)
            self.close_connection = True
            try:
                self._enviar_error(500, MENSAJES[500])
            except OSError:
                pass

    # -- archivos estáticos ---------------------------------------------------

    def _servir_archivo(self, relativa: str) -> None:
        raiz = self.server.carpeta_static.resolve()
        relativa = unquote(relativa)
        if "\x00" in relativa or relativa.startswith(("/", "\\")):
            raise ErrorHttp(404)
        try:
            ruta = (raiz / relativa).resolve()
        except (OSError, ValueError):
            raise ErrorHttp(404) from None
        if raiz not in ruta.parents or not ruta.is_file():
            raise ErrorHttp(404)
        tipo = TIPOS_MIME.get(ruta.suffix.lower(), "application/octet-stream")
        self._enviar(200, ruta.read_bytes(), tipo, api=False)

    def _ruta_index(self, metodo, parametros, cuerpo) -> None:
        self._servir_archivo("index.html")

    def _ruta_static(self, metodo, parametros, cuerpo) -> None:
        self._servir_archivo(parametros["archivo"])

    # -- API ------------------------------------------------------------------

    def _ruta_controles(self, metodo, parametros, cuerpo) -> None:
        self._enviar(200, self.server.controles_json, TIPO_JSON)

    def _ruta_sesion(self, metodo, parametros, cuerpo) -> None:
        codigo = cuerpo.get("codigo") if isinstance(cuerpo, dict) else None
        token = self.server.canjear_codigo(codigo) if isinstance(codigo, str) else None
        if token is None:
            raise ErrorHttp(403, MENSAJE_CODIGO_NO_VALIDO)
        self._enviar_json(200, {"token": token})

    def _ruta_info(self, metodo, parametros, cuerpo) -> None:
        self._enviar_json(200, {"version": __version__, "carpeta_datos": str(self.server.almacen.carpeta)})

    def _ruta_evaluaciones(self, metodo, parametros, cuerpo) -> None:
        if metodo == "GET":
            self._enviar_json(200, self.server.almacen.listar())
        else:
            self._enviar_json(201, self.server.almacen.crear(cuerpo))

    def _ruta_evaluacion(self, metodo, parametros, cuerpo) -> None:
        id_evaluacion = parametros["id"]
        if metodo == "GET":
            self._enviar_json(200, self.server.almacen.leer(id_evaluacion))
        elif metodo == "PUT":
            if cuerpo is None:
                raise ErrorHttp(400, "Falta el cuerpo de la petición con la evaluación.")
            self._enviar_json(200, self.server.almacen.reemplazar(id_evaluacion, cuerpo))
        else:
            self.server.almacen.borrar(id_evaluacion)
            self._enviar(204)

    def _ruta_importar(self, metodo, parametros, cuerpo) -> None:
        if cuerpo is None:
            raise ErrorHttp(400, "Falta el cuerpo de la petición con la evaluación que se va a importar.")
        self._enviar_json(201, self.server.almacen.importar(cuerpo))

    def _ruta_exportar(self, metodo, parametros, cuerpo) -> None:
        evaluacion = self.server.almacen.leer(parametros["id"])
        formato = parametros["formato"]
        nombres = exportar.nombre_archivo(evaluacion, formato)
        disposicion = 'attachment; filename="{}"; filename*=UTF-8\'\'{}'.format(
            nombres["ascii"], quote(nombres["utf8"], safe="")
        )
        if formato == "xlsx":
            contenido = exportar.exportar_excel(self.server.controles, evaluacion)
            tipo = TIPO_XLSX
        elif formato == "pdf":
            contenido = exportar_pdf.exportar_pdf(self.server.controles, evaluacion)
            tipo = TIPO_PDF
        else:
            contenido = json.dumps(evaluacion, ensure_ascii=False, indent=2).encode("utf-8")
            tipo = TIPO_JSON
        self._enviar(200, contenido, tipo, {"Content-Disposition": disposicion})


class ServidorCiberevaluador(ThreadingHTTPServer):
    """Servidor HTTP multihilo ligado a 127.0.0.1."""

    daemon_threads = True
    # En Windows, SO_REUSEADDR permitiría enlazar un puerto ya ocupado.
    allow_reuse_address = False
    allow_reuse_port = False

    def __init__(
        self,
        puerto: int,
        carpeta_datos: Path,
        controles: Optional[Dict[str, Any]] = None,
        carpeta_static: Path = CARPETA_STATIC,
        detallado: bool = False,
    ):
        self.controles = controles if controles is not None else cargar_controles()
        self.controles_json = json.dumps(self.controles, ensure_ascii=False).encode("utf-8")
        self.almacen = almacen.Almacen(carpeta_datos, self.controles)
        self.carpeta_static = Path(carpeta_static)
        self.detallado = detallado
        super().__init__((HOST, puerto), ManejadorPeticiones)
        puerto_real = self.server_address[1]
        self.puerto = puerto_real
        # Clave de sesión (aleatoria en cada arranque) y código de un solo uso con el
        # que el navegador la obtiene. El código viaja en el fragmento (#) del enlace
        # que se abre al iniciar, que nunca se envía en peticiones HTTP.
        self.token = secrets.token_urlsafe(32)
        self.codigo_acceso = secrets.token_urlsafe(24)
        self._codigo_canjeado = False
        self._cerrojo_codigo = threading.Lock()
        self.hosts_permitidos = frozenset({f"127.0.0.1:{puerto_real}", f"localhost:{puerto_real}"})
        self.origenes_permitidos = frozenset({f"http://127.0.0.1:{puerto_real}", f"http://localhost:{puerto_real}"})

    def handle_error(self, request: Any, client_address: Any) -> None:
        # Que el navegador cierre una conexión (pestaña cerrada, recarga, conexión
        # inactiva) es normal: no se llena la consola con trazas por ello.
        if isinstance(sys.exc_info()[1], (ConnectionResetError, ConnectionAbortedError, BrokenPipeError)):
            return
        super().handle_error(request, client_address)

    def server_bind(self) -> None:
        # Se evita ``socket.getfqdn()`` de HTTPServer.server_bind, que puede tardar
        # varios segundos en algunas redes y no aporta nada en localhost.
        socketserver.TCPServer.server_bind(self)
        host, puerto = self.server_address[:2]
        self.server_name = host
        self.server_port = puerto

    @property
    def url(self) -> str:
        """Dirección de la interfaz web."""
        return f"http://127.0.0.1:{self.puerto}/"

    @property
    def url_acceso(self) -> str:
        """Dirección de la interfaz con el código de acceso de un solo uso."""
        return f"{self.url}#acceso={self.codigo_acceso}"

    def canjear_codigo(self, codigo: str) -> Optional[str]:
        """Devuelve la clave de sesión si ``codigo`` es el código de acceso y aún no se
        ha usado; después queda inservible (quien vea el enlace más tarde no gana nada)."""
        with self._cerrojo_codigo:
            if self._codigo_canjeado:
                return None
            if not hmac.compare_digest(codigo.encode("utf-8", "replace"), self.codigo_acceso.encode("ascii")):
                return None
            self._codigo_canjeado = True
            return self.token


def crear_servidor(
    puerto: int = PUERTO_POR_DEFECTO,
    carpeta_datos: Optional[Path] = None,
    intentos: int = 21,
    detallado: bool = False,
) -> ServidorCiberevaluador:
    """Crea el servidor en ``puerto`` o, si está ocupado, en alguno de los siguientes.

    :param puerto: primer puerto que se prueba (0 = puerto libre asignado por el sistema).
    :param carpeta_datos: carpeta de las evaluaciones (por defecto, la del sistema).
    :param intentos: número total de puertos que se prueban.
    :raises OSError: si ningún puerto está disponible.
    """
    carpeta = Path(carpeta_datos) if carpeta_datos else almacen.carpeta_por_defecto()
    # Se crea aquí para que un fallo de la carpeta no se confunda con un puerto ocupado.
    carpeta.mkdir(parents=True, exist_ok=True)
    controles = cargar_controles()
    candidatos = [0] if puerto == 0 else range(puerto, min(puerto + max(intentos, 1), 65536))
    ultimo_error: Optional[OSError] = None
    for candidato in candidatos:
        try:
            return ServidorCiberevaluador(candidato, carpeta, controles, detallado=detallado)
        except OSError as error:
            ultimo_error = error
    ultimo = candidatos[-1] if candidatos else puerto
    raise OSError(
        f"No hay ningún puerto libre entre {puerto} y {ultimo}. Indica otro con --puerto."
    ) from ultimo_error


__all__ = [
    "CSP",
    "MAX_CUERPO",
    "PUERTO_POR_DEFECTO",
    "ServidorCiberevaluador",
    "cargar_controles",
    "crear_servidor",
]
