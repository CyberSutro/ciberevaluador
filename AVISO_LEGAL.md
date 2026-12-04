# Aviso legal, atribuciones y licencias de terceros

CiberEvaluador combina **código propio** con **material de terceros** que tiene licencias
distintas. Este documento detalla qué se usa, de quién es, bajo qué licencia y qué
condiciones implica. No constituye asesoramiento jurídico.

## Resumen

| Material | Titular | Licencia | Cómo se usa |
|---|---|---|---|
| Código fuente de CiberEvaluador | Los autores de CiberEvaluador | [GPL-3.0-or-later](LICENSE) | Propio |
| Títulos de los 18 controles y texto de las 153 salvaguardas de los CIS Critical Security Controls v8 | Center for Internet Security, Inc. | [CC BY-NC-ND 4.0](https://creativecommons.org/licenses/by-nc-nd/4.0/deed.es) | Incluido **sin modificar** y en inglés; solo uso no comercial |
| Metodología de la *CIS Controls Initial Assessment Tool v8.0a* (escalas, fórmulas, niveles de madurez, mapeo ATT&CK, columna «Sensor o línea base», asignaciones NIST CSF e IG) | AuditScripts | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/deed.es) | Adaptado y traducido al español; las adaptaciones se distribuyen bajo GPLv3 |
| Nombres de tácticas de MITRE ATT&CK® | The MITRE Corporation | [Términos de uso de ATT&CK](https://attack.mitre.org/resources/legal-and-branding/terms-of-use/) | Nombres traducidos al español, con atribución |

---

## 1. CIS Critical Security Controls® v8

- **Obra:** CIS Critical Security Controls® Version 8 (CIS Controls® v8).
- **Titular:** © Center for Internet Security, Inc. (CIS®). Todos los derechos no concedidos
  expresamente por la licencia quedan reservados a su titular.
- **Licencia:** Creative Commons Reconocimiento-NoComercial-SinObraDerivada 4.0 Internacional
  (**CC BY-NC-ND 4.0**) — <https://creativecommons.org/licenses/by-nc-nd/4.0/>.
- **Fuente:** <https://www.cisecurity.org/controls>.

**Qué se incluye.** El número y el título de cada uno de los 18 controles y el texto de cada
una de las 153 salvaguardas (*safeguards*), almacenados en
`ciberevaluador/data/controles_v8.json` y mostrados en la interfaz y en el Excel exportado.

**Cómo se respeta la licencia.**

- **Sin modificar (ND):** el texto se reproduce literalmente, en su idioma original (inglés),
  **sin traducir, resumir ni alterar**. Los únicos cambios son técnicos de formato
  (presentación en pantalla, tablas o celdas), permitidos expresamente por la sección 2(a)(4)
  de la licencia. Las traducciones que acompañan a la interfaz (etiquetas, escalas, funciones
  NIST, sensores) no traducen ni sustituyen el texto de CIS.
- **Resúmenes en español:** junto a cada control y salvaguarda se muestra un breve resumen
  orientativo **redactado por CiberEvaluador con sus propias palabras** (archivo
  `ciberevaluador/data/resumenes_es.json`, bajo GPLv3). No es una traducción del texto de CIS,
  no lo reemplaza y se presenta siempre separado y rotulado; el texto de referencia para
  evaluar es el original en inglés, que se muestra completo y sin cambios al lado.
- **No comercial (NC):** este material solo puede usarse con fines **no comerciales**. Esta
  restricción acompaña al texto de CIS en cualquier redistribución de CiberEvaluador, con
  independencia de que el código se publique bajo GPLv3 (ver la sección 5).
- **Reconocimiento (BY):** se atribuye a CIS en este archivo, en el `README.md`, en la sección
  «Créditos y licencias» de la aplicación y en la hoja «Créditos» del Excel exportado.

**Marcas.** CIS®, CIS Controls® y CIS Critical Security Controls® son marcas registradas del
Center for Internet Security, Inc. Se mencionan únicamente para identificar el marco de
referencia (uso nominativo). Por ese motivo el producto se llama *CiberEvaluador* y no incluye
la marca «CIS» en su nombre, ni logotipos ni elementos gráficos de CIS.

**Uso comercial.** Si deseas usar CiberEvaluador (o el texto de los CIS Controls) con fines
comerciales —por ejemplo, en servicios de consultoría o auditoría remunerados, o integrado en
un producto de pago—, **consulta antes con CIS** las condiciones de licencia aplicables:
<https://www.cisecurity.org/controls> y <https://www.cisecurity.org/terms-and-conditions-table-of-contents>.

## 2. AuditScripts — CIS Controls Initial Assessment Tool v8.0a

- **Obra:** *CIS Controls Initial Assessment Tool (v8.0a)*, hoja de cálculo.
- **Autor:** AuditScripts — <https://www.auditscripts.com/>.
- **Licencia:** Creative Commons Reconocimiento-CompartirIgual 4.0 Internacional
  (**CC BY-SA 4.0**) — <https://creativecommons.org/licenses/by-sa/4.0/>.

**Qué se adaptó.** CiberEvaluador reproduce la metodología de esa hoja de cálculo en forma de
aplicación interactiva:

- las **escalas de respuesta** de las cuatro dimensiones (política definida, control
  implementado, automatizado o forzado técnicamente, reportado al negocio) y sus puntajes
  0 / 0,25 / 0,5 / 0,75 / 1, incluidas las celdas «No aplica»;
- las **fórmulas** de puntuación por control (riesgo cubierto y aceptado), por Grupo de
  Implementación (IG1, IG2, IG3) y globales;
- los **cinco niveles de madurez** y la calificación de madurez en escala 0–5;
- el **mapeo de controles a tácticas de MITRE ATT&CK** (capacidad preventiva y detectiva) y
  sus umbrales Baja / Moderada / Alta;
- la columna **«Sensor or Baseline»** («Sensor o línea base») y las asignaciones de función
  NIST CSF y de Grupos de Implementación de cada salvaguarda;
- las instrucciones y definiciones de campos de la hoja *ReadMe*.

**Cambios realizados.** Las escalas, etiquetas, sensores, niveles, instrucciones y nombres de
funciones se han **traducido al español**; la metodología se ha reimplementado en Python y
JavaScript, con interfaz web, persistencia local y exportación. No se han copiado logotipos ni
imágenes de la hoja original.

**Licencia de las adaptaciones.** Creative Commons declaró la **GNU GPL versión 3** como
licencia compatible con CC BY-SA 4.0 (*compatibilidad unidireccional*: se puede licenciar una
adaptación de material CC BY-SA 4.0 bajo GPLv3, pero no al revés). Véase
<https://creativecommons.org/share-your-work/licensing-considerations/compatible-licenses/>.
En consecuencia, las adaptaciones de este material incluidas en CiberEvaluador se distribuyen
bajo **GPL-3.0-or-later**, manteniendo el reconocimiento a AuditScripts y la indicación de que
se ha modificado.

Atribución: *«CIS Controls Initial Assessment Tool v8.0a» de AuditScripts, bajo licencia
CC BY-SA 4.0. Adaptado y traducido al español por los autores de CiberEvaluador.*

## 3. MITRE ATT&CK®

- **Titular:** © The MITRE Corporation.
- **Términos:** <https://attack.mitre.org/resources/legal-and-branding/terms-of-use/>.
- **Fuente:** <https://attack.mitre.org/>.

CiberEvaluador usa únicamente los **nombres de 11 tácticas** de ATT&CK® (por ejemplo,
*Initial Access* → «Acceso inicial»), traducidos al español, para presentar la cobertura
preventiva y detectiva calculada con el mapeo de AuditScripts. MITRE concede una licencia no
exclusiva y gratuita para usar, reproducir y distribuir ATT&CK con la condición de conservar
su aviso de copyright:

> © The MITRE Corporation. This work is reproduced and distributed with the permission of
> The MITRE Corporation.

MITRE ATT&CK® y ATT&CK® son marcas registradas de The MITRE Corporation. MITRE no ha revisado
ni respalda este proyecto.

## 4. Declaración de no afiliación

**Herramienta independiente. No está afiliada ni respaldada por el Center for Internet
Security® ni por AuditScripts.** Tampoco está afiliada ni respaldada por The MITRE Corporation.
Las menciones a estas organizaciones y a sus marcas tienen fines exclusivamente descriptivos y
de atribución.

Los resultados de CiberEvaluador son una **autoevaluación orientativa**: no constituyen una
certificación, auditoría oficial ni declaración de cumplimiento con los CIS Controls ni con
ninguna otra norma.

## 5. Licencia del código y relación entre licencias

El código fuente propio de CiberEvaluador (Python, HTML, CSS, JavaScript, pruebas y
documentación) se distribuye bajo la **GNU General Public License v3.0 o posterior**
(GPL-3.0-or-later). El texto completo está en [LICENSE](LICENSE).

El texto de los CIS Controls **no** pasa a estar bajo GPLv3: se incluye junto al programa como
obra separada que conserva su propia licencia CC BY-NC-ND 4.0. Quien redistribuya
CiberEvaluador debe, por tanto:

1. cumplir la GPLv3 respecto del código y de las adaptaciones del material de AuditScripts;
2. conservar las atribuciones a CIS, AuditScripts y MITRE (este archivo y la sección
   «Créditos y licencias» de la aplicación);
3. no modificar ni traducir el texto de los CIS Controls y no usarlo con fines comerciales
   sin autorización de CIS.

## 6. Ausencia de garantía

CiberEvaluador se ofrece **«tal cual», sin garantía de ningún tipo**, expresa o implícita,
incluidas las de comerciabilidad o idoneidad para un fin determinado, en los términos de las
secciones 15 y 16 de la GPLv3. Del mismo modo, el material de terceros se proporciona sin
garantía por parte de sus titulares, según sus respectivas licencias. Los autores no son
responsables de las decisiones tomadas a partir de los resultados de la herramienta.

## 7. Enlaces

- CIS Critical Security Controls: <https://www.cisecurity.org/controls>
- AuditScripts: <https://www.auditscripts.com/>
- MITRE ATT&CK®: <https://attack.mitre.org/>
- CC BY-SA 4.0: <https://creativecommons.org/licenses/by-sa/4.0/>
- CC BY-NC-ND 4.0: <https://creativecommons.org/licenses/by-nc-nd/4.0/>
- GNU GPL v3: <https://www.gnu.org/licenses/gpl-3.0.html>
