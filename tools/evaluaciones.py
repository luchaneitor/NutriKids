"""Agregados privados de evaluación v1. No devuelve identificadores ni respuestas."""
import re
from statistics import mean

FIELDS = ('eval_v1_autorizada','eval_v1_retirada','eval_v1_pre','eval_v1_post',
          'eval_v1_pre_puntos','eval_v1_post_puntos','eval_v1_pre_fecha','eval_v1_post_fecha')
ITEMS = ('F01','F02','F03','C01','C02','C03','P01','P02','P03','I01')
GROUPS = {'Frutas y verduras':range(3),'Cereales':range(3,6),
          'Leguminosas y origen animal':range(6,9),'Integración del plato':range(9,10)}
MIN_GROUP = 5

def valid(s):
    return isinstance(s,str) and re.fullmatch(r'[0123]{10}',s) is not None

def date_ok(v):
    return type(v) is int and 0 < v <= 4102444800

def summary(pairs,key,indices=range(10)):
    if not pairs:
        return {'n':0,'inicial':None,'final':None,'cambio_pp':None}
    def score(s): return sum(s[i]==key[i] for i in indices)
    a=[score(p[0]) for p in pairs]; b=[score(p[1]) for p in pairs]
    scale=100/len(indices)
    return {'n':len(pairs),'inicial':round(mean(a)*scale,2),'final':round(mean(b)*scale,2),
            'cambio_pp':round(mean(y-x for x,y in zip(a,b))*scale,2)}

def aggregate_evaluations(eligible,config):
    key=config.get('clave')
    excluded=config.get('excluir_uids',[])
    if not isinstance(key,str) or not re.fullmatch(r'[012]{10}',key) or not isinstance(excluded,list) or any(not isinstance(x,str) for x in excluded):
        return {'version':1,'estado':'sin_configurar'}
    excluded=set(excluded)
    official=config.get('oficial') is True
    out={'version':1,'estado':'listo','oficial':official,'autorizados':0,'iniciales':0,
         'finales':0,'pendientes':0,'inconsistentes':0,'excluidos':0}
    pairs=[]
    def score(s): return sum(x==y for x,y in zip(s,key))
    for uid,p in eligible.items():
        if uid in excluded:
            out['excluidos']+=1
            continue
        if p.get('eval_v1_autorizada') is not True or p.get('eval_v1_retirada') is True:
            continue
        out['autorizados']+=1
        pre,post=p.get('eval_v1_pre'),p.get('eval_v1_post')
        a,b=p.get('eval_v1_pre_fecha'),p.get('eval_v1_post_fecha')
        if not valid(pre) or type(p.get('eval_v1_pre_puntos')) is not int or p['eval_v1_pre_puntos']!=score(pre) or not date_ok(a):
            out['inconsistentes']+=1
            continue
        out['iniciales']+=1
        if post in (None,''):
            out['pendientes']+=1
            continue
        if not valid(post) or type(p.get('eval_v1_post_puntos')) is not int or p['eval_v1_post_puntos']!=score(post) or not date_ok(b) or b<a:
            out['inconsistentes']+=1
            continue
        out['finales']+=1
        pairs.append((pre,post,p.get('edad'),p.get('grado')))
    out.update(summary(pairs,key))
    diffs=[score(p[1])-score(p[0]) for p in pairs]
    out.update(mejoraron=sum(d>0 for d in diffs),igual=sum(d==0 for d in diffs),disminuyeron=sum(d<0 for d in diffs))
    out['grupos']=[dict(tema=g,**summary(pairs,key,idx)) for g,idx in GROUPS.items()] if pairs else []
    out['preguntas']=[dict(tema=g,**summary(pairs,key,range(i,i+1))) for i,g in enumerate(ITEMS)] if pairs else []
    # No publicar segmentos pequeños ni complementos que permitan reconstruirlos.
    for name,index,labels in [('edades',2,range(5,14)),('grados',3,('1','2','3','4','5','6'))]:
        buckets=[(str(label),[p for p in pairs if type(p[index]) is type(label) and p[index]==label]) for label in labels]
        buckets=[(label,rows) for label,rows in buckets if rows]
        unknown=len(pairs)-sum(len(rows) for _,rows in buckets)
        out[name]=[dict(tema=label,**summary(rows,key)) for label,rows in buckets] if buckets and all(len(rows)>=MIN_GROUP for _,rows in buckets) and (unknown==0 or unknown>=MIN_GROUP) else []
    return out
