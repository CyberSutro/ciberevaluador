"""Paridad entre ``puntuacion.py`` y ``static/js/puntuacion.js``.

Carga el módulo ES con Node (``node --input-type=module``), calcula los mismos
casos con ambas implementaciones y compara los resultados. Se omite si Node no
está instalado o si el archivo JS todavía no existe.
"""

from __future__ import annotations

import json
import math
import os
import random
import shutil
import subprocess

import pytest

from ciberevaluador import puntuacion, servidor

RUTA_JS = servidor.CARPETA_STATIC / "js" / "puntuacion.js"
NODE = shutil.which("node")

pytestmark = [
    pytest.mark.skipif(NODE is None, reason="Node.js no está instalado"),
    pytest.mark.skipif(not RUTA_JS.is_file(), reason="static/js/puntuacion.js todavía no existe"),
]

#: Script de Node: lee {datos, casos} por la entrada estándar y escribe la lista de resultados.
SCRIPT_NODE = """
import { readFileSync } from "node:fs";
const { calcular } = await import(process.env.CIBEREVALUADOR_PUNTUACION_JS);
const entrada = JSON.parse(readFileSync(0, "utf8"));
const salida = entrada.casos.map((respuestas) => calcular(entrada.datos, respuestas));
process.stdout.write(JSON.stringify(salida));
"""

SEMILLA = 20261204
CASOS_ALEATORIOS = 30
TOLERANCIA = 1e-12


def _casos(datos):
    """Casos deterministas: vacío, todo a 0, todo al máximo y respuestas aleatorias."""
    ids = [s["id"] for c in datos["controles"] for s in c["salvaguardas"]]
    dims = puntuacion.DIMENSIONES
    generador = random.Random(SEMILLA)
    casos = [
        {},
        {i: {d: 0 for d in dims} for i in ids},
        {i: {d: 4 for d in dims} for i in ids},
        {i: {"revisada": True} for i in ids[::7]},
    ]
    for _ in range(CASOS_ALEATORIOS):
        caso = {}
        proporcion = generador.random()
        for i in ids:
            if generador.random() > proporcion:
                continue  # salvaguarda sin respuesta: valores por defecto
            respuesta = {d: generador.randint(0, 4) for d in dims if generador.random() < 0.9}
            respuesta["notas"] = generador.choice(["", "nota", "ñandú €"])
            respuesta["revisada"] = generador.random() < 0.3
            caso[i] = respuesta
        casos.append(caso)
    return casos


def _comparar(py, js, ruta="resultado"):
    if isinstance(py, dict):
        assert isinstance(js, dict), ruta
        assert set(py) == set(js), f"{ruta}: claves distintas {sorted(set(py) ^ set(js))}"
        for clave in py:
            _comparar(py[clave], js[clave], f"{ruta}.{clave}")
    elif isinstance(py, list):
        assert isinstance(js, list) and len(py) == len(js), ruta
        for indice, (a, b) in enumerate(zip(py, js)):
            _comparar(a, b, f"{ruta}[{indice}]")
    elif isinstance(py, bool) or py is None or isinstance(py, str):
        assert py == js, f"{ruta}: Python={py!r} JS={js!r}"
    elif isinstance(py, (int, float)):
        assert isinstance(js, (int, float)) and not isinstance(js, bool), f"{ruta}: JS={js!r}"
        assert math.isclose(py, js, rel_tol=TOLERANCIA, abs_tol=TOLERANCIA), f"{ruta}: Python={py!r} JS={js!r}"
    else:
        raise AssertionError(f"{ruta}: tipo inesperado {type(py)!r}")


def _ejecutar_node(datos, casos):
    entorno = {**os.environ, "CIBEREVALUADOR_PUNTUACION_JS": RUTA_JS.resolve().as_uri()}
    proceso = subprocess.run(
        [NODE, "--input-type=module", "-e", SCRIPT_NODE],
        input=json.dumps({"datos": datos, "casos": casos}),
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=120,
        env=entorno,
    )
    assert proceso.returncode == 0, f"Node falló:\n{proceso.stderr}"
    return json.loads(proceso.stdout)


def test_paridad_python_js(datos_sesion):
    casos = _casos(datos_sesion)
    resultados_js = _ejecutar_node(datos_sesion, casos)
    assert len(resultados_js) == len(casos)
    for numero, (respuestas, js) in enumerate(zip(casos, resultados_js)):
        py = puntuacion.calcular(datos_sesion, respuestas)
        _comparar(py, js, f"caso{numero}")


def test_paridad_con_catalogo_sin_datos():
    """Ambas implementaciones devuelven null cuando no hay datos que promediar."""
    datos = {
        "controles": [
            {"numero": 1, "titulo": "Uno", "salvaguardas": [
                {"id": "1.1", "texto": "x", "nist_csf": "Identify", "ig": [2, 3], "sensor": "s",
                 "aplica": {"politica": True, "implementado": True, "automatizado": False, "reportado": False}},
            ]},
            {"numero": 9, "titulo": "Nueve", "salvaguardas": []},
        ]
    }
    casos = [{}, {"1.1": {"politica": 3, "implementado": 2, "automatizado": 4, "reportado": 4}}]
    for respuestas, js in zip(casos, _ejecutar_node(datos, casos)):
        _comparar(puntuacion.calcular(datos, respuestas), js)
