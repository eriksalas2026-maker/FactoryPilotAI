"""Prueba UI con API simulada; NO certifica Django/SimPy/Ollama reales.
Ejecutar con Playwright y Chromium instalados: python pruebas/prueba_interfaz.py
"""
import json
from pathlib import Path
from copy import deepcopy
from playwright.sync_api import sync_playwright
import os

ROOT=Path(__file__).resolve().parents[1]
HTML=(ROOT/'templates/index.html').read_text().replace('{% csrf_token %}', '<input type="hidden" name="csrfmiddlewaretoken" value="fixture">')
BASE={'estaciones':[{'nombre':'Preparación','tiempo':4},{'nombre':'Ensamblaje','tiempo':6},{'nombre':'Inspección','tiempo':5}], 'operarios':2,'horas':8,'llegada':4,'modo_operarios':'compartidos'}


def fixture_result(m):
    # Un único producto atraviesa todas las estaciones. Fixture para probar la interfaz.
    events=[];t=0
    for j,s in enumerate(m['estaciones']):
        events.extend([[t,1,j,'espera'],[t,1,j,'proceso']]);t+=s['tiempo'];events.append([t,1,j,'salida'])
    events.append([t,1,-1,'terminado'])
    return {'produccion':1,'llegadas':1,'pendientes':0,'productividad':.125,'espera':0,'permanencia':t,'utilizacion_operarios':1,'estaciones':[{'nombre':s['nombre'],'utilizacion':1,'espera':0,'operarios_asignados':s.get('operarios')} for s in m['estaciones']], 'eventos':events,'horizonte_minutos':m['horas']*60,'modelo':m,'prediccion_5_jornadas':5}


def main():
    errores=[]
    # Intercepta fetch en memoria antes de cargar el HTML. Sin servidor ni red.
    mock_js = """
    window.__requests=[];
    const fixtureBase = %s;
    function fixtureResult(m){let t=0,events=[];m.estaciones.forEach((s,j)=>{events.push([t,1,j,'espera'],[t,1,j,'proceso']);t+=s.tiempo;events.push([t,1,j,'salida']);});events.push([t,1,-1,'terminado']);return {produccion:1,llegadas:1,pendientes:0,productividad:.125,espera:0,permanencia:t,utilizacion_operarios:1,estaciones:m.estaciones.map(s=>({nombre:s.nombre,utilizacion:1,espera:0,operarios_asignados:s.operarios??null})),eventos:events,horizonte_minutos:m.horas*60,modelo:m,prediccion_5_jornadas:5};}
    window.fetch=async (url,opts)=>{let d=JSON.parse(opts.body);window.__requests.push(d);let m=d.modelo||fixtureBase,out;
      if(d.accion==='listar')out={modelos:[{nombre:'Modelo de prueba',datos:fixtureBase}]};
      else if(d.accion==='simular')out=fixtureResult(m);
      else if(d.accion==='comparar')out={escenarios:['Inicial','Más operarios','Mejora de estación'].map(nombre=>({nombre,modelo:m,resultado:fixtureResult(m)}))};
      else if(d.accion==='guardar')out={ok:true,mensaje:'Modelo guardado.'};
      else if(d.accion==='asistente')out={modelo:m,propuesta:'asigna 5 operarios; simula 6 horas',cambios:['5 operarios','Jornada 6 horas'],mensaje:'Ollama generó una propuesta.'};
      else if(d.accion==='confirmar_asistente'){m={...m,operarios:5,horas:6};out={modelo:m,resultado:fixtureResult(m),mensaje:'Propuesta confirmada.'};}
      else throw Error(d.accion);
      return {ok:true,status:200,json:async()=>out};
    };
    """ % json.dumps(BASE,ensure_ascii=False)
    with sync_playwright() as p:
        opts={'headless':True,'args':['--no-sandbox']}
        if os.getenv('CHROMIUM_PATH'):opts['executable_path']=os.getenv('CHROMIUM_PATH')
        browser=p.chromium.launch(**opts)
        page=browser.new_page(viewport={'width':1440,'height':1000},accept_downloads=True)
        page.on('pageerror',lambda e:errores.append(str(e)))
        page.set_content(HTML.replace('<script>', '<script>'+mock_js+'</script><script>',1))
        page.wait_for_function("document.querySelector('#notice').textContent.startsWith('Listo')")
        assert page.locator('.station').count()==3
        for _ in range(3):page.locator('#add').click()
        assert page.locator('.station').count()==6 and page.locator('#add').is_disabled()
        page.locator('[data-remove="5"]').click();assert page.locator('.station').count()==5
        page.locator('#reset').click()
        page.locator('#modo_operarios').select_option('asignados')
        assert page.locator('#ops').input_value()=='3'
        page.locator('[data-assignment="1"]').fill('2');page.locator('[data-assignment="1"]').press('Tab')
        assert page.locator('#ops').input_value()=='4'
        page.locator('#run').click();page.wait_for_function("document.querySelector('#kpis strong')?.textContent==='1'")
        assert page.evaluate('window.__requests.at(-1).modelo.operarios')==4
        page.locator('#play').click();page.locator('#pause').click();assert page.locator('#replayState').inner_text()=='Pausada'
        page.locator('#pause').click();page.locator('#finish').click()
        assert 'Terminados: 1' in page.locator('#clock').inner_text()
        assert 'Coincide con el motor' in page.locator('#clock').inner_text()
        with page.expect_download() as d:page.locator('#export').click()
        assert d.value.suggested_filename.endswith('.csv')
        page.locator('#hours').fill('7');assert page.locator('#export').is_disabled()
        page.locator('#saved').select_option('0');assert page.locator('#ops').input_value()=='2'
        page.locator('#compare').click();page.wait_for_function("document.querySelectorAll('[data-scenario]').length===3")
        page.locator('[data-scenario="1"]').click();assert page.locator('#export').is_disabled()
        page.locator('#command').fill('Necesito cambiar mi jornada');page.locator('#aiMode').select_option('ollama');page.locator('#execute').click()
        page.locator('#proposal').wait_for(state='visible');assert page.locator('#ops').input_value()=='2'
        page.locator('#cancel').click();assert page.locator('#proposal').is_hidden()
        page.locator('#execute').click();page.locator('#proposal').wait_for(state='visible');page.locator('#confirm').click()
        page.wait_for_function("document.querySelector('#ops').value==='5'")
        assert page.locator('#hours').input_value()=='6'
        page.locator('#name').fill('Prueba nueva');page.locator('#save').click();page.wait_for_function("document.querySelector('#notice').textContent==='Modelo guardado.'")
        page.set_viewport_size({'width':390,'height':844})
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1'), 'Desbordamiento móvil'
        assert not errores,errores
        print('UI OK: constructor, límites, asignación, simulación, reproducción, pausa/reanudación, CSV, invalidación, carga, comparación, propuesta/confirmación IA, guardado y pantalla móvil. API simulada.')
        if os.getenv('SCREENSHOT_PATH'):
            page.set_viewport_size({'width':1440,'height':1000});page.locator('#constructor').scroll_into_view_if_needed();page.screenshot(path=os.getenv('SCREENSHOT_PATH'),full_page=False)
        browser.close()

if __name__=='__main__':main()
