#!/usr/bin/env python3
"""Mise à jour complète de Coach Dokkan.
Usage : python3 maj.py SORTIE [ancien data.json] [ajouts.json]
Lit box.json, cartes.json, potentiel.json, vignettes.json et anciens.json à côté de ce fichier, télécharge ce qui a changé, recalcule tout,
écrit SORTIE/ (sans index.html ni moteur.js). ajouts.json : persos ajoutés ou retirés dans l'appli, {"id":{"o":1 ou 0,"k":0 à 4 doublons débloqués}}.
Seules les planches d'images qui ont changé sont écrites : publier en gardant les autres.
S'arrête avec une erreur, sans rien écrire dans SORTIE, si une partie essentielle (persos, catégories, défis, règles) semble incomplète.
Pour le reste (portails, Z Battles, histoire, modes), une page illisible est remplacée par les infos de l'ancien data.json, et la partie est citée dans data.json (clé pb)."""
import sys,os,re,json,html,itertools,collections,tempfile,time,datetime
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from multiprocessing import Pool
from PIL import Image
ICI=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,ICI)
import subprocess,shutil
from force import deux,complet,formes,traits,ordre,doublons,theme,VERSION
FR='https://dbz-dokkanbattle.com'; FY='https://dokkan.fyi'
TMP=os.environ.get('COACH_TMP') or tempfile.mkdtemp(prefix='coach_')
def get(u):
    f=os.path.join(TMP,re.sub(r'[^A-Za-z0-9.]+','_',u.split('://')[1]))
    if os.path.exists(f): return open(f,'rb').read()
    for n in range(3):
        try:
            b=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'curl/8.5'}),timeout=40).read()
            open(f+'.p','wb').write(b); os.replace(f+'.p',f); return b
        except Exception as e:
            if n==2: print('échec',u,e); return b''
            time.sleep(2*(n+1))
def tx(u): return get(u).decode('utf-8','ignore')
def props(t):
    """Données structurées d'une page DOKKAN.FYI, ou None."""
    m=re.search(r'<script[^>]*>(\{"component".*?)</script>',t or '',re.S)
    try: return json.loads(m[1])['props']
    except Exception: return None
def many(us):
    us=list(us)
    with ThreadPoolExecutor(6) as p: return dict(zip(us,p.map(tx,us)))
def imgs(us):
    us=list(us)
    with ThreadPoolExecutor(6) as p: list(p.map(get,us))
def stop(c,m):
    if not c: sys.exit('ARRÊT, rien publié : '+m)
cl=lambda x:' '.join(html.unescape(re.sub(r'<[^>]+>',' ',x)).split())
norm=lambda s:re.sub(r'[^a-z0-9]','',s.lower())
T2={'AGL':'AGI','TEQ':'TEC','INT':'INT','STR':'PUI','PHY':'END'}; TY='AGI TEC INT PUI END'.split(); AUJ=datetime.date.today()
def charge(n,d):
    try: return json.load(open(f'{ICI}/{n}'))
    except Exception: return d
BX=json.load(open(ICI+'/box.json')); box=BX['persos']
OLD=json.load(open(sys.argv[2])) if len(sys.argv)>2 and os.path.exists(sys.argv[2]) else {}
RET=[]   # parties gardées de l'ancienne mise à jour
def garde(ok,nom,anciens):
    """Vrai si la partie est lisible ; sinon on garde l'ancienne, ou on s'arrête s'il n'y en a pas."""
    if ok: return True
    stop(anciens,nom+' illisible, et rien à garder'); print('ATTENTION, partie gardée de la dernière mise à jour :',nom)
    if nom not in RET: RET.append(nom)
    return False
def encore(a):
    """Entrée de l'ancien menu Départ, encore ouverte, remise sous sa forme de travail."""
    f=a.get('fin')
    if f and datetime.datetime.strptime(f,'%d/%m/%Y').date()<AUJ: return None
    q=dict(a,md=a.get('md',[]),cdf=a.get('cd',[]),cd=[],zf=a.get('z'),z=None,fin=f); b=a.get('ba'); L_=IMO.get(b[0],[]) if b else []; q['im']=L_[b[1]] if b and b[1]<len(L_) else None; q.pop('ba',None); return q
IMO=charge('modes.json',{})
vieux_dep=lambda g,pre='':[x for x in (encore(a) for a in OLD.get('A',[]) if a['g']==g and str(a['id']).startswith(pre)) if x]
AJ=json.load(open(sys.argv[3])) if len(sys.argv)>3 and os.path.exists(sys.argv[3]) else {}
for i,a in AJ.items():
    if not a.get('o'): box.pop(i,None)
    elif i not in box: box[i]=dict(r='SSR',v=1,a=None)
# ---------- catalogue de tous les persos UR et LR, relu petit à petit
t=tx(FR+'/tierlist-maker'); allr=[(m[1],m[3]) for m in re.finditer(r'card_(\d+)_thumb\.png"(.{0,500}?)cha_rare_sm_(\w+)\.png',t,re.S)]
TIER={i[:-1]+'1':r.upper() for i,r in allr}; stop(len(TIER)>=1000,f'seulement {len(TIER)} persos lus')
CT=charge('cartes.json',{}); TL=props(tx(FY+'/characters/timeline')); stop(TL,'frise des sorties illisible')
SOR={}
for m in TL['months']['data']:
    for d in m['days']:
        for e in d['entries']: SOR[str(e['character']['id'])]=max(SOR.get(str(e['character']['id']),''),d['date'])
de={x:i for i,c in CT.items() for x in c['ch']}
tous=set(TIER)|set(CT)|set(box)|{de.get(x,x) for x in SOR if x in de}
faire={i for i in tous if i not in CT}|{de.get(x,x) for x,d in SOR.items() if x in de and d<=AUJ.isoformat() and CT[de[x]]['maj']<=d}
vieux=sorted((i for i in CT if i not in faire),key=lambda i:CT[i]['maj']); faire|={i for i in vieux if CT[i]['r']=='LR' and CT[i]['maj']<AUJ.isoformat()}|{i for i in vieux[:80] if CT[i]['maj']<AUJ.isoformat()}
def lead_txt(s,z):
    q=re.split(r'\n## (?:Super )?Extreme Z-Awakening\n',s)
    if z and len(q)>1 and '### Leader Skill' in q[-1].split('\n## ')[0]: return q[-1].split('### Leader Skill')[1].split('\n#')[0].strip()
    return s.split('## Leader Skill')[1].split('\n## ')[0].strip() if '## Leader Skill' in s else ''
def med_fr(x):
    for a,b in (("Warrior's Mark",'Marque du guerrier'),("Legend's Mark",'Marque de légende'),('Super Saiyan God SS','Super Saiyan divin SS'),('Super Saiyan God','Super Saiyan divin'),('(Youth)','(enfant)'),('(Teen)','(jeune)'),('(Future)','(futur)'),('(Angel)','(ange)'),('(Final Form)','(forme finale)'),('(1st Form)','(1re forme)'),('Frieza','Freezer'),('Golden Freezer','Golden Freezer'),('Tien','Tenshinhan'),('Android #','C-'),('Androids #','C-'),('Krillin','Krilin'),('Master Roshi','Tortue Géniale'),('Hercule','Mr. Satan'),('Chiaotzu','Chaozu'),('Flying Nimbus','Kinto-Un'),('(Honey)','(abeille)'),('Supreme Kai','Kaïo Shin')): x=x.replace(a,b)
    return x
def etapes_med(f,sauf,n):
    """Numéros des médailles de chaque éveil Dokkan, lus sur la fiche française."""
    B=f.split('class="awakening-step-detail"')[1:]
    for sf in(sauf,()):
        S=[[x for x in dict.fromkeys(re.findall(r'awakening-item-drop-by-id/(\d+)"',b)) if int(x)>=100 and x not in sf] for b in B]; S=[x for x in S if x][:n]
        if len(S)==n: break
    return S
def lire(L,LF):
    """Lit les fiches de la liste L (page française seulement pour LF, sinon reprise du cache) et renvoie {id: perso}."""
    L=list(L); MD={u.split('/')[-1][:-3]:s for u,s in many(f'{FY}/characters/{i}.md' for i in L).items()}; MD={i:s for i,s in MD.items() if re.search(r'Rarity and Type: (LR|UR)',s)}
    FO=many({f'{FY}/characters/{x}.md' for s in MD.values() for x in formes(s)}); F=many(f'{FR}/card/{i}' for i in MD if i in LF); o={}
    zz={i:{x:html.unescape(y) for x,y in re.findall(r'href="/awakening-item-drop-by-id/(\d+)" title="([^"]*)"',F.get(f'{FR}/card/{i}','')) if 'arc-en-ciel' in y or '[SUPER]' in y} for i in MD}
    ME={u.split('/')[-1]:s for u,s in many({f'{FR}/awakening-item-drop-by-id/{m}' for r in zz.values() for m in r}).items()}
    for i,s in MD.items():
        r,r0=deux(s,lambda x:FO.get(f'{FY}/characters/{x}.md',''))
        if not r: continue
        sec=s.split('## Categories')[1].split('\n## ')[0] if '## Categories' in s else ''; K=re.findall(r'- \[(.*?)\]\(https://dokkan.fyi/categories/(\d+)\)',sec)
        m=re.search(r'Rarity and Type: (\w+) (?:(Super|Extreme) )?(\w+)',s); ps=s.split('## Passive Skill')[1].split('\n## ')[0] if '## Passive Skill' in s else ''
        aw=s.split('## Awakening Path')[1].split('\n## ')[0] if '## Awakening Path' in s else ''; c=list(dict.fromkeys(re.findall(r'characters/(\d+)\)',aw))) or [i]
        ev=[[med_fr(x.replace('\\','')) for x in re.findall(r'(?:^|, )(.*? x\d+)(?=, |$)',re.search(r'\(Awakening Medals: (.*)\)\s*$',l)[1])] for l in aw.splitlines() if 'Dokkan Awakening' in l and re.search(r'\(Awakening Medals: (.*)\)\s*$',l)]
        f=F.get(f'{FR}/card/{i}',''); T=re.search(r'<title>(.*?)</title>',f,re.S); a=b=''
        if T and ' - DBZ' in T[1]: a,_,b=html.unescape(T[1]).rsplit(' - DBZ',1)[0].rpartition(' - ')
        le=re.search(r'Aptitude leader(.*?)Aptitude passive',cl(f)); z=[]
        for k,n in zz[i].items():
            q=re.findall(r'\['+('SUPER' if 'SUPER' in n else 'Rainbow')+r'\] x(\d+)',s); z.append(dict(id=k,m=n,n=int(q[-1]) if q else None,ev=list(dict.fromkeys(re.findall(r'href="/zbattle/(\d+)"',ME.get(k,''))))))
        o[i]=dict(maj=AUJ.isoformat(),r=m[1],c=(m[2] or '').replace('Extreme','Extrême'),t=T2[m[3]],e=re.search(r'^# \[.*?\] (.*)$',s,re.M)[1],tit=re.search(r'^# \[(.*?)\]',s,re.M)[1],n=' '.join(a.split()),s=b,ch=c if i in c else c+[i],
          k=[k for _,k in K],kn={n:k for n,k in K},l=re.findall(r'^- \*\*(.*?)\*\*$',s.split('## Link Skills')[1].split('\n## ')[0],re.M) if '## Link Skills' in s else [],ld=lead_txt(s,True),l0=lead_txt(s,False),lf=le[1].strip().replace('Buff Lead 200% ','') if le else '',
          F=r,G=r0,th=theme(s),z=z,ev=ev,dm=etapes_med(f,zz[i],len(ev)),rel=re.search(r'Released: (\S+)',s)[1],p='1re position' if '*As the 1st attacker in a turn' in ps else '2e ou 3e position' if re.search(r'\*As the 2nd or 3rd',ps) else '')
        if i not in LF: o[i].update({k:CT[i][k] for k in('n','s','lf','z','dm') if k in CT[i]})
        elif not o[i]['n'] and i in CT: o[i].update({k:CT[i][k] for k in('n','s','lf')})
    return o
neuf=lire(faire,{i for i in faire if i not in CT or i in {de.get(x) for x,d in SOR.items() if d<=AUJ.isoformat()} and CT[i]['maj']<=max(d for x,d in SOR.items() if de.get(x)==i)}|set(vieux[:15])); CT.update(neuf); perdus=[i for i in TIER if i not in CT]; print(len(faire),'fiches relues,',len(neuf),'valides,',len(perdus),'manquantes')
stop(len(perdus)<=.03*len(TIER),'trop de fiches manquantes'); stop(all(i in CT for i in box),'fiche manquante pour un perso de la box : '+str([i for i in box if i not in CT][:5])); stop(len(neuf)>=.9*len(faire),'trop de fiches relues invalides')
de={x:i for i,c in CT.items() for x in c['ch']}
# ---------- arbre de potentiel : grille par doublon et votes des joueurs, relus petit à petit
PO=charge('potentiel.json',{'T':[],'P':{}}); PT,PP_=PO['T'],PO['P']; vu=sorted((i for i in CT if i in PP_ and PP_[i]['d']<AUJ.isoformat()),key=lambda i:(PP_[i]['d'],CT[i]['r']!='LR'))
def arbre(i):
    u=f'{FY}/characters/{i}'; p=props(tx(u)); f=os.path.join(TMP,re.sub(r'[^A-Za-z0-9.]+','_',u.split('://')[1]))
    if os.path.exists(f): os.remove(f)   # pages lourdes : on ne garde que les chiffres
    if not p or 'skillVotes' not in p: return i,None
    h=[[x['percentage'],x['hp'],x['atk'],x['def']] for x in (p['character'].get('hidden_potential') or {}).get('stages',[])]; v=p['skillVotes']; k=max((x['eza'] for x in v),default=0)
    return i,(h if len(h)==6 else None,[sum(x['eza']==k and x['skill_id']==n for x in v) for n in(1,2,3)])
pf=[i for i in CT if i not in PP_]+vu[:60]; mdp=lambda i:tx(f'{FY}/characters/{i}.md'); rate=0
with ThreadPoolExecutor(5) as ex: lu=dict(ex.map(arbre,pf))
commun=lambda:collections.Counter(x['h'] for x in PP_.values()).most_common(1)[0][0] if PP_ else 0
def calc_arbre(i,h,v):
    s=mdp(i)
    if 'Rarity and Type' not in s: return None
    tr=traits(s); o=ordre(tr,v); return dict(h=h,v=v,o=o,k=tr[6],g=doublons(s,mdp,CT[i]['t'],o,PT[h]),d=AUJ.isoformat())
for i,r in lu.items():
    if not r: rate+=1; continue
    if r[0] and r[0] not in PT: PT.append(r[0])
    x=calc_arbre(i,PT.index(r[0]) if r[0] else commun(),r[1])
    if x: PP_[i]=x
for i in neuf:   # aptitudes changées : le conseil et le gain sont recalculés
    if i in PP_ and i not in lu:
        x=calc_arbre(i,PP_[i]['h'],PP_[i]['v'])
        if x: PP_[i]=dict(x,d=PP_[i]['d'])
print(len(lu),'arbres relus,',rate,'illisibles,',sum(i not in PP_ for i in CT),'absents'); stop(sum(i in PP_ for i in CT)>=.95*len(CT),'arbres de potentiel illisibles')
ENC={n:k for c in CT.values() for n,k in c['kn'].items()}
c=tx(FR+'/categories'); catFR={m[1]:html.unescape(m[2]) for m in re.finditer(r'href="[^"]*/category/(\d+)" title="([^"]+)"',c)}
stop(len(catFR)>=90,'catégories illisibles'); F2I={norm(v):k for k,v in catFR.items()}
ZL=[(a,' '.join(html.unescape(b).split()),c=='active',x) for a,b,c,x in re.findall(r'<a href="/zbattle/(\d+)"\s*class="[^"]*"\s*data-zbattle-name="([^"]*)"\s*data-event-status="(\w+)"[^>]*>(.*?)</a>',tx(FR+'/zbattles'),re.S)]
ZB={a:(b,c) for a,b,c,_ in ZL}; ZOK=garde(len(ZB)>=150,'Z Battles',vieux_dep('Z Battles'))
if not ZOK: ZL=[]; ZB={a['id']:(a['nom'],True) for a in vieux_dep('Z Battles')}
# ---------- notes : rang parmi tous les LR du jeu au maximum, plus un peu pour l'aptitude leader
ref=sorted(max(c['F'][0],c['F'][1] or 0) for c in CT.values() if c['r']=='LR'); stop(len(ref)>=190,f'seulement {len(ref)} LR lus')
pct=lambda v:100*sum(x<=v for x in ref)/len(ref)
def chef(t):
    x=max([int(v) for v in re.findall(r'\+(\d+)%',t)],default=0); return 100 if x>=200 else 60 if x>=170 else 0
MA=charge('manuel.json',{})   # notes ajustées à la main : v note, s 1 (au moins) ou -1 (au plus), F force calculée ce jour-là
def manuel(i):
    """Ajustement encore valable : il tombe si la force calculée du perso a bougé de plus de 15 % (nouvel éveil)."""
    x=MA.get(i); F=CT[i]['F']; return x if x and abs(max(F[0],F[1] or 0)/x['F']-1)<=.15 else None
def notes(i,k='F'):
    """(note, note après éveil Z ou None). k='G' : sans ses alliés, pour les persos qui en dépendent."""
    c=CT[i]; F=c[k]; f=round(.85*pct(F[0])+.15*chef(c['l0'])); z=max(1,round(.85*pct(F[1])+.15*chef(c['ld']))) if F[1] else None; x=manuel(i) if k=='F' else None
    if x:
        g=(lambda v:max(v,x['v'])) if x['s']>0 else (lambda v:min(v,x['v']))
        if z is None: f=g(f)
        else: z=g(z); f=min(f,z) if x['s']<0 else f
    return f,z   # jamais 0 après éveil : 0 voudrait dire « pas d'éveil »
def parse(t):
    out=[]
    def pc(x):
        r={}
        for ns,p in re.findall(r'((?:HP|ATK|DEF)(?:(?:, | & | and )(?:HP|ATK|DEF))*) \+(\d+)%',x):
            for n in re.findall('HP|ATK|DEF',ns): r[n]=int(p)
        return round(sum(r.values())/3,1)
    for c in re.split(r';\s*(?:or )?',t):
        a,_,e=c.partition(', plus an additional'); ty=re.search(r'(Super |Extreme )?(AGL|TEQ|INT|STR|PHY) Type',a)
        g=lambda x:sorted({ENC[n] for n in re.findall(r'"(.*?)"',x) if n in ENC})
        out.append([g(a),T2[ty[2]] if ty else '',(ty[1] or '').strip().replace('Extreme','Extrême') if ty else '',int('ll Types' in a),pc(a),g(e),pc(e)])
    return out
# ---------- combats ouverts
ch=tx(FR+'/event/challenge'); Q=[]
for m in re.finditer(r'<a href="/quest/(\d+)"[^>]*?data-event-name="([^"]*)"\s*data-event-status="active">(.*?)</a>',ch,re.S):
    x=cl(m[3]); fin=re.search(r'Fin : ([\d/]+)',x); ds=re.search(r'(\d+)\s*$',x); im=re.search(r'<img src="(/img/[^"]+)"',m[3])
    Q.append(dict(id=m[1],nom=cl(m[2]),fin=fin and fin[1],ds=int(ds[1]) if ds else None,im=im and im[1]))
stop(len(Q)>=20,f'seulement {len(Q)} événements lus')
try: VX=json.load(open(ICI+'/anciens.json'))
except Exception: VX={}
if not VX or (datetime.date.today()-datetime.date.fromisoformat(VX['date'])).days>30: VX=dict(date=datetime.date.today().isoformat(),Q={},ST={},R=VX.get('R',{}),Z=VX.get('Z',{}),A={})
P=many(f"{FR}/quest/{q['id']}" for q in Q if q['id'] not in VX['Q'])
for q in Q:
    if q['id'] in VX['Q']: q.update(VX['Q'][q['id']]); continue
    s=P[f"{FR}/quest/{q['id']}"]; q['niveaux']=[]
    for b in s.split('class="quest-level-card')[1:]:
        n=re.search(r'quest-level-num">(.*?)<',b,re.S); nm=re.search(r'quest-level-name">(.*?)</span>',b,re.S); u=re.findall(rf'href="(/quest/{q["id"]}/\d+)"',b)
        q['niveaux'].append(dict(num=cl(n[1]) if n else '',nom=cl(nm[1]) if nm else '',url=u[-1] if u else None))
    q['cond']=list(dict.fromkeys(' '.join(m[0][:-6].split()) for m in re.finditer(r'Termine[^{<]*?\{cards',html.unescape(s))))
Q=[q for q in Q if q['niveaux']]
SP=many({FR+l['url'] for q in Q for l in q['niveaux'] if l['url'] and FR+l['url'] not in VX['ST']}); ST={k:tuple(v) for k,v in VX['ST'].items()}
for u,s in SP.items():
    B=[]
    for m in re.finditer(r'card_(\d+)_thumb\.png"(?:(?!_thumb\.png).){0,900}?cha_type_icon_(\d)(\d)\.png(.{0,3500}?)boss-stat-label">PV</span>(.{0,1800})',s,re.S):
        nb=re.findall(r'\b\d{1,3}(?:,\d{3})+\b',cl(m[5])[:200])
        B.append(dict(k=m[1],c={'1':'Super','2':'Extrême'}.get(m[2],''),t=TY[int(m[3])] if int(m[3])<5 else '',nom=cl(re.sub(r'^[^>]*>','',m[4])).split(' <')[0].replace('Calculer les dégâts reçus','')[:60].strip(),pv=nb[0] if nb else None))
    sp=[int(x.replace(',','')) for x in re.findall(r'Dégâts spé\s*:\s*(?:<[^>]*>\s*)*([\d,]+)',s)]; ST[u]=(B,max(sp) if sp else None)
stop(sum(bool(b) for b,_ in ST.values())>=.8*len(ST),'boss illisibles')
for q in Q:
    if int(q['id'])<1704:
        VX['Q'][q['id']]=dict(niveaux=[dict(l) for l in q['niveaux']],cond=q['cond'])
        for l in q['niveaux']:
            if l['url'] and ST.get(FR+l['url'],([],0))[0]: VX['ST'][FR+l['url']]=ST[FR+l['url']]
# ---------- règles d'entrée officielles (DOKKAN.FYI), un combat = un numéro commun aux deux sites
RG=VX.setdefault('R',{}); lid=lambda l:(l['url'] or '').split('/')[-1]
need=sorted({lid(l) for q in Q for l in q['niveaux'] if l['url']}-set(RG))
for u,s in many(f'{FY}/stages/{x}' for x in need).items():
    p=props(s)
    if p and 'restrictions' in p and str(p['stage']['id'])==u.split('/')[-1]: RG[u.split('/')[-1]]=[[html.unescape(x['description']),[str(c['id']) for c in x['categories']]] for x in p['restrictions']]
    try: os.remove(os.path.join(TMP,re.sub(r'[^A-Za-z0-9.]+','_',u.split('://')[1])))
    except OSError: pass
okr=sum(lid(l) in RG for q in Q for l in q['niveaux'] if l['url']); totr=sum(bool(l['url']) for q in Q for l in q['niveaux'])
stop(okr>=.9*totr,f'règles des combats lues : {okr} sur {totr}')
# ---------- portails ouverts
PS=props(tx(FY+'/summons')); PB=[x['id'] for x in PS['summons']['data']] if PS else []
PP=[p['summon'] for p in (props(x) for x in many(f'{FY}/summons/{i}' for i in PB).values()) if p]; lus={p['id'] for p in PP}; maint=datetime.datetime.now(datetime.timezone.utc)
VP=[p for p in OLD.get('P',[]) if p['id'] not in lus and (not PB or str(p['id']) in {str(x) for x in PB}) and datetime.datetime.fromisoformat(p['fin'].replace('Z','+00:00'))>maint]
if not garde(len(PP)==len(PB) and PB,'Portails',OLD.get('P') is not None): print(len(PP),'portails lus,',len(VP),'gardés')
else: VP=[]
def finale(x):
    """Forme finale d'une carte du portail."""
    return de.get(str(x))
inc=sorted({f['character_id'] for p in PP for f in p['featured_characters'] if f['character']['rarity']>=3 and not finale(f['character_id'])})
if inc:
    V0=many(f'{FY}/characters/{i}.md' for i in inc); FI=set()
    for t_ in V0.values():
        a=t_.split('## Awakening Path')[1].split('\n## ')[0] if '## Awakening Path' in t_ else ''; x=re.findall(r'characters/(\d+)\)',a); FI|=set(x[-1:])
    CT.update(lire(FI-set(CT),FI)); de={x:i for i,c in CT.items() for x in c['ch']}
# ---------- les autres modes du menu Départ : DS, médailles et persos à gagner
def carte_ev(m):
    x=cl(m[3]); fin=re.search(r'Fin : ([\d/]+)',x); ds=re.search(r'(\d+)\s*$',x); im=re.search(r'<img src="(/img/[^"]+)"',m[3]); return dict(id=m[1],nom=cl(m[2]),fin=fin and fin[1],ds=int(ds[1]) if ds else 0,im=im and im[1])
ACT=r'<a href="/quest/(\d+)"[^>]*?data-event-name="([^"]*)"\s*data-event-status="active">(.*?)</a>'
MO=[dict(carte_ev(m),g='Événements') for u in('story','growth','limited') for m in re.finditer(ACT,tx(f'{FR}/event/{u}'),re.S)]
if not garde(MO or not vieux_dep('Événements'),'Événements',True): MO=vieux_dep('Événements')
DBS=[dict(carte_ev(m),g='DB Stories') for m in re.finditer(r'<a href="/quest/(\d+)"[^>]*?data-db-story-name="([^"]*)"[^>]*>(.*?)</a>',tx(FR+'/db-stories'),re.S)]; 
if not garde(len(DBS)>=20,'DB Stories',vieux_dep('DB Stories')): DBS=vieux_dep('DB Stories')
HI=[]; chp=sorted(set(re.findall(r'/chapter-quests/(\d+)',tx(FR+'/quests'))),key=int)
for n in chp:
    for m in re.finditer(r'<a href="/quest/(\d+)">\s*<div class="event-case">(.*?)<span class="ds-count">\s*(\d*)',tx(f'{FR}/chapter-quests/{n}'),re.S): HI.append(dict(id=m[1],nom=f'Chapitre {n} : '+cl(m[2]),fin=None,ds=int(m[3] or 0),im=None,g='Histoire'))
if not garde(len(chp)>=7 and len(HI)>=40,'Mode histoire',vieux_dep('Histoire')): HI=vieux_dep('Histoire')
MO+=DBS+HI+[dict({k:q[k] for k in('id','nom','fin','ds','im')},g='Défis') for q in Q]; VA=VX.setdefault('A',{})
PA=many({f"{FR}/quest/{q['id']}" for q in MO if q['id'] not in VA and 'cdf' not in q})
for q in MO:
    if 'cdf' in q: continue
    if q['id'] not in VA:
        t_=html.unescape(PA[f"{FR}/quest/{q['id']}"]); t_=t_[t_.rfind('</nav>'):]; a,_,b=t_.partition('class="quest-missions"'); don=' '.join(a.split('class="quest-drops-grid"')[1:])+b
        # une carte citée dans le texte d'une mission n'est pas une récompense : seules celles avec leur vignette comptent
        VA[q['id']]=dict(md=sorted({x for x in re.findall(r'awakening-item-drop-by-id/(\d+)',t_) if int(x)>=100}),cd=sorted(set(re.findall(r'data-id="(\d+)"\s*>\s*<a href="/card/',don)))) if len(t_)>3000 else None
        q['tmp']=int(q['id'])>=1704 or not VA[q['id']]
    q.update(VA[q['id']] or dict(md=[],cd=[]))
for q in MO:
    if q.pop('tmp',0): VA.pop(q['id'],None)
if not garde(sum(bool(q['md'] or q['cd'] or q.get('cdf')) for q in MO)>=.3*len(MO),'Récompenses',OLD.get('A')):
    oa={a['id']:a for a in OLD['A']}
    for q in MO:
        if not (q['md'] or q['cd']) and q['id'] in oa: q.update(md=oa[q['id']].get('md',[]),cdf=oa[q['id']].get('cd',[]))
VZ=VX.setdefault('Z',{}); PZ=many(f'{FR}/zbattle/{a}' for a,b,c,_ in ZL if c and a not in VZ)
for u,t_ in PZ.items():
    E_=t_.split('class="zb-eff-row"')[1:]
    if E_: VZ[u.split('/')[-1]]=dict(cat=re.findall(r'class="zb-weakness-badge" href="/category/(\d+)"',t_),te=[x.split('. ') for x in dict.fromkeys(re.findall(r'<em>([SE]\. \w+)</em>',E_[-1].split('class="quest-level-card')[0]))],nv=len(re.findall('class="quest-level-card',t_)))
    try: os.remove(os.path.join(TMP,re.sub(r'[^A-Za-z0-9.]+','_',u.split('://')[1])))
    except OSError: pass
MZ=[dict(carte_ev([0,a,b,x]),g='Z Battles',md=[],cd=[],z=VZ.get(a)) for a,b,c,x in ZL if c]; 
if not ZOK or not garde(sum(bool(q['z']) for q in MZ)>=.9*len(MZ),'Z Battles',vieux_dep('Z Battles')): MZ=vieux_dep('Z Battles')
def jour(x): a,b,c=map(int,re.split('[-/]',x)); return datetime.date(c,b,a)
AU=[]
t_=tx(FR+'/dokkan-frontier-missions'); m=re.search(r'ds-count-container[^>]*>\s*Total : (\d+)',t_)
if garde(m or not vieux_dep('Autres modes','frontier'),'Dokkan Frontier',True): AU.append(dict(id='frontier',u='/origin/series',nom='Dokkan Frontier',fin=None,ds=int(m[1]) if m else 0,ms=1))
else: AU+=vieux_dep('Autres modes','frontier')
for n,a,x in re.findall(r'<a href="/event/rmbattles/new/(\d+)"[^>]*data-event-status="(\w+)"[^>]*>(.*?)</a>',tx(FR+'/event/rmbattles/new'),re.S):
    if a=='active': f_=re.search(r'Fin : ([\d/]+)',cl(x)); AU.append(dict(id='bf'+n,u='/event/rmbattles/new/'+n,nom='Battlefield : '+re.split(' Début',cl(x))[0],fin=f_ and f_[1],ds=0))
for k,u,nom,rx in(('tb','/tenkaichi-budokais','Tenkaichi Budokai',r'<a href="(/tenkaichi-budokai/\d+)"[^>]*>(.*?)</a>'),('bu','/burst-modes','Mode Burst',r'<a href="(/quest/\d+)" class="relative"[^>]*>(.*?)</a>')):
    L_=[(a,cl(b)) for a,b in re.findall(rx,tx(FR+u),re.S)]; L_=[(a,re.split(r' Début',b)[0],jour(re.search(r'Début\s*:?\s*([\d/-]+)',b)[1]),jour(re.search(r'Fin\s*:?\s*([\d/-]+)',b)[1])) for a,b in L_ if re.search(r'Début\s*:?\s*\d\d.*Fin\s*:?\s*\d\d',b)]
    if not garde(L_,nom,vieux_dep('Autres modes',k)): AU+=vieux_dep('Autres modes',k); continue
    o_=[x for x in L_ if x[3]>=AUJ]
    for a,b,d_,f_ in o_: AU.append(dict(id=k+a.split('/')[-1],u=a,nom=nom+' : '+b,fin=f_.strftime('%d/%m/%Y'),deb=d_.strftime('%d/%m/%Y') if d_>AUJ else None,ds=0))
    if not o_: AU.append(dict(id=k,u=u,nom=nom,fin=None,ds=0,ferme=max(x[3] for x in L_).strftime('%d/%m/%Y')))
for q in AU: q.update(g='Autres modes',md=q.get('md',[]),cd=[],im=None)
def conds(q,l):
    r=[]
    for c in q['cond']:
        y=re.sub(r'"?\s*'+re.escape(q['nom'])+r'\s*"?',' ',c); m=re.search(r'niveau (\d+)',y); nm=re.search(r'niveau "([^"]+)"',y)
        if not (m[1]==l['num'] if m else norm(nm[1])==norm(l['nom']) if nm else len(q['niveaux'])==1 or not re.search('niveau',y)): continue
        cs=[F2I[norm(x)] for x in re.findall(r'"([^"]+)"',y) if norm(x) in F2I]
        if cs:
            n=re.search(r'(\d) (?:persos|personnages)',y); r.append((tuple(sorted(cs)),min(int(n[1]) if n else 6,6),'AGI, TEC, INT, PUI et END' in y))
    return r
def regle(l):
    """Règle d'entrée : catégories obligatoires, classe, type, persos interdits, et le reste en clair."""
    o=dict(cons=[],cls=None,typ=None,ban=(),req=(),seuls=None,t5=False,info=[],x=[],ok=lid(l) in RG)
    for t,cs in RG.get(lid(l),[]):
        p=' '.join(re.sub(r'<[^>]+>',' ',t).split())
        ty=re.fullmatch(r'(?:Only )?(Super|Extreme) (?:(AGL|TEQ|INT|STR|PHY) )?Type (?:only|characters.* may attempt\.?)',p)
        al=re.search(r'at least (\d) ".*" Category characters on your team',p)
        rq=re.search(r'need to have \[(.*?)\] .* on your team',p); un=re.match(r'One character of each (Super|Extreme) Type required',p)
        if rq: o['req']+=(rq[1],)
        elif un: o['t5']=True; o['cls']=un[1]
        elif 'Only the following characters are allowed' in p or 'Only accessible for certain characters' in p: o['seuls']=tuple(sorted(set(re.findall(r'\[(.*?)\]',p)))); o['x'].append('Combat réservé à certains persos, surtout des persos d\'événement.')
        elif cs and re.match(r'Only ".*" Category characters may attempt',p): o['cons'].append((tuple(cs),6))
        elif cs and al: o['cons'].append((tuple(cs),int(al[1])))
        elif ty: o['cls']=ty[1]; o['typ']=T2[ty[2]] if ty[2] else o['typ']
        elif re.search(r'not allowed to take on this stage',p): o['ban']=tuple(sorted(set(o['ban'])|set(re.findall(r'\[(.*?)\]',p))))
        elif 'Continues' in p and 'not allowed' in p: o['info'].append('pas de continue')
        elif p=='Support Items are not allowed.': o['info'].append('objets de soutien interdits')
        elif p=='Support Memories are not allowed.': o['info'].append('mémoires de soutien interdites')
        elif re.match(r'Up to (\d) types? of Support Item',p): n=re.match(r'Up to (\d)',p)[1]; o['info'].append(f"{n} type{'s' if n!='1' else ''} d'objet de soutien au maximum")
        elif 'Support Item' in p: o['info'].append("certains objets de soutien sont interdits")
        else: o['x'].append(p)
    if not o['ok']:      # page officielle absente : on se sert du nom du combat
        m=re.search(r'pour "([^"]+)" uniquement',l['nom']); c=re.search(r'pour classe (Super|Extr)',l['nom'])
        if m and norm(m[1]) in F2I: o['cons'].append(((F2I[norm(m[1])],),6))
        if c: o['cls']={'Super':'Super','Extr':'Extreme'}[c[1]]
    o['cons']=tuple(sorted(o['cons'])); o['info']=list(dict.fromkeys(o['info'])); return o
def groupe(q):
    n=q['nom'].lower(); i=int(q['id'])
    return 'Red Zone' if 'red zone' in n else 'Bataille suprême' if 'bataille suprême grandiose' in n else 'Battle Road' if 'battle road' in n else 'Zone Z' if 'zone z' in n else 'Éveils' if i<600 or 1500<=i<1600 else 'Défis'
TI=collections.defaultdict(list)
for i,c in CT.items(): TI[c['tit']].append(i)
def main():
    FIN=sys.argv[1]; old=OLD; OUT=tempfile.mkdtemp(prefix='coach_sortie_')   # tout est écrit à part, puis déplacé quand les équipes sont vérifiées
    E=[]; B=[]; BK=[]
    def liste(ts):
        x=sorted({i for t_ in ts for i in TI.get(t_,[])})
        if x not in B: B.append(x)
        return B.index(x)
    for q in Q:
        LV=[]
        for l in q['niveaux']:
            bb,spe=ST.get(FR+l['url'],([],None)) if l['url'] else ([],None); g=regle(l)
            b=[x for j,x in enumerate(bb) if not j or (x['nom'],x['t'])!=(bb[j-1]['nom'],bb[j-1]['t'])][:5]; BK.extend(x['k'] for x in b)
            R={}
            if g['cons']: R['c']=[[list(c),n] for c,n in g['cons']]
            if g['cls']: R['k']=g['cls'].replace('Extreme','Extrême')
            if g['typ']: R['t']=g['typ']
            if g['ban']: R['b']=liste(g['ban'])
            if g['req']: R['q']=[sorted(TI.get(x,[])) for x in g['req']]; R['qn']=list(g['req'])
            if g['seuls'] is not None: R['s']=liste(g['seuls'])
            if g['t5']: R['t5']=1
            T=[dict(c='',n=0,t5=0)]+[dict(c=' ou '.join(catFR[x] for x in cs),cs=list(cs),n=n,t5=int(t5)) for cs,n,t5 in conds(q,l)]
            LV.append(dict(n=l['num'],nom=l['nom'],b=[dict(x) for x in b],b0=sorted(x['t'] for x in bb if x['t']),spe=spe,i=lid(l),R=R,inf=g['info'],x=g['x'],ok=int(g['ok']),nb=len(g['ban']),T=T))
        E.append(dict(id=q['id'],g=groupe(q),nom=q['nom'],fin=q['fin'],ds=q['ds'],L=LV))
    # ---------- images : une liste qui ne fait que s'allonger, pour ne republier que les planches modifiées
    VI=charge('vignettes.json',[]); vi={k:j for j,k in enumerate(VI)}; im=lambda x:x[:-1]+'0'
    def vig(k):
        if k not in vi: vi[k]=len(VI); VI.append(k)
    n0=len(VI)
    for i in box: vig(im(i))
    for b in box.values():
        if b.get('a'): vig(b['a'])
    for p in PP:
        for f in p['featured_characters']:
            if finale(f['character_id']): vig(im(finale(f['character_id'])))
    for i in sorted(CT): vig(im(i))
    for i in sorted(CT): vig(im(CT[i]['ch'][0]))
    TH=lambda i:f'{FR}/img/character/thumb/card_{i}_thumb/card_{i}_thumb.png'; import io
    def sheet(keys,W,S,name,ql,tol=.03):
        imgs(map(TH,keys)); sh=Image.new('RGBA',(W*S,-(-len(keys)//W)*S)); miss=[]
        for j,k in enumerate(keys):
            try: sh.paste(Image.open(io.BytesIO(get(TH(k)))).convert('RGBA').resize((S,S),Image.LANCZOS),((j%W)*S,(j//W)*S))
            except Exception: miss.append(k)
        stop(len(miss)<=tol*len(keys)+1,f'images manquantes pour {name} : {miss[:5]}'); sh.save(f'{OUT}/{name}.webp',quality=ql)
        sans.update(miss)
    sans=set(charge('sans_image.json',[]))
    for a in range(0,len(VI),100):
        if a+100>n0: sheet((VI[a:a+100]+[VI[a]]*100)[:100],10,112,f'v{a//100}',82,.1)
    bk=sorted(set(BK)); bi={k:j for j,k in enumerate(bk)}
    if bk!=charge('boss.json',None): sheet(bk,20,80,'boss',72)
    json.dump(bk,open(f'{OUT}/boss.json','w'))
    W,H,CO=400,100,5; evk=[q['im'] for q in Q]
    for e in E:
        for l in e['L']:
            for b in l['b']: b['k']=bi[b['k']]
    if evk!=charge('bannieres.json',None):
        evs=Image.new('RGBA',(W*CO,H*-(-len(E)//CO))); imgs(FR+k for k in evk if k)
        for j,k in enumerate(evk):
            try: x=Image.open(io.BytesIO(get(FR+k))).convert('RGBA'); x.thumbnail((W,H)); evs.paste(x,(j%CO*W+(W-x.width)//2,j//CO*H+(H-x.height)//2))
            except Exception: print('bannière absente',E[j]['id'])
        evs.save(f'{OUT}/events.webp',quality=72)
    json.dump(evk,open(f'{OUT}/bannieres.json','w'))
    # ---------- planches de bannières des autres modes, une par mode
    DEP=[]; imd=charge('modes.json',{})
    for n,L_ in(('mz',MZ),('ms',[q for q in MO if q['g'] in('Événements','DB Stories')])):
        ks=list(dict.fromkeys(q['im'] for q in L_ if q['im'])); nl_=-(-len(ks)//5)
        if ks!=imd.get(n):
            imgs(FR+k for k in ks); sh=Image.new('RGBA',(300*5,75*nl_))
            for j,k in enumerate(ks):
                try: x=Image.open(io.BytesIO(get(FR+k))).convert('RGBA'); x.thumbnail((300,75)); sh.paste(x,(j%5*300+(300-x.width)//2,j//5*75+(75-x.height)//2))
                except Exception: print('bannière absente',k)
            sh.save(f'{OUT}/{n}.webp',quality=66)
        imd[n]=ks
        for q in L_:
            if q['im']: q['ba']=[n,ks.index(q['im']),nl_]
    json.dump(imd,open(f'{OUT}/modes.json','w')); utile={m for c in CT.values() for x in c.get('dm',[]) for m in x}|{z['id'] for c in CT.values() for z in c['z'] if z.get('id')}
    for q in MO+MZ+AU:
        x=dict(id=q['id'],g=q['g'],nom=q['nom'],ds=q['ds'])
        for k in('fin','u','ms','deb','ferme','ba'):
            if q.get(k): x[k]=q[k]
        md=[m for m in q['md'] if m in utile]; cd=sorted({de[i] for i in q['cd'] if i in de}|{i for i in q.get('cdf',[]) if i in CT})
        if md: x['md']=md
        if cd: x['cd']=cd
        if q.get('zf'): x['z']=q['zf']
        elif q.get('z'): x['z']=dict(c=q['z']['cat'],te=[[{'S':'Super','E':'Extrême'}[a],b] for a,b in q['z']['te']],nv=q['z']['nv'])
        DEP.append(x)
    # ---------- persos pour la page
    U={}; LI=sorted({x for c in CT.values() for x in c['l']}); li={x:j for j,x in enumerate(LI)}
    for i,c in CT.items():
        f,z=notes(i); a=vi[im(c['ch'][0])]; u=dict(n=c['n'] or c['e'],s=c['s'],r=c['r'],t=c['t'],c=c['c'],k=c['k'],l=[li[x] for x in c['l']],L=parse(c['ld']),f=f,e=c['e'],v=vi[im(i)],d=c['rel'],lf=c['lf'])
        if z is not None: u['z']=z
        if c['p']: u['p']=c['p']
        if manuel(i): u['ma']=1
        th,tb=([ENC[x] for x in y if x in ENC] for y in c['th'])
        if th and c['G']:
            f0,z0=notes(i,'G'); u['th']=th; u['fs']=[min(f,f0),None if z is None else min(z,z0)]
            if tb: u['tb']=tb
        if c['l0'] and c['l0']!=c['ld']: u['L0']=parse(c['l0'])   # aptitude leader avant l'éveil Z
        if a!=u['v'] and im(c['ch'][0]) not in sans: u['a']=a
        if c['ev']: u['ev']=c['ev']
        if i in PP_: q=PP_[i]; u.update(b=q['g'],po=q['o'],vo=q['v'],ht=q['h'],**({'ta':1} if q['k'] else {}))
        if c.get('dm'): u['dm']=c['dm']
        if c['z']: u['m']=[dict(m=m['m'],n=m['n'],id=m.get('id'),ev=[dict(i=x,nom=ZB[x][0],ok=int(ZB[x][1])) for x in m['ev'] if x in ZB]) for m in c['z']]
        U[i]=u
    # ---------- portails
    def titre(x):
        for a,b in ((r'^Divine Dragon Carnival$','Carnaval du dragon divin'),(r'^Dokkan Festival \[(.*)\]$',r'Festival Dokkan : \1'),(r"^New Year Legendary Summon Carnival$",'Légendaire du Nouvel An'),(r"^New Year Dokkan Festival$",'Festival Dokkan du Nouvel An'),(r'^(.*?) Legendary Summon Carnival$',r'Carnaval légendaire : \1'),(r'^(.*?) Legendary Summon$',r'Invocation légendaire : \1'),(r'^(.*?) Dokkan Festival$',r'Festival Dokkan : \1'),(r'^(.*?) Rare Summon$',r'Invocation rare : \1'),(r'^(.*?) Summon$',r'Invocation : \1')):
            y=re.sub(a,b,x)
            if y!=x: return y
        return x
    net=lambda x:' '.join(re.sub(r'<[^>]+>|\{/?color[^}]*\}','',x or '').split()); P=[]
    for p in PP:
        V=[]
        for f_ in p['featured_characters']:
            i=finale(f_['character_id'])
            if i and all(v['i']!=i for v in V): V.append(dict(i=i,nv=int(bool(f_['new']))))
        mu=next((c for c in p['courses'] if c['items_count']==10),None); st=p['steps'][0]; nb=sum(f['character']['rarity']>=3 for f in p['featured_characters'])
        nor=next(x for x in st['rates'] if x['type']=='normal'); ssr=next(x for x in nor['rarities'] if x['rarity']==3)
        sp_=[x for x in st['rates'] if x['type']=='special']; gar=sum(float(y['featured_rate'])*x['amount'] for x in sp_ for y in x['rarities'] if y['rarity']>=3)
        if not nb: continue
        P.append(dict(id=p['id'],nom=titre(net(p['name'])),im=p['banner'],d=p['starts_at'],fin=p['ends_at'],prix=mu and mu['price'],et=sum(x['name'].startswith('Step') for x in p['steps']),gr=int('FREE' in (p.get('description_text') or '').upper()),
          tx=float(ssr['featured_rate'])/nb,tg=gar/nb,nn=10-sum(x['amount'] for x in sp_),lr=[x['step'] for x in p['steps'] for y in x['rates'] if 'LR Guaranteed' in y['name']],lo=int(any('UR or LR' in y['name'] for x in p['steps'] for y in x['rates'])),V=V))
    P+=[dict(p,V=[v for v in p['V'] if v['i'] in U]) for p in VP]
    rec=sorted((i for i,c in CT.items() if c['r']=='LR' and i not in box and 0<=(AUJ-datetime.date.fromisoformat(c['rel'])).days<=60),key=lambda i:-max(U[i]['f'],U[i].get('z') or 0))[:12]
    # ---------- changements
    ch=[]; oF=old.get('F') or {i:[c['f'],c['z']] for i,c in (old.get('C') or {}).items()}; okz=lambda u:any(x['ok'] for m in u.get('m',[]) for x in m['ev'])
    if old:
        oe={e['id']:e['nom'] for e in old['E']}
        for e in E:
            if int(e['id'])>=1704 and e['id'] not in oe: ch.append(dict(x='Nouvel événement : '+e['nom']))
        for p in P:
            if p['id'] not in {x['id'] for x in old.get('P',[])}: ch.insert(0,dict(x='Nouveau portail : '+p['nom']))
        for a,b in oe.items():
            if int(a)>=1704 and a not in {e['id'] for e in E}: ch.append(dict(x='Événement terminé : '+b))
        for i in box:
            u=U[i]; o=oF.get(i)
            if not o: continue
            if u.get('z') and o[1] is None: ch.append(dict(p=i,x='Nouvel éveil Z extrême')); continue
            if len(o)>2 and okz(u) and not o[2]: ch.append(dict(p=i,x="L'événement de son éveil Z est ouvert"))
            a,b=max(o[0],o[1] or 0),max(u['f'],u.get('z') or 0)
            if len(o)>2 and abs(a-b)>=8 and old.get('vf')==VERSION: ch.append(dict(p=i,x=f'Sa note au max passe de {a} à {b}'))
    if old and old.get('vf')!=VERSION: ch.append(dict(x='Calcul des notes amélioré : beaucoup de notes ont changé.'))
    BO={i:dict(r=b['r'],v=b['v'],**({'a':vi[b['a']]} if b.get('a') and b['a']!=im(i) else {}),**({'x':b['x']} if b.get('x',1)>1 else {}),**({'k':int(AJ[i]['k'])} if AJ.get(i,{}).get('k') else {})) for i,b in box.items()}
    d=dict(date=AUJ.isoformat(),ver=4,vf=VERSION,E=E,A=DEP,B=B,P=P,N=rec,ch=ch,box=BO,cat=catFR,H=PT,pb=[dict(n=x,d=next((y['d'] for y in old.get('pb',[]) if y['n']==x),old.get('date'))) for x in RET],F={i:[U[i]['f'],U[i].get('z'),int(okz(U[i]))] for i in box},nl=len(ref),nb=len(bk),nv=len(VI))
    w=lambda n,x:json.dump(x,open(f'{OUT}/{n}','w'),ensure_ascii=False,separators=(',',':'))
    w('data.json',d); w('persos.json',U); w('anciens.json',VX); w('cartes.json',CT); w('vignettes.json',VI); w('sans_image.json',sorted(sans)); w('box.json',dict(BX,persos=box)); w('potentiel.json',PO)
    # ---------- usage des persos : calcul.js vérifie chaque équipe et s'arrête à la première erreur
    n=os.cpu_count() or 2; js=os.path.join(ICI,'calcul.js'); ps=[subprocess.Popen(['node',js,OUT,str(k),str(n)],stdout=subprocess.PIPE,text=True) for k in range(n)]; R=[p.communicate()[0] for p in ps]; stop(all(p.returncode==0 for p in ps),'calcul des équipes en erreur')
    use=collections.Counter(); pe=collections.Counter(); nT=no=kp=0
    for r in map(json.loads,R): use.update(r['use']); pe.update(r['pe']); nT+=r['n']; no+=r['imp']; kp+=r['kp']
    d.update(u=dict(use),pe=dict(pe),kp=kp); w('data.json',d)
    os.makedirs(FIN,exist_ok=True)
    for f in os.listdir(OUT): shutil.move(f'{OUT}/{f}',f'{FIN}/{f}')
    OUT=FIN
    print(f'OK {len(CT)} persos, {len(box)} dans la box, {len(E)} événements, {len(DEP)} entrées du menu Départ, {sum(len(e["L"]) for e in E)} combats, {nT} équipes, {no} impossibles, {len(ch)} changements, planches écrites : {sorted(f for f in os.listdir(OUT) if f.endswith(".webp"))}')
    for x in ch[:40]: print(' -',U[x['p']]['n']+' :' if 'p' in x else '',x['x'])
if __name__=='__main__': main()
