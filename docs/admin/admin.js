'use strict';
// Firebase API key identifies the project, not a privileged credential.
// The server verifies the ID token and the admin allowlist in Firestore Rules.
const project='nutrikids-e03b8', key='AIzaSyDWTO3uLf1cDoTIWVL_ZxA6RK67KpOPi1A';
const root='https://firestore.googleapis.com/v1/projects/'+project+'/databases/(default)/documents/';
const $=id=>document.getElementById(id);
const nf=new Intl.NumberFormat('es-MX');
const fmt=v=>nf.format(Number.isFinite(v)?v:0);
const value=v=>Number.isFinite(v)?v:0;
let session=null, payload=null, loading=false, generation=0, expiryTimer;
let googleClient=null, signInPending=false, googleLoadFailed=false;
const names={inicio:'Resumen general',perfiles:'Perfiles y preferencias',niveles:'Progreso y resultados',feedback:'Buzón y despedidas',evaluacion:'Evaluación del aprendizaje',aprendizaje:'Aprendizaje por grado',alumnos:'Alumnos anónimos',logros:'Logros e insignias',web:'Visitas y descargas'};
const worlds=['Huerto de aventuras','Campos de cereales','Granja de Sandy'];
const reasons={dificultad:'Retos muy difíciles',errores:'Fallas de la app',interes:'Más juegos y actividades',tiempo:'Falta de tiempo',privacidad:'Privacidad',otro:'Otro motivo'};
const node=(tag,cls,txt)=>{let el=document.createElement(tag);if(cls)el.className=cls;if(txt!==undefined)el.textContent=txt;return el};
function decode(v){
 if('mapValue' in v)return Object.fromEntries(Object.entries(v.mapValue.fields||{}).map(([k,x])=>[k,decode(x)]));
 if('arrayValue' in v)return (v.arrayValue.values||[]).map(decode);
 if('integerValue' in v)return Number(v.integerValue);
 if('doubleValue' in v)return Number(v.doubleValue);
 return Object.values(v)[0];
}
async function read(path,token){
 const res=await fetch(root+path,{headers:{Authorization:'Bearer '+token},cache:'no-store'});
 if(!res.ok){const e=new Error('read');e.status=res.status;throw e}
 const d=await res.json();
 return Object.fromEntries(Object.entries(d.fields||{}).map(([k,v])=>[k,decode(v)]));
}
function setStatus(msg,kind=''){ $('status').textContent=msg;$('status').className='status '+kind }
function loginButtons(busy=false){
 signInPending=busy;
 $('login-button').disabled=busy;$('login-button').textContent=busy?'Verificando…':'Iniciar sesión →';
 $('google-login').disabled=busy||!googleClient;
 $('google-label').textContent=busy?'Verificando…':googleClient?'Continuar con Google':googleLoadFailed?'Google no disponible':'Cargando acceso con Google…';
}
function logout(message=''){
 const g=++generation;clearTimeout(expiryTimer);session=null;payload=null;loading=false;releaseMetrics=null;releaseAttempt=0;releaseLoading=false;
 $('app').hidden=true;$('access').hidden=false;$('password').value='';$('login-error').textContent=message;
 loginButtons(!!googleClient);
 if(googleClient)googleClient.googleLogout().catch(()=>{}).finally(()=>{if(g===generation)loginButtons(false)});
 for(const id of ['kpis','world-bars','result-donut','activity','profile-kpis','ages','grades','categories','levels','win-bars','progress-kpis','feedback-kpis','reasons','comments','eval-kpis','eval-bars','eval-change','eval-groups','eval-items','eval-ages','eval-grades','eval-note',...schoolIds,...webIds]) $(id).replaceChildren();
}
$('logout').addEventListener('click',()=>logout());
$('toggle-password').addEventListener('click',()=>{
 const visible=$('password').type==='password';$('password').type=visible?'text':'password';$('toggle-password').textContent=visible?'Ocultar':'Ver';$('toggle-password').setAttribute('aria-pressed',String(visible));$('toggle-password').setAttribute('aria-label',visible?'Ocultar contraseña':'Mostrar contraseña');
});
async function enterAuthorized(auth,g){
 const admin=await read('administradores/'+encodeURIComponent(auth.localId),auth.idToken);
 if(admin.activo!==true)throw new Error('denied');
 if(g!==generation)return;
 session={token:auth.idToken,uid:auth.localId};$('access').hidden=true;$('app').hidden=false;
 expiryTimer=setTimeout(()=>logout('La sesión expiró. Vuelve a iniciar sesión.'),Math.max(1000,Number(auth.expiresIn||3600)*1000-10000));
 show('inicio');await refresh();
}
function loginError(e){
 if(e.message==='login')return 'No se pudo iniciar sesión. Verifica tu correo y contraseña.';
 if(e.message==='denied'||e.status===403||e.status===404)return 'Acceso restringido. La cuenta debe tener correo verificado y autorización administrativa.';
 if(e.code==='auth/unauthorized-domain')return 'El dominio del panel todavía no está autorizado en Firebase Authentication. Agrega luchaneitor.github.io en Dominios autorizados.';
 if(e.code==='auth/popup-blocked')return 'El navegador bloqueó la ventana de Google. Permite las ventanas emergentes e inténtalo de nuevo.';
 if(e.code==='auth/popup-closed-by-user'||e.code==='auth/cancelled-popup-request')return 'Se canceló el acceso con Google. Puedes intentarlo nuevamente.';
 if(e.code==='auth/operation-not-allowed')return 'El proveedor Google no está habilitado en Firebase Authentication.';
 if(e.code==='auth/account-exists-with-different-credential')return 'Esta cuenta utiliza otro método de acceso en Firebase. Utiliza su método original.';
 return 'No se pudo validar el acceso. Comprueba la conexión e inténtalo de nuevo.';
}
$('login').addEventListener('submit',async ev=>{
 ev.preventDefault();if(signInPending)return;const g=++generation;loginButtons(true);$('login-error').textContent='';
 try{
  const response=await fetch('https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword?key='+key,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({email:$('email').value.trim(),password:$('password').value,returnSecureToken:true})});
  $('password').value='';
  if(!response.ok)throw new Error('login');
  await enterAuthorized(await response.json(),g);
 }catch(e){if(g===generation)logout(loginError(e))}
});
$('google-login').addEventListener('click',async()=>{
 if(signInPending||!googleClient)return;
 const g=++generation;loginButtons(true);$('login-error').textContent='';
 try{await enterAuthorized(await googleClient.googleLogin(),g)}
 catch(e){if(g===generation)logout(loginError(e))}
});
// Preload SDK before the user clicks, so the pop-up is initiated by a real gesture.
import('./google-auth.js?v=2').then(m=>{googleClient=m;if(!signInPending)loginButtons(false)})
 .catch(()=>{googleLoadFailed=true;if(!signInPending)loginButtons(false)});
async function refresh(){
 if(!session||loading)return;
 refreshRelease();
 const g=generation,token=session.token;loading=true;$('refresh').disabled=true;$('export').disabled=true;
 setStatus('Consultando la instantánea de Firebase…','pending');
 try{
  const d=await read('panel_estadisticas/actual',token);
  if(g!==generation)return;
  if(d.schema!==1||!Array.isArray(d.niveles)||!d.totales)throw new Error('schema');
  payload=d;render();
  const date=new Date(d.actualizado);
  setStatus('Datos sincronizados · '+(Number.isNaN(date.valueOf())?'fecha no disponible':date.toLocaleString('es-MX'))+' · '+(d.origen==='automatico'?'Actualización automática cada 30 min (aprox.)':'Instantánea manual; actualización automática pendiente'));
  $('export').disabled=false;
 }catch(e){
  if(g!==generation)return;
  payload=null;render();
  if(e.status===401||e.status===403){logout('La sesión no tiene permiso para consultar los datos o ya venció.');return}
  setStatus(e.status===404?'Todavía no hay una instantánea. Espera la primera ejecución de la automatización o completa su configuración.':'No se pudieron consultar las estadísticas. Revisa tu conexión o la configuración.','bad');
 }finally{if(g===generation){loading=false;$('refresh').disabled=false;}}
}
$('refresh').addEventListener('click',refresh);
// Una sola lectura del agregado por minuto con la pestaña visible.
setInterval(()=>{if(session&&!document.hidden)refresh()},60000);
function show(page){
 $('heading').textContent=names[page];document.querySelectorAll('.view').forEach(v=>v.hidden=v.id!=='view-'+page);
 document.querySelectorAll('[data-page]').forEach(b=>b.classList.toggle('active',b.dataset.page===page));
}
document.querySelectorAll('[data-page]').forEach(b=>b.addEventListener('click',()=>show(b.dataset.page)));
function kpis(id,items){
 const container=$(id);container.replaceChildren(...items.map(([label,v,note,icon])=>{
  const card=node('article','kpi');if(icon)card.append(node('span','kpi-icon',icon));card.append(node('span','',label),node('strong','',v===null?'—':v),node('small','',note||''));return card;
 }));
}
function empty(id,msg='No hay datos registrados.'){ $(id).replaceChildren(node('p','empty',msg)); }
function bars(id,entries,{percent=false,colors=[]}={}){
 const container=$(id);container.replaceChildren();
 if(!entries.length||!entries.some(x=>value(x[1])>0)){empty(id);return}
 const max=percent?100:Math.max(1,...entries.map(x=>value(x[1])));
 for(const [i,[label,v]] of entries.entries()){
  const row=node('div','bar-row');const track=node('div','track');const bar=node('span','fill '+(colors[i]||''));bar.style.width=Math.min(100,Math.max(0,value(v)/max*100))+'%';track.append(bar);row.append(node('span','',label),node('b','',fmt(v)+(percent?'%':'')),track);container.append(row);
 }
}
function time(s){const sec=Math.round(value(s));return sec>=60?Math.floor(sec/60)+'m '+sec%60+'s':sec+' s'}
function levels(){
 const d=payload;if(!d){const tr=node('tr'),td=node('td','empty','Sin instantánea');td.colSpan=8;tr.append(td);$('levels').replaceChildren(tr);empty('win-bars');return}
 const w=Number($('world-filter').value);const rows=d.niveles.filter(n=>!w||n.mundo===w);$('levels').replaceChildren(...rows.map(n=>{
  const tr=node('tr');[ 'Nivel '+n.nivel+' · M'+n.mundo,fmt(n.intentos),fmt(n.victorias),fmt(n.derrotas),fmt(n.aciertos),fmt(n.errores),n.intentos?time(n.segundos/n.intentos):'—',fmt(n.completaron)].forEach((x,i)=>tr.append(node('td',i===0?'':'num',x)));return tr;
 }));
 bars('win-bars',rows.map(n=>['Nivel '+n.nivel,n.intentos?Math.round(n.victorias/n.intentos*100):0]),{percent:true});
}
$('world-filter').addEventListener('change',levels);
function evalTable(id,rows,emptyMsg){
 const body=$(id);body.replaceChildren();
 if(!rows?.length){const tr=node('tr'),td=node('td','empty',emptyMsg);td.colSpan=5;tr.append(td);body.append(tr);return}
 for(const r of rows){const tr=node('tr');[r.tema,fmt(r.n),fmt(r.inicial)+'%',fmt(r.final)+'%',(r.cambio_pp>0?'+':'')+fmt(r.cambio_pp)].forEach((v,i)=>tr.append(node('td',i?'num':'',v)));body.append(tr)}
}
function renderEvaluation(){
 const e=payload?.evaluacion, ready=e?.version===1&&e.estado==='listo';
 $('eval-note').textContent=!ready?'Aún no hay una instantánea de evaluación configurada. Revisa la configuración privada y ejecuta la sincronización.':e.oficial?'Cohorte marcada como oficial por el administrador. Verifica el protocolo antes de interpretar.':'Modo de prueba: estos resultados no deben usarse como evidencia oficial.';
 const v=k=>ready?fmt(e[k]):null, pct=k=>ready&&e.n>0?fmt(e[k])+'%':null;
 kpis('eval-kpis',[['Participantes autorizados',v('autorizados')],['Iniciales válidas',v('iniciales')],['Pares completos',v('finales')],['Inicial sin final',v('pendientes')],['Promedio inicial',pct('inicial'),'Solo pares completos'],['Promedio final',pct('final'),'Solo pares completos'],['Cambio medio',ready&&e.n>0?(e.cambio_pp>0?'+':'')+fmt(e.cambio_pp)+' pp':null],['Registros inconsistentes',v('inconsistentes'),'Excluidos de la comparación'],['Perfiles de prueba excluidos',v('excluidos')]]);
 if(ready&&e.n>0){
  if(e.inicial===0&&e.final===0)$('eval-bars').replaceChildren(node('p','','Inicial: 0% · Final: 0%'));
  else bars('eval-bars',[['Inicial',e.inicial],['Final',e.final]],{percent:true,colors:['gold','']});
  bars('eval-change',[['Mejoraron',e.mejoraron],['Sin cambio',e.igual],['Disminuyeron',e.disminuyeron]],{colors:['','gold','red']});
 }else{empty('eval-bars','Sin pares completos');empty('eval-change','Sin pares completos')}
 for(const [id,k] of [['eval-groups','grupos'],['eval-items','preguntas'],['eval-ages','edades'],['eval-grades','grados']])evalTable(id,ready?e[k]:[],k==='edades'||k==='grados'?'Sin datos suficientes para un desglose seguro.':'Sin pares completos.');
}
function appendEvaluationCSV(rows,e){
 if(e?.version!==1||e.estado!=='listo')return;
 rows.push(['Evaluación','Modo',e.oficial?'Cohorte oficial declarada':'Prueba','Instrumento v1']);
 for(const k of ['autorizados','iniciales','finales','pendientes','inconsistentes','excluidos','inicial','final','cambio_pp','mejoraron','igual','disminuyeron'])rows.push(['Evaluación',k,e[k]??'','Comparación solo de pares válidos para promedios']);
 for(const [section,key] of [['Grupo','grupos'],['Pregunta','preguntas'],['Edad','edades'],['Grado','grados']])for(const r of e[key]||[])for(const k of ['n','inicial','final','cambio_pp'])rows.push(['Evaluación / '+section,r.tema+' / '+k,r[k],'']);
}
function render(){
 renderEvaluation();renderSchool();renderWeb();
 const d=payload,t=d?.totales||{};
 kpis('kpis',[
 ['Perfiles autorizados',d?fmt(d.perfiles_autorizados):null,'Consentimiento declarado','◎'],
 ['Jugadores activos',d?fmt(d.jugadores):null,'Con partidas registradas','♟'],
 ['Partidas jugadas',d?fmt(t.intentos):null,'Victorias y derrotas','▦'],
 ['Estrellas obtenidas',d?fmt(d.estrellas):null,'Mejor estrella por nivel','★']]);
 kpis('profile-kpis',[['Perfiles existentes',d?fmt(d.perfiles):null,'Documentos en usuarios'],['Perfiles autorizados',d?fmt(d.perfiles_autorizados):null,'Incluidos en el análisis']]);
 kpis('progress-kpis',[['Estrellas',d?fmt(d.estrellas):null],['Puntos acumulados',d?fmt(d.puntos_progreso):null],['Aciertos',d?fmt(t.aciertos):null],['Errores',d?fmt(t.errores):null],['Tiempo medio por partida',d&&t.intentos?time(t.segundos/t.intentos):null],['Aportes de dispositivos',d?fmt(d.dispositivos):null]]);
 kpis('feedback-kpis',[['Sugerencias',d?fmt(d.sugerencias?.sugerencia):null],['Encuestas de despedida',d?fmt(d.sugerencias?.despedida):null]]);
 if(!d){for(const id of ['world-bars','result-donut','activity','ages','grades','categories','reasons','comments'])empty(id,'Sin instantánea disponible');levels();return}
 bars('world-bars',worlds.map((n,i)=>[n,d.niveles.filter(x=>x.mundo===i+1).reduce((s,x)=>s+value(x.intentos),0)]),{colors:['','gold','red']});
 if(t.intentos>0){const pct=Math.round(t.victorias/t.intentos*100),wrap=node('div','donut-wrap'),donut=node('div','donut'),inside=node('div');donut.style.setProperty('--pct',pct+'%');inside.append(node('strong','',pct+'%'),node('small','muted','Victorias'));donut.append(inside);const legend=node('div','legend');for(const [l,v,c] of [['Victorias',t.victorias,''],['Derrotas',t.derrotas,'loss']]){const p=node('p');p.append(node('i',c),document.createTextNode(l+' · '+fmt(v)));legend.append(p)}wrap.append(donut,legend);$('result-donut').replaceChildren(wrap)}else empty('result-donut');
 const activity=d.actividad||[];if(activity.length){const chart=node('div','activity-chart'),max=Math.max(1,...activity.map(x=>value(x.partidas)));for(const a of activity){const b=node('span');b.style.height=Math.max(2,value(a.partidas)/max*100)+'%';b.title=a.dia+' · '+a.partidas+' partidas';b.setAttribute('aria-label',b.title);chart.append(b)}const labels=node('div','activity-labels');labels.append(node('span','',activity[0].dia),node('span','',activity[activity.length-1].dia));$('activity').replaceChildren(chart,labels)}else empty('activity');
 bars('ages',Object.entries(d.edad||{}).sort().map(([k,v])=>[k==='Sin especificar'?k:k+' años',v]));
 bars('grades',Object.entries(d.grado||{}).sort().map(([k,v])=>[k==='Sin especificar'?k:k+'° de primaria',v]));
 bars('categories',Object.entries(d.categorias||{}).sort((a,b)=>b[1]-a[1]));
 levels();bars('reasons',Object.entries(reasons).map(([k,l])=>[l,value(d.motivos?.[k])]));
 const comments=d.comentarios_revisados||[];if(!comments.length)empty('comments','No hay síntesis revisadas. Los mensajes originales permanecen privados.');else $('comments').replaceChildren(...comments.map(c=>{const el=node('div','message');el.append(node('span','tag',c.tipo==='despedida'?'Despedida':'Sugerencia'),node('p','',c.texto));return el}));
}
function csvCell(x){let s=String(x??'');if(/^[=+\-@\t\r\n]/.test(s))s="'"+s;return '"'+s.replaceAll('"','""')+'"'}
$('export').addEventListener('click',()=>{
 if(!payload||!session)return;const d=payload;
 const rows=[['Sección','Indicador','Valor','Detalle'],['General','Instantánea',d.actualizado,'UTC'],['Perfiles','Con consentimiento',d.perfiles_autorizados,''],['Progreso','Estrellas',d.estrellas,''],['Progreso','Puntos',d.puntos_progreso,'']];
 for(const [k,v] of Object.entries(d.totales||{}))rows.push(['Totales',k,v,'']);
 for(const [n,items] of [['Edad',d.edad],['Grado',d.grado],['Categoría',d.categorias],['Buzón',d.sugerencias],['Despedidas',d.motivos]])for(const [k,v] of Object.entries(items||{}))rows.push([n,k,v,'']);
 for(const n of d.niveles)for(const k of ['intentos','victorias','derrotas','aciertos','errores','segundos','puntos','jugadores','completaron'])rows.push(['Nivel '+n.nivel,k,n[k],'Mundo '+n.mundo]);
 appendEvaluationCSV(rows,d.evaluacion);appendSchoolCSV(rows,schoolData());
 if(d.analitica_web?.estado==='listo')for(const k of ['visitantes','visitas','vistas','clics_apk','visitantes_clic'])rows.push(['Analítica web · 30 días',k,d.analitica_web[k],'Medición voluntaria']);
 if(releaseMetrics)rows.push(['GitHub Releases','Descargas APK',releaseMetrics.downloads,releaseMetrics.version+' · acumulado']);
 const url=URL.createObjectURL(new Blob(['\ufeff'+rows.map(r=>r.map(csvCell).join(',')).join('\r\n')],{type:'text/csv;charset=utf-8'}));const a=node('a');a.href=url;a.download='NutriKids_estadisticas.csv';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
});
const schoolOptions=[['general','Todos los grados'],['s:1-2','Sección · 1° y 2°'],['g:1','1° de primaria'],['g:2','2° de primaria'],['s:3-4','Sección · 3° y 4°'],['g:3','3° de primaria'],['g:4','4° de primaria'],['s:5-6','Sección · 5° y 6°'],['g:5','5° de primaria'],['g:6','6° de primaria'],['g:Sin especificar','Grado sin especificar']];
const schoolIds=['school-kpis','school-eval','school-levels','school-compare','school-note','school-eval-note','student-table','student-note','achievement-note','achievement-kpis','achievement-list','achievement-compare'];
const schoolData=()=>payload?.educacion?.version===1?payload.educacion:null;
const schoolLabel=k=>schoolOptions.find(([v])=>v===k)?.[1]||k;
function schoolGroup(ed,k){return !ed?null:k==='general'?ed.general:k.startsWith('s:')?ed.secciones?.[k.slice(2)]:ed.grados?.[k.slice(2)]}
function studentInScope(r,k){return k==='general'||(k.startsWith('g:')?r.grado===k.slice(2):k.slice(2).split('-').includes(r.grado))}
const accuracy=t=>t.aciertos+t.errores?fmt(Math.round(t.aciertos/(t.aciertos+t.errores)*1000)/10)+'%':'—';
const average=(a,b)=>b?fmt(Math.round(a/b*10)/10):'—';
const evalVal=(e,k)=>e?.estado==='listo'&&e.n>0?fmt(e[k])+(k==='cambio_pp'?' pp':'%'):'—';
function tableEmpty(id,n,msg){const tr=node('tr'),td=node('td','empty',msg);td.colSpan=n;tr.append(td);$(id).replaceChildren(tr)}
function schoolRow(vals,kind=''){const tr=node('tr',kind);for(const [i,v] of vals.entries())tr.append(v instanceof Node?v:node('td',i?'num':'',v));return tr}
for(const id of ['school-scope','student-scope','achievement-scope']){
 const select=$(id);for(const [v,l] of schoolOptions){const opt=node('option','',l);opt.value=v;select.append(opt)}
 select.addEventListener('change',renderSchool);
}
function renderSchool(){
 const ed=schoolData(),school=schoolGroup(ed,$('school-scope').value),ach=schoolGroup(ed,$('achievement-scope').value);
 const note='Todavía no hay una instantánea con el desglose escolar. Espera la próxima actualización de Firebase.';
 $('school-note').textContent=school?schoolLabel($('school-scope').value)+' · '+fmt(school.perfiles)+' alumnos autorizados.':note;
 $('achievement-note').textContent=ach?schoolLabel($('achievement-scope').value)+' · '+fmt(ach.perfiles)+' alumnos autorizados.':note;
 if(!school||!ach){
   for(const id of ['school-kpis','school-eval','school-levels','achievement-list','achievement-kpis'])empty(id,note);
   $('school-eval-note').textContent='';$('student-note').textContent=note;
   tableEmpty('school-compare',12,note);tableEmpty('student-table',13,note);tableEmpty('achievement-compare',6,note);return;
 }
 const t=school.totales,e=school.evaluacion;
 kpis('school-kpis',[['Alumnos autorizados',fmt(school.perfiles)],['Con progreso',fmt(school.con_progreso)],['Partidas',fmt(t.intentos)],['Victorias',fmt(t.victorias)],['Derrotas',fmt(t.derrotas)],['Aciertos',fmt(t.aciertos)],['Errores',fmt(t.errores)],['% de aciertos',accuracy(t)],['Estrellas',fmt(school.estrellas)],['Puntos acumulados',fmt(school.puntos_progreso)],['Tiempo medio',t.intentos?time(t.segundos/t.intentos):'—'],['Logros',fmt(school.logros.obtenidos)]]);
 kpis('school-eval',[['Pares completos',e.estado==='listo'?fmt(e.n):null],['Inicial',evalVal(e,'inicial')],['Final',evalVal(e,'final')],['Cambio',evalVal(e,'cambio_pp')]]);
 $('school-eval-note').textContent=e.estado==='reservado'?'Desglose reservado: hay segmentos con menos de cinco pares válidos.':e.estado!=='listo'?'Instrumento pendiente de configuración.':e.oficial?'Cohorte oficial declarada.':'Modo de prueba; no usar como evidencia oficial.';
 bars('school-levels',school.niveles_completados.map((v,i)=>[i===9?'Desafío extra':'Nivel '+(i+1),v]));
 $('school-compare').replaceChildren(...schoolOptions.map(([k,l])=>{const g=schoolGroup(ed,k),x=g.totales,v=g.evaluacion;return schoolRow([l,fmt(g.perfiles),fmt(x.intentos),fmt(x.aciertos),fmt(x.errores),accuracy(x),fmt(g.estrellas),fmt(g.logros.obtenidos),v.estado==='listo'?fmt(v.n):'—',evalVal(v,'inicial'),evalVal(v,'final'),evalVal(v,'cambio_pp')],k==='general'||k.startsWith('s:')?'section-row':'')}));
 const students=ed.alumnos.filter(r=>studentInScope(r,$('student-scope').value));
 $('student-note').textContent=schoolLabel($('student-scope').value)+' · '+fmt(students.length)+' alumnos.';
 if(!students.length)tableEmpty('student-table',13,'No hay alumnos en esta selección.');
 else $('student-table').replaceChildren(...students.map(r=>{
   const x=r.totales,td=node('td','student-badges'),details=node('details'),summary=node('summary','',r.logros.length+'/10 · Ver logros'),list=node('ul');
   for(const n of r.logros)list.append(node('li','',ed.titulos_logros[n-1]));
   if(!r.logros.length)list.append(node('li','','Sin logros desbloqueados'));
   details.append(summary,list);td.append(details);
   return schoolRow([r.codigo,r.grado==='Sin especificar'?r.grado:r.grado+'°',fmt(x.intentos),fmt(x.victorias),fmt(x.derrotas),fmt(x.aciertos),fmt(x.errores),accuracy(x),x.intentos?time(x.segundos/x.intentos):'—',fmt(r.puntos_progreso),fmt(r.estrellas),fmt(r.niveles_completados)+'/10',td])
 }));
 const a=ach.logros;
 kpis('achievement-kpis',[['Logros desbloqueados',fmt(a.obtenidos),fmt(ach.perfiles*10)+' posibles'],['Alumnos con algún logro',fmt(a.con_logros)],['Promedio por alumno',average(a.obtenidos,ach.perfiles)+'/10'],['Aventura completa (10/10)',fmt(a.completos)]]);
 $('achievement-list').replaceChildren(...ed.titulos_logros.map((title,i)=>{
  const card=node('article','achievement-card'),heading=node('div','achievement-title'),track=node('div','track'),fill=node('div','fill gold'),n=a.por_logro[i],pct=ach.perfiles?Math.round(n/ach.perfiles*100):0;
  heading.append(node('span','achievement-star','★'),node('span','',title));fill.style.width=pct+'%';track.append(fill);
  card.append(heading,node('strong','',fmt(n)+' / '+fmt(ach.perfiles)+' alumnos'),track,node('small','muted',ach.perfiles?pct+'% desbloqueado':'Sin alumnos'));return card;
 }));
 $('achievement-compare').replaceChildren(...schoolOptions.map(([k,l])=>{const g=schoolGroup(ed,k),x=g.logros;return schoolRow([l,fmt(g.perfiles),fmt(x.con_logros),fmt(x.obtenidos),average(x.obtenidos,g.perfiles),fmt(x.completos)],k==='general'||k.startsWith('s:')?'section-row':'')}));
}
function appendSchoolCSV(rows,ed){
 if(!ed)return;
 for(const [k,label] of schoolOptions){
  const g=schoolGroup(ed,k),prefix='Escolar / '+label;
  for(const name of ['perfiles','jugadores','con_progreso','estrellas','puntos_progreso'])rows.push([prefix,name,g[name],'']);
  for(const [name,v] of Object.entries(g.totales))rows.push([prefix,name,v,'']);
  for(const [name,v] of Object.entries(g.logros))if(name!=='por_logro')rows.push([prefix,'Logros / '+name,v,'']);
  g.logros.por_logro.forEach((n,i)=>rows.push([prefix,ed.titulos_logros[i],n,'Alumnos con logro']));
  g.niveles_completados.forEach((n,i)=>rows.push([prefix,'Reto '+(i+1),n,'Alumnos que completaron']));
  const e=g.evaluacion;if(e.estado==='listo')for(const name of ['n','inicial','final','cambio_pp'])rows.push([prefix,'Evaluación / '+name,e[name],'Solo pares válidos']);
 }
 // No exportar filas individuales: el CSV permanece agregado y no incluye códigos NK.
}


const webIds=['web-kpis','web-note','apk-kpis','apk-note'];
let releaseMetrics=null,releaseAttempt=0,releaseLoading=false;
async function refreshRelease(){
 if(!session||releaseLoading)return;
 if(Date.now()-releaseAttempt<60000)return;
 const gen=generation;releaseAttempt=Date.now();releaseLoading=true;
 try{
  const res=await fetch('https://api.github.com/repos/luchaneitor/NutriKids/releases/latest',{headers:{Accept:'application/vnd.github+json'},cache:'no-store'});
  if(!res.ok)throw Error('release');
  const d=await res.json();
  const apks=(d.assets||[]).filter(a=>typeof a.name==='string'&&/\.apk$/i.test(a.name)&&Number.isInteger(a.download_count)&&a.download_count>=0);
  if(!apks.length)throw Error('no apk');
  if(gen!==generation)return;
  releaseMetrics={version:d.tag_name,downloads:apks.reduce((sum,a)=>sum+a.download_count,0),files:apks.length};
 }catch(e){if(gen===generation)releaseMetrics=null}
 finally{if(gen===generation){releaseLoading=false;renderWeb()}}
}
function renderWeb(){
 const w=payload?.analitica_web,ready=w?.estado==='listo';
 $('web-note').textContent=ready?'Medición voluntaria · informe de 30 días.':w?.estado==='no_disponible'?'Google Analytics no respondió. Comprueba permisos de lectura y la API.':'Medición de visitas pendiente de conectar con Google Analytics.';
 const n=k=>ready?fmt(w[k]):null;
 kpis('web-kpis',[['Visitantes medidos',n('visitantes'),'Usuarios distintos'],['Visitas',n('visitas'),'Sesiones'],['Vistas de página',n('vistas')],['Clics en Descargar APK',n('clics_apk')],['Visitantes que pulsaron',n('visitantes_clic')],['Tasa de visitantes que pulsaron',ready&&w.visitantes>0?fmt(Math.round(w.visitantes_clic/w.visitantes*1000)/10)+'%':null,'Entre visitantes medidos']]);
 const r=releaseMetrics;
 $('apk-note').textContent=r?'Versión '+r.version+' · contador acumulado de GitHub Releases':releaseLoading?'Consultando GitHub Releases…':'Descargas de GitHub no disponibles en este momento.';
 kpis('apk-kpis',[['Descargas del APK',r?fmt(r.downloads):null,'Total de la versión oficial'],['Archivos APK',r?fmt(r.files):null]]);
}
