/**
 * Gráficos SVG propios (sin librerías) para el panel de CiberEvaluador.
 *
 * Todos los gráficos:
 *  - son accesibles (role="img", <title>, <desc> y aria-labelledby),
 *  - muestran los valores como texto visible (el color nunca es el único canal),
 *  - se colorean mediante clases CSS (ver css/estilos.css), compatibles con
 *    el modo oscuro y con la impresión.
 */

import { s, pct, num } from "./dom.js";

let contador = 0;
/** Genera un id único para title/desc. */
function nuevoId(prefijo) {
  contador += 1;
  return `${prefijo}-${contador}`;
}

/** Crea el elemento <svg> raíz con título y descripción accesibles. */
function raiz(ancho, alto, titulo, descripcion, clase) {
  const idT = nuevoId("graf-t");
  const idD = nuevoId("graf-d");
  return s(
    "svg",
    {
      class: "grafico " + (clase || ""),
      viewBox: `0 0 ${ancho} ${alto}`,
      role: "img",
      "aria-labelledby": `${idT} ${idD}`,
      preserveAspectRatio: "xMidYMid meet",
    },
    s("title", { id: idT }, titulo),
    s("desc", { id: idD }, descripcion)
  );
}

/** Coordenadas polares (ángulo en radianes, 0 = derecha, sentido antihorario visual). */
function polar(cx, cy, r, angulo) {
  return [cx + r * Math.cos(angulo), cy - r * Math.sin(angulo)];
}

/** Trazado de un arco de semicírculo desde la fracción f0 a f1 (0 = izquierda, 1 = derecha). */
function arco(cx, cy, r, f0, f1) {
  const a0 = Math.PI * (1 - f0);
  const a1 = Math.PI * (1 - f1);
  const [x0, y0] = polar(cx, cy, r, a0);
  const [x1, y1] = polar(cx, cy, r, a1);
  const grande = f1 - f0 > 1 ? 1 : 0;
  return `M ${x0.toFixed(2)} ${y0.toFixed(2)} A ${r} ${r} 0 ${grande} 1 ${x1.toFixed(2)} ${y1.toFixed(2)}`;
}

/** Limita un valor al intervalo [min, max]; null -> min. */
function limitar(v, min, max) {
  if (v === null || v === undefined || Number.isNaN(v)) return min;
  return Math.min(max, Math.max(min, v));
}

/**
 * Medidor semicircular de madurez (escala 0–5).
 * @param {number} valor
 * @returns {SVGElement}
 */
export function medidorMadurez(valor) {
  const v = limitar(valor, 0, 5);
  const ancho = 260;
  const alto = 160;
  const cx = 130;
  const cy = 130;
  const r = 100;
  const svg = raiz(
    ancho,
    alto,
    "Medidor de madurez",
    `Madurez global ${num(v)} sobre 5.`,
    "grafico-medidor"
  );
  svg.appendChild(s("path", { class: "medidor-pista", d: arco(cx, cy, r, 0, 1) }));
  if (v > 0) {
    svg.appendChild(
      s("path", {
        class: "medidor-valor",
        d: arco(cx, cy, r, 0, Math.max(v / 5, 0.004)),
        pathLength: "100",
        "stroke-dasharray": "100 100",
      })
    );
  }
  // Marcas 0..5.
  for (let i = 0; i <= 5; i++) {
    const a = Math.PI * (1 - i / 5);
    const [x0, y0] = polar(cx, cy, r - 14, a);
    const [x1, y1] = polar(cx, cy, r - 19, a);
    const [xt, yt] = polar(cx, cy, r - 30, a);
    svg.appendChild(
      s("line", { class: "medidor-marca", x1: x0.toFixed(1), y1: y0.toFixed(1), x2: x1.toFixed(1), y2: y1.toFixed(1) })
    );
    svg.appendChild(
      s(
        "text",
        { class: "medidor-etiqueta", x: xt.toFixed(1), y: (i === 0 || i === 5 ? yt - 4 : yt + 4).toFixed(1), "text-anchor": "middle", "aria-hidden": "true" },
        String(i)
      )
    );
  }
  svg.appendChild(
    s("text", { class: "medidor-numero", x: cx, y: cy - 8, "text-anchor": "middle" }, num(v))
  );
  svg.appendChild(
    s("text", { class: "medidor-sub", x: cx, y: cy + 14, "text-anchor": "middle" }, "de 5")
  );
  return svg;
}

/**
 * Anillo de progreso (0–1) con el porcentaje en el centro.
 * @param {number|null} valor
 * @param {string} titulo Texto accesible.
 * @returns {SVGElement}
 */
export function anillo(valor, titulo) {
  const v = limitar(valor, 0, 1);
  const r = 26;
  const circ = 2 * Math.PI * r;
  const svg = raiz(64, 64, titulo, `${titulo}: ${pct(valor)}.`, "grafico-anillo");
  svg.appendChild(s("circle", { class: "anillo-pista", cx: 32, cy: 32, r }));
  if (v > 0) {
    svg.appendChild(
      s("circle", {
        class: "anillo-valor",
        cx: 32,
        cy: 32,
        r,
        "stroke-dasharray": `${(circ * v).toFixed(2)} ${circ.toFixed(2)}`,
        transform: "rotate(-90 32 32)",
      })
    );
  }
  svg.appendChild(
    s("text", { class: "anillo-texto", x: 32, y: 36.5, "text-anchor": "middle" }, valor === null ? "—" : String(Math.round(v * 100)))
  );
  return svg;
}

/**
 * Anillo «Implementación total del control»: riesgo cubierto frente a riesgo
 * aceptado (equivalente al gráfico de anillo de cada hoja «CSC #n» del original).
 * @param {number|null} cubierto Riesgo cubierto (0–1).
 * @param {string} titulo Texto accesible.
 * @returns {SVGElement}
 */
export function anilloRiesgo(cubierto, titulo) {
  const v = limitar(cubierto, 0, 1);
  const r = 40;
  const circ = 2 * Math.PI * r;
  const aceptado = cubierto === null || cubierto === undefined ? null : 1 - v;
  const svg = raiz(
    112,
    112,
    titulo,
    `Riesgo cubierto ${pct(cubierto)}; riesgo aceptado ${pct(aceptado)}.`,
    "grafico-anillo-riesgo"
  );
  svg.appendChild(s("circle", { class: cubierto === null ? "anillo-pista" : "anillo-aceptado", cx: 56, cy: 56, r }));
  if (v > 0) {
    svg.appendChild(
      s("circle", {
        class: "anillo-cubierto",
        cx: 56,
        cy: 56,
        r,
        "stroke-dasharray": `${(circ * v).toFixed(2)} ${circ.toFixed(2)}`,
        transform: "rotate(-90 56 56)",
      })
    );
  }
  svg.appendChild(
    s("text", { class: "anillo-riesgo-texto", x: 56, y: 60, "text-anchor": "middle" }, pct(cubierto))
  );
  svg.appendChild(s("text", { class: "anillo-riesgo-sub", x: 56, y: 75, "text-anchor": "middle" }, "cubierto"));
  return svg;
}

/**
 * Gráfico de columnas: un valor (0–1) por cada uno de los 18 controles.
 * Cada columna es un enlace a la vista del control.
 * @param {{numero:number, titulo:string, valor:number|null, enlace?:string}[]} filas
 * @param {{titulo?:string, serie?:string, clase?:string}} [opciones]
 *   titulo: título accesible; serie: nombre de la magnitud; clase: clase CSS extra.
 * @returns {SVGElement}
 */
export function barrasControles(filas, opciones = {}) {
  const tituloGrafico = opciones.titulo || "Riesgo cubierto por control";
  const serie = opciones.serie || "riesgo cubierto";
  const ancho = 720;
  const alto = 260;
  const m = { arriba: 22, derecha: 8, abajo: 30, izquierda: 40 };
  const anchoUtil = ancho - m.izquierda - m.derecha;
  const altoUtil = alto - m.arriba - m.abajo;
  const paso = anchoUtil / Math.max(filas.length, 1);
  const anchoBarra = Math.min(26, paso - 8);
  const resumen = filas.map((f) => `Control ${f.numero}: ${pct(f.valor)}`).join("; ");
  const svg = raiz(
    ancho,
    alto,
    tituloGrafico,
    `Porcentaje de ${serie} en cada uno de los ${filas.length} controles. ${resumen}.`,
    "grafico-barras " + (opciones.clase || "")
  );

  // Rejilla y eje Y (0, 25, 50, 75, 100 %).
  for (const t of [0, 0.25, 0.5, 0.75, 1]) {
    const y = m.arriba + altoUtil * (1 - t);
    svg.appendChild(
      s("line", { class: t === 0 ? "eje-base" : "rejilla", x1: m.izquierda, x2: ancho - m.derecha, y1: y, y2: y })
    );
    svg.appendChild(
      s("text", { class: "eje-texto", x: m.izquierda - 8, y: y + 4, "text-anchor": "end", "aria-hidden": "true" }, `${t * 100}%`)
    );
  }

  filas.forEach((f, i) => {
    const v = limitar(f.valor, 0, 1);
    const x = m.izquierda + paso * i + (paso - anchoBarra) / 2;
    const altoBarra = altoUtil * v;
    const yBase = m.arriba + altoUtil;
    const grupo = f.enlace
      ? s("a", { href: f.enlace, class: "barra-enlace", "aria-label": `Control ${f.numero}, ${f.titulo}: ${serie} ${pct(f.valor)}` })
      : s("g", {});
    grupo.appendChild(s("title", {}, `${f.numero}. ${f.titulo} — ${serie}: ${pct(f.valor)}`));
    // Zona de impacto más grande que la barra.
    grupo.appendChild(
      s("rect", { class: "barra-zona", x: m.izquierda + paso * i, y: m.arriba, width: paso, height: altoUtil + m.abajo })
    );
    if (altoBarra > 0) {
      // Barra con extremo superior redondeado anclada a la base.
      const rr = Math.min(4, altoBarra, anchoBarra / 2);
      const y = yBase - altoBarra;
      const d =
        `M ${x} ${yBase} V ${y + rr} Q ${x} ${y} ${x + rr} ${y} ` +
        `H ${x + anchoBarra - rr} Q ${x + anchoBarra} ${y} ${x + anchoBarra} ${y + rr} V ${yBase} Z`;
      grupo.appendChild(s("path", { class: "barra", d }));
    }
    grupo.appendChild(
      s(
        "text",
        { class: "barra-valor", x: x + anchoBarra / 2, y: yBase - altoBarra - 6, "text-anchor": "middle", "aria-hidden": "true" },
        f.valor === null ? "—" : String(Math.round(v * 100))
      )
    );
    grupo.appendChild(
      s("text", { class: "eje-texto eje-x", x: x + anchoBarra / 2, y: yBase + 18, "text-anchor": "middle", "aria-hidden": "true" }, String(f.numero))
    );
    svg.appendChild(grupo);
  });
  return svg;
}

/**
 * Barras horizontales (0–1): las 4 dimensiones o los 3 grupos de implementación.
 * @param {{etiqueta:string, valor:number|null}[]} filas
 * @param {string} [titulo]
 * @param {string} [clase] Clase CSS extra.
 * @returns {SVGElement}
 */
export function barrasDimensiones(filas, titulo = "Madurez por dimensión", clase = "") {
  const ancho = 420;
  const altoFila = 40;
  const m = { arriba: 8, derecha: 56, abajo: 8, izquierda: 112 };
  const alto = m.arriba + m.abajo + altoFila * filas.length;
  const anchoUtil = ancho - m.izquierda - m.derecha;
  const resumen = filas.map((f) => `${f.etiqueta}: ${pct(f.valor)}`).join("; ");
  const svg = raiz(ancho, alto, titulo, `${resumen}.`, "grafico-dimensiones " + clase);
  filas.forEach((f, i) => {
    const v = limitar(f.valor, 0, 1);
    const y = m.arriba + altoFila * i;
    const yc = y + altoFila / 2;
    const g = s("g", {});
    g.appendChild(s("title", {}, `${f.etiqueta}: ${pct(f.valor)}`));
    g.appendChild(
      s("text", { class: "eje-texto dim-etiqueta", x: m.izquierda - 10, y: yc + 4, "text-anchor": "end" }, f.etiqueta)
    );
    g.appendChild(s("rect", { class: "dim-pista", x: m.izquierda, y: yc - 7, width: anchoUtil, height: 14, rx: 4 }));
    if (v > 0) {
      g.appendChild(
        s("rect", { class: "dim-barra", x: m.izquierda, y: yc - 7, width: Math.max(anchoUtil * v, 8), height: 14, rx: 4 })
      );
    }
    g.appendChild(
      s("text", { class: "barra-valor dim-valor", x: ancho - m.derecha + 10, y: yc + 4, "text-anchor": "start" }, pct(f.valor))
    );
    svg.appendChild(g);
  });
  return svg;
}

/**
 * Barras horizontales de los 5 niveles de madurez (cada uno 0–1).
 * @param {{etiqueta:string, valor:number|null}[]} filas
 * @returns {SVGElement}
 */
export function barrasNiveles(filas) {
  const ancho = 520;
  const altoFila = 34;
  const m = { arriba: 6, derecha: 56, abajo: 6, izquierda: 236 };
  const alto = m.arriba + m.abajo + altoFila * filas.length;
  const anchoUtil = ancho - m.izquierda - m.derecha;
  const resumen = filas.map((f, i) => `Nivel ${i + 1}, ${f.etiqueta}: ${num(f.valor)}`).join("; ");
  const svg = raiz(ancho, alto, "Niveles de madurez", `${resumen}.`, "grafico-niveles");
  filas.forEach((f, i) => {
    const v = limitar(f.valor, 0, 1);
    const yc = m.arriba + altoFila * i + altoFila / 2;
    const g = s("g", {});
    g.appendChild(s("title", {}, `Nivel ${i + 1}. ${f.etiqueta}: ${num(f.valor)} de 1`));
    g.appendChild(
      s("text", { class: "eje-texto dim-etiqueta", x: m.izquierda - 10, y: yc + 4, "text-anchor": "end" }, `${i + 1}. ${f.etiqueta}`)
    );
    g.appendChild(s("rect", { class: "dim-pista", x: m.izquierda, y: yc - 6, width: anchoUtil, height: 12, rx: 4 }));
    if (v > 0) {
      g.appendChild(
        s("rect", { class: "nivel-barra", x: m.izquierda, y: yc - 6, width: Math.max(anchoUtil * v, 8), height: 12, rx: 4 })
      );
    }
    g.appendChild(
      s("text", { class: "barra-valor dim-valor", x: ancho - m.derecha + 10, y: yc + 4, "text-anchor": "start" }, num(f.valor))
    );
    svg.appendChild(g);
  });
  return svg;
}

/**
 * Ilustración decorativa para estados vacíos.
 * @returns {SVGElement}
 */
export function ilustracionVacio() {
  const svg = s("svg", { class: "ilustracion", viewBox: "0 0 160 120", "aria-hidden": "true", focusable: "false" });
  svg.appendChild(s("rect", { class: "ilu-fondo", x: 20, y: 18, width: 120, height: 86, rx: 12 }));
  svg.appendChild(s("rect", { class: "ilu-linea", x: 36, y: 36, width: 56, height: 8, rx: 4 }));
  svg.appendChild(s("rect", { class: "ilu-linea suave", x: 36, y: 52, width: 88, height: 6, rx: 3 }));
  svg.appendChild(s("rect", { class: "ilu-linea suave", x: 36, y: 64, width: 72, height: 6, rx: 3 }));
  svg.appendChild(
    s("path", { class: "ilu-escudo", d: "M118 62l18 7v13c0 11-8 18-18 20-10-2-18-9-18-20V69z" })
  );
  svg.appendChild(s("path", { class: "ilu-check", d: "M110 83l6 6 11-12" }));
  return svg;
}

/**
 * Ilustración grande para la pantalla inicial (sin evaluaciones): una hoja de
 * evaluación, un gráfico con la escala de colores de respuesta y un escudo.
 * Trazados propios; se colorea con clases CSS (modo claro y oscuro).
 * @returns {SVGElement}
 */
export function ilustracionInicio() {
  const svg = s("svg", { class: "ilustracion ilustracion-inicio", viewBox: "0 0 320 220", "aria-hidden": "true", focusable: "false" });
  svg.appendChild(s("circle", { class: "ilu-halo", cx: 160, cy: 112, r: 100 }));
  svg.appendChild(s("circle", { class: "ilu-punto", cx: 46, cy: 52, r: 6 }));
  svg.appendChild(s("circle", { class: "ilu-punto", cx: 282, cy: 70, r: 4 }));
  svg.appendChild(s("circle", { class: "ilu-punto", cx: 270, cy: 176, r: 7 }));
  // Hoja de evaluación.
  svg.appendChild(s("rect", { class: "ilu-hoja", x: 74, y: 34, width: 132, height: 160, rx: 14 }));
  svg.appendChild(s("rect", { class: "ilu-linea", x: 92, y: 54, width: 64, height: 9, rx: 4.5 }));
  const filas = [80, 108, 136, 164];
  const anchos = [4, 3, 2, 1];
  filas.forEach((y, i) => {
    svg.appendChild(s("rect", { class: "ilu-casilla", x: 92, y: y - 7, width: 14, height: 14, rx: 4, dataset: { valor: String(4 - i) } }));
    svg.appendChild(s("rect", { class: "ilu-linea suave", x: 114, y: y - 3, width: 22 + anchos[i] * 14, height: 6, rx: 3 }));
  });
  // Tarjeta con barras de colores (escala 0–4).
  svg.appendChild(s("rect", { class: "ilu-tarjeta", x: 176, y: 104, width: 110, height: 78, rx: 12 }));
  [0, 1, 2, 3, 4].forEach((i) => {
    const alto = 12 + i * 10;
    svg.appendChild(s("rect", { class: "ilu-barra", x: 190 + i * 18, y: 166 - alto, width: 11, height: alto, rx: 3, dataset: { valor: String(i) } }));
  });
  // Escudo con verificación.
  svg.appendChild(s("path", { class: "ilu-escudo", d: "M236 26l30 11v21c0 18-13 30-30 34-17-4-30-16-30-34V37z" }));
  svg.appendChild(s("path", { class: "ilu-check", d: "M223 59l9 9 17-18" }));
  return svg;
}
