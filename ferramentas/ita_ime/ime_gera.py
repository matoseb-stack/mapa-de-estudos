import sys,os,json,re,subprocess
import ita_recorta as r
from PIL import Image
R=r.R; OUT=f'{R}/out/ime'; os.makedirs(OUT,exist_ok=True); DPI=170
FAIXA={2018:(2,24,25),2019:(3,22,26),2020:(3,24,26),2021:(3,21,26),2022:(3,25,26),2023:(3,22,26),2024:(2,25,26),2025:(3,23,26),2026:(3,24,26)}
def materia(n): return 'mat' if n<=15 else 'fis' if n<=30 else 'qui'
def gab(pdf,pg):
    t=subprocess.run(['pdftotext','-f',str(pg),'-l',str(pg),'-layout',pdf,'-'],capture_output=True,text=True).stdout
    g={}
    for n,l in re.findall(r'(?<!\d)(\d{1,2})\s+([A-E])(?=\s|$)',t): 
        if 1<=int(n)<=40: g.setdefault(int(n),l)
    an=[int(n) for n in re.findall(r'(\d{1,2})\s+(?:ANULAD|Anulad|\*)',t)]
    return g,an,t
def segs_ime(pgs):
    Q={}; cur=None
    for pi,pg in enumerate(pgs):
        H=pg['H']
        ls=[l for l in pg['lines'] if not (re.fullmatch(r'\d{1,3}',l['t']) and l['y0']>H*0.9)]
        if not ls: continue
        top=min(min(l['y0'] for l in ls),H*0.06); bot=max(max(l['y1'] for l in ls),H*0.93)
        marks=[]
        for l in ls:
            nl=r.norm(l['t'])
            m=re.match(r'^(\d{1,2})\s*[ªº°a]?\s*QUEST[AÃ]?O\b',nl)
            if m and 1<=int(m.group(1))<=40: marks.append(('q',int(m.group(1)),l['y0'])); continue
            if re.match(r'^(CONCURSO DE ADMISSAO|QUESTOES DE \d+ A \d+)',nl) : marks.append(('x',0,l['y0']))
        marks.sort(key=lambda z:z[2])
        first=marks[0][2] if marks else bot+4
        above=[l for l in ls if l['y1']<=first-2]
        if above and cur is not None and not (marks and marks[0][0]=='x'):
            Q[cur]['segs'].append((pi,top-3,first-3)); Q[cur]['lines']+=[l['t'] for l in above]
        for k,mk in enumerate(marks):
            nxt=marks[k+1][2] if k+1<len(marks) else bot+4
            if mk[0]=='q':
                n=mk[1]; cur=n
                if n in Q: continue
                Q[n]=dict(segs=[(pi,mk[2]-3,nxt-3)],m=materia(n),lines=[l['t'] for l in ls if mk[2]-3<=l['y0']<nxt-3])
            else: cur=None
    return Q
def ano_(ano):
    a,b,gp=FAIXA[ano]; pdf=f'{R}/ime/ime-{ano}.pdf'
    pgs=r.paginas(pdf,(a,b)); sub=[pg if a<=i+1<=b else dict(W=pg['W'],H=pg['H'],lines=[]) for i,pg in enumerate(pgs)]
    Q=segs_ime(sub); g,an,gt=gab(pdf,gp)
    pags=set(p for q in Q.values() for (p,_,_) in q['segs']); imgs=r.renderiza(pdf,DPI,pags); recs=[]
    for n,q in sorted(Q.items()):
        im=r.monta(q['segs'],imgs,pgs,DPI)
        if im is None: continue
        if im.width>1100: im=im.resize((1100,int(im.height*1100/im.width)),Image.LANCZOS)
        p=f'{OUT}/{ano}/{n}.webp'; os.makedirs(os.path.dirname(p),exist_ok=True); im.save(p,quality=80,method=6)
        recs.append(dict(ano=ano,n=n,m=q['m'],g=g.get(n),txt=' '.join(q['lines'])))
    json.dump(recs,open(f'{R}/out/ime_{ano}.json','w'),ensure_ascii=False)
    falta=[n for n in range(1,41) if n not in Q]; sg=[n for n in Q if n not in g]
    print(ano,'questões',len(Q),'faltam',falta,'sem gabarito',sg,'anuladas',an)
if __name__=='__main__':
    for a in sys.argv[1:]: ano_(int(a))
