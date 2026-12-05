# CiberEvaluador

`versión 1.2.1` · `Python 3.9+` · `licencia GPL-3.0-or-later` · `en español` · `100 % local`

Aplicación local para **autoevaluar la madurez de ciberseguridad** de una organización con
base en los **CIS Critical Security Controls® v8**. Reproduce con exactitud la metodología de
la hoja de cálculo *AuditScripts CIS Controls Initial Assessment Tool v8.0a*, pero de forma
interactiva, en español y desde el navegador.

Se instala con un solo comando, se ejecuta en tu equipo y **no envía ningún dato a Internet**.

> *Herramienta independiente. No está afiliada ni respaldada por el Center for Internet
> Security® ni por AuditScripts.*

---

## Índice

- [Capturas de pantalla](#capturas-de-pantalla)
- [Características](#características)
- [Requisitos](#requisitos)
- [Instalación](#instalación)
- [Uso](#uso)
- [Actualización](#actualización)
- [Desinstalación](#desinstalación)
- [Dónde se guardan los datos](#dónde-se-guardan-los-datos)
- [Metodología de puntuación](#metodología-de-puntuación)
- [Privacidad](#privacidad)
- [Desarrollo](#desarrollo)
- [Créditos y licencias](#créditos-y-licencias)

---

## Capturas de pantalla

**Panel de la evaluación** (madurez, grupos de implementación, implementación por control y ATT&CK):

![Panel de la evaluación](docs/capturas/panel.png)

**Vista de un control** (modo oscuro), con las respuestas en escala de color 0–4:

![Vista de un control en modo oscuro](docs/capturas/control-oscuro.png)

*Datos ficticios de ejemplo.*

## Características

- **18 controles y 153 salvaguardas** de los CIS Controls v8, con el texto original en inglés
  sin modificar, tal como exige su licencia, y junto a cada uno un **resumen orientativo en
  español** redactado por el proyecto (no es una traducción oficial).
- **Cuatro dimensiones por salvaguarda**: política definida, control implementado,
  automatizado o forzado técnicamente y reportado al negocio (con «No aplica» donde
  corresponde).
- **Panel de resultados**: calificación de madurez 0–5, puntuaciones IG1 / IG2 / IG3,
  porcentaje implementado por control, cinco niveles de madurez y cobertura preventiva y
  detectiva frente a 11 tácticas de **MITRE ATT&CK®**.
- Función **NIST CSF** (Identificar, Proteger, Detectar, Responder, Recuperar), Grupos de
  Implementación y sensor o línea base de cada salvaguarda, en español.
- **Filtros** por IG, función NIST, búsqueda de texto y «solo pendientes»; notas y casilla
  «Revisada» por salvaguarda.
- **Varias evaluaciones**: crear, abrir, duplicar, renombrar, borrar e importar.
- **Autoguardado** con indicador de estado.
- **Exportación** a JSON, a **Excel (.xlsx)** y a **PDF** (descarga directa del informe), además de impresión.
- Modo **claro / oscuro**, diseño adaptable y navegación con teclado.
- Funciona **sin conexión**: sin CDN, sin *frameworks*, sin telemetría.

## Requisitos

- **Python 3.9 o superior** — <https://www.python.org/downloads/>.
  En Windows, durante la instalación marca la casilla **«Add python.exe to PATH»**
  (Añadir Python al PATH).
- **Git** — <https://git-scm.com/downloads>. Es necesario porque `pip` descarga el
  proyecto directamente desde GitHub.
- Un navegador moderno (Edge, Chrome, Firefox o Safari).

Para comprobar que están instalados, abre una terminal (en Windows: tecla Windows, escribe
`cmd` y pulsa Intro) y ejecuta:

```cmd
python --version
git --version
```

## Instalación

En el **Símbolo del sistema (CMD)** de Windows —o en una terminal de Linux/macOS— ejecuta
un único comando:

```cmd
pip install git+https://github.com/CyberSutro/ciberevaluador
```

> Si `pip` no se reconoce, usa `python -m pip install git+https://github.com/CyberSutro/ciberevaluador`.
> En Linux/macOS puede que debas usar `python3` y `pip3`.

## Uso

Inicia la aplicación con:

```cmd
ciberevaluador
```

Se abrirá el navegador en `http://127.0.0.1:8765` (o el siguiente puerto libre) con un
**enlace de acceso personal** del tipo `http://127.0.0.1:8765/#acceso=…`. La terminal muestra
ese enlace y la carpeta de datos. **Pulsa Ctrl+C en la terminal para salir.**

Si el navegador no se abre solo, copia el enlace completo que muestra la terminal (con la parte
`#acceso=…`). El enlace sirve **una sola vez**: después, ese navegador recuerda el acceso
mientras la app siga en marcha y puedes volver a entrar en `http://127.0.0.1:8765`. Si ves el
aviso «Esta pestaña no tiene acceso», cierra la app con Ctrl+C y vuelve a iniciarla.

### Si el comando `ciberevaluador` no se reconoce

Al instalar, `pip` puede mostrar un aviso como este:

```text
WARNING: The script ciberevaluador.exe is installed in
'C:\Users\TuUsuario\AppData\Roaming\Python\Python3XX\Scripts' which is not on PATH.
```

Significa que el ejecutable se instaló en una carpeta `Scripts` que no está en el `PATH`, por
lo que Windows no lo encuentra. Tienes dos opciones:

1. **Ejecutarlo a través de Python** (funciona siempre):

   ```cmd
   python -m ciberevaluador
   ```

2. Añadir la carpeta indicada en el aviso a la variable de entorno `PATH` (Configuración →
   Sistema → Información → Configuración avanzada del sistema → Variables de entorno) y abrir
   una terminal nueva.

### Opciones de la línea de comandos

```text
ciberevaluador [--puerto N] [--no-navegador] [--datos RUTA] [--version]
```

| Opción | Descripción |
|---|---|
| `--puerto N` | Puerto en el que escucha el servidor local. Por defecto `8765`; si está ocupado, se prueban los 20 siguientes. |
| `--no-navegador` | No abre el navegador automáticamente (abre tú la URL que se muestra). |
| `--datos RUTA` | Carpeta donde guardar las evaluaciones, en lugar de la predeterminada. |
| `--version` | Muestra la versión instalada y termina. |
| `-h`, `--help` | Muestra la ayuda. |

Ejemplo:

```cmd
ciberevaluador --puerto 9000 --datos "D:\Auditorias\evaluaciones"
```

## Actualización

Para instalar la última versión publicada:

```cmd
pip install --upgrade --force-reinstall git+https://github.com/CyberSutro/ciberevaluador
```

Tus evaluaciones no se pierden: se guardan fuera de la carpeta de instalación.

## Desinstalación

```cmd
pip uninstall ciberevaluador
```

La desinstalación **no borra** tus evaluaciones. Si también quieres eliminarlas, borra
manualmente la carpeta de datos (ver la sección siguiente).

## Dónde se guardan los datos

Cada evaluación se guarda como un archivo JSON (`<id>.json`) en:

| Sistema | Carpeta |
|---|---|
| Windows | `%APPDATA%\ciberevaluador\evaluaciones` (p. ej. `C:\Users\TuUsuario\AppData\Roaming\ciberevaluador\evaluaciones`) |
| Linux / macOS | `~/.ciberevaluador/evaluaciones` |
| Personalizada | La indicada con `--datos RUTA` |

La carpeta se crea automáticamente. La ruta exacta se muestra al arrancar la aplicación.
Para hacer copias de seguridad, copia esa carpeta o exporta cada evaluación a JSON desde la
interfaz (después podrás importarla en otro equipo).

## Metodología de puntuación

Resumen de las fórmulas (idénticas a la hoja original de AuditScripts; detalle completo en
[`docs/ESPECIFICACION.md`](docs/ESPECIFICACION.md), sección 4):

**Respuestas.** Cada salvaguarda se valora en cuatro dimensiones con cinco opciones cada una
(de «Sin política / No implementado…» a «Política escrita y aprobada / Implementado en todos
los sistemas…»), con puntajes **0; 0,25; 0,5; 0,75; 1**. Las dimensiones marcadas «No aplica»
(automatización y reporte en 68 salvaguardas) se excluyen de todos los promedios. El valor
inicial es 0.

**Por control.**

- Política, implementación, automatización y reporte = promedio de las salvaguardas del control.
- **Riesgo cubierto** = promedio de esas cuatro cifras; **riesgo aceptado** = 1 − riesgo cubierto.
- IG1 / IG2 / IG3 del control = promedio de la *implementación* de las salvaguardas de cada grupo.

**Globales.**

- **IG1, IG2, IG3** = promedio de los valores IG de los controles que tienen salvaguardas de ese grupo.
- **Cinco niveles de madurez** (promedios sobre todas las salvaguardas, no promedios de promedios):
  1. Políticas completas — política de las 153 salvaguardas.
  2. Controles 1–5 implementados — implementación de los controles 1 a 5.
  3. Todos los controles implementados — implementación de los controles 6 a 18 (como en el original).
  4. Todos los controles automatizados — automatización aplicable.
  5. Todos los controles reportados — reporte aplicable.
- **Calificación de madurez** = suma de los cinco niveles (**escala 0–5**).

**MITRE ATT&CK®.** Para 11 tácticas se calcula una capacidad **preventiva** y otra
**detectiva**, como promedio de la implementación de determinados controles (por ejemplo,
«Acceso inicial»: preventiva con los controles 2, 4, 5, 7 y 9; detectiva con 1 y 8). Se
clasifica como **Baja** (≤ 0,25), **Moderada** (≤ 0,75) o **Alta** (> 0,75).

### Verificación contra el Excel original

La puntuación se verificó contra las fórmulas del Excel original de AuditScripts, recalculadas con LibreOffice,
en 9 escenarios (1.917 valores comparados) con `herramientas/verificar_contra_excel.py`. Todo coincide salvo
una diferencia intencionada: en la hoja **CSC #15** del original, «All Policies Approved» usa
`=AVERAGE(K21:L27)` (mezcla políticas e implementación por error) en lugar de `K21:K27`. CiberEvaluador usa
la fórmula correcta, así que en el control 15 «Políticas» y «Riesgo cubierto» pueden diferir del original.
Los valores globales (madurez, niveles, IG y ATT&CK) no se ven afectados.

## Privacidad

- **Todo es local.** El servidor escucha únicamente en `127.0.0.1` (tu propio equipo) y no
  es accesible desde la red.
- **Sin telemetría**, sin analíticas, sin cuentas y sin conexiones a servicios externos.
  La interfaz no carga recursos de Internet.
- Las evaluaciones solo se guardan en tu carpeta de datos y solo salen de ella si tú las
  exportas.
- El servidor aplica medidas contra ataques desde otras páginas web (validación de `Host` y
  `Origin`, política de seguridad de contenido estricta).
- **Clave de sesión.** Cada vez que se inicia, el servidor genera una clave aleatoria que
  exige en todas las peticiones a la API. El navegador la obtiene con el código de un solo uso
  del enlace de acceso. Así, otros usuarios o programas del mismo equipo no pueden leer,
  modificar ni borrar tus evaluaciones aunque puedan conectarse a `127.0.0.1`.

## Desarrollo

```bash
git clone https://github.com/CyberSutro/ciberevaluador
cd ciberevaluador
python -m venv .venv
# Windows:  .venv\Scripts\activate      Linux/macOS:  source .venv/bin/activate
pip install -e .
pip install pytest
pytest
```

Con `pip install -e .` los cambios en el código se aplican sin reinstalar. La prueba de
paridad entre la puntuación en Python y en JavaScript requiere [Node.js](https://nodejs.org/)
(si no está, se omite).

Estructura principal:

```text
ciberevaluador/
├─ ciberevaluador/        paquete Python (CLI, servidor, almacén, puntuación, exportación)
│  ├─ data/               controles_v8.json (texto de CIS y metadatos de AuditScripts)
│  └─ static/             interfaz web (HTML, CSS y JavaScript sin dependencias)
├─ tests/                 pruebas con pytest
└─ docs/                  especificación técnica
```

Lee [CONTRIBUIR.md](CONTRIBUIR.md) antes de enviar cambios y consulta el
[registro de cambios](CHANGELOG.md).

## Créditos y licencias

- **Código de CiberEvaluador:** [GNU GPL v3.0 o posterior](LICENSE).
- **CIS Critical Security Controls® v8:** © Center for Internet Security, Inc., bajo
  [CC BY-NC-ND 4.0](https://creativecommons.org/licenses/by-nc-nd/4.0/). El texto de los
  controles y salvaguardas se incluye **sin modificar y en inglés**, solo para **uso no
  comercial**. <https://www.cisecurity.org/controls>
- **CIS Controls Initial Assessment Tool v8.0a:** de [AuditScripts](https://www.auditscripts.com/),
  bajo [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Su metodología
  (escalas, fórmulas, niveles de madurez, mapeo ATT&CK y sensores) se ha adaptado y traducido
  al español; las adaptaciones se distribuyen bajo GPLv3, licencia compatible con CC BY-SA 4.0.
- **MITRE ATT&CK®:** © The MITRE Corporation, usado conforme a sus
  [términos de uso](https://attack.mitre.org/resources/legal-and-branding/terms-of-use/).
  <https://attack.mitre.org/>

CIS®, CIS Controls® y CIS Critical Security Controls® son marcas registradas del Center for
Internet Security, Inc. MITRE ATT&CK® es marca registrada de The MITRE Corporation. Para usar
la herramienta con fines comerciales, consulta antes con CIS.

Atribuciones completas y condiciones en **[AVISO_LEGAL.md](AVISO_LEGAL.md)**.

---

*Herramienta independiente. No está afiliada ni respaldada por el Center for Internet
Security® ni por AuditScripts.*
