"""Servidor MCP local por stdio; estado propio, independiente de SQLite/web."""
from mcp.server.fastmcp import FastMCP
from simulador.motor import simular, DEFAULT, comparar
from simulador.validacion import normalizar_modelo, numero
from copy import deepcopy
from threading import RLock

mcp = FastMCP('FactoryPilot AI')
modelo = normalizar_modelo(DEFAULT)
ultimo_resultado = None
lock = RLock()


@mcp.tool()
def configurar_modelo(estaciones: list[dict], operarios: int, horas: float = 8,
                      llegada: float = 4, modo_operarios: str = 'compartidos') -> dict:
    """Configura una línea; para modalidad asignados incluya operarios por estación."""
    global modelo, ultimo_resultado
    nuevo = normalizar_modelo(dict(estaciones=estaciones, operarios=operarios, horas=horas,
                                  llegada=llegada, modo_operarios=modo_operarios))
    with lock:
        modelo = nuevo
        ultimo_resultado = None
        return deepcopy(modelo)


@mcp.tool()
def consultar_modelo() -> dict:
    """Devuelve una copia de la configuración actual de esta sesión MCP."""
    with lock:
        return deepcopy(modelo)


@mcp.tool()
def asignar_operarios(cantidad: int, estacion: int = 0) -> dict:
    """Configura personal compartido (estacion=0) o personal fijo (estaciones desde 1)."""
    global modelo, ultimo_resultado
    cantidad = numero(cantidad, 'Operarios', 1, 30, entero=True)
    with lock:
        nuevo = deepcopy(modelo)
        estacion = numero(estacion, 'Estación', 0, len(nuevo['estaciones']), entero=True)
        if estacion == 0:
            nuevo.update(operarios=cantidad, modo_operarios='compartidos')
        else:
            nuevo['modo_operarios'] = 'asignados'
            for s in nuevo['estaciones']:
                s.setdefault('operarios', 1)
            nuevo['estaciones'][estacion-1]['operarios'] = cantidad
            nuevo['operarios'] = sum(s['operarios'] for s in nuevo['estaciones'])
        modelo = normalizar_modelo(nuevo)
        ultimo_resultado = None
        return deepcopy(modelo)


@mcp.tool()
def ejecutar_simulacion() -> dict:
    """Ejecuta SimPy para la configuración actual y devuelve indicadores."""
    global ultimo_resultado
    with lock:
        ultimo_resultado = simular(modelo, incluir_eventos=False)
        ultimo_resultado.pop('eventos', None)
        return deepcopy(ultimo_resultado)


@mcp.tool()
def comparar_escenarios() -> list:
    """Calcula tres escenarios sin modificar el modelo actual."""
    with lock:
        escenarios = comparar(modelo)
    for escenario in escenarios:
        escenario['resultado'].pop('eventos', None)
    return escenarios


@mcp.tool()
def consultar_resultados() -> dict:
    """Consulta el último resultado; se invalida al modificar el modelo."""
    with lock:
        return deepcopy(ultimo_resultado) if ultimo_resultado is not None else {'mensaje': 'Primero ejecuta una simulación'}


if __name__ == '__main__':
    mcp.run(transport='stdio')
