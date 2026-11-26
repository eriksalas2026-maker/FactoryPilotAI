"""Pruebas de motor, HTTP y seguridad (requieren Django y SimPy)."""
import json
import base64
from copy import deepcopy
from unittest.mock import patch
from django.test import SimpleTestCase, TestCase, Client, override_settings
from .motor import simular, comparar, DEFAULT


class MotorTests(SimpleTestCase):
    def test_capacidad(self):
        r=simular({'estaciones':[{'nombre':'Prueba','tiempo':5}],'operarios':1,'horas':1,'llegada':5})
        self.assertEqual(r['produccion'],12)
        self.assertEqual(r['llegadas'],12)
        self.assertEqual(r['pendientes'],0)

    def test_balance(self):
        r=simular(DEFAULT)
        self.assertEqual(r['llegadas'],r['produccion']+r['pendientes'])
        self.assertLessEqual(r['utilizacion_operarios'],100)
        self.assertEqual(r['produccion'],63)

    def test_comparacion(self):
        a=comparar(DEFAULT)
        self.assertEqual([x['resultado']['produccion'] for x in a],[63,78,94])
        self.assertTrue(a[0]['resultado']['eventos'])
        self.assertFalse(a[1]['resultado']['eventos'])
        self.assertEqual(DEFAULT['operarios'],2)

    def test_validacion_asignada(self):
        m=deepcopy(DEFAULT);m.update(operarios=3,modo_operarios='asignados')
        r=simular(m)
        self.assertEqual((r['llegadas'],r['produccion'],r['pendientes'],r['productividad'],r['prediccion_5_jornadas']),(120,78,42,9.75,390))
        self.assertEqual(sum(e[3]=='terminado' for e in r['eventos']),78)
        self.assertEqual(r['utilizacion_operarios'],93.61)
        self.assertEqual(r['espera'],22.65)

    def test_fracciones_y_horizonte(self):
        m={'estaciones':[{'nombre':'Prueba','tiempo':0.1}],'operarios':1,'horas':0.01,'llegada':0.1}
        r=simular(m)
        self.assertEqual((r['llegadas'],r['produccion']),(6,6))
        self.assertTrue(all(0 <= e[0] <= r['horizonte_minutos'] for e in r['eventos']))

    def test_limite_operarios(self):
        a=comparar(dict(DEFAULT,operarios=30))
        self.assertTrue(all(x['modelo']['operarios']<=30 for x in a))

    def test_modelo_no_mutado(self):
        m=deepcopy(DEFAULT);simular(m);comparar(m)
        self.assertEqual(m,DEFAULT)

    def test_validacion_sin_assert(self):
        with self.assertRaises(ValueError):simular(dict(DEFAULT,operarios=-1))

    def test_finalizacion_no_inventada(self):
        m={'estaciones':[{'nombre':'Prueba','tiempo':10}],'operarios':1,'horas':0.1,'llegada':4}
        r=simular(m)
        self.assertEqual(r['produccion'],0)
        self.assertEqual(r['pendientes'],2)


class APITests(TestCase):
    def call(self,accion,**extra):
        return self.client.post('/api/',json.dumps({'accion':accion,**extra}),content_type='application/json')

    def test_home(self):
        self.assertContains(self.client.get('/'),'FactoryPilot')

    def test_guardar_listar(self):
        self.assertEqual(self.call('guardar',nombre='Demo',modelo=DEFAULT).status_code,200)
        self.assertEqual(self.call('listar').json()['modelos'][0]['nombre'],'Demo')
        self.assertEqual(self.call('guardar',nombre='Demo',modelo=dict(DEFAULT,operarios=3)).json()['creado'],False)

    def test_validacion_http(self):
        self.assertEqual(self.call('simular',modelo=dict(DEFAULT,operarios=True)).status_code,400)
        self.assertEqual(self.call('guardar',nombre='x'*121).status_code,400)
        self.assertEqual(self.client.get('/api/').status_code,405)
        self.assertEqual(self.client.post('/api/',data='bad',content_type='text/plain').status_code,415)

    def test_reglas(self):
        r=self.call('asistente',texto='Necesito cinco trabajadores y simula seis horas').json()
        self.assertEqual((r['modelo']['operarios'],r['modelo']['horas'],r['resultado']['produccion']),(5,6,58))

    @patch('simulador.views.interpretar_instruccion',return_value='asigna 5 operarios; simula 6 horas')
    def test_ia_requiere_confirmacion(self,mock):
        r=self.call('asistente',texto='Cambiar mi jornada',modo_ia='ollama').json()
        self.assertEqual(r['modelo']['operarios'],2)
        self.assertNotIn('resultado',r)
        self.assertEqual(self.call('confirmar_asistente',texto=r['propuesta']).json()['resultado']['produccion'],58)

    @patch('simulador.views.interpretar_instruccion',side_effect=TimeoutError)
    def test_respaldo(self,mock):
        r=self.call('asistente',texto='asigna 3 operarios',modo_ia='ollama').json()
        self.assertEqual(r['modelo']['operarios'],3)
        self.assertIn('Ollama no disponible',r['origen'])

    def test_csrf(self):
        c=Client(enforce_csrf_checks=True)
        self.assertEqual(c.post('/api/',json.dumps({'accion':'listar'}),content_type='application/json').status_code,403)
        c.get('/');token=c.cookies['csrftoken'].value
        self.assertEqual(c.post('/api/',json.dumps({'accion':'listar'}),content_type='application/json',HTTP_X_CSRFTOKEN=token).status_code,200)

    @override_settings(EXTERNAL_HOST='demo.example.com',DEMO_PASSWORD='a-long-demo-password',ALLOWED_HOSTS=['demo.example.com','localhost'])
    def test_proteccion_externa(self):
        self.assertEqual(self.client.get('/',HTTP_HOST='demo.example.com').status_code,403)
        self.assertEqual(self.client.get('/',HTTP_HOST='demo.example.com',secure=True).status_code,401)
        auth='Basic '+base64.b64encode(b'demo:a-long-demo-password').decode()
        self.assertEqual(self.client.get('/',HTTP_HOST='demo.example.com',secure=True,HTTP_AUTHORIZATION=auth).status_code,200)
        self.assertEqual(self.client.get('/',HTTP_HOST='localhost',secure=True).status_code,403)
