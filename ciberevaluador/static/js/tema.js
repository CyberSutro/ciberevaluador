/*
 * Aplica el tema guardado (claro/oscuro) antes de pintar la página para
 * evitar parpadeos. Script clásico y síncrono, cargado desde <head>.
 * Si no hay preferencia guardada se respeta prefers-color-scheme (CSS).
 */
(function () {
  "use strict";
  try {
    var tema = window.localStorage.getItem("ciberevaluador.tema");
    if (tema === "claro" || tema === "oscuro") {
      document.documentElement.setAttribute("data-tema", tema);
    }
  } catch (e) {
    /* localStorage no disponible: se usa el tema del sistema. */
  }
})();
