// Lecture d'une charge de Gordon's Reloading Tool (.grtload, XML), sur l'appareil : le fichier n'est jamais envoye.
// GRT.lit(texte,options) rend {c: cartouche a relire, nom: calibre lu, al: alertes} ; une erreur a un texte a montrer tel quel.
// Repris : calibre, balle, etui, longueur, poudre (nom), charge. Jamais les reglages de poudre ou de pression de GRT.
const GRT=(()=>{
const GN=.06479891,cle=t=>String(t??'').normalize('NFD').toLowerCase().replace(/[^a-z0-9]/g,''),r1=(x,n=1)=>+x.toFixed(n);
const US=/^(hodgdon|imr|winchester|accurate|ramshot|western)/;
function lit(texte,O){
const d=new DOMParser().parseFromString(texte,'application/xml'),R=d.documentElement;
if(d.querySelector('parsererror')||R?.nodeName!='GordonsReloadingTool'||!d.querySelector('caliber>input'))throw Error('Ce fichier n’est pas une charge GRT lisible (.grtload).');
const t=(s,n)=>{const e=[...(d.querySelector(s)?.children??[])].find(x=>x.getAttribute('name')==n),v=e?.getAttribute('value')??'';try{return decodeURIComponent(v).trim()}catch{return v.trim()}},x=(s,n)=>{const v=Number(t(s,n).replace(',','.'));return v>0?v:null};
const al=[],nom=t('caliber','CaliberName')||t('caliberfile','cipname');
// Calibre : meme nom, sinon memes cotes C.I.P. (plusieurs a la fois, pour ne pas confondre deux etuis voisins)
const noms=new Set([nom,nom.replace(/\(.*/,''),t('caliberfile','cipname'),...t('caliberfile','altname').split(',')].map(cle).filter(k=>k.length>2)),E=Object.entries(O.calibres);
const cotes=c=>{let n=0;for(const[k,tol]of[['L3',.3],['L1',.3],['L2',.3],['P1',.1],['H2',.1],['G1',.1]]){const a=x('caliberfile',k),b=c.cotes?.[k]??(k=='L3'?c.L3:null);if(!a||!b)continue;if(Math.abs(a-b)>tol)return 0;n++}return n};
let L=E.filter(([,c])=>noms.has(cle(c.nom))||noms.has(cle(c.cip?.nom)));if(L.length!=1)L=(L.length?L:E).filter(([,c])=>cotes(c)>=5);
if(L.length!=1)throw Error(`Calibre « ${nom||'?'} » absent du simulateur, ou non reconnu.`);
const[calibre,C]=L[0],diam=x('projectile','Dbul');if(diam&&Math.abs(diam-C.d)>.12)al.push('Le diamètre de la balle ne correspond pas au calibre : vérifie le fichier.');
const mp=x('projectile','mp'),gr=mp&&r1(mp/GN),pn=t('projectile','ProjectileName');let balle=`${t('projectile','mname')} ${t('projectile','pname')}`.trim()||pn.split(',').slice(0,2).map(s=>s.trim()).join(' '),g1=x('projectile','g1bc'),g7=x('projectile','g7bc');
// Dans GRT on peut changer la masse sans changer de balle : le nom et les coefficients ne valent alors plus rien
const ann=Number(pn.match(/([\d.]+)\s*(?:grain|gr\b)/i)?.[1]);if(gr&&ann&&Math.abs(gr/ann-1)>.01){al.push(`Dans GRT, la balle s’appelle « ${balle} » (${ann} gr) mais pèse ${gr} gr. La masse est gardée ; le nom et les coefficients sont laissés vides. Vérifie aussi la longueur et le culot.`);balle='';g1=g7=null}
const ty=t('projectile','gTailType'),h=x('projectile','gtailh'),D=[x('projectile','gTailDiaA'),x('projectile','gTailDiaB')].filter(Boolean),culot={0:'plat',1:'creux',2:'fuyant'}[ty]??'';
const fa=t('propellant','mname'),po=t('propellant','pname'),liste=(C.poing?O.poudres_poing:O.poudres)??[],m=cle(fa),p=cle(po),us=US.test(m),Q=new Set(us?[m+p,p,{imr:'imr',win:'w',acc:'a',hod:'h'}[m.slice(0,3)]+p.replace(/^no/,''),p.replace('superformance','suprform')]:[m+p]);
const poudre=liste.find(o=>/\((Hodgdon)\)$/.test(o)?us&&Q.has(cle(o.replace(/ \(Hodgdon\)$/,''))):Q.has(cle(o)))??'';if(!poudre)al.push(`Poudre « ${`${fa} ${po}`.trim()||'?'} » absente de la liste : le simulateur ne sait pas la calculer. Ne la remplace pas par une autre.`);
const mc=x('propellant','mc'),v=x('caliber','casevol'),xe=x('gun','xe'),tw=x('gun','twistlen');
al.push('Une charge enregistrée dans GRT est souvent un simple essai de calcul : contrôle-la dans la table du fabricant de ta poudre.');
return{nom,al,c:{calibre,balle_nom:balle.slice(0,80),balle_gr:gr,balle_mm:x('projectile','glen')&&r1(x('projectile','glen'),2),balle_g1:g1,balle_g7:g7,culot,cul_mm:culot=='fuyant'&&h?r1(h,2):null,cul_petit_mm:culot=='fuyant'&&D.length?r1(Math.min(...D),2):null,
etui_gr:v&&r1(v/GN),etui_mm:x('caliber','caselen')&&r1(x('caliber','caselen'),2),col_mm:x('caliber','oal')&&r1(x('caliber','oal'),2),poudre,charge_g:poudre&&mc?r1(mc,4):null,notes:[xe&&`canon ${r1(xe)} mm`,tw&&`pas ${r1(tw)} mm`].filter(Boolean).join(', ')&&'Dans GRT : '+[xe&&`canon ${r1(xe)} mm`,tw&&`pas ${r1(tw)} mm`].filter(Boolean).join(', ')}}}
return{lit}})();
