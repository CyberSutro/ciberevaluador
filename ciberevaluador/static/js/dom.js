/**
 * Utilidades de DOM seguras.
 *
 * Por la política CSP y por seguridad nunca se usa innerHTML: todo se crea
 * con nodos y textContent.
 */

const SVG_NS = "http://www.w3.org/2000/svg";

/**
 * Añade hijos a un nodo. Acepta nodos, cadenas, números, arrays y null.
 * @param {Node} padre
 * @param {Array} hijos
 */
function anadirHijos(padre, hijos) {
  for (const hijo of hijos) {
    if (hijo === null || hijo === undefined || hijo === false) continue;
    if (Array.isArray(hijo)) anadirHijos(padre, hijo);
    else if (hijo instanceof Node) padre.appendChild(hijo);
    else padre.appendChild(document.createTextNode(String(hijo)));
  }
}

/**
 * Aplica atributos y propiedades a un elemento.
 * - "class": clase(s) CSS.
 * - "dataset": objeto con data-*.
 * - "on": objeto {evento: manejador} (addEventListener).
 * - claves que empiezan por "." se asignan como propiedad (p. ej. ".value").
 * - true -> atributo vacío; false/null -> se omite.
 */
function aplicarAtributos(el, attrs) {
  if (!attrs) return;
  for (const [clave, valor] of Object.entries(attrs)) {
    if (valor === null || valor === undefined || valor === false) continue;
    if (clave === "on") {
      for (const [evento, fn] of Object.entries(valor)) el.addEventListener(evento, fn);
    } else if (clave === "dataset") {
      for (const [k, v] of Object.entries(valor)) el.dataset[k] = String(v);
    } else if (clave.startsWith(".")) {
      el[clave.slice(1)] = valor;
    } else if (/^on/i.test(clave)) {
      throw new Error("Use la clave 'on' para eventos: " + clave);
    } else {
      el.setAttribute(clave, valor === true ? "" : String(valor));
    }
  }
}

/**
 * Crea un elemento HTML.
 * @param {string} etiqueta
 * @param {object} [attrs]
 * @param {...any} hijos
 * @returns {HTMLElement}
 */
export function h(etiqueta, attrs, ...hijos) {
  const el = document.createElement(etiqueta);
  aplicarAtributos(el, attrs);
  anadirHijos(el, hijos);
  return el;
}

/**
 * Crea un elemento SVG.
 * @param {string} etiqueta
 * @param {object} [attrs]
 * @param {...any} hijos
 * @returns {SVGElement}
 */
export function s(etiqueta, attrs, ...hijos) {
  const el = document.createElementNS(SVG_NS, etiqueta);
  aplicarAtributos(el, attrs);
  anadirHijos(el, hijos);
  return el;
}

/** Vacía un nodo y le añade nuevos hijos. */
export function reemplazar(nodo, ...hijos) {
  nodo.replaceChildren();
  anadirHijos(nodo, hijos);
  return nodo;
}

/** Atajo de document.getElementById. */
export function $(id) {
  return document.getElementById(id);
}

/** Crea un icono SVG a partir de trazados (path d) de 24×24. */
export function icono(trazados, clase = "icono") {
  const svg = s("svg", {
    class: clase,
    viewBox: "0 0 24 24",
    width: "20",
    height: "20",
    fill: "none",
    stroke: "currentColor",
    "stroke-width": "2",
    "stroke-linecap": "round",
    "stroke-linejoin": "round",
    "aria-hidden": "true",
    focusable: "false",
  });
  for (const d of [].concat(trazados)) svg.appendChild(s("path", { d }));
  return svg;
}

/** Biblioteca de iconos (trazados propios, estilo de línea). */
export const ICONOS = {
  menu: ["M4 6h16", "M4 12h16", "M4 18h16"],
  mas: ["M12 5v14", "M5 12h14"],
  subir: ["M12 16V4", "M7 9l5-5 5 5", "M4 20h16"],
  bajar: ["M12 4v12", "M7 11l5 5 5-5", "M4 20h16"],
  copiar: ["M9 9h11v11H9z", "M5 15H4V4h11v1"],
  lapiz: ["M4 20h4L19 9l-4-4L4 16z", "M13 7l4 4"],
  papelera: ["M4 7h16", "M10 11v6", "M14 11v6", "M6 7l1 13h10l1-13", "M9 7V4h6v3"],
  luna: ["M20 14.5A8 8 0 0 1 9.5 4 8 8 0 1 0 20 14.5z"],
  sol: ["M12 4V2", "M12 22v-2", "M4 12H2", "M22 12h-2", "M5.6 5.6 4.2 4.2", "M19.8 19.8l-1.4-1.4", "M5.6 18.4l-1.4 1.4", "M19.8 4.2l-1.4 1.4", "M12 16a4 4 0 1 0 0-8 4 4 0 0 0 0 8z"],
  auto: ["M12 3a9 9 0 1 0 0 18z", "M12 3a9 9 0 0 1 0 18"],
  panel: ["M4 4h7v9H4z", "M13 4h7v5h-7z", "M13 11h7v9h-7z", "M4 15h7v5H4z"],
  lista: ["M9 6h11", "M9 12h11", "M9 18h11", "M4 6h1", "M4 12h1", "M4 18h1"],
  imprimir: ["M7 9V3h10v6", "M7 17H4v-7h16v7h-3", "M7 14h10v7H7z"],
  info: ["M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20z", "M12 11v6", "M12 7h.01"],
  ayuda: ["M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20z", "M9.1 9a3 3 0 0 1 5.8 1c0 2-3 2.5-3 4.5", "M12 17.5h.01"],
  libro: ["M4 5a2 2 0 0 1 2-2h13v16H6a2 2 0 0 0-2 2z", "M4 21V5", "M8 7h7", "M8 11h7"],
  volver: ["M15 18l-6-6 6-6"],
  siguiente: ["M9 18l6-6-6-6"],
  buscar: ["M11 18a7 7 0 1 0 0-14 7 7 0 0 0 0 14z", "M20 20l-4-4"],
  teclado: ["M3 6h18v12H3z", "M7 10h.01", "M11 10h.01", "M15 10h.01", "M7 14h10"],
  escudo: ["M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z", "M9 12l2 2 4-4"],
  ok: ["M5 12l5 5 9-10"],
  alerta: ["M12 3l10 18H2z", "M12 10v5", "M12 18h.01"],
  cerrar: ["M6 6l12 12", "M18 6L6 18"],
  json: ["M8 4H6a2 2 0 0 0-2 2v4l-2 2 2 2v4a2 2 0 0 0 2 2h2", "M16 4h2a2 2 0 0 1 2 2v4l2 2-2 2v4a2 2 0 0 1-2 2h-2"],
  pdf: ["M6 3h9l4 4v14H6z", "M14 3v5h5", "M9 13h6", "M9 17h6"],
  tabla: ["M4 4h16v16H4z", "M4 10h16", "M4 15h16", "M10 4v16"],
  abajo: ["M6 9l6 6 6-6"],
  flecha: ["M5 12h14", "M13 6l6 6-6 6"],
  grafico: ["M4 20V10", "M10 20V4", "M16 20v-7", "M22 20H2"],
  brujula: ["M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20z", "M15.5 8.5l-2 5-5 2 2-5z"],
  objetivo: ["M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20z", "M12 17a5 5 0 1 0 0-10 5 5 0 0 0 0 10z", "M12 13a1 1 0 1 0 0-2 1 1 0 0 0 0 2z"],
  reloj: ["M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20z", "M12 7v5l3 2"],
  candado: ["M5 11h14v10H5z", "M8 11V7a4 4 0 0 1 8 0v4"],
  play: ["M7 4l13 8-13 8z"],
};

/** Crea un icono de la biblioteca. */
export function ico(nombre, clase) {
  return icono(ICONOS[nombre] || ICONOS.info, clase);
}

/** Formatea un valor 0–1 como porcentaje entero ("—" si es null). */
export function pct(v) {
  if (v === null || v === undefined || Number.isNaN(v)) return "—";
  return Math.round(v * 100) + " %";
}

/** Formatea un número con decimales en notación española. */
export function num(v, decimales = 2) {
  if (v === null || v === undefined || Number.isNaN(v)) return "—";
  return v.toLocaleString("es-ES", {
    minimumFractionDigits: decimales,
    maximumFractionDigits: decimales,
  });
}

/** Formatea una fecha ISO (o AAAA-MM-DD) en formato legible en español. */
export function fecha(iso, conHora = false) {
  if (!iso) return "—";
  const solofecha = /^\d{4}-\d{2}-\d{2}$/.test(iso);
  const d = solofecha ? new Date(iso + "T00:00:00") : new Date(iso);
  if (Number.isNaN(d.getTime())) return String(iso);
  const opciones = { year: "numeric", month: "short", day: "numeric" };
  if (conHora && !solofecha) {
    opciones.hour = "2-digit";
    opciones.minute = "2-digit";
  }
  return d.toLocaleString("es-ES", opciones);
}

/** Fecha de hoy en formato AAAA-MM-DD (hora local). */
export function hoyISO() {
  const d = new Date();
  const p = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`;
}
