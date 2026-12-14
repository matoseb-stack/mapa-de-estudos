"""Monta questoes/unicamp-<área>.json e questoes/indice-unicamp.json a partir dos recortes (unicamp_gera.py).
Matéria e assunto: vizinhos mais parecidos do banco que já existe (aproximado). Anuladas ('*') ficam de fora.
Uso: UC=/tmp/uc python3 unicamp_banco.py"""
import json,glob,re,os,shutil,collections,sys
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','ita_ime'))
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','fuvest'))
import monta_banco as mb, fuvest_banco as fb
import math
import numpy as np
from scipy.optimize import linear_sum_assignment
UC=os.environ.get('UC','/tmp/uc'); REPO=mb.REPO
# 1ª fase de 72 questões (2022 em diante): Mat 12, Português+Literatura 12, Inglês, Biologia, Química, Física, História e Geografia 7 cada, Filosofia 3, Sociologia 3
CAP={'mat':12,'por':12,'ing':7,'bio':7,'qui':7,'fis':7,'his':7,'geo':7,'fil':3,'soc':3}
GRUPO={'lit':'por','art':'por','edf':'bio','tic':'mat','esp':'ing'}
def pontua(itens,B):
    """Guarda em cada item o voto de cada matéria entre os 12 vizinhos mais parecidos (it['vm']) e o voto de assunto por matéria (it['vt'])."""
    df=collections.Counter()
    for _,_,t in B: df.update(set(t))
    for it in itens: df.update(set(it['tk']))
    N=len(B)+len(itens); idf=lambda w: math.log(N/(1+df[w]))+1
    vec=lambda t:(lambda c:{w:(1+math.log(n))*idf(w) for w,n in c.items()})(collections.Counter(t))
    def nrm(v): sq=math.sqrt(sum(x*x for x in v.values())) or 1; return {k:x/sq for k,x in v.items()}
    BV=[(m,t,nrm(vec(tk))) for m,t,tk in B]
    for it in itens:
        v=nrm(vec(it['tk']))
        sc=sorted(((sum(x*bv.get(k,0) for k,x in v.items()),m,t) for m,t,bv in BV),reverse=True)[:12]
        vm=collections.Counter(); vt=collections.defaultdict(collections.Counter)
        for sc_,m,t in sc: vm[GRUPO.get(m,m)]+=sc_; vt[m][t]+=sc_
        it['vm']=vm; it['vt']=vt
def atribui(itens):
    """Em cada ano de 72 questões, distribui as matérias respeitando quantas questões cada uma tem na prova (atribuição de menor custo)."""
    for ano in sorted({i['ano'] for i in itens}):
        L=[i for i in itens if i['ano']==ano]
        if len(L)<68 or ano<2022: continue
        cols=[]
        for m,c in CAP.items(): cols+= [(m,0.0)]*c + [(m,0.25*(k+1)) for k in range(3)]   # vagas extras custam mais
        C=np.zeros((len(L),len(cols)))
        for r,it in enumerate(L):
            tot=sum(it['vm'].values()) or 1
            for k,(m,pen) in enumerate(cols):
                bonus=1.5 if it.get('en') and m=='ing' else 0.0
                C[r,k]=-(it['vm'].get(m,0)/tot+bonus)+pen
        ri,ci=linear_sum_assignment(C)
        for r,k in zip(ri,ci): L[r]['m']=cols[k][0]
def main():
    itens=[]
    for f in sorted(glob.glob(UC+'/out/unicamp_20*.json')):
        for q in json.load(open(f)):
            g=q['g']
            if not g or g not in 'ABCD': continue
            q['r']='ABCD'.index(g); q['txt']=mb.limpa(q['txt'])
            ap=' '.join(fb.ocr_texto(f"{UC}/out/{q['ano']}/texto-{k[0]}-{k[1]}.webp") for k in q['sh'] if os.path.exists(f"{UC}/out/{q['ano']}/texto-{k[0]}-{k[1]}.webp"))
            q['ap']=re.sub(r'\s+',' ',ap); q['tk']=mb.toks(q['txt']+' '+q['ap']); itens.append(q)
    B,AREA=fb.banco_todas(); pontua(itens,B)
    for it in itens:
        it['m']=it['vm'].most_common(1)[0][0] if it['vm'] else 'por'
        pal=re.findall(r"[a-z']+",(it['txt']+' '+it.get('ap','')).lower()); en=sum(w in fb.EN for w in pal); pt=sum(w in fb.PT for w in pal)
        it['en']=bool(pal and en>=6 and en>pt*1.2)
        if it['en']: it['m']='ing'
    atribui(itens)
    ing=collections.Counter(t for mm,t,_ in B if mm=='ing')
    for it in itens:
        cands=[m for m in it['vt'] if GRUPO.get(m,m)==it['m']]
        v=collections.Counter()
        for m in cands: v.update(it['vt'][m])
        it['t']=v.most_common(1)[0][0] if v else (ing.most_common(1)[0][0] if it['m']=='ing' and ing else 'Outros temas')
        if it['m']=='por' and not v: it['t']='Interpretação de texto'
        if it['m']=='por' and 'lit' in cands and it['vt'].get('lit') and sum(it['vt']['lit'].values())>sum(it['vt'].get('por',collections.Counter()).values()): it['m']='lit'; it['t']=it['vt']['lit'].most_common(1)[0][0]
    shutil.rmtree(REPO+'/questoes/unicamp',ignore_errors=True)
    por=collections.defaultdict(list)
    for q in itens:
        a=q['ano']; n=q['n']; base=f'questoes/unicamp/{a}'; c=[]
        for k in q['sh']:
            if os.path.exists(f'{UC}/out/{a}/texto-{k[0]}-{k[1]}.webp'): c.append(f'![Texto de apoio]({base}/texto-{k[0]}-{k[1]}.webp)')
        c.append(f'![Questão {n}]({base}/{n}.webp)')
        rec=dict(id=f'unicamp{a}-{n}',p='unicamp',ano=a,n=n,dia=0,m=q['m'],t=q['t'],c='\n\n'.join(c),i='',a=[['',''] for _ in range(4)],r=q['r'],d=0,x=0,b=q['txt'],o=f'{base}/{n}.webp')
        por[AREA.get(q['m'],'humanas')].append(rec)
        for src in [f'{UC}/out/{a}/{n}.webp']+[f'{UC}/out/{a}/texto-{k[0]}-{k[1]}.webp' for k in q['sh']]:
            if os.path.exists(src):
                dst=f'{REPO}/{base}/'+os.path.basename(src); os.makedirs(os.path.dirname(dst),exist_ok=True)
                if not os.path.exists(dst): shutil.copy(src,dst)
    for f in glob.glob(REPO+'/questoes/unicamp-*.json'): os.remove(f)
    for area,l in por.items():
        l.sort(key=lambda r:(r['ano'],r['n']))
        json.dump(l,open(f'{REPO}/questoes/unicamp-{area}.json','w'),ensure_ascii=False,separators=(',',':'))
    ind={'fonte':'Unicamp (Comvest) — 1ª fase do Vestibular (Conhecimentos Gerais), prova Q e gabarito oficial; questões anuladas ficaram de fora','areas':{}}
    for area,l in por.items():
        cnt=collections.Counter((r['m'],r['t']) for r in l)
        ind['areas'][area]={'n':len(l),'topicos':[[m,t,n] for (m,t),n in sorted(cnt.items())]}
    json.dump(ind,open(f'{REPO}/questoes/indice-unicamp.json','w'),ensure_ascii=False,separators=(',',':'))
    print({a:len(l) for a,l in por.items()},sum(len(l) for l in por.values()))
    print('por matéria:',dict(collections.Counter(q['m'] for q in itens)))
if __name__=='__main__': main()
