"""Recorta as questões do Vestibular Estadual da UERJ (Exame de Qualificação e Exame Único, 60 questões objetivas, A–D)
e lê o gabarito. Uso: python3 uerj_gera.py   (PDFs em $UE; saída em $UE/out)
PDFs: cadernos e gabaritos reunidos pelo Estratégia Vestibulares (vestibulares.estrategia.com/portal/?p=164598), cópias dos arquivos da UERJ."""
import sys,os,re,json,subprocess,html
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','ita_ime'))
import ita_recorta as r
from PIL import Image
UE=os.environ.get('UE','/tmp/ue'); OUT=f'{UE}/out'; DPI=150
EXAMES=[(2021,'EU','EXAME-UNICO-2021','GABARITO-2021'),(2022,'EU','EXAME-UNICO-2022','GABARITO-2022'),(2023,'EU','EXAME-UNICO-2023','GABARITO-2023'),
 (2024,'EQ1','1EQ-2024','GABARITO-1EQ-2024'),(2024,'EQ2','2-EQ-2024','2o_EQ_gabarito'),(2025,'EQ1','1-EQ-2025','gabarito-1EQ-2025'),
 (2025,'EQ2','PROVA-UERJ-2025','GABARITO-UERJ-2025'),(2026,'EQ1','1-EQ-2026','gabarito-1EQ-2026'),(2026,'EQ2','2-EQ-2026','gabarito-2EQ-2026')]
HDR=[('TEXTO BASE','tb'),('LINGUAGENS ESP','esp'),('LINGUAGENS FRA','fra'),('LINGUAGENS ING','ing'),('LINGUAGENS','por'),('LINGUA PORTUGUESA','por'),('ESPANHOL','esp'),('FRANCES','fra'),('INGLES','ing'),
 ('MATEMATICA','mat'),('CIENCIAS DA NATUREZA','nat'),('CIENCIAS HUMANAS','hum'),('BIOLOGIA','bio'),('FISICA','fis'),('QUIMICA','qui'),('GEOGRAFIA','geo'),('HISTORIA','his')]
def cabecalho(p):
    ls=[l for l in p['lines'] if l['y0']<45 and l['x0']>380 and l['t'].strip()]
    t=r.norm(ls[0]['t']) if ls else ''
    for k,v in HDR:
        if t.startswith(k): return v
    return None
def marcas(p):
    ls=p['lines']; out=[]
    for l in ls:
        if r.norm(l['t'])=='QUESTAO' and l['x0']<60:
            ok=False
            for m in ls:
                if re.fullmatch(r'\d{2}',m['t'].strip()) and abs(m['y0']-l['y0'])<9 and m['x0']<90: out.append((int(m['t']),min(l['y0'],m['y0']))); ok=True; break
            if not ok: out.append((None,l['y0']))
    return sorted(out,key=lambda z:z[1])
UL=[0]
def segmenta(pgs):
    UL[0]=0
    Q={}; base=[]; cur=None; sec=None; orf=[]; viu_q=False; top=40
    for pi,p in enumerate(pgs):
        H=p['H']; bot=H-42; h=cabecalho(p) or sec
        if h in ('tb',) and cabecalho(p) is None: pass
        ms=marcas(p)
        ms=[((UL[0]+1) if n is None else n,y) for n,y in ms]
        if ms: UL[0]=ms[-1][0]
        if not ms:
            if h and cabecalho(p) is None and pi>1: continue   # rascunho/capa
            if cabecalho(p) is None: continue
        sec=h
        first=ms[0][1]-8 if ms else bot
        topo=[l for l in p['lines'] if top<=l['y0']<first-2 and l['y0']<bot]
        if topo and first-top>14:
            seg=(pi,top,first)
            if cur is not None and not Q[cur]['fim']: Q[cur]['segs'].append(seg); Q[cur]['lines']+=[l['t'] for l in topo]; Q[cur]['fim']=any(re.match(r'^\(D\)',l['t']) for l in topo) or Q[cur]['fim']
            elif sec=='tb' and not viu_q: base.append(seg)
            else: orf.append(seg)
        for k,(n,y) in enumerate(ms):
            nxt=ms[k+1][1]-8 if k+1<len(ms) else bot
            segs=[(pi,y-8,nxt)]; lines=[l['t'] for l in p['lines'] if y-8<=l['y0']<nxt]
            key=(sec,n)
            if key in Q: cur=None; continue    # repetição (caderno duplicado)
            Q[key]=dict(segs=orf+segs,lines=lines,fim=any(re.match(r'^\(D\)',t) for t in lines),sec=sec,n=n,base=(sec=='tb')); orf=[]; cur=key; viu_q=True
    return Q,base
def gabarito(pdf):
    h=open(pdf+'.bbox.html').read() if os.path.exists(pdf+'.bbox.html') else ''
    subprocess.run(['pdftotext','-bbox-layout',pdf,pdf+'.bbox.html'],check=True); h=open(pdf+'.bbox.html',errors='ignore').read()
    W=[(float(a),float(b),float(c),html.unescape(t)) for a,b,c,t in re.findall(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="[\d.]+">([^<]*)</word>',h)]
    nums=[(x,y,int(t)) for x,y,x1,t in W if re.fullmatch(r'\d{1,2}',t)]
    lets=[(x,y,t) for x,y,x1,t in W if re.fullmatch(r'[A-E]',t)]
    langs=sorted([(x,y,r.norm(t)) for x,y,x1,t in W if r.norm(t) in ('ESPANHOL','FRANCES','INGLES')])
    par=[]
    for x,y,n in nums:
        c=[l for l in lets if 0<l[0]-x<62 and abs(l[1]-y)<4]
        if c: par.append((x,y,n,min(c,key=lambda l:l[0]-x)[2])); continue
        c=[l for l in lets if 6<l[1]-y<26 and abs(l[0]-x)<11]
        if c: par.append((x,y,n,min(c,key=lambda l:abs(l[1]-y))[2]))
    cont={}
    for x,y,n,l in par: cont.setdefault(n,[]).append((x,y,l))
    g={}
    for n,v in cont.items():
        if len(v)==1: g[(None,n)]=v[0][2]
        else:
            for x,y,l in v:
                acima=[(ly,lx,nm) for lx,ly,nm in langs if ly<=y+2 and lx<=x+8]
                if acima:
                    ym=max(a[0] for a in acima); lg=sorted([a for a in acima if abs(a[0]-ym)<3],key=lambda a:a[1])[-1][2]
                    g[(('esp','fra','ing')[['ESPANHOL','FRANCES','INGLES'].index(lg)],n)]=l
    return g
def corta(segs,imgs,pgs):
    k=DPI/72.0; parts=[]
    for (pi,y0,y1) in segs:
        im=imgs[pi]; a=max(0,int(y0*k)); b=min(im.height,int(y1*k))
        if b-a<8: continue
        parts.append(r.trim(im.crop((int(22*k/1.0),a,im.width-int(18*k),b)),6))
    if not parts: return None
    w=max(p.width for p in parts); hh=sum(p.height for p in parts)+8*(len(parts)-1)
    o=Image.new('RGB',(w,hh),'white'); y=0
    for p in parts: o.paste(p,(0,y)); y+=p.height+8
    return o
def exame(ano,mo,pf,gf):
    pdf=f'{UE}/{pf}.pdf'; pgs=r.paginas(pdf); Q,base=segmenta(pgs); g=gabarito(f'{UE}/{gf}.pdf')
    pags=set(s[0] for q in Q.values() for s in q['segs'])|set(s[0] for s in base); imgs=r.renderiza(pdf,DPI,pags)
    d=f'{OUT}/{ano}{mo}'; os.makedirs(d,exist_ok=True); recs=[]
    bi=corta(base,imgs,pgs) if base else None
    if bi is not None: bi.save(f'{d}/base.webp',quality=70,method=6)
    for (sec,n),q in sorted(Q.items(),key=lambda z:(z[0][1],str(z[0][0]))):
        im=corta(q['segs'],imgs,pgs)
        if im is None: continue
        if im.width>900: im=im.resize((900,int(im.height*900/im.width)),Image.LANCZOS)
        lang=sec if sec in ('esp','fra','ing') else None
        nome=f'{n}{"-"+lang if lang else ""}'; im.save(f'{d}/{nome}.webp',quality=70,method=6)
        gl=g.get((lang,n)) or g.get((None,n))
        recs.append(dict(ano=ano,mo=mo,n=n,sec=sec,lang=lang,g=gl,txt=' '.join(q['lines']),base=bool(q['base'] and bi is not None),arq=nome))
    json.dump(recs,open(f'{OUT}/uerj_{ano}{mo}.json','w'),ensure_ascii=False)
    por={}
    for q in recs: por.setdefault(q['sec'],[]).append(q['n'])
    sg=[(q['sec'],q['n']) for q in recs if not q['g']]
    print(ano,mo,'questões',len(recs),{k:(min(v),max(v),len(v)) for k,v in por.items()},'sem gabarito',sg[:12],'base',bi is not None,flush=True)
if __name__=='__main__':
    sel=sys.argv[1:]
    for ano,mo,pf,gf in EXAMES:
        if sel and f'{ano}{mo}' not in sel: continue
        exame(ano,mo,pf,gf)
