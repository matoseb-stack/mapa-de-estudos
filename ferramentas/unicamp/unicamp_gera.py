"""Recorta as questões da 1ª fase do Vestibular Unicamp (Conhecimentos Gerais; 90 questões até 2020, 72 depois; 4 alternativas a–d; duas colunas)
e lê o gabarito oficial da prova Q. Uso: python3 unicamp_gera.py <ano> ...   (PDFs em $UC/p<ano>.pdf e $UC/g<ano>.pdf; saída em $UC/out)
PDFs oficiais da Comvest: https://www.comvest.unicamp.br/vest<ano>/F1/f1<ano>Q_*.pdf (2027: F1_2027_Q_Y.pdf) e gabarito na página de provas/respostas esperadas de cada ano.
O gabarito traz 4 páginas (uma por par de provas) até 2023; só a primeira (prova Q) é lida. '*' = questão anulada (fica de fora)."""
import sys,os,re,json,subprocess
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','ita_ime'))
import ita_recorta as r
from PIL import Image
UC=os.environ.get('UC','/tmp/uc'); OUT=f'{UC}/out'; DPI=170
TOTAL={2019:90,2020:90}
def colunas(pg):
    W,H=pg['W'],pg['H']; mid=W/2; cols=[]
    for ci,(a,b) in enumerate([(0,mid),(mid,W)]):
        ls=[l for l in pg['lines'] if a<=l['x0']<b and 40<l["y0"]<H-34 and l['t'].strip()]
        cols.append(dict(ci=ci,x0=a,x1=b,ls=sorted(ls,key=lambda z:(z['y0'],z['x0']))))
    return cols
def marca(nl):
    m=re.fullmatch(r'QUESTAO\s+(\d{1,2})',nl)
    if m: return ('q',int(m.group(1)))
    m=re.fullmatch(r'QUESTOES\s+(\d{1,2})\s*(?:E|A|AO|,)\s*(\d{1,2})\.?',nl)
    if m: return ('s',(int(m.group(1)),int(m.group(2))))
    return None
def segmenta(pgs):
    Q={}; SH={}; cur=None; achou=False
    for pi,pg in enumerate(pgs):
        H=pg['H']; bot=H-34; mid=pg['W']/2
        if any(r.norm(l['t']).strip()=='RASCUNHO' for l in pg['lines']): continue
        # página com bloco em largura total (só a 2026, pág. 13): lê a página inteira de cima para baixo
        larga=any(l['x0']<mid-22 and l['x1']>mid+22 and l['t'].strip() and pi>1 for l in pg['lines'])
        if larga:
            ls=sorted([l for l in pg['lines'] if 40<l["y0"]<H-34 and l['t'].strip()],key=lambda z:(z['y0'],z['x0']))
            marks=[]
            for l in ls:
                if l['x0']>40 and not (mid-4<l['x0']<mid+40): continue
                mk=marca(r.norm(l['t']).strip())
                if mk: marks.append((mk[0],mk[1],l['y0']))
            first=marks[0][2] if marks else bot
            if cur is not None and first-3>47 and any(l['y1']<=first+1 for l in ls):
                seg=(pi,0,pg['W'],47,first-3)
                if cur[0]=='q': Q[cur[1]]['segs'].append(seg)
                else: SH[cur[1]]['segs'].append(seg)
            for k,mk in enumerate(marks):
                y0=mk[2]-3; y1=(marks[k+1][2]-3) if k+1<len(marks) else bot
                if mk[0]=='q':
                    if mk[1] in Q: cur=None; continue
                    achou=True; cur=('q',mk[1]); Q[mk[1]]=dict(segs=[(pi,0,pg['W'],y0,y1)],lines=[l['t'] for l in ls if y0<=l['y0']<y1])
            continue
        for col in colunas(pg):
            ls=col['ls']
            if not ls: continue
            marks=[]
            for l in ls:
                if l['x0']>col['x0']+40: continue
                mk=marca(r.norm(l['t']).strip())
                if mk: marks.append((mk[0],mk[1],l['y0']))
            first=marks[0][2] if marks else bot
            ate=[l for l in ls if l['y1']<=first+1]
            if achou and cur is not None and ate and first-3>47:
                seg=(pi,col['x0'],col['x1'],47,first-3)
                if cur[0]=='q': Q[cur[1]]['segs'].append(seg); Q[cur[1]]['lines']+=[l['t'] for l in ate]
                else: SH[cur[1]]['segs'].append(seg)
            for k,mk in enumerate(marks):
                nxt=marks[k+1][2] if k+1<len(marks) else bot
                y0=mk[2]-3; y1=nxt-3 if k+1<len(marks) else bot
                if mk[0]=='q':
                    n=mk[1]
                    if n in Q: cur=None; continue
                    achou=True; cur=('q',n)
                    Q[n]=dict(segs=[(pi,col['x0'],col['x1'],y0,y1)],lines=[l['t'] for l in ls if y0<=l['y0']<y1])
                else:
                    achou=True; cur=('s',mk[1]); SH[mk[1]]=dict(segs=[(pi,col['x0'],col['x1'],y0,y1)])
    return Q,SH
def corta(segs,imgs):
    k=DPI/72.0; parts=[]
    for (pi,xa,xb,y0,y1) in segs:
        im=imgs[pi]; x0=max(0,int((xa+(14 if xa==0 else 2))*k)); x1=min(im.width,int((xb-(2 if xa==0 else 14))*k))
        y0=max(0,int(y0*k)); y1=min(im.height,int(y1*k))
        if y1-y0<8: continue
        parts.append(r.trim(im.crop((x0,y0,x1,y1)),6))
    parts=[p for p in parts if p.width>8 and p.height>8]
    if not parts: return None
    w=max(p.width for p in parts); h=sum(p.height for p in parts)+8*(len(parts)-1)
    out=Image.new('RGB',(w,h),'white'); y=0
    for p in parts: out.paste(p,(0,y)); y+=p.height+8
    return out
def gabarito(pdf):
    t=subprocess.run(['pdftotext','-f','1','-l','1','-layout',pdf,'-'],capture_output=True,text=True).stdout
    g={}
    for n,l in re.findall(r'(?<!\d)(\d{1,2})\s+([A-E]|\*+|ANULAD\w*|Anulad\w*)(?![A-Za-z0-9])',t):
        g.setdefault(int(n),l if l in 'ABCDE' and len(l)==1 else None)
    return g
def ano_(ano):
    pdf=f'{UC}/p{ano}.pdf'; total=TOTAL.get(ano,72)
    pgs=r.paginas(pdf); Q,SH=segmenta(pgs); g=gabarito(f'{UC}/g{ano}.pdf')
    pags=set(s[0] for q in list(Q.values())+list(SH.values()) for s in q['segs']); imgs=r.renderiza(pdf,DPI,pags)
    os.makedirs(f'{OUT}/{ano}',exist_ok=True); recs=[]
    for n,q in sorted(Q.items()):
        im=corta(q['segs'],imgs)
        if im is None: continue
        if im.height>3200: print('  ALERTA recorte muito alto',ano,n,im.height); im=im.crop((0,0,im.width,3200))
        if im.width>1000: im=im.resize((1000,int(im.height*1000/im.width)),Image.LANCZOS)
        im.save(f'{OUT}/{ano}/{n}.webp',quality=80,method=6)
        sh=[k for k in SH if k[0]<=n<=k[1]]
        recs.append(dict(ano=ano,n=n,g=g.get(n),txt=' '.join(q['lines']),sh=sh))
    for k,s in SH.items():
        im=corta(s['segs'],imgs)
        if im is None: continue
        if im.width>1000: im=im.resize((1000,int(im.height*1000/im.width)),Image.LANCZOS)
        im.save(f'{OUT}/{ano}/texto-{k[0]}-{k[1]}.webp',quality=80,method=6)
    json.dump(recs,open(f'{OUT}/unicamp_{ano}.json','w'),ensure_ascii=False)
    falta=[n for n in range(1,total+1) if n not in Q]; sg=[n for n in Q if g.get(n) is None]
    print(ano,'questões',len(Q),'faltam',falta,'sem gabarito/anuladas',sg,'textos',sorted(SH),'extra',[n for n in Q if n>total],flush=True)
if __name__=='__main__':
    for a in sys.argv[1:]: ano_(int(a))
