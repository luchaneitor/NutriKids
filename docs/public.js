'use strict';
const download = document.querySelector('#download');
const statusEl = document.querySelector('#release-status');
async function getRelease(){
 try {
  const res = await fetch('https://api.github.com/repos/luchaneitor/NutriKids/releases/latest',{headers:{Accept:'application/vnd.github+json'},cache:'no-store'});
  if(res.status===404) throw new Error('notpublished');
  if(!res.ok) throw new Error('offline');
  const release = await res.json();
  const apk = (release.assets||[]).find(a => /\.apk$/i.test(a.name) && typeof a.browser_download_url==='string' && a.browser_download_url.startsWith('https://github.com/luchaneitor/NutriKids/releases/download/'));
  if(!apk) throw new Error('notpublished');
  download.href = apk.browser_download_url;
  download.textContent='Descargar APK ↓';download.removeAttribute('aria-disabled');download.removeAttribute('tabindex');download.classList.remove('disabled');
  statusEl.textContent='Versión '+release.tag_name+' · '+(apk.size/1048576).toFixed(1)+' MB';
 }catch(e){
  download.textContent='APK aún no disponible';
  statusEl.textContent=e.message==='notpublished'?'La descarga aparecerá cuando se publique la APK oficial.':'No se pudo consultar la descarga. Revisa las versiones en GitHub.';
 }
}
getRelease();
