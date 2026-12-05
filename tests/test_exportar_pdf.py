"""Pruebas de la exportación a PDF."""

import re

from ciberevaluador import exportar_pdf, servidor


def _evaluacion(**extra):
    base = {"nombre": "Prueba ≤ ✓ Ñandú", "organizacion": "ACME (Sur)", "evaluador": "Ana", "fecha": "2026-12-05"}
    base.update(extra)
    return base


def test_pdf_estructura_valida():
    datos = servidor.cargar_controles()
    pdf = exportar_pdf.exportar_pdf(datos, _evaluacion(respuestas={"1.1": {"politica": 4, "notas": r"a(b) barra \ fin"}}))
    assert pdf.startswith(b"%PDF-1.4")
    assert pdf.rstrip().endswith(b"%%EOF")
    # La tabla xref apunta al inicio de cada objeto.
    inicio = int(re.search(rb"startxref\n(\d+)", pdf).group(1))
    assert pdf[inicio:inicio + 4] == b"xref"
    total = int(re.search(rb"xref\n0 (\d+)", pdf).group(1))
    posiciones = re.findall(rb"(\d{10}) 00000 n ", pdf)
    assert len(posiciones) == total - 1
    for numero, posicion in enumerate(posiciones, start=1):
        assert pdf[int(posicion):].startswith(b"%d 0 obj" % numero)
    paginas = int(re.search(rb"/Type /Pages /Kids \[[^\]]*\] /Count (\d+)", pdf).group(1))
    assert paginas >= 10


def test_pdf_evaluacion_vacia():
    datos = servidor.cargar_controles()
    assert exportar_pdf.exportar_pdf(datos, {"nombre": "", "respuestas": None}).startswith(b"%PDF")


def test_partir_lineas_respeta_ancho():
    texto = "Mantener un inventario detallado y preciso de todos los activos " * 3 + "Supercalifragilístico" * 4
    for linea in exportar_pdf.partir_lineas(texto, "F1", 8, 100):
        assert exportar_pdf.ancho_texto(linea, "F1", 8) <= 100.01


def test_normaliza_caracteres_fuera_de_winansi():
    lineas = exportar_pdf.partir_lineas("≤ 25 % ✓ áé", "F1", 9, 500)
    assert lineas == ["<= 25 % (R) áé"]
