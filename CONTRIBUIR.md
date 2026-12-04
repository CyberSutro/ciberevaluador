# Cómo contribuir a CiberEvaluador

¡Gracias por tu interés! Toda contribución es bienvenida: avisos de errores, propuestas,
mejoras de la documentación o código.

## Reportar un error o proponer una mejora

1. Busca primero en los *issues* del repositorio por si ya está reportado.
2. Abre un *issue* nuevo indicando:
   - versión de CiberEvaluador (`ciberevaluador --version`), sistema operativo y versión de Python;
   - pasos para reproducir el problema, qué esperabas y qué ocurrió;
   - mensajes de error de la consola o del navegador (F12 → Consola), si los hay.
3. **No adjuntes evaluaciones reales** de tu organización: pueden contener información sensible.
   Si necesitas un ejemplo, crea una evaluación de prueba con datos ficticios.

Si crees haber encontrado un problema de seguridad, no lo publiques en un *issue* abierto:
contacta en privado con la persona mantenedora (por ejemplo, mediante un aviso de seguridad
privado de GitHub).

## Preparar el entorno de desarrollo

```bash
git clone https://github.com/CyberSutro/ciberevaluador
cd ciberevaluador
python -m venv .venv
# Windows:  .venv\Scripts\activate      Linux/macOS:  source .venv/bin/activate
pip install -e .
pip install pytest
pytest
```

La prueba de paridad entre Python y JavaScript (`tests/test_paridad_js.py`) necesita
[Node.js](https://nodejs.org/); si no está instalado, se omite automáticamente.

## Estilo y normas

- **Idioma**: la interfaz, los mensajes, la documentación, los comentarios y los *docstrings*
  se escriben en **español**.
- **Python**: compatible con Python 3.9 o superior, estilo PEP 8, sin dependencias nuevas
  (la única externa es `openpyxl`). El servidor usa solo la biblioteca estándar.
- **Frontend**: HTML, CSS y JavaScript *vanilla*, sin *frameworks*, CDN ni pasos de compilación.
  Respeta la política CSP: nada de scripts ni estilos en línea (`style="..."`, `onclick=...`)
  y nunca `innerHTML` con datos del usuario o de los JSON.
- **Puntuación**: la lógica existe en `ciberevaluador/puntuacion.py` y en
  `ciberevaluador/static/js/puntuacion.js`; cualquier cambio debe aplicarse en ambas y
  mantener resultados idénticos (lo verifica la prueba de paridad). Las fórmulas deben seguir
  reproduciendo la hoja original de AuditScripts (ver `docs/ESPECIFICACION.md`).
- Añade o actualiza pruebas en `tests/` para todo cambio de comportamiento, y comprueba que
  `pytest` pasa antes de enviar tu *pull request*.
- Haz *commits* pequeños y con mensajes descriptivos; anota los cambios visibles en `CHANGELOG.md`.

## El texto de CIS no se modifica ni se traduce

Los títulos de los 18 controles y el texto de las 153 salvaguardas son obra del Center for
Internet Security® y se distribuyen bajo **CC BY-NC-ND 4.0** (sin obras derivadas). Por ello:

- **No modifiques, resumas ni traduzcas** ese texto en `ciberevaluador/data/controles_v8.json`
  ni en la interfaz. Se muestra siempre en inglés original (con `lang="en"`).
- Sí puedes traducir o mejorar todo lo demás: etiquetas, escalas, funciones NIST, sensores,
  ayudas y documentación (material de AuditScripts bajo CC BY-SA 4.0 o propio).
- No añadas logotipos ni otros elementos de marca de CIS, AuditScripts o MITRE.

Consulta [AVISO_LEGAL.md](AVISO_LEGAL.md) para más detalles.

## Licencia de las contribuciones

Al enviar una contribución aceptas que se distribuya bajo la licencia del proyecto,
**GNU GPL v3.0 o posterior** (ver [LICENSE](LICENSE)).
