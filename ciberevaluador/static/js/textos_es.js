/**
 * Textos y traducciones al español de la interfaz.
 *
 * Los títulos de control y el texto de las salvaguardas de CIS NO se traducen
 * (licencia CC BY-NC-ND 4.0): se muestran tal cual en inglés.
 * Las escalas, sensores y niveles provienen de la metodología de AuditScripts
 * (CC BY-SA 4.0), que sí permite traducción y adaptación.
 */

/** Nombres de las dimensiones evaluadas. */
export const NOMBRES_DIMENSION = {
  politica: "Política definida",
  implementado: "Control implementado",
  automatizado: "Automatizado o forzado técnicamente",
  reportado: "Reportado al negocio",
};

/** Nombres cortos de las dimensiones (gráficos y tablas). */
export const NOMBRES_DIMENSION_CORTOS = {
  politica: "Política",
  implementado: "Implementado",
  automatizado: "Automatizado",
  reportado: "Reportado",
};

/** Escalas de respuesta (índice 0–4) por dimensión. */
export const ESCALAS = {
  politica: [
    "Sin política",
    "Política informal",
    "Política escrita parcial",
    "Política escrita",
    "Política escrita y aprobada",
  ],
  implementado: [
    "No implementado",
    "Partes de la política implementadas",
    "Implementado en algunos sistemas",
    "Implementado en la mayoría de los sistemas",
    "Implementado en todos los sistemas",
  ],
  automatizado: [
    "No automatizado",
    "Partes de la política automatizadas",
    "Automatizado en algunos sistemas",
    "Automatizado en la mayoría de los sistemas",
    "Automatizado en todos los sistemas",
  ],
  reportado: [
    "No reportado",
    "Partes de la política reportadas",
    "Reportado en algunos sistemas",
    "Reportado en la mayoría de los sistemas",
    "Reportado en todos los sistemas",
  ],
};

/** Funciones del NIST Cybersecurity Framework. */
export const FUNCIONES_NIST = {
  Identify: "Identificar",
  Protect: "Proteger",
  Detect: "Detectar",
  Respond: "Responder",
  Recover: "Recuperar",
};

/** Orden de presentación de las funciones NIST. */
export const ORDEN_NIST = ["Identify", "Protect", "Detect", "Respond", "Recover"];

/** Traducción de la columna "Sensor o línea base" (todos los valores del JSON). */
export const SENSORES = {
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
};

/** Niveles de madurez (en orden; cada uno aporta hasta 1 punto). */
export const NIVELES_MADUREZ = [
  "Políticas completas",
  "Controles 1–5 implementados",
  "Todos los controles implementados",
  "Todos los controles automatizados",
  "Todos los controles reportados",
];

/** Descripción breve de cada grupo de implementación. */
export const DESCRIPCION_IG = {
  1: "Higiene cibernética básica",
  2: "Organizaciones con recursos moderados",
  3: "Organizaciones con alta exposición",
};

/** Traduce un sensor; si no está en el mapa, devuelve el original. */
export function traducirSensor(sensor) {
  return SENSORES[sensor] || sensor || "—";
}

/** Traduce una función NIST; si no está en el mapa, devuelve el original. */
export function traducirNist(funcion) {
  return FUNCIONES_NIST[funcion] || funcion || "—";
}

/** Leyenda obligatoria de no afiliación. */
export const LEYENDA_NO_AFILIACION =
  "Herramienta independiente. No está afiliada ni respaldada por el Center for Internet Security® ni por AuditScripts.";

/** Herramienta original en la que se basa la metodología (hoja «ReadMe»). */
export const HERRAMIENTA_ORIGINAL = "CIS Controls Initial Assessment Tool (v8.0a) — AuditScripts";

/**
 * Propósito y uso: traducción de las instrucciones de la hoja «ReadMe» del original
 * (AuditScripts, CC BY-SA 4.0). Mantener sincronizado con exportar.INSTRUCCIONES_PROPOSITO.
 */
export const INSTRUCCIONES_PROPOSITO = [
  "El propósito de esta herramienta es ofrecer a las organizaciones una forma sencilla de realizar una evaluación inicial de su nivel de madurez en aseguramiento de la información, con base en los controles definidos por los CIS Controls.",
  "Para usarla, la persona evaluadora solo tiene que responder a las preguntas de los selectores de cada salvaguarda en las páginas de los controles 1 a 18 (en la hoja original, «CSC #1» – «CSC #18»). Al elegir una opción en cada selector, la herramienta calcula automáticamente las puntuaciones y el nivel de madurez a partir de las respuestas.",
  "Con esas respuestas, el panel (Dashboard) se rellena automáticamente con las puntuaciones de madurez globales de la organización. Estas puntuaciones sirven para medir el progreso de la organización y qué porcentaje de los CIS Controls cumple actualmente.",
  "Lo ideal, a largo plazo, es que las organizaciones desplieguen herramientas que automaticen la recopilación de esta información; mientras tanto, esta herramienta ayuda a iniciar el proceso de evaluar manualmente el nivel de madurez de la organización.",
  "La hoja original de AuditScripts indica que las preguntas y sugerencias sobre ella pueden dirigirse a info@auditscripts.com. CiberEvaluador es una herramienta independiente: no envíes allí dudas sobre esta aplicación.",
];

/**
 * Definición de los 9 campos (hoja «ReadMe» del original), por clave.
 * Mantener sincronizado con exportar.DEFINICIONES_CAMPOS.
 */
export const DEFINICIONES_CAMPOS = {
  id: {
    campo: "ID (salvaguarda)",
    original: "ID",
    definicion: "Número de identificación de la salvaguarda (sub-control) de CIS, tal como figura en la documentación de los CIS Controls.",
  },
  texto: {
    campo: "Detalle del control CIS",
    original: "CIS Control Detail",
    definicion: "Texto de la salvaguarda tal como lo define la documentación de los CIS Controls. Se muestra en inglés, sin modificar (licencia CC BY-NC-ND 4.0), junto con un resumen orientativo en español redactado por CiberEvaluador (no es una traducción oficial).",
  },
  nist: {
    campo: "Función NIST CSF",
    original: "NIST CSF",
    definicion: "Función del NIST Cybersecurity Framework a la que corresponde la salvaguarda (Identificar, Proteger, Detectar, Responder o Recuperar). NIST define estas funciones en el CSF y actúan como características del control.",
  },
  ig: {
    campo: "Grupos de implementación",
    original: "Implementation Groups",
    definicion: "Grupos de implementación (IG1, IG2, IG3) a los que pertenece la salvaguarda. Una salvaguarda suele aplicarse en varios grupos a la vez.",
  },
  sensor: {
    campo: "Sensor o línea base",
    original: "Sensor or Baseline",
    definicion: "Tipo de sistema técnico o de línea base que se considera necesario para implementar la salvaguarda.",
  },
  politica: {
    campo: "Política definida",
    original: "Policy Approved / Defined",
    definicion: "Determina si la organización tiene actualmente una política definida que indique que debe implementar la salvaguarda.",
  },
  implementado: {
    campo: "Control implementado",
    original: "Control Implemented",
    definicion: "Determina si la organización ha implementado actualmente la salvaguarda y en qué grado.",
  },
  automatizado: {
    campo: "Automatizado o forzado técnicamente",
    original: "Control Automated",
    definicion: "Determina si la organización ha automatizado (o forzado técnicamente) la implementación de la salvaguarda y en qué grado.",
  },
  reportado: {
    campo: "Reportado al negocio",
    original: "Control Reported to Business",
    definicion: "Determina si la organización informa sobre la salvaguarda a los representantes del negocio y en qué grado.",
  },
};

/** Orden de presentación de los 9 campos. */
export const ORDEN_CAMPOS = ["id", "texto", "nist", "ig", "sensor", "politica", "implementado", "automatizado", "reportado"];

/** Nombres de los niveles («Level One» … «Level Five» en el original). */
export const NOMBRES_NIVELES = ["Nivel uno", "Nivel dos", "Nivel tres", "Nivel cuatro", "Nivel cinco"];

/** Nota del original junto a la calificación («*Rating is on a 0-5 scale.»). */
export const NOTA_MADUREZ = "La calificación va de 0 a 5.";

/** Colores por índice de respuesta (formato condicional del original): 0 rojo … 4 verde. */
export const COLORES_RESPUESTA = ["#E74C3C", "#E67E22", "#F39C12", "#F1C40F", "#27AE60"];
export const NOMBRES_COLORES = ["rojo", "naranja", "ámbar", "amarillo", "verde"];
