/* node calcul.js DOSSIER part nombre : calcule les équipes, les vérifie, compte l'usage de chaque perso. */
const fs=require('fs'),path=require('path');const M=[path.join(__dirname,'..','moteur.js'),path.join(__dirname,'moteur.js')].find(f=>fs.existsSync(f)),{moteur,regle,avec}=require(M);
const[,,O,k,n]=process.argv,D=JSON.parse(fs.readFileSync(O+'/data.json')),U=JSON.parse(fs.readFileSync(O+'/persos.json')),ids=Object.keys(D.box);for(const i of ids)if(D.box[i].k)U[i]=avec(U[i],D.box[i].k);
const E=moteur(U,ids);
const G=new Map();for(const e of D.E)for(const l of e.L)for(const t of l.T){const r=regle(D,l,t),c=JSON.stringify([r.bo,r.c,r.k,r.t,l.R.b??-1,r.q,l.R.s??-1,r.t5]);
 if(!G.has(c))G.set(c,{r,n:0,kp:0,u:[]});const g=G.get(c);g.n++;g.u.push([e.id,l.i,l.nom,D.E.indexOf(e),e.L.indexOf(l),l.T.indexOf(t)]);if(e.g==='Red Zone'||e.g==='Bataille suprême'||(e.g==='Défis'&&+e.id>=1700))g.kp=1}
const L=[...G.values()].filter((_,i)=>i%n===+k),use={},pe={},dump=[];let nT=0,imp=0,kp=0;
for(const g of L){const x=E.best(g.r);g.x=x;if(g.kp)kp++;for(const u of g.u)dump.push([...u,x&&x.tm]);if(!x){imp+=g.n;continue}nT+=g.n;
 const r=g.r,T=x.tm.map(i=>U[i]),f=m=>{throw Error(m+' '+JSON.stringify(r).slice(0,300)+x.tm)};
 if(new Set(T.map(u=>u.e)).size!==6)f('doublon');for(const[c,m]of r.c)if(T.filter(u=>c.some(z=>u.k.includes(z))).length<m)f('catégorie');
 if(r.k&&T.some(u=>u.c!==r.k)||r.t&&T.some(u=>u.t!==r.t))f('type');if(r.t5&&new Set(T.map(u=>u.t)).size<5)f('5 types');if(r.b&&x.tm.some(i=>r.b.includes(i)))f('interdit');if(r.s&&x.tm.some(i=>!r.s.includes(i)))f('réservé');for(const q of r.q||[])if(!q.some(i=>x.tm.includes(i)))f('obligatoire');
 for(const i of x.tm)use[i]=(use[i]||0)+g.n}
const PV=[...new Set(D.P.flatMap(p=>p.V.map(v=>v.i)).concat(D.N))].filter(i=>U[i]&&!D.box[i]);
for(const p of PV){const m=moteur(U,[...ids,p]);let c=0;for(const g of L)if(g.kp){const x=m.best(g.r);if(x&&x.tm.includes(p))c++}if(c)pe[p]=c}
fs.writeFileSync(`${O}/_equipes${k}.json`,JSON.stringify(dump));process.stdout.write(JSON.stringify({use,pe,n:nT,imp,kp}));
