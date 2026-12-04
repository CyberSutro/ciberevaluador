"""Pruebas de la exportación a Excel."""

from __future__ import annotations

import io

import pytest
from openpyxl import load_workbook

from ciberevaluador import exportar, puntuacion


@pytest.fixture
def evaluacion():
    return {
        "formato": "ciberevaluador/1",
        "id": "0" * 32,
        "nombre": "=HYPERLINK(\"http://evil.example\")",
        "organizacion": "ACME, S.A.",
        "evaluador": "Ana\x01 Pérez",
        "fecha": "2026-12-04",
        "notas_generales": "@SUMA(A1)",
        "creada": "2026-12-04T10:00:00+00:00",
        "modificada": "2026-12-04T10:00:00+00:00",
        "respuestas": {
            "1.1": {"politica": 4, "implementado": 3, "automatizado": 2, "reportado": 1,
                    "notas": "=1+1", "revisada": True},
            "1.2": {"politica": 1, "implementado": 0, "automatizado": 0, "reportado": 0, "notas": "",
                    "revisada": False},
        },
    }


@pytest.fixture
def libro(datos_sesion, evaluacion):
    return load_workbook(io.BytesIO(exportar.exportar_excel(datos_sesion, evaluacion)))


def _textos(hoja):
    return [c.value for fila in hoja.iter_rows() for c in fila if c.value is not None]


def test_hojas(libro):
    esperadas = ["Resumen", "Instrucciones"] + [f"Control {n:02d}" for n in range(1, 19)] + ["Créditos"]
    assert libro.sheetnames == esperadas


def test_hoja_control_texto_cis_y_respuestas_en_espanol(libro, datos_sesion):
    hoja = libro["Control 01"]
    control = datos_sesion["controles"][0]
    assert hoja["A1"].value == f"Control 1: {control['titulo']}"
    filas = {
        fila[0].value: [c.value for c in fila]
        for fila in hoja.iter_rows(min_row=exportar.FILA_CABECERA_CONTROL + 1)
    }
    assert set(filas) == {s["id"] for s in control["salvaguardas"]}
    s11 = control["salvaguardas"][0]
    f11 = filas["1.1"]
    assert f11[1] == s11["texto"]  # texto CIS verbatim, en inglés
    assert f11[2] == "Identificar"
    assert f11[3] == "IG1, IG2, IG3"
    assert f11[4] == "Sistema de inventario y descubrimiento de activos"
    assert f11[5:9] == [
        "Política escrita y aprobada",
        "Implementado en la mayoría de los sistemas",
        "Automatizado en algunos sistemas",
        "Partes de la política reportadas",
    ]
    assert f11[9] == "=1+1" and f11[10] == "Sí"
    assert f11[11:15] == [1.0, 0.75, 0.5, 0.25]  # puntaje 0–1 por dimensión
    f12 = filas["1.2"]
    assert f12[5:9] == ["Política informal", "No implementado", "No aplica", "No aplica"]
    assert f12[10] == "No"
    assert f12[11:15] == [0.25, 0, "No aplica", "No aplica"]


def test_los_textos_del_usuario_no_son_formulas(libro):
    hoja = libro["Resumen"]
    assert hoja["B3"].value == "=HYPERLINK(\"http://evil.example\")"
    assert hoja["B3"].data_type == "s"
    assert hoja["B5"].value == "Ana Pérez"  # carácter de control eliminado
    assert hoja["B7"].data_type == "s"
    for fila in libro["Control 01"].iter_rows():
        for celda in fila:
            assert celda.data_type != "f"


def test_resumen_contiene_resultados(libro, datos_sesion, evaluacion):
    hoja = libro["Resumen"]
    textos = _textos(hoja)
    resultado = puntuacion.calcular(datos_sesion, evaluacion["respuestas"])
    for nombre in puntuacion.NIVELES:
        assert nombre in textos
    for tactica in puntuacion.TACTICAS_ATTACK:
        assert tactica[0] in textos
    for control in datos_sesion["controles"]:
        assert control["titulo"] in textos
    assert resultado["madurez"] in textos
    assert "N/D" in textos  # controles sin IG1
    assert exportar.LEYENDA in textos


def test_creditos(libro):
    textos = " ".join(str(t) for t in _textos(libro["Créditos"]))
    for fragmento in ("CC BY-NC-ND 4.0", "CC BY-SA 4.0", "MITRE ATT&CK", "GPL-3.0-or-later",
                      "https://www.cisecurity.org/controls", "https://www.auditscripts.com/",
                      "https://attack.mitre.org/", "https://creativecommons.org/licenses/by-sa/4.0/",
                      "https://creativecommons.org/licenses/by-nc-nd/4.0/", exportar.LEYENDA):
        assert fragmento in textos, fragmento


def test_todos_los_sensores_estan_traducidos(datos_sesion):
    sensores = {s["sensor"] for c in datos_sesion["controles"] for s in c["salvaguardas"]}
    assert sensores <= set(exportar.SENSORES_ES)


@pytest.mark.parametrize(
    "nombre, ascii_, utf8",
    [
        ("Mi empresa 2026", "Mi empresa 2026.xlsx", "Mi empresa 2026.xlsx"),
        ("Ñandú/../..\\x", "Nandu_.._.._x.xlsx", "Ñandú_.._.._x.xlsx"),
        ("", "evaluacion.xlsx", "evaluacion.xlsx"),
        ('a"b\r\nc', "a_b_c.xlsx", "a_b_c.xlsx"),
    ],
)
def test_nombre_archivo(nombre, ascii_, utf8):
    assert exportar.nombre_archivo({"nombre": nombre}, "xlsx") == {"ascii": ascii_, "utf8": utf8}


def _fila_de(hoja, id_salvaguarda):
    for fila in hoja.iter_rows(min_row=exportar.FILA_CABECERA_CONTROL + 1):
        if fila[0].value == id_salvaguarda:
            return fila
    raise AssertionError(id_salvaguarda)


def _color(celda):
    return (celda.fill.fgColor.rgb or "")[-6:].upper()


def test_colores_por_indice_de_respuesta(libro):
    hoja = libro["Control 01"]
    f11 = _fila_de(hoja, "1.1")  # índices 4, 3, 2, 1
    assert [_color(c) for c in f11[5:9]] == ["27AE60", "F1C40F", "F39C12", "E67E22"]
    assert [_color(c) for c in f11[11:15]] == ["27AE60", "F1C40F", "F39C12", "E67E22"]
    for celda in f11[5:9]:
        assert (celda.font.color.rgb or "")[-6:].upper() == exportar.COLOR_TEXTO_RESPUESTA
    f12 = _fila_de(hoja, "1.2")  # índices 1, 0, No aplica, No aplica
    assert _color(f12[5]) == "E67E22"
    assert _color(f12[6]) == "E74C3C"
    assert _color(f12[7]) not in exportar.COLORES_RESPUESTA
    # Una salvaguarda sin responder queda en rojo (índice 0 por defecto).
    assert _color(_fila_de(hoja, "1.3")[5]) == "E74C3C"


def _luminancia(hex6):
    canales = []
    for i in (0, 2, 4):
        c = int(hex6[i:i + 2], 16) / 255
        canales.append(c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * canales[0] + 0.7152 * canales[1] + 0.0722 * canales[2]


def test_contraste_texto_sobre_colores_de_respuesta():
    texto = _luminancia(exportar.COLOR_TEXTO_RESPUESTA)
    for color in exportar.COLORES_RESPUESTA:
        fondo = _luminancia(color)
        assert (max(fondo, texto) + 0.05) / (min(fondo, texto) + 0.05) >= 4.5, color


def test_indicadores_del_control(libro, datos_sesion, evaluacion):
    resultado = puntuacion.calcular(datos_sesion, evaluacion["respuestas"])
    for numero in (1, 13):
        hoja = libro[f"Control {numero:02d}"]
        c = resultado["controles"][str(numero)]
        filas = {f[0].value: (f[2].value, f[3].value) for f in hoja.iter_rows(min_row=6, max_row=13)}
        assert list(filas) == [e for e, _ in exportar.INDICADORES_CONTROL]
        esperados = [c["politicas"], c["implementado"], c["automatizado"], c["reportado"], c["total"],
                     c["ig"]["1"], c["ig"]["2"], c["ig"]["3"]]
        for (valor, restante), esperado in zip(filas.values(), esperados):
            if esperado is None:
                assert valor == "N/D" and restante == "N/D"
            else:
                assert valor == pytest.approx(esperado)
                assert restante == pytest.approx(1 - esperado)
    # El control 13 no tiene salvaguardas IG1: «N/D», nunca 0 %.
    assert libro["Control 13"]["C11"].value == "N/D"


def test_graficos_nativos(libro):
    resumen = libro["Resumen"]
    tipos = sorted(type(g).__name__ for g in resumen._charts)
    assert tipos == ["BarChart"] * 3
    for n in range(1, 19):
        graficos = libro[f"Control {n:02d}"]._charts
        assert [type(g).__name__ for g in graficos] == ["DoughnutChart"]


def test_graficos_sin_titulos_ni_leyenda_superpuestos(datos_sesion, evaluacion):
    """Excel superpone títulos y leyenda al gráfico si el XML no lleva overlay=0."""
    import re
    import zipfile

    contenido = exportar.exportar_excel(datos_sesion, evaluacion)
    with zipfile.ZipFile(io.BytesIO(contenido)) as zf:
        graficos = [zf.read(n).decode("utf-8") for n in zf.namelist() if n.startswith("xl/charts/chart")]
    assert len(graficos) == 21
    for xml in graficos:
        for bloque in re.findall(r"<title>.*?</title>|<legend>.*?</legend>", xml):
            assert '<overlay val="0"' in bloque
        for eje in re.findall(r"<catAx>.*?</catAx>", xml):
            assert '<axPos val="b"' in eje


def test_grafico_implementacion_por_control_usa_implementado(datos_sesion, evaluacion):
    libro = exportar.libro_excel(datos_sesion, evaluacion)
    resumen = libro["Resumen"]
    titulos = {}
    for g in resumen._charts:
        texto = "".join(r.t for p in g.title.tx.rich.p for r in (p.r or []))
        titulos[texto] = g
    grafico = titulos["Implementación por control (% implementado)"]
    referencia = grafico.series[0].val.numRef.f
    columna = referencia.split("!")[1].split(":")[0].replace("$", "")
    assert columna.startswith("D")  # columna «Control implementado»
    fila = int(columna[1:])
    assert resumen.cell(row=fila - 1, column=4).value == "Control implementado"
    assert "Puntajes agregados por nivel de madurez" in titulos
    assert "Puntajes por grupo de implementación" in titulos


def test_tabla_de_niveles_y_nota(libro, datos_sesion, evaluacion):
    hoja = libro["Resumen"]
    textos = _textos(hoja)
    for nombre in exportar.NOMBRES_NIVELES:
        assert nombre in textos
    assert exportar.NOTA_MADUREZ in textos
    assert "Puntaje (0–1)" in textos


def test_attack_colores(libro):
    hoja = libro["Resumen"]
    colores = {
        c.value: _color(c)
        for fila in hoja.iter_rows()
        for c in fila
        if c.value in ("Baja", "Moderada", "Alta")
    }
    assert colores.get("Baja") == "A20000"


def test_hoja_instrucciones(libro):
    textos = _textos(libro["Instrucciones"])
    for parrafo in exportar.INSTRUCCIONES_PROPOSITO:
        assert parrafo in textos
    for campo, original, definicion in exportar.DEFINICIONES_CAMPOS:
        assert campo in textos and original in textos and definicion in textos
    assert len(exportar.DEFINICIONES_CAMPOS) == 9
    for dim in puntuacion.DIMENSIONES:
        for texto in puntuacion.ESCALAS[dim]:
            assert texto in textos
    for puntaje in (0, 0.25, 0.5, 0.75, 1):
        assert puntaje in textos
    assert any("v8.0a" in str(t) for t in textos)
    assert any("CC BY-SA 4.0" in str(t) for t in textos)


def test_textos_de_instrucciones_iguales_en_la_interfaz():
    """Las instrucciones y definiciones del Excel coinciden con las de la interfaz."""
    from pathlib import Path

    js = (Path(exportar.__file__).parent / "static" / "js" / "textos_es.js").read_text(encoding="utf-8")
    for parrafo in exportar.INSTRUCCIONES_PROPOSITO:
        assert parrafo in js
    for campo, original, definicion in exportar.DEFINICIONES_CAMPOS:
        assert f'"{campo}"' in js and f'"{original}"' in js and definicion in js
    for color in exportar.COLORES_RESPUESTA:
        assert f"#{color}" in js


def test_resumenes_es_completos_y_separados_del_texto_cis():
    """Cada control y salvaguarda tiene su resumen propio en español, sin tocar el texto CIS."""
    import json
    from ciberevaluador import servidor

    datos = servidor.cargar_controles()
    with open(servidor.RUTA_CONTROLES, encoding="utf-8") as archivo:
        original = json.load(archivo)
    assert len(datos["controles"]) == 18
    for control, control_orig in zip(datos["controles"], original["controles"]):
        assert control["resumen_es"].strip()
        assert control["titulo"] == control_orig["titulo"]
        for sg, sg_orig in zip(control["salvaguardas"], control_orig["salvaguardas"]):
            assert sg["resumen_es"].strip(), sg["id"]
            assert sg["texto"] == sg_orig["texto"]
            assert sg["resumen_es"] != sg["texto"]
    with open(servidor.RUTA_RESUMENES, encoding="utf-8") as archivo:
        resumenes = json.load(archivo)
    ids = {sg["id"] for c in original["controles"] for sg in c["salvaguardas"]}
    assert set(resumenes["salvaguardas"]) == ids  # ni faltan ni sobran
    assert set(resumenes["controles"]) == {str(n) for n in range(1, 19)}
