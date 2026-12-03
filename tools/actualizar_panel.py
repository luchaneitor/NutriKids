#!/usr/bin/env python3
"""Genera una instantánea de estadísticas; ejecutar solo en Cloud Shell/IAM.
No escribe perfiles ni resultados; nunca copia datos de identificación al panel.
Sin dependencias de terceros.
"""
import argparse, collections, datetime, json, subprocess, urllib.request, urllib.parse, urllib.error, sys

PROJECT = 'nutrikids-e03b8'
ROOT = f'https://firestore.googleapis.com/v1/projects/{PROJECT}/databases/(default)/documents'
REASONS = ('dificultad','errores','interes','tiempo','privacidad','otro')
CATEGORIES = ('Frutas','Verduras','Cereales','Leguminosas','Alimentos de origen animal','Dulces y botanas','Platillos mixtos','Frutas y verduras','Leguminosas y alimentos de origen animal','Sin identificar')
DISPLAY_LEVELS = 9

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
        self.token=subprocess.check_output(['gcloud','auth','print-access-token'],text=True).strip()
    def request(self,url,method='GET',data=None):
        req=urllib.request.Request(url,data=json.dumps(data).encode() if data is not None else None,headers={'Authorization':'Bearer '+self.token,'Content-Type':'application/json'},method=method)
        with urllib.request.urlopen(req,timeout=90) as r: return json.load(r)
    def list(self,path):
        page=''; results=[]
        while True:
            q=urllib.parse.urlencode({'pageSize':300,**({'pageToken':page} if page else {})})
            result=self.request(ROOT+'/'+path+'?'+q)
            results.extend(result.get('documents',[])); page=result.get('nextPageToken')
            if not page: return results
    def set(self,path,data):
        return self.request(ROOT+'/'+path,'PATCH',{'fields':{k:encode(v) for k,v in data.items()}})

def aggregate(profiles, devices, matches, feedback, approved=()):
    eligible={docid(d):fields(d) for d in profiles if fields(d).get('consentimiento_declarado') is True and fields(d).get('eliminacion_pendiente') is not True}
    age=collections.Counter(); grade=collections.Counter(); category=collections.Counter()
    for p in eligible.values():
        e=p.get('edad'); age[str(e) if type(e) is int and 5<=e<=13 else 'Sin especificar']+=1
        g=p.get('grado'); grade[g if g in ('1','2','3','4','5','6') else 'Sin especificar']+=1
        c=p.get('categoria_elegida'); category[c if c in CATEGORIES else 'Otra / sin especificar']+=1
    user_stats={u:{'points':0,'stars':{}} for u in eligible}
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
            if n in map(str,range(1,DISPLAY_LEVELS+1)): s['stars'][n]=max(s['stars'].get(n,0),num(v,3))
    per=[{'nivel':i,'mundo':(i-1)//3+1,'intentos':0,'victorias':0,'derrotas':0,'aciertos':0,'errores':0,'segundos':0,'puntos':0,'jugadores':0,'completaron':0} for i in range(1,DISPLAY_LEVELS+1)]
    players=[set() for _ in per]; winners=[set() for _ in per]; days=collections.Counter(); active=set()
    for uid,d in matches:
        if uid not in eligible: continue
        x=fields(d);n=x.get('nivel')
        if x.get('uid')!=uid or x.get('version') not in ('02.0','02.1') or type(n) is not int or not 1<=n<=DISPLAY_LEVELS or x.get('mundo')!=(n-1)//3+1 or type(x.get('ganado')) is not bool:continue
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
    # Single snapshot; no UID, dispostivo id, apodo, platillo libre, email, exact dates of individual games.
    return {'schema':1,'actualizado':datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'),'perfiles':len(profiles),'perfiles_autorizados':len(eligible),'jugadores':len(active),'dispositivos':devices_seen,'estrellas':sum(sum(x['stars'].values()) for x in user_stats.values()),'puntos_progreso':sum(x['points'] for x in user_stats.values()),'niveles':per,'totales':totals,'edad':dict(age),'grado':dict(grade),'categorias':dict(category),'actividad':[{'dia':k,'partidas':days[k]} for k in sorted(days)[-90:]],'sugerencias':types,'motivos':reasons,'comentarios_revisados':list(approved)[:50]}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--revisar-sugerencias',action='store_true',help='Revisar mensajes de forma privada y redactar un resumen sin datos personales.')
    args=parser.parse_args();db=Firestore()
    print('Leyendo perfiles, progreso, resultados y sugerencias de '+PROJECT+'...')
    profiles=db.list('usuarios');devices=[];matches=[]
    for d in profiles:
        uid=docid(d);p=fields(d)
        if p.get('consentimiento_declarado') is not True or p.get('eliminacion_pendiente') is True:continue
        for x in db.list('progreso/'+segment('p_'+uid)+'/dispositivos'): devices.append((uid,x))
        for x in db.list('resultados/'+segment('r_'+uid)+'/partidas'): matches.append((uid,x))
    feedback=db.list('sugerencias');approved=[]
    if args.revisar_sugerencias:
        print('Revisión privada: NO pegues nombres, correos, direcciones ni otros datos identificables. Escribe únicamente una síntesis neutral; Enter omite. Se reemplazan las síntesis anteriores.')
        for d in feedback:
            x=fields(d); comment=x.get('comentario')
            if not isinstance(comment,str) or not comment.strip() or x.get('tipo') not in ('sugerencia','despedida'):continue
            print('\nTipo:',x['tipo'],'\nMensaje privado:',repr(comment))
            summary=input('Síntesis segura (máx. 200 caracteres): ').strip()[:200]
            if summary and '@' not in summary and 'http' not in summary.lower():approved.append({'tipo':x['tipo'],'texto':summary})
            if len(approved)>=50:break
    payload=aggregate(profiles,devices,matches,feedback,approved)
    print('Protección de privacidad: los mensajes sin revisión no se copian. El panel recibe únicamente estadísticas y síntesis revisadas.')
    db.set('panel_estadisticas/actual',payload)
    print('¡Panel actualizado! Perfiles autorizados:',payload['perfiles_autorizados'],'Partidas:',payload['totales']['intentos'])
if __name__=='__main__':
    try: main()
    except urllib.error.HTTPError as e:
        print('Error de Firebase / IAM:',e.code, e.reason,'Verifica el proyecto y permisos en Cloud Shell.',file=sys.stderr);sys.exit(1)
    except (OSError, subprocess.CalledProcessError) as e:
        print('No se pudo obtener acceso de Google Cloud. Ejecuta desde Cloud Shell con tu cuenta de Firebase.',file=sys.stderr);sys.exit(1)
