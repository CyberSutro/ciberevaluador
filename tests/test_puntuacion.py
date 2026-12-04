"""Pruebas de ``ciberevaluador.puntuacion`` con valores calculados a mano."""

from __future__ import annotations

import pytest

from ciberevaluador import puntuacion
from ciberevaluador.puntuacion import DIMENSIONES, calcular

TODAS = {"politica": True, "implementado": True, "automatizado": True, "reportado": True}
SOLO_PI = {"politica": True, "implementado": True, "automatizado": False, "reportado": False}

#: Controles en los que ninguna salvaguarda admite "automatizado" ni "reportado".
SIN_AUTOMATIZADO = {"14", "15", "17", "18"}


def _salvaguardas(datos):
    for control in datos["controles"]:
        yield from control["salvaguardas"]


def _todo(datos, valor):
    return {
        s["id"]: {dim: valor for dim in DIMENSIONES}
        for s in _salvaguardas(datos)
    }


def _salv(id_, ig, aplica, nist="Protect"):
    return {"id": id_, "texto": "x", "nist_csf": nist, "ig": ig, "sensor": "s", "aplica": aplica}


@pytest.fixture
def datos_mini():
    """Catálogo sintético pequeño para comprobar las fórmulas a mano."""
    return {
        "controles": [
            {
                "numero": 1,
                "titulo": "Uno",
                "salvaguardas": [_salv("1.1", [1, 2, 3], TODAS), _salv("1.2", [2, 3], SOLO_PI)],
            },
            {"numero": 6, "titulo": "Seis", "salvaguardas": [_salv("6.1", [2, 3], TODAS)]},
        ]
    }


# -- catálogo real ---------------------------------------------------------------


def test_catalogo_tiene_la_forma_esperada(datos):
    assert len(datos["controles"]) == 18
    assert sum(len(c["salvaguardas"]) for c in datos["controles"]) == 153
    no_aplica = [s for s in _salvaguardas(datos) if not s["aplica"]["automatizado"]]
    assert len(no_aplica) == 68


def test_todo_a_cero(datos):
    r = calcular(datos, {})
    assert r == calcular(datos, _todo(datos, 0))
    assert r["madurez"] == 0.0
    assert r["niveles"] == [0.0] * 5
    assert r["ig"] == {"1": 0.0, "2": 0.0, "3": 0.0}
    assert r["progreso"] == {"respondidas": 0, "total": 153}
    assert set(r["controles"]) == {str(n) for n in range(1, 19)}
    for numero, c in r["controles"].items():
        for clave in ("politicas", "implementado", "automatizado", "reportado", "total"):
            if numero in SIN_AUTOMATIZADO and clave in ("automatizado", "reportado"):
                assert c[clave] is None, (numero, clave)
            else:
                assert c[clave] == 0.0, (numero, clave)
    for tactica in r["attack"]:
        assert tactica["preventiva"] == 0.0 and tactica["detectiva"] == 0.0
        assert tactica["nivel_preventiva"] == "Baja" and tactica["nivel_detectiva"] == "Baja"


def test_todo_al_maximo_da_madurez_5(datos):
    r = calcular(datos, _todo(datos, 4))
    assert r["madurez"] == pytest.approx(5.0)
    assert r["niveles"] == [1.0] * 5
    assert r["ig"] == {"1": 1.0, "2": 1.0, "3": 1.0}
    assert r["progreso"] == {"respondidas": 153, "total": 153}
    for c in r["controles"].values():
        assert c["total"] == 1.0
    assert [t["tactica"] for t in r["attack"]] == [t[0] for t in puntuacion.TACTICAS_ATTACK]
    assert all(t["nivel_preventiva"] == "Alta" and t["nivel_detectiva"] == "Alta" for t in r["attack"])


def test_controles_sin_dimensiones_aplicables(datos):
    # Si ninguna salvaguarda admite una dimensión, su promedio es null y el total
    # del control promedia solo las dimensiones con datos.
    r = calcular(datos, {s["id"]: {"politica": 4} for c in datos["controles"] for s in c["salvaguardas"]})
    for numero, c in r["controles"].items():
        if numero in SIN_AUTOMATIZADO:
            assert c["automatizado"] is None and c["reportado"] is None
            assert c["total"] == pytest.approx(0.5)  # (1 + 0) / 2
        else:
            assert c["total"] == pytest.approx(0.25)  # (1 + 0 + 0 + 0) / 4


def test_controles_sin_ig1_devuelven_null(datos):
    r = calcular(datos, _todo(datos, 4))
    for numero in ("13", "16", "18"):
        assert r["controles"][numero]["ig"]["1"] is None
        assert r["controles"][numero]["ig"]["2"] == 1.0
    assert r["controles"]["1"]["ig"]["1"] == 1.0
    # El IG1 global promedia solo los controles que tienen IG1.
    assert r["ig"]["1"] == 1.0


def test_ig1_global_excluye_controles_sin_ig1(datos):
    # Solo se implementan las salvaguardas de los controles sin IG1: el IG1 global no cambia.
    respuestas = {
        s["id"]: {"implementado": 4}
        for c in datos["controles"]
        if c["numero"] in (13, 16, 18)
        for s in c["salvaguardas"]
    }
    r = calcular(datos, respuestas)
    assert r["ig"]["1"] == 0.0
    assert r["ig"]["2"] > 0.0


def test_dimensiones_no_aplicables_se_excluyen(datos):
    # 1.2 no aplica a "automatizado" ni a "reportado": esos valores se ignoran.
    r_ignorado = calcular(datos, {"1.2": {"automatizado": 4, "reportado": 4}})
    assert r_ignorado["controles"]["1"]["automatizado"] == 0.0
    assert r_ignorado["niveles"] == [0.0] * 5
    assert r_ignorado["progreso"]["respondidas"] == 0

    # Control 1: 1.1, 1.3, 1.4 aplican a las 4 dimensiones; 1.2 y 1.5 solo a política/implementado.
    respuestas = {s["id"]: {dim: 4 for dim in DIMENSIONES} for s in datos["controles"][0]["salvaguardas"]}
    c1 = calcular(datos, respuestas)["controles"]["1"]
    assert c1["automatizado"] == 1.0  # 3/3, no 3/5
    assert c1["reportado"] == 1.0
    assert c1["total"] == 1.0


def test_controles_1_a_5_implementados(datos):
    respuestas = {
        s["id"]: {"implementado": 4}
        for c in datos["controles"]
        if c["numero"] <= 5
        for s in c["salvaguardas"]
    }
    r = calcular(datos, respuestas)
    assert r["niveles"] == [0.0, 1.0, 0.0, 0.0, 0.0]
    assert r["madurez"] == 1.0
    for n in range(1, 6):
        assert r["controles"][str(n)]["implementado"] == 1.0
        assert r["controles"][str(n)]["total"] == 0.25
    attack = {t["tactica"]: t for t in r["attack"]}
    # Preventiva de "Acceso inicial" = prom(2, 7, 4, 5, 9) = (1 + 0 + 1 + 1 + 0) / 5 = 0.6
    assert attack["Acceso inicial"]["preventiva"] == pytest.approx(0.6)
    assert attack["Acceso inicial"]["nivel_preventiva"] == "Moderada"
    # Detectiva = prom(1, 8) = 0.5
    assert attack["Acceso inicial"]["detectiva"] == pytest.approx(0.5)
    assert attack["Comando y control"]["preventiva"] == 0.0
    assert attack["Comando y control"]["detectiva"] == pytest.approx(1 / 3)


def test_niveles_son_promedios_agrupados(datos):
    # Control 6 (8 salvaguardas) al máximo, el resto a cero: nivel 3 = 8 / (153 - 44).
    respuestas = {s["id"]: {"implementado": 4} for s in datos["controles"][5]["salvaguardas"]}
    r = calcular(datos, respuestas)
    salvaguardas_1_5 = sum(len(c["salvaguardas"]) for c in datos["controles"][:5])
    assert r["niveles"][2] == pytest.approx(8 / (153 - salvaguardas_1_5))


# -- catálogo sintético (cálculo a mano) ------------------------------------------


def test_caso_mixto_calculado_a_mano(datos_mini):
    respuestas = {
        "1.1": {"politica": 4, "implementado": 2, "automatizado": 1, "reportado": 0},
        "1.2": {"politica": 2, "implementado": 4, "automatizado": 3, "reportado": 3},  # auto/rep no aplican
        "6.1": {"politica": 4, "implementado": 4, "automatizado": 4, "reportado": 4},
    }
    r = calcular(datos_mini, respuestas)
    c1 = r["controles"]["1"]
    assert c1["politicas"] == pytest.approx(0.75)  # (1 + 0.5) / 2
    assert c1["implementado"] == pytest.approx(0.75)  # (0.5 + 1) / 2
    assert c1["automatizado"] == pytest.approx(0.25)  # solo 1.1
    assert c1["reportado"] == pytest.approx(0.0)
    assert c1["total"] == pytest.approx(0.4375)
    assert c1["ig"] == {"1": 0.5, "2": 0.75, "3": 0.75}

    c6 = r["controles"]["6"]
    assert c6["total"] == 1.0
    assert c6["ig"] == {"1": None, "2": 1.0, "3": 1.0}

    assert r["ig"]["1"] == pytest.approx(0.5)
    assert r["ig"]["2"] == pytest.approx(0.875)
    assert r["ig"]["3"] == pytest.approx(0.875)

    esperados = [2.5 / 3, 0.75, 1.0, 0.625, 0.5]
    assert r["niveles"] == pytest.approx(esperados)
    assert r["madurez"] == pytest.approx(sum(esperados))
    assert r["madurez"] == pytest.approx(3.708333333)
    assert r["progreso"] == {"respondidas": 3, "total": 3}

    attack = {t["tactica"]: t for t in r["attack"]}
    # Ningún control preventivo de "Acceso inicial" existe en el catálogo sintético -> null.
    assert attack["Acceso inicial"]["preventiva"] is None
    assert attack["Acceso inicial"]["nivel_preventiva"] is None
    assert attack["Acceso inicial"]["detectiva"] == pytest.approx(0.75)
    assert attack["Acceso inicial"]["nivel_detectiva"] == "Moderada"
    assert attack["Acceso a credenciales"]["preventiva"] == 1.0
    assert attack["Acceso a credenciales"]["nivel_preventiva"] == "Alta"


def test_sin_datos_devuelve_null():
    r = calcular({"controles": [{"numero": 9, "titulo": "Nueve", "salvaguardas": []}]}, {})
    c = r["controles"]["9"]
    assert c["politicas"] is None and c["total"] is None
    assert c["ig"] == {"1": None, "2": None, "3": None}
    assert r["ig"] == {"1": None, "2": None, "3": None}
    assert r["niveles"] == [None] * 5
    assert r["madurez"] is None
    assert r["progreso"] == {"respondidas": 0, "total": 0}


def test_progreso_cuenta_revisadas_y_cambios(datos_mini):
    r = calcular(datos_mini, {"1.1": {"revisada": True}, "1.2": {"notas": "solo notas"}, "6.1": {"reportado": 1}})
    assert r["progreso"] == {"respondidas": 2, "total": 3}


def test_valores_no_validos_cuentan_como_cero(datos_mini):
    base = calcular(datos_mini, {})
    for valor in (-1, 5, "3", 2.5, True, None):
        assert calcular(datos_mini, {"1.1": {"politica": valor}}) == base, valor
    assert calcular(datos_mini, None) == base
    assert calcular(datos_mini, {"1.1": "no es un objeto"}) == base


@pytest.mark.parametrize(
    "valor, esperado",
    [(0.0, "Baja"), (0.25, "Baja"), (0.2500001, "Moderada"), (0.75, "Moderada"), (0.7500001, "Alta"),
     (1.0, "Alta"), (None, None)],
)
def test_clasificar(valor, esperado):
    assert puntuacion.clasificar(valor) == esperado


def test_prom():
    assert puntuacion.prom([]) is None
    assert puntuacion.prom([None, None]) is None
    assert puntuacion.prom([0.5, None, 1.0]) == 0.75
