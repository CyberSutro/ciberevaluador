/**
 * Cliente de la API HTTP local de CiberEvaluador (sección 6 de la especificación).
 */

/** Error de la API con mensaje en español y código HTTP. */
export class ErrorApi extends Error {
  constructor(mensaje, estado) {
    super(mensaje);
    this.name = "ErrorApi";
    this.estado = estado;
  }
}

/**
 * Realiza una petición JSON a la API.
 * @param {string} metodo
 * @param {string} ruta
 * @param {object} [cuerpo]
 * @param {object} [opciones] Opciones extra de fetch (p. ej. keepalive).
 */
async function peticion(metodo, ruta, cuerpo, opciones = {}) {
  const init = {
    method: metodo,
    headers: { Accept: "application/json" },
    credentials: "same-origin",
    cache: "no-store",
    ...opciones,
  };
  if (cuerpo !== undefined) {
    init.headers["Content-Type"] = "application/json";
    init.body = JSON.stringify(cuerpo);
  }
  let respuesta;
  try {
    respuesta = await fetch(ruta, init);
  } catch {
    throw new ErrorApi(
      "No se pudo conectar con el servidor local. ¿Sigue en ejecución «ciberevaluador»?",
      0
    );
  }
  if (respuesta.status === 204) return null;
  let datos = null;
  const tipo = respuesta.headers.get("Content-Type") || "";
  if (tipo.includes("application/json")) {
    try {
      datos = await respuesta.json();
    } catch {
      datos = null;
    }
  }
  if (!respuesta.ok) {
    const mensaje =
      (datos && typeof datos.error === "string" && datos.error) ||
      `Error ${respuesta.status} del servidor.`;
    throw new ErrorApi(mensaje, respuesta.status);
  }
  return datos;
}

/** Rutas codificadas de una evaluación. */
function rutaEvaluacion(id) {
  return "/api/evaluaciones/" + encodeURIComponent(id);
}

export const api = {
  controles: () => peticion("GET", "/api/controles"),
  info: () => peticion("GET", "/api/info"),
  listar: () => peticion("GET", "/api/evaluaciones"),
  crear: (campos) => peticion("POST", "/api/evaluaciones", campos || {}),
  obtener: (id) => peticion("GET", rutaEvaluacion(id)),
  guardar: (evaluacion, opciones) =>
    peticion("PUT", rutaEvaluacion(evaluacion.id), evaluacion, opciones),
  borrar: (id) => peticion("DELETE", rutaEvaluacion(id)),
  importar: (evaluacion) => peticion("POST", "/api/importar", evaluacion),
  urlExcel: (id) => rutaEvaluacion(id) + "/exportar.xlsx",
  urlJson: (id) => rutaEvaluacion(id) + "/exportar.json",
};
