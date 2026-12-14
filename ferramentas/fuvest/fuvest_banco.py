"""Monta questoes/fuvest-<área>.json e questoes/indice-fuvest.json a partir dos recortes (fuvest_gera.py).
Matéria e assunto: vizinhos mais parecidos do banco que já existe (aproximado). Uso: FV=/tmp/fv python3 fuvest_banco.py"""
import json,glob,re,os,shutil,math,collections,sys
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','ita_ime'))
import monta_banco as mb
FV=os.environ.get('FV','/tmp/fv'); REPO=mb.REPO
def banco_todas():
    L=[]; AREA={}
    for f in glob.glob(REPO+'/questoes/*-*.json'):
        if re.search(r'indice|catalogo|amostra|resumo|/fuvest-',f): continue
        try: d=json.load(open(f))
        except: continue
        if not isinstance(d,list): continue
        area=os.path.basename(f).rsplit('-',1)[1][:-5]
        for q in d:
            if isinstance(q,dict) and q.get('m') and q.get('t') and len(q.get('b') or '')>60:
                L.append((q['m'],q['t'],mb.toks(q['b']))); AREA.setdefault(q['m'],area)
    return L,AREA
EN=set('the of and is are was were that this with for from by as on in to a an it its be been which who not or at have has had their they his her you we but what when about can will would more than into'.split())
PT=set('o a os as de do da dos das e em um uma uns umas para por com que se na no nas nos ao aos ou como mais mas sua seu suas seus ser são foi qual quais entre sobre'.split())
def classifica(itens,B):
    df=collections.Counter()
    for _,_,t in B: df.update(set(t))
    for it in itens: df.update(set(it['tk']))
    N=len(B)+len(itens); idf=lambda w: math.log(N/(1+df[w]))+1
    vec=lambda t:(lambda c:{w:(1+math.log(n))*idf(w) for w,n in c.items()})(collections.Counter(t))
    def nrm(v): s=math.sqrt(sum(x*x for x in v.values())) or 1; return {k:x/s for k,x in v.items()}
    BV=[(m,t,nrm(vec(tk))) for m,t,tk in B]
    for it in itens:
        v=nrm(vec(it['tk'])); sc=sorted(((sum(x*bv.get(k,0) for k,x in v.items()),m,t) for m,t,bv in BV),reverse=True)[:12]
        vm=collections.Counter()
        for s,m,t in sc: vm[m]+=s
        m=vm.most_common(1)[0][0] if vm else 'por'
        vt=collections.Counter()
        for s,mm,t in sc:
            if mm==m: vt[t]+=s
        it['m']=m; it['t']=vt.most_common(1)[0][0] if vt else 'Outros temas'
        pal=re.findall(r"[a-z']+",(it['txt']+' '+it.get('ap','')).lower()); en=sum(w in EN for w in pal); pt=sum(w in PT for w in pal)
        if pal and en>=6 and en>pt*1.2:   # texto em inglês
            it['m']='ing'; ing=[(mm,tt) for mm,tt,_ in B if mm=='ing']
            ts=collections.Counter(t for _,t in ing); it['t']=ts.most_common(1)[0][0] if ts else 'Interpretação de texto'
import subprocess
def ocr_texto(path):
    c=path+'.txt'
    if os.path.exists(c): return open(c).read()
    t=subprocess.run(['tesseract',path,'-','-l','eng+por','--psm','6'],capture_output=True,text=True).stdout
    open(c,'w').write(t); return t
def main():
    itens=[]
    for f in sorted(glob.glob(FV+'/out/fuvest_20*.json')):
        for q in json.load(open(f)):
            g=q['g']
            if not g or g not in 'ABCDE': continue
            q['r']='ABCDE'.index(g); q['txt']=mb.limpa(q['txt'])
            ap=' '.join(ocr_texto(f"{FV}/out/{q['ano']}/texto-{k[0]}-{k[1]}.webp") for k in q['sh'] if os.path.exists(f"{FV}/out/{q['ano']}/texto-{k[0]}-{k[1]}.webp"))
            q['ap']=re.sub(r'\s+',' ',ap); q['tk']=mb.toks(q['txt']+' '+q['ap']); itens.append(q)
    B,AREA=banco_todas(); classifica(itens,B)
    shutil.rmtree(REPO+'/questoes/fuvest',ignore_errors=True)
    por=collections.defaultdict(list)
    for q in itens:
        a=q['ano']; n=q['n']; base=f'questoes/fuvest/{a}'; c=[]
        for k in q['sh']:
            if os.path.exists(f'{FV}/out/{a}/texto-{k[0]}-{k[1]}.webp'): c.append(f'![Texto de apoio]({base}/texto-{k[0]}-{k[1]}.webp)')
        c.append(f'![Questão {n}]({base}/{n}.webp)')
        rec=dict(id=f'fuvest{a}-{n}',p='fuvest',ano=a,n=n,dia=1,m=q['m'],t=q['t'],c='\n\n'.join(c),i='',a=[['',''] for _ in range(5)],r=q['r'],d=0,x=0,b=q['txt'],o=f'{base}/{n}.webp')
        por[AREA.get(q['m'],'humanas')].append(rec)
        for src in [f'{FV}/out/{a}/{n}.webp']+[f'{FV}/out/{a}/texto-{k[0]}-{k[1]}.webp' for k in q['sh']]:
            if os.path.exists(src):
                dst=f'{REPO}/{base}/'+os.path.basename(src); os.makedirs(os.path.dirname(dst),exist_ok=True)
                if not os.path.exists(dst): shutil.copy(src,dst)
    for f in glob.glob(REPO+'/questoes/fuvest-*.json'): os.remove(f)
    for area,l in por.items():
        l.sort(key=lambda r:(r['ano'],r['n']))
        json.dump(l,open(f'{REPO}/questoes/fuvest-{area}.json','w'),ensure_ascii=False,separators=(',',':'))
    ind={'fonte':'Fuvest (USP) — 1ª fase (Conhecimentos Gerais), prova V/V1 e gabarito oficial; cópia dos arquivos da Fuvest hospedada pelo Etapa Resolve','areas':{}}
    for area,l in por.items():
        cnt=collections.Counter((r['m'],r['t']) for r in l)
        ind['areas'][area]={'n':len(l),'topicos':[[m,t,n] for (m,t),n in sorted(cnt.items())]}
    json.dump(ind,open(f'{REPO}/questoes/indice-fuvest.json','w'),ensure_ascii=False,separators=(',',':'))
    print({a:len(l) for a,l in por.items()},sum(len(l) for l in por.values()))
    print('por matéria:',dict(collections.Counter(q['m'] for q in itens)))
if __name__=='__main__': main()
