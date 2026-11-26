# FactoryPilot AI 2.1

Simulador inteligente de líneas productivas — prototipo académico UPEC, Ingeniería en Logística y Transporte, 2026.

**Integrantes (según la documentación original):** Christina, Fernanda, Paulina y María José.

## Objetivo

Apoyar decisiones de logística de producción mediante un modelo configurable de eventos discretos: analizar producción, esperas, utilización y alternativas de asignación de recursos. SimPy calcula los resultados; Ollama únicamente interpreta instrucciones.

## Instalación en Windows

1. Extraiga el ZIP. Entre en `FactoryPilotAI_Entrega_Final`, donde se encuentra `manage.py`.
2. Instale [Python 3.13](https://www.python.org/downloads/) (incluya el lanzador `py`) y, para IA generativa local, [Ollama](https://ollama.com/download/windows). Chrome o Edge recomendado para voz.
3. Ejecute `instalar.bat`. Se crea `.venv`, se instalan Django, SimPy y MCP, se aplican migraciones y se ejecutan pruebas. Ollama y su modelo Qwen2.5:1.5b son opcionales para el modo por reglas. Se necesita Internet para instalar las dependencias y descargar el modelo.
4. Ejecute `iniciar.bat`. Abra http://127.0.0.1:8000/ si el navegador no abre automáticamente. Mantenga la terminal abierta.
5. Para verificar el sistema, ejecute `verificar.bat`. Este archivo ejecuta las pruebas de Django y una prueba real de las seis herramientas MCP. No necesita tener el servidor web iniciado.

Si desea configurar Ollama manualmente, abra PowerShell y ejecute `ollama pull qwen2.5:1.5b`. No se requiere clave API para el modelo local. Python, Ollama y el modelo no vienen incluidos en el ZIP. VS Code es opcional.

## Manual de usuario

- **Constructor:** edite de 3 a 6 estaciones desde la interfaz, cambie orden, tiempos y nombres. El motor también admite 1 o 2 estaciones para pruebas y MCP. Configure personal compartido o fijo, horas e intervalo de llegada. En modo fijo se calcula el total de personal.
- **Guardar/recuperar:** escriba un nombre y pulse Guardar modelo. Seleccione un modelo en el desplegable. Si cambia el constructor, los resultados anteriores se invalidan para evitar interpretaciones equivocadas.
- **Simulación:** pulse Simular. La reproducción sigue el reloj del registro de eventos; incluye pausa, continuación, cambio de velocidad e ir al final. Una estación puede estar procesando, esperando recursos o disponible. El dibujo muestra como máximo tres cajas en cola; el contador indica la cola completa.
- **Indicadores:** producción, productividad, espera, pendientes, utilización de recursos, llegadas, permanencia, utilización por estación y proyección de cinco jornadas. Exporte CSV compatible con hojas de cálculo; si hay comparación, exporta los tres escenarios.
- **Escenarios:** inicial, un operario adicional (hasta 30), y mejora de la estación más lenta (20 % menos tiempo) junto con el incremento de personal. Puede aplicar un escenario al constructor y volver a simular. La recomendación prioriza producción, luego menos personal, luego menos espera; no evalúa costos.
- **Asistente:** seleccione modo automático, Ollama o solo reglas. Las órdenes claras se procesan con reglas; una propuesta generada por Ollama debe revisarse y confirmarse antes de ejecutar. Si Ollama falla, el intérprete determinista sigue disponible.

Ejemplos de texto/voz:

- `Necesito cinco trabajadores y simula seis horas`
- `Estación 2 a 5 minutos`
- `Reduce ensamblaje a cinco minutos`
- `Asigna 2 operarios a estación 2`
- `Llegadas cada 3 minutos`
- `Compara escenarios`

Para demostrar IA generativa, seleccione **Interpretar con Ollama**, escriba una orden, revise la propuesta y pulse **Confirmar y aplicar**. La selección **Automática** prioriza reglas para reducir latencia y errores. Para voz, pulse el micrófono, permita su uso, revise la transcripción y ejecute; opcionalmente active Ejecutar al reconocer voz. Web Speech API depende de los permisos, navegador y posiblemente Internet. No se garantiza reconocimiento perfecto.

## Caso de referencia y validación matemática

Tres estaciones: Preparación 4 min, Ensamblaje 6 min, Inspección 5 min; 8 horas; llegadas cada 4 min. Resultados de referencia observados en la versión 2.0 del equipo de desarrollo, usados como regresión de la 2.1:

| Escenario | Operarios compartidos | Producción | Espera media (min) |
|---|---:|---:|---:|
| Inicial | 2 | 63 | 38.91 |
| Más operarios | 3 | 78 | 22.65 |
| Mejora de estación | 3 | 94 | 15.41 |

Para la validación con un operario por estación: primer producto termina en minuto 15; el cuello de botella es Ensamblaje (6 min). Producción `1 + floor((480-15)/6) = 78`. Llegadas 120, pendientes 42, productividad 9.75 unidades/h, proyección 390. La animación debe terminar con 78 productos. El caso se conserva en SQLite con el nombre `Validación matemática`. En la nueva versión, ejecutar las pruebas en Windows para comprobar estos valores con SimPy real.

## Supuestos

Flujo secuencial; tiempos deterministas; una máquina por estación; una unidad a la vez por máquina; colas ilimitadas; sin averías ni traslados; línea inicialmente vacía. Las llegadas se contabilizan antes del horizonte y las finalizaciones hasta el horizonte inclusive. Se trabaja con milésimas de minuto para evitar desviaciones por coma flotante. La espera corresponde a operaciones que iniciaron procesamiento (incluidas las que comienzan justo al cierre); permanencia a productos terminados. La proyección es producción diaria × 5 con jornadas independientes e iguales, no aprendizaje automático. Más operarios fijos no generan capacidad adicional de máquina. El modelo no incluye costos ni validación con una planta real.

## MCP

Servidor stdio local: `mcp_server.py`. Herramientas: `configurar_modelo`, `consultar_modelo`, `asignar_operarios`, `ejecutar_simulacion`, `comparar_escenarios`, `consultar_resultados`. El estado de MCP es independiente del constructor web; ambos usan el mismo motor y la misma validación. La prueba `probar_mcp.py` comprueba las seis herramientas y valores de referencia; ejecute desde PowerShell:

```powershell
.\.venv\Scripts\python.exe probar_mcp.py
```

En un cliente MCP compatible, utilice la ruta absoluta del intérprete del entorno virtual y como argumento la ruta absoluta de `mcp_server.py`. No exponga MCP ni Ollama directamente a Internet.

## Demostración remota (opcional)

Por defecto Django solo acepta localhost/127.0.0.1 y `DEBUG=False`. Se crea una clave de Django local `.django-secret` (no subir a GitHub). No se necesita modificar `settings.py` cada vez que cambia el túnel.

Si dispone de autorización para compartir temporalmente el aplicativo y un túnel HTTPS protegido por control de acceso (Cloudflare Access u otro equivalente), mantenga el túnel dirigido exclusivamente a `http://127.0.0.1:8000`. No use opciones que reescriban el Host a localhost. No abra el puerto del servidor en el router ni desactive el firewall.

Detenga primero el servidor local. Desde PowerShell ejecute ` .\iniciar_publico.ps1 ` si la política de ejecución institucional lo permite. El script solicita la URL base HTTPS del túnel y una contraseña de demostración (al menos 12 caracteres, no se escribe en el código). Django acepta solo ese dominio HTTPS en modo remoto y solicita usuario `demo` y contraseña. Mantenga la terminal y Ollama activos. En otra ventana compruebe que el enlace solicita autenticación antes de permitir acceso; pruebe también una ventana privada sin credenciales. Comparta el enlace y la contraseña por canales separados, solo con los usuarios autorizados.

El script no crea el túnel, no modifica la red y no evita bloqueos institucionales. El enlace y la autenticación remota deben comprobarse en el equipo. Es una demostración, no un despliegue de producción: la base SQLite es compartida, no hay cuentas individuales, no hay limitación de frecuencia distribuida, el servidor de desarrollo no está diseñado para alta concurrencia. Utilice solo datos académicos y detenga el túnel al terminar. El modo remoto rechaza el acceso por localhost; para volver al modo local, deténgalo y ejecute `iniciar.bat`.

## Estructura y pruebas

- `factorypilot/`: configuración y protección de demostración HTTPS.
- `simulador/`: motor SimPy, validación común, reglas, IA y API Django.
- `templates/index.html`: interfaz adaptable.
- `db.sqlite3`: dos modelos académicos de ejemplo conservados del ZIP original.
- `instalar.bat`, `iniciar.bat`, `verificar.bat`: instalación, ejecución y verificación.
- `iniciar_publico.ps1`: configuración opcional de acceso externo protegido.
- `mcp_server.py`, `probar_mcp.py`: servidor y prueba MCP.
- `pruebas/prueba_interfaz.py`: prueba UI con API simulada; requiere Playwright y Chromium opcionales.
- `CAMBIOS.md`: revisión, pruebas realizadas y limitaciones.

### Estado de verificación de la versión 2.1

Se ejecutaron 15 pruebas independientes de validación e interpretación de comandos, compilación Python, sintaxis JavaScript y una prueba de interfaz Chromium con API simulada. El entorno de revisión no tenía Django, SimPy ni MCP instalados y el índice de dependencias no permitió instalarlos. Por lo tanto, las pruebas del motor real, Django, MCP real, Ollama, voz con micrófono y scripts de Windows requieren ejecución en el equipo del usuario. Consulte `CAMBIOS.md`.

No se incluye `.venv`, bytecode, claves API, tokens, modelos de IA descargados ni la clave local de Django. Se conserva la estructura del repositorio original.
