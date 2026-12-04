"""Pruebas de ``ciberevaluador.almacen``."""

from __future__ import annotations

import json
import re
import time

import pytest

from ciberevaluador import almacen
from ciberevaluador.almacen import Almacen, ErrorValidacion, EvaluacionNoEncontrada


@pytest.fixture
def repo(tmp_path, datos_sesion):
    return Almacen(tmp_path / "evaluaciones", datos_sesion)


def test_crear_asigna_campos_y_guarda_archivo(repo):
    e = repo.crear({"nombre": "  Mi empresa 2026  ", "organizacion": "ACME", "fecha": "2026-12-04"})
    assert re.fullmatch(r"[0-9a-f]{32}", e["id"])
    assert e["formato"] == "ciberevaluador/1"
    assert e["nombre"] == "Mi empresa 2026"
    assert e["organizacion"] == "ACME"
    assert e["evaluador"] == "" and e["notas_generales"] == ""
    assert e["fecha"] == "2026-12-04"
    assert e["respuestas"] == {}
    assert e["creada"] and e["modificada"]
    archivo = repo.carpeta / f"{e['id']}.json"
    assert json.loads(archivo.read_text(encoding="utf-8")) == e


def test_crear_sin_datos_usa_valores_por_defecto(repo):
    e = repo.crear()
    assert e["nombre"] == almacen.NOMBRE_POR_DEFECTO
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", e["fecha"])


def test_crea_la_carpeta_si_no_existe(tmp_path):
    carpeta = tmp_path / "a" / "b" / "c"
    Almacen(carpeta)
    assert carpeta.is_dir()


def test_leer_devuelve_lo_guardado(repo):
    e = repo.crear({"respuestas": {"1.1": {"politica": 3, "notas": "ñandú €"}}})
    leida = repo.leer(e["id"])
    assert leida == e
    assert leida["respuestas"]["1.1"] == {
        "politica": 3, "implementado": 0, "automatizado": 0, "reportado": 0, "notas": "ñandú €", "revisada": False,
    }


def test_reemplazar_conserva_id_y_creada(repo):
    e = repo.crear({"nombre": "Antes"})
    time.sleep(0.01)
    nueva = repo.reemplazar(e["id"], {"id": "f" * 32, "creada": "otra", "nombre": "Después",
                                       "respuestas": {"2.1": {"implementado": 4, "revisada": True}}})
    assert nueva["id"] == e["id"]
    assert nueva["creada"] == e["creada"]
    assert nueva["modificada"] > e["modificada"]
    assert nueva["nombre"] == "Después"
    assert repo.leer(e["id"])["respuestas"]["2.1"]["implementado"] == 4
    assert not (repo.carpeta / ("f" * 32 + ".json")).exists()


def test_reemplazar_inexistente(repo):
    with pytest.raises(EvaluacionNoEncontrada):
        repo.reemplazar("0" * 32, {})


def test_listar_ordenado_por_modificada_desc_con_madurez(repo):
    a = repo.crear({"nombre": "A"})
    time.sleep(0.01)
    b = repo.crear({"nombre": "B", "organizacion": "Org B"})
    time.sleep(0.01)
    todo_max = {s["id"]: {"politica": 4, "implementado": 4, "automatizado": 4, "reportado": 4}
                for c in repo.datos["controles"] for s in c["salvaguardas"]}
    repo.reemplazar(a["id"], {"nombre": "A", "respuestas": todo_max})
    lista = repo.listar()
    assert [x["id"] for x in lista] == [a["id"], b["id"]]
    assert set(lista[0]) == {"id", "nombre", "organizacion", "fecha", "modificada", "madurez"}
    assert lista[0]["madurez"] == pytest.approx(5.0)
    assert lista[1]["madurez"] == 0.0
    assert lista[1]["organizacion"] == "Org B"


def test_listar_ignora_archivos_ajenos_o_danados(repo):
    e = repo.crear()
    (repo.carpeta / ("a" * 32 + ".json")).write_text("{no es json", encoding="utf-8")
    (repo.carpeta / "notas.json").write_text("{}", encoding="utf-8")
    (repo.carpeta / ("b" * 32 + ".json")).write_text("[1, 2]", encoding="utf-8")
    assert [x["id"] for x in repo.listar()] == [e["id"]]


def test_borrar(repo):
    e = repo.crear()
    repo.borrar(e["id"])
    assert not repo.existe(e["id"])
    assert repo.listar() == []
    with pytest.raises(EvaluacionNoEncontrada):
        repo.leer(e["id"])
    with pytest.raises(EvaluacionNoEncontrada):
        repo.borrar(e["id"])


@pytest.mark.parametrize(
    "id_malo",
    ["", "../secreto", "..\\..\\secreto", "A" * 32, "0" * 31, "0" * 33, "g" * 32, "0" * 32 + "\n",
     "0" * 30 + "/x", None, 123, ["0" * 32]],
)
def test_ids_invalidos(repo, tmp_path, id_malo):
    assert not almacen.id_valido(id_malo)
    assert not repo.existe(id_malo)
    with pytest.raises(EvaluacionNoEncontrada):
        repo.leer(id_malo)
    with pytest.raises(EvaluacionNoEncontrada):
        repo.borrar(id_malo)
    with pytest.raises(EvaluacionNoEncontrada):
        repo.reemplazar(id_malo, {})


def test_escritura_atomica_no_deja_temporales(repo):
    e = repo.crear()
    for i in range(5):
        repo.reemplazar(e["id"], {"nombre": f"v{i}"})
    assert sorted(p.name for p in repo.carpeta.iterdir()) == [f"{e['id']}.json"]


@pytest.mark.parametrize(
    "entrada",
    [
        [],
        "texto",
        {"nombre": 5},
        {"nombre": "x" * 201},
        {"fecha": "04/12/2026"},
        {"fecha": "2026-02-30"},
        {"respuestas": []},
        {"respuestas": {"1.1": 3}},
        {"respuestas": {"1.1": {"politica": 5}}},
        {"respuestas": {"1.1": {"politica": -1}}},
        {"respuestas": {"1.1": {"politica": "2"}}},
        {"respuestas": {"1.1": {"politica": 2.0}}},
        {"respuestas": {"1.1": {"politica": True}}},
        {"respuestas": {"1.1": {"revisada": "sí"}}},
        {"respuestas": {"1.1": {"notas": 7}}},
    ],
)
def test_validacion_rechaza_datos_incorrectos(repo, entrada):
    with pytest.raises(ErrorValidacion):
        repo.crear(entrada)


def test_respuestas_de_salvaguardas_desconocidas_se_descartan(repo):
    e = repo.crear({"respuestas": {"99.9": {"politica": 4}, "1.1": {"politica": 1}}, "campo_extra": 1})
    assert set(e["respuestas"]) == {"1.1"}
    assert "campo_extra" not in e


def test_importar(repo):
    original = repo.crear({"nombre": "Original", "respuestas": {"3.1": {"reportado": 2}}})
    copia = repo.importar(dict(original))
    assert copia["id"] != original["id"]
    assert copia["nombre"] == "Original"
    assert copia["respuestas"] == original["respuestas"]
    assert len(repo.listar()) == 2


@pytest.mark.parametrize("entrada", [{}, {"formato": "otro/1"}, [], None, {"formato": "ciberevaluador/2"}])
def test_importar_rechaza_formato_incorrecto(repo, entrada):
    with pytest.raises(ErrorValidacion):
        repo.importar(entrada)


def test_carpeta_por_defecto(monkeypatch, tmp_path):
    monkeypatch.setattr(almacen.sys, "platform", "win32")
    monkeypatch.setenv("APPDATA", str(tmp_path))
    assert almacen.carpeta_por_defecto() == tmp_path / "ciberevaluador" / "evaluaciones"
    monkeypatch.setattr(almacen.sys, "platform", "linux")
    assert almacen.carpeta_por_defecto().parts[-2:] == (".ciberevaluador", "evaluaciones")
