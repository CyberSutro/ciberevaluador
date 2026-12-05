"""Pruebas del servidor HTTP (se arranca en un hilo, en un puerto libre)."""

from __future__ import annotations

import http.client
import io
import json
import socket
import subprocess
import sys

import pytest
from openpyxl import load_workbook

from ciberevaluador import __version__, servidor
from ciberevaluador.__main__ import crear_analizador

API_EVAL = "/api/evaluaciones"


def _crear(cliente, cuerpo=None):
    estado, _, e = cliente.json("POST", API_EVAL, cuerpo if cuerpo is not None else {"nombre": "Prueba"})
    assert estado == 201
    return e


# -- archivos estáticos -----------------------------------------------------------


def test_index_y_cabeceras_de_seguridad(cliente):
    estado, cab, cuerpo = cliente.peticion("GET", "/")
    assert estado == 200
    assert cab["Content-Type"].startswith("text/html")
    assert b"Prueba" in cuerpo
    assert cab["Content-Security-Policy"] == servidor.CSP
    assert "script-src 'self'" in cab["Content-Security-Policy"]
    assert "frame-ancestors 'none'" in cab["Content-Security-Policy"]
    assert cab["X-Content-Type-Options"] == "nosniff"
    assert cab["Referrer-Policy"] == "no-referrer"


@pytest.mark.parametrize(
    "ruta, tipo",
    [("/static/js/app.js", "text/javascript"), ("/static/css/estilos.css", "text/css"),
     ("/static/index.html", "text/html")],
)
def test_static_tipos_mime(cliente, ruta, tipo):
    estado, cab, _ = cliente.peticion("GET", ruta)
    assert estado == 200
    assert cab["Content-Type"].split(";")[0] == tipo


@pytest.mark.parametrize(
    "ruta",
    [
        "/static/../secreto.txt",
        "/static/js/../../secreto.txt",
        "/static/%2e%2e/secreto.txt",
        "/static/%2E%2E%2Fsecreto.txt",
        "/static/..%5Csecreto.txt",
        "/static/..\\secreto.txt",
        "/static//etc/passwd",
        "/static/%00",
        "/static/js",
        "/static/",
        "/static/no-existe.js",
        "/secreto.txt",
    ],
)
def test_static_no_sale_de_la_carpeta(cliente, ruta):
    estado, _, cuerpo = cliente.peticion("GET", ruta)
    assert estado == 404
    assert b"NO DEBE SERVIRSE" not in cuerpo


# -- API de solo lectura ---------------------------------------------------------


def test_api_controles(cliente, datos_sesion):
    estado, cab, datos = cliente.json("GET", "/api/controles")
    assert estado == 200
    assert cab["Content-Type"] == "application/json; charset=utf-8"
    assert cab["Cache-Control"] == "no-store"
    assert datos == datos_sesion


def test_api_info(cliente, servidor_prueba):
    estado, _, info = cliente.json("GET", "/api/info")
    assert estado == 200
    assert info == {"version": __version__, "carpeta_datos": str(servidor_prueba.almacen.carpeta)}


def test_ruta_desconocida_devuelve_404_json(cliente):
    estado, cab, cuerpo = cliente.json("GET", "/api/no-existe")
    assert estado == 404
    assert cab["Content-Type"].startswith("application/json")
    assert isinstance(cuerpo["error"], str) and cuerpo["error"]


# -- ciclo de vida de una evaluación ---------------------------------------------


def test_crud_completo(cliente):
    estado, _, lista = cliente.json("GET", API_EVAL)
    assert estado == 200 and lista == []

    e = _crear(cliente, {"nombre": "Empresa", "organizacion": "ACME"})
    assert len(e["id"]) == 32 and e["nombre"] == "Empresa"

    estado, _, leida = cliente.json("GET", f"{API_EVAL}/{e['id']}")
    assert estado == 200 and leida == e

    cambios = dict(e, nombre="Empresa 2", respuestas={"1.1": {"politica": 4, "implementado": 4,
                                                             "automatizado": 4, "reportado": 4}})
    estado, _, nueva = cliente.json("PUT", f"{API_EVAL}/{e['id']}", cambios)
    assert estado == 200
    assert nueva["nombre"] == "Empresa 2"
    assert nueva["creada"] == e["creada"]
    assert nueva["modificada"] >= e["modificada"]
    assert nueva["respuestas"]["1.1"]["politica"] == 4

    estado, _, lista = cliente.json("GET", API_EVAL)
    assert [x["id"] for x in lista] == [e["id"]]
    assert lista[0]["nombre"] == "Empresa 2"
    assert lista[0]["madurez"] > 0

    estado, cab, cuerpo = cliente.peticion("DELETE", f"{API_EVAL}/{e['id']}")
    assert estado == 204 and cuerpo == b""
    assert cliente.json("GET", f"{API_EVAL}/{e['id']}")[0] == 404
    assert cliente.json("DELETE", f"{API_EVAL}/{e['id']}")[0] == 404


def test_post_sin_cuerpo_crea_evaluacion_por_defecto(cliente):
    estado, _, e = cliente.json("POST", API_EVAL)
    assert estado == 201
    assert e["nombre"]


def test_put_sin_cuerpo_es_400(cliente):
    e = _crear(cliente)
    assert cliente.json("PUT", f"{API_EVAL}/{e['id']}")[0] == 400


@pytest.mark.parametrize(
    "ruta",
    [f"{API_EVAL}/{'0' * 32}", f"{API_EVAL}/{'A' * 32}", f"{API_EVAL}/..%2f..%2fsecreto",
     f"{API_EVAL}/%2e%2e", f"{API_EVAL}/{'0' * 32}/exportar.json", f"{API_EVAL}/xyz/exportar.xlsx"],
)
def test_ids_invalidos_o_inexistentes_dan_404(cliente, ruta):
    estado, _, cuerpo = cliente.json("GET", ruta)
    assert estado == 404
    assert "error" in cuerpo


def test_datos_no_validos_dan_400(cliente):
    estado, _, cuerpo = cliente.json("POST", API_EVAL, {"respuestas": {"1.1": {"politica": 9}}})
    assert estado == 400 and "politica" in cuerpo["error"]
    estado, _, _ = cliente.peticion("POST", API_EVAL, crudo=b"{no es json",
                                    cabeceras={"Content-Type": "application/json"})
    assert estado == 400
    estado, _, _ = cliente.peticion("POST", API_EVAL, crudo=b"\xff\xfe",
                                    cabeceras={"Content-Type": "application/json"})
    assert estado == 400


def test_importar(cliente):
    original = _crear(cliente, {"nombre": "Original", "respuestas": {"5.1": {"implementado": 3}}})
    estado, _, copia = cliente.json("POST", "/api/importar", original)
    assert estado == 201
    assert copia["id"] != original["id"]
    assert copia["respuestas"]["5.1"]["implementado"] == 3

    estado, _, cuerpo = cliente.json("POST", "/api/importar", {"formato": "otro", "nombre": "x"})
    assert estado == 400 and "formato" in cuerpo["error"]
    assert cliente.json("POST", "/api/importar")[0] == 400


def test_exportar_json(cliente):
    e = _crear(cliente, {"nombre": "Informe Ñandú/2026"})
    estado, cab, cuerpo = cliente.peticion("GET", f"{API_EVAL}/{e['id']}/exportar.json")
    assert estado == 200
    assert cab["Content-Disposition"].startswith("attachment;")
    assert 'filename="Informe' in cab["Content-Disposition"]
    assert "filename*=UTF-8''" in cab["Content-Disposition"]
    assert "/" not in cab["Content-Disposition"].split("filename=")[1].split(";")[0]
    assert json.loads(cuerpo.decode("utf-8")) == e


def test_exportar_xlsx(cliente):
    e = _crear(cliente, {"nombre": "Excel", "respuestas": {"1.1": {"politica": 4}}})
    estado, cab, cuerpo = cliente.peticion("GET", f"{API_EVAL}/{e['id']}/exportar.xlsx")
    assert estado == 200
    assert cab["Content-Type"] == servidor.TIPO_XLSX
    assert cab["Content-Disposition"].startswith("attachment;")
    libro = load_workbook(io.BytesIO(cuerpo))
    assert libro.sheetnames[0] == "Resumen" and libro.sheetnames[-1] == "Créditos"
    assert libro.sheetnames[1] == "Instrucciones"
    assert len(libro.sheetnames) == 21  # Resumen, Instrucciones, 18 controles, Créditos


# -- métodos y seguridad -----------------------------------------------------------


@pytest.mark.parametrize(
    "metodo, ruta",
    [("DELETE", "/api/controles"), ("POST", "/api/info"), ("PUT", API_EVAL), ("GET", "/api/importar"),
     ("PATCH", f"{API_EVAL}/{'0' * 32}"), ("POST", "/"), ("POST", "/static/js/app.js"), ("OPTIONS", "/api/info")],
)
def test_metodo_no_permitido_405(cliente, metodo, ruta):
    estado, cab, cuerpo = cliente.peticion(metodo, ruta)
    assert estado == 405
    assert cab["Allow"]
    assert "error" in json.loads(cuerpo)


@pytest.mark.parametrize(
    "host", ["evil.example", "evil.example:{p}", "127.0.0.1", "127.0.0.1:1", "localhost", "0.0.0.0:{p}",
             "127.0.0.1:{p}.evil.example", "[::1]:{p}"],
)
def test_host_no_permitido_403(cliente, host):
    cabeceras = {"Host": host.format(p=cliente.puerto)}
    for metodo, ruta in (("GET", "/"), ("GET", "/api/controles"), ("POST", API_EVAL)):
        estado, _, cuerpo = cliente.peticion(metodo, ruta, cabeceras=cabeceras)
        assert estado == 403, (metodo, ruta)
        assert "error" in json.loads(cuerpo)


def test_host_localhost_permitido(cliente):
    assert cliente.peticion("GET", "/api/info", cabeceras={"Host": f"localhost:{cliente.puerto}"})[0] == 200


@pytest.mark.parametrize("origen", ["http://evil.example", "null", "http://127.0.0.1:1", "https://127.0.0.1:{p}",
                                    "http://localhost.evil.example:{p}"])
def test_origin_ajeno_403(cliente, origen):
    e = _crear(cliente)
    cabeceras = {"Origin": origen.format(p=cliente.puerto)}
    assert cliente.json("POST", API_EVAL, {"nombre": "x"}, cabeceras)[0] == 403
    assert cliente.json("PUT", f"{API_EVAL}/{e['id']}", e, cabeceras)[0] == 403
    assert cliente.json("DELETE", f"{API_EVAL}/{e['id']}", cabeceras=cabeceras)[0] == 403
    assert cliente.json("POST", "/api/importar", e, cabeceras)[0] == 403
    # La evaluación sigue existiendo y solo hay una.
    assert cliente.json("GET", f"{API_EVAL}/{e['id']}")[0] == 200
    assert len(cliente.json("GET", API_EVAL)[2]) == 1


@pytest.mark.parametrize("cabecera_extra", [b"Origin: http://evil.example\r\n", b""])
def test_cuerpo_no_leido_no_se_interpreta_como_otra_peticion(cliente, cabecera_extra):
    """Un cuerpo rechazado sin leer (403 por Origin, 405...) no debe procesarse como
    una segunda petición en la misma conexión (evita eludir la comprobación de Origin)."""
    e = _crear(cliente)
    clave = b"%s: %s\r\n" % (servidor.CABECERA_TOKEN.encode(), cliente.token.encode())
    interior = b"DELETE %s/%s HTTP/1.1\r\nHost: %s\r\n%s\r\n" % (
        API_EVAL.encode(), e["id"].encode(), cliente.host.encode(), clave)
    ruta = b"/api/evaluaciones" if cabecera_extra else b"/api/info"
    peticion = (
        b"POST " + ruta + b" HTTP/1.1\r\nHost: " + cliente.host.encode() + b"\r\n" + clave + cabecera_extra
        + b"Content-Type: application/json\r\nContent-Length: %d\r\n\r\n" % len(interior) + interior
    )
    with socket.create_connection(("127.0.0.1", cliente.puerto), timeout=10) as s:
        s.sendall(peticion)
        datos = b""
        while True:
            trozo = s.recv(65536)
            if not trozo:
                break
            datos += trozo
    assert datos.count(b"HTTP/1.1 ") == 1
    assert datos.startswith(b"HTTP/1.1 403" if cabecera_extra else b"HTTP/1.1 405")
    assert cliente.json("GET", f"{API_EVAL}/{e['id']}")[0] == 200


def test_origin_propio_permitido(cliente):
    for origen in (f"http://127.0.0.1:{cliente.puerto}", f"http://localhost:{cliente.puerto}"):
        assert cliente.json("POST", API_EVAL, {"nombre": "x"}, {"Origin": origen})[0] == 201


def test_content_type_obligatorio_con_cuerpo(cliente):
    for tipo in ("text/plain", "application/x-www-form-urlencoded", "multipart/form-data; boundary=x"):
        estado, _, _ = cliente.peticion("POST", API_EVAL, crudo=b'{"nombre": "x"}', cabeceras={"Content-Type": tipo})
        assert estado == 415, tipo
    estado, _, _ = cliente.peticion("POST", API_EVAL, crudo=b'{"nombre": "x"}',
                                    cabeceras={"Content-Type": "application/json; charset=utf-8"})
    assert estado == 201
    assert cliente.json("GET", API_EVAL)[2][0]["nombre"] == "x"


def test_limite_de_tamano_413(cliente):
    conexion = http.client.HTTPConnection("127.0.0.1", cliente.puerto, timeout=10)
    try:
        conexion.putrequest("POST", API_EVAL, skip_host=True)
        conexion.putheader("Host", cliente.host)
        conexion.putheader(servidor.CABECERA_TOKEN, cliente.token)
        conexion.putheader("Content-Type", "application/json")
        conexion.putheader("Content-Length", str(servidor.MAX_CUERPO + 1))
        conexion.endheaders()
        respuesta = conexion.getresponse()
        assert respuesta.status == 413
        assert "error" in json.loads(respuesta.read())
    finally:
        conexion.close()
    assert cliente.json("GET", API_EVAL)[2] == []


def test_content_length_no_valido_400(cliente):
    conexion = http.client.HTTPConnection("127.0.0.1", cliente.puerto, timeout=10)
    try:
        conexion.putrequest("POST", API_EVAL, skip_host=True)
        conexion.putheader("Host", cliente.host)
        conexion.putheader(servidor.CABECERA_TOKEN, cliente.token)
        conexion.putheader("Content-Type", "application/json")
        conexion.putheader("Content-Length", "-5")
        conexion.endheaders()
        assert conexion.getresponse().status == 400
    finally:
        conexion.close()


def test_cuerpo_justo_por_debajo_del_limite_se_procesa(cliente):
    relleno = "x" * (servidor.MAX_CUERPO - 100)
    cuerpo = json.dumps({"nombre": "grande", "relleno": relleno}).encode("utf-8")
    assert len(cuerpo) <= servidor.MAX_CUERPO
    estado, _, _ = cliente.peticion("POST", API_EVAL, crudo=cuerpo, cabeceras={"Content-Type": "application/json"})
    assert estado == 201


@pytest.mark.parametrize(
    "linea, codigo",
    [(b"GET / X HTTP/1.1", 400), (b"FOO / HTTP/1.1", 501)],
)
def test_peticion_mal_formada_responde_json(servidor_prueba, linea, codigo):
    peticion = linea + b"\r\nHost: 127.0.0.1:%d\r\n\r\n" % servidor_prueba.puerto
    with socket.create_connection(("127.0.0.1", servidor_prueba.puerto), timeout=10) as s:
        s.sendall(peticion)
        datos = b""
        while True:
            trozo = s.recv(65536)
            if not trozo:
                break
            datos += trozo
    cabecera, _, cuerpo = datos.partition(b"\r\n\r\n")
    assert cabecera.split(b"\r\n", 1)[0].startswith(b"HTTP/1.1 %d " % codigo)
    assert b"Content-Security-Policy:" in cabecera
    assert "error" in json.loads(cuerpo.decode("utf-8"))


# -- arranque y CLI ----------------------------------------------------------------


def test_crear_servidor_busca_puerto_libre(tmp_path):
    ocupado = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        ocupado.bind(("127.0.0.1", 0))
        ocupado.listen(1)
        puerto = ocupado.getsockname()[1]
        if puerto > 65000:
            pytest.skip("puerto efímero demasiado alto para probar los siguientes")
        srv = servidor.crear_servidor(puerto, tmp_path / "datos")
        try:
            assert srv.server_address[0] == "127.0.0.1"
            assert puerto < srv.puerto <= puerto + 20
            assert srv.url == f"http://127.0.0.1:{srv.puerto}/"
        finally:
            srv.server_close()
    finally:
        ocupado.close()


def test_servidor_escucha_solo_en_localhost(servidor_prueba):
    assert servidor_prueba.server_address[0] == "127.0.0.1"


def test_cli_argumentos():
    args = crear_analizador().parse_args(["--puerto", "9000", "--no-navegador", "--datos", "x"])
    assert args.puerto == 9000 and args.no_navegador is True and str(args.datos) == "x"
    args = crear_analizador().parse_args([])
    assert args.puerto == servidor.PUERTO_POR_DEFECTO and args.no_navegador is False and args.datos is None
    with pytest.raises(SystemExit):
        crear_analizador().parse_args(["--puerto", "70000"])


def test_cli_version_y_ayuda():
    resultado = subprocess.run(
        [sys.executable, "-m", "ciberevaluador", "--version"], capture_output=True, text=True, timeout=60,
        cwd=str(servidor.RAIZ_PAQUETE.parent),
    )
    assert resultado.returncode == 0
    assert resultado.stdout.strip() == f"ciberevaluador {__version__}"
    resultado = subprocess.run(
        [sys.executable, "-m", "ciberevaluador", "--help"], capture_output=True, text=True, timeout=60,
        cwd=str(servidor.RAIZ_PAQUETE.parent), encoding="utf-8", errors="replace",
    )
    assert resultado.returncode == 0
    assert "uso:" in resultado.stdout and "--no-navegador" in resultado.stdout


# -- clave de sesión (acceso desde otros usuarios o procesos locales) -------------


@pytest.mark.parametrize(
    "metodo, ruta",
    [
        ("GET", "/api/controles"),
        ("GET", "/api/info"),
        ("GET", API_EVAL),
        ("POST", API_EVAL),
        ("POST", "/api/importar"),
        ("GET", API_EVAL + "/" + "a" * 32),
        ("PUT", API_EVAL + "/" + "a" * 32),
        ("DELETE", API_EVAL + "/" + "a" * 32),
        ("GET", API_EVAL + "/" + "a" * 32 + "/exportar.json"),
        ("GET", API_EVAL + "/" + "a" * 32 + "/exportar.xlsx"),
    ],
)
def test_api_sin_clave_da_401(cliente_sin_clave, metodo, ruta):
    cuerpo = {} if metodo in ("POST", "PUT") else None
    estado, _, datos = cliente_sin_clave.json(metodo, ruta, cuerpo)
    assert estado == 401
    assert "error" in datos


def test_api_con_clave_incorrecta_da_401(servidor_prueba, cliente):
    _crear(cliente)
    intruso = type(cliente)(servidor_prueba.puerto, "x" * len(servidor_prueba.token))
    assert intruso.json("GET", API_EVAL)[0] == 401
    assert type(cliente)(servidor_prueba.puerto, servidor_prueba.token + "x").json("GET", API_EVAL)[0] == 401


def test_intruso_no_puede_leer_modificar_ni_borrar(servidor_prueba, cliente, cliente_sin_clave):
    e = _crear(cliente, {"nombre": "Secreta", "organizacion": "Empresa"})
    ruta = f"{API_EVAL}/{e['id']}"
    assert cliente_sin_clave.json("GET", ruta)[0] == 401
    assert cliente_sin_clave.json("PUT", ruta, dict(e, nombre="Falsa"))[0] == 401
    assert cliente_sin_clave.json("DELETE", ruta)[0] == 401
    estado, _, actual = cliente.json("GET", ruta)
    assert estado == 200 and actual["nombre"] == "Secreta"


def test_interfaz_publica_sin_clave(cliente_sin_clave):
    assert cliente_sin_clave.peticion("GET", "/")[0] == 200
    assert cliente_sin_clave.peticion("GET", "/static/js/app.js")[0] == 200


def test_codigo_de_acceso_se_canjea_una_sola_vez(servidor_prueba, cliente_sin_clave):
    codigo = servidor_prueba.codigo_acceso
    assert servidor_prueba.url_acceso.endswith("#acceso=" + codigo)
    assert cliente_sin_clave.json("POST", "/api/sesion", {"codigo": "incorrecto"})[0] == 403
    estado, _, datos = cliente_sin_clave.json("POST", "/api/sesion", {"codigo": codigo})
    assert estado == 200 and datos == {"token": servidor_prueba.token}
    # Quien vea el enlace después ya no obtiene nada.
    assert cliente_sin_clave.json("POST", "/api/sesion", {"codigo": codigo})[0] == 403
    assert type(cliente_sin_clave)(servidor_prueba.puerto, datos["token"]).json("GET", API_EVAL)[0] == 200


@pytest.mark.parametrize("cuerpo", [None, {}, {"codigo": 5}, ["x"]])
def test_sesion_cuerpo_no_valido_403(cliente_sin_clave, cuerpo):
    assert cliente_sin_clave.json("POST", "/api/sesion", cuerpo)[0] in (400, 403)


def test_sesion_con_origen_ajeno_403(servidor_prueba, cliente_sin_clave):
    estado, _, _ = cliente_sin_clave.json(
        "POST", "/api/sesion", {"codigo": servidor_prueba.codigo_acceso}, {"Origin": "http://evil.example"}
    )
    assert estado == 403
    # El intento rechazado no consume el código.
    assert cliente_sin_clave.json("POST", "/api/sesion", {"codigo": servidor_prueba.codigo_acceso})[0] == 200


def test_clave_y_codigo_distintos_en_cada_arranque(tmp_path, datos_sesion, carpeta_static):
    a = servidor.ServidorCiberevaluador(0, tmp_path / "a", datos_sesion, carpeta_static=carpeta_static)
    b = servidor.ServidorCiberevaluador(0, tmp_path / "b", datos_sesion, carpeta_static=carpeta_static)
    try:
        assert a.token != b.token and a.codigo_acceso != b.codigo_acceso
        assert len(a.token) >= 40 and a.token != a.codigo_acceso
    finally:
        a.server_close()
        b.server_close()


def test_cierre_de_conexion_del_navegador_no_ensucia_la_consola(servidor_prueba, capsys):
    """Un ConnectionResetError (pestaña cerrada) no debe imprimir una traza."""
    for error in (ConnectionResetError(), ConnectionAbortedError(), BrokenPipeError()):
        try:
            raise error
        except OSError:
            servidor_prueba.handle_error(None, ("127.0.0.1", 1))
    assert capsys.readouterr().err == ""
    try:
        raise ValueError("fallo real")
    except ValueError:
        servidor_prueba.handle_error(None, ("127.0.0.1", 1))
    assert "fallo real" in capsys.readouterr().err

def test_exportar_pdf(cliente):
    e = _crear(cliente, {"nombre": "Informe Ñandú", "respuestas": {"1.1": {"politica": 4, "revisada": True}}})
    estado, cab, cuerpo = cliente.peticion("GET", f"{API_EVAL}/{e['id']}/exportar.pdf")
    assert estado == 200
    assert cab["Content-Type"] == servidor.TIPO_PDF
    assert cab["Content-Disposition"].startswith("attachment;")
    assert ".pdf" in cab["Content-Disposition"]
    assert cuerpo.startswith(b"%PDF-1.4") and cuerpo.rstrip().endswith(b"%%EOF")
