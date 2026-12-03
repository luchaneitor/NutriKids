import { initializeApp } from 'https://www.gstatic.com/firebasejs/13.4.0/firebase-app.js';
import { initializeAuth, inMemoryPersistence, browserPopupRedirectResolver, GoogleAuthProvider, signInWithPopup, signOut } from 'https://www.gstatic.com/firebasejs/13.4.0/firebase-auth.js';
// Public Firebase configuration, not a service credential.
const app=initializeApp({
 apiKey:'AIzaSyDWTO3uLf1cDoTIWVL_ZxA6RK67KpOPi1A',
 authDomain:'nutrikids-e03b8.firebaseapp.com',projectId:'nutrikids-e03b8'
},'nutrikids-panel');
const auth=initializeAuth(app,{persistence:inMemoryPersistence,popupRedirectResolver:browserPopupRedirectResolver});
export async function googleLogin(){
 const provider=new GoogleAuthProvider();
 provider.setCustomParameters({prompt:'select_account'});
 const {user}=await signInWithPopup(auth,provider);
 const token=await user.getIdTokenResult();
 return {localId:user.uid,idToken:token.token,expiresIn:Math.max(0,Math.floor((new Date(token.expirationTime).getTime()-Date.now())/1000))};
}
export function googleLogout(){return signOut(auth)}
