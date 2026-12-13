import json,glob,re,os,sys,shutil,math,collections,unicodedata
REPO='/home/user/mapa-de-estudos'; R=os.path.dirname(os.path.abspath(__file__))
STOP=set("de da do das dos a o as os e em um uma uns umas para por com sem que se na no nas nos ao aos ou como mais mas sua seu suas seus ser sao foi qual quais entre sobre apos ate quando onde pelo pela pelos pelas isso este esta estes estas esse essa esses essas the of and to in is are that for with as on be this by an or from at it its which was has have not can will questao alternativa assinale correta correto incorreta".split())
def toks(t):
    t=''.join(c for c in unicodedata.normalize('NFD',t.lower()) if unicodedata.category(c)!='Mn')
    return [w for w in re.findall(r'[a-z]{3,}',t) if w not in STOP]
def banco():
    L=[]
    for f in glob.glob(REPO+'/questoes/*-*.json'):
        if re.search(r'indice|catalogo|amostra|resumo|/ita-|/ime-',f): continue
        try: d=json.load(open(f))
        except: continue
        if not isinstance(d,list): continue
        for q in d:
            if isinstance(q,dict) and q.get('m') and q.get('t') and len(q.get('b') or '')>60: L.append((q['m'],q['t'],toks(q['b'])))
    return L
def classifica(itens,B):
    df=collections.Counter()
    for _,_,t in B: df.update(set(t))
    for it in itens: df.update(set(it['tk']))
    N=len(B)+len(itens); idf=lambda w: math.log(N/(1+df[w]))+1
    vec=lambda t:(lambda c:{w:(1+math.log(n))*idf(w) for w,n in c.items()})(collections.Counter(t))
    def norm(v): s=math.sqrt(sum(x*x for x in v.values())) or 1; return {k:x/s for k,x in v.items()}
    BV=collections.defaultdict(list)
    for m,t,tk in B: BV[m].append((t,norm(vec(tk))))
    for it in itens:
        v=norm(vec(it['tk'])); sc=[]
        for t,bv in BV[it['m']]:
            s=sum(x*bv.get(k,0) for k,x in v.items()); sc.append((s,t))
        sc.sort(reverse=True); votos=collections.Counter()
        for s,t in sc[:9]: votos[t]+=s
        it['t']=votos.most_common(1)[0][0] if votos else 'Outros'
def limpa(t):
    t=re.sub(r'\s+',' ',t).strip()
    t=re.sub(r'^\W{0,3}\s*(?:\d{1,2}\s*)?[ªº°o]?\s*QUEST[ÃA]O\s*[\w|\[\]]{0,3}\s*[\.:]?\s*(?:Valor:\s*[\d,]+)?\s*[\.:]?\s*','',t,flags=re.I)
    return t
AREA={'mat':'matematica','fis':'natureza','qui':'natureza','por':'linguagens','ing':'linguagens'}
def monta_ita():
    itens=[]
    for f in sorted(glob.glob(R+'/out/ita_20*.json')):
        for q in json.load(open(f)):
            g=q['g']
            if not g or g.startswith('('): continue
            q['r']='ABCDE'.index(g); q['txt']=limpa(q['txt']); q['tk']=toks(q['txt']); itens.append(q)
    classifica(itens,banco())
    por=collections.defaultdict(list)
    for q in itens:
        a=q['ano']; n=q['n']; base=f'questoes/ita/{a}'
        c=[]
        if os.path.exists(f'{R}/out/ita/{a}/apoio-{q["m"]}.webp'): c.append(f'![Texto de apoio]({base}/apoio-{q["m"]}.webp)')
        for k in q['sh']:
            if os.path.exists(f'{R}/out/ita/{a}/texto-{k[0]}-{k[1]}.webp'): c.append(f'![Texto de apoio]({base}/texto-{k[0]}-{k[1]}.webp)')
        c.append(f'![Questão {n}]({base}/{n}.webp)')
        rec=dict(id=f'ita{a}-{n}',p='ita',ano=a,n=n,dia=1,m=q['m'],t=q['t'],c='\n\n'.join(c),i='',a=[['',''] for _ in range(5)],r=q['r'],d=0,x=0,b=q['txt'],o=f'{base}/{n}.webp')
        por[AREA[q['m']]].append(rec)
        for src in [f'{R}/out/ita/{a}/{n}.webp']+[f'{R}/out/ita/{a}/apoio-{q["m"]}.webp']+[f'{R}/out/ita/{a}/texto-{k[0]}-{k[1]}.webp' for k in q['sh']]:
            if os.path.exists(src):
                dst=f'{REPO}/{base}/'+os.path.basename(src); os.makedirs(os.path.dirname(dst),exist_ok=True)
                if not os.path.exists(dst): shutil.copy(src,dst)
    for area,l in por.items():
        l.sort(key=lambda r:(r['ano'],r['n']))
        json.dump(l,open(f'{REPO}/questoes/ita-{area}.json','w'),ensure_ascii=False,separators=(',',':'))
    ind={'fonte':'ITA (Instituto Tecnológico de Aeronáutica) — provas da 1ª fase e gabaritos oficiais (vestibular.ita.br); questões anuladas ficaram de fora','areas':{}}
    for area,l in por.items():
        cnt=collections.Counter((r['m'],r['t']) for r in l)
        ind['areas'][area]={'n':len(l),'topicos':[[m,t,n] for (m,t),n in sorted(cnt.items())]}
    json.dump(ind,open(f'{REPO}/questoes/indice-ita.json','w'),ensure_ascii=False,separators=(',',':'))
    print({a:len(l) for a,l in por.items()}, sum(len(l) for l in por.values()))
    return por
def monta_ime():
    itens=[]
    for f in sorted(glob.glob(R+'/out/ime_20*.json')):
        for q in json.load(open(f)):
            g=q['g']
            if not g or g.startswith('('): continue
            q['r']='ABCDE'.index(g); q['txt']=limpa(q['txt']); q['tk']=toks(q['txt']); itens.append(q)
    classifica(itens,banco())
    por=collections.defaultdict(list)
    for q in itens:
        a=q['ano']; n=q['n']; base=f'questoes/ime/{a}'
        rec=dict(id=f'ime{a}-{n}',p='ime',ano=a,n=n,dia=1,m=q['m'],t=q['t'],c=f'![Questão {n}]({base}/{n}.webp)',i='',a=[['',''] for _ in range(5)],r=q['r'],d=0,x=0,b=q['txt'],o=f'{base}/{n}.webp')
        por[AREA[q['m']]].append(rec)
        src=f'{R}/out/ime/{a}/{n}.webp'; dst=f'{REPO}/{base}/{n}.webp'; os.makedirs(os.path.dirname(dst),exist_ok=True)
        if os.path.exists(src): shutil.copy(src,dst)
    for area,l in por.items():
        l.sort(key=lambda r:(r['ano'],r['n']))
        json.dump(l,open(f'{REPO}/questoes/ime-{area}.json','w'),ensure_ascii=False,separators=(',',':'))
    ind={'fonte':'IME (Instituto Militar de Engenharia) — prova objetiva de Matemática, Física e Química do concurso do CFG e gabaritos oficiais (cópia íntegra do Eu Militar); questões anuladas ficaram de fora','areas':{}}
    for area,l in por.items():
        cnt=collections.Counter((r['m'],r['t']) for r in l)
        ind['areas'][area]={'n':len(l),'topicos':[[m,t,n] for (m,t),n in sorted(cnt.items())]}
    json.dump(ind,open(f'{REPO}/questoes/indice-ime.json','w'),ensure_ascii=False,separators=(',',':'))
    print({a:len(l) for a,l in por.items()}, sum(len(l) for l in por.values()))
if __name__=='__main__':
    shutil.rmtree(REPO+'/questoes/ita',ignore_errors=True); shutil.rmtree(REPO+'/questoes/ime',ignore_errors=True)
    monta_ita(); monta_ime()
