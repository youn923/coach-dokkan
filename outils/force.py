"""Force d'un LR calculée depuis sa fiche DOKKAN.FYI (.md). Modèle simple : attaque x défense x bonus, conditions pondérées."""
import re,math
CH={'great':.7,'high':.5,'medium':.3,'low':.15}
VERSION=4   # à augmenter quand le calcul des notes change
# poids du modèle, réglés sur la moitié des persos classés par un guide de joueurs et contrôlés sur l'autre moitié
PA=dict(duo=.76,theme=.85,ennemi=.45,divers=.45,pos=.6,equipe=4.5,tour=1.8,sphere=3,coups=2,cumulA=.35,cumul=1.4,esq=.65,exA=.38,crit=.4,add=.75,garde=.65,soin=.6,dd=.7,red=.77,perm=2.5,gorille=.7,
  baisse=1,coupe=.4,aideC=.3,aideD=.25,brise=.6,tous=.2,actif=.12)   # 2e ligne : aide à l'équipe, en logarithme
def w(h):
    h=h.lower()
    if 'basic effect' in h or 'start of each turn' in h: return 1
    m=re.search(r'for (\d+) turn',h)
    if m and 'entry turn' in h: return min(1,.2+.12*int(m[1]))
    if 'entrance animation' in h: return .8
    if re.search(r'attacking with \d+ or more ki',h): return .9 if int(re.search(r'with (\d+)',h)[1])<20 else .7
    if h.startswith('*when attacking*'): return 1
    if h.startswith('*per ') or re.match(r'\*for every \d+ ki',h): return .9
    if re.search(r'enemy|status',h) and 'receiv' not in h and 'ally' not in h: return PA['ennemi']
    if 'all allies' in h and ('are' in h or 'belong' in h): return PA['theme']
    if re.search(r'(another|1 or more|an?) .*all(y|ies).* attacking in the same turn',h): return PA['duo']
    if re.search(r'all(y|ies).* on the team',h): return PA['duo']
    if 'attacker in a turn' in h: return PA['pos']+(.1 if '2nd or 3rd' in h or '1st or 2nd' in h else 0)
    if 'ki sphere' in h: return .75
    if 'for every' in h: return .8
    if h.startswith('*after') and 'in battle' in h: return .65
    if 'hp is' in h: return .5 if 'less' in h else .7
    if 'starting from' in h: return .6
    if 'receiving' in h: return .8
    return PA['divers']
NIV=(('massively',1.),('greatly',.5),('',.3))
def hausses(sa):
    """Hausses d'ATT et de DÉF des attaques spéciales : (valeur, cumul) de la meilleure attaque. Chaque effet a sa propre durée ; sans durée, il reste tout le combat."""
    b={'atk':(0,0),'def':(0,0)}
    for l in sa:
        for c in re.split(r'[,;]|causes',l.lower()):
            if 'allies' in c or 'lowers' in c and 'raises' not in c: continue
            n=re.search(r'for (\d+) turn',c); cu=PA['perm'] if not n else min(int(n[1]),8)/3 if int(n[1])>1 else 0
            for adv,st in re.findall(r'(massively |greatly )?raises ((?:atk & def)|atk|def)',c):
                v=next(x for k,x in NIV if k==adv.strip())
                for k in st.split(' & '):
                    if v*(1+PA['cumul']*cu)>b[k][0]*(1+PA['cumul']*b[k][1]): b[k]=(v,cu)
    return b
def combien(x,lr=True):
    """Nombre de fois qu'un bonus « par … » s'applique en général."""
    x=x.lower()
    if re.search(r'\bper .*all(y|ies).*(on the team|$)',x) and 'same turn' not in x: return PA['equipe']
    if re.search(r'\bper .*all(y|ies).*same turn',x): return PA['tour']
    m=re.search(r'for every (\d+) ki\b',x)
    if m: return 18/int(m[1])
    if re.search(r'per (\w+ |\w+-\w+ )?(type )?ki sphere',x): return PA['sphere']
    if re.match(r'\*for every (attack|super attack)? ?(attack )?(received|evaded|performed)',x) and 'up to' not in x: return PA['coups']
    return 1
def kit(passive,sa,atk,dfn,pot=None):
    if pot: atk+=pot[0]; dfn+=pot[1]
    a1=a2=d1=d2=0; dr=0; add=crit=ev=0; guard=0; eff=0; sup=0; soin=0; aide=0; gor=0; h='*Basic effect(s)*'
    for l in passive.splitlines():
        l=l.strip()
        if re.match(r'^\*[^*].*\*$',l): h=l; continue
        if not l.startswith('- '): continue
        W=w(h); nb=combien(h) if h[:4].lower() in('*per','*for') else combien(l); on='attacking with' in h.lower() or h.lower().startswith('*when attacking') or 'super attack performed' in h.lower() or 'attack performed' in h.lower() or 'when attacking' in l.lower()
        neg='![down' in l; t=re.sub(r'!\[[^\]]*\]\([^)]*\)','',l)
        once='![once]' in l; 
        if once:   # une seule fois par combat : presque plein si l'effet dure au moins 4 tours
            m=re.search(r'for (\d+) turn',t); W*=.9 if m and int(m[1])>=4 else .6
        up=re.search(r'\(up to (\d+)%\)',t); val=lambda p:min(int(p)*nb,int(up[1])) if up and nb>1 else int(up[1])*.75 if up else int(p)*nb
        L=t.lower(); ab=1 if 'all allies' in L else .7 if 'class allies' in L else .45
        if neg and 'enem' in L:   # attaque de tous les ennemis baissée
            m=re.search(r'atk(?: & def)? (\d+)%',L); aide+=PA['baisse']*W*(min(int(m[1]),60)/100 if m else 0)
            if 'atk' in L or 'def' in L: continue
        if 'interrupts' in L: aide+=PA['coupe']*W
        if 'disables' in L and 'guard' in L: aide+=PA['brise']*W
        if 'effective against' in L: aide+=PA['tous']*W
        if 'giant ape' in L and 'turning' in L: gor=max(gor,W*next((CH[x] for x in CH if x+' chance' in L),1))
        if "allies'" in t or 'allies’' in t:
            m=re.search(r'def (\d+)%',L); aide+=PA['aideD']*W*ab*(min(int(m[1]),100)/100 if m else 0)+(PA['aideC']*W*ab if 'critical' in L or 'damage reduction' in L else 0)
            for p in re.findall(r'(\d+)%',t)[:1]: sup+=W*min(int(p),100)/100
            if 'All allies' not in t: continue
        for k,p in re.findall(r'\b(ATK & DEF|ATK|DEF)(?: & chance of [a-z ]+?)? (\d+)%',t):
            v=val(p); v=v/100*W*(-1 if neg else 1)
            if k!='DEF': a2,a1=(a2+v,a1) if on else (a2,a1+v)
            if k!='ATK': d2,d1=(d2+v,d1) if on else (d2,d1+v)
        for k,p in re.findall(r'\b(ATK & DEF|ATK|DEF) (\d{3,})(?![\d%])',t):   # bonus fixes
            v=int(p)*W*(-1 if neg else 1)
            if k!='DEF': a1+=v/atk
            if k!='ATK': d1+=v/dfn
        for p in re.findall(r'[Dd]amage reduction rate (\d+)%',t): dr+=val(p)/100*W*(.6 if on else 1)
        L=t.lower(); pc=re.search(r'(\d+)% chance',L); c=int(pc[1])/100 if pc else next((CH[x] for x in CH if x+' chance' in L),1)
        if 'additional super attack' in L or 'additional attack' in L:
            m=re.search(r'(\d+) additional',L); n=int(m[1]) if m else 1
            s=1 if 'additional super attack' in L else c if 'becoming a super' in L else .3
            add+=W*n*(c if 'chance of launching' in L else 1)*(.35+.65*s)
        if 'critical hit' in L:
            p=re.search(r'chance of performing a critical hit.*?(\d+)%',L); crit+=W*(min(1,val(p[1])/100) if p else c)
        if 'evad' in L and 'after' not in L:
            p=re.search(r'evading.*?(\d+)%',L); ev+=W*(min(1,val(p[1])/100) if p else c)
        if 'guards all' in L or 'guarding all' in L: guard=max(guard,W*c)
        if 'effective against all' in L: eff=max(eff,W)
        if 'nullif' in L: ev+=.1*W
        q=re.search(r'recovers (\d+)% hp',L); soin+=int(q[1])/100*W if q else 0
    crit=min(crit,1); ev=min(ev,.8); dr=min(dr,PA['red'])
    if pot:   # arbre : attaque supp. 1 % + 1 % de SP par attaque et par niveau, critique 2 %, esquive 1 %, tirés après l'aptitude passive
        add+=.0135*pot[2]*(1+add); crit+=(1-crit)*.02*pot[3]; ev+=(1-ev)*.01*pot[4]
    s=' '.join(sa); L=s.lower()
    mult=5.2 if 'mega-colossal' in L else 4.2 if sa else 1
    H_=hausses(sa); ar=H_['atk'][0]*(1+PA['cumulA']*H_['atk'][1]); dd=H_['def'][0]*(1+PA['cumul']*H_['def'][1])   # une hausse gardée s'additionne d'une attaque à l'autre
    A=atk*(1+max(a1,0))*(1+max(a2,0))*(mult+ar)*(1+PA['add']*add)*(1+PA['crit']*crit)*(1+.25*eff)
    D=dfn*(1+max(d1,0))*(1+.8*max(d2,0))*(1+PA['dd']*dd*(1+.5*add))/(1-dr)*(1+PA['garde']*guard)/(1-PA['esq']*ev)*(1+PA['soin']*min(soin,.5))
    return (A**PA['exA']*D**(1-PA['exA']))*(1+.12*min(sup,1.5))*math.exp(min(aide,1))*(1+PA['gorille']*gor)
def sect(s,h,nx): 
    return s.split(h)[1].split(nx)[0] if h in s else ''
def fiche(s,pot=None):
    """(force de base, force après éveil Z ou None)"""
    st={k:[int(x) for x in v.replace(',','').split('|') if x.strip().isdigit()] for k,v in re.findall(r'\| (HP|ATK|DEF) \|(.*)\|',s)}
    if 'ATK' not in st or 'DEF' not in st: return None
    base=re.split(r'\n## (?:Super )?Extreme Z-Awakening',s)[0]
    f=kit(sect(base,'## Passive Skill','\n## '),re.findall(r'^- \*\*.*?\):(.*(?:\n  .*)*)',sect(base,'## Super Attacks','\n## '),re.M),st['ATK'][1],st['DEF'][1],pot)
    z=None; parts=re.split(r'\n## (?:Super )?Extreme Z-Awakening\n',s)
    if len(parts)>1:
        q=parts[-1].split('\n## ')[0]
        if '### Passive Skill' in q: z=kit(sect(q,'### Passive Skill','\n### '),re.findall(r'^- \*\*.*?\):(.*(?:\n  .*)*)',sect(q,'### Super Attacks','\n### '),re.M),st['ATK'][-1],st['DEF'][-1],pot)
    return f,z
def formes(s):
    return [x for x,_ in formes_poids(s)]
def formes_poids(s):
    """[(id de la forme, part du combat passée dans cette forme)]"""
    if '## Transformation Path' not in s: return []
    o=[]
    for l in s.split('## Transformation Path')[1].split('\n## ')[0].splitlines():
        m=re.search(r'characters/(4\d+)\)(.*)',l)
        if not m: continue
        t=m[2]; n=[int(x) for x in re.findall(r'starting from the (\d)',t)]
        if re.search(r'activated upon entering attacking turn',t): w=.95
        elif n: w={1:.9,2:.75,3:.6,4:.5,5:.4,6:.3}.get(min(n),.2)
        else: w=.35
        if re.search(r'for 1 turn\n',s.split('## Active Skill')[1][:400] if '## Active Skill' in s else '') and 'Active Skill' in t: w*=.4
        o.append((m[1],w))
    return o
def complet(s,lire,pot=None):
    """Force (base, après éveil Z ou None) transformations comprises. lire(id) donne la fiche d'une forme."""
    r=fiche(s,pot)
    if not r: return None
    k=math.exp(PA['actif']) if '## Active Skill' in s else 1; b0,z0=r[0]*k,r[1] and r[1]*k; b,z=b0,z0
    for x,w in formes_poids(s):
        q=fiche(lire(x) or '',pot)
        if not q: continue
        b=max(b,(1-w)*b0+w*q[0])
        if z0: z=max(z,(1-w)*z0+w*(q[1] or q[0]))
    return b,z

# ---------- arbre de potentiel
OFF={'AGI':0,'END':0,'TEC':1,'PUI':1,'INT':2}   # 5 niveaux offerts : 0 attaque supplémentaire, 1 critique, 2 esquive
N1,N2=(0,6,10,13,15),(0,2,4,5,6)   # niveaux choisis dans la 1re et la 2e aptitude pour 0 à 4 doublons : total connu (15 et 6), répartition par branche estimée
def traits(s):
    """Ce que les aptitudes du perso disent de l'arbre : [DÉF en SP, critique passif, esquive passive, bonus par attaque, étourdit, bonus quand il esquive, plutôt tank]."""
    q=re.split(r'\n## (?:Super )?Extreme Z-Awakening\n',s); z=q[-1].split('\n## ')[0] if len(q)>1 else ''
    P=sect(z,'### Passive Skill','\n### ') or sect(q[0],'## Passive Skill','\n## '); S=sect(z,'### Super Attacks','\n### ') or sect(q[0],'## Super Attacks','\n## ')
    sp=(re.findall(r'^- \*\*.*?\):(.*)',S,re.M) or [''])[0].lower(); cr=ev=a=d=0; par=esq=False; h=''
    for l in P.splitlines():
        l=l.strip()
        if re.match(r'^\*[^*].*\*$',l): h=l.lower(); esq|='evad' in h; par|='attack performed' in h; continue
        L=l.lower(); W=w(h or '*basic effect(s)*'); p=re.search(r'(\d+)% chance|chance of (?:performing a critical hit|evading)[^.]*? (\d+)%',L); c=int(p[1] or p[2])/100 if p else next((CH[x] for x in CH if x+' chance' in L),1)
        if 'critical hit' in L and 'chance of receiving' not in L: cr+=W*c
        if 'evad' in L: ev+=W*c
        if 'attack performed' in L or 'attacks performed' in L or 'super attack launched' in L: par=True
        if '![down' in l: continue
        for k,v in re.findall(r'\b(ATK & DEF|ATK|DEF) (\d+)%',l):
            if k!='DEF': a+=int(v)*W
            if k!='ATK': d+=int(v)*W
        for v in re.findall(r'[Dd]amage reduction rate (\d+)%',l): d+=3*int(v)*W
        if 'guards all' in L or 'guarding all' in L: d+=80*W
    return [int(bool(re.search(r'raises (atk & )?def',sp))),round(min(cr,1),2),round(min(ev,1),2),int(par),int('stun' in (P+S).lower()),int(esq),int(d>a*1.15)]
def ordre(tr,votes):
    """Ordre conseillé [1re,2e,3e] parmi 0 attaque supplémentaire, 1 critique, 2 esquive : votes des joueurs, complétés par les aptitudes quand il y en a peu."""
    de,cr,ev,par,et,esq,ta=tr
    R=[2+1.5*de+par+.3*et+(cr>=.5),2-.8*de-1.6*cr+.3*(not ta),1.6-1.3*ev+esq+.5*ta]; R=[max(.1,x) for x in R]; t=sum(R)
    V=[votes[0],votes[1]*(.6 if cr>=.8 else 1),votes[2]*(.6 if ev>=.8 else 1)]   # inutile de choisir ce qu'il a déjà presque toujours
    S=[V[k]+4*R[k]/t for k in range(3)]; return sorted(range(3),key=lambda k:-S[k])
def doublons(s,lire,ty,o,H):
    """Points de force gagnés avec 1, 2, 3 et 4 doublons par rapport à 0 (29 points par unité de logarithme : pente mesurée sur les LR)."""
    import math
    def F(k):
        n=[0,0,0]; n[OFF[ty]]+=5; n[o[0]]+=N1[k]; n[o[1]]+=N2[k]; r=complet(s,lire,(H[k+1][2],H[k+1][3],*n)); return r and (r[1] or r[0])
    a=F(0); return [round(29*math.log(F(k)/a)) for k in(1,2,3,4)] if a and a>0 else [0]*4
def theme(s):
    """Alliés dont dépend la force du perso (bonus « par allié dans l'équipe »), en anglais : ([une de ces catégories], [toutes ces catégories à la fois])."""
    q=re.split(r'\n## (?:Super )?Extreme Z-Awakening\n',s); z=q[-1].split('\n## ')[0] if len(q)>1 else ''
    P=sect(z,'### Passive Skill','\n### ') or sect(q[0],'## Passive Skill','\n## '); o=[]; b=[]
    for l in P.splitlines():
        if re.search(r'\b[Pp]er .*all(y|ies).* on the team',l): o+=re.findall(r'"([^"]+)"',l)
        if re.search(r'all allies belong to both',l): b=re.findall(r'"([^"]+)"',l)
    o=list(dict.fromkeys(o)); return o,b if set(b)&set(o) else []
def deux(s,lire,pot=None):
    """(force avec ses alliés, force sans) ; la 2e vaut None si le perso ne dépend pas de ses alliés."""
    if not theme(s)[0]: return complet(s,lire,pot),None
    g={k:PA[k] for k in('equipe','theme')}
    try:
        PA.update(equipe=5.5,theme=1); a=complet(s,lire,pot); PA.update(equipe=0,theme=0); return a,complet(s,lire,pot)
    finally: PA.update(g)
