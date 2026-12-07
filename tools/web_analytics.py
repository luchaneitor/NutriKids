"""Read only aggregated web metrics, never user identifiers, from GA4."""
import datetime
import json
from pathlib import Path
import re
import urllib.request

CONFIG = Path(__file__).resolve().parents[1] / 'docs' / 'analytics-config.json'

def report(token, config=None, request=None):
    if config is None:
        config=json.loads(CONFIG.read_text())
    prop,stream,measurement=(config.get(k,'') for k in ('propertyId','streamId','measurementId'))
    if not re.fullmatch(r'[0-9]+',str(prop)) or not re.fullmatch(r'[0-9]+',str(stream)) or not re.fullmatch(r'G-[A-Z0-9]+',str(measurement)):
        return {'estado':'sin_configurar'}
    endpoint=f'https://analyticsdata.googleapis.com/v1beta/properties/{prop}:runReport'
    def fetch(body):
        req=urllib.request.Request(endpoint,data=json.dumps(body).encode(),headers={'Authorization':'Bearer '+token,'Content-Type':'application/json'},method='POST')
        with urllib.request.urlopen(req,timeout=25) as response:
            return json.load(response)
    run=request or fetch
    def exact(field,value):
        return {'filter':{'fieldName':field,'stringFilter':{'matchType':'EXACT','value':str(value)}}}
    base={'dateRanges':[{'startDate':'29daysAgo','endDate':'today'}]}
    scope=exact('streamId',stream)
    def summary(metrics, event=None):
        body={**base,'metrics':[{'name':m} for m in metrics], 'dimensionFilter':scope if event is None else {'andGroup':{'expressions':[scope,exact('eventName',event)]}}}
        data=run(body)
        if data.get('metadata',{}).get('subjectToThresholding'):
            raise ValueError('privacy threshold')
        rows=data.get('rows',[])
        if not rows:return {m:0 for m in metrics}
        values=[int(float(v['value'])) for v in rows[0]['metricValues']]
        if len(values)!=len(metrics):raise ValueError('invalid report')
        return dict(zip(metrics,values))
    try:
        x=summary(['totalUsers','sessions','screenPageViews'])
        clicks=summary(['eventCount','totalUsers'],'apk_download_click')
        return {'estado':'listo','periodo_dias':30,'visitantes':x['totalUsers'],'visitas':x['sessions'],'vistas':x['screenPageViews'],'clics_apk':clicks['eventCount'],'visitantes_clic':clicks['totalUsers'],'actualizado':datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')}
    except (OSError,ValueError,KeyError,TypeError):
        # A missing permission or delayed API must not interrupt educational reports.
        return {'estado':'no_disponible'}
