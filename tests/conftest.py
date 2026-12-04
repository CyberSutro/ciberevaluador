"""Utilidades compartidas por las pruebas."""

from __future__ import annotations

import copy
import http.client
import json
import sys
import threading
from pathlib import Path
from typing import Any, Dict, Optional

import pytest

RAIZ_REPO = Path(__file__).resolve().parent.parent
if str(RAIZ_REPO) not in sys.path:
    sys.path.insert(0, str(RAIZ_REPO))

from ciberevaluador import servidor  # noqa: E402


@pytest.fixture(scope="session")
def datos_sesion() -> Dict[str, Any]:
    """Catálogo real de controles (solo lectura)."""
    return servidor.cargar_controles()


@pytest.fixture
def datos(datos_sesion) -> Dict[str, Any]:
    """Copia del catálogo real que cada prueba puede modificar sin efectos colaterales."""
    return copy.deepcopy(datos_sesion)


class Cliente:
    """Cliente HTTP mínimo para hablar con el servidor de pruebas."""

    def __init__(self, puerto: int, token: Optional[str] = None):
        self.puerto = puerto
        self.host = f"127.0.0.1:{puerto}"
        self.token = token

    def peticion(
        self,
        metodo: str,
        ruta: str,
        cuerpo: Any = None,
        cabeceras: Optional[Dict[str, str]] = None,
        crudo: Optional[bytes] = None,
    ):
        """Envía una petición y devuelve ``(estado, cabeceras, bytes del cuerpo)``.

        ``cuerpo`` se serializa como JSON; ``crudo`` se envía tal cual.
        """
        conexion = http.client.HTTPConnection("127.0.0.1", self.puerto, timeout=10)
        enviar_cabeceras = {"Host": self.host}
        if self.token:
            enviar_cabeceras[servidor.CABECERA_TOKEN] = self.token
        datos_cuerpo = None
        if cuerpo is not None:
            datos_cuerpo = json.dumps(cuerpo).encode("utf-8")
            enviar_cabeceras["Content-Type"] = "application/json"
        if crudo is not None:
            datos_cuerpo = crudo
        enviar_cabeceras.update(cabeceras or {})
        try:
            conexion.request(metodo, ruta, body=datos_cuerpo, headers=enviar_cabeceras)
            respuesta = conexion.getresponse()
            contenido = respuesta.read()
            return respuesta.status, respuesta.headers, contenido
        finally:
            conexion.close()

    def json(self, metodo: str, ruta: str, cuerpo: Any = None, cabeceras: Optional[Dict[str, str]] = None):
        """Como ``peticion`` pero decodifica la respuesta JSON (``None`` si está vacía)."""
        estado, cabeceras_resp, contenido = self.peticion(metodo, ruta, cuerpo, cabeceras)
        return estado, cabeceras_resp, (json.loads(contenido.decode("utf-8")) if contenido else None)


@pytest.fixture
def carpeta_static(tmp_path) -> Path:
    """Carpeta ``static`` de prueba (independiente de la interfaz real) y un archivo
    «secreto» fuera de ella para comprobar el confinamiento de rutas."""
    static = tmp_path / "static"
    (static / "js").mkdir(parents=True)
    (static / "css").mkdir()
    (static / "index.html").write_text("<!DOCTYPE html><title>Prueba</title>", encoding="utf-8")
    (static / "js" / "app.js").write_text("export const x = 1;\n", encoding="utf-8")
    (static / "css" / "estilos.css").write_text("body { color: black; }\n", encoding="utf-8")
    (tmp_path / "secreto.txt").write_text("NO DEBE SERVIRSE", encoding="utf-8")
    return static


@pytest.fixture
def servidor_prueba(tmp_path, carpeta_static, datos_sesion):
    """Arranca el servidor en un hilo, en un puerto libre, con una carpeta de datos temporal."""
    srv = servidor.ServidorCiberevaluador(
        0, tmp_path / "datos", datos_sesion, carpeta_static=carpeta_static
    )
    hilo = threading.Thread(target=srv.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
    hilo.start()
    try:
        yield srv
    finally:
        srv.shutdown()
        srv.server_close()
        hilo.join(timeout=5)


@pytest.fixture
def cliente(servidor_prueba) -> Cliente:
    """Cliente con la clave de sesión (como el navegador tras abrir el enlace)."""
    return Cliente(servidor_prueba.puerto, servidor_prueba.token)


@pytest.fixture
def cliente_sin_clave(servidor_prueba) -> Cliente:
    """Cliente sin clave: otro usuario o proceso del mismo equipo."""
    return Cliente(servidor_prueba.puerto)
