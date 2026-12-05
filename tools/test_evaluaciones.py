import unittest
from evaluaciones import aggregate_evaluations
# Clave sintética, no corresponde al instrumento real.
KEY='0000000000'
CONFIG={'clave':KEY,'excluir_uids':[],'oficial':False}
def row(pre='1111100000',post=KEY,**kwargs):
    d={'eval_v1_autorizada':True,'eval_v1_retirada':False,'eval_v1_pre':pre,
       'eval_v1_pre_puntos':pre.count('0'),'eval_v1_pre_fecha':1,
       'eval_v1_post':post,'eval_v1_post_puntos':post.count('0'),'eval_v1_post_fecha':2,
       'edad':10,'grado':'4'}
    d.update(kwargs)
    return d
class TestEvaluation(unittest.TestCase):
    def test_pair(self):
        r=aggregate_evaluations({'x':row()},CONFIG)
        self.assertEqual((r['n'],r['inicial'],r['final'],r['cambio_pp'],r['mejoraron']),(1,50,100,50,1))
        self.assertEqual(r['edades'],[])
        self.assertEqual(r['preguntas'][0]['final'],100)
    def test_exclusions(self):
        r=aggregate_evaluations({'test':row(),'withdrawn':row(eval_v1_retirada=True),'invalid':row(eval_v1_pre_puntos=9),'pending':row(post=''),'reverse':row(eval_v1_post_fecha=0)},dict(CONFIG,excluir_uids=['test']))
        self.assertEqual((r['n'],r['pendientes'],r['inconsistentes'],r['excluidos']),(0,1,2,1))
        self.assertIsNone(r['inicial'])
    def test_segments(self):
        r=aggregate_evaluations({str(i):row() for i in range(5)},CONFIG)
        self.assertEqual(r['edades'][0]['n'],5)
        self.assertEqual(r['grados'][0]['n'],5)
    def test_no_config(self):
        self.assertEqual(aggregate_evaluations({}, {})['estado'],'sin_configurar')
if __name__=='__main__': unittest.main()
