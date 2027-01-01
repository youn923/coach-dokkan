/* Moteur d'équipe de Coach Dokkan, utilisé par la page et par la mise à jour (node). */
(function(g){
const TY=['AGI','TEC','INT','PUI','END'],ADV={AGI:'PUI',PUI:'END',END:'INT',INT:'TEC',TEC:'AGI'};
/* U : tous les persos {id:{t,c,k,l,L,f,z,p,e}}, ids : persos de la box. */
function moteur(U,ids){
 ids=ids.filter(i=>U[i]);const n=ids.length,P=ids.map(i=>U[i]),K=P.map(x=>new Set(x.k)),Lk=P.map(x=>new Set(x.l));
 const force=x=>Math.max(x.f,x.z||0),bas=x=>x.fs?Math.max(x.fs[0],x.fs[1]||0):force(x),lead=Array(n),pos=new Map(ids.map((i,j)=>[i,j]));
 /* renfort du leader a sur chaque perso, calculé à la demande */
 /* persos qui dépendent de leurs alliés (fs : force sans eux) : part de leur force gardée sans aucun allié, et alliés qui comptent */
 const rb=P.map(x=>x.fs?(.6+2*bas(x)/100)/(.6+2*force(x)/100):1);
 const ami=(j,u)=>P[j].tb?P[j].tb.every(c=>K[u].has(c)):P[j].th.some(c=>K[u].has(c));
 const part=(j,tm,plus)=>{if(rb[j]===1)return 1;let c=plus;for(const u of tm)if(u!==j&&ami(j,u))c++;return rb[j]+(1-rb[j])*Math.min(1,c/5)};
 const LD=a=>lead[a]||(lead[a]=Float32Array.from({length:n},(_,b)=>{let m=0;for(const[cs,ty,cl,al,p,ec,ep]of P[a].L){
  const ok=cs.length?cs.some(c=>K[b].has(c)):al||(ty&&ty===P[b].t&&(!cl||cl===P[b].c));if(ok)m=Math.max(m,p+(ec.some(c=>K[b].has(c))?ep:0))}return m}));
 const lien=new Map(),LK=(a,b)=>{const k=a<b?a*n+b:b*n+a;let v=lien.get(k);if(v===undefined){v=0;for(const x of Lk[a])if(Lk[b].has(x))v++;lien.set(k,v)}return v};
 const filtre=r=>{const ban=r.b&&new Set(r.b),seuls=r.s&&new Set(r.s),o=[];for(let j=0;j<n;j++)if((!r.k||P[j].c===r.k)&&(!r.t||P[j].t===r.t)&&(!r.te||!r.te.length||r.te.some(x=>P[j].c===x[0]&&P[j].t===x[1]))&&!(ban&&ban.has(ids[j]))&&(!seuls||seuls.has(ids[j])))o.push(j);return o};
 /* r : règle {bo:types du boss,c:[[catégories],minimum],k:classe,t:type,b:interdits,q:[[ids possibles]],s:autorisés,t5} */
 function best(r){return cherche(r,150)||cherche(r,50)||cherche(r,-1)}
 function cherche(r,mini){
  const I=filtre(r),cons=(r.c||[]).map(([c,m])=>[I.reduce((s,j)=>{if(c.some(x=>K[j].has(x)))s.add(j);return s},new Set),m]),bo=r.bo||[];
  const req=[];for(const q of r.q||[]){const c=q.map(i=>pos.get(i)).filter(j=>j!==undefined&&I.includes(j));if(!c.length)return null;req.push(c.sort((a,b)=>force(P[b])-force(P[a]))[0])}
  const stg=new Float64Array(n);for(const j of I){const x=P[j];let m=0;for(const b of bo)m+=ADV[x.t]===b?.08:ADV[b]===x.t?-.08:0;stg[j]=(.6+2*force(x)/100)*(1+(bo.length?m/bo.length:0))}
  const libre=(tm,u)=>{for(const[s,m]of cons){if(s.has(u))continue;let h=0;for(const x of tm)if(!s.has(x))h++;if(h>=6-m)return false}return true};
  const chefs=I.filter(l=>LD(l)[l]>=mini&&libre([],l)).sort((a,b)=>stg[b]*(1+LD(b)[b]/50)-stg[a]*(1+LD(a)[a]/50));let res=null;
  for(const l of chefs){const D=LD(l),v=j=>stg[j]*(1+D[j]/50),T=I.map(j=>[v(j),j]).sort((a,b)=>b[0]-a[0]);
   let born=v(l);for(let i=0;i<Math.min(6,T.length);i++)born+=T[i][0];if(res&&born*1.21<=res.sc)continue;
   const tm0=[l,...req.filter(u=>u!==l)],nm0=new Set(tm0.map(u=>P[u].e));if(tm0.length>6||nm0.size<tm0.length)continue;
   let bad=false;for(let i=1;i<tm0.length;i++)if(!libre(tm0.slice(0,i),tm0[i]))bad=true;if(bad)continue;
   /* 1er essai : on espère que les places restantes iront à leurs alliés ; 2e essai, si ce n'est pas arrivé : on ne compte que ceux déjà là */
   for(const espoir of[1,0]){const tm=tm0.slice(),nm=new Set(nm0);
   while(tm.length<6){let ms=null;if(r.t5){ms=new Set(TY);tm.forEach(u=>ms.delete(P[u].t));if(ms.size<6-tm.length)ms=null}
    let b=-1,bv=-1;for(const[x,u]of T){if(x*1.21<=bv)break;if(tm.includes(u)||nm.has(P[u].e)||(ms&&!ms.has(P[u].t))||!libre(tm,u))continue;let k=0;for(const y of tm)k=Math.max(k,LK(u,y));const s=x*(1+.03*k)*part(u,tm,espoir?5-tm.length:0);if(s>bv){bv=s;b=u}}
    if(b<0)break;tm.push(b);nm.add(P[b].e)}
   if(tm.length<6)continue;let sc=v(l)*part(l,tm,0);for(const u of tm){let k=0;for(const y of tm)if(y!==u)k=Math.max(k,LK(u,y));sc+=v(u)*(1+.03*k)*part(u,tm,0)}
   if(!res||sc>res.sc)res={sc,tm,D};if(tm.every(u=>part(u,tm,0)===1))break}}
  if(!res)return null;const t=res.tm;return{l:ids[t[0]],tm:t.map(u=>ids[u]),cov:t.filter(u=>res.D[u]>=150).length,r:rot(t),sc:res.sc}}
 function rot(t){let b=null;for(let i=0;i<6;i++)for(let j=i+1;j<6;j++){const r=t.filter(u=>u!==t[i]&&u!==t[j]);for(let a=0;a<4;a++)for(let c=a+1;c<4;c++){const s=LK(t[i],t[j])+LK(r[a],r[c]);if(!b||s>b[0])b=[s,[t[i],t[j]],[r[a],r[c]],r.filter((_,x)=>x!==a&&x!==c)]}}
  const o=u=>P[u].p==='1re position'?0:P[u].p?2:1,f=p=>p.slice().sort((x,y)=>o(x)-o(y)).map(u=>ids[u]);return{a:f(b[1]),b:f(b[2]),f:b[3].map(u=>ids[u])}}
 /* pourquoi aucune équipe n'est possible */
 const diag=r=>({m:(r.c||[]).map(([c,m])=>[P.filter((_,j)=>c.some(x=>K[j].has(x))).length,m,c]),ct:filtre(r).length});
 return{best,diag,ids}}
/* perso avec k doublons débloqués dans l'arbre de potentiel (b : points gagnés avec 1, 2, 3 et 4) */
const avec=(u,k)=>k&&u.b?{...u,f:u.f+u.b[k-1],z:u.z!=null?u.z+u.b[k-1]:u.z,...(u.fs?{fs:u.fs.map(x=>x==null?x:x+u.b[k-1])}:{})}:u;
/* règle complète d'un combat et d'une mission */
function regle(D,l,t){const R=l.R||{},c=(R.c||[]).map(x=>x);if(t&&t.cs)c.push([t.cs,t.n]);
 return{bo:l.b0||[],c,k:R.k||'',t:R.t||'',b:R.b!=null?D.B[R.b]:null,q:R.q||null,s:R.s!=null?D.B[R.s]:null,t5:!!(R.t5||(t&&t.t5))}}
g.COACH={moteur,regle,avec};if(typeof module!=='undefined')module.exports=g.COACH;
})(typeof window!=='undefined'?window:globalThis);
