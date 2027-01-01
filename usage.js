/* Calcule en arrière-plan dans combien d'équipes sert chaque perso de la box, après un ajout ou un doublon noté dans l'appli. */
importScripts('moteur.js');
onmessage=({data:{D,U,ids,c}})=>{const M=COACH.moteur(U,ids),G=new Map,u={};
 for(const e of D.E)for(const l of e.L)for(const t of l.T){const r=COACH.regle(D,l,t),k=JSON.stringify([r.bo,r.c,r.k,r.t,l.R.b??-1,r.q,l.R.s??-1,r.t5]),g=G.get(k);if(g)g.n++;else G.set(k,{r,n:1})}
 for(const{r,n}of G.values()){const x=M.best(r);if(x)for(const i of x.tm)u[i]=(u[i]||0)+n}
 postMessage({u,c})};
