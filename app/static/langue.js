// Francais (reference) ou anglais. Charge avant tout le reste. Une phrase absente de en.js reste en francais.
const LANGUE=/(?:^|; )langue=en(?:;|$)/.test(document.cookie)?'en':'fr',LOC=LANGUE=='en'?'en-GB':'fr-FR',DEC=LANGUE=='en'?'.':',',MANQUE=new Set();
let TR=x=>x;const nz=(c,s)=>c?.cip?.norme?s.replaceAll('C.I.P.',c.cip.norme):s;
if(LANGUE=='en'){document.documentElement.lang='en';document.write('<script src="en.js"><\/script>');
const net=s=>s.replace(/[’‘]/g,"'").replace(/\s+/g,' ').trim(),X=new Map(),P=[],vus=new Map();let pret=false;
// « # » : un nombre, recopie tel quel (deja ecrit dans la langue choisie : ne jamais toucher a ses virgules) ; « {} » : n'importe quel texte, traduit a son tour ; $1, $2 dans l'anglais pour changer l'ordre
const prepare=()=>{pret=true;for(const[f,e]of window.EN)for(const k of new Set([net(f),net(f).replace(/(\d),(\d)/g,'$1.$2')])){if(!/#|\{\}/.test(k)){X.set(k,e);continue}P.push([new RegExp('^'+k.split(/(#|\{\})/).map(x=>x=='#'?'([+\\-−]?\\d[\\d ., ]*|–)':x=='{}'?'(.+?)':x.replace(/[.*+?^${}()|[\]\\\/]/g,'\\$&')).join('')+'$'),e,k.replace(/#|\{\}/g,'').length])}P.sort((a,b)=>b[2]-a[2])};
const maj=(s,f)=>s&&s[0][f]()+s.slice(1),exact=k=>{if(X.has(k))return X.get(k);const b=maj(k,'toLowerCase'),h=maj(k,'toUpperCase');return b!=k&&X.has(b)?maj(X.get(b),'toUpperCase'):h!=k&&X.has(h)?maj(X.get(h),'toLowerCase'):null};
const pose=(e,m)=>{const v=m.map(x=>/^[+\-−\d ., –]+$/.test(x)?x:trad(x)[0]);if(/\$\d/.test(e))return e.replace(/\$(\d)/g,(_,i)=>v[i-1]);let i=0;return e.replace(/#|\{\}/g,()=>v[i++])};
const LETTRES=/[A-Za-zÀ-ÿ]{2}|[À-ÿ]/;
function entier(k){const e=exact(k);if(e!=null)return e;if(k.includes(' · ')){const l=k.split(' · ').map(trad);return l.every(x=>x[1])?l.map(x=>x[0]).join(' · '):null}for(const[x,e]of P){const m=k.match(x);if(m)return pose(e,m.slice(1))}const b=maj(k,'toLowerCase');if(b!=k&&!/[.!?…] /.test(k))for(const[x,e]of P){const m=b.match(x);if(m)return maj(pose(e,m.slice(1)),'toUpperCase')}return null}
// Texte entier, sinon phrase par phrase en prenant chaque fois la plus longue suite connue
function trad(s){const k=net(s);if(!LETTRES.test(k))return[s,true];if(vus.has(k))return vus.get(k);let e=entier(k),r=e!=null?[e,true]:null;
if(!r){const l=k.split(/(?<=[.!?…]) (?=[A-ZÀ-Ý«⚠])/),o=[];let i=0;while(l.length>1&&i<l.length){let j=l.length,t=null;for(;j>i;j--){t=entier(l.slice(i,j).join(' '));if(t!=null)break}if(t==null)break;o.push(t);i=j}if(l.length>1&&i==l.length)r=[o.join(' '),true]}
if(!r&&k.includes(' · '))r=[k.split(' · ').map(x=>trad(x)[0]).join(' · '),false];if(!r){r=[s,false];MANQUE.add(k)}if(vus.size>5000)vus.clear();vus.set(k,r);return r}
TR=s=>{if(typeof s!='string'||!window.EN)return s;if(!pret)prepare();const c=s.trim();if(!c)return s;const[r,ok]=trad(c);if(!ok&&r==c)return s;const a=s.slice(0,s.indexOf(c[0])),z=s.slice(s.trimEnd().length);return(/^[:;,.?!]/.test(r)?'':a)+r+z};
// Traduit ce qui s'affiche, au moment ou la page ou un script l'ecrit. Les messages des membres (classe txt) restent tels quels.
const fait=new WeakMap(),AT=['placeholder','aria-label','title','label','data-t'];
const texte=n=>{if(!window.EN||fait.get(n)==n.data)return;const p=n.parentElement;if(!p||/^(SCRIPT|STYLE|TEXTAREA)$/.test(p.tagName)||p.closest('.txt'))return;const r=TR(n.data);fait.set(n,r);if(r!=n.data)n.data=r};
const attrs=e=>{if(!window.EN)return;for(const a of AT)if(e.hasAttribute(a)){const v=e.getAttribute(a),r=TR(v);if(r!=v&&e['_'+a]!=v){e['_'+a]=r;e.setAttribute(a,r)}}};
const tour=n=>{if(n.nodeType==3)return texte(n);if(n.nodeType!=1)return;attrs(n);for(const c of n.childNodes)tour(c)};
new MutationObserver(l=>{for(const m of l)if(m.type=='characterData')texte(m.target);else if(m.type=='attributes')attrs(m.target);else m.addedNodes.forEach(tour)}).observe(document.documentElement,{childList:true,subtree:true,characterData:true,attributes:true,attributeFilter:AT});
addEventListener('DOMContentLoaded',()=>tour(document.documentElement));
const cf=window.confirm.bind(window);window.confirm=m=>cf(TR(m))}
// Bouton drapeau : montre la langue vers laquelle on passe
{const garde=location.hash.match(/^#(jeton=[\w-]+|plan-\d+-\d+)$/)?.[0]??'',champs=()=>document.querySelectorAll('main textarea[id],#titre'),
D={en:'<svg viewBox="0 0 60 36" aria-hidden="true"><path fill="#012169" d="M0 0h60v36H0z"/><path stroke="#fff" stroke-width="7" d="M0 0l60 36M60 0L0 36"/><path stroke="#c8102e" stroke-width="3" d="M0 0l60 36M60 0L0 36"/><path stroke="#fff" stroke-width="12" d="M30 0v36M0 18h60"/><path stroke="#c8102e" stroke-width="7" d="M30 0v36M0 18h60"/></svg>',fr:'<svg viewBox="0 0 60 36" aria-hidden="true"><path fill="#fff" d="M0 0h60v36H0z"/><path fill="#002395" d="M0 0h20v36H0z"/><path fill="#ed2939" d="M40 0h20v36H40z"/></svg>'};
addEventListener('DOMContentLoaded',()=>{const v=LANGUE=='en'?'fr':'en',b=document.createElement('button');b.type='button';b.id='langue';b.className='sec';b.lang=v;b.innerHTML=D[v];const n=v=='en'?'English':'Français';b.setAttribute('aria-label',n);b.title=n;
b.onclick=()=>{try{sessionStorage.brouillon=JSON.stringify([...champs()].map(e=>[e.id,e.value]))}catch{}document.cookie=`langue=${v}; path=/; max-age=31536000; SameSite=Lax`+(location.protocol=='https:'?'; Secure':'');if(garde)history.replaceState(null,'',location.pathname+garde);location.reload()};document.querySelector('h1').after(b);
try{for(const[i,x]of JSON.parse(sessionStorage.brouillon??'[]')){const e=document.getElementById(i);if(e&&!e.value)e.value=x}delete sessionStorage.brouillon}catch{}})}
