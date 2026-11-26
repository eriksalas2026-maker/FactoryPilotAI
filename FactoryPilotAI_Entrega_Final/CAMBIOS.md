# Revisión técnica — FactoryPilot AI 2.1

Base auditada: `FactoryPilotAI-main(1).zip`, exportación del repositorio con commit `78c9bf09e5df8d1f821a5ef9a8cb47df203357f8`. La base contiene los modelos `Línea inicial` y `Validación matemática` con datos de demostración. Se conservaron sus datos. No se modificó el ZIP original ni el repositorio remoto.

## Hallazgos y correcciones

| Prioridad | Hallazgo en 2.0 | Corrección en 2.1 |
|---|---|---|
| Alta | Ollama reemplazaba y ejecutaba el texto de usuario sin confirmación. | Reglas deterministas primero; la IA propone comandos validados que se muestran y requieren confirmación. Modo explícito Ollama para demostrar IA. |
| Alta | Validación mediante `assert`, conversiones permisivas, errores internos devueltos al cliente. | Validación centralizada, tipos/rangos/precisión, límites de entrada, errores HTTP y mensajes internos no expuestos. |
| Alta | `DEBUG=True` y clave fija de demostración en el ZIP. | `DEBUG=False`, clave local generada o variable de entorno, hosts exactos y protección HTTPS opcional con contraseña. |
| Alta | Resultados y gráficos podían quedarse en pantalla después de modificar el modelo. | Invalida resultados, propuestas, comparación y reproducción cuando cambian parámetros. Bloquea acciones mientras se procesa una solicitud. |
| Media | Reproducción avanzaba un grupo de eventos por intervalo, no por tiempo simulado. Pausar no permitía continuar. | Reloj simulado continuo, pausa/continuación, control dinámico de velocidad, ir al final y verificación del contador. |
| Media | Tiempos en coma flotante y eventos redondeados antes de mostrar. | SimPy usa ticks enteros en milésimas de minuto; las finalizaciones justo en el horizonte se conservan. |
| Media | Límite de 29 operarios en la interfaz frente a 30 en el motor, y redibujado de campos duplicado. | Límite consistente de 30, estado centralizado de estaciones y asignaciones, actualización del total. |
| Media | Visualización de estaciones y navegación poco adaptadas a pantallas estrechas; mensajes de error solo al final. | Interfaz responsive, estados visibles, navegación lateral, etiquetas y avisos; controles de accesibilidad y estado. |
| Media | Comparaciones no aplicables desde la tabla; sin exportación. | Aplicar escenario y exportar CSV. Solo el escenario inicial devuelve todos los eventos para reducir tamaño de respuesta. |
| Media | Nombres de estación codificados en ejemplos del prompt. | El intérprete resuelve nombres actuales; el prompt incluye el modelo vigente. No usa `eval` ni ejecuta código generado. |
| Media | MCP probaba dos herramientas, sin validación centralizada de entrada. | Seis herramientas conservadas, estado protegido por bloqueo, invalidación de resultados y prueba de protocolo ampliada. |
| Media | Librerías OpenAI y Google GenAI declaradas pero no usadas; error de Ollama podía impedir instalación base. | Dependencias reducidas a Django, SimPy y MCP; fallo de instalación de IA avisa y permite el modo por reglas. |

## Pruebas efectivamente realizadas

- `python -m unittest simulador.test_reglas -v`: **15 pruebas OK**. Incluyen órdenes compuestas, estación por nombre, asignaciones, negativos, decimales, límites, negación y rechazo de órdenes parciales.
- `python -m compileall -q factorypilot simulador manage.py mcp_server.py probar_mcp.py`: **OK** (sintaxis, no importaciones completas).
- `node --check` sobre el JavaScript extraído de `templates/index.html`: **OK**.
- `CHROMIUM_PATH=/usr/bin/chromium python pruebas/prueba_interfaz.py`: **OK**, navegador Chromium con respuestas de API de prueba en memoria. Verificó constructor, límites, personal, simulación visual con fixture, pausa/continuación, contador final, CSV, invalidación, carga, comparación, confirmación/cancelación de propuesta, guardado y ancho móvil de 390 px. No verifica Django ni SimPy en ejecución.
- SQLite: comprobación de integridad y conservación de registros de demostración.

## Pruebas agregadas para ejecutar en el equipo

`verificar.bat` ejecuta Django check, suite de pruebas del motor y API (incluye producción de referencia, límites, CSRF, acceso externo, persistencia, IA con mock y fallback), y cliente MCP real. Ejecute también IA real y dos órdenes de voz en Chrome/Edge, revise reproducción con 78 productos en el caso de validación y pruebe exportación CSV.

**Bloqueo del entorno:** no estaban instalados Django, SimPy ni MCP; el intento de instalación por pip no encontró distribuciones en el índice disponible. No se afirma haber ejecutado el backend actualizado ni el servidor MCP real. Tampoco se probó Ollama, micrófono, PowerShell/BAT o un túnel externo. El código es una revisión funcional con pruebas disponibles, no una certificación de producción.

## Actualización y respaldo

Extraiga esta versión en una carpeta nueva; no sobrescriba la copia original. Los dos modelos de demostración del ZIP original están incluidos. Si creó modelos adicionales posteriormente, detenga Django y haga una copia de seguridad de `db.sqlite3` antes de migrarlos. Las migraciones no cambiaron en esta revisión. No publique bases con datos privados. Si compartió una clave de Gemini en capturas o terminal, revoque esa clave desde su proveedor; la versión 2.1 no la necesita.
