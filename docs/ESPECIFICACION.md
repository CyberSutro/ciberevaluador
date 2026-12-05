# Especificación técnica — CiberEvaluador

Aplicación local (localhost) para autoevaluar la madurez de ciberseguridad de una organización
con base en los **CIS Critical Security Controls v8**, reproduciendo con exactitud la metodología de
la hoja de cálculo *AuditScripts CIS Controls Initial Assessment Tool v8.0a*, pero interactiva y en español.

- Nombre del paquete y del comando: `ciberevaluador` (NO usar "CIS" en el nombre del producto: es marca de CIS).
- Instalación objetivo (CMD de Windows, también Linux/macOS):
  `pip install git+https://github.com/CyberSutro/ciberevaluador` y luego `ciberevaluador`.
- Python >= 3.9. Única dependencia externa: `openpyxl` (exportar a Excel). Servidor con la librería estándar.
- Frontend: HTML + CSS + JavaScript **vanilla**, sin CDN, sin frameworks, sin build. Debe funcionar sin Internet.
- Idioma de la interfaz, mensajes, documentación y comentarios del código: **español**.

## 1. Reglas de licencia que el código DEBE respetar

| Material | Licencia | Consecuencia |
|---|---|---|
| Texto de las salvaguardas y títulos de los 18 controles (CIS) | CC BY-NC-ND 4.0 | Mostrar **tal cual en inglés, sin modificar ni traducir**. Atribuir a CIS. Uso no comercial. |
| Metodología, escalas, columna "Sensor o línea base", niveles de madurez, mapeo ATT&CK (AuditScripts) | CC BY-SA 4.0 | Se puede traducir/adaptar. Atribuir a AuditScripts; lo derivado se comparte con licencia compatible. |
| Nombres de tácticas MITRE ATT&CK | Términos de uso de MITRE | Se pueden traducir; atribuir "MITRE ATT&CK®". |
| Código de esta app | GPL-3.0-or-later | (GPLv3 es compatible unidireccionalmente con CC BY-SA 4.0.) |

En la UI: los títulos de control y el texto de cada salvaguarda se muestran en inglés original (con `lang="en"`).
Todo lo demás (etiquetas, escalas, funciones NIST, sensores, dashboard) en español.
La app debe tener una sección/pie "Créditos y licencias" visible y la leyenda:
"Herramienta independiente. No está afiliada ni respaldada por el Center for Internet Security® ni por AuditScripts."

## 2. Datos

`ciberevaluador/data/controles_v8.json` (ya generado y verificado contra el Excel; NO modificar):

```json
{ "version_cis": "8.0", "fuente": "...",
  "controles": [ { "numero": 1, "titulo": "Inventory and Control of Enterprise Assets",
     "salvaguardas": [ { "id": "1.1", "texto": "...(inglés, verbatim)...", "nist_csf": "Identify",
        "ig": [1,2,3], "sensor": "Asset Inventory and Discovery System",
        "aplica": {"politica": true, "implementado": true, "automatizado": true, "reportado": true} } ] } ] }
```

- 18 controles, 153 salvaguardas. 68 salvaguardas tienen `automatizado` y `reportado` = false ("No aplica").
- Los controles 13, 16 y 18 no tienen salvaguardas IG1.
- `nist_csf` ∈ Identify, Protect, Detect, Respond, Recover → mostrar Identificar, Proteger, Detectar, Responder, Recuperar.
- `sensor`: traducir al español en la UI mediante un mapa (si un valor no está en el mapa, mostrar el original).

## 3. Escalas de respuesta (4 dimensiones por salvaguarda)

Cada dimensión toma un valor entero 0–4 (índice), puntaje = índice × 0.25. Si `aplica[dim]` es false, la
dimensión se muestra como "No aplica", no es editable y **se excluye** de todos los promedios.

| idx | politica (Política definida) | implementado (Control implementado) | automatizado (Automatizado o forzado técnicamente) | reportado (Reportado al negocio) |
|---|---|---|---|---|
| 0 | Sin política | No implementado | No automatizado | No reportado |
| 1 | Política informal | Partes de la política implementadas | Partes de la política automatizadas | Partes de la política reportadas |
| 2 | Política escrita parcial | Implementado en algunos sistemas | Automatizado en algunos sistemas | Reportado en algunos sistemas |
| 3 | Política escrita | Implementado en la mayoría de los sistemas | Automatizado en la mayoría de los sistemas | Reportado en la mayoría de los sistemas |
| 4 | Política escrita y aprobada | Implementado en todos los sistemas | Automatizado en todos los sistemas | Reportado en todos los sistemas |

Valor por defecto de toda dimensión aplicable: 0 (igual que el Excel original).

## 4. Fórmulas de puntuación (idénticas al Excel original)

Notación: `prom(X)` = media aritmética de los valores; si X está vacío el resultado es `null` (no 0).

Por control `c` (sobre sus salvaguardas, solo dimensiones aplicables):
- `politicas_c = prom(politica)`, `implementado_c = prom(implementado)`, `automatizado_c = prom(automatizado)`, `reportado_c = prom(reportado)`
- `total_c = prom(politicas_c, implementado_c, automatizado_c, reportado_c)` → "Riesgo cubierto"; `1 - total_c` → "Riesgo aceptado".
- `ig_g_c = prom(implementado de las salvaguardas cuyo ig contiene g)`, para g = 1,2,3 (null si no hay).

Globales:
- `IG_g = prom(ig_g_c para los c donde no es null)`.
- Niveles de madurez (promedios **agrupados** de todas las salvaguardas, no promedio de promedios):
  1. "Políticas completas" = prom(politica de las 153)
  2. "Controles 1–5 implementados" = prom(implementado de salvaguardas de controles 1..5)
  3. "Todos los controles implementados" = prom(implementado de salvaguardas de controles 6..18) (sic, así es el original)
  4. "Todos los controles automatizados" = prom(automatizado aplicable de todas)
  5. "Todos los controles reportados" = prom(reportado aplicable de todas)
- `madurez = suma de los 5 niveles` (escala 0–5).

Cobertura frente a tácticas MITRE ATT&CK (usa `implementado_c` de cada control):

| Táctica | Preventiva = prom(implementado_c de controles) | Detectiva = prom(...) |
|---|---|---|
| Acceso inicial | 2, 7, 4, 5, 9 | 1, 8 |
| Ejecución | 2, 7, 4, 5 | 1, 8 |
| Persistencia | 2, 7, 4, 5 | 1, 8 |
| Escalada de privilegios | 2, 7, 4, 5 | 1, 8 |
| Evasión de defensas | 2, 7, 4, 5 | 1, 8 |
| Acceso a credenciales | 2, 7, 4, 5, 6 | 1, 8 |
| Descubrimiento | 2, 7, 4, 5, 13, 14, 6 | 1, 8 |
| Movimiento lateral | 2, 7, 4, 5, 12, 13, 6 | 1, 8 |
| Recolección | 2, 7, 4, 5, 12, 13, 6 | 1, 8 |
| Comando y control | 12, 13 | 1, 8, 13 |
| Exfiltración | 12, 13 | 1, 8, 13 |

Clasificación: `v <= 0.25` → "Baja"; `0.25 < v <= 0.75` → "Moderada"; `v > 0.75` → "Alta".

La lógica se implementa dos veces y DEBE dar resultados idénticos:
`ciberevaluador/puntuacion.py` (Python, para exportar y tests) y `ciberevaluador/static/js/puntuacion.js` (JS, para la UI).
`puntuacion.js` debe ser un módulo ES (`export function calcular(datos, respuestas)`), y no usar el DOM,
para poder probarlo con Node (`node --input-type=module`).

Forma del resultado de `calcular` (ambas implementaciones, mismas claves):
```json
{ "controles": { "1": {"politicas":0.0,"implementado":0.0,"automatizado":0.0,"reportado":0.0,"total":0.0,"ig":{"1":0.0,"2":0.0,"3":0.0}} },
  "ig": {"1":0.0,"2":0.0,"3":0.0},
  "niveles": [0.0,0.0,0.0,0.0,0.0], "madurez": 0.0,
  "attack": [ {"tactica":"Acceso inicial","preventiva":0.0,"detectiva":0.0,"nivel_preventiva":"Baja","nivel_detectiva":"Baja"} ],
  "progreso": {"respondidas": 0, "total": 153} }
```
(`progreso.respondidas` = salvaguardas donde el usuario cambió al menos una dimensión o marcó "revisada".)

## 5. Modelo de una evaluación (JSON)

```json
{ "formato": "ciberevaluador/1", "id": "uuid4-hex-32", "nombre": "Mi empresa 2026",
  "organizacion": "", "evaluador": "", "fecha": "2026-12-04", "notas_generales": "",
  "creada": "ISO-8601", "modificada": "ISO-8601",
  "respuestas": { "1.1": {"politica":0,"implementado":0,"automatizado":0,"reportado":0,"notas":"","revisada":false} } }
```
Claves de `respuestas` ausentes = valores por defecto (0, "", false). Dimensiones no aplicables se ignoran.

## 6. API HTTP (servidor local)

Servidor: `http.server.ThreadingHTTPServer`, escucha **solo en 127.0.0.1**. Todas las respuestas JSON en UTF-8.

| Método y ruta | Descripción |
|---|---|
| `GET /` y `GET /static/...` | Archivos de `ciberevaluador/static/` (index.html en `/`). |
| `GET /api/controles` | Contenido de `controles_v8.json`. |
| `GET /api/evaluaciones` | Lista `[{id,nombre,organizacion,fecha,modificada,madurez}]` ordenada por `modificada` desc. |
| `POST /api/evaluaciones` | Crea (body: campos opcionales; el servidor asigna `id`, `creada`, `modificada`). Devuelve la evaluación. 201. |
| `GET /api/evaluaciones/<id>` | Devuelve la evaluación. 404 si no existe. |
| `PUT /api/evaluaciones/<id>` | Reemplaza la evaluación (servidor actualiza `modificada`). Devuelve la evaluación. |
| `DELETE /api/evaluaciones/<id>` | Borra. 204. |
| `POST /api/importar` | Body = evaluación JSON exportada; valida `formato`, asigna id nuevo, guarda. 201. |
| `GET /api/evaluaciones/<id>/exportar.xlsx` | Descarga Excel (hojas: Resumen, Instrucciones, una por control, Créditos; con gráficos nativos). |
| `GET /api/evaluaciones/<id>/exportar.json` | Descarga el JSON (Content-Disposition attachment). |
| `GET /api/info` | `{"version": "...", "carpeta_datos": "..."}` |
| `POST /api/sesion` | Body `{"codigo": "<código de un solo uso>"}` → `{"token": "<clave de sesión>"}`. 403 si el código no es válido o ya se usó. Única ruta `/api/` que no exige la clave. |

Errores: `{"error": "mensaje en español"}` con 400/401/403/404/405/413/500.

Seguridad obligatoria:
- **Clave de sesión (desde 1.2.0).** En cada arranque el servidor genera `token` (`secrets.token_urlsafe(32)`) y un
  `codigo_acceso` de un solo uso. La CLI abre/muestra `http://127.0.0.1:<puerto>/#acceso=<codigo>` (el fragmento `#`
  nunca viaja en peticiones HTTP). La interfaz canjea el código en `POST /api/sesion`, guarda la clave en `localStorage`
  y la envía en la cabecera `X-CiberEvaluador-Token` en **toda** ruta `/api/` (incluidas lecturas y descargas, que se
  hacen con `fetch`). Sin clave válida (comparación en tiempo constante) → 401. `/` y `/static/` son públicos (código
  abierto, sin datos). Protege frente a otros usuarios o procesos locales que puedan conectarse a 127.0.0.1.
- `id` validado con `^[0-9a-f]{32}$` (evita path traversal). Archivos en la carpeta de datos como `<id>.json`.
- Validar cabecera `Host` ∈ {`127.0.0.1:<puerto>`, `localhost:<puerto>`} (anti DNS-rebinding) → 403 si no.
- Para métodos que modifican (POST/PUT/DELETE): exigir `Content-Type: application/json` (cuando hay body) y, si viene
  cabecera `Origin`, que sea `http://127.0.0.1:<puerto>` o `http://localhost:<puerto>` → 403 si no.
- Límite de body 5 MB → 413. Escritura atómica (archivo temporal + `os.replace`).
- Static: impedir salir de la carpeta `static` (resolver ruta y comprobar prefijo). Tipos MIME correctos (.js como `text/javascript`).
- Cabeceras: `Content-Security-Policy: default-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'self'; object-src 'none'; frame-ancestors 'none'`,
  `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`, `Cache-Control: no-store` en la API.
  Por la CSP: **nada de scripts ni estilos en línea** (ni `style="..."` en HTML, ni `onclick=`). En JS usar `el.style.x = ...` (permitido) y `addEventListener`.
- Nunca usar `innerHTML` con datos del usuario o de los JSON; usar `textContent`/creación de nodos.

Carpeta de datos: Windows `%APPDATA%\ciberevaluador\evaluaciones`, otros `~/.ciberevaluador/evaluaciones`
(o la indicada con `--datos`). Se crea si no existe.

## 7. CLI

`ciberevaluador [--puerto N] [--no-navegador] [--datos RUTA] [--version]`
- Puerto por defecto 8765; si está ocupado, probar los siguientes 20.
- Imprime en español la URL, la carpeta de datos y "Pulsa Ctrl+C para salir"; abre el navegador (`webbrowser`) salvo `--no-navegador`.
- Ctrl+C cierra limpiamente con un mensaje. También ejecutable como `python -m ciberevaluador`.

## 8. Estructura del repositorio y responsables

```
ciberevaluador/                 (raíz del repo)
├─ pyproject.toml               [backend]  setuptools, entry point ciberevaluador = ciberevaluador.__main__:main, incluye data/ y static/ como package data
├─ ciberevaluador/
│  ├─ __init__.py               [backend]  __version__ = "1.0.0"
│  ├─ __main__.py               [backend]  CLI
│  ├─ servidor.py               [backend]
│  ├─ almacen.py                [backend]  persistencia de evaluaciones
│  ├─ puntuacion.py             [backend]
│  ├─ exportar.py               [backend]  Excel con openpyxl
│  ├─ data/controles_v8.json    (dado)
│  └─ static/                   [frontend]
│     ├─ index.html
│     ├─ css/estilos.css
│     ├─ img/ (favicon.svg propio, NO logos de CIS)
│     └─ js/app.js, js/puntuacion.js, js/graficos.js, js/textos_es.js (y otros que necesite)
├─ tests/                       [backend]  pytest: puntuacion, almacen, servidor (arranca en hilo, puerto libre)
│  └─ test_paridad_js.py        [backend]  compara puntuacion.py vs puntuacion.js con Node (skip si no hay node)
├─ README.md                    [documentación]
├─ LICENSE                      [documentación]  texto completo GPL-3.0
├─ AVISO_LEGAL.md               [documentación]  atribuciones y licencias de terceros
├─ CONTRIBUIR.md                [documentación]
├─ CHANGELOG.md                 [documentación]
├─ .gitignore                   [documentación]
└─ docs/ESPECIFICACION.md       (este archivo)
```

## 9. Requisitos de la interfaz

- Diseño moderno, limpio, responsive, modo claro/oscuro (respetar `prefers-color-scheme` + interruptor guardado en localStorage).
- Pantalla inicial: lista de evaluaciones (crear, abrir, duplicar, renombrar, borrar con confirmación, importar JSON).
- Dentro de una evaluación:
  - Barra lateral con los 18 controles (número, título en inglés, mini barra de % total, contador respondidas/total).
  - Vista "Panel" (dashboard): medidor de madurez 0–5, tarjetas IG1/IG2/IG3, gráfico de barras por control (18),
    gráfico radar o barras de las 4 dimensiones, tabla ATT&CK con chips de color Baja/Moderada/Alta. Gráficos en SVG propio.
  - Vista de control: tarjeta por salvaguarda con id, texto en inglés, función NIST (es), IG chips, sensor (es),
    4 selectores (segmented control o `<select>`) con "No aplica" deshabilitado, campo de notas, casilla "Revisada".
    Resumen del control arriba (riesgo cubierto/aceptado, IG del control).
  - Filtros: por IG (Todas / IG1 / IG2 / IG3), por función NIST, búsqueda de texto, "solo pendientes".
  - Autoguardado (debounce ~600 ms) vía PUT, con indicador "Guardado / Guardando… / Error".
  - Exportar: JSON, Excel (.xlsx), PDF (`GET /api/evaluaciones/{id}/exportar.pdf`, generado en el servidor) e imprimir (hoja de estilos `@media print` con un informe legible).
  - Navegación con teclado y accesibilidad (labels, roles, contraste AA, foco visible).
- Sección "Acerca de / Créditos y licencias" con las atribuciones del punto 1 y enlaces a
  https://www.cisecurity.org/controls , https://www.auditscripts.com/ , https://attack.mitre.org/ ,
  https://creativecommons.org/licenses/by-sa/4.0/ , https://creativecommons.org/licenses/by-nc-nd/4.0/
