# Registro de cambios

Todos los cambios relevantes de este proyecto se documentan en este archivo.

El formato se basa en [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/)
y el proyecto sigue el [Versionado Semántico](https://semver.org/lang/es/).

## [1.3.0] - 2026-12-05

### Añadido

- Botón **Descargar PDF** en la barra superior (y opción «PDF (.pdf)» en el menú Exportar):
  descarga directamente el informe completo en PDF, sin pasar por el cuadro de impresión del
  navegador. El PDF se genera en el servidor local solo con la librería estándar de Python
  (portada, resumen, gráficos, resultados por control, ATT&CK, anexo de respuestas y créditos).

## [1.2.2] - 2026-12-05

### Corregido

- La ventana de comandos ya no se llena de trazas `ConnectionResetError` cuando el navegador
  cierra una conexión (pestaña cerrada, recarga): es un cierre normal y ahora se ignora. Los
  errores reales se siguen mostrando.

### Verificado

- Auditoría de completitud contra los 27 puntos de `docs/INVENTARIO_EXCEL.md`: todos presentes
  en la interfaz y en el Excel exportado.
- Prueba de punta a punta en navegador: crear, responder, guardar, cerrar y reabrir, reiniciar el
  servidor, exportar a JSON y Excel e importar (respuestas idénticas). Sin errores de consola en
  escritorio, móvil ni modo oscuro.

## [1.2.1] - 2026-12-04

### Corregido

- Gráficos del Excel exportado al abrirlo en Microsoft Excel: los títulos de los ejes y la
  leyenda del anillo se dibujaban encima del gráfico y el eje de categorías se colocaba a la
  izquierda. Ahora llevan `overlay=0` y el eje va abajo (comprobado en Microsoft Excel).

## [1.2.0] - 2026-12-04

### Seguridad

- La API local exige ahora una **clave de sesión** aleatoria (cabecera
  `X-CiberEvaluador-Token`) en todas las rutas `/api/`. Antes, cualquier otro usuario o
  proceso del mismo equipo podía conectarse a `127.0.0.1` y leer, modificar o borrar las
  evaluaciones (CWE-306). El navegador obtiene la clave con un código de un solo uso incluido
  en el enlace que se abre al iniciar (`#acceso=…`).
- Las exportaciones a Excel y JSON se descargan con `fetch` para enviar la clave.

## [1.1.0] - 2026-12-04

### Añadido

- Resumen orientativo en español, redactado por el proyecto, para cada uno de los 18 controles
  y las 153 salvaguardas. Se muestra en la vista de cada control, en la búsqueda, en el
  informe/PDF y en una columna nueva del Excel exportado. El texto original de CIS se sigue
  mostrando completo, en inglés y sin cambios (licencia CC BY-NC-ND 4.0).

## [1.0.0] - 2026-12-04

Primera versión pública.

### Añadido

- Aplicación local (servidor en `127.0.0.1`) para autoevaluar la madurez de ciberseguridad
  con base en los **CIS Critical Security Controls v8** (18 controles, 153 salvaguardas).
- Metodología de puntuación idéntica a la hoja *AuditScripts CIS Controls Initial Assessment
  Tool v8.0a*: cuatro dimensiones por salvaguarda (política, implementación, automatización
  y reporte), puntajes por control, Grupos de Implementación IG1/IG2/IG3, cinco niveles de
  madurez (escala 0–5) y cobertura preventiva/detectiva frente a 11 tácticas de MITRE ATT&CK®.
- Interfaz web en español (HTML, CSS y JavaScript sin dependencias ni CDN), con modo
  claro/oscuro, panel con gráficos SVG propios, filtros (IG, función NIST CSF, texto,
  pendientes), notas por salvaguarda y autoguardado.
- Gestión de varias evaluaciones: crear, abrir, duplicar, renombrar, borrar e importar.
- Exportación a JSON, a Excel (`.xlsx`, con hojas de resumen, por control y de créditos)
  e impresión/PDF.
- Línea de comandos `ciberevaluador` con las opciones `--puerto`, `--no-navegador`,
  `--datos` y `--version`; también ejecutable como `python -m ciberevaluador`.
- Medidas de seguridad del servidor local: validación de `Host` y `Origin`, validación de
  identificadores, límite de tamaño de petición, escritura atómica y cabeceras CSP estrictas.
- Pruebas automatizadas con `pytest`, incluida la comprobación de paridad entre la
  implementación de la puntuación en Python y en JavaScript.
- Documentación en español: `README.md`, `AVISO_LEGAL.md`, `CONTRIBUIR.md` y licencia GPLv3.

[1.2.1]: https://github.com/CyberSutro/ciberevaluador/releases/tag/v1.2.1
[1.2.0]: https://github.com/CyberSutro/ciberevaluador/releases/tag/v1.2.0
[1.1.0]: https://github.com/CyberSutro/ciberevaluador/releases/tag/v1.1.0
[1.0.0]: https://github.com/CyberSutro/ciberevaluador/releases/tag/v1.0.0
