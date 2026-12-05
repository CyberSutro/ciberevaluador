/**
 * CiberEvaluador — aplicación de interfaz (JavaScript vanilla, módulo ES).
 *
 * Vistas (enrutado por hash):
 *   #/                    Lista de evaluaciones
 *   #/acerca              Acerca de / Créditos y licencias
 *   #/instrucciones       Instrucciones y definición de los campos
 *   #/e/<id>              Panel (dashboard) de una evaluación
 *   #/e/<id>/c/<n>        Salvaguardas del control n
 *   #/e/<id>/todas        Todas las salvaguardas (búsqueda global)
 *
 * Seguridad (CSP estricta): sin innerHTML, sin estilos ni manejadores en línea.
 */

import { api, iniciarSesion } from "./api.js";
import { h, $, reemplazar, ico, pct, num, fecha, hoyISO } from "./dom.js";
import {
  calcular,
  promediosDimensiones,
  estaRespondida,
  puntaje,
  indiceValido,
  DIMENSIONES,
  GRUPOS_IG,
} from "./puntuacion.js";
import {
  medidorMadurez,
  anillo,
  anilloRiesgo,
  barrasControles,
  barrasDimensiones,
  barrasNiveles,
  ilustracionVacio,
  ilustracionInicio,
} from "./graficos.js";
import {
  NOMBRES_DIMENSION,
  NOMBRES_DIMENSION_CORTOS,
  ESCALAS,
  ORDEN_NIST,
  NIVELES_MADUREZ,
  DESCRIPCION_IG,
  traducirSensor,
  traducirNist,
  LEYENDA_NO_AFILIACION,
  HERRAMIENTA_ORIGINAL,
  INSTRUCCIONES_PROPOSITO,
  DEFINICIONES_CAMPOS,
  ORDEN_CAMPOS,
  NOMBRES_NIVELES,
  NOTA_MADUREZ,
  NOMBRES_COLORES,
} from "./textos_es.js";

/* ==========================================================================
   Estado de la aplicación
   ========================================================================== */

const CLAVE_TEMA = "ciberevaluador.tema";
const CLAVE_RECORRIDO = "ciberevaluador.recorrido";
const RETARDO_GUARDADO_MS = 600;

const estado = {
  datos: null, // controles_v8.json
  controlesPorNumero: new Map(),
  evaluacion: null,
  resultado: null,
  info: null,
  ruta: { vista: "cargando" },
  filtros: { ig: "todas", nist: "todas", texto: "", pendientes: false },
  refs: {}, // referencias a nodos de la vista actual
  lateral: new Map(), // número de control -> {enlace, barra, contador}
  guardado: { temporizador: null, enCurso: null, sucio: false, repetir: false },
};

/* ==========================================================================
   Utilidades de interfaz: toasts, diálogos, iconos
   ========================================================================== */

/**
 * Muestra una notificación temporal.
 * @param {string} mensaje
 * @param {"info"|"exito"|"error"} [tipo]
 */
function toast(mensaje, tipo = "info") {
  const contenedor = $("toasts");
  const nombreIcono = tipo === "exito" ? "ok" : tipo === "error" ? "alerta" : "info";
  const cerrar = h("button", { type: "button", class: "toast-cerrar", "aria-label": "Cerrar notificación" }, ico("cerrar"));
  const nodo = h(
    "div",
    { class: `toast toast-${tipo}`, role: tipo === "error" ? "alert" : "status" },
    ico(nombreIcono),
    h("span", { class: "toast-texto" }, mensaje),
    cerrar
  );
  const quitar = () => {
    nodo.classList.add("saliendo");
    setTimeout(() => nodo.remove(), 200);
  };
  cerrar.addEventListener("click", quitar);
  contenedor.appendChild(nodo);
  setTimeout(quitar, tipo === "error" ? 7000 : 4000);
}

/**
 * Abre un diálogo modal genérico.
 * @param {object} opciones
 * @param {string} opciones.titulo
 * @param {Node[]} opciones.cuerpo
 * @param {{texto:string, valor:string, clase?:string, enviar?:boolean}[]} opciones.botones
 * @param {(form:HTMLFormElement)=>any} [opciones.alEnviar] Valor devuelto al pulsar el botón principal.
 * @returns {Promise<any>} Valor del botón pulsado (o null al cancelar).
 */
function dialogo({ titulo, cuerpo, botones, alEnviar, clase }) {
  return new Promise((resolver) => {
    const idTitulo = "dlg-titulo-" + Date.now();
    const form = h("form", { method: "dialog", class: "dialogo-form" });
    const pie = h("div", { class: "dialogo-pie" });
    for (const b of botones) {
      pie.appendChild(
        h(
          "button",
          {
            type: b.enviar ? "submit" : "button",
            class: "boton " + (b.clase || "boton-secundario"),
            value: b.valor,
            dataset: { valor: b.valor },
            on: b.enviar ? undefined : { click: () => cerrarCon(null) },
          },
          b.texto
        )
      );
    }
    const dlg = h(
      "dialog",
      { class: "dialogo " + (clase || ""), "aria-labelledby": idTitulo },
      form
    );
    form.append(
      h(
        "div",
        { class: "dialogo-cabecera" },
        h("h2", { id: idTitulo }, titulo),
        h(
          "button",
          { type: "button", class: "boton-icono", "aria-label": "Cerrar", on: { click: () => cerrarCon(null) } },
          ico("cerrar")
        )
      ),
      h("div", { class: "dialogo-cuerpo" }, cuerpo),
      pie
    );
    let resultado = null;
    let resuelto = false;
    function cerrarCon(valor) {
      resultado = valor;
      dlg.close();
    }
    form.addEventListener("submit", (ev) => {
      ev.preventDefault();
      resultado = alEnviar ? alEnviar(form) : (ev.submitter && ev.submitter.value) || "aceptar";
      dlg.close();
    });
    dlg.addEventListener("close", () => {
      if (resuelto) return;
      resuelto = true;
      dlg.remove();
      resolver(resultado);
    });
    document.body.appendChild(dlg);
    dlg.showModal();
    const primero = dlg.querySelector("input, textarea, select");
    if (primero) primero.focus();
  });
}

/**
 * Pide confirmación al usuario.
 * @returns {Promise<boolean>}
 */
async function confirmar(titulo, mensaje, textoAceptar = "Aceptar", peligro = false) {
  const r = await dialogo({
    titulo,
    cuerpo: [h("p", {}, mensaje)],
    botones: [
      { texto: "Cancelar", valor: "cancelar" },
      { texto: textoAceptar, valor: "aceptar", enviar: true, clase: peligro ? "boton-peligro" : "boton-primario" },
    ],
  });
  return r === "aceptar";
}

/** Crea un campo de formulario con etiqueta. */
function campo(etiqueta, control, ayuda) {
  const id = control.id || "campo-" + Math.random().toString(36).slice(2, 9);
  control.id = id;
  return h(
    "div",
    { class: "campo" },
    h("label", { for: id }, etiqueta),
    control,
    ayuda ? h("p", { class: "campo-ayuda" }, ayuda) : null
  );
}

/** Rellena los botones del HTML que declaran data-icono. */
function iconosEstaticos() {
  for (const el of document.querySelectorAll("[data-icono]")) {
    if (el.dataset.iconoListo) continue;
    el.prepend(ico(el.dataset.icono));
    el.dataset.iconoListo = "1";
  }
}

/**
 * Menú desplegable «Exportar» de la cabecera (patrón menu button de WAI-ARIA):
 * flecha abajo abre y enfoca la primera opción, flechas recorren, Esc cierra.
 */
function configurarMenuExportar() {
  const boton = $("btn-exportar");
  const lista = $("menu-exportar-lista");
  boton.append(ico("abajo", "icono icono-sm icono-desplegar"));
  const opciones = () => [...lista.querySelectorAll('[role="menuitem"]')];
  const abrir = (enfocar) => {
    lista.hidden = false;
    boton.setAttribute("aria-expanded", "true");
    if (enfocar) opciones()[0].focus();
  };
  const cerrar = (devolverFoco) => {
    if (lista.hidden) return;
    lista.hidden = true;
    boton.setAttribute("aria-expanded", "false");
    if (devolverFoco) boton.focus();
  };
  boton.addEventListener("click", () => (lista.hidden ? abrir(false) : cerrar(false)));
  boton.addEventListener("keydown", (e) => {
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault();
      abrir(true);
    } else if (e.key === "Escape" && !lista.hidden) {
      e.preventDefault();
      e.stopPropagation();
      cerrar(true);
    }
  });
  lista.addEventListener("keydown", (e) => {
    const ops = opciones();
    const i = ops.indexOf(document.activeElement);
    if (e.key === "ArrowDown") {
      e.preventDefault();
      ops[(i + 1) % ops.length].focus();
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      ops[(i - 1 + ops.length) % ops.length].focus();
    } else if (e.key === "Home" || e.key === "End") {
      e.preventDefault();
      ops[e.key === "Home" ? 0 : ops.length - 1].focus();
    } else if (e.key === "Escape") {
      e.preventDefault();
      e.stopPropagation();
      cerrar(true);
    } else if (e.key === "Tab") {
      cerrar(false);
    }
  });
  lista.addEventListener("click", (e) => {
    if (e.target.closest('[role="menuitem"]')) cerrar(true);
  });
  document.addEventListener("click", (e) => {
    if (!e.target.closest("#menu-exportar")) cerrar(false);
  });
}

/* ==========================================================================
   Recorrido de bienvenida (opcional, la primera vez)
   ========================================================================== */

function recorridoVisto() {
  try {
    return localStorage.getItem(CLAVE_RECORRIDO) === "visto";
  } catch {
    return true; // sin almacenamiento local no se insiste en cada visita
  }
}

function marcarRecorridoVisto() {
  try {
    localStorage.setItem(CLAVE_RECORRIDO, "visto");
  } catch {
    /* sin almacenamiento local */
  }
}

/** Muestra el recorrido de bienvenida en un diálogo con pasos. */
function mostrarRecorrido() {
  if (document.querySelector("dialog[open]")) return;
  const escala = h(
    "div",
    { class: "recorrido-escala", "aria-hidden": "true" },
    [0, 1, 2, 3, 4].map((i) => h("span", { class: "escala-opcion muestra-escala", dataset: { valor: String(i) }, "aria-checked": i === 3 ? "true" : "false" }, String(i)))
  );
  const pasos = [
    {
      icono: "escudo",
      titulo: "Bienvenida a CiberEvaluador",
      texto: "Autoevalúa la madurez de ciberseguridad de tu organización con las 153 salvaguardas de los 18 CIS Controls v8. Todo se guarda en este equipo, sin conexión a Internet.",
    },
    {
      icono: "objetivo",
      titulo: "Responde con la escala de 0 a 4",
      texto: "Cada salvaguarda tiene cuatro dimensiones: política, implementación, automatización y reporte. Pulsa un valor (o usa las flechas del teclado): el color va de rojo (0) a verde (4).",
      extra: escala,
    },
    {
      icono: "brujula",
      titulo: "Avanza control a control",
      texto: "La barra lateral muestra el progreso de cada control y la barra bajo la cabecera, el total. Usa «Anterior» y «Siguiente» (o las teclas k y j) para moverte. Los cambios se guardan solos.",
    },
    {
      icono: "grafico",
      titulo: "Consulta el panel y exporta",
      texto: "El panel calcula la madurez (0–5), los grupos de implementación y la cobertura frente a MITRE ATT&CK®. Desde «Exportar» descargas el Excel con gráficos o una copia en JSON.",
    },
  ];
  let paso = 0;
  const icono = h("span", { class: "recorrido-icono" });
  const titulo = h("h2", { id: "recorrido-titulo" });
  const texto = h("p", { class: "recorrido-texto" });
  const extra = h("div", { class: "recorrido-extra" });
  const puntos = h("div", { class: "recorrido-puntos", "aria-hidden": "true" }, pasos.map(() => h("span", { class: "recorrido-punto" })));
  const contador = h("p", { class: "recorrido-contador" });
  const anterior = h("button", { type: "button", class: "boton boton-fantasma" }, ico("volver"), "Anterior");
  const siguiente = h("button", { type: "button", class: "boton boton-primario" });
  const omitir = h("button", { type: "button", class: "boton boton-fantasma recorrido-omitir" }, "Omitir");

  const dlg = h(
    "dialog",
    { class: "dialogo dialogo-recorrido", "aria-labelledby": "recorrido-titulo", "aria-describedby": "recorrido-texto" },
    h(
      "div",
      { class: "recorrido" },
      h("div", { class: "recorrido-cabecera" }, contador, omitir),
      icono,
      titulo,
      texto,
      extra,
      puntos,
      h("div", { class: "recorrido-pie" }, anterior, siguiente)
    )
  );
  texto.id = "recorrido-texto";

  const pintar = () => {
    const p = pasos[paso];
    reemplazar(icono, ico(p.icono));
    titulo.textContent = p.titulo;
    texto.textContent = p.texto;
    reemplazar(extra, p.extra || null);
    extra.hidden = !p.extra;
    contador.textContent = `Paso ${paso + 1} de ${pasos.length}`;
    [...puntos.children].forEach((pt, i) => pt.classList.toggle("activo", i === paso));
    anterior.disabled = paso === 0;
    const ultimo = paso === pasos.length - 1;
    reemplazar(siguiente, ultimo ? "Empezar" : "Siguiente", ico(ultimo ? "ok" : "siguiente"));
    omitir.hidden = ultimo;
  };
  const cerrar = () => {
    marcarRecorridoVisto();
    dlg.close();
  };
  anterior.addEventListener("click", () => {
    if (paso > 0) {
      paso -= 1;
      pintar();
    }
  });
  siguiente.addEventListener("click", () => {
    if (paso < pasos.length - 1) {
      paso += 1;
      pintar();
      siguiente.focus();
    } else cerrar();
  });
  omitir.addEventListener("click", cerrar);
  dlg.addEventListener("keydown", (e) => {
    if (e.key === "ArrowRight" && paso < pasos.length - 1) {
      paso += 1;
      pintar();
    } else if (e.key === "ArrowLeft" && paso > 0) {
      paso -= 1;
      pintar();
    }
  });
  dlg.addEventListener("close", () => {
    marcarRecorridoVisto();
    dlg.remove();
  });
  document.body.appendChild(dlg);
  pintar();
  dlg.showModal();
  siguiente.focus();
}

/* ==========================================================================
   Tema claro / oscuro
   ========================================================================== */

function temaActual() {
  try {
    const t = localStorage.getItem(CLAVE_TEMA);
    return t === "claro" || t === "oscuro" ? t : "sistema";
  } catch {
    return "sistema";
  }
}

function aplicarTema(tema) {
  const raiz = document.documentElement;
  if (tema === "sistema") raiz.removeAttribute("data-tema");
  else raiz.setAttribute("data-tema", tema);
  try {
    if (tema === "sistema") localStorage.removeItem(CLAVE_TEMA);
    else localStorage.setItem(CLAVE_TEMA, tema);
  } catch {
    /* sin almacenamiento local: el cambio dura solo esta sesión */
  }
  const nombres = { sistema: "del sistema", claro: "claro", oscuro: "oscuro" };
  const iconos = { sistema: "auto", claro: "sol", oscuro: "luna" };
  const boton = $("btn-tema");
  boton.replaceChildren(ico(iconos[tema]));
  const texto = `Tema: ${nombres[tema]}. Pulsa para cambiar.`;
  boton.setAttribute("aria-label", texto);
  boton.title = texto;
}

function alternarTema() {
  const orden = ["sistema", "claro", "oscuro"];
  const siguiente = orden[(orden.indexOf(temaActual()) + 1) % orden.length];
  aplicarTema(siguiente);
  const nombres = { sistema: "Tema del sistema", claro: "Tema claro", oscuro: "Tema oscuro" };
  toast(nombres[siguiente]);
}

/* ==========================================================================
   Autoguardado
   ========================================================================== */

function ponerEstadoGuardado(tipo, detalle) {
  const boton = $("estado-guardado");
  const textos = {
    pendiente: "Cambios sin guardar",
    guardando: "Guardando…",
    guardado: "Guardado",
    error: "Error al guardar · Reintentar",
  };
  boton.dataset.estado = tipo;
  $("estado-guardado-texto").textContent = textos[tipo];
  boton.title = tipo === "error" ? (detalle || "") + " Pulsa para reintentar." : textos[tipo];
  boton.disabled = tipo !== "error";
}

/** Marca la evaluación como modificada y programa un guardado (debounce). */
function programarGuardado() {
  const g = estado.guardado;
  g.sucio = true;
  ponerEstadoGuardado("pendiente");
  clearTimeout(g.temporizador);
  g.temporizador = setTimeout(guardarAhora, RETARDO_GUARDADO_MS);
}

/** Guarda inmediatamente vía PUT si hay cambios pendientes. */
function guardarAhora() {
  const g = estado.guardado;
  clearTimeout(g.temporizador);
  if (!estado.evaluacion || !g.sucio) return Promise.resolve();
  if (g.enCurso) {
    g.repetir = true;
    return g.enCurso;
  }
  g.sucio = false;
  ponerEstadoGuardado("guardando");
  const ev = estado.evaluacion;
  g.enCurso = api
    .guardar(ev)
    .then((r) => {
      if (r && estado.evaluacion && r.id === estado.evaluacion.id) {
        estado.evaluacion.modificada = r.modificada;
      }
      if (estado.evaluacion === ev) ponerEstadoGuardado(g.sucio ? "pendiente" : "guardado");
    })
    .catch((e) => {
      if (estado.evaluacion === ev) g.sucio = true;
      ponerEstadoGuardado("error", e.message);
      toast("No se pudieron guardar los cambios: " + e.message, "error");
    })
    .finally(() => {
      g.enCurso = null;
      if (g.repetir) {
        g.repetir = false;
        if (g.sucio && estado.guardado === g && $("estado-guardado").dataset.estado !== "error") {
          guardarAhora();
        }
      }
    });
  return g.enCurso;
}

/** Espera a que no quede nada pendiente de guardar. */
async function vaciarGuardado() {
  const g = estado.guardado;
  if (g.enCurso) await g.enCurso;
  if (g.sucio) await guardarAhora();
}

/* ==========================================================================
   Modelo: respuestas y cálculos
   ========================================================================== */

/** Devuelve (creándola si hace falta) la respuesta de una salvaguarda. */
function asegurarRespuesta(id) {
  const ev = estado.evaluacion;
  if (!ev.respuestas || typeof ev.respuestas !== "object") ev.respuestas = {};
  let r = ev.respuestas[id];
  if (!r || typeof r !== "object") {
    r = {};
    ev.respuestas[id] = r;
  }
  for (const dim of DIMENSIONES) r[dim] = indiceValido(r[dim]);
  if (typeof r.notas !== "string") r.notas = "";
  if (typeof r.revisada !== "boolean") r.revisada = false;
  return r;
}

/** Riesgo aceptado = 100 % − riesgo cubierto (ya redondeado), para que ambos sumen 100 %. */
function riesgoAceptado(total) {
  return total === null || total === undefined ? null : 1 - Math.round(total * 100) / 100;
}

function respuestaDe(id) {
  const resp = estado.evaluacion && estado.evaluacion.respuestas;
  return resp && typeof resp[id] === "object" ? resp[id] : undefined;
}

function recalcular() {
  estado.resultado = calcular(estado.datos, (estado.evaluacion && estado.evaluacion.respuestas) || {});
  return estado.resultado;
}

/** Cuenta respondidas/total de un control. */
function progresoControl(control) {
  let respondidas = 0;
  for (const sg of control.salvaguardas) if (estaRespondida(sg, respuestaDe(sg.id))) respondidas += 1;
  return { respondidas, total: control.salvaguardas.length };
}

/** Puntuación media (0–1) de las dimensiones aplicables de una salvaguarda. */
function puntajeSalvaguarda(sg) {
  const r = respuestaDe(sg.id);
  const valores = DIMENSIONES.map((d) => puntaje(sg, r, d)).filter((v) => v !== null);
  return valores.length ? valores.reduce((a, b) => a + b, 0) / valores.length : null;
}

/** Clase CSS para un nivel de cobertura ATT&CK. */
function claseNivel(nivel) {
  return { Baja: "nivel-baja", Moderada: "nivel-moderada", Alta: "nivel-alta" }[nivel] || "nivel-nd";
}

function chipNivel(nivel, valor) {
  const icono = { Baja: "alerta", Moderada: "info", Alta: "ok" }[nivel] || "info";
  return h(
    "span",
    { class: "chip-nivel " + claseNivel(nivel) },
    ico(icono, "icono icono-sm"),
    h("span", {}, nivel || "Sin datos"),
    valor !== undefined ? h("span", { class: "chip-nivel-valor" }, pct(valor)) : null
  );
}

function chipIg(g) {
  return h("span", { class: `chip-ig chip-ig${g}`, title: `Grupo de implementación ${g}: ${DESCRIPCION_IG[g]}` }, "IG" + g);
}

function chipNist(funcion) {
  return h(
    "span",
    { class: "chip-nist nist-" + String(funcion).toLowerCase(), title: "Función del NIST CSF" },
    traducirNist(funcion)
  );
}

let contadorAyuda = 0;

/**
 * Botón «?» con la definición breve de un campo (hoja «ReadMe» del original).
 * La burbuja aparece al pasar el ratón, al enfocar con el teclado o al pulsar (táctil).
 * @param {string} clave Clave de DEFINICIONES_CAMPOS.
 */
function ayuda(clave) {
  const d = DEFINICIONES_CAMPOS[clave];
  if (!d) return null;
  contadorAyuda += 1;
  const id = "ayuda-" + contadorAyuda;
  const envoltura = h("span", { class: "ayuda-envoltura" });
  const boton = h(
    "button",
    {
      type: "button",
      class: "ayuda",
      "aria-label": `Qué significa «${d.campo}»`,
      "aria-describedby": id,
      "aria-expanded": "false",
      on: {
        click: () => {
          const abierta = envoltura.classList.toggle("abierta");
          boton.setAttribute("aria-expanded", String(abierta));
        },
        blur: () => {
          envoltura.classList.remove("abierta");
          boton.setAttribute("aria-expanded", "false");
        },
        keydown: (e) => {
          if (e.key === "Escape" && envoltura.classList.contains("abierta")) {
            e.stopPropagation();
            envoltura.classList.remove("abierta");
            boton.setAttribute("aria-expanded", "false");
          }
        },
      },
    },
    "?"
  );
  envoltura.append(boton, h("span", { class: "ayuda-burbuja", role: "tooltip", id }, h("strong", {}, d.campo + ". "), d.definicion));
  return envoltura;
}

/** Leyenda de colores por índice de respuesta (0 rojo … 4 verde). */
function leyendaColores() {
  return h(
    "p",
    { class: "leyenda-colores" },
    h("span", { class: "etiqueta-suave" }, "Colores de respuesta:"),
    NOMBRES_COLORES.map((nombre, i) =>
      h("span", { class: "leyenda-color" }, h("span", { class: "muestra-color", dataset: { valor: String(i) }, "aria-hidden": "true" }), `${i} ${nombre} (${num(i * 0.25)})`)
    ),
    h("span", { class: "leyenda-color" }, h("span", { class: "muestra-color muestra-no-aplica", "aria-hidden": "true" }), "No aplica (excluida)")
  );
}

/**
 * Control segmentado de 5 botones (índices 0–4) para una dimensión.
 * Accesible como grupo de radio (role="radiogroup"): Tab entra en la opción
 * elegida; flechas, Inicio y Fin cambian la selección; Espacio/Intro también.
 * La opción elegida se rellena con su color (rojo → verde); el resto, contorno.
 * @param {object} o
 * @param {string} o.idEtiqueta  Id del texto que nombra la dimensión.
 * @param {string} o.idTexto     Id del párrafo con el texto de la opción elegida.
 * @param {string[]} o.opciones  Textos de las 5 opciones.
 * @param {number} o.valor       Índice elegido.
 * @param {(i:number)=>void} o.alCambiar
 */
function escalaRespuesta({ idEtiqueta, idTexto, opciones, valor, alCambiar }) {
  const grupo = h("div", { class: "escala", role: "radiogroup", "aria-labelledby": idEtiqueta, "aria-describedby": idTexto });
  const botones = opciones.map((texto, i) =>
    h(
      "button",
      {
        type: "button",
        role: "radio",
        class: "escala-opcion",
        dataset: { valor: String(i) },
        "aria-label": `${i} · ${texto}`,
        title: `${i} · ${texto} (${num(i * 0.25)})`,
      },
      String(i)
    )
  );
  const marcar = (indice) => {
    botones.forEach((b, i) => {
      b.setAttribute("aria-checked", String(i === indice));
      b.tabIndex = i === indice ? 0 : -1;
    });
    grupo.dataset.valor = String(indice);
  };
  const elegir = (indice, enfocar) => {
    const actual = Number(grupo.dataset.valor);
    marcar(indice);
    if (enfocar) botones[indice].focus();
    if (indice !== actual) alCambiar(indice);
  };
  botones.forEach((b, i) => {
    b.addEventListener("click", () => elegir(i, false));
    b.addEventListener("keydown", (e) => {
      const actual = Number(grupo.dataset.valor);
      let destino = null;
      if (e.key === "ArrowRight" || e.key === "ArrowDown") destino = (actual + 1) % botones.length;
      else if (e.key === "ArrowLeft" || e.key === "ArrowUp") destino = (actual - 1 + botones.length) % botones.length;
      else if (e.key === "Home") destino = 0;
      else if (e.key === "End") destino = botones.length - 1;
      else if (/^[0-4]$/.test(e.key)) destino = Number(e.key);
      if (destino === null) return;
      e.preventDefault();
      e.stopPropagation();
      elegir(destino, true);
    });
  });
  grupo.append(...botones);
  marcar(valor);
  return grupo;
}

/** Barra de progreso horizontal (div con ancho por CSSOM, compatible con la CSP). */
function barraProgreso(valor, etiqueta, clase = "") {
  const relleno = h("span", { class: "progreso-relleno" });
  relleno.style.width = `${Math.round(Math.min(1, Math.max(0, valor || 0)) * 100)}%`;
  return h(
    "span",
    {
      class: "progreso " + clase,
      role: "progressbar",
      "aria-valuemin": "0",
      "aria-valuemax": "100",
      "aria-valuenow": String(Math.round((valor || 0) * 100)),
      "aria-label": etiqueta,
    },
    relleno
  );
}

/* ==========================================================================
   Enrutado
   ========================================================================== */

function analizarRuta() {
  const hash = location.hash.replace(/^#/, "") || "/";
  const partes = hash.split("/").filter(Boolean);
  if (partes.length === 0) return { vista: "lista" };
  if (partes[0] === "acerca") return { vista: "acerca" };
  if (partes[0] === "instrucciones") return { vista: "instrucciones" };
  if (partes[0] === "e" && partes[1] && /^[0-9a-f]{32}$/.test(partes[1])) {
    const id = partes[1];
    if (partes[2] === "c" && /^\d+$/.test(partes[3] || "")) return { vista: "control", id, numero: Number(partes[3]) };
    if (partes[2] === "todas") return { vista: "todas", id };
    return { vista: "panel", id };
  }
  return { vista: "lista" };
}

function ir(hash) {
  if (location.hash === hash) enrutar();
  else location.hash = hash;
}

let enrutando = Promise.resolve();
/** Serializa los cambios de ruta para evitar condiciones de carrera. */
function enrutar() {
  enrutando = enrutando.then(enrutarAhora).catch((e) => {
    console.error(e);
    mostrarError(e.message || String(e));
  });
}

async function enrutarAhora() {
  const ruta = analizarRuta();
  const anterior = estado.ruta;
  cerrarLateralMovil();
  // Al cambiar de vista (p. ej. con «Atrás» del navegador) no deben quedar diálogos abiertos.
  for (const d of document.querySelectorAll("dialog[open]")) d.close();

  if (ruta.vista === "lista" || ruta.vista === "acerca" || ruta.vista === "instrucciones") {
    await vaciarGuardado();
    if (ruta.vista === "lista") cerrarEvaluacion();
  } else if (!estado.evaluacion || estado.evaluacion.id !== ruta.id) {
    await vaciarGuardado();
    cerrarEvaluacion();
    mostrarCargando();
    try {
      await abrirEvaluacion(ruta.id);
    } catch (e) {
      toast(e.estado === 404 ? "La evaluación no existe o fue borrada." : e.message, "error");
      ir("#/");
      return;
    }
  }

  estado.ruta = ruta;
  estado.refs = {};
  const mismaVistaControl =
    anterior.vista === ruta.vista && anterior.id === ruta.id && anterior.numero === ruta.numero;

  actualizarCromo(ruta);
  switch (ruta.vista) {
    case "lista":
      await vistaLista();
      break;
    case "acerca":
      await vistaAcerca();
      break;
    case "instrucciones":
      vistaInstrucciones();
      break;
    case "panel":
      vistaPanel();
      break;
    case "control":
      vistaSalvaguardas(ruta.numero);
      break;
    case "todas":
      vistaSalvaguardas(null);
      break;
  }
  const busqueda = $("filtro-texto");
  if (estado.enfocarBusqueda && busqueda) {
    estado.enfocarBusqueda = false;
    busqueda.focus();
  } else if (!mismaVistaControl) {
    window.scrollTo(0, 0);
    const h1 = $("contenido").querySelector("h1");
    if (h1) {
      h1.setAttribute("tabindex", "-1");
      h1.focus({ preventScroll: true });
    }
  }
}

/** Carga una evaluación del servidor y prepara la barra lateral. */
async function abrirEvaluacion(id) {
  const ev = await api.obtener(id);
  if (!ev.respuestas || typeof ev.respuestas !== "object") ev.respuestas = {};
  estado.evaluacion = ev;
  estado.guardado = { temporizador: null, enCurso: null, sucio: false, repetir: false };
  recalcular();
  construirLateral();
  ponerEstadoGuardado("guardado");
}

function cerrarEvaluacion() {
  estado.evaluacion = null;
  estado.resultado = null;
  estado.lateral.clear();
  document.body.classList.remove("con-informe");
  reemplazar($("informe"));
}

/** Muestra u oculta los elementos comunes (barra lateral, exportar…). */
function actualizarCromo(ruta) {
  const enEvaluacion =
    !!estado.evaluacion && ruta.vista !== "lista" && ruta.vista !== "acerca" && ruta.vista !== "instrucciones";
  $("lateral").hidden = !enEvaluacion;
  $("btn-menu").hidden = !enEvaluacion;
  $("acciones-evaluacion").hidden = !enEvaluacion;
  $("estado-guardado").hidden = !enEvaluacion;
  $("progreso-global").hidden = !enEvaluacion;
  document.body.classList.toggle("con-lateral", enEvaluacion);
  const titulo = $("titulo-evaluacion");
  titulo.hidden = !enEvaluacion;
  titulo.textContent = enEvaluacion ? estado.evaluacion.nombre || "Sin nombre" : "";
  if (enEvaluacion) marcarLateralActivo(ruta);
}

/** Bloques «esqueleto» que imitan la vista mientras se cargan los datos. */
function esqueleto(tarjetas = 3) {
  const linea = (clase) => h("span", { class: "esqueleto-linea " + clase });
  return h(
    "div",
    { class: "esqueleto", role: "status", "aria-busy": "true" },
    h("span", { class: "visualmente-oculto" }, "Cargando…"),
    h("div", { class: "esqueleto-cabecera", "aria-hidden": "true" }, linea("corta"), linea("titulo")),
    h(
      "div",
      { class: "esqueleto-rejilla", "aria-hidden": "true" },
      Array.from({ length: tarjetas }, () => h("div", { class: "esqueleto-tarjeta" }, linea("media"), linea("larga"), linea("larga"), linea("barra")))
    )
  );
}

function mostrarCargando() {
  reemplazar($("contenido"), esqueleto());
}

function mostrarError(mensaje) {
  reemplazar(
    $("contenido"),
    h(
      "section",
      { class: "estado-vacio" },
      ilustracionVacio(),
      h("h1", {}, "Algo ha fallado"),
      h("p", {}, mensaje),
      h("button", { type: "button", class: "boton boton-primario", on: { click: () => location.reload() } }, "Recargar")
    )
  );
}

/* ==========================================================================
   Barra lateral
   ========================================================================== */

function construirLateral() {
  const ev = estado.evaluacion;
  const nav = $("lateral");
  estado.lateral.clear();

  const progresoGlobal = h("div", { class: "lateral-progreso" });
  const lista = h("ol", { class: "lateral-controles" });
  for (const control of estado.datos.controles) {
    const barra = h("span", { class: "progreso-relleno" });
    const contador = h("span", { class: "lateral-contador" });
    const enlace = h(
      "a",
      { href: `#/e/${ev.id}/c/${control.numero}`, class: "lateral-enlace" },
      h("span", { class: "lateral-numero", "aria-hidden": "true" }, String(control.numero)),
      h(
        "span",
        { class: "lateral-texto" },
        h("span", { class: "visualmente-oculto" }, `Control ${control.numero}: `),
        h("span", { class: "lateral-titulo", lang: "en" }, control.titulo),
        h("span", { class: "lateral-meta" }, h("span", { class: "progreso progreso-mini", "aria-hidden": "true" }, barra), contador)
      )
    );
    estado.lateral.set(control.numero, { enlace, barra, contador });
    lista.appendChild(h("li", {}, enlace));
  }

  reemplazar(
    nav,
    progresoGlobal,
    h(
      "ul",
      { class: "lateral-vistas" },
      h("li", {}, h("a", { href: `#/e/${ev.id}`, class: "lateral-enlace lateral-vista", dataset: { vista: "panel" } }, ico("panel"), h("span", {}, "Panel"))),
      h("li", {}, h("a", { href: `#/e/${ev.id}/todas`, class: "lateral-enlace lateral-vista", dataset: { vista: "todas" } }, ico("lista"), h("span", {}, "Todas las salvaguardas")))
    ),
    h("h2", { class: "lateral-encabezado" }, "Controles"),
    lista
  );
  actualizarLateral();
}

function actualizarLateral() {
  const r = estado.resultado;
  if (!r) return;
  for (const control of estado.datos.controles) {
    const ref = estado.lateral.get(control.numero);
    if (!ref) continue;
    const total = r.controles[String(control.numero)].total;
    ref.barra.style.width = `${Math.round((total || 0) * 100)}%`;
    const p = progresoControl(control);
    ref.contador.textContent = `${pct(total)} · ${p.respondidas}/${p.total}`;
    ref.contador.title = `Riesgo cubierto ${pct(total)}; ${p.respondidas} de ${p.total} salvaguardas respondidas`;
    ref.enlace.classList.toggle("completo", p.respondidas === p.total);
    ref.enlace.classList.toggle("empezado", p.respondidas > 0 && p.respondidas < p.total);
  }
  const { respondidas, total } = r.progreso;
  const fraccion = total ? respondidas / total : 0;
  const nodo = document.querySelector(".lateral-progreso");
  if (nodo) {
    reemplazar(
      nodo,
      h(
        "div",
        { class: "lateral-progreso-fila" },
        h("span", { class: "lateral-progreso-etiqueta" }, "Progreso"),
        h("strong", { class: "lateral-progreso-pct" }, pct(fraccion))
      ),
      barraProgreso(fraccion, `Progreso: ${respondidas} de ${total} salvaguardas respondidas`),
      h(
        "div",
        { class: "lateral-progreso-fila lateral-progreso-pie" },
        h("span", {}, `${respondidas} de ${total} respondidas`),
        h("span", {}, "Madurez ", h("strong", {}, num(r.madurez)), " / 5")
      )
    );
  }
  const global = $("progreso-global");
  global.firstElementChild.style.width = `${Math.round(fraccion * 100)}%`;
  global.setAttribute("aria-valuenow", String(Math.round(fraccion * 100)));
  global.setAttribute("aria-valuetext", `${respondidas} de ${total} salvaguardas respondidas`);
  global.title = `Progreso: ${respondidas} de ${total} salvaguardas respondidas`;
}

function marcarLateralActivo(ruta) {
  for (const a of $("lateral").querySelectorAll("a")) a.removeAttribute("aria-current");
  if (ruta.vista === "control") {
    const ref = estado.lateral.get(ruta.numero);
    if (ref) {
      ref.enlace.setAttribute("aria-current", "page");
      if (!window.matchMedia("(max-width: 900px)").matches) ref.enlace.scrollIntoView({ block: "nearest" });
    }
  } else {
    const a = $("lateral").querySelector(`a[data-vista="${ruta.vista}"]`);
    if (a) a.setAttribute("aria-current", "page");
  }
}

function abrirLateralMovil(abrir) {
  const lateral = $("lateral");
  lateral.classList.toggle("abierta", abrir);
  $("velo").hidden = !abrir;
  $("btn-menu").setAttribute("aria-expanded", String(abrir));
  if (abrir) {
    const activo = lateral.querySelector("[aria-current]") || lateral.querySelector("a");
    if (activo) activo.focus();
  }
}

function cerrarLateralMovil() {
  if ($("lateral").classList.contains("abierta")) abrirLateralMovil(false);
}

/* ==========================================================================
   Vista: lista de evaluaciones
   ========================================================================== */

async function vistaLista() {
  const main = $("contenido");
  const entradaArchivo = h("input", {
    type: "file",
    accept: ".json,application/json",
    class: "visualmente-oculto",
    tabindex: "-1",
    "aria-hidden": "true",
    on: { change: (e) => importarArchivo(e.target) },
  });
  const importar = () => entradaArchivo.click();
  const contenedorLista = h("div", { class: "lista-evaluaciones", "aria-busy": "true" }, esqueleto(3));
  const cabecera = h(
    "header",
    { class: "cabecera-vista cabecera-inicio" },
    h(
      "div",
      {},
      h("p", { class: "antetitulo" }, "CIS Critical Security Controls v8 · Metodología AuditScripts"),
      h("h1", {}, "Evaluaciones"),
      h("p", { class: "subtitulo" }, "Autoevalúa la madurez de ciberseguridad de tu organización. Todo se guarda en este equipo.")
    ),
    h(
      "div",
      { class: "cabecera-acciones" },
      h("button", { type: "button", class: "boton boton-fantasma", on: { click: importar } }, ico("subir"), "Importar JSON"),
      h("button", { type: "button", class: "boton boton-primario", on: { click: nuevaEvaluacion } }, ico("mas"), "Nueva evaluación")
    )
  );

  reemplazar(main, h("section", { class: "vista vista-lista" }, entradaArchivo, cabecera, contenedorLista));

  let lista;
  try {
    lista = await api.listar();
  } catch (e) {
    reemplazar(contenedorLista, h("p", { class: "aviso aviso-error", role: "alert" }, e.message));
    contenedorLista.removeAttribute("aria-busy");
    return;
  }
  contenedorLista.removeAttribute("aria-busy");
  if (!Array.isArray(lista) || lista.length === 0) {
    cabecera.remove();
    const ventaja = (icono, titulo, texto) =>
      h("li", { class: "ventaja" }, h("span", { class: "ventaja-icono" }, ico(icono)), h("span", {}, h("strong", {}, titulo), h("span", {}, texto)));
    reemplazar(
      contenedorLista,
      h(
        "div",
        { class: "bienvenida" },
        h(
          "div",
          { class: "bienvenida-texto" },
          h("p", { class: "antetitulo" }, "CIS Critical Security Controls v8 · Metodología AuditScripts"),
          h("h1", {}, "Mide la madurez de ciberseguridad de tu organización"),
          h(
            "p",
            { class: "bienvenida-lema" },
            "Valora las 153 salvaguardas de los 18 controles, obtén tu calificación de madurez y exporta un informe en Excel. Sin cuentas y sin conexión a Internet."
          ),
          h(
            "div",
            { class: "bienvenida-acciones" },
            h("button", { type: "button", class: "boton boton-primario boton-grande", on: { click: nuevaEvaluacion } }, ico("mas"), "Nueva evaluación"),
            h("button", { type: "button", class: "boton boton-secundario boton-grande", on: { click: importar } }, ico("subir"), "Importar JSON")
          ),
          h(
            "p",
            { class: "bienvenida-enlaces" },
            h("a", { href: "#/instrucciones" }, ico("libro", "icono icono-sm"), "Leer las instrucciones"),
            h("button", { type: "button", class: "enlace-boton", on: { click: mostrarRecorrido } }, ico("play", "icono icono-sm"), "Ver el recorrido de 1 minuto")
          ),
          h(
            "ul",
            { class: "ventajas" },
            ventaja("objetivo", "153 salvaguardas", "Escala de 0 a 4 en cuatro dimensiones"),
            ventaja("candado", "100 % local", "Tus datos no salen de este equipo"),
            ventaja("grafico", "Informe al instante", "Panel, Excel con gráficos y PDF")
          )
        ),
        h("div", { class: "bienvenida-ilustracion" }, ilustracionInicio())
      )
    );
    if (!recorridoVisto()) mostrarRecorrido();
    return;
  }

  const rejilla = h("ul", { class: "rejilla-evaluaciones" });
  for (const item of lista) rejilla.appendChild(tarjetaEvaluacion(item));
  rejilla.appendChild(
    h(
      "li",
      { class: "tarjeta-nueva" },
      h(
        "button",
        { type: "button", class: "tarjeta-nueva-boton", on: { click: nuevaEvaluacion } },
        h("span", { class: "tarjeta-nueva-icono" }, ico("mas")),
        h("strong", {}, "Nueva evaluación"),
        h("span", {}, "Empieza desde cero con los 18 controles")
      )
    )
  );
  reemplazar(
    contenedorLista,
    h("p", { class: "contador-lista" }, lista.length === 1 ? "1 evaluación" : `${lista.length} evaluaciones`),
    rejilla
  );
  if (!recorridoVisto()) mostrarRecorrido();
}

function tarjetaEvaluacion(item) {
  const madurez = typeof item.madurez === "number" ? item.madurez : null;
  const href = `#/e/${item.id}`;
  return h(
    "li",
    { class: "tarjeta tarjeta-evaluacion" },
    h(
      "div",
      { class: "tarjeta-eval-cuerpo" },
      h("h2", { class: "tarjeta-eval-titulo" }, h("a", { href, class: "enlace-expandido" }, item.nombre || "Sin nombre")),
      h("p", { class: "tarjeta-eval-org" }, item.organizacion || "Sin organización"),
      h(
        "dl",
        { class: "tarjeta-eval-datos" },
        h("div", {}, h("dt", {}, "Fecha"), h("dd", {}, fecha(item.fecha))),
        h("div", {}, h("dt", {}, "Modificada"), h("dd", {}, fecha(item.modificada, true)))
      ),
      h(
        "div",
        { class: "tarjeta-eval-madurez" },
        h("span", { class: "tarjeta-eval-madurez-etiqueta" }, "Madurez"),
        h("span", { class: "tarjeta-eval-madurez-valor" }, h("strong", {}, madurez === null ? "—" : num(madurez)), h("span", {}, " / 5")),
        barraProgreso(madurez === null ? 0 : madurez / 5, `Madurez ${num(madurez)} de 5`, "progreso-madurez")
      )
    ),
    h(
      "div",
      { class: "tarjeta-eval-acciones" },
      h("a", { href, class: "boton boton-primario boton-sm", "aria-label": `Abrir ${item.nombre || "evaluación"}` }, "Abrir", ico("flecha", "icono icono-sm")),
      h("button", { type: "button", class: "boton-icono", title: "Duplicar", "aria-label": `Duplicar ${item.nombre}`, on: { click: () => duplicarEvaluacion(item) } }, ico("copiar")),
      h("button", { type: "button", class: "boton-icono", title: "Renombrar", "aria-label": `Renombrar ${item.nombre}`, on: { click: () => renombrarEvaluacion(item) } }, ico("lapiz")),
      h("button", { type: "button", class: "boton-icono", title: "Exportar JSON", "aria-label": `Exportar ${item.nombre} en JSON`, on: { click: () => descargar(api.urlJson(item.id)) } }, ico("bajar")),
      h("button", { type: "button", class: "boton-icono boton-icono-peligro", title: "Borrar", "aria-label": `Borrar ${item.nombre}`, on: { click: () => borrarEvaluacion(item) } }, ico("papelera"))
    )
  );
}

async function nuevaEvaluacion() {
  const nombre = h("input", { type: "text", required: true, maxlength: "200", autocomplete: "off", ".value": `Evaluación ${new Date().getFullYear()}` });
  const organizacion = h("input", { type: "text", maxlength: "200", autocomplete: "organization" });
  const evaluador = h("input", { type: "text", maxlength: "200", autocomplete: "name" });
  const fechaEv = h("input", { type: "date", ".value": hoyISO() });
  const campos = await dialogo({
    titulo: "Nueva evaluación",
    cuerpo: [
      campo("Nombre de la evaluación", nombre),
      campo("Organización", organizacion),
      campo("Evaluador/a", evaluador),
      campo("Fecha", fechaEv),
    ],
    botones: [
      { texto: "Cancelar", valor: "cancelar" },
      { texto: "Crear", valor: "crear", enviar: true, clase: "boton-primario" },
    ],
    alEnviar: () => ({
      nombre: nombre.value.trim() || "Evaluación sin nombre",
      organizacion: organizacion.value.trim(),
      evaluador: evaluador.value.trim(),
      fecha: fechaEv.value || hoyISO(),
    }),
  });
  if (!campos) return;
  try {
    const ev = await api.crear({ ...campos, notas_generales: "", respuestas: {} });
    toast("Evaluación creada.", "exito");
    ir(`#/e/${ev.id}`);
  } catch (e) {
    toast(e.message, "error");
  }
}

async function duplicarEvaluacion(item) {
  try {
    const ev = await api.obtener(item.id);
    const copia = { ...ev, nombre: `Copia de ${ev.nombre || "evaluación"}` };
    await api.importar(copia);
    toast("Evaluación duplicada.", "exito");
    await vistaLista();
  } catch (e) {
    toast(e.message, "error");
  }
}

async function renombrarEvaluacion(item) {
  const entrada = h("input", { type: "text", required: true, maxlength: "200", autocomplete: "off", ".value": item.nombre || "" });
  const nombre = await dialogo({
    titulo: "Renombrar evaluación",
    cuerpo: [campo("Nuevo nombre", entrada)],
    botones: [
      { texto: "Cancelar", valor: "cancelar" },
      { texto: "Guardar", valor: "guardar", enviar: true, clase: "boton-primario" },
    ],
    alEnviar: () => entrada.value.trim(),
  });
  if (!nombre || nombre === item.nombre) return;
  try {
    const ev = await api.obtener(item.id);
    ev.nombre = nombre;
    await api.guardar(ev);
    toast("Nombre actualizado.", "exito");
    await vistaLista();
  } catch (e) {
    toast(e.message, "error");
  }
}

async function borrarEvaluacion(item) {
  const ok = await confirmar(
    "Borrar evaluación",
    `¿Seguro que quieres borrar «${item.nombre || "Sin nombre"}»? Esta acción no se puede deshacer. Si lo necesitas, exporta antes una copia en JSON.`,
    "Borrar definitivamente",
    true
  );
  if (!ok) return;
  try {
    await api.borrar(item.id);
    toast("Evaluación borrada.", "exito");
    await vistaLista();
  } catch (e) {
    toast(e.message, "error");
  }
}

async function importarArchivo(entrada) {
  const archivo = entrada.files && entrada.files[0];
  entrada.value = "";
  if (!archivo) return;
  if (archivo.size > 5 * 1024 * 1024) {
    toast("El archivo supera el límite de 5 MB.", "error");
    return;
  }
  let datos;
  try {
    datos = JSON.parse(await archivo.text());
  } catch {
    toast("El archivo no contiene JSON válido.", "error");
    return;
  }
  if (!datos || typeof datos !== "object" || datos.formato !== "ciberevaluador/1") {
    toast("El archivo no es una evaluación exportada de CiberEvaluador (formato «ciberevaluador/1»).", "error");
    return;
  }
  try {
    const ev = await api.importar(datos);
    toast(`Evaluación «${ev.nombre || "importada"}» importada.`, "exito");
    ir(`#/e/${ev.id}`);
  } catch (e) {
    toast(e.message, "error");
  }
}

/* ==========================================================================
   Vista: panel (dashboard)
   ========================================================================== */

function vistaPanel() {
  const ev = estado.evaluacion;
  const r = recalcular();
  const dims = promediosDimensiones(estado.datos, ev.respuestas);
  const { respondidas, total } = r.progreso;

  const fraccion = total ? respondidas / total : 0;
  const kpiIg = GRUPOS_IG.map((g) => {
    const n = estado.datos.controles.reduce((acc, c) => acc + c.salvaguardas.filter((sg) => sg.ig.includes(g)).length, 0);
    return h(
      "article",
      { class: `kpi kpi-ig tarjeta-ig${g}` },
      h(
        "div",
        { class: "kpi-cuerpo" },
        h("h2", { class: "kpi-etiqueta" }, chipIg(g), h("span", { class: "visualmente-oculto" }, " Grupo de implementación " + g)),
        h("p", { class: "kpi-valor" }, pct(r.ig[String(g)])),
        h("p", { class: "kpi-detalle" }, DESCRIPCION_IG[g], h("span", { class: "kpi-detalle-n" }, ` · ${n} salvaguardas`))
      ),
      anillo(r.ig[String(g)], `Implementación IG${g}`)
    );
  });
  const kpis = h(
    "div",
    { class: "rejilla-kpi" },
    h(
      "article",
      { class: "kpi kpi-destacado" },
      h(
        "div",
        { class: "kpi-cuerpo" },
        h("h2", { class: "kpi-etiqueta" }, ico("escudo", "icono icono-sm"), "Madurez global"),
        h("p", { class: "kpi-valor" }, num(r.madurez), h("span", { class: "kpi-sufijo" }, " / 5")),
        barraProgreso((r.madurez || 0) / 5, `Madurez ${num(r.madurez)} de 5`),
        h("p", { class: "kpi-detalle" }, "Escala de 0 a 5")
      )
    ),
    h(
      "article",
      { class: "kpi" },
      h(
        "div",
        { class: "kpi-cuerpo" },
        h("h2", { class: "kpi-etiqueta" }, ico("ok", "icono icono-sm"), "Progreso"),
        h("p", { class: "kpi-valor" }, pct(fraccion)),
        barraProgreso(fraccion, `${respondidas} de ${total} salvaguardas respondidas`, "progreso-exito"),
        h("p", { class: "kpi-detalle" }, `${respondidas} de ${total} salvaguardas respondidas`)
      )
    ),
    kpiIg
  );

  // Primer control con salvaguardas pendientes: destino de «Continuar».
  const pendiente = estado.datos.controles.find((c) => {
    const p = progresoControl(c);
    return p.respondidas < p.total;
  });
  let accionPrincipal = null;
  if (respondidas === 0) {
    accionPrincipal = h("a", { class: "boton boton-primario", href: `#/e/${ev.id}/c/1` }, ico("play"), "Empezar por el control 1");
  } else if (pendiente) {
    accionPrincipal = h(
      "a",
      { class: "boton boton-primario", href: `#/e/${ev.id}/c/${pendiente.numero}`, title: `Primer control con salvaguardas pendientes: ${pendiente.numero}` },
      "Continuar en el control " + pendiente.numero,
      ico("flecha")
    );
  }

  const filasControles = (clave) =>
    estado.datos.controles.map((c) => ({
      numero: c.numero,
      titulo: c.titulo,
      valor: r.controles[String(c.numero)][clave],
      enlace: `#/e/${ev.id}/c/${c.numero}`,
    }));

  // Tabla de niveles (Level One … Five del original) con descripción y puntaje.
  const tablaNiveles = h(
    "table",
    { class: "tabla tabla-niveles" },
    h("caption", { class: "visualmente-oculto" }, "Niveles de madurez: descripción y puntaje"),
    h(
      "thead",
      {},
      h("tr", {}, h("th", { scope: "col" }, "Nivel"), h("th", { scope: "col" }, "Descripción"), h("th", { scope: "col", class: "num" }, "Puntaje (0–1)"))
    ),
    h(
      "tbody",
      {},
      NIVELES_MADUREZ.map((desc, i) =>
        h("tr", {}, h("th", { scope: "row" }, NOMBRES_NIVELES[i]), h("td", {}, desc), h("td", { class: "num" }, num(r.niveles[i])))
      )
    ),
    h(
      "tfoot",
      {},
      h("tr", { class: "fila-total" }, h("th", { scope: "row", colspan: "2" }, "Calificación de madurez*"), h("td", { class: "num" }, num(r.madurez)))
    )
  );

  const tablaAttack = h(
    "table",
    { class: "tabla tabla-attack" },
    h("caption", { class: "visualmente-oculto" }, "Cobertura frente a tácticas MITRE ATT&CK"),
    h("thead", {}, h("tr", {}, h("th", { scope: "col" }, "Táctica"), h("th", { scope: "col" }, "Preventiva"), h("th", { scope: "col" }, "Detectiva"))),
    h(
      "tbody",
      {},
      r.attack.map((t) =>
        h(
          "tr",
          {},
          h("th", { scope: "row" }, t.tactica),
          h("td", {}, chipNivel(t.nivel_preventiva, t.preventiva)),
          h("td", {}, chipNivel(t.nivel_detectiva, t.detectiva))
        )
      )
    )
  );

  reemplazar(
    $("contenido"),
    h(
      "section",
      { class: "vista vista-panel" },
      h(
        "header",
        { class: "cabecera-vista" },
        h(
          "div",
          {},
          h("p", { class: "antetitulo" }, "Panel de la evaluación"),
          h("h1", {}, ev.nombre || "Sin nombre"),
          h(
            "p",
            { class: "subtitulo" },
            [ev.organizacion, ev.evaluador, ev.fecha ? fecha(ev.fecha) : null].filter(Boolean).join(" · ")
          )
        ),
        h(
          "div",
          { class: "cabecera-acciones" },
          h(
            "button",
            { type: "button", class: "boton boton-secundario", on: { click: () => descargar(api.urlExcel(ev.id)) } },
            ico("tabla"),
            "Exportar a Excel"
          ),
          accionPrincipal
        )
      ),
      kpis,
      h(
        "div",
        { class: "rejilla-panel" },
        h(
          "article",
          { class: "tarjeta tarjeta-madurez" },
          h("h2", { class: "tarjeta-titulo" }, "Madurez global"),
          h(
            "div",
            { class: "madurez-contenido" },
            h("div", { class: "madurez-medidor" }, medidorMadurez(r.madurez)),
            h("div", { class: "madurez-niveles" }, barrasNiveles(NIVELES_MADUREZ.map((etiqueta, i) => ({ etiqueta, valor: r.niveles[i] }))))
          ),
          h("div", { class: "tabla-desplazable" }, tablaNiveles),
          h("p", { class: "nota" }, `*${NOTA_MADUREZ} Es la suma de los cinco niveles; cada nivel vale de 0 a 1.`)
        ),
        h(
          "article",
          { class: "tarjeta" },
          h("h2", { class: "tarjeta-titulo" }, "Puntajes por grupo de implementación"),
          barrasDimensiones(
            GRUPOS_IG.map((g) => ({ etiqueta: `IG${g}`, valor: r.ig[String(g)] })),
            "Puntajes por grupo de implementación",
            "grafico-ig"
          ),
          h("p", { class: "nota" }, "Promedio del grado de «Control implementado» de las salvaguardas de cada grupo, por control.")
        ),
        h(
          "article",
          { class: "tarjeta" },
          h("h2", { class: "tarjeta-titulo" }, "Madurez por dimensión"),
          barrasDimensiones(DIMENSIONES.map((d) => ({ etiqueta: NOMBRES_DIMENSION_CORTOS[d], valor: dims[d] }))),
          h("p", { class: "nota" }, "Promedio de todas las salvaguardas; se excluyen las dimensiones «No aplica».")
        ),
        h(
          "article",
          { class: "tarjeta tarjeta-ancha" },
          h("h2", { class: "tarjeta-titulo" }, "Implementación por control (% implementado)"),
          h(
            "p",
            { class: "nota" },
            "Promedio de la dimensión «Control implementado» de cada control, como el gráfico «Implementation Percentage by Control» del original. Selecciona una columna para abrir el control."
          ),
          h(
            "div",
            { class: "grafico-contenedor" },
            barrasControles(filasControles("implementado"), {
              titulo: "Implementación por control (% implementado)",
              serie: "control implementado",
              clase: "grafico-implementado",
            })
          )
        ),
        h(
          "article",
          { class: "tarjeta tarjeta-ancha" },
          h("h2", { class: "tarjeta-titulo" }, "Riesgo cubierto por control (total de las 4 dimensiones)"),
          h("p", { class: "nota" }, "Promedio de política, implementación, automatización y reporte. Las líneas marcan los umbrales 25 % y 75 %."),
          h(
            "div",
            { class: "grafico-contenedor" },
            barrasControles(filasControles("total"), { titulo: "Riesgo cubierto por control", serie: "riesgo cubierto" })
          )
        ),
        h(
          "article",
          { class: "tarjeta" },
          h("h2", { class: "tarjeta-titulo" }, "Cobertura frente a MITRE ATT&CK®"),
          h("div", { class: "tabla-desplazable" }, tablaAttack),
          h(
            "p",
            { class: "nota" },
            "Baja ≤ 25 % · Moderada ≤ 75 % · Alta > 75 %. Basada en el grado de implementación de los controles asociados a cada táctica."
          )
        ),
        formularioDatos()
      )
    )
  );
}

/** Formulario con los datos generales de la evaluación (autoguardado). */
function formularioDatos() {
  const ev = estado.evaluacion;
  const enlazar = (clave, control, alCambiar) => {
    control.value = ev[clave] || "";
    control.addEventListener("input", () => {
      ev[clave] = control.value;
      if (alCambiar) alCambiar();
      programarGuardado();
    });
    return control;
  };
  const nombre = enlazar("nombre", h("input", { type: "text", maxlength: "200", autocomplete: "off" }), () => {
    $("titulo-evaluacion").textContent = ev.nombre || "Sin nombre";
  });
  return h(
    "article",
    { class: "tarjeta tarjeta-datos" },
    h("h2", { class: "tarjeta-titulo" }, "Datos de la evaluación"),
    h(
      "div",
      { class: "rejilla-campos" },
      campo("Nombre", nombre),
      campo("Organización", enlazar("organizacion", h("input", { type: "text", maxlength: "200" }))),
      campo("Evaluador/a", enlazar("evaluador", h("input", { type: "text", maxlength: "200" }))),
      campo("Fecha", enlazar("fecha", h("input", { type: "date" }))),
      h(
        "div",
        { class: "campo campo-ancho" },
        campo("Notas generales", enlazar("notas_generales", h("textarea", { rows: "4", maxlength: "20000" })))
      )
    ),
    h("p", { class: "nota" }, `Creada: ${fecha(ev.creada, true)}. Los cambios se guardan automáticamente.`)
  );
}

/* ==========================================================================
   Vista: salvaguardas (un control o todas)
   ========================================================================== */

function vistaSalvaguardas(numero) {
  const ev = estado.evaluacion;
  const control = numero === null ? null : estado.datos.controles.find((c) => c.numero === numero);
  if (numero !== null && !control) {
    toast("Ese control no existe.", "error");
    ir(`#/e/${ev.id}`);
    return;
  }
  recalcular();

  const resumen = h("div", { class: "resumen-control" });
  const lista = h("div", { class: "lista-salvaguardas" });
  const contadorFiltro = h("p", { class: "contador-filtro", role: "status", "aria-live": "polite" });
  estado.refs = { resumen, lista, contadorFiltro, control };

  let cabecera;
  if (control) {
    const total = estado.datos.controles.length;
    const anterior = control.numero > 1 ? control.numero - 1 : null;
    const siguiente = control.numero < total ? control.numero + 1 : null;
    cabecera = h(
      "header",
      { class: "cabecera-vista cabecera-control" },
      h(
        "div",
        {},
        h("p", { class: "antetitulo" }, `Control ${control.numero} de ${total}`),
        h("h1", { lang: "en" }, control.titulo),
        control.resumen_es ? h("p", { class: "control-resumen" }, control.resumen_es) : null
      ),
      h(
        "nav",
        { class: "nav-controles", "aria-label": "Controles anterior y siguiente" },
        anterior
          ? h("a", { class: "boton boton-secundario boton-sm", href: `#/e/${ev.id}/c/${anterior}`, title: "Control anterior (k)" }, ico("volver"), `Control ${anterior}`)
          : h("a", { class: "boton boton-secundario boton-sm", href: `#/e/${ev.id}`, title: "Volver al panel" }, ico("panel"), "Panel"),
        siguiente
          ? h("a", { class: "boton boton-secundario boton-sm", href: `#/e/${ev.id}/c/${siguiente}`, title: "Control siguiente (j)" }, `Control ${siguiente}`, ico("siguiente"))
          : h("a", { class: "boton boton-secundario boton-sm", href: `#/e/${ev.id}`, title: "Ir al panel" }, "Ver panel", ico("siguiente"))
      )
    );
  } else {
    cabecera = h(
      "header",
      { class: "cabecera-vista" },
      h(
        "div",
        {},
        h("p", { class: "antetitulo" }, "18 controles · 153 salvaguardas"),
        h("h1", {}, "Todas las salvaguardas"),
        h("p", { class: "subtitulo" }, "Busca y filtra en toda la evaluación.")
      )
    );
  }

  reemplazar(
    $("contenido"),
    h(
      "section",
      { class: "vista vista-salvaguardas" },
      cabecera,
      control ? resumen : null,
      barraFiltros(),
      contadorFiltro,
      lista,
      control ? navegacionInferior(control) : null
    )
  );
  if (control) pintarResumenControl();
  pintarSalvaguardas();
}

/** Tarjetas grandes «Anterior / Siguiente» al final de la lista de un control. */
function navegacionInferior(control) {
  const ev = estado.evaluacion;
  const total = estado.datos.controles.length;
  const anterior = estado.controlesPorNumero.get(control.numero - 1);
  const siguiente = estado.controlesPorNumero.get(control.numero + 1);
  const tarjeta = (destino, clase, etiqueta, titulo, iconoAntes, iconoDespues, lang) =>
    h(
      "a",
      { class: "nav-tarjeta " + clase, href: destino },
      iconoAntes ? ico(iconoAntes) : null,
      h("span", { class: "nav-tarjeta-texto" }, h("span", { class: "nav-tarjeta-etiqueta" }, etiqueta), h("span", { class: "nav-tarjeta-titulo", lang }, titulo)),
      iconoDespues ? ico(iconoDespues) : null
    );
  return h(
    "nav",
    { class: "nav-inferior", "aria-label": "Continuar con otro control" },
    anterior
      ? tarjeta(`#/e/${ev.id}/c/${anterior.numero}`, "nav-anterior", `Anterior · control ${anterior.numero}`, anterior.titulo, "volver", null, "en")
      : tarjeta(`#/e/${ev.id}`, "nav-anterior", "Volver", "Panel de la evaluación", "panel", null),
    siguiente
      ? tarjeta(`#/e/${ev.id}/c/${siguiente.numero}`, "nav-siguiente", `Siguiente · control ${siguiente.numero} de ${total}`, siguiente.titulo, null, "flecha", "en")
      : tarjeta(`#/e/${ev.id}`, "nav-siguiente", "Has llegado al último control", "Ver resultados en el panel", null, "grafico")
  );
}

/** Resumen superior de un control: riesgo cubierto/aceptado, IG y dimensiones. */
function pintarResumenControl() {
  const { resumen, control } = estado.refs;
  if (!resumen || !control) return;
  const rc = estado.resultado.controles[String(control.numero)];
  const p = progresoControl(control);
  const aceptado = riesgoAceptado(rc.total);
  const metrica = (etiqueta, valor, clase = "") =>
    h("div", { class: "metrica " + clase }, h("span", { class: "metrica-etiqueta" }, etiqueta), h("span", { class: "metrica-valor" }, valor));

  reemplazar(
    resumen,
    h(
      "div",
      { class: "resumen-principal" },
      h(
        "figure",
        { class: "anillo-control" },
        anilloRiesgo(rc.total, `Implementación total del control ${control.numero}`),
        h(
          "figcaption",
          { class: "leyenda-anillo" },
          h("span", { class: "leyenda-item" }, h("span", { class: "muestra muestra-cubierto", "aria-hidden": "true" }), "Cubierto"),
          h("span", { class: "leyenda-item" }, h("span", { class: "muestra muestra-aceptado", "aria-hidden": "true" }), "Aceptado")
        )
      ),
      metrica("Riesgo cubierto (total)", pct(rc.total), "metrica-destacada"),
      metrica("Riesgo aceptado", pct(aceptado)),
      metrica("Respondidas", `${p.respondidas}/${p.total}`)
    ),
    h(
      "div",
      { class: "resumen-ig" },
      GRUPOS_IG.map((g) =>
        h(
          "div",
          { class: "metrica metrica-ig" + (rc.ig[String(g)] === null ? " sin-datos" : ""), title: `Grupo de implementación ${g} completado (control implementado)` },
          chipIg(g),
          h("span", { class: "metrica-valor" }, rc.ig[String(g)] === null ? "No aplica" : pct(rc.ig[String(g)]))
        )
      )
    ),
    h(
      "div",
      { class: "resumen-dims" },
      [
        ["politicas", "Todas las políticas aprobadas"],
        ["implementado", "Todos los controles implementados"],
        ["automatizado", "Todos los controles automatizados"],
        ["reportado", "Todos los controles reportados"],
      ].map(([clave, etiqueta]) =>
        h(
          "div",
          { class: "dim-mini" },
          h("span", { class: "dim-mini-cabecera" }, h("span", {}, etiqueta), h("strong", {}, rc[clave] === null ? "No aplica" : pct(rc[clave]))),
          barraProgreso(rc[clave] || 0, `${etiqueta}: ${rc[clave] === null ? "No aplica" : pct(rc[clave])}`)
        )
      )
    ),
    leyendaColores()
  );
}

/** Barra de filtros: IG, función NIST, texto y solo pendientes. */
function barraFiltros() {
  const f = estado.filtros;
  const nombreGrupo = "filtro-ig-" + Date.now();
  const opcionesIg = [
    ["todas", "Todas"],
    ["1", "IG1"],
    ["2", "IG2"],
    ["3", "IG3"],
  ];
  const segmentado = h(
    "fieldset",
    { class: "segmentado" },
    h("legend", { class: "visualmente-oculto" }, "Grupo de implementación"),
    opcionesIg.map(([valor, texto]) => {
      const id = `${nombreGrupo}-${valor}`;
      return h(
        "span",
        { class: "segmento" },
        h("input", {
          type: "radio",
          name: nombreGrupo,
          id,
          value: valor,
          ".checked": f.ig === valor,
          on: { change: () => { f.ig = valor; pintarSalvaguardas(); } },
        }),
        h("label", { for: id }, texto)
      );
    })
  );

  const selectNist = h(
    "select",
    { id: "filtro-nist", on: { change: (e) => { f.nist = e.target.value; pintarSalvaguardas(); } } },
    h("option", { value: "todas" }, "Todas las funciones"),
    ORDEN_NIST.map((n) => h("option", { value: n }, traducirNist(n)))
  );
  selectNist.value = f.nist;

  let temporizador = null;
  const busqueda = h("input", {
    type: "search",
    id: "filtro-texto",
    placeholder: "Buscar id, texto o sensor…",
    autocomplete: "off",
    spellcheck: "false",
    ".value": f.texto,
    "aria-keyshortcuts": "/",
    on: {
      input: (e) => {
        clearTimeout(temporizador);
        temporizador = setTimeout(() => { f.texto = e.target.value; pintarSalvaguardas(); }, 150);
      },
      keydown: (e) => {
        if (e.key === "Escape" && e.target.value) {
          e.preventDefault();
          e.stopPropagation();
          e.target.value = "";
          f.texto = "";
          pintarSalvaguardas();
        }
      },
    },
  });

  const pendientes = h("input", {
    type: "checkbox",
    id: "filtro-pendientes",
    class: "interruptor",
    ".checked": f.pendientes,
    on: { change: (e) => { f.pendientes = e.target.checked; pintarSalvaguardas(); } },
  });

  return h(
    "div",
    { class: "barra-filtros", role: "search", "aria-label": "Filtros de salvaguardas" },
    h("div", { class: "filtro filtro-busqueda" }, h("label", { for: "filtro-texto", class: "visualmente-oculto" }, "Buscar salvaguardas"), ico("buscar", "icono icono-busqueda"), busqueda, h("kbd", { class: "tecla-pista", "aria-hidden": "true" }, "/")),
    segmentado,
    h("div", { class: "filtro" }, h("label", { for: "filtro-nist", class: "visualmente-oculto" }, "Función NIST"), selectNist),
    h("div", { class: "filtro filtro-check" }, pendientes, h("label", { for: "filtro-pendientes" }, "Solo pendientes"))
  );
}

/** Normaliza texto para búsqueda (minúsculas y sin acentos). */
function normalizar(t) {
  return String(t || "")
    .toLowerCase()
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "");
}

function cumpleFiltros(sg, control) {
  const f = estado.filtros;
  if (f.ig !== "todas" && !sg.ig.includes(Number(f.ig))) return false;
  if (f.nist !== "todas" && sg.nist_csf !== f.nist) return false;
  if (f.pendientes && estaRespondida(sg, respuestaDe(sg.id))) return false;
  const q = normalizar(f.texto).trim();
  if (q) {
    const r = respuestaDe(sg.id);
    const pajar = normalizar(
      [sg.id, sg.texto, sg.resumen_es, control.resumen_es, sg.sensor, traducirSensor(sg.sensor), traducirNist(sg.nist_csf), control.titulo, r && r.notas].join(" ")
    );
    if (!q.split(/\s+/).every((p) => pajar.includes(p))) return false;
  }
  return true;
}

function pintarSalvaguardas() {
  const { lista, contadorFiltro, control } = estado.refs;
  if (!lista) return;
  const controles = control ? [control] : estado.datos.controles;
  const fragmento = document.createDocumentFragment();
  let visibles = 0;
  let total = 0;
  for (const c of controles) {
    const tarjetas = [];
    for (const sg of c.salvaguardas) {
      total += 1;
      if (!cumpleFiltros(sg, c)) continue;
      tarjetas.push(tarjetaSalvaguarda(sg, c));
    }
    visibles += tarjetas.length;
    if (!tarjetas.length) continue;
    if (!control) {
      fragmento.appendChild(
        h(
          "h2",
          { class: "grupo-control" },
          h("a", { href: `#/e/${estado.evaluacion.id}/c/${c.numero}` }, h("span", { class: "grupo-control-numero" }, String(c.numero)), h("span", { lang: "en" }, c.titulo))
        )
      );
    }
    for (const t of tarjetas) fragmento.appendChild(t);
  }
  const filtrosActivos =
    estado.filtros.ig !== "todas" || estado.filtros.nist !== "todas" || estado.filtros.texto.trim() || estado.filtros.pendientes;
  contadorFiltro.textContent = filtrosActivos
    ? `Mostrando ${visibles} de ${total} salvaguardas`
    : `${total} salvaguardas`;

  if (!visibles) {
    reemplazar(
      lista,
      h(
        "div",
        { class: "estado-vacio estado-vacio-compacto" },
        ilustracionVacio(),
        h("h2", {}, estado.filtros.pendientes && !estado.filtros.texto ? "¡No quedan salvaguardas pendientes!" : "Ninguna salvaguarda coincide"),
        h("p", {}, "Prueba a cambiar o limpiar los filtros."),
        h("button", { type: "button", class: "boton boton-secundario", on: { click: limpiarFiltros } }, "Limpiar filtros")
      )
    );
    return;
  }
  reemplazar(lista, fragmento);
}

function limpiarFiltros() {
  estado.filtros = { ig: "todas", nist: "todas", texto: "", pendientes: false };
  const ruta = estado.ruta;
  if (ruta.vista === "control") vistaSalvaguardas(ruta.numero);
  else if (ruta.vista === "todas") vistaSalvaguardas(null);
}

/** Tarjeta de una salvaguarda con sus 4 selectores, notas y "Revisada". */
function tarjetaSalvaguarda(sg, control) {
  const r = respuestaDe(sg.id);
  const idBase = "sg-" + sg.id.replace(/\./g, "-");
  const puntuacion = h("span", { class: "sg-puntuacion" });
  const tarjeta = h("article", { class: "tarjeta tarjeta-salvaguarda", id: idBase, "aria-labelledby": idBase + "-titulo" });

  const actualizarTarjeta = () => {
    const respondida = estaRespondida(sg, respuestaDe(sg.id));
    tarjeta.dataset.estado = respondida ? "respondida" : "pendiente";
    const p = puntajeSalvaguarda(sg);
    puntuacion.textContent = pct(p);
    puntuacion.title = `Puntuación media de la salvaguarda: ${pct(p)}`;
  };

  const selectores = DIMENSIONES.map((dim) => {
    const id = `${idBase}-${dim}`;
    const puntajeDim = h("span", { class: "dim-puntaje" });
    const pintarPuntaje = (indice) => {
      puntajeDim.textContent = indice === null ? "excluida" : num(indice * 0.25);
      puntajeDim.title = indice === null ? "No aplica: se excluye de los promedios" : `Puntaje de la respuesta (0–1): ${num(indice * 0.25)}`;
    };
    const idEtiqueta = `${id}-etiqueta`;
    const idTexto = `${id}-texto`;
    const textoOpcion = h("p", { class: "escala-texto", id: idTexto });
    let control;
    if (!sg.aplica[dim]) {
      control = h(
        "div",
        { class: "escala escala-no-aplica", role: "group", "aria-labelledby": idEtiqueta, "aria-describedby": idTexto },
        h("span", { class: "escala-no-aplica-texto" }, "No aplica")
      );
      textoOpcion.textContent = "Excluida de todos los promedios";
      pintarPuntaje(null);
    } else {
      const valor = indiceValido(r && r[dim]);
      const pintarTexto = (i) => {
        textoOpcion.textContent = ESCALAS[dim][i];
        textoOpcion.dataset.valor = String(i);
      };
      control = escalaRespuesta({
        idEtiqueta,
        idTexto,
        opciones: ESCALAS[dim],
        valor,
        alCambiar: (i) => {
          const resp = asegurarRespuesta(sg.id);
          resp[dim] = indiceValido(i);
          pintarPuntaje(resp[dim]);
          pintarTexto(resp[dim]);
          alCambiarRespuesta(actualizarTarjeta);
        },
      });
      pintarTexto(valor);
      pintarPuntaje(valor);
    }
    return h(
      "div",
      { class: "dim" + (sg.aplica[dim] ? "" : " dim-no-aplica") },
      h("div", { class: "dim-cabecera" }, h("span", { class: "dim-nombre", id: idEtiqueta }, NOMBRES_DIMENSION[dim]), ayuda(dim), puntajeDim),
      control,
      textoOpcion
    );
  });

  const notas = h("textarea", { id: idBase + "-notas", rows: "3", maxlength: "10000", placeholder: "Evidencias, responsables, próximos pasos…", ".value": (r && r.notas) || "" });
  notas.addEventListener("input", () => {
    asegurarRespuesta(sg.id).notas = notas.value;
    programarGuardado();
  });
  const detalles = h(
    "details",
    { class: "sg-notas", ".open": !!(r && r.notas) },
    h("summary", {}, "Notas"),
    h("label", { for: notas.id, class: "visualmente-oculto" }, `Notas de la salvaguarda ${sg.id}`),
    notas
  );

  const revisada = h("input", { type: "checkbox", class: "interruptor", id: idBase + "-revisada", ".checked": !!(r && r.revisada) });
  revisada.addEventListener("change", () => {
    asegurarRespuesta(sg.id).revisada = revisada.checked;
    alCambiarRespuesta(actualizarTarjeta);
  });

  tarjeta.append(
    h(
      "header",
      { class: "sg-cabecera" },
      h("h3", { class: "sg-id", id: idBase + "-titulo" }, h("span", { class: "visualmente-oculto" }, "Salvaguarda "), sg.id),
      h("div", { class: "sg-chips" }, sg.ig.map(chipIg), ayuda("ig"), chipNist(sg.nist_csf), ayuda("nist")),
      puntuacion
    ),
    sg.resumen_es
      ? h("p", { class: "sg-resumen" }, h("span", { class: "sg-etiqueta-idioma" }, "Resumen en español"), sg.resumen_es)
      : null,
    h(
      "p",
      { class: sg.resumen_es ? "sg-texto sg-texto-original" : "sg-texto" },
      sg.resumen_es ? h("span", { class: "sg-etiqueta-idioma" }, "Texto original CIS (inglés)") : null,
      h("span", { lang: "en" }, sg.texto)
    ),
    h(
      "p",
      { class: "sg-sensor" },
      h("span", { class: "etiqueta-suave" }, "Sensor o línea base: "),
      h("span", { title: sg.sensor }, traducirSensor(sg.sensor)),
      ayuda("sensor")
    ),
    h("div", { class: "sg-dimensiones" }, selectores),
    h("div", { class: "sg-pie" }, detalles, h("div", { class: "sg-revisada" }, revisada, h("label", { for: revisada.id }, "Revisada")))
  );
  actualizarTarjeta();
  return tarjeta;
}

/** Recalcula indicadores tras un cambio de respuesta y programa el guardado. */
function alCambiarRespuesta(actualizarTarjeta) {
  recalcular();
  actualizarTarjeta();
  actualizarLateral();
  pintarResumenControl();
  programarGuardado();
}

/* ==========================================================================
   Vista: acerca de / créditos y licencias
   ========================================================================== */

async function vistaAcerca() {
  if (!estado.info) {
    try {
      estado.info = await api.info();
    } catch {
      estado.info = null;
    }
  }
  const enlace = (url, texto) => h("a", { href: url, target: "_blank", rel: "noopener noreferrer" }, texto || url);
  const info = estado.info;
  const filasLicencias = [
    [
      "Texto de las salvaguardas y títulos de los 18 controles",
      "Center for Internet Security® (CIS Critical Security Controls® v8)",
      enlace("https://creativecommons.org/licenses/by-nc-nd/4.0/", "CC BY-NC-ND 4.0"),
      "Se muestran tal cual, en inglés, sin modificar ni traducir. Uso no comercial. Los resúmenes en español que los acompañan son orientativos, redactados por CiberEvaluador; no son una traducción oficial.",
    ],
    [
      "Metodología, escalas, «Sensor o línea base», niveles de madurez y mapeo ATT&CK",
      "AuditScripts (CIS Controls Initial Assessment Tool v8.0a)",
      enlace("https://creativecommons.org/licenses/by-sa/4.0/", "CC BY-SA 4.0"),
      "Traducido y adaptado al español; lo derivado se comparte con licencia compatible.",
    ],
    [
      "Nombres de tácticas",
      "MITRE ATT&CK®",
      enlace("https://attack.mitre.org/resources/legal-and-branding/terms-of-use/", "Términos de uso de MITRE"),
      "Traducidos al español. MITRE ATT&CK® es marca registrada de The MITRE Corporation.",
    ],
    [
      "Código de esta aplicación",
      "Colaboradores de CiberEvaluador",
      enlace("https://www.gnu.org/licenses/gpl-3.0.html", "GPL-3.0-or-later"),
      "Software libre. La GPLv3 es compatible unidireccionalmente con CC BY-SA 4.0.",
    ],
  ];

  reemplazar(
    $("contenido"),
    h(
      "section",
      { class: "vista vista-acerca" },
      h(
        "header",
        { class: "cabecera-vista" },
        h(
          "div",
          {},
          h("p", { class: "antetitulo" }, "CiberEvaluador" + (info && info.version ? ` · versión ${info.version}` : "")),
          h("h1", {}, "Acerca de / Créditos y licencias")
        ),
        h("a", { class: "boton boton-fantasma", href: estado.evaluacion ? `#/e/${estado.evaluacion.id}` : "#/" }, ico("volver"), "Volver")
      ),
      h("p", { class: "aviso aviso-legal" }, ico("escudo"), h("strong", {}, LEYENDA_NO_AFILIACION)),
      h(
        "article",
        { class: "tarjeta prosa" },
        h("h2", {}, "¿Qué es CiberEvaluador?"),
        h(
          "p",
          {},
          "Una herramienta local para autoevaluar la madurez de ciberseguridad de una organización con base en los ",
          h("span", { lang: "en" }, "CIS Critical Security Controls® v8"),
          ". Reproduce la metodología de la hoja de cálculo ",
          h("span", { lang: "en" }, "AuditScripts CIS Controls Initial Assessment Tool v8.0a"),
          ": cada salvaguarda se valora en cuatro dimensiones (política, implementación, automatización y reporte al negocio) con una escala de 0 a 4."
        ),
        h(
          "p",
          {},
          "Privacidad: todo funciona en este equipo (127.0.0.1) y sin conexión a Internet. Las evaluaciones se guardan como archivos JSON",
          info && info.carpeta_datos ? [" en ", h("code", {}, info.carpeta_datos)] : null,
          "."
        )
      ),
      h(
        "article",
        { class: "tarjeta prosa" },
        h("h2", {}, "Créditos y licencias"),
        h(
          "div",
          { class: "tabla-desplazable" },
          h(
            "table",
            { class: "tabla tabla-licencias" },
            h("thead", {}, h("tr", {}, h("th", { scope: "col" }, "Material"), h("th", { scope: "col" }, "Autoría"), h("th", { scope: "col" }, "Licencia"), h("th", { scope: "col" }, "Cómo se usa"))),
            h("tbody", {}, filasLicencias.map((f) => h("tr", {}, h("th", { scope: "row" }, f[0]), h("td", {}, f[1]), h("td", {}, f[2]), h("td", {}, f[3]))))
          )
        ),
        h(
          "p",
          {},
          "CIS®, CIS Controls® y CIS Critical Security Controls® son marcas registradas del Center for Internet Security, Inc. ",
          "Esta aplicación no usa logotipos de CIS ni de AuditScripts."
        ),
        h("h3", {}, "Enlaces"),
        h(
          "ul",
          { class: "lista-enlaces" },
          h("li", {}, "CIS Critical Security Controls: ", enlace("https://www.cisecurity.org/controls")),
          h("li", {}, "AuditScripts: ", enlace("https://www.auditscripts.com/")),
          h("li", {}, "MITRE ATT&CK®: ", enlace("https://attack.mitre.org/")),
          h("li", {}, "Licencia CC BY-SA 4.0: ", enlace("https://creativecommons.org/licenses/by-sa/4.0/")),
          h("li", {}, "Licencia CC BY-NC-ND 4.0: ", enlace("https://creativecommons.org/licenses/by-nc-nd/4.0/"))
        )
      ),
      h(
        "article",
        { class: "tarjeta prosa" },
        h("h2", {}, "Metodología de puntuación"),
        h(
          "ul",
          {},
          h("li", {}, "Cada respuesta vale índice × 0,25 (de 0 a 1). Las dimensiones «No aplica» se excluyen de todos los promedios."),
          h("li", {}, "Riesgo cubierto de un control = promedio de sus cuatro dimensiones; riesgo aceptado = 1 − riesgo cubierto."),
          h("li", {}, "IG1, IG2 e IG3 = promedio del grado de implementación de las salvaguardas de cada grupo."),
          h("li", {}, "Madurez (0–5) = suma de cinco niveles: políticas, controles 1–5 implementados, resto de controles implementados, automatización y reporte."),
          h("li", {}, "Cobertura ATT&CK = promedio de la implementación de los controles preventivos y detectivos asociados a cada táctica.")
        )
      ),
      h("article", { class: "tarjeta prosa" }, h("h2", {}, "Atajos de teclado"), tablaAtajos())
    )
  );
}

/* ==========================================================================
   Vista: instrucciones (hojas «ReadMe» y «Values» del original, traducidas)
   ========================================================================== */

function vistaInstrucciones() {
  const volver = estado.evaluacion ? `#/e/${estado.evaluacion.id}` : "#/";
  const calculos = [
    "Promedio de «Política definida» de las 153 salvaguardas.",
    "Promedio de «Control implementado» de las salvaguardas de los controles 1 a 5.",
    "Promedio de «Control implementado» de las salvaguardas de los controles 6 a 18 (igual que el original).",
    "Promedio de «Automatizado» de todas las salvaguardas donde aplica.",
    "Promedio de «Reportado» de todas las salvaguardas donde aplica.",
  ];
  const tablaEscalas = h(
    "table",
    { class: "tabla tabla-escalas" },
    h("caption", {}, "Opciones de cada selector, su puntaje y su color"),
    h(
      "thead",
      {},
      h(
        "tr",
        {},
        h("th", { scope: "col" }, "Índice"),
        DIMENSIONES.map((d) => h("th", { scope: "col" }, NOMBRES_DIMENSION[d])),
        h("th", { scope: "col", class: "num" }, "Puntaje")
      )
    ),
    h(
      "tbody",
      {},
      [0, 1, 2, 3, 4].map((i) =>
        h(
          "tr",
          {},
          h("th", { scope: "row" }, h("span", { class: "muestra-color", dataset: { valor: String(i) }, "aria-hidden": "true" }), ` ${i} · ${NOMBRES_COLORES[i]}`),
          DIMENSIONES.map((d) => h("td", { class: "celda-respuesta", dataset: { valor: String(i) } }, ESCALAS[d][i])),
          h("td", { class: "num" }, num(i * 0.25))
        )
      )
    )
  );

  reemplazar(
    $("contenido"),
    h(
      "section",
      { class: "vista vista-instrucciones" },
      h(
        "header",
        { class: "cabecera-vista" },
        h(
          "div",
          {},
          h("p", { class: "antetitulo", lang: "en" }, HERRAMIENTA_ORIGINAL),
          h("h1", {}, "Instrucciones"),
          h("p", { class: "subtitulo" }, "Léelas primero: qué mide la herramienta, cómo se usa y qué significa cada campo.")
        ),
        h(
          "div",
          { class: "cabecera-acciones" },
          h("a", { class: "boton boton-fantasma", href: volver }, ico("volver"), "Volver"),
          h("button", { type: "button", class: "boton boton-secundario", on: { click: mostrarRecorrido } }, ico("play"), "Recorrido rápido")
        )
      ),
      h(
        "article",
        { class: "tarjeta prosa" },
        h("h2", {}, "Propósito y uso"),
        INSTRUCCIONES_PROPOSITO.map((parrafo) => h("p", {}, parrafo))
      ),
      h(
        "article",
        { class: "tarjeta prosa" },
        h("h2", {}, "Cómo se usa CiberEvaluador"),
        h(
          "ol",
          {},
          h("li", {}, "Crea una evaluación en la pantalla inicial (o importa una exportada en JSON)."),
          h("li", {}, "Recorre los controles 1 a 18 desde la barra lateral. Cada salvaguarda tiene cuatro selectores: política, implementación, automatización y reporte al negocio."),
          h("li", {}, "Elige la opción que mejor describa la situación actual. Por defecto todas valen 0 («Sin política», «No implementado»…), igual que la hoja original."),
          h("li", {}, "Las dimensiones marcadas «No aplica» no se pueden editar y se excluyen de todos los promedios."),
          h("li", {}, "El panel calcula automáticamente la madurez (0–5), los grupos de implementación, la implementación por control y la cobertura frente a MITRE ATT&CK®."),
          h("li", {}, "Los cambios se guardan solos. Puedes exportar a PDF, a Excel (con gráficos), a JSON o imprimir un informe.")
        ),
        h("p", { class: "nota" }, "Junto a cada campo verás un botón «?» con su definición breve.")
      ),
      h(
        "article",
        { class: "tarjeta prosa" },
        h("h2", {}, "Definición de los campos"),
        h(
          "dl",
          { class: "lista-definiciones" },
          ORDEN_CAMPOS.map((clave) => {
            const d = DEFINICIONES_CAMPOS[clave];
            return h(
              "div",
              {},
              h("dt", {}, d.campo, " ", h("span", { class: "campo-original", lang: "en" }, `(${d.original})`)),
              h("dd", {}, d.definicion)
            );
          })
        )
      ),
      h(
        "article",
        { class: "tarjeta prosa" },
        h("h2", {}, "Escalas de respuesta"),
        h("p", {}, "Cada respuesta vale índice × 0,25 (de 0 a 1). El color de la opción elegida sigue la misma semántica que la hoja original: de rojo (0) a verde (4)."),
        h("div", { class: "tabla-desplazable" }, tablaEscalas)
      ),
      h(
        "article",
        { class: "tarjeta prosa" },
        h("h2", {}, "Niveles de madurez"),
        h(
          "div",
          { class: "tabla-desplazable" },
          h(
            "table",
            { class: "tabla" },
            h("thead", {}, h("tr", {}, h("th", { scope: "col" }, "Nivel"), h("th", { scope: "col" }, "Descripción"), h("th", { scope: "col" }, "Cálculo (0–1)"))),
            h(
              "tbody",
              {},
              NIVELES_MADUREZ.map((desc, i) => h("tr", {}, h("th", { scope: "row" }, NOMBRES_NIVELES[i]), h("td", {}, desc), h("td", {}, calculos[i])))
            )
          )
        ),
        h("p", {}, `Calificación de madurez = suma de los cinco niveles. ${NOTA_MADUREZ}`),
        h("p", {}, "Cobertura ATT&CK: Baja ≤ 25 % · Moderada ≤ 75 % · Alta > 75 % (promedio del % implementado de los controles asociados a cada táctica).")
      ),
      h(
        "p",
        { class: "nota" },
        "Instrucciones traducidas y adaptadas de la hoja «ReadMe» de AuditScripts, licencia ",
        h("a", { href: "https://creativecommons.org/licenses/by-sa/4.0/", target: "_blank", rel: "noopener noreferrer" }, "CC BY-SA 4.0"),
        ". ",
        h("a", { href: "#/acerca" }, "Créditos y licencias")
      )
    )
  );
}

/* ==========================================================================
   Atajos de teclado
   ========================================================================== */

const ATAJOS = [
  ["/", "Buscar salvaguardas"],
  ["j", "Control siguiente"],
  ["k", "Control anterior"],
  ["g", "Ir al panel"],
  ["t", "Todas las salvaguardas"],
  ["Ctrl + S", "Guardar ahora"],
  ["Ctrl + P", "Imprimir informe"],
  ["?", "Mostrar esta ayuda"],
  ["Esc", "Cerrar diálogo o menú / limpiar búsqueda"],
];

function tablaAtajos() {
  return h(
    "dl",
    { class: "lista-atajos" },
    ATAJOS.map(([tecla, desc]) =>
      h("div", {}, h("dt", {}, tecla.split(" + ").map((t, i) => [i ? " + " : null, h("kbd", {}, t)])), h("dd", {}, desc))
    )
  );
}

function mostrarAtajos() {
  if (document.querySelector("dialog[open]")) return;
  dialogo({
    titulo: "Atajos de teclado",
    cuerpo: [tablaAtajos(), h("p", { class: "nota" }, "Los atajos de una letra no funcionan mientras escribes en un campo.")],
    botones: [{ texto: "Cerrar", valor: "cerrar", enviar: true, clase: "boton-primario" }],
  });
}

function esCampoEditable(el) {
  if (!el) return false;
  const tag = el.tagName;
  return tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT" || el.isContentEditable;
}

function manejarTeclado(e) {
  if (e.defaultPrevented) return;
  const ruta = estado.ruta;
  const enEvaluacion = !!estado.evaluacion && ["panel", "control", "todas"].includes(ruta.vista);

  if ((e.ctrlKey || e.metaKey) && !e.altKey && e.key.toLowerCase() === "s") {
    if (enEvaluacion) {
      e.preventDefault();
      if (!estado.guardado.sucio && !estado.guardado.enCurso) toast("No hay cambios pendientes.");
      else guardarAhora().then(() => { if (!estado.guardado.sucio) toast("Cambios guardados.", "exito"); });
    }
    return;
  }
  if (e.key === "Escape" && $("lateral").classList.contains("abierta")) {
    abrirLateralMovil(false);
    $("btn-menu").focus();
    return;
  }
  if (e.ctrlKey || e.metaKey || e.altKey) return;
  if (esCampoEditable(e.target) || document.querySelector("dialog[open]")) return;

  if (e.key === "?") {
    e.preventDefault();
    mostrarAtajos();
    return;
  }
  if (!enEvaluacion) return;
  const id = estado.evaluacion.id;
  switch (e.key) {
    case "/": {
      e.preventDefault();
      const busqueda = $("filtro-texto");
      if (busqueda) {
        busqueda.focus();
        busqueda.select();
      } else {
        estado.enfocarBusqueda = true;
        ir(`#/e/${id}/todas`);
      }
      break;
    }
    case "j":
    case "k": {
      const total = estado.datos.controles.length;
      const actual = ruta.vista === "control" ? ruta.numero : 0;
      const destino = e.key === "j" ? Math.min(total, actual + 1) : Math.max(1, actual - 1);
      if (destino !== actual) ir(`#/e/${id}/c/${destino}`);
      break;
    }
    case "g":
      ir(`#/e/${id}`);
      break;
    case "t":
      ir(`#/e/${id}/todas`);
      break;
  }
}

/* ==========================================================================
   Exportación e informe imprimible
   ========================================================================== */

async function descargar(url) {
  try {
    await vaciarGuardado();
  } catch {
    /* el error ya se notificó */
  }
  if (estado.guardado.sucio) {
    toast("Hay cambios sin guardar; la descarga puede no incluirlos.", "error");
  }
  try {
    await api.descargar(url);
  } catch (e) {
    toast(e.message || "No se pudo descargar el archivo.", "error");
  }
}

/** Construye el informe para impresión (oculto en pantalla). */
function construirInforme() {
  const ev = estado.evaluacion;
  const contenedor = $("informe");
  if (!ev) {
    document.body.classList.remove("con-informe");
    reemplazar(contenedor);
    return;
  }
  const r = recalcular();
  const dims = promediosDimensiones(estado.datos, ev.respuestas);
  const ahora = new Date().toLocaleString("es-ES", { dateStyle: "long", timeStyle: "short" });
  const dato = (etiqueta, valor) => h("div", {}, h("dt", {}, etiqueta), h("dd", {}, valor || "—"));

  const portada = h(
    "section",
    { class: "informe-portada" },
    h("p", { class: "informe-marca" }, h("img", { src: "/static/img/favicon.svg", alt: "", width: "40", height: "40" }), "CiberEvaluador"),
    h("p", { class: "antetitulo" }, "Informe de autoevaluación de ciberseguridad"),
    h("h1", {}, ev.nombre || "Sin nombre"),
    h(
      "dl",
      { class: "informe-datos" },
      dato("Organización", ev.organizacion),
      dato("Evaluador/a", ev.evaluador),
      dato("Fecha de la evaluación", fecha(ev.fecha)),
      dato("Informe generado", ahora)
    ),
    h(
      "div",
      { class: "informe-madurez" },
      medidorMadurez(r.madurez),
      h("p", {}, `Madurez global: ${num(r.madurez)} de 5 · ${r.progreso.respondidas} de ${r.progreso.total} salvaguardas respondidas`)
    ),
    h("p", { class: "nota" }, "Marco de referencia: CIS Critical Security Controls® v8. Metodología: AuditScripts CIS Controls Initial Assessment Tool v8.0a."),
    h("p", { class: "nota" }, LEYENDA_NO_AFILIACION)
  );

  const resumen = h(
    "section",
    { class: "informe-seccion" },
    h("h2", {}, "Resumen"),
    h(
      "table",
      { class: "tabla" },
      h("caption", {}, "Niveles de madurez"),
      h("thead", {}, h("tr", {}, h("th", { scope: "col" }, "Nivel"), h("th", { scope: "col" }, "Valor (0–1)"))),
      h(
        "tbody",
        {},
        NIVELES_MADUREZ.map((n, i) => h("tr", {}, h("th", { scope: "row" }, `${i + 1}. ${n}`), h("td", {}, num(r.niveles[i])))),
        h("tr", { class: "fila-total" }, h("th", { scope: "row" }, "Madurez (suma)"), h("td", {}, `${num(r.madurez)} / 5`))
      )
    ),
    h(
      "table",
      { class: "tabla" },
      h("caption", {}, "Grupos de implementación y dimensiones"),
      h("thead", {}, h("tr", {}, h("th", { scope: "col" }, "Indicador"), h("th", { scope: "col" }, "Valor"))),
      h(
        "tbody",
        {},
        GRUPOS_IG.map((g) => h("tr", {}, h("th", { scope: "row" }, `IG${g} · ${DESCRIPCION_IG[g]}`), h("td", {}, pct(r.ig[String(g)])))),
        DIMENSIONES.map((d) => h("tr", {}, h("th", { scope: "row" }, NOMBRES_DIMENSION[d]), h("td", {}, pct(dims[d]))))
      )
    ),
    ev.notas_generales ? [h("h3", {}, "Notas generales"), h("p", { class: "informe-notas" }, ev.notas_generales)] : null
  );

  const tablaControles = h(
    "section",
    { class: "informe-seccion" },
    h("h2", {}, "Resultados por control"),
    h(
      "table",
      { class: "tabla tabla-compacta" },
      h(
        "thead",
        {},
        h(
          "tr",
          {},
          ["#", "Control", "Política", "Implem.", "Autom.", "Report.", "Riesgo cubierto", "Riesgo aceptado", "IG1", "IG2", "IG3", "Resp."].map((t) =>
            h("th", { scope: "col" }, t)
          )
        )
      ),
      h(
        "tbody",
        {},
        estado.datos.controles.map((c) => {
          const rc = r.controles[String(c.numero)];
          const p = progresoControl(c);
          return h(
            "tr",
            {},
            h("td", {}, String(c.numero)),
            h("th", { scope: "row", lang: "en" }, c.titulo),
            h("td", {}, pct(rc.politicas)),
            h("td", {}, pct(rc.implementado)),
            h("td", {}, pct(rc.automatizado)),
            h("td", {}, pct(rc.reportado)),
            h("td", { class: "celda-destacada" }, pct(rc.total)),
            h("td", {}, pct(riesgoAceptado(rc.total))),
            h("td", {}, pct(rc.ig["1"])),
            h("td", {}, pct(rc.ig["2"])),
            h("td", {}, pct(rc.ig["3"])),
            h("td", {}, `${p.respondidas}/${p.total}`)
          );
        })
      )
    )
  );

  const filasInforme = (clave) =>
    estado.datos.controles.map((c) => ({ numero: c.numero, titulo: c.titulo, valor: r.controles[String(c.numero)][clave] }));
  const graficos = h(
    "section",
    { class: "informe-seccion informe-graficos" },
    h("h2", {}, "Gráficos"),
    h("h3", {}, "Puntajes agregados por nivel de madurez"),
    barrasNiveles(NIVELES_MADUREZ.map((etiqueta, i) => ({ etiqueta, valor: r.niveles[i] }))),
    h("h3", {}, "Puntajes por grupo de implementación"),
    barrasDimensiones(GRUPOS_IG.map((g) => ({ etiqueta: `IG${g}`, valor: r.ig[String(g)] })), "Puntajes por grupo de implementación", "grafico-ig"),
    h("h3", {}, "Implementación por control (% implementado)"),
    barrasControles(filasInforme("implementado"), { titulo: "Implementación por control (% implementado)", serie: "control implementado", clase: "grafico-implementado" }),
    h("h3", {}, "Riesgo cubierto por control (total de las 4 dimensiones)"),
    barrasControles(filasInforme("total"), { titulo: "Riesgo cubierto por control", serie: "riesgo cubierto" })
  );

  const textoRespuesta = (sg, resp, dim) => {
    if (!sg.aplica[dim]) return h("td", { class: "resp-na" }, "No aplica");
    const idx = indiceValido(resp ? resp[dim] : 0);
    return h("td", { class: `resp-celda resp-celda-${idx}` }, `${ESCALAS[dim][idx]} (${num(puntaje(sg, resp, dim))})`);
  };
  const anexo = h(
    "section",
    { class: "informe-seccion informe-anexo" },
    h("h2", {}, "Anexo: respuestas por salvaguarda"),
    h("p", { class: "nota" }, "Texto de las salvaguardas reproducido sin modificar (CIS Controls v8, en inglés), acompañado de un resumen orientativo en español redactado por CiberEvaluador (no es una traducción oficial). Entre paréntesis, el puntaje 0–1 de cada respuesta."),
    estado.datos.controles.map((c) => {
      const rc = r.controles[String(c.numero)];
      return h(
        "div",
        { class: "informe-control" },
        h("h3", {}, `Control ${c.numero}: `, h("span", { lang: "en" }, c.titulo)),
        c.resumen_es ? h("p", { class: "informe-resumen-control" }, c.resumen_es) : null,
        h("p", { class: "nota" }, `Riesgo cubierto ${pct(rc.total)} · Riesgo aceptado ${pct(riesgoAceptado(rc.total))} · IG1 ${pct(rc.ig["1"])} · IG2 ${pct(rc.ig["2"])} · IG3 ${pct(rc.ig["3"])}`),
        h(
          "table",
          { class: "tabla tabla-compacta tabla-anexo" },
          h("thead", {}, h("tr", {}, ["ID", "Salvaguarda", "IG", "Política", "Implem.", "Autom.", "Report.", "Notas"].map((t) => h("th", { scope: "col" }, t)))),
          h(
            "tbody",
            {},
            c.salvaguardas.map((sg) => {
              const resp = respuestaDe(sg.id);
              return h(
                "tr",
                {},
                h("th", { scope: "row" }, sg.id + (resp && resp.revisada ? " ✓" : "")),
                h(
                  "td",
                  { class: "celda-texto" },
                  sg.resumen_es ? h("span", { class: "anexo-resumen" }, sg.resumen_es) : null,
                  h("span", { lang: "en", class: sg.resumen_es ? "anexo-original" : null }, sg.texto)
                ),
                h("td", {}, sg.ig.map((g) => "IG" + g).join(" ")),
                DIMENSIONES.map((d) => textoRespuesta(sg, resp, d)),
                h("td", { class: "celda-texto" }, (resp && resp.notas) || "")
              );
            })
          )
        )
      );
    }),
    h("p", { class: "nota" }, "✓ = salvaguarda marcada como revisada.")
  );

  const attack = h(
    "section",
    { class: "informe-seccion" },
    h("h2", {}, "Cobertura frente a tácticas MITRE ATT&CK®"),
    h(
      "table",
      { class: "tabla" },
      h("thead", {}, h("tr", {}, h("th", { scope: "col" }, "Táctica"), h("th", { scope: "col" }, "Preventiva"), h("th", { scope: "col" }, "Detectiva"))),
      h(
        "tbody",
        {},
        r.attack.map((t) =>
          h(
            "tr",
            {},
            h("th", { scope: "row" }, t.tactica),
            h("td", {}, chipNivel(t.nivel_preventiva, t.preventiva)),
            h("td", {}, chipNivel(t.nivel_detectiva, t.detectiva))
          )
        )
      )
    ),
    h("p", { class: "nota" }, "Baja ≤ 25 % · Moderada ≤ 75 % · Alta > 75 %.")
  );

  const creditos = h(
    "section",
    { class: "informe-seccion informe-creditos" },
    h("h2", {}, "Créditos y licencias"),
    h(
      "ul",
      {},
      h("li", {}, "Títulos de control y texto de las salvaguardas: CIS Critical Security Controls® v8 © Center for Internet Security, Inc. Licencia CC BY-NC-ND 4.0 (https://creativecommons.org/licenses/by-nc-nd/4.0/). Reproducidos sin modificar. https://www.cisecurity.org/controls"),
      h("li", {}, "Metodología, escalas, sensores, niveles de madurez y mapeo ATT&CK: AuditScripts CIS Controls Initial Assessment Tool v8.0a. Licencia CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/). Traducción y adaptación al español. https://www.auditscripts.com/"),
      h("li", {}, "Tácticas MITRE ATT&CK®, marca de The MITRE Corporation. https://attack.mitre.org/"),
      h("li", {}, "Generado con CiberEvaluador (software libre, GPL-3.0-or-later).")
    ),
    h("p", {}, h("strong", {}, LEYENDA_NO_AFILIACION))
  );

  reemplazar(contenedor, portada, resumen, graficos, tablaControles, attack, anexo, creditos);
  document.body.classList.add("con-informe");
}

async function imprimir() {
  try {
    await vaciarGuardado();
  } catch {
    /* ya notificado */
  }
  construirInforme();
  window.print();
}

/* ==========================================================================
   Arranque
   ========================================================================== */

function enlazarEventosGlobales() {
  iconosEstaticos();
  configurarMenuExportar();
  aplicarTema(temaActual());
  $("btn-tema").addEventListener("click", alternarTema);
  $("btn-atajos").addEventListener("click", mostrarAtajos);
  $("btn-menu").addEventListener("click", () => abrirLateralMovil(!$("lateral").classList.contains("abierta")));
  $("velo").addEventListener("click", () => abrirLateralMovil(false));
  $("lateral").addEventListener("click", (e) => {
    if (e.target.closest("a")) cerrarLateralMovil();
  });
  $("estado-guardado").addEventListener("click", () => {
    if ($("estado-guardado").dataset.estado === "error") {
      estado.guardado.sucio = true;
      guardarAhora();
    }
  });
  $("btn-exportar-json").addEventListener("click", () => estado.evaluacion && descargar(api.urlJson(estado.evaluacion.id)));
  $("btn-exportar-xlsx").addEventListener("click", () => estado.evaluacion && descargar(api.urlExcel(estado.evaluacion.id)));
  const descargarPdf = () => estado.evaluacion && descargar(api.urlPdf(estado.evaluacion.id));
  $("btn-exportar-pdf").addEventListener("click", descargarPdf);
  $("btn-descargar-pdf").addEventListener("click", descargarPdf);
  $("btn-imprimir").addEventListener("click", imprimir);

  window.addEventListener("hashchange", () => {
    // Un enlace de acceso pegado en una pestaña ya abierta: se recarga para canjearlo.
    if (location.hash.startsWith("#acceso=")) location.reload();
    else if (estado.datos) enrutar();
  });
  window.addEventListener("beforeprint", construirInforme);
  document.addEventListener("keydown", manejarTeclado);

  // Último intento de guardado al cerrar la pestaña.
  window.addEventListener("pagehide", () => {
    if (estado.evaluacion && estado.guardado.sucio) {
      api.guardar(estado.evaluacion, { keepalive: true }).catch(() => {});
    }
  });
  window.addEventListener("beforeunload", (e) => {
    if (estado.evaluacion && (estado.guardado.sucio || estado.guardado.enCurso)) {
      guardarAhora();
      e.preventDefault();
      e.returnValue = "";
    }
  });
}

async function iniciar() {
  enlazarEventosGlobales();
  try {
    await iniciarSesion();
    estado.datos = await api.controles();
  } catch (e) {
    mostrarError(e.estado === 401 || e.estado === 403 ? e.message : "No se pudo cargar el catálogo de controles. " + e.message);
    return;
  }
  for (const c of estado.datos.controles) estado.controlesPorNumero.set(c.numero, c);
  enrutar();
}

iniciar();

