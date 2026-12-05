"""Exportación de una evaluación a PDF (solo librería estándar).

Genera el mismo informe que la versión impresa de la interfaz (portada, resumen,
gráficos, resultados por control, cobertura MITRE ATT&CK®, anexo de respuestas y
créditos) como un archivo PDF descargable, sin depender del cuadro de impresión
del navegador ni de librerías externas.

El PDF usa las fuentes estándar Helvetica (no se incrustan) con codificación
WinAnsi, que cubre el español. Los caracteres fuera de esa codificación se
sustituyen por equivalentes legibles.
"""

from __future__ import annotations

import datetime as _dt
import unicodedata
import zlib
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

from . import __version__, puntuacion
from .exportar import COLORES_RESPUESTA, LEYENDA

# ---------------------------------------------------------------------------
# Métricas de las fuentes estándar (AFM de Adobe, unidades de 1/1000 em)
# ---------------------------------------------------------------------------

_ANCHOS_ASCII = {
    "F1": (  # Helvetica (y Helvetica-Oblique)
        278, 278, 355, 556, 556, 889, 667, 191, 333, 333, 389, 584, 278, 333, 278, 278,
        556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 278, 278, 584, 584, 584, 556,
        1015, 667, 667, 722, 722, 667, 611, 778, 722, 278, 500, 667, 556, 833, 722, 778,
        667, 778, 722, 667, 611, 722, 667, 944, 667, 667, 611, 278, 278, 278, 469, 556,
        333, 556, 556, 500, 556, 556, 278, 556, 556, 222, 222, 500, 222, 833, 556, 556,
        556, 556, 333, 500, 278, 556, 500, 722, 500, 500, 500, 334, 260, 334, 584,
    ),
    "F2": (  # Helvetica-Bold
        278, 333, 474, 556, 556, 889, 722, 238, 333, 333, 389, 584, 278, 333, 278, 278,
        556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 333, 333, 584, 584, 584, 611,
        975, 722, 722, 722, 722, 667, 611, 778, 722, 278, 556, 722, 611, 833, 722, 778,
        667, 778, 722, 667, 611, 722, 667, 944, 667, 667, 611, 333, 278, 333, 584, 556,
        333, 556, 611, 556, 611, 556, 333, 611, 611, 278, 278, 556, 278, 889, 611, 611,
        611, 611, 389, 556, 333, 611, 556, 778, 556, 556, 500, 389, 280, 389, 584,
    ),
}
_ANCHOS_ASCII["F3"] = _ANCHOS_ASCII["F1"]  # Helvetica-Oblique: mismas métricas

#: Anchos de los caracteres no ASCII de WinAnsi que pueden aparecer (iguales en ambas fuentes
#: salvo los indicados en la segunda columna para la negrita).
_ANCHOS_EXTRA = {
    "–": (556, 556), "—": (1000, 1000), "·": (278, 278), "®": (737, 737), "©": (737, 737),
    "«": (556, 556), "»": (556, 556), "¿": (611, 611), "¡": (333, 333), "°": (400, 400),
    "“": (333, 500), "”": (333, 500), "‘": (222, 278), "’": (222, 278), "•": (350, 350),
    "…": (1000, 1000), "€": (556, 556), "ª": (370, 370), "º": (365, 365), "×": (584, 584),
    "í": (278, 278), "ì": (278, 278), "ï": (278, 278), "î": (278, 278),
    "Í": (278, 278), "Ì": (278, 278), "Ï": (278, 278), "Î": (278, 278),
}

#: Sustituciones para caracteres que WinAnsi no tiene.
_SUSTITUCIONES = {
    "≤": "<=", "≥": ">=", "✓": "(R)", "✔": "(R)", "→": "->", "←": "<-", "≈": "~",
    " ": " ", " ": " ", " ": " ", "‑": "-", "−": "-", "‑": "-",
}


def _normalizar(texto: Any) -> str:
    """Convierte ``texto`` a una cadena representable en WinAnsi (cp1252)."""
    salida = []
    for caracter in str(texto if texto is not None else ""):
        caracter = _SUSTITUCIONES.get(caracter, caracter)
        if caracter in ("\t", "\r"):
            caracter = " "
        try:
            caracter.encode("cp1252")
            salida.append(caracter)
        except UnicodeEncodeError:
            base = unicodedata.normalize("NFKD", caracter).encode("ascii", "ignore").decode("ascii")
            salida.append(base or "?")
    return "".join(salida)


def _ancho_caracter(caracter: str, fuente: str) -> int:
    codigo = ord(caracter)
    if 32 <= codigo <= 126:
        return _ANCHOS_ASCII[fuente][codigo - 32]
    extra = _ANCHOS_EXTRA.get(caracter)
    if extra:
        return extra[1] if fuente == "F2" else extra[0]
    base = unicodedata.normalize("NFKD", caracter)[:1]
    if base and 32 <= ord(base) <= 126:
        return _ANCHOS_ASCII[fuente][ord(base) - 32]
    return 556


def ancho_texto(texto: str, fuente: str, tamano: float) -> float:
    """Ancho en puntos de ``texto`` (ya normalizado) con la fuente y tamaño dados."""
    return sum(_ancho_caracter(c, fuente) for c in texto) * tamano / 1000.0


def _cortar_palabra(palabra: str, fuente: str, tamano: float, ancho: float) -> List[str]:
    """Divide una palabra más ancha que la línea en trozos que caben."""
    trozos, actual = [], ""
    for caracter in palabra:
        if actual and ancho_texto(actual + caracter, fuente, tamano) > ancho:
            trozos.append(actual)
            actual = caracter
        else:
            actual += caracter
    if actual:
        trozos.append(actual)
    return trozos


def partir_lineas(texto: Any, fuente: str, tamano: float, ancho: float) -> List[str]:
    """Reparte ``texto`` en líneas que no superan ``ancho`` puntos."""
    lineas: List[str] = []
    for parrafo in _normalizar(texto).split("\n"):
        actual = ""
        for palabra in parrafo.split(" "):
            if not palabra:
                continue
            candidato = f"{actual} {palabra}" if actual else palabra
            if ancho_texto(candidato, fuente, tamano) <= ancho:
                actual = candidato
                continue
            if actual:
                lineas.append(actual)
            if ancho_texto(palabra, fuente, tamano) <= ancho:
                actual = palabra
            else:
                trozos = _cortar_palabra(palabra, fuente, tamano, ancho)
                lineas.extend(trozos[:-1])
                actual = trozos[-1]
        lineas.append(actual)
    return lineas or [""]


def _cadena_pdf(texto: str) -> str:
    """Literal de cadena PDF ``(...)`` con los bytes WinAnsi escapados."""
    partes = []
    for byte in texto.encode("cp1252", "replace"):
        if byte in (0x28, 0x29, 0x5C):
            partes.append("\\" + chr(byte))
        elif 32 <= byte <= 126:
            partes.append(chr(byte))
        else:
            partes.append("\\%03o" % byte)
    return "(" + "".join(partes) + ")"


# ---------------------------------------------------------------------------
# Colores y formato
# ---------------------------------------------------------------------------

Color = Tuple[float, float, float]


def _hex(color: str) -> Color:
    return tuple(int(color[i:i + 2], 16) / 255.0 for i in (0, 2, 4))  # type: ignore[return-value]


NEGRO = _hex("1A1A1A")
GRIS = _hex("5F6368")
GRIS_CLARO = _hex("E7E6E6")
BORDE = _hex("C8CCD2")
FONDO_CABECERA = _hex("1F3A5F")
BLANCO = (1.0, 1.0, 1.0)
ACENTO = _hex("2563EB")
FONDO_SUAVE = _hex("F3F5F8")
RELLENO_RESPUESTA = tuple(_hex(c) for c in COLORES_RESPUESTA)
COLOR_NIVEL = {"Baja": _hex("E74C3C"), "Moderada": _hex("F39C12"), "Alta": _hex("27AE60")}

MESES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
         "septiembre", "octubre", "noviembre", "diciembre")

DESCRIPCION_IG = {
    1: "Higiene cibernética básica",
    2: "Organizaciones con recursos moderados",
    3: "Organizaciones con alta exposición",
}


def pct(valor: Optional[float]) -> str:
    """Porcentaje redondeado, como en la interfaz («—» si no hay datos)."""
    if valor is None:
        return "—"
    return f"{round(valor * 100)} %"


def num(valor: Optional[float], decimales: int = 2) -> str:
    """Número con coma decimal («—» si no hay datos)."""
    if valor is None:
        return "—"
    return f"{valor:.{decimales}f}".replace(".", ",")


def fecha_larga(valor: Any) -> str:
    """``AAAA-MM-DD`` → «5 de diciembre de 2026»; otros valores se devuelven tal cual."""
    if not valor:
        return "—"
    try:
        dia = _dt.date.fromisoformat(str(valor)[:10])
    except ValueError:
        return str(valor)
    return f"{dia.day} de {MESES[dia.month - 1]} de {dia.year}"


def riesgo_aceptado(total: Optional[float]) -> Optional[float]:
    """Complemento del riesgo cubierto, redondeado como en la interfaz."""
    return None if total is None else 1 - round(total * 100) / 100


def promedios_dimensiones(datos: Mapping[str, Any], respuestas: Any) -> Dict[str, Optional[float]]:
    """Media global de cada dimensión (equivale a ``promediosDimensiones`` de la interfaz)."""
    respuestas = respuestas if isinstance(respuestas, Mapping) else {}
    valores: Dict[str, List[float]] = {d: [] for d in puntuacion.DIMENSIONES}
    for control in datos["controles"]:
        for salvaguarda in control["salvaguardas"]:
            aplica = salvaguarda.get("aplica", {})
            for dim in puntuacion.DIMENSIONES:
                if aplica.get(dim, False):
                    valores[dim].append(puntuacion.indice(respuestas.get(salvaguarda["id"]), dim) * 0.25)
    return {d: puntuacion.prom(v) for d, v in valores.items()}


# ---------------------------------------------------------------------------
# Lienzo: páginas, texto, rectángulos y tablas
# ---------------------------------------------------------------------------

ANCHO_PAGINA, ALTO_PAGINA = 595.28, 841.89  # A4 en puntos
MARGEN = 42.0
MARGEN_INFERIOR = 50.0
ANCHO_UTIL = ANCHO_PAGINA - 2 * MARGEN


class Lienzo:
    """Compone el contenido de las páginas con un cursor vertical ``y``."""

    def __init__(self) -> None:
        self.paginas: List[List[str]] = []
        self.y = 0.0
        self.nueva_pagina()

    # -- primitivas ------------------------------------------------------------

    @property
    def _ops(self) -> List[str]:
        return self.paginas[-1]

    def nueva_pagina(self) -> None:
        self.paginas.append([])
        self.y = ALTO_PAGINA - MARGEN

    def asegurar(self, alto: float) -> bool:
        """Salta de página si no caben ``alto`` puntos. Devuelve si saltó."""
        if self.y - alto < MARGEN_INFERIOR:
            self.nueva_pagina()
            return True
        return False

    def rect(self, x: float, y: float, ancho: float, alto: float,
             relleno: Optional[Color] = None, borde: Optional[Color] = None, grosor: float = 0.5) -> None:
        """Rectángulo con su esquina inferior izquierda en ``(x, y)``."""
        ops = ["q"]
        if relleno is not None:
            ops.append("%.3f %.3f %.3f rg" % relleno)
        if borde is not None:
            ops.append("%.3f %.3f %.3f RG %.2f w" % (*borde, grosor))
        ops.append("%.2f %.2f %.2f %.2f re" % (x, y, ancho, alto))
        ops.append("B" if relleno is not None and borde is not None else ("f" if relleno is not None else "S"))
        ops.append("Q")
        self._ops.append(" ".join(ops))

    def linea(self, x1: float, y1: float, x2: float, y2: float, color: Color = BORDE, grosor: float = 0.5) -> None:
        self._ops.append("q %.3f %.3f %.3f RG %.2f w %.2f %.2f m %.2f %.2f l S Q" % (*color, grosor, x1, y1, x2, y2))

    def texto(self, x: float, y: float, texto: str, fuente: str = "F1", tamano: float = 9,
              color: Color = NEGRO, alineacion: str = "izquierda", ancho: float = 0) -> None:
        """Escribe una línea con la línea base en ``y``."""
        texto = _normalizar(texto)
        if alineacion != "izquierda":
            medida = ancho_texto(texto, fuente, tamano)
            x += (ancho - medida) if alineacion == "derecha" else (ancho - medida) / 2
        self._ops.append(
            "BT %.3f %.3f %.3f rg /%s %.2f Tf %.2f %.2f Td %s Tj ET"
            % (*color, fuente, tamano, x, y, _cadena_pdf(texto))
        )

    # -- bloques de texto ------------------------------------------------------

    def parrafo(self, texto: Any, fuente: str = "F1", tamano: float = 9.5, color: Color = NEGRO,
                interlineado: float = 1.35, x: float = MARGEN, ancho: float = ANCHO_UTIL,
                espacio_despues: float = 6) -> None:
        alto_linea = tamano * interlineado
        for linea in partir_lineas(texto, fuente, tamano, ancho):
            self.asegurar(alto_linea)
            self.y -= alto_linea
            self.texto(x, self.y + (alto_linea - tamano) / 2 + 1, linea, fuente, tamano, color)
        self.y -= espacio_despues

    def titulo(self, texto: str, nivel: int = 1) -> None:
        tamano = {1: 16, 2: 12.5, 3: 10.5}[nivel]
        antes = {1: 6, 2: 10, 3: 8}[nivel]
        # Un título nunca queda solo al pie de la página.
        if not self.asegurar(tamano + antes + 60):
            self.y -= antes
        self.y -= tamano
        self.texto(MARGEN, self.y, texto, "F2", tamano, FONDO_CABECERA if nivel < 3 else NEGRO)
        if nivel == 1:
            self.y -= 6
            self.linea(MARGEN, self.y, MARGEN + ANCHO_UTIL, self.y, ACENTO, 1.2)
        self.y -= 8

    # -- tablas ----------------------------------------------------------------

    def tabla(self, columnas: Sequence[Tuple[str, float]], filas: Sequence[Sequence[Any]],
              tamano: float = 8, alineaciones: Optional[Sequence[str]] = None) -> None:
        """Dibuja una tabla que se reparte entre páginas repitiendo la cabecera.

        ``columnas``: ``(título, ancho relativo)``. Cada celda es un texto o un
        diccionario ``{"texto", "fuente", "relleno", "color", "lineas"}``, donde
        ``lineas`` es una lista de ``(texto, fuente, color)`` para celdas con
        varios estilos.
        """
        total = sum(a for _, a in columnas)
        anchos = [ANCHO_UTIL * a / total for _, a in columnas]
        alineaciones = list(alineaciones or ["izquierda"] * len(columnas))
        relleno_x, relleno_y = 3.0, 2.5
        alto_linea = tamano * 1.25

        def preparar(celda: Any, ancho: float, fuente_defecto: str) -> Dict[str, Any]:
            if not isinstance(celda, dict):
                celda = {"texto": celda}
            fuente = celda.get("fuente", fuente_defecto)
            bloques = celda.get("lineas") or [(celda.get("texto", ""), fuente, celda.get("color", NEGRO))]
            lineas = []
            for texto, fuente_b, color_b in bloques:
                for linea in partir_lineas(texto, fuente_b, tamano, ancho - 2 * relleno_x):
                    lineas.append((linea, fuente_b, color_b))
            return {"lineas": lineas, "relleno": celda.get("relleno")}

        def dibujar_fila(celdas: List[Dict[str, Any]], alto: float, cabecera: bool) -> None:
            x = MARGEN
            for indice, (celda, ancho) in enumerate(zip(celdas, anchos)):
                relleno = FONDO_CABECERA if cabecera else celda["relleno"]
                self.rect(x, self.y - alto, ancho, alto, relleno, BORDE, 0.4)
                base = self.y - relleno_y - tamano
                for linea, fuente, color in celda["lineas"]:
                    self.texto(x + relleno_x, base, linea, fuente, tamano, BLANCO if cabecera else color,
                               alineaciones[indice], ancho - 2 * relleno_x)
                    base -= alto_linea
                x += ancho
            self.y -= alto

        def alto_de(celdas: List[Dict[str, Any]]) -> float:
            return max(len(c["lineas"]) for c in celdas) * alto_linea + 2 * relleno_y - (alto_linea - tamano)

        cabecera = [preparar({"texto": t, "fuente": "F2"}, a, "F2") for (t, _), a in zip(columnas, anchos)]
        alto_cabecera = alto_de(cabecera)
        preparadas = [[preparar(c, a, "F1") for c, a in zip(fila, anchos)] for fila in filas]

        primera = preparadas[0] if preparadas else []
        self.asegurar(alto_cabecera + (alto_de(primera) if primera else 0))
        dibujar_fila(cabecera, alto_cabecera, True)
        for celdas in preparadas:
            alto = alto_de(celdas)
            if self.asegurar(alto):
                dibujar_fila(cabecera, alto_cabecera, True)
            dibujar_fila(celdas, alto, False)
        self.y -= 10

    # -- gráficos --------------------------------------------------------------

    def barras(self, filas: Sequence[Tuple[str, Optional[float]]], ancho_etiqueta: float = 150,
               alto_barra: float = 11, color: Color = ACENTO, formato=pct) -> None:
        """Gráfico de barras horizontales con valores 0–1."""
        separacion = 4.0
        x_barra = MARGEN + ancho_etiqueta
        ancho_barra = ANCHO_UTIL - ancho_etiqueta - 40
        self.asegurar(min(len(filas), 6) * (alto_barra + separacion) + 14)
        for etiqueta, valor in filas:
            self.asegurar(alto_barra + separacion + 14)
            self.y -= alto_barra + separacion
            etiqueta_corta = partir_lineas(etiqueta, "F1", 8, ancho_etiqueta - 6)
            texto = etiqueta_corta[0] + ("…" if len(etiqueta_corta) > 1 else "")
            self.texto(MARGEN, self.y + 3, texto, "F1", 8, NEGRO)
            self.rect(x_barra, self.y, ancho_barra, alto_barra, FONDO_SUAVE)
            if valor:
                self.rect(x_barra, self.y, ancho_barra * max(0.0, min(1.0, valor)), alto_barra, color)
            self.texto(x_barra + ancho_barra + 4, self.y + 3, formato(valor), "F2", 8, NEGRO)
        # Escala 0–100 %
        self.y -= 10
        for i in range(5):
            x = x_barra + ancho_barra * i / 4
            self.texto(x - 10, self.y, f"{i * 25} %", "F1", 6.5, GRIS, "centro", 20)
        self.y -= 12

    # -- serialización ---------------------------------------------------------

    def a_pdf(self, titulo: str, pie: str) -> bytes:
        """Devuelve el PDF completo, con pie y número de página en cada hoja."""
        paginas = self.paginas
        total = len(paginas)
        for numero in range(1, total + 1):
            # Las primitivas escriben en la última página: se dibuja el pie de cada
            # una colocándola temporalmente al final.
            self.paginas = [paginas[numero - 1]]
            self.linea(MARGEN, 34, MARGEN + ANCHO_UTIL, 34, BORDE, 0.4)
            self.texto(MARGEN, 24, pie, "F1", 7, GRIS)
            self.texto(MARGEN, 24, f"Página {numero} de {total}", "F1", 7, GRIS, "derecha", ANCHO_UTIL)
        self.paginas = paginas

        objetos: List[bytes] = []

        def agregar(contenido: bytes) -> int:
            objetos.append(contenido)
            return len(objetos)

        catalogo = agregar(b"")  # se rellena al final
        raiz_paginas = agregar(b"")
        fuentes = {
            "F1": agregar(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>"),
            "F2": agregar(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>"),
            "F3": agregar(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Oblique /Encoding /WinAnsiEncoding >>"),
        }
        recursos = "<< /Font << %s >> >>" % " ".join(f"/{k} {v} 0 R" for k, v in fuentes.items())
        hijos = []
        for ops in self.paginas:
            datos = zlib.compress("\n".join(ops).encode("latin-1"))
            contenido = agregar(b"<< /Length %d /Filter /FlateDecode >>\nstream\n" % len(datos) + datos + b"\nendstream")
            hijos.append(agregar(
                (
                    "<< /Type /Page /Parent %d 0 R /MediaBox [0 0 %.2f %.2f] /Resources %s /Contents %d 0 R >>"
                    % (raiz_paginas, ANCHO_PAGINA, ALTO_PAGINA, recursos, contenido)
                ).encode("ascii")
            ))
        objetos[raiz_paginas - 1] = (
            "<< /Type /Pages /Kids [%s] /Count %d >>" % (" ".join(f"{h} 0 R" for h in hijos), len(hijos))
        ).encode("ascii")
        objetos[catalogo - 1] = ("<< /Type /Catalog /Pages %d 0 R >>" % raiz_paginas).encode("ascii")
        ahora = _dt.datetime.now().strftime("D:%Y%m%d%H%M%S")
        info = agregar(
            (
                "<< /Title %s /Creator %s /Producer %s /CreationDate (%s) >>"
                % (_cadena_pdf(_normalizar(titulo)), _cadena_pdf("CiberEvaluador " + __version__),
                   _cadena_pdf("CiberEvaluador " + __version__), ahora)
            ).encode("latin-1")
        )

        salida = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
        posiciones = []
        for numero, contenido in enumerate(objetos, start=1):
            posiciones.append(len(salida))
            salida += b"%d 0 obj\n" % numero + contenido + b"\nendobj\n"
        inicio_xref = len(salida)
        salida += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objetos) + 1)
        for posicion in posiciones:
            salida += b"%010d 00000 n \n" % posicion
        salida += b"trailer\n<< /Size %d /Root %d 0 R /Info %d 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (
            len(objetos) + 1, catalogo, info, inicio_xref
        )
        return bytes(salida)


# ---------------------------------------------------------------------------
# Informe
# ---------------------------------------------------------------------------


def _portada(lienzo: Lienzo, evaluacion: Mapping[str, Any], resultado: Mapping[str, Any], generado: str) -> None:
    lienzo.y -= 10
    lienzo.rect(MARGEN, lienzo.y - 22, 22, 22, ACENTO)
    lienzo.texto(MARGEN + 5.5, lienzo.y - 16, "CE", "F2", 9, BLANCO)
    lienzo.texto(MARGEN + 30, lienzo.y - 16, "CiberEvaluador", "F2", 13, FONDO_CABECERA)
    lienzo.y -= 60
    lienzo.parrafo("INFORME DE AUTOEVALUACIÓN DE CIBERSEGURIDAD", "F2", 9, ACENTO, espacio_despues=2)
    lienzo.parrafo(evaluacion.get("nombre") or "Sin nombre", "F2", 24, NEGRO, 1.2, espacio_despues=18)

    datos = (
        ("Organización", evaluacion.get("organizacion")),
        ("Evaluador/a", evaluacion.get("evaluador")),
        ("Fecha de la evaluación", fecha_larga(evaluacion.get("fecha"))),
        ("Informe generado", generado),
    )
    for etiqueta, valor in datos:
        lienzo.y -= 14
        lienzo.texto(MARGEN, lienzo.y, etiqueta, "F2", 9.5, GRIS)
        lineas = partir_lineas(valor or "—", "F1", 10, ANCHO_UTIL - 150)
        for i, linea in enumerate(lineas):
            if i:
                lienzo.y -= 13
            lienzo.texto(MARGEN + 150, lienzo.y, linea, "F1", 10)
        lienzo.y -= 4
        lienzo.linea(MARGEN, lienzo.y, MARGEN + ANCHO_UTIL, lienzo.y, GRIS_CLARO, 0.5)

    # Medidor de madurez (0–5).
    madurez = resultado["madurez"]
    progreso = resultado["progreso"]
    lienzo.y -= 40
    lienzo.texto(MARGEN, lienzo.y, "Madurez global", "F2", 11, FONDO_CABECERA)
    lienzo.texto(MARGEN, lienzo.y - 34, num(madurez), "F2", 34, ACENTO)
    lienzo.texto(MARGEN + 95, lienzo.y - 34, "de 5", "F1", 14, GRIS)
    lienzo.y -= 60
    ancho_tramo = ANCHO_UTIL / 5
    for i in range(5):
        x = MARGEN + i * ancho_tramo
        lienzo.rect(x + 1, lienzo.y - 14, ancho_tramo - 2, 14, FONDO_SUAVE)
        if madurez:
            llenado = max(0.0, min(1.0, madurez - i))
            if llenado:
                lienzo.rect(x + 1, lienzo.y - 14, (ancho_tramo - 2) * llenado, 14, ACENTO)
        etiqueta = partir_lineas(f"{i + 1}. {puntuacion.NIVELES[i]}", "F1", 7, ancho_tramo - 6)
        for j, linea in enumerate(etiqueta[:2]):
            lienzo.texto(x + 1, lienzo.y - 25 - j * 9, linea, "F1", 7, GRIS)
    lienzo.y -= 56
    lienzo.parrafo(
        f"{progreso['respondidas']} de {progreso['total']} salvaguardas respondidas.", "F1", 10, NEGRO
    )
    lienzo.y -= 30
    lienzo.parrafo(
        "Marco de referencia: CIS Critical Security Controls® v8. Metodología: AuditScripts CIS "
        "Controls Initial Assessment Tool v8.0a.", "F1", 8.5, GRIS,
    )
    lienzo.parrafo(LEYENDA, "F3", 8.5, GRIS)


def _resumen(lienzo: Lienzo, datos, evaluacion, resultado) -> None:
    lienzo.nueva_pagina()
    lienzo.titulo("Resumen")
    lienzo.titulo("Niveles de madurez", 3)
    filas = [[f"{i + 1}. {n}", num(resultado["niveles"][i])] for i, n in enumerate(puntuacion.NIVELES)]
    filas.append([{"texto": "Madurez (suma)", "fuente": "F2", "relleno": FONDO_SUAVE},
                  {"texto": f"{num(resultado['madurez'])} / 5", "fuente": "F2", "relleno": FONDO_SUAVE}])
    lienzo.tabla((("Nivel", 3), ("Valor (0–1)", 1)), filas, 9, ("izquierda", "derecha"))

    lienzo.titulo("Grupos de implementación y dimensiones", 3)
    dims = promedios_dimensiones(datos, evaluacion.get("respuestas"))
    filas = [[f"IG{g} · {DESCRIPCION_IG[g]}", pct(resultado["ig"][str(g)])] for g in puntuacion.GRUPOS_IG]
    filas += [[puntuacion.NOMBRES_DIMENSIONES[d], pct(dims[d])] for d in puntuacion.DIMENSIONES]
    lienzo.tabla((("Indicador", 3), ("Valor", 1)), filas, 9, ("izquierda", "derecha"))

    notas = str(evaluacion.get("notas_generales") or "").strip()
    if notas:
        lienzo.titulo("Notas generales", 3)
        lienzo.parrafo(notas, "F1", 9.5)


def _graficos(lienzo: Lienzo, datos, resultado) -> None:
    lienzo.titulo("Gráficos")
    lienzo.titulo("Puntajes agregados por nivel de madurez", 3)
    lienzo.barras([(n, resultado["niveles"][i]) for i, n in enumerate(puntuacion.NIVELES)], 170,
                  formato=lambda v: num(v))
    lienzo.titulo("Puntajes por grupo de implementación", 3)
    lienzo.barras([(f"IG{g}", resultado["ig"][str(g)]) for g in puntuacion.GRUPOS_IG], 170)
    controles = resultado["controles"]
    lienzo.titulo("Implementación por control (% implementado)", 3)
    lienzo.barras([(f"{c['numero']}. {c['titulo']}", controles[str(c["numero"])]["implementado"])
                   for c in datos["controles"]], 170, 9)
    lienzo.titulo("Riesgo cubierto por control (total de las 4 dimensiones)", 3)
    lienzo.barras([(f"{c['numero']}. {c['titulo']}", controles[str(c["numero"])]["total"])
                   for c in datos["controles"]], 170, 9, _hex("27AE60"))


def _resultados_por_control(lienzo: Lienzo, datos, evaluacion, resultado) -> None:
    lienzo.nueva_pagina()
    lienzo.titulo("Resultados por control")
    respuestas = evaluacion.get("respuestas") if isinstance(evaluacion.get("respuestas"), Mapping) else {}
    filas = []
    for control in datos["controles"]:
        rc = resultado["controles"][str(control["numero"])]
        respondidas = sum(
            1 for s in control["salvaguardas"] if puntuacion.esta_respondida(s, respuestas.get(s["id"]))
        )
        filas.append([
            str(control["numero"]), control["titulo"], pct(rc["politicas"]), pct(rc["implementado"]),
            pct(rc["automatizado"]), pct(rc["reportado"]),
            {"texto": pct(rc["total"]), "fuente": "F2", "relleno": FONDO_SUAVE},
            pct(riesgo_aceptado(rc["total"])), pct(rc["ig"]["1"]), pct(rc["ig"]["2"]), pct(rc["ig"]["3"]),
            f"{respondidas}/{len(control['salvaguardas'])}",
        ])
    columnas = (("#", 2), ("Control", 13), ("Política", 4.2), ("Implem.", 4.2), ("Autom.", 4.2), ("Report.", 4.2),
                ("Riesgo cubierto", 4.6), ("Riesgo aceptado", 4.6), ("IG1", 3.4), ("IG2", 3.4), ("IG3", 3.4),
                ("Resp.", 3.6))
    lienzo.tabla(columnas, filas, 7.2, ["centro", "izquierda"] + ["derecha"] * 9 + ["centro"])


def _attack(lienzo: Lienzo, resultado) -> None:
    lienzo.titulo("Cobertura frente a tácticas MITRE ATT&CK®")

    def chip(nivel: Optional[str], valor: Optional[float]) -> Dict[str, Any]:
        if nivel is None:
            return {"texto": "—"}
        return {"texto": f"{nivel} ({pct(valor)})", "relleno": COLOR_NIVEL[nivel], "fuente": "F2"}

    filas = [[t["tactica"], chip(t["nivel_preventiva"], t["preventiva"]), chip(t["nivel_detectiva"], t["detectiva"])]
             for t in resultado["attack"]]
    lienzo.tabla((("Táctica", 2), ("Preventiva", 1), ("Detectiva", 1)), filas, 8.5)
    lienzo.parrafo("Baja <= 25 % · Moderada <= 75 % · Alta > 75 %.", "F3", 8, GRIS)


def _anexo(lienzo: Lienzo, datos, evaluacion, resultado) -> None:
    lienzo.nueva_pagina()
    lienzo.titulo("Anexo: respuestas por salvaguarda")
    lienzo.parrafo(
        "Texto de las salvaguardas reproducido sin modificar (CIS Controls v8, en inglés), acompañado de un "
        "resumen orientativo en español redactado por CiberEvaluador (no es una traducción oficial). Entre "
        "paréntesis, el puntaje 0–1 de cada respuesta. «(R)» = salvaguarda marcada como revisada.",
        "F3", 8, GRIS,
    )
    respuestas = evaluacion.get("respuestas") if isinstance(evaluacion.get("respuestas"), Mapping) else {}
    columnas = (("ID", 3.4), ("Salvaguarda", 17), ("IG", 3.6), ("Política", 6), ("Implem.", 6), ("Autom.", 6),
                ("Report.", 6), ("Notas", 7))
    for control in datos["controles"]:
        rc = resultado["controles"][str(control["numero"])]
        lienzo.titulo(f"Control {control['numero']}: {control['titulo']}", 3)
        if control.get("resumen_es"):
            lienzo.parrafo(control["resumen_es"], "F1", 8.5, espacio_despues=2)
        lienzo.parrafo(
            f"Riesgo cubierto {pct(rc['total'])} · Riesgo aceptado {pct(riesgo_aceptado(rc['total']))} · "
            f"IG1 {pct(rc['ig']['1'])} · IG2 {pct(rc['ig']['2'])} · IG3 {pct(rc['ig']['3'])}",
            "F2", 8, GRIS, espacio_despues=4,
        )
        filas = []
        for salvaguarda in control["salvaguardas"]:
            respuesta = respuestas.get(salvaguarda["id"])
            revisada = isinstance(respuesta, Mapping) and respuesta.get("revisada") is True
            texto: List[Tuple[str, str, Color]] = []
            if salvaguarda.get("resumen_es"):
                texto.append((salvaguarda["resumen_es"], "F1", NEGRO))
                texto.append((salvaguarda.get("texto", ""), "F3", GRIS))
            else:
                texto.append((salvaguarda.get("texto", ""), "F1", NEGRO))
            fila: List[Any] = [
                {"texto": salvaguarda["id"] + (" (R)" if revisada else ""), "fuente": "F2"},
                {"lineas": texto},
                " ".join(f"IG{g}" for g in salvaguarda.get("ig", [])),
            ]
            aplica = salvaguarda.get("aplica", {})
            for dim in puntuacion.DIMENSIONES:
                if not aplica.get(dim, False):
                    fila.append({"texto": puntuacion.NO_APLICA, "relleno": GRIS_CLARO, "fuente": "F3", "color": GRIS})
                    continue
                indice = puntuacion.indice(respuesta, dim)
                fila.append({
                    "texto": f"{puntuacion.ESCALAS[dim][indice]} ({num(indice * 0.25)})",
                    "relleno": RELLENO_RESPUESTA[indice],
                })
            notas = respuesta.get("notas") if isinstance(respuesta, Mapping) else ""
            fila.append(notas if isinstance(notas, str) else "")
            filas.append(fila)
        lienzo.tabla(columnas, filas, 6.6)


def _creditos(lienzo: Lienzo) -> None:
    lienzo.titulo("Créditos y licencias")
    for linea in (
        "Títulos de control y texto de las salvaguardas: CIS Critical Security Controls® v8 © Center for "
        "Internet Security, Inc. Licencia CC BY-NC-ND 4.0 (https://creativecommons.org/licenses/by-nc-nd/4.0/). "
        "Reproducidos sin modificar. https://www.cisecurity.org/controls",
        "Metodología, escalas, sensores, niveles de madurez y mapeo ATT&CK: AuditScripts CIS Controls Initial "
        "Assessment Tool v8.0a. Licencia CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/). "
        "Traducción y adaptación al español. https://www.auditscripts.com/",
        "Tácticas MITRE ATT&CK®, marca de The MITRE Corporation. https://attack.mitre.org/",
        "Generado con CiberEvaluador (software libre, GPL-3.0-or-later).",
    ):
        lienzo.parrafo("•  " + linea, "F1", 8.5, espacio_despues=3)
    lienzo.y -= 4
    lienzo.parrafo(LEYENDA, "F2", 8.5)


def exportar_pdf(datos: Mapping[str, Any], evaluacion: Mapping[str, Any],
                 ahora: Optional[_dt.datetime] = None) -> bytes:
    """Devuelve el contenido del archivo .pdf con el informe de una evaluación."""
    ahora = ahora or _dt.datetime.now()
    generado = f"{fecha_larga(ahora.date().isoformat())}, {ahora:%H:%M}"
    resultado = puntuacion.calcular(datos, evaluacion.get("respuestas"))
    lienzo = Lienzo()
    _portada(lienzo, evaluacion, resultado, generado)
    _resumen(lienzo, datos, evaluacion, resultado)
    _graficos(lienzo, datos, resultado)
    _resultados_por_control(lienzo, datos, evaluacion, resultado)
    _attack(lienzo, resultado)
    _anexo(lienzo, datos, evaluacion, resultado)
    _creditos(lienzo)
    nombre = str(evaluacion.get("nombre") or "Sin nombre")
    pie = f"CiberEvaluador · {nombre[:70]}"
    return lienzo.a_pdf(f"Autoevaluación: {nombre}", pie)


__all__ = ["exportar_pdf", "partir_lineas", "ancho_texto"]
