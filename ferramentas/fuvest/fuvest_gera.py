"""Recorta as questões da 1ª fase da Fuvest (PDF de duas colunas, 90 questões) e lê o gabarito.
Uso: python3 fuvest_gera.py <ano> ...   (PDFs em $FV/p<ano>.pdf e $FV/g<ano>.pdf; saída em $FV/out)
PDFs de prova e gabarito: espelho do Etapa Resolve (etaparesolve.etapa.com.br/fuvest/<ano>/...), cópia fiel dos arquivos da Fuvest."""
import sys,os,re,json,subprocess
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','ita_ime'))
import ita_recorta as r
from PIL import Image
FV=os.environ.get('FV','/tmp/fv'); OUT=f'{FV}/out'; DPI=170
TOTAL={2027:80}
def colunas(pg):
    W,H=pg['W'],pg['H']; mid=W/2
    cols=[]
    for ci,(a,b) in enumerate([(0,mid),(mid,W)]):
        ls=[l for l in pg['lines'] if a<=(l['x0'] if ci==0 else l['x0'])<b and 28<l['y0']<H-34 and not l['t'].startswith('Concurso Vestibular')]
        cols.append(dict(ci=ci,x0=a,x1=b,ls=sorted(ls,key=lambda z:(z['y0'],z['x0']))))
    return cols
def faixa_txt(nl):
    m=re.match(r'^TEXTOS?\s+PARA\s+(?:AS\s+)?QUESTO?ES?\s+(\d{1,2})\s*(?:E|A|AO|,)\s*(\d{1,2})',nl)
    if m: return (int(m.group(1)),int(m.group(2)))
    m=re.match(r'^TEXTOS?\s+PARA\s+(?:A\s+)?QUESTAO\s+(\d{1,2})',nl)
    return (int(m.group(1)),int(m.group(1))) if m else None
OCR_ANOS={2021}
def mistura_ocr(pdf,pgs):
    for pi,pg in enumerate(pgs):
        nat=[l for l in pg['lines'] if re.fullmatch(r'\d{2}',l['t'].strip())]
        oc=[l for l in r.ocr_linhas(pdf,pi,pg['W'],pg['H']) if not re.fullmatch(r'\d{1,2}',l['t'].strip())]
        pg['lines']=sorted(nat+oc,key=lambda z:(z['y0'],z['x0']))
    return pgs
def segmenta(pgs,total):
    Q={}; SH={}; cur=None; prox=1
    for pi,pg in enumerate(pgs):
        H=pg['H']
        for col in colunas(pg):
            ls=col['ls']
            if not ls: continue
            top=28; bot=H-34
            marks=[]
            for l in ls:
                t=l['t'].strip()
                if re.fullmatch(r'\d{2}\s*[}{]?',t) and int(t.strip(' {}'))==prox and l['x0']<col['x0']+40: marks.append(('q',prox,l['y0'])); prox+=1; continue
                ft=faixa_txt(r.norm(t))
                if ft and cur is not None or ft and prox==1: marks.append(('s',ft,l['y0']))
            marks.sort(key=lambda z:z[2])
            first=marks[0][2] if marks else bot
            above=[l for l in ls if l['y1']<=first+1]
            seg=(pi,col['x0'],col['x1'],top,first-3)
            if isinstance(cur,tuple) and cur[0]=='s' and first-3>top+2: SH[cur[1]]['segs'].append(seg)
            elif isinstance(cur,int) and cur in Q and first-3>top+2 and not Q[cur]['fim'] and above:
                Q[cur]['segs'].append(seg); Q[cur]['lines']+=[l['t'] for l in above]
            elif isinstance(cur,int) and cur in Q and not marks and False: pass
            for k,mk in enumerate(marks):
                nxt=marks[k+1][2] if k+1<len(marks) else bot
                y0=mk[2]-3; y1=nxt-3 if k+1<len(marks) else bot
                if mk[0]=='q':
                    n=mk[1]; cur=n
                    Q[n]=dict(segs=[(pi,col['x0'],col['x1'],y0,y1)],lines=[l['t'] for l in ls if y0<=l['y0']<y1],fim=False)
                else:
                    cur=('s',mk[1]); SH[mk[1]]=dict(segs=[(pi,col['x0'],col['x1'],y0,y1)])
            # a questão está completa quando já tem a alternativa (E)
            if isinstance(cur,int) and cur in Q and any(re.match(r'^\(E\)',t) for t in Q[cur]['lines']): Q[cur]['fim']=True
    # última questão em largura total (2021): o número fica na coluna esquerda, abaixo da 88, e o bloco ocupa a página inteira
    if total not in Q:
        for pi,pg in enumerate(pgs):
            for l in pg['lines']:
                if re.fullmatch(str(total),l['t'].strip()) and l['x0']<40 and l['y0']>pg['H']*0.5:
                    Q[total]=dict(segs=[(pi,0,pg['W'],l['y0']-3,pg['H']-58)],lines=[x['t'] for x in pg['lines'] if x['y0']>=l['y0']-3 and x['y1']<pg['H']-58],fim=True)
    return Q,SH
def corta(segs,imgs):
    k=DPI/72.0; parts=[]
    for (pi,xa,xb,y0,y1) in segs:
        im=imgs[pi]; x0=max(0,int((xa+(14 if xa==0 else 2))*k)); x1=min(im.width,int((xb-(2 if xa==0 and xb<400 else 14))*k))
        y0=max(0,int(y0*k)); y1=min(im.height,int(y1*k))
        if y1-y0<8: continue
        parts.append(r.trim(im.crop((x0,y0,x1,y1)),6))
    if not parts: return None
    w=max(p.width for p in parts); h=sum(p.height for p in parts)+8*(len(parts)-1)
    out=Image.new('RGB',(w,h),'white'); y=0
    for p in parts: out.paste(p,(0,y)); y+=p.height+8
    return out
def gabarito(pdf):
    t=subprocess.run(['pdftotext','-layout',pdf,'-'],capture_output=True,text=True).stdout
    g={}; anul=[]
    for ln in t.splitlines():
        m=re.match(r'^\s*(\d{1,2})\s+([A-E]|[Aa]nulad\w*|\*+)\s+(\d{1,2})\s+([A-E]|[Aa]nulad\w*|\*+)',ln)
        if m:
            for n,l in ((m.group(1),m.group(2)),(m.group(3),m.group(4))):
                if n and int(n) not in g: g[int(n)]=l if len(l)==1 and l in 'ABCDE' else None
    return g
def ano_(ano):
    pdf=f'{FV}/p{ano}.pdf'; total=TOTAL.get(ano,90)
    pgs=r.paginas(pdf)
    if ano in OCR_ANOS: pgs=mistura_ocr(pdf,pgs)
    Q,SH=segmenta(pgs,total); g=gabarito(f'{FV}/g{ano}.pdf')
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
    json.dump(recs,open(f'{OUT}/fuvest_{ano}.json','w'),ensure_ascii=False)
    falta=[n for n in range(1,total+1) if n not in Q]; sg=[n for n in Q if g.get(n) is None]
    print(ano,'questões',len(Q),'faltam',falta,'sem gabarito/anuladas',sg,'textos',sorted(SH),flush=True)
if __name__=='__main__':
    for a in sys.argv[1:]: ano_(int(a))
