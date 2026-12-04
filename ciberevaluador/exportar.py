"""Exportación de una evaluación a Excel (.xlsx) con openpyxl.

El libro contiene:

* **Resumen**: datos de la evaluación, madurez (0–5), tabla de los cinco niveles,
  grupos de implementación, tabla por control, cobertura frente a tácticas
  MITRE ATT&CK® y gráficos nativos de Excel (niveles, IG e implementación por control),
  como el *Dashboard* del original.
* **Instrucciones**: propósito y uso de la herramienta, definición de los campos,
  escalas de respuesta con su puntaje y color, y niveles de madurez (hoja *ReadMe*
  y *Values* del original, traducidas).
* **Una hoja por control** (``Control 01`` … ``Control 18``): los 8 indicadores del
  control, gráfico de anillo riesgo cubierto/aceptado, salvaguardas con su texto
  original en inglés, respuestas en español coloreadas por índice, puntaje 0–1 por
  dimensión y notas.
* **Créditos**: atribuciones y licencias.

El texto de CIS (títulos de control y salvaguardas) se copia tal cual, en inglés y
sin modificar, conforme a su licencia CC BY-NC-ND 4.0.
"""

from __future__ import annotations

import io
import re
import unicodedata
from typing import Any, Dict, Mapping, Optional

from openpyxl import Workbook
from openpyxl.chart import BarChart, DoughnutChart, Reference
from openpyxl.chart.data_source import AxDataSource, StrRef
from openpyxl.chart.label import DataLabelList
from openpyxl.chart.series import DataPoint, SeriesLabel
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from . import __version__, puntuacion

#: Traducción al español de la columna "Sensor o línea base" (AuditScripts, CC BY-SA 4.0).
SENSORES_ES = {
    "Access Management System": "Sistema de gestión de accesos",
    "Application Control System": "Sistema de control de aplicaciones",
    "Asset Inventory and Discovery System": "Sistema de inventario y descubrimiento de activos",
    "Audit Management Program": "Programa de gestión de auditorías",
    "Backup and Recovery System": "Sistema de copias de seguridad y recuperación",
    "Boundary Filtering System": "Sistema de filtrado perimetral",
    "Configuration Management System": "Sistema de gestión de configuraciones",
    "Data Inventory System": "Sistema de inventario de datos",
    "Education and Awareness Program": "Programa de formación y concienciación",
    "Email Filtering System": "Sistema de filtrado de correo electrónico",
    "Endpoint Protection System": "Sistema de protección de endpoints",
    "Identity Management System": "Sistema de gestión de identidades",
    "Incident Management Program": "Programa de gestión de incidentes",
    "Log Management System": "Sistema de gestión de registros (logs)",
    "Network Device Management System": "Sistema de gestión de dispositivos de red",
    "Network Segmentation and Control System": "Sistema de segmentación y control de red",
    "Patch Management System": "Sistema de gestión de parches",
    "Physical Security Program": "Programa de seguridad física",
    "Privileged Account Management System": "Sistema de gestión de cuentas privilegiadas",
    "Remote Access System": "Sistema de acceso remoto",
    "Removable Media Protection System": "Sistema de protección de medios extraíbles",
    "Software Development Standards": "Estándares de desarrollo de software",
    "Software Inventory and Discovery System": "Sistema de inventario y descubrimiento de software",
    "Static Code Analysis System": "Sistema de análisis estático de código",
    "Third Party Management Program": "Programa de gestión de terceros",
    "Vulnerability Management System": "Sistema de gestión de vulnerabilidades",
    "Web Filtering System": "Sistema de filtrado web",
}

#: Leyenda obligatoria de independencia.
LEYENDA = (
    "Herramienta independiente. No está afiliada ni respaldada por el Center for "
    "Internet Security® ni por AuditScripts."
)

#: Filas de la hoja Créditos: (material, titular, licencia, enlace).
CREDITOS = (
    (
        "Títulos de los 18 controles y texto de las salvaguardas (CIS Critical Security Controls® v8)",
        "Center for Internet Security, Inc.",
        "CC BY-NC-ND 4.0 — reproducido sin modificar, en inglés; uso no comercial",
        "https://www.cisecurity.org/controls",
    ),
    (
        "Metodología, escalas de respuesta, columna «Sensor o línea base», niveles de madurez y "
        "mapeo ATT&CK (CIS Controls Initial Assessment Tool v8.0a), traducidos y adaptados",
        "AuditScripts",
        "CC BY-SA 4.0",
        "https://www.auditscripts.com/",
    ),
    (
        "Nombres de las tácticas MITRE ATT&CK®, traducidos",
        "The MITRE Corporation",
        "Términos de uso de MITRE ATT&CK®",
        "https://attack.mitre.org/",
    ),
    (
        "Código de CiberEvaluador",
        "Colaboradores de CiberEvaluador",
        "GPL-3.0-or-later",
        "https://www.gnu.org/licenses/gpl-3.0.html",
    ),
)

ENLACES_LICENCIAS = (
    ("Licencia CC BY-SA 4.0", "https://creativecommons.org/licenses/by-sa/4.0/"),
    ("Licencia CC BY-NC-ND 4.0", "https://creativecommons.org/licenses/by-nc-nd/4.0/"),
)

#: Título y versión de la herramienta original en la que se basa la metodología.
HERRAMIENTA_ORIGINAL = "CIS Controls Initial Assessment Tool (v8.0a) — AuditScripts"

#: Propósito y uso (traducción de la hoja «ReadMe» del original, CC BY-SA 4.0).
INSTRUCCIONES_PROPOSITO = (
    "El propósito de esta herramienta es ofrecer a las organizaciones una forma sencilla de realizar "
    "una evaluación inicial de su nivel de madurez en aseguramiento de la información, con base en los "
    "controles definidos por los CIS Controls.",
    "Para usarla, la persona evaluadora solo tiene que responder a las preguntas de los selectores de "
    "cada salvaguarda en las páginas de los controles 1 a 18 (en la hoja original, «CSC #1» – «CSC #18»). "
    "Al elegir una opción en cada selector, la herramienta calcula automáticamente las puntuaciones y el "
    "nivel de madurez a partir de las respuestas.",
    "Con esas respuestas, el panel (Dashboard) se rellena automáticamente con las puntuaciones de "
    "madurez globales de la organización. Estas puntuaciones sirven para medir el progreso de la "
    "organización y qué porcentaje de los CIS Controls cumple actualmente.",
    "Lo ideal, a largo plazo, es que las organizaciones desplieguen herramientas que automaticen la "
    "recopilación de esta información; mientras tanto, esta herramienta ayuda a iniciar el proceso de "
    "evaluar manualmente el nivel de madurez de la organización.",
    "La hoja original de AuditScripts indica que las preguntas y sugerencias sobre ella pueden dirigirse "
    "a info@auditscripts.com. CiberEvaluador es una herramienta independiente: no envíes allí dudas "
    "sobre esta aplicación.",
)

#: Definición de los 9 campos (hoja «ReadMe» del original): (campo, nombre original, definición).
DEFINICIONES_CAMPOS = (
    ("ID (salvaguarda)", "ID",
     "Número de identificación de la salvaguarda (sub-control) de CIS, tal como figura en la "
     "documentación de los CIS Controls."),
    ("Detalle del control CIS", "CIS Control Detail",
     "Texto de la salvaguarda tal como lo define la documentación de los CIS Controls. Se muestra en "
     "inglés, sin modificar (licencia CC BY-NC-ND 4.0), junto con un resumen orientativo en español "
     "redactado por CiberEvaluador (no es una traducción oficial)."),
    ("Función NIST CSF", "NIST CSF",
     "Función del NIST Cybersecurity Framework a la que corresponde la salvaguarda (Identificar, "
     "Proteger, Detectar, Responder o Recuperar). NIST define estas funciones en el CSF y actúan como "
     "características del control."),
    ("Grupos de implementación", "Implementation Groups",
     "Grupos de implementación (IG1, IG2, IG3) a los que pertenece la salvaguarda. Una salvaguarda "
     "suele aplicarse en varios grupos a la vez."),
    ("Sensor o línea base", "Sensor or Baseline",
     "Tipo de sistema técnico o de línea base que se considera necesario para implementar la "
     "salvaguarda."),
    ("Política definida", "Policy Approved / Defined",
     "Determina si la organización tiene actualmente una política definida que indique que debe "
     "implementar la salvaguarda."),
    ("Control implementado", "Control Implemented",
     "Determina si la organización ha implementado actualmente la salvaguarda y en qué grado."),
    ("Automatizado o forzado técnicamente", "Control Automated",
     "Determina si la organización ha automatizado (o forzado técnicamente) la implementación de la "
     "salvaguarda y en qué grado."),
    ("Reportado al negocio", "Control Reported to Business",
     "Determina si la organización informa sobre la salvaguarda a los representantes del negocio y en "
     "qué grado."),
)

#: Nombres de los cinco niveles («Level One» … «Level Five» en el original).
NOMBRES_NIVELES = ("Nivel uno", "Nivel dos", "Nivel tres", "Nivel cuatro", "Nivel cinco")

#: Nota del original junto a la calificación de madurez («*Rating is on a 0-5 scale.»).
NOTA_MADUREZ = "*La calificación va de 0 a 5."

#: Colores por índice de respuesta (formato condicional del original): 0 rojo … 4 verde.
COLORES_RESPUESTA = ("E74C3C", "E67E22", "F39C12", "F1C40F", "27AE60")
#: Nombre de cada color (para la leyenda).
NOMBRES_COLORES = ("rojo", "naranja", "ámbar", "amarillo", "verde")
#: Texto oscuro sobre los cinco colores: contraste ≥ 5,8:1 en todos (WCAG AA).
COLOR_TEXTO_RESPUESTA = "1A1A1A"
_RELLENO_RESPUESTA = tuple(PatternFill("solid", fgColor=c) for c in COLORES_RESPUESTA)
_FUENTE_RESPUESTA = Font(color=COLOR_TEXTO_RESPUESTA)
_RELLENO_NO_APLICA = PatternFill("solid", fgColor="E7E6E6")
_FUENTE_NO_APLICA = Font(color="595959", italic=True)

#: Indicadores por control (filas ocultas de cálculo del original, ahora visibles).
INDICADORES_CONTROL = (
    ("Todas las políticas aprobadas", "politicas"),
    ("Todos los controles implementados", "implementado"),
    ("Todos los controles automatizados", "automatizado"),
    ("Todos los controles reportados", "reportado"),
    ("Porcentaje total completado", "total"),
    ("Grupo de implementación 1 completado", "ig1"),
    ("Grupo de implementación 2 completado", "ig2"),
    ("Grupo de implementación 3 completado", "ig3"),
)

#: Nombres cortos de las dimensiones (cabeceras de las columnas de puntaje).
NOMBRES_CORTOS = {
    "politica": "política",
    "implementado": "implementado",
    "automatizado": "automatizado",
    "reportado": "reportado",
}

#: Texto para un valor sin datos (p. ej. control sin salvaguardas IG1). Nunca 0 %.
SIN_DATOS = "N/D"

#: Fila de cabecera de la tabla de salvaguardas en cada hoja de control.
FILA_CABECERA_CONTROL = 16

_FUENTE_TITULO = Font(bold=True, size=14)
_FUENTE_SECCION = Font(bold=True, size=12)
_FUENTE_CABECERA = Font(bold=True, color="FFFFFF")
_RELLENO_CABECERA = PatternFill("solid", fgColor="1F4E79")
#: Cobertura ATT&CK: Baja en rojo #A20000 como el original; Moderada ámbar; Alta verde.
_RELLENO_NIVEL = {
    "Baja": PatternFill("solid", fgColor="A20000"),
    "Moderada": PatternFill("solid", fgColor="F39C12"),
    "Alta": PatternFill("solid", fgColor="27AE60"),
}
_FUENTE_NIVEL = {
    "Baja": Font(bold=True, color="FFFFFF"),
    "Moderada": Font(bold=True, color=COLOR_TEXTO_RESPUESTA),
    "Alta": Font(bold=True, color=COLOR_TEXTO_RESPUESTA),
}
_BORDE = Border(*(Side(style="thin", color="BFBFBF"),) * 4)
_AJUSTE = Alignment(wrap_text=True, vertical="top")
_PORCENTAJE = "0%"
_DECIMAL = "0.00"


def _limpiar(texto: Any) -> Any:
    """Elimina caracteres no admitidos por el formato XML de Excel."""
    if isinstance(texto, str):
        return ILLEGAL_CHARACTERS_RE.sub("", texto)
    return texto


def _escribir(hoja, fila: int, columna: int, valor: Any, formato: Optional[str] = None):
    """Escribe una celda. Los textos se fuerzan como texto literal para que nunca se
    interpreten como fórmulas (prevención de inyección de fórmulas en hojas de cálculo)."""
    celda = hoja.cell(row=fila, column=columna)
    valor = _limpiar(valor)
    celda.value = valor
    if isinstance(valor, str):
        celda.data_type = "s"
    if formato and isinstance(valor, (int, float)):
        celda.number_format = formato
    return celda


def _cabecera(hoja, fila: int, titulos) -> None:
    for columna, titulo in enumerate(titulos, start=1):
        celda = _escribir(hoja, fila, columna, titulo)
        celda.font = _FUENTE_CABECERA
        celda.fill = _RELLENO_CABECERA
        celda.alignment = Alignment(wrap_text=True, vertical="center")
        celda.border = _BORDE


def _fila(hoja, fila: int, valores, formatos=None, ajustar: bool = False) -> None:
    for indice, valor in enumerate(valores):
        formato = formatos[indice] if formatos else None
        celda = _escribir(hoja, fila, indice + 1, valor, formato)
        celda.border = _BORDE
        if ajustar:
            celda.alignment = _AJUSTE


def _anchos(hoja, anchos) -> None:
    for indice, ancho in enumerate(anchos, start=1):
        hoja.column_dimensions[get_column_letter(indice)].width = ancho


def _texto_ig(ig) -> str:
    return ", ".join(f"IG{g}" for g in sorted(ig))


def _texto_dimension(salvaguarda: Mapping[str, Any], respuesta: Any, dim: str) -> str:
    if not salvaguarda.get("aplica", {}).get(dim, False):
        return puntuacion.NO_APLICA
    return puntuacion.ESCALAS[dim][puntuacion.indice(respuesta, dim)]


def _o_sin_datos(valor: Optional[float]) -> Any:
    """Devuelve el valor o «N/D» si es ``None`` (nunca 0 %)."""
    return SIN_DATOS if valor is None else valor


def _colorear_respuesta(celda, indice: Optional[int]) -> None:
    """Rellena una celda con el color del índice de respuesta (0 rojo … 4 verde)."""
    if indice is None:
        celda.fill = _RELLENO_NO_APLICA
        celda.font = _FUENTE_NO_APLICA
    else:
        celda.fill = _RELLENO_RESPUESTA[indice]
        celda.font = _FUENTE_RESPUESTA


def _sin_superponer(titulo) -> None:
    """Marca un título como no superpuesto: Excel lo superpone si falta ``overlay``."""
    if titulo is not None:
        titulo.overlay = False


def _titulo_grafico(grafico, titulo: str, alto: float = 7.5, ancho: float = 16.0) -> None:
    grafico.title = titulo
    _sin_superponer(grafico.title)
    if grafico.legend is not None:
        grafico.legend.overlay = False
    grafico.height = alto
    grafico.width = ancho


def _categorias_texto(grafico, categorias: Reference) -> None:
    """Usa las celdas como etiquetas de texto del eje de categorías (strRef)."""
    for serie in grafico.series:
        serie.cat = AxDataSource(strRef=StrRef(f=str(categorias)))


def _solo_etiquetas(mostrar_valor: bool = False, mostrar_porcentaje: bool = False) -> DataLabelList:
    """Etiquetas de datos solo con el valor (o el porcentaje), sin categoría ni serie."""
    return DataLabelList(
        showVal=mostrar_valor,
        showPercent=mostrar_porcentaje,
        showCatName=False,
        showSerName=False,
        showLegendKey=False,
        showLeaderLines=False,
    )


def _etiquetas_valor(grafico, formato: str) -> None:
    grafico.dataLabels = _solo_etiquetas(mostrar_valor=True)
    grafico.dataLabels.numFmt = formato


def _grafico_barras(hoja, titulo: str, col_valores: int, col_categorias: int, fila_ini: int,
                    fila_fin: int, color: str, formato: str, maximo: float, titulo_y: str,
                    titulo_x: str, nombre_serie: str) -> BarChart:
    """Gráfico de columnas nativo de Excel sobre un rango de la hoja."""
    grafico = BarChart()
    grafico.type = "col"
    _titulo_grafico(grafico, titulo)
    valores = Reference(hoja, min_col=col_valores, min_row=fila_ini, max_row=fila_fin)
    categorias = Reference(hoja, min_col=col_categorias, min_row=fila_ini, max_row=fila_fin)
    grafico.add_data(valores, titles_from_data=False)
    _categorias_texto(grafico, categorias)
    serie = grafico.series[0]
    serie.tx = SeriesLabel(v=nombre_serie)
    serie.graphicalProperties.solidFill = color
    serie.graphicalProperties.line.solidFill = color
    grafico.y_axis.scaling.min = 0
    grafico.y_axis.scaling.max = maximo
    grafico.y_axis.number_format = formato
    grafico.y_axis.title = titulo_y
    grafico.x_axis.title = titulo_x
    _sin_superponer(grafico.y_axis.title)
    _sin_superponer(grafico.x_axis.title)
    grafico.x_axis.axPos = "b"
    grafico.y_axis.delete = False
    grafico.x_axis.delete = False
    grafico.legend = None
    grafico.gapWidth = 65
    _etiquetas_valor(grafico, formato)
    return grafico


def _hoja_resumen(libro: Workbook, datos, evaluacion, resultado) -> None:
    hoja = libro.active
    hoja.title = "Resumen"
    _anchos(hoja, (12, 52, 14, 14, 14, 14, 16, 16, 10, 10, 10))

    _escribir(hoja, 1, 1, "Informe de autoevaluación — CIS Critical Security Controls® v8").font = _FUENTE_TITULO
    fila = 3
    for etiqueta, clave in (
        ("Evaluación", "nombre"),
        ("Organización", "organizacion"),
        ("Evaluador/a", "evaluador"),
        ("Fecha", "fecha"),
        ("Notas generales", "notas_generales"),
    ):
        _escribir(hoja, fila, 1, etiqueta).font = Font(bold=True)
        celda = _escribir(hoja, fila, 2, evaluacion.get(clave, "") or "")
        celda.alignment = _AJUSTE
        fila += 1
    progreso = resultado["progreso"]
    _escribir(hoja, fila, 1, "Progreso").font = Font(bold=True)
    _escribir(hoja, fila, 2, f"{progreso['respondidas']} de {progreso['total']} salvaguardas respondidas")
    fila += 1
    _escribir(hoja, fila, 1, "Metodología").font = Font(bold=True)
    _escribir(hoja, fila, 2, HERRAMIENTA_ORIGINAL)
    fila += 2

    # Tabla de niveles (Level One … Five) con descripción y puntaje, y calificación 0–5.
    _escribir(hoja, fila, 1, "Niveles de madurez").font = _FUENTE_SECCION
    fila += 1
    _cabecera(hoja, fila, ("Nivel", "Descripción", "Puntaje (0–1)"))
    fila_niveles = fila + 1
    for nombre_nivel, nombre, valor in zip(NOMBRES_NIVELES, puntuacion.NIVELES, resultado["niveles"]):
        fila += 1
        _fila(hoja, fila, (nombre_nivel, nombre, _o_sin_datos(valor)), (None, None, _DECIMAL))
    fila_niveles_fin = fila
    fila += 1
    _escribir(hoja, fila, 2, "Calificación de madurez*").font = _FUENTE_SECCION
    celda = _escribir(hoja, fila, 3, _o_sin_datos(resultado["madurez"]), _DECIMAL)
    celda.font = _FUENTE_SECCION
    celda.border = _BORDE
    fila += 1
    _escribir(hoja, fila, 2, NOTA_MADUREZ).font = Font(italic=True)
    fila += 2

    _escribir(hoja, fila, 1, "Grupos de implementación (control implementado)").font = _FUENTE_SECCION
    fila += 1
    _cabecera(hoja, fila, ("Grupo", "Descripción", "Valor"))
    fila_ig = fila + 1
    for g in puntuacion.GRUPOS_IG:
        fila += 1
        _fila(
            hoja,
            fila,
            (f"IG{g}", f"Grupo de implementación {g}", _o_sin_datos(resultado["ig"][str(g)])),
            (None, None, _PORCENTAJE),
        )
    fila_ig_fin = fila
    fila += 2

    _escribir(hoja, fila, 1, "Resultados por control").font = _FUENTE_SECCION
    fila += 1
    _cabecera(
        hoja,
        fila,
        (
            "Control",
            "Título (CIS, en inglés)",
            "Política definida",
            "Control implementado",
            "Automatizado",
            "Reportado",
            "Riesgo cubierto",
            "Riesgo aceptado",
            "IG1",
            "IG2",
            "IG3",
        ),
    )
    fila_controles = fila + 1
    for control in datos["controles"]:
        c = resultado["controles"][str(control["numero"])]
        aceptado = None if c["total"] is None else 1 - c["total"]
        fila += 1
        _fila(
            hoja,
            fila,
            (
                control["numero"],
                control["titulo"],
                _o_sin_datos(c["politicas"]),
                _o_sin_datos(c["implementado"]),
                _o_sin_datos(c["automatizado"]),
                _o_sin_datos(c["reportado"]),
                _o_sin_datos(c["total"]),
                _o_sin_datos(aceptado),
                _o_sin_datos(c["ig"]["1"]),
                _o_sin_datos(c["ig"]["2"]),
                _o_sin_datos(c["ig"]["3"]),
            ),
            (None, None) + (_PORCENTAJE,) * 9,
        )
    fila_controles_fin = fila
    fila += 2

    _escribir(hoja, fila, 1, "Cobertura frente a tácticas MITRE ATT&CK®").font = _FUENTE_SECCION
    fila += 1
    _cabecera(hoja, fila, ("", "Táctica", "Preventiva", "Capacidad preventiva", "Detectiva", "Capacidad detectiva"))
    for tactica in resultado["attack"]:
        fila += 1
        _fila(
            hoja,
            fila,
            (
                "",
                tactica["tactica"],
                _o_sin_datos(tactica["preventiva"]),
                tactica["nivel_preventiva"] or SIN_DATOS,
                _o_sin_datos(tactica["detectiva"]),
                tactica["nivel_detectiva"] or SIN_DATOS,
            ),
            (None, None, _PORCENTAJE, None, _PORCENTAJE, None),
        )
        for columna, clave in ((4, "nivel_preventiva"), (6, "nivel_detectiva")):
            relleno = _RELLENO_NIVEL.get(tactica[clave])
            if relleno:
                celda = hoja.cell(row=fila, column=columna)
                celda.fill = relleno
                celda.font = _FUENTE_NIVEL[tactica[clave]]
    fila += 1
    _escribir(hoja, fila, 2, "Baja ≤ 25 % · Moderada ≤ 75 % · Alta > 75 %.").font = Font(italic=True)
    fila += 2
    _escribir(hoja, fila, 1, LEYENDA).font = Font(italic=True)
    fila += 1
    _escribir(hoja, fila, 1, "Metodología: AuditScripts, licencia CC BY-SA 4.0. Ver la hoja «Créditos».").font = Font(italic=True)

    # Gráficos nativos (equivalentes a los del Dashboard original).
    hoja.add_chart(
        _grafico_barras(hoja, "Puntajes agregados por nivel de madurez", 3, 1, fila_niveles,
                        fila_niveles_fin, "1F4E79", _DECIMAL, 1, "Puntaje (0–1)", "Nivel",
                        "Puntaje del nivel"),
        "M2",
    )
    hoja.add_chart(
        _grafico_barras(hoja, "Puntajes por grupo de implementación", 3, 1, fila_ig, fila_ig_fin,
                        "1A8F7A", _PORCENTAJE, 1, "Implementado", "Grupo", "Implementado"),
        "M18",
    )
    grafico = _grafico_barras(hoja, "Implementación por control (% implementado)", 4, 1, fila_controles,
                              fila_controles_fin, "2361D8", _PORCENTAJE, 1, "Control implementado",
                              "Control", "Control implementado")
    grafico.width = 24
    hoja.add_chart(grafico, "M34")


def _hoja_instrucciones(libro: Workbook) -> None:
    """Equivalente traducido de las hojas «ReadMe» y «Values» del original."""
    hoja = libro.create_sheet("Instrucciones")
    _anchos(hoja, (34, 26, 44, 14, 14))
    _escribir(hoja, 1, 1, "Instrucciones — léelas primero").font = _FUENTE_TITULO
    _escribir(hoja, 2, 1, f"Basado en {HERRAMIENTA_ORIGINAL}.").font = Font(italic=True)
    fila = 4
    _escribir(hoja, fila, 1, "Propósito y uso").font = _FUENTE_SECCION
    for parrafo in INSTRUCCIONES_PROPOSITO:
        fila += 1
        hoja.merge_cells(start_row=fila, start_column=1, end_row=fila, end_column=5)
        celda = _escribir(hoja, fila, 1, parrafo)
        celda.alignment = _AJUSTE
        hoja.row_dimensions[fila].height = 15 * (1 + len(parrafo) // 120)
    fila += 2

    _escribir(hoja, fila, 1, "Definición de los campos").font = _FUENTE_SECCION
    fila += 1
    _cabecera(hoja, fila, ("Campo", "Nombre en el original", "Definición"))
    for campo, original, definicion in DEFINICIONES_CAMPOS:
        fila += 1
        _fila(hoja, fila, (campo, original, definicion), ajustar=True)
        hoja.row_dimensions[fila].height = 15 * (1 + len(definicion) // 45)
    fila += 2

    _escribir(hoja, fila, 1, "Escalas de respuesta (puntaje = índice × 0,25)").font = _FUENTE_SECCION
    fila += 1
    _cabecera(hoja, fila, ("Dimensión", "Índice y color", "Respuesta", "Puntaje (0–1)"))
    for dim in puntuacion.DIMENSIONES:
        for indice, texto in enumerate(puntuacion.ESCALAS[dim]):
            fila += 1
            _fila(
                hoja,
                fila,
                (puntuacion.NOMBRES_DIMENSIONES[dim], f"{indice} · {NOMBRES_COLORES[indice]}", texto, indice * 0.25),
                (None, None, None, _DECIMAL),
            )
            _colorear_respuesta(hoja.cell(row=fila, column=2), indice)
            _colorear_respuesta(hoja.cell(row=fila, column=3), indice)
    fila += 1
    _fila(hoja, fila, ("Cualquiera", "—", puntuacion.NO_APLICA, "Se excluye de los promedios"))
    _colorear_respuesta(hoja.cell(row=fila, column=3), None)
    fila += 1
    _escribir(hoja, fila, 1, "Valor por defecto de toda dimensión aplicable: índice 0 (igual que el original).").font = Font(italic=True)
    fila += 2

    _escribir(hoja, fila, 1, "Niveles de madurez").font = _FUENTE_SECCION
    fila += 1
    _cabecera(hoja, fila, ("Nivel", "Descripción", "Cálculo"))
    calculos = (
        "Promedio de «Política definida» de las 153 salvaguardas",
        "Promedio de «Control implementado» de las salvaguardas de los controles 1 a 5",
        "Promedio de «Control implementado» de las salvaguardas de los controles 6 a 18 (como el original)",
        "Promedio de «Automatizado» de todas las salvaguardas donde aplica",
        "Promedio de «Reportado» de todas las salvaguardas donde aplica",
    )
    for nombre_nivel, nombre, calculo in zip(NOMBRES_NIVELES, puntuacion.NIVELES, calculos):
        fila += 1
        _fila(hoja, fila, (nombre_nivel, nombre, calculo), ajustar=True)
    fila += 1
    _escribir(hoja, fila, 1, "Calificación de madurez = suma de los cinco niveles. " + NOTA_MADUREZ).font = Font(italic=True)
    fila += 2
    _escribir(hoja, fila, 1, "Cobertura ATT&CK: Baja ≤ 25 % · Moderada ≤ 75 % · Alta > 75 % (promedio del % implementado de los controles asociados).")
    fila += 2
    _escribir(hoja, fila, 1, "Esta obra (metodología de AuditScripts) se distribuye bajo licencia Creative Commons "
              "Atribución-CompartirIgual 4.0 Internacional (CC BY-SA 4.0).").font = Font(italic=True)


def _hoja_control(libro: Workbook, control, evaluacion, resultado) -> None:
    numero = control["numero"]
    hoja = libro.create_sheet(f"Control {numero:02d}")
    _anchos(hoja, (10, 70, 14, 12, 30, 24, 28, 28, 28, 40, 10, 12, 12, 12, 12, 60))
    titulo = _escribir(hoja, 1, 1, f"Control {numero}: {control['titulo']}")
    titulo.font = _FUENTE_TITULO
    if control.get("resumen_es"):
        _escribir(hoja, 1, 3, control["resumen_es"]).font = Font(italic=True)
    c = resultado["controles"][str(numero)]
    _escribir(hoja, 2, 1, "Riesgo cubierto")
    _escribir(hoja, 2, 3, _o_sin_datos(c["total"]), _PORCENTAJE)
    _escribir(hoja, 3, 1, "Riesgo aceptado")
    _escribir(hoja, 3, 3, _o_sin_datos(None if c["total"] is None else 1 - c["total"]), _PORCENTAJE)

    # Los 8 indicadores del control (filas ocultas del original, ahora visibles).
    _escribir(hoja, 4, 1, "Indicadores del control").font = _FUENTE_SECCION
    _cabecera(hoja, 5, ("Indicador", "", "Valor", "Restante"))
    valores = dict(c, ig1=c["ig"]["1"], ig2=c["ig"]["2"], ig3=c["ig"]["3"])
    fila = 5
    for etiqueta, clave in INDICADORES_CONTROL:
        fila += 1
        valor = valores[clave]
        _fila(
            hoja,
            fila,
            (etiqueta, None, _o_sin_datos(valor), _o_sin_datos(None if valor is None else 1 - valor)),
            (None, None, _PORCENTAJE, _PORCENTAJE),
        )

    # Gráfico de anillo «Implementación total del control» (riesgo cubierto vs aceptado).
    if c["total"] is not None:
        anillo = DoughnutChart(holeSize=60)
        _titulo_grafico(anillo, f"Implementación total del control {numero}", alto=6.5, ancho=10)
        anillo.add_data(Reference(hoja, min_col=3, min_row=2, max_row=3), titles_from_data=False)
        _categorias_texto(anillo, Reference(hoja, min_col=1, min_row=2, max_row=3))
        serie = anillo.series[0]
        for indice, color in enumerate(("27AE60", "E74C3C")):
            punto = DataPoint(idx=indice)
            punto.graphicalProperties.solidFill = color
            punto.graphicalProperties.line.solidFill = "FFFFFF"
            serie.dPt.append(punto)
        anillo.dataLabels = _solo_etiquetas(mostrar_porcentaje=True)
        hoja.add_chart(anillo, "F1")

    fila_cabecera = FILA_CABECERA_CONTROL
    _cabecera(
        hoja,
        fila_cabecera,
        (
            "Salvaguarda",
            "Texto (CIS, en inglés)",
            "Función NIST",
            "Grupos (IG)",
            "Sensor o línea base",
            puntuacion.NOMBRES_DIMENSIONES["politica"],
            puntuacion.NOMBRES_DIMENSIONES["implementado"],
            puntuacion.NOMBRES_DIMENSIONES["automatizado"],
            puntuacion.NOMBRES_DIMENSIONES["reportado"],
            "Notas",
            "Revisada",
            *(f"Puntaje {NOMBRES_CORTOS[d]} (0–1)" for d in puntuacion.DIMENSIONES),
            "Resumen en español (orientativo, no es traducción oficial)",
        ),
    )
    hoja.freeze_panes = f"A{fila_cabecera + 1}"
    respuestas = evaluacion.get("respuestas") or {}
    fila = fila_cabecera
    for salvaguarda in control["salvaguardas"]:
        respuesta = respuestas.get(salvaguarda["id"])
        if not isinstance(respuesta, Mapping):
            respuesta = {}
        notas = respuesta.get("notas", "")
        aplica = salvaguarda.get("aplica", {})
        indices = [
            puntuacion.indice(respuesta, dim) if aplica.get(dim, False) else None
            for dim in puntuacion.DIMENSIONES
        ]
        fila += 1
        _fila(
            hoja,
            fila,
            (
                salvaguarda["id"],
                salvaguarda["texto"],
                puntuacion.NIST_ES.get(salvaguarda["nist_csf"], salvaguarda["nist_csf"]),
                _texto_ig(salvaguarda.get("ig", [])),
                SENSORES_ES.get(salvaguarda["sensor"], salvaguarda["sensor"]),
                *(_texto_dimension(salvaguarda, respuesta, dim) for dim in puntuacion.DIMENSIONES),
                notas if isinstance(notas, str) else "",
                "Sí" if respuesta.get("revisada") is True else "No",
                *(puntuacion.NO_APLICA if i is None else i * 0.25 for i in indices),
                salvaguarda.get("resumen_es", ""),
            ),
            (None,) * 11 + (_DECIMAL,) * 4 + (None,),
            ajustar=True,
        )
        for desplazamiento, indice in enumerate(indices):
            _colorear_respuesta(hoja.cell(row=fila, column=6 + desplazamiento), indice)
            _colorear_respuesta(hoja.cell(row=fila, column=12 + desplazamiento), indice)


def _hoja_creditos(libro: Workbook) -> None:
    hoja = libro.create_sheet("Créditos")
    _anchos(hoja, (70, 34, 50, 45))
    _escribir(hoja, 1, 1, "Créditos y licencias").font = _FUENTE_TITULO
    _escribir(hoja, 2, 1, LEYENDA).font = Font(italic=True)
    fila = 4
    _cabecera(hoja, fila, ("Material", "Titular", "Licencia", "Enlace"))
    for material, titular, licencia, enlace in CREDITOS + tuple(
        (nombre, "Creative Commons", nombre.replace("Licencia ", ""), url) for nombre, url in ENLACES_LICENCIAS
    ):
        fila += 1
        _fila(hoja, fila, (material, titular, licencia, enlace), ajustar=True)
        celda = hoja.cell(row=fila, column=4)
        celda.hyperlink = enlace
        celda.font = Font(color="0563C1", underline="single")
    fila += 2
    for linea in (
        "CIS®, CIS Controls® y CIS Critical Security Controls® son marcas registradas del Center for "
        "Internet Security, Inc.",
        "MITRE ATT&CK® es una marca registrada de The MITRE Corporation.",
        "El texto de los controles y salvaguardas de CIS se reproduce en inglés, sin modificaciones, "
        "bajo CC BY-NC-ND 4.0, solo para uso no comercial. Los resúmenes en español son orientativos, "
        "redactados por CiberEvaluador con sus propias palabras; no son una traducción oficial de CIS.",
        "La metodología de AuditScripts se ha traducido y adaptado; el material derivado se distribuye "
        "bajo CC BY-SA 4.0.",
        f"Generado con CiberEvaluador {__version__}.",
    ):
        celda = _escribir(hoja, fila, 1, linea)
        celda.alignment = Alignment(wrap_text=False)
        fila += 1


def libro_excel(datos: Mapping[str, Any], evaluacion: Mapping[str, Any]) -> Workbook:
    """Construye el libro de Excel de una evaluación."""
    resultado = puntuacion.calcular(datos, evaluacion.get("respuestas"))
    libro = Workbook()
    _hoja_resumen(libro, datos, evaluacion, resultado)
    _hoja_instrucciones(libro)
    for control in datos["controles"]:
        _hoja_control(libro, control, evaluacion, resultado)
    _hoja_creditos(libro)
    libro.properties.title = _limpiar(f"Autoevaluación: {evaluacion.get('nombre', '')}")[:200]
    libro.properties.creator = "CiberEvaluador"
    return libro


def exportar_excel(datos: Mapping[str, Any], evaluacion: Mapping[str, Any]) -> bytes:
    """Devuelve el contenido del archivo .xlsx de una evaluación."""
    buffer = io.BytesIO()
    libro_excel(datos, evaluacion).save(buffer)
    return buffer.getvalue()


def nombre_archivo(evaluacion: Mapping[str, Any], extension: str) -> Dict[str, str]:
    """Nombre de archivo para descargar una evaluación.

    Devuelve ``{"ascii": ..., "utf8": ...}``: una versión solo ASCII para
    ``filename=`` y otra completa para ``filename*=`` (RFC 6266).
    """
    nombre = str(evaluacion.get("nombre") or "evaluacion")
    nombre = re.sub(r'[\\/:*?"<>|\x00-\x1f\x7f]+', "_", nombre).strip(" ._") or "evaluacion"
    nombre = nombre[:80]
    ascii_ = unicodedata.normalize("NFKD", nombre).encode("ascii", "ignore").decode("ascii")
    ascii_ = re.sub(r"[^A-Za-z0-9 ._-]+", "_", ascii_).strip(" ._") or "evaluacion"
    return {"ascii": f"{ascii_}.{extension}", "utf8": f"{nombre}.{extension}"}
