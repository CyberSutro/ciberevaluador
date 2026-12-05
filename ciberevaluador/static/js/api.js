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

/* --------------------------------------------------------------------------
 * Clave de sesión. El servidor exige la cabecera X-CiberEvaluador-Token en toda
 * ruta /api/ para que otros usuarios o procesos del mismo equipo no puedan usar la
 * API. El navegador la obtiene al abrir el enlace que muestra la consola
 * (#acceso=<código de un solo uso>) y la guarda en localStorage de este origen.
 * ------------------------------------------------------------------------ */
const CABECERA_TOKEN = "X-CiberEvaluador-Token";
const CLAVE_TOKEN = "ciberevaluador.token";

let token = null;
try {
  token = localStorage.getItem(CLAVE_TOKEN);
} catch {
  token = null;
}

function guardarToken(valor) {
  token = valor;
  try {
    if (valor) localStorage.setItem(CLAVE_TOKEN, valor);
    else localStorage.removeItem(CLAVE_TOKEN);
  } catch {
    /* sin almacenamiento: la clave vive solo en memoria */
  }
}

/** Mensaje para quien abre la app sin el enlace de acceso. */
export const MENSAJE_SIN_ACCESO =
  "Esta pestaña no tiene acceso a CiberEvaluador. Abre la app con el enlace que aparece en la ventana de comandos al iniciarla (o ciérrala con Ctrl+C y vuelve a ejecutar «python -m ciberevaluador»).";

/**
 * Si la dirección trae un código de acceso (#acceso=...), lo canjea por la clave de
 * sesión y lo borra de la barra de direcciones y del historial.
 */
export async function iniciarSesion() {
  const coincidencia = /^#acceso=([A-Za-z0-9_-]{1,200})$/.exec(location.hash);
  if (!coincidencia) return;
  history.replaceState(null, "", location.pathname + location.search + "#/");
  try {
    const respuesta = await peticion("POST", "/api/sesion", { codigo: coincidencia[1] });
    if (respuesta && typeof respuesta.token === "string") guardarToken(respuesta.token);
  } catch (error) {
    // Un enlace ya usado no es un problema si esta pestaña ya tiene una clave válida.
    if (!token) throw error;
  }
}

function cabecerasConToken(cabeceras) {
  return token ? { ...cabeceras, [CABECERA_TOKEN]: token } : cabeceras;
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
    headers: cabecerasConToken({ Accept: "application/json" }),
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
  if (respuesta.status === 401) {
    guardarToken(null);
    throw new ErrorApi(MENSAJE_SIN_ACCESO, 401);
  }
  if (!respuesta.ok) {
    const mensaje =
      (datos && typeof datos.error === "string" && datos.error) ||
      `Error ${respuesta.status} del servidor.`;
    throw new ErrorApi(mensaje, respuesta.status);
  }
  return datos;
}

/** Nombre del archivo según Content-Disposition (RFC 6266). */
function nombreDescarga(disposicion) {
  const extendido = /filename\*=UTF-8''([^;]+)/i.exec(disposicion || "");
  if (extendido) {
    try {
      return decodeURIComponent(extendido[1].trim());
    } catch {
      /* se usa el nombre ASCII */
    }
  }
  const simple = /filename="([^"]+)"/i.exec(disposicion || "");
  return simple ? simple[1] : "evaluacion";
}

/**
 * Descarga un archivo de la API. Se usa fetch (no un enlace directo) para poder
 * enviar la clave de sesión en la cabecera.
 */
async function descargarArchivo(ruta) {
  let respuesta;
  try {
    respuesta = await fetch(ruta, { headers: cabecerasConToken({}), credentials: "same-origin", cache: "no-store" });
  } catch {
    throw new ErrorApi("No se pudo conectar con el servidor local. ¿Sigue en ejecución «ciberevaluador»?", 0);
  }
  if (respuesta.status === 401) {
    guardarToken(null);
    throw new ErrorApi(MENSAJE_SIN_ACCESO, 401);
  }
  if (!respuesta.ok) {
    let mensaje = `Error ${respuesta.status} del servidor.`;
    try {
      const datos = await respuesta.json();
      if (datos && typeof datos.error === "string") mensaje = datos.error;
    } catch {
      /* respuesta sin JSON */
    }
    throw new ErrorApi(mensaje, respuesta.status);
  }
  const contenido = await respuesta.blob();
  const url = URL.createObjectURL(contenido);
  const enlace = document.createElement("a");
  enlace.href = url;
  enlace.download = nombreDescarga(respuesta.headers.get("Content-Disposition"));
  enlace.hidden = true;
  document.body.appendChild(enlace);
  enlace.click();
  enlace.remove();
  setTimeout(() => URL.revokeObjectURL(url), 60000);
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
  urlPdf: (id) => rutaEvaluacion(id) + "/exportar.pdf",
  descargar: descargarArchivo,
};
