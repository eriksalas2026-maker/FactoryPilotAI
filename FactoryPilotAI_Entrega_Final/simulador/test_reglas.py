"""Pruebas sin dependencias externas: python -m unittest simulador.test_reglas"""
import unittest
from copy import deepcopy
from .validacion import normalizar_modelo
from .comandos import interpretar_reglas, OrdenNoReconocida

BASE = {'estaciones':[{'nombre':'Preparación','tiempo':4},{'nombre':'Ensamblaje','tiempo':6},{'nombre':'Inspección','tiempo':5}], 'operarios':2,'horas':8,'llegada':4,'modo_operarios':'compartidos'}


class ValidacionTests(unittest.TestCase):
    def test_modelo_normalizado(self):
        m=normalizar_modelo(BASE)
        self.assertEqual(m, BASE)
        self.assertIsNot(m['estaciones'],BASE['estaciones'])

    def test_campos_invalidos(self):
        for key,values in {'operarios':[0,31,2.5,True], 'horas':[0,25,float('nan'),.0001], 'llegada':[0,float('inf'),.10001], 'modo_operarios':['incorrecto'], 'estaciones':[[],[{}],None]}.items():
            for v in values:
                with self.subTest(key=key,v=v), self.assertRaises(ValueError):
                    normalizar_modelo(dict(BASE,**{key:v}))

    def test_asignacion_inconsistente(self):
        with self.assertRaises(ValueError):
            normalizar_modelo(dict(BASE,modo_operarios='asignados'))

    def test_asignacion_valida(self):
        m=dict(BASE,modo_operarios='asignados',operarios=3)
        self.assertEqual([1,1,1],[s['operarios'] for s in normalizar_modelo(m)['estaciones']])

    def test_nombres(self):
        for v in ['', ' '*2, 4, 'a'*81]:
            m=deepcopy(BASE);m['estaciones'][0]['nombre']=v
            with self.subTest(v=v), self.assertRaises(ValueError): normalizar_modelo(m)


class ComandosTests(unittest.TestCase):
    def test_compuesta(self):
        m,a,c,canon=interpretar_reglas('Necesito cinco trabajadores y simula seis horas',BASE)
        self.assertEqual((m['operarios'],m['horas'],a),(5,6,'simular'))
        self.assertEqual(interpretar_reglas(canon,BASE)[0],m)
        self.assertEqual(BASE['operarios'],2)

    def test_nombre_dinamico(self):
        m=deepcopy(BASE);m['estaciones'].reverse()
        nuevo,a,_,_=interpretar_reglas('Reduce preparación a cinco minutos',m)
        self.assertEqual(nuevo['estaciones'][2]['tiempo'],5)
        self.assertIsNone(a)

    def test_asignados(self):
        m,a,_,_=interpretar_reglas('asigna 2 operarios a estación 2',BASE)
        self.assertEqual(m['modo_operarios'],'asignados')
        self.assertEqual(m['operarios'],4)
        self.assertEqual([1,2,1],[x['operarios'] for x in m['estaciones']])
        self.assertIsNone(a)

    def test_decimales(self):
        m,_,_,_=interpretar_reglas('estación 2 a 4,8 minutos; llegadas cada 0,5 minutos',BASE)
        self.assertEqual((m['estaciones'][1]['tiempo'],m['llegada']),(4.8,.5))

    def test_comparar(self):
        self.assertEqual(interpretar_reglas('Compara los tres escenarios de producción',BASE)[1],'comparar')

    def test_orden_no_reconocida_no_modifica(self):
        previo=deepcopy(BASE)
        with self.assertRaises(OrdenNoReconocida): interpretar_reglas('asigna 5 operarios y destruye todo',BASE)
        self.assertEqual(BASE,previo)

    def test_no_confundir_negacion(self):
        with self.assertRaises(OrdenNoReconocida): interpretar_reglas('no simules',BASE)

    def test_rechaza_rangos(self):
        for t in ['asigna -1 operarios','estación 0 a 5 minutos','simula 25 horas','asigna 30 operarios a estación 2','asigna 2.5 operarios']:
            with self.subTest(t=t),self.assertRaises(ValueError):interpretar_reglas(t,BASE)

    def test_no_comparar_sin_solicitud(self):
        self.assertEqual(interpretar_reglas('simula 6 horas',BASE)[1],'simular')

    def test_no_dos_acciones(self):
        with self.assertRaises(ValueError):interpretar_reglas('simula; compara escenarios',BASE)

if __name__=='__main__':unittest.main()
