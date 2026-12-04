"""Cálculo de la puntuación de una evaluación.

Reproduce con exactitud las fórmulas de la hoja *AuditScripts CIS Controls Initial
Assessment Tool v8.0a* (metodología con licencia CC BY-SA 4.0). Esta lógica existe
también en ``static/js/puntuacion.js`` y ambas implementaciones deben devolver los
mismos resultados (lo comprueba ``tests/test_paridad_js.py``).

Convenciones:

* Cada dimensión de una salvaguarda vale un índice entero 0–4; su puntaje es
  ``índice × 0.25``.
* Las dimensiones marcadas como no aplicables (``aplica[dim] == False``) se excluyen
  de todos los promedios.
* ``prom()`` de un conjunto vacío es ``None`` (``null`` en JSON), nunca 0.
"""

from __future__ import annotations

from typing import Any, Dict, Iterable, List, Mapping, Optional

#: Dimensiones evaluadas en cada salvaguarda, en el orden del Excel original.
DIMENSIONES = ("politica", "implementado", "automatizado", "reportado")

#: Nombre de cada dimensión en español.
NOMBRES_DIMENSIONES = {
    "politica": "Política definida",
    "implementado": "Control implementado",
    "automatizado": "Automatizado o forzado técnicamente",
    "reportado": "Reportado al negocio",
}

#: Etiquetas en español de cada índice (0–4) por dimensión.
ESCALAS = {
    "politica": (
        "Sin política",
        "Política informal",
        "Política escrita parcial",
        "Política escrita",
        "Política escrita y aprobada",
    ),
    "implementado": (
        "No implementado",
        "Partes de la política implementadas",
        "Implementado en algunos sistemas",
        "Implementado en la mayoría de los sistemas",
        "Implementado en todos los sistemas",
    ),
    "automatizado": (
        "No automatizado",
        "Partes de la política automatizadas",
        "Automatizado en algunos sistemas",
        "Automatizado en la mayoría de los sistemas",
        "Automatizado en todos los sistemas",
    ),
    "reportado": (
        "No reportado",
        "Partes de la política reportadas",
        "Reportado en algunos sistemas",
        "Reportado en la mayoría de los sistemas",
        "Reportado en todos los sistemas",
    ),
}

#: Texto que se muestra para una dimensión no aplicable.
NO_APLICA = "No aplica"

#: Valor máximo del índice de una dimensión.
INDICE_MAXIMO = 4

#: Grupos de implementación.
GRUPOS_IG = (1, 2, 3)

#: Nombres de los cinco niveles de madurez, en orden.
NIVELES = (
    "Políticas completas",
    "Controles 1–5 implementados",
    "Todos los controles implementados",
    "Todos los controles automatizados",
    "Todos los controles reportados",
)

#: Funciones del NIST CSF traducidas al español.
NIST_ES = {
    "Identify": "Identificar",
    "Protect": "Proteger",
    "Detect": "Detectar",
    "Respond": "Responder",
    "Recover": "Recuperar",
}

#: Cobertura frente a tácticas MITRE ATT&CK®: (táctica, controles preventivos,
#: controles detectivos). El orden de los controles es el del Excel original.
TACTICAS_ATTACK = (
    ("Acceso inicial", (2, 7, 4, 5, 9), (1, 8)),
    ("Ejecución", (2, 7, 4, 5), (1, 8)),
    ("Persistencia", (2, 7, 4, 5), (1, 8)),
    ("Escalada de privilegios", (2, 7, 4, 5), (1, 8)),
    ("Evasión de defensas", (2, 7, 4, 5), (1, 8)),
    ("Acceso a credenciales", (2, 7, 4, 5, 6), (1, 8)),
    ("Descubrimiento", (2, 7, 4, 5, 13, 14, 6), (1, 8)),
    ("Movimiento lateral", (2, 7, 4, 5, 12, 13, 6), (1, 8)),
    ("Recolección", (2, 7, 4, 5, 12, 13, 6), (1, 8)),
    ("Comando y control", (12, 13), (1, 8, 13)),
    ("Exfiltración", (12, 13), (1, 8, 13)),
)


def prom(valores: Iterable[Optional[float]]) -> Optional[float]:
    """Media aritmética de los valores no nulos; ``None`` si no hay ninguno."""
    lista = [v for v in valores if v is not None]
    if not lista:
        return None
    return sum(lista) / len(lista)


def clasificar(valor: Optional[float]) -> Optional[str]:
    """Clasifica una cobertura ATT&CK en "Baja", "Moderada" o "Alta"."""
    if valor is None:
        return None
    if valor <= 0.25:
        return "Baja"
    if valor <= 0.75:
        return "Moderada"
    return "Alta"


def indice(respuesta: Optional[Mapping[str, Any]], dimension: str) -> int:
    """Devuelve el índice (0–4) de una dimensión; 0 si falta o no es válido."""
    if not isinstance(respuesta, Mapping):
        return 0
    valor = respuesta.get(dimension, 0)
    if isinstance(valor, bool) or not isinstance(valor, int):
        return 0
    if valor < 0 or valor > INDICE_MAXIMO:
        return 0
    return valor


def esta_respondida(salvaguarda: Mapping[str, Any], respuesta: Optional[Mapping[str, Any]]) -> bool:
    """Una salvaguarda cuenta como respondida si alguna dimensión aplicable es
    distinta del valor por defecto (0) o si está marcada como "revisada"."""
    if not isinstance(respuesta, Mapping):
        return False
    if respuesta.get("revisada") is True:
        return True
    aplica = salvaguarda.get("aplica", {})
    return any(aplica.get(dim, False) and indice(respuesta, dim) != 0 for dim in DIMENSIONES)


def calcular(datos: Mapping[str, Any], respuestas: Optional[Mapping[str, Any]]) -> Dict[str, Any]:
    """Calcula todos los indicadores de una evaluación.

    :param datos: contenido de ``controles_v8.json``.
    :param respuestas: diccionario ``{id_salvaguarda: {dimension: índice, ...}}``;
        las claves ausentes toman los valores por defecto.
    :returns: diccionario con las claves ``controles``, ``ig``, ``niveles``,
        ``madurez``, ``attack`` y ``progreso`` (ver la especificación, sección 4).
    """
    if not isinstance(respuestas, Mapping):
        respuestas = {}

    controles: Dict[str, Dict[str, Any]] = {}
    # Valores agrupados para los niveles de madurez.
    todas_politicas: List[float] = []
    implementado_1_5: List[float] = []
    implementado_6_18: List[float] = []
    todas_automatizado: List[float] = []
    todas_reportado: List[float] = []
    respondidas = 0
    total = 0

    for control in datos["controles"]:
        numero = control["numero"]
        por_dimension: Dict[str, List[float]] = {dim: [] for dim in DIMENSIONES}
        por_ig: Dict[int, List[float]] = {g: [] for g in GRUPOS_IG}

        for salvaguarda in control["salvaguardas"]:
            total += 1
            respuesta = respuestas.get(salvaguarda["id"])
            if esta_respondida(salvaguarda, respuesta):
                respondidas += 1
            aplica = salvaguarda.get("aplica", {})
            for dim in DIMENSIONES:
                if not aplica.get(dim, False):
                    continue
                puntaje = indice(respuesta, dim) * 0.25
                por_dimension[dim].append(puntaje)
                if dim == "implementado":
                    for g in GRUPOS_IG:
                        if g in salvaguarda.get("ig", []):
                            por_ig[g].append(puntaje)

        politicas_c = prom(por_dimension["politica"])
        implementado_c = prom(por_dimension["implementado"])
        automatizado_c = prom(por_dimension["automatizado"])
        reportado_c = prom(por_dimension["reportado"])
        controles[str(numero)] = {
            "politicas": politicas_c,
            "implementado": implementado_c,
            "automatizado": automatizado_c,
            "reportado": reportado_c,
            "total": prom([politicas_c, implementado_c, automatizado_c, reportado_c]),
            "ig": {str(g): prom(por_ig[g]) for g in GRUPOS_IG},
        }

        todas_politicas.extend(por_dimension["politica"])
        if 1 <= numero <= 5:
            implementado_1_5.extend(por_dimension["implementado"])
        else:
            implementado_6_18.extend(por_dimension["implementado"])
        todas_automatizado.extend(por_dimension["automatizado"])
        todas_reportado.extend(por_dimension["reportado"])

    ig_global = {
        str(g): prom(c["ig"][str(g)] for c in controles.values()) for g in GRUPOS_IG
    }

    niveles = [
        prom(todas_politicas),
        prom(implementado_1_5),
        prom(implementado_6_18),
        prom(todas_automatizado),
        prom(todas_reportado),
    ]
    niveles_validos = [n for n in niveles if n is not None]
    madurez = sum(niveles_validos) if niveles_validos else None

    def implementado_de(numeros: Iterable[int]) -> Optional[float]:
        return prom(
            controles[str(n)]["implementado"] for n in numeros if str(n) in controles
        )

    attack = []
    for tactica, preventivos, detectivos in TACTICAS_ATTACK:
        preventiva = implementado_de(preventivos)
        detectiva = implementado_de(detectivos)
        attack.append(
            {
                "tactica": tactica,
                "preventiva": preventiva,
                "detectiva": detectiva,
                "nivel_preventiva": clasificar(preventiva),
                "nivel_detectiva": clasificar(detectiva),
            }
        )

    return {
        "controles": controles,
        "ig": ig_global,
        "niveles": niveles,
        "madurez": madurez,
        "attack": attack,
        "progreso": {"respondidas": respondidas, "total": total},
    }
