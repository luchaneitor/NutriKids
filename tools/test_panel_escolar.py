"""Pruebas sintéticas: no se necesitan credenciales ni datos de alumnos."""
import json
import unittest
from actualizar_panel import aggregate, encode

def doc(name, **data):
    return {'name':name,'fields':{k:encode(v) for k,v in data.items()}}

class SchoolPanel(unittest.TestCase):
    def test_scopes_logros_privacidad(self):
        profiles=[doc('usuarios/uid_a',consentimiento_declarado=True,grado='1'),
                  doc('usuarios/uid_b',consentimiento_declarado=True,grado='2'),
                  doc('usuarios/uid_c',consentimiento_declarado=True,grado='4'),
                  doc('usuarios/uid_d',consentimiento_declarado=True,grado='6'),
                  doc('usuarios/uid_unknown',consentimiento_declarado=True,grado=''),
                  doc('usuarios/uid_private',consentimiento_declarado=False,grado='2'),
                  doc('usuarios/uid_deleted',consentimiento_declarado=True,eliminacion_pendiente=True,grado='1')]
        def progress(uid,stars):
            return (uid,doc('dispositivos/x',uid=uid,esquema='02.1',puntos=30,resumen=json.dumps({'estrellas':stars})))
        devices=[progress('uid_a',{'1':2,'10':3}),progress('uid_a',{'1':1,'10':2}),progress('uid_b',{'1':1}),progress('uid_private',{'1':3}),progress('uid_d',{str(i):3 for i in range(1,11)})]
        def match(uid,n,won,stars=0):
            return (uid,doc('partidas/x',uid=uid,version='02.1',nivel=n,mundo=min(3,(n-1)//3+1),ganado=won,estrellas=stars,aciertos=4,errores=1,segundos=20,puntos=10))
        matches=[match('uid_a',1,True,2),match('uid_a',10,True,3),match('uid_b',2,False),match('uid_c',4,True,1),match('uid_deleted',1,True,3)]
        out=aggregate(profiles,devices,matches,[])
        ed=out['educacion'];g=ed['general']
        self.assertEqual(g['perfiles'],5)
        self.assertEqual(g['totales']['intentos'],4)
        self.assertEqual(out['totales']['intentos'],3)
        self.assertEqual(ed['secciones']['1-2']['perfiles'],2)
        self.assertEqual(ed['secciones']['3-4']['perfiles'],1)
        self.assertEqual(ed['secciones']['5-6']['perfiles'],1)
        self.assertEqual(ed['grados']['Sin especificar']['perfiles'],1)
        self.assertEqual(ed['grados']['1']['logros']['obtenidos'],2)
        self.assertEqual(g['logros']['por_logro'][9],2)
        self.assertEqual(g['logros']['completos'],1)
        self.assertEqual(g['logros']['obtenidos'],14)
        self.assertEqual(ed['grados']['3']['perfiles'],0)
        self.assertEqual(len({r['codigo'] for r in ed['alumnos']}),5)
        self.assertNotIn('uid_',json.dumps(ed))
        self.assertEqual(sum(r['totales']['intentos'] for r in ed['alumnos']),4)
    def test_eval_reserva_segmentos(self):
        def p(i,g):
            return doc('usuarios/u'+str(i),consentimiento_declarado=True,grado=g,eval_v1_autorizada=True,eval_v1_pre='0000000000',eval_v1_post='0000000000',eval_v1_pre_puntos=10,eval_v1_post_puntos=10,eval_v1_pre_fecha=1,eval_v1_post_fecha=2)
        config={'clave':'0000000000','oficial':True}
        out=aggregate([p(i,'1' if i<5 else '2') for i in range(6)],[],[],[],eval_config=config)['educacion']
        self.assertEqual(out['general']['evaluacion']['n'],6)
        self.assertEqual(out['grados']['1']['evaluacion'],{'estado':'reservado'})
        self.assertEqual(out['secciones']['1-2']['evaluacion'],{'estado':'reservado'})
        out=aggregate([p(i,'1' if i<5 else '2') for i in range(10)],[],[],[],eval_config=config)['educacion']
        self.assertEqual(out['grados']['1']['evaluacion']['n'],5)
        self.assertEqual(out['secciones']['1-2']['evaluacion']['n'],10)
    def test_empty(self):
        out=aggregate([],[],[],[])['educacion']
        self.assertEqual(out['general']['perfiles'],0)
        self.assertEqual(out['general']['logros']['por_logro'],[0]*10)
        self.assertEqual(out['alumnos'],[])

if __name__=='__main__':unittest.main()
