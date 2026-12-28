// Lecture des seances d'un chronographe Garmin Xero, sur l'appareil : le fichier n'est jamais envoye.
// Formats : export CSV ou Excel de l'application ShotView (toutes langues, pieds/s ou m/s), fichier .fit copie par cable USB.
// Xero.lit(fichier) rend [{titre,date|null,vitesses (m/s),poids|null (gr),note,doute}] ; une erreur a un texte a montrer tel quel.
const Xero=(()=>{
const E=m=>Error(m),PI=.3048,MAXO=1e7,MAXD=4e7;
// « 1,369.8 » vaut 1369.8, « 696,7 » vaut 696.7 : le dernier separateur est la decimale, sauf une virgule suivie de trois chiffres
function nombre(t){t=String(t??'').replace(/[\s'’]/g,'');if(!/^-?\d[\d.,]*$/.test(t))return NaN;const v=t.lastIndexOf(','),p=t.lastIndexOf('.');if(v>=0&&p>=0)t=v>p?t.replace(/\./g,'').replace(',','.'):t.replace(/,/g,'');else if(v>=0)t=/^-?\d{1,3}(,\d{3})+$/.test(t)?t.replace(/,/g,''):t.replace(',','.');return Number(t)}
const net=t=>String(t??'').replace(/\ufeff/g,'').replace(/\s+/g,' ').trim();
let MOIS;const plat=t=>t.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
function mois(m){if(!MOIS){MOIS=new Map;for(const l of['en','fr','de','es','it','nl','pt','pl','sv','da','nb','fi','cs'])for(const s of['long','short'])for(let i=0;i<12;i++)for(const o of[{month:s},{month:s,day:'numeric'}])for(const p of new Intl.DateTimeFormat(l,o).formatToParts(new Date(2024,i,15)))if(p.type=='month')MOIS.set(plat(p.value).replace('.',''),i+1)}return MOIS.get(plat(m).replace('.',''))}
const iso=(a,m,j)=>{const d=new Date(Date.UTC(a,m-1,j));return a>2000&&a<2100&&d.getUTCMonth()==m-1&&d.getUTCDate()==j?d.toISOString().slice(0,10):null};
// Une date tout en chiffres (05/07/2026) est ambigue : non lue plutot que devinee
function date(t){t=net(t);let m=t.match(/\b(20\d\d)-(\d\d)-(\d\d)/);if(m)return iso(+m[1],+m[2],+m[3]);const a=t.match(/\b20\d\d\b/),n=(t.match(/\p{L}+/gu)??[]).map(mois).find(Boolean);if(!a||!n)return null;const j=t.slice(0,a.index).match(/\b\d{1,2}\b/);return j?iso(+a[0],n,+j[0]):null}
function decoupe(texte){const h=texte.split(/\r?\n/).find(l=>/^\s*"?#"?\s*[,;\t]/.test(l.replace(/\ufeff/g,'')));if(!h)return null;const s=h.replace(/\ufeff/g,'').match(/#"?\s*([,;\t])/)[1];
const L=[];for(const l of texte.replace(/\ufeff/g,'').split(/\r?\n/)){const o=[];let c='',q=false;for(let i=0;i<l.length;i++){const x=l[i];if(q){if(x=='"'){if(l[i+1]=='"'){c+='"';i++}else q=false}else c+=x}else if(x=='"'&&!c.trim()){q=true;c=''}else if(x==s){o.push(c);c=''}else c+=x}o.push(c);L.push(Object.assign(o,{brut:l}))}return L}
function tableau(L,nom){const h=L.findIndex(l=>net(l[0])=='#');if(h<0)throw E('Ce fichier ne ressemble pas à une séance de Garmin Xero.');
const u=net(L[h][1]).match(/\(([^)]*)\)/)?.[1].toUpperCase().replace(/\s/g,'')??'',k=/^(FPS|FT\/S|PI\/S|PIEDS\/S)$/.test(u)?PI:/^(MPS|M\/S)$/.test(u)?1:0;if(!k)throw E('Unité de vitesse non reconnue dans le fichier : saisis les vitesses à la main.');
const V=[];let i=h+1;for(;i<L.length&&/^\d+$/.test(net(L[i][0]));i++){const v=nombre(L[i][1]);if(!(v>0))throw E(`Le tir ${net(L[i][0])} est illisible dans le fichier.`);V.push(v)}
const r={titre:net((L[0].brut??L[0][0])||'').replace(/^"(.*)"$/,'$1'),date:null,vitesses:V.map(v=>+(v*k).toFixed(2)),poids:null,note:'',doute:false};if(h==0)r.titre='';let moy=null;
for(const l of L.slice(i)){const a=net(l[0]),b=net(l[1]);if(!b||a=='-')continue;const x=nombre(b);if(/\((GRAINS?|GRAN|GRANI|GRANOS|GR)\)/i.test(a)){if(x>0)r.poids=x}else if(/not[ae]|notiz/i.test(a)){if(b!='0.0')r.note=b}else if(moy==null&&x>0)moy=x;else if(!(x>0)||/date|datum|fecha|data/i.test(a))r.date??=date(b)}
r.date??=date((nom.match(/20\d\d-\d\d-\d\d/)??[''])[0]);if(moy&&V.length)r.doute=Math.abs(V.reduce((a,b)=>a+b)/V.length/moy-1)>.002;return r}
function fit(b,nom){const d=new DataView(b),e=E('Fichier .fit abîmé ou incomplet : recopie-le depuis le Xero.');try{
const h=d.getUint8(0),fin=h+d.getUint32(4,true);if(d.getUint32(8,true)!=0x5449462e)throw E('Ce fichier ne ressemble pas à une séance de Garmin Xero.');if(fin>b.byteLength)throw e;let i=h;const D={},T=[];let S=null;
while(i<fin){const r=d.getUint8(i++);let l;if(r&128)l=r>>5&3;else if(r&64){const le=!d.getUint8(i+1),g=d.getUint16(i+2,le),n=d.getUint8(i+4),F=[];i+=5;for(let j=0;j<n;j++,i+=3)F.push([d.getUint8(i),d.getUint8(i+1)]);let s=0;if(r&32){const k=d.getUint8(i++);for(let j=0;j<k;j++,i+=3)s+=d.getUint8(i+1)}D[r&15]={le,g,F,s};continue}else l=r&15;
const m=D[l];if(!m)throw e;const v={};for(const[n,t]of m.F){if(t==1)v[n]=d.getUint8(i);else if(t==2)v[n]=d.getUint16(i,m.le);else if(t==4)v[n]=d.getUint32(i,m.le);i+=t}i+=m.s;if(m.g==387)S=v;else if(m.g==388)T.push(v)}
if(!S&&!T.length)throw E('Ce fichier ne ressemble pas à une séance de Garmin Xero.');
const Q=T.filter(t=>t[0]>0&&t[0]<4294967295),q=S?.[253]??T[0]?.[253],j=q&&new Date((q+631065600)*1000);
return{titre:nom.replace(/\.fit$/i,''),date:j?new Date(j-j.getTimezoneOffset()*6e4).toISOString().slice(0,10):null,vitesses:Q.map(t=>+(t[0]/1000).toFixed(2)),poids:S?.[5]>0&&S[5]<65535?S[5]/10:null,note:'',doute:S?.[3]!=null&&S[3]<65535&&S[3]!=Q.length}}catch(x){throw x instanceof RangeError?e:x}}
async function zip(b){const d=new DataView(b),t=new TextDecoder,F={};let i=b.byteLength-22;while(i>=0&&d.getUint32(i,true)!=0x06054b50)i--;if(i<0)throw E('Fichier Excel abîmé.');let n=d.getUint16(i+10,true),p=d.getUint32(i+16,true),tot=0;
while(n--){if(d.getUint32(p,true)!=0x02014b50)throw E('Fichier Excel abîmé.');const m=d.getUint16(p+10,true),c=d.getUint32(p+20,true),a=d.getUint16(p+28,true),x=d.getUint16(p+30,true),k=d.getUint16(p+32,true),o=d.getUint32(p+42,true),nom=t.decode(new Uint8Array(b,p+46,a));p+=46+a+x+k;
F[nom]=async()=>{const s=o+30+d.getUint16(o+26,true)+d.getUint16(o+28,true),z=new Uint8Array(b,s,c);if(!m)return t.decode(z);const l=new Blob([z]).stream().pipeThrough(new DecompressionStream('deflate-raw')).getReader(),B=[];for(;;){const{done,value}=await l.read();if(done)break;tot+=value.length;if(tot>MAXD)throw E('Fichier trop gros.');B.push(value)}return new Blob(B).text()}}return F}
async function excel(b,nom){const F=await zip(b),x=async n=>F[n]?new DOMParser().parseFromString(await F[n](),'application/xml'):null,tx=e=>[...e.getElementsByTagNameNS('*','t')].map(t=>t.textContent).join(''),s=await x('xl/sharedStrings.xml'),C=s?[...s.getElementsByTagNameNS('*','si')].map(tx):[],o=[];
const N=Object.keys(F).filter(n=>/^xl\/worksheets\/sheet\d+\.xml$/.test(n)).sort((a,b)=>a.match(/\d+/)-b.match(/\d+/));for(const n of N){const L=[];for(const r of(await x(n)).getElementsByTagNameNS('*','row')){const l=[];for(const c of r.getElementsByTagNameNS('*','c')){const k=[...(c.getAttribute('r')??'A').replace(/\d/g,'')].reduce((a,x)=>a*26+x.charCodeAt()-64,0)-1,v=c.getElementsByTagNameNS('*','v')[0]?.textContent;l[k]=c.getAttribute('t')=='s'?C[+v]:c.getAttribute('t')=='inlineStr'?tx(c):v}L.push(l)}
if(L.some(l=>net(l[0])=='#'))o.push(tableau(L,''))}if(!o.length)throw E('Ce fichier ne ressemble pas à une séance de Garmin Xero.');return o}
async function lit(f){if(f.size>MAXO)throw E('Fichier trop gros.');const b=await f.arrayBuffer(),o=new Uint8Array(b);let R;
if(o.length>12&&String.fromCharCode(...o.slice(8,12))=='.FIT')R=[fit(b,f.name)];else if(o[0]==80&&o[1]==75)R=await excel(b,f.name);else{const L=decoupe(new TextDecoder().decode(b));if(!L)throw E('Ce fichier ne ressemble pas à une séance de Garmin Xero.');R=[tableau(L,f.name)]}
R=R.filter(r=>r.vitesses.length);if(!R.length)throw E('Aucun tir dans ce fichier.');return R}
return{lit,nombre,date}})();
