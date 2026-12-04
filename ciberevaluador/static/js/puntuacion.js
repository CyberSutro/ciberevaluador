/**
 * Motor de puntuación de CiberEvaluador (módulo ES puro, sin DOM).
 *
 * Reproduce exactamente la metodología de la hoja «AuditScripts CIS Controls
 * Initial Assessment Tool v8.0a» descrita en la sección 4 de
 * docs/ESPECIFICACION.md. Debe dar resultados idénticos a
 * ciberevaluador/puntuacion.py.
 *
 * Uso desde Node:
 *   const { calcular } = await import("file:///.../static/js/puntuacion.js");
 */

/** Dimensiones evaluadas en cada salvaguarda, en orden canónico. */
export const DIMENSIONES = ["politica", "implementado", "automatizado", "reportado"];

/** Grupos de implementación (Implementation Groups). */
export const GRUPOS_IG = [1, 2, 3];

/**
 * Mapeo de tácticas MITRE ATT&CK a controles preventivos y detectivos
 * (metodología AuditScripts, CC BY-SA 4.0).
 */
export const TACTICAS_ATTACK = [
  { tactica: "Acceso inicial", preventiva: [2, 7, 4, 5, 9], detectiva: [1, 8] },
  { tactica: "Ejecución", preventiva: [2, 7, 4, 5], detectiva: [1, 8] },
  { tactica: "Persistencia", preventiva: [2, 7, 4, 5], detectiva: [1, 8] },
  { tactica: "Escalada de privilegios", preventiva: [2, 7, 4, 5], detectiva: [1, 8] },
  { tactica: "Evasión de defensas", preventiva: [2, 7, 4, 5], detectiva: [1, 8] },
  { tactica: "Acceso a credenciales", preventiva: [2, 7, 4, 5, 6], detectiva: [1, 8] },
  { tactica: "Descubrimiento", preventiva: [2, 7, 4, 5, 13, 14, 6], detectiva: [1, 8] },
  { tactica: "Movimiento lateral", preventiva: [2, 7, 4, 5, 12, 13, 6], detectiva: [1, 8] },
  { tactica: "Recolección", preventiva: [2, 7, 4, 5, 12, 13, 6], detectiva: [1, 8] },
  { tactica: "Comando y control", preventiva: [12, 13], detectiva: [1, 8, 13] },
  { tactica: "Exfiltración", preventiva: [12, 13], detectiva: [1, 8, 13] },
];

/**
 * Suma con compensación de Neumaier, idéntica a sum() de CPython >= 3.12
 * para números de coma flotante. Así ambas implementaciones coinciden
 * bit a bit (con Python < 3.12 las diferencias son del orden de 1e-16).
 * @param {number[]} valores
 * @returns {number}
 */
export function sumar(valores) {
  let suma = 0;
  let compensacion = 0;
  for (const x of valores) {
    const t = suma + x;
    if (Math.abs(suma) >= Math.abs(x)) compensacion += suma - t + x;
    else compensacion += x - t + suma;
    suma = t;
  }
  if (compensacion !== 0 && Number.isFinite(compensacion)) suma += compensacion;
  return suma;
}

/**
 * Media aritmética; devuelve null si la lista está vacía.
 * @param {number[]} valores
 * @returns {number|null}
 */
export function promedio(valores) {
  if (!valores.length) return null;
  return sumar(valores) / valores.length;
}

/** Promedio ignorando los valores null. */
function promedioNoNulos(valores) {
  return promedio(valores.filter((v) => v !== null));
}

/**
 * Clasifica un valor de cobertura 0–1 como "Baja", "Moderada" o "Alta".
 * @param {number|null} v
 * @returns {string|null}
 */
export function clasificar(v) {
  if (v === null || v === undefined) return null;
  if (v <= 0.25) return "Baja";
  if (v <= 0.75) return "Moderada";
  return "Alta";
}

/**
 * Devuelve el índice de respuesta (entero 0–4); cualquier valor ausente o
 * no válido cuenta como 0 (mismo criterio que puntuacion.py).
 * @param {unknown} valor
 * @returns {number}
 */
export function indiceValido(valor) {
  if (typeof valor !== "number" || !Number.isInteger(valor)) return 0;
  if (valor < 0 || valor > 4) return 0;
  return valor;
}

/**
 * Indica si el usuario ha respondido una salvaguarda: cambió al menos una
 * dimensión aplicable (valor distinto de 0) o la marcó como "revisada".
 * @param {object} salvaguarda
 * @param {object|undefined} respuesta
 * @returns {boolean}
 */
export function estaRespondida(salvaguarda, respuesta) {
  if (!respuesta || typeof respuesta !== "object") return false;
  if (respuesta.revisada === true) return true;
  return DIMENSIONES.some(
    (dim) => salvaguarda.aplica[dim] && indiceValido(respuesta[dim]) !== 0
  );
}

/**
 * Puntaje (0–1) de una dimensión de una salvaguarda, o null si no aplica.
 * @param {object} salvaguarda
 * @param {object|undefined} respuesta
 * @param {string} dim
 * @returns {number|null}
 */
export function puntaje(salvaguarda, respuesta, dim) {
  if (!salvaguarda.aplica[dim]) return null;
  const idx = respuesta && typeof respuesta === "object" ? indiceValido(respuesta[dim]) : 0;
  return idx * 0.25;
}

/**
 * Calcula todas las métricas de una evaluación.
 * @param {object} datos Contenido de controles_v8.json.
 * @param {object} respuestas Mapa id de salvaguarda -> respuesta.
 * @returns {object} Resultado con la forma de la sección 4 de la especificación.
 */
export function calcular(datos, respuestas) {
  const resp = respuestas && typeof respuestas === "object" ? respuestas : {};
  const controles = {};
  const implementadoPorControl = {};

  // Acumuladores globales para los niveles de madurez (promedios agrupados).
  const politicasTodas = [];
  const implementado1a5 = [];
  const implementado6a18 = [];
  const automatizadoTodas = [];
  const reportadoTodas = [];
  let respondidas = 0;
  let total = 0;

  for (const control of datos.controles) {
    const valores = { politica: [], implementado: [], automatizado: [], reportado: [] };
    const porIg = { 1: [], 2: [], 3: [] };

    for (const s of control.salvaguardas) {
      const r = resp[s.id];
      total += 1;
      if (estaRespondida(s, r)) respondidas += 1;

      for (const dim of DIMENSIONES) {
        const p = puntaje(s, r, dim);
        if (p !== null) valores[dim].push(p);
      }
      const impl = puntaje(s, r, "implementado");
      if (impl !== null) {
        for (const g of GRUPOS_IG) {
          if (s.ig.includes(g)) porIg[g].push(impl);
        }
        if (control.numero <= 5) implementado1a5.push(impl);
        else implementado6a18.push(impl);
      }
      const pol = puntaje(s, r, "politica");
      if (pol !== null) politicasTodas.push(pol);
      const aut = puntaje(s, r, "automatizado");
      if (aut !== null) automatizadoTodas.push(aut);
      const rep = puntaje(s, r, "reportado");
      if (rep !== null) reportadoTodas.push(rep);
    }

    const politicas = promedio(valores.politica);
    const implementado = promedio(valores.implementado);
    const automatizado = promedio(valores.automatizado);
    const reportado = promedio(valores.reportado);
    controles[String(control.numero)] = {
      politicas,
      implementado,
      automatizado,
      reportado,
      total: promedioNoNulos([politicas, implementado, automatizado, reportado]),
      ig: {
        1: promedio(porIg[1]),
        2: promedio(porIg[2]),
        3: promedio(porIg[3]),
      },
    };
    implementadoPorControl[control.numero] = implementado;
  }

  const ig = {};
  for (const g of GRUPOS_IG) {
    ig[String(g)] = promedioNoNulos(Object.values(controles).map((c) => c.ig[g]));
  }

  const niveles = [
    promedio(politicasTodas),
    promedio(implementado1a5),
    promedio(implementado6a18),
    promedio(automatizadoTodas),
    promedio(reportadoTodas),
  ];
  const nivelesValidos = niveles.filter((n) => n !== null);
  const madurez = nivelesValidos.length ? sumar(nivelesValidos) : null;

  const cobertura = (lista) =>
    promedioNoNulos(
      lista.map((n) => (n in implementadoPorControl ? implementadoPorControl[n] : null))
    );
  const attack = TACTICAS_ATTACK.map((t) => {
    const preventiva = cobertura(t.preventiva);
    const detectiva = cobertura(t.detectiva);
    return {
      tactica: t.tactica,
      preventiva,
      detectiva,
      nivel_preventiva: clasificar(preventiva),
      nivel_detectiva: clasificar(detectiva),
    };
  });

  return {
    controles,
    ig,
    niveles,
    madurez,
    attack,
    progreso: { respondidas, total },
  };
}

/**
 * Promedio agrupado de cada dimensión sobre todas las salvaguardas
 * (solo dimensiones aplicables). Auxiliar para el panel; no forma parte
 * del resultado de calcular().
 * @param {object} datos
 * @param {object} respuestas
 * @returns {{politica:number|null, implementado:number|null, automatizado:number|null, reportado:number|null}}
 */
export function promediosDimensiones(datos, respuestas) {
  const resp = respuestas && typeof respuestas === "object" ? respuestas : {};
  const valores = { politica: [], implementado: [], automatizado: [], reportado: [] };
  for (const control of datos.controles) {
    for (const s of control.salvaguardas) {
      for (const dim of DIMENSIONES) {
        const p = puntaje(s, resp[s.id], dim);
        if (p !== null) valores[dim].push(p);
      }
    }
  }
  const salida = {};
  for (const dim of DIMENSIONES) salida[dim] = promedio(valores[dim]);
  return salida;
}
