#!/usr/bin/env python3
"""Genera una instantánea de estadísticas; ejecutar solo en Cloud Shell/IAM.
No escribe perfiles ni resultados; nunca copia datos de identificación al panel.
Sin dependencias de terceros.
"""
import argparse, collections, datetime, json, os, random, subprocess, urllib.request, urllib.parse, urllib.error, sys

from evaluaciones import FIELDS as EVAL_FIELDS, aggregate_evaluations
from web_analytics import report as web_report

PROJECT = 'nutrikids-e03b8'
ROOT = f'https://firestore.googleapis.com/v1/projects/{PROJECT}/databases/(default)/documents'
REASONS = ('dificultad','errores','interes','tiempo','privacidad','otro')
CATEGORIES = ('Frutas','Verduras','Cereales','Leguminosas','Alimentos de origen animal','Dulces y botanas','Platillos mixtos','Frutas y verduras','Leguminosas y alimentos de origen animal','Sin identificar')
DISPLAY_LEVELS = 9
LOGROS = ("Explorador del huerto", "Manos rápidas", "Gran lector", "Maestro de las frases",
          "Artista de cereales", "Chef de lentejas", "Experto de la ruleta", "Equilibrista",
          "Amigo de la granja", "Gran NutriExplorador")
METRICS = ('intentos','victorias','derrotas','aciertos','errores','segundos','puntos')
GRADES = tuple(str(i) for i in range(1,7))

def grade_of(p):
    g=p.get('grado')
    return str(g) if type(g) in (str,int) and str(g) in GRADES else 'Sin especificar'

def student_metrics():
    return {k:0 for k in METRICS}

def education(eligible, user_stats, config):
    # Los códigos se reasignan aleatoriamente en cada actualización; no son UID ni hashes.
    order=list(eligible)
    random.SystemRandom().shuffle(order)
    students=[]
    for i,u in enumerate(order,1):
        s=user_stats[u]
        earned=[n for n in range(1,11) if s['stars'].get(str(n),0)>0]
        students.append({'codigo':f'NK-{i:04d}','grado':grade_of(eligible[u]),
                         'totales':s['totales'],'estrellas':sum(s['stars'].values()),
                         'puntos_progreso':s['points'],'logros':earned,
                         'niveles_completados':len(s['completed']|set(earned))})
    by_uid=dict(zip(order,students))
    grade_ids={g:[u for u,p in eligible.items() if grade_of(p)==g] for g in (*GRADES,'Sin especificar')}
    # Respeta la supresión del instrumento: no crear un desglose que permita
    # recuperar pares de un grupo pequeño restando otros grupos del total.
    overall=aggregate_evaluations(eligible,config)
    evaluations={g:aggregate_evaluations({u:eligible[u] for u in us},config) for g,us in grade_ids.items()}
    safe_eval=overall.get('estado')=='listo' and all(e.get('n',0)==0 or e.get('n',0)>=5 for e in evaluations.values())
    def scoped(ids, e, general=False):
        rows=[by_uid[u] for u in ids]
        counts=[sum(n in r['logros'] for r in rows) for n in range(1,11)]
        totals={k:sum(r['totales'][k] for r in rows) for k in METRICS}
        ev={'estado':'sin_configurar'} if e.get('estado')!='listo' else (
            {'estado':'listo',**{k:e[k] for k in ('oficial','n','inicial','final','cambio_pp')}} if general or safe_eval else {'estado':'reservado'})
        return {'perfiles':len(rows),'jugadores':sum(r['totales']['intentos']>0 for r in rows),
                'con_progreso':sum(bool(r['logros']) or r['totales']['intentos']>0 for r in rows),
                'totales':totals,'estrellas':sum(r['estrellas'] for r in rows),
                'puntos_progreso':sum(r['puntos_progreso'] for r in rows),
                'niveles_completados':[sum(n in (user_stats[u]['completed']|set(by_uid[u]['logros'])) for u in ids) for n in range(1,11)],
                'logros':{'obtenidos':sum(counts),'completos':sum(len(r['logros'])==10 for r in rows),
                          'con_logros':sum(bool(r['logros']) for r in rows),'por_logro':counts},
                'evaluacion':ev}
    sections={}
    for a,b in (('1','2'),('3','4'),('5','6')):
        ids=grade_ids[a]+grade_ids[b]
        sections[a+'-'+b]=scoped(ids,aggregate_evaluations({u:eligible[u] for u in ids},config))
    return {'version':1,'titulos_logros':list(LOGROS),'general':scoped(order,overall,True),
            'grados':{g:scoped(ids,evaluations[g]) for g,ids in grade_ids.items()},
            'secciones':sections,'alumnos':students}

AUTO = os.environ.get('GITHUB_ACTIONS') == 'true'
PROFILE_FIELDS = ('consentimiento_declarado','eliminacion_pendiente','edad','grado','categoria_elegida', *EVAL_FIELDS)
PROGRESS_FIELDS = ('uid','esquema','puntos','resumen')
MATCH_FIELDS = ('uid','version','nivel','mundo','ganado','aciertos','errores','segundos','puntos','fecha_unix','estrellas')
FEEDBACK_FIELDS = ('tipo', *REASONS)
class ReadBudgetExceeded(Exception): pass

def decode(v):
    if 'mapValue' in v: return {k:decode(x) for k,x in v['mapValue'].get('fields',{}).items()}
    if 'arrayValue' in v: return [decode(x) for x in v['arrayValue'].get('values',[])]
    if 'integerValue' in v: return int(v['integerValue'])
    if 'doubleValue' in v: return float(v['doubleValue'])
    return next(iter(v.values()), None)
def encode(v):
    if isinstance(v,bool): return {'booleanValue':v}
    if isinstance(v,int): return {'integerValue':str(v)}
    if isinstance(v,float): return {'doubleValue':v}
    if isinstance(v,str): return {'stringValue':v}
    if isinstance(v,list): return {'arrayValue':{'values':[encode(x) for x in v]}}
    if isinstance(v,dict): return {'mapValue':{'fields':{k:encode(x) for k,x in v.items()}}}
    return {'nullValue':None}
def fields(doc): return {k:decode(v) for k,v in doc.get('fields',{}).items()}
def segment(s): return urllib.parse.quote(s,safe='')
def num(v, limit=10**9): return max(0,min(v,limit)) if type(v) is int else 0
def docid(doc): return doc['name'].rsplit('/',1)[-1]
class Firestore:
    def __init__(self):
        self.token=os.environ.get('NUTRIKIDS_ACCESS_TOKEN','').strip()
        if not self.token:
            if AUTO: raise RuntimeError('No se recibió el token de GitHub Actions.')
            self.token=subprocess.check_output(['gcloud','auth','print-access-token'],text=True).strip()
        self.remaining=500 if AUTO else None
    def request(self,url,method='GET',data=None):
        req=urllib.request.Request(url,data=json.dumps(data).encode() if data is not None else None,headers={'Authorization':'Bearer '+self.token,'Content-Type':'application/json'},method=method)
        with urllib.request.urlopen(req,timeout=90) as r: return json.load(r)
    def list(self,path,mask):
        page=''; results=[]
        while True:
            if self.remaining is not None and self.remaining<=0: raise ReadBudgetExceeded()
            size=min(300,self.remaining) if self.remaining is not None else 300
            q=urllib.parse.urlencode([('pageSize',size), *([('pageToken',page)] if page else []), *[('mask.fieldPaths',f) for f in mask]])
            result=self.request(ROOT+'/'+path+'?'+q)
            docs=result.get('documents',[])
            if self.remaining is not None: self.remaining-=max(1,len(docs))
            results.extend(docs); page=result.get('nextPageToken')
            if not page: return results
    def set(self,path,data):
        # Actualizar exclusivamente las claves calculadas. Sin revisión manual,
        # los comentarios ya revisados no se reemplazan ni se leen.
        q=urllib.parse.urlencode([('updateMask.fieldPaths',k) for k in data])
        return self.request(ROOT+'/'+path+'?'+q,'PATCH',{'fields':{k:encode(v) for k,v in data.items()}})

def aggregate(profiles, devices, matches, feedback, approved=(), eval_config=None):
    eligible={docid(d):fields(d) for d in profiles if fields(d).get('consentimiento_declarado') is True and fields(d).get('eliminacion_pendiente') is not True}
    age=collections.Counter(); grade=collections.Counter(); category=collections.Counter()
    for p in eligible.values():
        e=p.get('edad'); age[str(e) if type(e) is int and 5<=e<=13 else 'Sin especificar']+=1
        g=p.get('grado'); grade[grade_of(p)]+=1
        c=p.get('categoria_elegida'); category[c if c in CATEGORIES else 'Otra / sin especificar']+=1
    user_stats={u:{'points':0,'stars':{},'totales':student_metrics(),'completed':set()} for u in eligible}
    devices_seen=0
    for uid, d in devices:
        if uid not in eligible: continue
        x=fields(d)
        if x.get('uid')!=uid or x.get('esquema')!='02.1': continue
        s=user_stats[uid];devices_seen+=1;s['points']+=num(x.get('puntos'))
        try: summary=json.loads(x.get('resumen','{}'))
        except (ValueError,TypeError): summary={}
        stars=summary.get('estrellas',{}) if isinstance(summary,dict) else {}
        if not isinstance(stars,dict): continue
        for n,v in stars.items():
            if n in map(str,range(1,11)): s['stars'][n]=max(s['stars'].get(n,0),num(v,3))
    per=[{'nivel':i,'mundo':(i-1)//3+1,'intentos':0,'victorias':0,'derrotas':0,'aciertos':0,'errores':0,'segundos':0,'puntos':0,'jugadores':0,'completaron':0} for i in range(1,DISPLAY_LEVELS+1)]
    players=[set() for _ in per]; winners=[set() for _ in per]; days=collections.Counter(); active=set()
    for uid,d in matches:
        if uid not in eligible: continue
        x=fields(d);n=x.get('nivel')
        if x.get('uid')!=uid or x.get('version') not in ('02.0','02.1') or type(n) is not int or not 1<=n<=10 or x.get('mundo')!=min(3,(n-1)//3+1) or type(x.get('ganado')) is not bool:continue
        u_stats=user_stats[uid]
        u_stats['totales']['intentos']+=1
        u_stats['totales']['victorias' if x['ganado'] else 'derrotas']+=1
        if x['ganado']:
            u_stats['completed'].add(n)
            u_stats['stars'][str(n)]=max(u_stats['stars'].get(str(n),0),num(x.get('estrellas'),3))
        for k in ('aciertos','errores','segundos','puntos'):u_stats['totales'][k]+=num(x.get(k))
        if n==10:continue  # El reporte histórico conserva sus nueve niveles.
        p=per[n-1]; players[n-1].add(uid); active.add(uid)
        p['intentos']+=1;p['victorias' if x['ganado'] else 'derrotas']+=1
        if x['ganado']:winners[n-1].add(uid)
        for k in ('aciertos','errores','segundos','puntos'):p[k]+=num(x.get(k))
        f=x.get('fecha_unix')
        if type(f) is int and 0<f<4102444800:
            try: days[datetime.datetime.fromtimestamp(f,datetime.timezone.utc).strftime('%Y-%m-%d')]+=1
            except (ValueError,OverflowError,OSError):pass
    for i,p in enumerate(per):
        p['jugadores']=len(players[i]);p['completaron']=len(winners[i]|{u for u,s in user_stats.items() if s['stars'].get(str(i+1),0)>0})
    reasons={k:0 for k in REASONS};types={'sugerencia':0,'despedida':0}
    for d in feedback:
        x=fields(d);t=x.get('tipo')
        if t not in types:continue
        types[t]+=1
        if t=='despedida':
            for k in REASONS:reasons[k]+=x.get(k) is True
    totals={k:sum(p[k] for p in per) for k in ('intentos','victorias','derrotas','aciertos','errores','segundos','puntos')}
    # Private admin snapshot: no UID, device ID, name, free text, email or individual dates.
    return {'schema':1,'educacion':education(eligible,user_stats,eval_config or {}),'evaluacion':aggregate_evaluations(eligible,eval_config or {}),'actualizado':datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'),'perfiles':len(profiles),'perfiles_autorizados':len(eligible),'jugadores':len(active),'dispositivos':devices_seen,'estrellas':sum(sum(v for n,v in x['stars'].items() if n!='10') for x in user_stats.values()),'puntos_progreso':sum(x['points'] for x in user_stats.values()),'niveles':per,'totales':totals,'edad':dict(age),'grado':dict(grade),'categorias':dict(category),'actividad':[{'dia':k,'partidas':days[k]} for k in sorted(days)[-90:]],'sugerencias':types,'motivos':reasons,'comentarios_revisados':list(approved)[:50]}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--revisar-sugerencias',action='store_true',help='Revisar mensajes de forma privada y redactar un resumen sin datos personales.')
    parser.add_argument('--limpiar-resumenes',action='store_true',help='Eliminar las síntesis revisadas del panel sin borrar los mensajes originales.')
    args=parser.parse_args()
    if args.revisar_sugerencias and args.limpiar_resumenes: parser.error('Usa solo una opción de revisión o limpieza.')
    if AUTO and (args.revisar_sugerencias or args.limpiar_resumenes): parser.error('Estas opciones solo se permiten en una terminal privada.')
    db=Firestore()
    print('Generando estadísticas agregadas...')
    profiles=db.list('usuarios',PROFILE_FIELDS);devices=[];matches=[]
    for d in profiles:
        uid=docid(d);p=fields(d)
        if p.get('consentimiento_declarado') is not True or p.get('eliminacion_pendiente') is True:continue
        for x in db.list('progreso/'+segment('p_'+uid)+'/dispositivos',PROGRESS_FIELDS): devices.append((uid,x))
        for x in db.list('resultados/'+segment('r_'+uid)+'/partidas',MATCH_FIELDS): matches.append((uid,x))
    feedback=db.list('sugerencias',(*FEEDBACK_FIELDS,'comentario') if args.revisar_sugerencias else FEEDBACK_FIELDS);approved=[]
    if args.revisar_sugerencias:
        print('Revisión privada: NO pegues nombres, correos, direcciones ni otros datos identificables. Escribe únicamente una síntesis neutral; Enter omite. Se reemplazan las síntesis anteriores.')
        for d in feedback:
            x=fields(d); comment=x.get('comentario')
            if not isinstance(comment,str) or not comment.strip() or x.get('tipo') not in ('sugerencia','despedida'):continue
            print('\nTipo:',x['tipo'],'\nMensaje privado:',repr(comment))
            summary=input('Síntesis segura (máx. 200 caracteres): ').strip()[:200]
            if summary and '@' not in summary and 'http' not in summary.lower():approved.append({'tipo':x['tipo'],'texto':summary})
            if len(approved)>=50:break
    configs=db.list('panel_configuracion',('clave','excluir_uids','oficial'))
    eval_config=next((fields(d) for d in configs if docid(d)=='evaluacion_v1'),{})
    payload=aggregate(profiles,devices,matches,feedback,approved,eval_config)
    payload['origen']='automatico' if AUTO else 'manual'
    payload['analitica_web']=web_report(db.token)
    if not (args.revisar_sugerencias or args.limpiar_resumenes): payload.pop('comentarios_revisados',None)
    print('Protección de privacidad: los mensajes sin revisión no se copian. El panel recibe únicamente estadísticas y síntesis revisadas.')
    db.set('panel_estadisticas/actual',payload)
    if AUTO: print('Instantánea actualizada correctamente. No se imprimen métricas ni datos en los registros públicos.')
    else: print('¡Panel actualizado! Perfiles autorizados:',payload['perfiles_autorizados'],'Partidas:',payload['totales']['intentos'])
if __name__=='__main__':
    try: main()
    except urllib.error.HTTPError as e:
        print('Error de Firebase / IAM:',e.code, e.reason,'Verifica el proyecto y permisos en Cloud Shell.',file=sys.stderr);sys.exit(1)
    except ReadBudgetExceeded:
        print('La actualización automática alcanzó el límite preventivo de lecturas. Se conserva la última instantánea completa. Genera un reporte manual o revisa la frecuencia.',file=sys.stderr);sys.exit(1)
    except (RuntimeError, OSError, subprocess.CalledProcessError) as e:
        print('No se pudo obtener acceso de Google Cloud. Verifica la configuración de identidad federada o tu sesión de Cloud Shell.',file=sys.stderr);sys.exit(1)

