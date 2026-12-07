'use strict';
// Basic consent: do not load Google code or send events without an adult's opt-in.
(() => {
 const panel=document.getElementById('analytics-consent');
 const accept=document.getElementById('analytics-accept');
 const decline=document.getElementById('analytics-decline');
 const note=document.getElementById('analytics-choice');
 const base='https://luchaneitor.github.io/NutriKids/';
 let measurementId='', active=false, initialized=false, pageViewSent=false;
 function gtag(){window.dataLayer.push(arguments)}
 const consentKey='nk-web-analytics-choice';
 function getChoice(){try{return sessionStorage.getItem(consentKey)}catch{return null}}
 function setChoice(choice){try{sessionStorage.setItem(consentKey,choice)}catch{}}
 function enable(){
  if(!measurementId||active)return;
  active=true;
  window['ga-disable-'+measurementId]=false;
  window.dataLayer=window.dataLayer||[];
  if(!initialized){
   initialized=true;
   gtag('consent','default',{analytics_storage:'denied',ad_storage:'denied',ad_user_data:'denied',ad_personalization:'denied'});
   gtag('js',new Date());
   gtag('set','allow_google_signals',false);
   gtag('set','allow_ad_personalization_signals',false);
   gtag('consent','update',{analytics_storage:'granted',ad_storage:'denied',ad_user_data:'denied',ad_personalization:'denied'});
   gtag('config',measurementId,{send_page_view:false,cookie_prefix:'nk',cookie_path:'/NutriKids/',cookie_expires:0,allow_google_signals:false,allow_ad_personalization_signals:false,page_location:base,page_referrer:''});
   const script=document.createElement('script');
   script.async=true;script.src='https://www.googletagmanager.com/gtag/js?id='+encodeURIComponent(measurementId);
   document.head.appendChild(script);
  }else gtag('consent','update',{analytics_storage:'granted',ad_storage:'denied',ad_user_data:'denied',ad_personalization:'denied'});
  if(!pageViewSent){pageViewSent=true;gtag('event','page_view',{send_to:measurementId,page_location:base,page_title:'NutriKids',page_referrer:''})}
  note.textContent='Medición voluntaria activada.';
 }
 function disable(){
  active=false;
  if(measurementId)window['ga-disable-'+measurementId]=true;
  // Delete only analytics cookies for this site. Never touch authentication.
  for(const cookie of document.cookie.split(';')){
   const name=cookie.trim().split('=')[0];
   if(name==='nk_ga'||name.startsWith('nk_ga_')||name==='nk__ga'||name.startsWith('nk__ga_')){
    for(const path of ['/NutriKids/']){
     document.cookie=name+'=; Max-Age=0; path='+path+'; SameSite=Lax';
     document.cookie=name+'=; Max-Age=0; path='+path+'; domain='+location.hostname+'; SameSite=Lax';
    }
   }
  }
  note.textContent='Medición desactivada. Puedes seguir usando la página.';
 }
 accept.addEventListener('click',()=>{setChoice('accepted');enable()});
 decline.addEventListener('click',()=>{setChoice('declined');disable()});
 document.getElementById('download').addEventListener('click',ev=>{
  if(!active||ev.currentTarget.getAttribute('aria-disabled')==='true'||!ev.currentTarget.href)return;
  // Do not delay, prevent, or alter the real download.
  gtag('event','apk_download_click',{send_to:measurementId,page_location:base,page_referrer:''});
 });
 fetch('analytics-config.json',{cache:'no-store'}).then(r=>r.ok?r.json():null).then(c=>{
  if(!c||!/^G-[A-Z0-9]+$/.test(c.measurementId))return;
  measurementId=c.measurementId;
  panel.hidden=false;
  if(getChoice()==='accepted')enable();else if(getChoice()==='declined')disable();
 }).catch(()=>{});
})();
