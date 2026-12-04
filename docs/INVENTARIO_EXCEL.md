# Inventario completo del Excel original (AuditScripts v8.0a) → equivalente en CiberEvaluador

Lista de verificación: TODO elemento del Excel debe tener su equivalente en la app (UI y/o exportación .xlsx).
Extraído del archivo original celda por celda, incluidas columnas/filas ocultas, validaciones, formatos condicionales y gráficos.

## Hoja "ReadMe"
| # | Elemento del Excel | Debe existir en la app |
|---|---|---|
| R1 | Título "CIS Controls Initial Assessment Tool (v8.0a)" | Referencia a la herramienta y versión v8.0a en Acerca de/Créditos |
| R2 | Instrucciones (propósito, cómo usar: elegir opciones en CSC #1–#18, el dashboard se calcula solo, uso para medir progreso, ideal automatizar a largo plazo) | Página/modal "Instrucciones" en español con el mismo contenido (traducción permitida, CC BY-SA) |
| R3 | Definición de campos: ID, CIS Control Detail, NIST CSF, Implementation Groups, Sensor or Baseline, Policy Approved/Defined, Control Implemented, Control Automated, Control Reported to Business | Las 9 definiciones en español (en Instrucciones y como ayuda/tooltip junto a cada campo) |
| R4 | "This work is licensed under CC BY-SA 4.0" | Créditos y licencias |

## Hoja "Values" (listas desplegables)
| V1–V4 | 4 escalas × 5 opciones (Política, Implementación, Automatización, Reporte) | Las 20 opciones traducidas, con puntaje 0/0.25/0.5/0.75/1 |

## Hojas "CSC #1" … "CSC #18" (una por control)
| # | Elemento | Debe existir |
|---|---|---|
| C1 | Título "CIS Control #n: <título>" | Título del control (inglés verbatim) + número |
| C2 | "Risk Addressed" (= total del control) y "Risk Accepted" (= 1 − total) | Ambos valores visibles en la vista del control |
| C3 | Gráfico de anillo "Total Implementation of CSC #n" (Risk Addressed vs Risk Accepted) | Gráfico de anillo/donut por control |
| C4 | Tabla: ID, CIS Control Detail, NIST CSF, Implementation Groups, Sensor or Baseline | Todos los campos por salvaguarda (153) |
| C5 | 4 columnas de respuesta con lista desplegable | 4 selectores por salvaguarda |
| C6 | 136 celdas fijas "Not Applicable" (Automatizado y Reportado en 68 salvaguardas), sin lista desplegable | "No aplica" no editable y excluido de promedios |
| C7 | Formato condicional de colores por respuesta: idx0 rojo #E74C3C, idx1 naranja #E67E22, idx2 ámbar #F39C12, idx3 amarillo #F1C40F, idx4 verde #27AE60 | Color de cada opción elegida con esa semántica (rojo→verde) |
| C8 | Filas ocultas de cálculo: All Policies Approved, All Controls Implemented, All Controls Automated, All Controls Reported, Total Percentage Complete, IG1/IG2/IG3 Complete | Los 8 valores visibles por control (UI y Excel exportado) |
| C9 | Columna oculta K–N: puntajes 0–1 por respuesta | Puntaje por salvaguarda (opcional en UI, presente en Excel exportado) |
| C10 | Valor por defecto: "No Policy / Not Implemented / Not Automated / Not Reported" | Por defecto índice 0 |

## Hoja "Dashboard"
| # | Elemento | Debe existir |
|---|---|---|
| D1 | Tabla ATT&CK: 11 tácticas × Capacidad preventiva y detectiva (Low/Moderate/High), con rojo #A20000 para Low | Tabla con las 11 tácticas, colores Baja/Moderada/Alta |
| D2 | Implementation Group Scores (Group #1, #2, #3) | Tarjetas IG1/IG2/IG3 |
| D3 | Gráfico de barras "Implementation Group Scores" | Gráfico de barras IG |
| D4 | Tabla de niveles: Level One…Five con descripción y Score | Tabla de 5 niveles con descripción y puntaje |
| D5 | Gráfico de barras "Maturity Level Aggregate Scores" (5 niveles) | Gráfico de barras de los 5 niveles |
| D6 | "Maturity Rating" = suma, con nota "*Rating is on a 0-5 scale." | Medidor/valor 0–5 con la nota |
| D7 | Gráfico "Implementation Percentage by Control" = **% IMPLEMENTADO** de cada control (S20:S37 → G de "All Controls Implemented"), NO el total | Gráfico de 18 barras con implementado_c (puede mostrarse además el total, pero rotulado distinto) |
| D8 | Línea de licencia CC BY-SA 4.0 | Créditos |

## Excluido a propósito
- Logos/imágenes (3 por hoja): marcas de CIS/AuditScripts → no se copian.
- printerSettings, customXml, calcChain: metadatos sin contenido.
