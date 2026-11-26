"""Prueba real de las seis herramientas por transporte stdio."""
import asyncio
import json
import sys
from pathlib import Path
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


def extraer(r):
    if r.isError:
        raise RuntimeError(str(r.content))
    structured = getattr(r, 'structuredContent', None)
    if structured is not None:
        return structured.get('result', structured) if isinstance(structured, dict) else structured
    texts = [json.loads(c.text) for c in r.content if c.type == 'text']
    return texts[0] if len(texts) == 1 else texts


async def main():
    servidor = StdioServerParameters(command=sys.executable, args=[str(Path(__file__).resolve().with_name('mcp_server.py'))])
    async with stdio_client(servidor) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            herramientas = {h.name for h in (await session.list_tools()).tools}
            esperadas = {'configurar_modelo','consultar_modelo','asignar_operarios','ejecutar_simulacion','comparar_escenarios','consultar_resultados'}
            assert esperadas <= herramientas, herramientas
            print('CONEXION MCP EXITOSA:', ', '.join(sorted(esperadas)))
            async def call(nombre, args=None):
                r = extraer(await session.call_tool(nombre, arguments=args or {}))
                print('OK:', nombre)
                return r
            await call('configurar_modelo', {'estaciones':[{'nombre':'Preparación','tiempo':4},{'nombre':'Ensamblaje','tiempo':6},{'nombre':'Inspección','tiempo':5}], 'operarios':3,'horas':8,'llegada':4})
            assert (await call('consultar_modelo'))['operarios'] == 3
            r = await call('ejecutar_simulacion')
            assert r['produccion'] == 78 and r['pendientes'] == 42, r
            assert (await call('consultar_resultados'))['produccion'] == 78
            a = await call('comparar_escenarios')
            assert isinstance(a,list) and len(a) == 3, a
            assert (await call('asignar_operarios', {'cantidad':1,'estacion':2}))['modo_operarios'] == 'asignados'
            assert 'mensaje' in await call('consultar_resultados')
            r = await call('ejecutar_simulacion')
            assert r['produccion'] == 78 and r['pendientes'] == 42
            print('Producción:',r['produccion'], '| Pendientes:',r['pendientes'], '| Productividad:',r['productividad'])
            print('PRUEBA MCP COMPLETADA')


if __name__ == '__main__':
    asyncio.run(main())
