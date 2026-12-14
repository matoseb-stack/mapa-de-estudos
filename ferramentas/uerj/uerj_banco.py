"""Monta questoes/uerj-<área>.json e questoes/indice-uerj.json a partir dos recortes (uerj_gera.py).
Matéria nas provas por área (Ciências da Natureza/Humanas, Linguagens) e assunto: vizinhos mais parecidos do banco (aproximado).
Francês fica de fora (o app ainda não tem a matéria). Uso: UE=/tmp/ue python3 uerj_banco.py"""
import json,glob,re,os,shutil,math,collections,sys
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','ita_ime'))
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','fuvest'))
import monta_banco as mb, fuvest_banco as fb
UE=os.environ.get('UE','/tmp/ue'); REPO=mb.REPO
PERM={'por':{'por','lit'},'nat':{'bio','fis','qui'},'hum':{'his','geo','fil','soc'}}
FIXA={'esp':'esp','ing':'ing','mat':'mat','bio':'bio','fis':'fis','qui':'qui','geo':'geo','his':'his'}
def classifica(itens,B):
    df=collections.Counter()
    for _,_,t in B: df.update(set(t))
    for it in itens: df.update(set(it['tk']))
    N=len(B)+len(itens); idf=lambda w: math.log(N/(1+df[w]))+1
    vec=lambda t:(lambda c:{w:(1+math.log(n))*idf(w) for w,n in c.items()})(collections.Counter(t))
    def nrm(v): s=math.sqrt(sum(x*x for x in v.values())) or 1; return {k:x/s for k,x in v.items()}
    BV=[(m,t,nrm(vec(tk))) for m,t,tk in B]
    for it in itens:
        perm=PERM.get(it['sec']) if it['sec'] in PERM else ({FIXA[it['sec']]} if it['sec'] in FIXA else None)
        v=nrm(vec(it['tk']))
        sc=sorted(((sum(x*bv.get(k,0) for k,x in v.items()),m,t) for m,t,bv in BV if (perm is None or m in perm)),reverse=True)[:12]
        vm=collections.Counter()
        for s,m,t in sc: vm[m]+=s
        m=vm.most_common(1)[0][0] if vm else (next(iter(perm)) if perm else 'por')
        vt=collections.Counter()
        for s,mm,t in sc:
            if mm==m: vt[t]+=s
        it['m']=m; it['t']=vt.most_common(1)[0][0] if vt else 'Outros temas'
def main():
    itens=[]
    for f in sorted(glob.glob(UE+'/out/uerj_20*.json')):
        for q in json.load(open(f)):
            if q['lang']=='fra' or not q['g'] or q['g'] not in 'ABCD': continue
            q['r']='ABCD'.index(q['g']); q['txt']=mb.limpa(q['txt']); q['tk']=mb.toks(q['txt']); itens.append(q)
    B,AREA=fb.banco_todas(); classifica(itens,B)
    shutil.rmtree(REPO+'/questoes/uerj',ignore_errors=True)
    por=collections.defaultdict(list); bases=set()
    for q in itens:
        a=q['ano']; mo=q['mo']; n=q['n']; base=f'questoes/uerj/{a}{mo.lower()}'; c=[]
        if q['base'] and os.path.exists(f'{UE}/out/{a}{mo}/base.webp'):
            c.append(f'![Texto base]({base}/base.webp)'); bases.add((a,mo))
        c.append(f'![Questão {n}]({base}/{q["arq"]}.webp)')
        rec=dict(id=f'uerj{a}{mo.lower()}-{q["arq"]}',p='uerj',ano=a,n=n,dia=0,mo=mo,m=q['m'],t=q['t'],c='\n\n'.join(c),i='',a=[['',''] for _ in range(4)],r=q['r'],d=0,x=0,b=q['txt'],o=f'{base}/{q["arq"]}.webp')
        por[AREA.get(q['m'],'humanas')].append(rec)
        dst=f'{REPO}/{base}/{q["arq"]}.webp'; os.makedirs(os.path.dirname(dst),exist_ok=True); shutil.copy(f'{UE}/out/{a}{mo}/{q["arq"]}.webp',dst)
    for a,mo in bases: shutil.copy(f'{UE}/out/{a}{mo}/base.webp',f'{REPO}/questoes/uerj/{a}{mo.lower()}/base.webp')
    for f in glob.glob(REPO+'/questoes/uerj-*.json'): os.remove(f)
    for area,l in por.items():
        l.sort(key=lambda r:(r['ano'],r['mo'],r['n'],r['id']))
        json.dump(l,open(f'{REPO}/questoes/uerj-{area}.json','w'),ensure_ascii=False,separators=(',',':'))
    ind={'fonte':'UERJ — Vestibular Estadual: Exame de Qualificação (1º e 2º) e Exame Único, caderno e gabarito oficial (cópias reunidas pelo Estratégia Vestibulares); questões anuladas e as de Francês ficaram de fora','areas':{}}
    for area,l in por.items():
        cnt=collections.Counter((r['m'],r['t']) for r in l)
        ind['areas'][area]={'n':len(l),'topicos':[[m,t,n] for (m,t),n in sorted(cnt.items())]}
    json.dump(ind,open(f'{REPO}/questoes/indice-uerj.json','w'),ensure_ascii=False,separators=(',',':'))
    print({a:len(l) for a,l in por.items()},sum(len(l) for l in por.values()))
    print('por matéria:',dict(collections.Counter(q['m'] for q in itens)))
if __name__=='__main__': main()
