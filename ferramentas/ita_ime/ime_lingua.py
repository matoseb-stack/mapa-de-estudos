"""IME: questões objetivas de Português (1–20) e Inglês (21–40) dos PDFs do Eu Militar.
Uso: IME=/pasta/com/ime<ano>.pdf python3 ime_lingua.py 2022 2023 ...   (aceita ime<ano>.pdf ou ime-<ano>.pdf)
Gera out/imel/<ano>/<n>.webp, out/imel/<ano>/lt<k>.webp (textos de apoio) e out/imel_<ano>.json.
Cada questão fica numa caixa "Nª QUESTÃO  Valor: 0,5"; "Texto N"/"Text N" abre um texto de apoio que vale até o próximo.
As questões 21–28 de Inglês (cloze) são uma tabela de 8 células com o número em cada célula: recortadas por coluna."""
import sys,os,re,json,subprocess
import ita_recorta as r
from PIL import Image
R=r.R; OUT=f'{R}/out/imel'; DPI=170
IME=os.environ.get('IME',f'{R}/ime')
def pdf_de(ano):
    for n in (f'ime{ano}.pdf',f'ime-{ano}.pdf',f'eumilitar-ime-{ano}.pdf'):
        p=f'{IME}/{n}'
        if os.path.exists(p): return p
    raise SystemExit(f'sem PDF do IME {ano} em {IME}')
def textos_paginas(pdf):
    t=subprocess.run(['pdftotext','-layout',pdf,'-'],capture_output=True,text=True).stdout.split('\f')
    return t
OVR={2021:(44,60),2026:(44,67)}   # PDFs escaneados (sem camada de texto): início do caderno e página do gabarito, 0-based, vão por OCR
def faixa(t,ano=0):
    if ano in OVR: return OVR[ano]
    """primeira página 'Texto 1' (início do caderno de Português) até a página anterior ao gabarito de Português/Inglês"""
    ini=next((i for i,p in enumerate(t) if re.search(r'^\s*Texto 1\s*$',p,re.M) and re.search(r'Valor:\s*0[,.]5',''.join(t[i:i+6]))),None)
    if ini is None: return None,0
    gab=[i for i,p in enumerate(t) if i>ini+3 and re.search(r'GABARITO',p.upper()) and re.search(r'PORTUGU|INGL',p.upper()) and len(re.findall(r'(?<!\d)\d{1,2}\s+[A-E](?=\s|$)',p))>=30]
    return ini,(gab[0] if gab else len(t)-1)
GAB_IMG={2024:'BEAEBECCDDDCABECDCBE'+'EBADCAEBAACDCDCDCDCB'}   # o gabarito de 2024 é uma imagem (página 65); letras conferidas a olho
def gabarito(t,gi,ano=0):
    g={}; an=[]
    if ano in GAB_IMG: return {i+1:l for i,l in enumerate(GAB_IMG[ano])},[]
    txt=t[gi]
    for n,l in re.findall(r'(?<!\d)(\d{1,2})\s+([A-E])(?=\s|$)',txt):
        if 1<=int(n)<=40: g.setdefault(int(n),l)
    for n in re.findall(r'(?<!\d)(\d{1,2})\s+(?:ANULAD|Anulad)',txt): an.append(int(n))
    return g,an
def blocos(pgs,a,b):
    """lista ordenada de blocos: ('q',n,segs,lines) | ('t',k,segs,lines)"""
    B=[]; cur=None
    for pi in range(a,b):
        pg=pgs[pi]; H=pg['H']; W=pg['W']
        ls=[l for l in pg['lines'] if not (re.fullmatch(r'\d{1,3}',l['t']) and l['y0']>H*0.9)]
        if not ls: continue
        top=min(min(l['y0'] for l in ls),H*0.06); bot=max(max(l['y1'] for l in ls),H*0.93)
        # novo caderno (capa com "CONCURSO DE ADMISSÃO"): fecha o bloco aberto e ignora a capa
        capa=[l for l in ls if r.norm(l['t']).startswith('CONCURSO DE ADMISSAO')]
        if capa: cur=None
        marks=[]
        for l in ls:
            nl=r.norm(l['t'])
            if l.get('ws'):          # linha lida por OCR com várias células "21º QUESTÃO 22º QUESTÃO ...": separa pelas palavras
                ws=l['ws']; cel=[(x,int(re.match(r'\d{1,2}',w).group(0))) for (x,w),(_,w2) in zip(ws,ws[1:]) if re.fullmatch(r'\d{1,2}\s*[ªº°]?',w) and r.norm(w2).startswith('QUEST') and 1<=int(re.match(r'\d{1,2}',w).group(0))<=40]
                if len(cel)>=2:
                    for x,n in cel: marks.append(dict(k='q',n=n,y=l['y0'],x=x,x1=x+80))
                    continue
            m=re.match(r'^(\d{1,2})\s*[ªº°A]?\s*QUESTAO\b',nl)
            if m and 1<=int(m.group(1))<=40: marks.append(dict(k='q',n=int(m.group(1)),y=l['y0'],x=l['x0'],x1=l['x1'])); continue
            m=re.match(r'^TEXT[O]?\s*(\d+|[IVX]+)\s*$',nl)
            if m and (l['x1']-l['x0'])<200:
                y=l['y0']
                ban=[z for z in ls if re.match(r'^PARA AS QUESTOES',r.norm(z['t'])) and 0<y-z['y0']<70]
                if ban: y=min(z['y0'] for z in ban)
                marks.append(dict(k='t',n=m.group(1),y=y,x=l['x0'],novo=bool(ban))); continue
        marks.sort(key=lambda z:(z['y'],z['x']))
        # células na mesma linha (tabela de múltipla escolha do cloze): várias marcas 'q' com y parecido
        linhas=[]
        for mk in marks:
            if mk['k']=='q' and linhas and linhas[-1][0]['k']=='q' and abs(linhas[-1][0]['y']-mk['y'])<4: linhas[-1].append(mk)
            else: linhas.append([mk])
        first=linhas[0][0]['y'] if linhas else bot+4
        above=[l for l in ls if l['y1']<=first-2 and not capa]
        if above and cur is not None: cur['segs'].append((pi,top-3,first-3,None)); cur['lines']+=[l['t'] for l in above]
        for li,grp in enumerate(linhas):
            nxt=linhas[li+1][0]['y'] if li+1<len(linhas) else bot+4
            if len(grp)>1:                          # linha de células
                cur=None
                grp.sort(key=lambda z:z['x'])
                for ci,mk in enumerate(grp):
                    x0=max(0,mk['x']-5); x1=(grp[ci+1]['x']-5) if ci+1<len(grp) else W-18
                    lines=[l['t'] for l in ls if mk['y']-3<=l['y0']<nxt-3 and l['x0']>=x0-2 and l['x0']<x1-2]
                    B.append(dict(k='q',n=mk['n'],segs=[(pi,mk['y']-3,nxt-3,(x0,x1))],lines=lines,pi=pi))
                continue
            mk=grp[0]
            cur=dict(k=mk['k'],n=mk['n'],novo=mk.get('novo',False),segs=[(pi,mk['y']-3,nxt-3,None)],lines=[l['t'] for l in ls if mk['y']-3<=l['y0']<nxt-3],pi=pi)
            B.append(cur)
    return B
def monta(segs,imgs):
    k=DPI/72.0; parts=[]
    for (pi,y0,y1,xr) in segs:
        im=imgs[pi]; y0=max(0,int(y0*k)); y1=min(im.height,int(y1*k))
        if y1-y0<6: continue
        xa,xb=(int(18*k),im.width-int(18*k)) if xr is None else (max(0,int(xr[0]*k)),min(im.width,int(xr[1]*k)))
        parts.append(r.trim(im.crop((xa,y0,xb,y1)),6))
    if not parts: return None
    w=max(p.width for p in parts); h=sum(p.height for p in parts)+8*(len(parts)-1)
    out=Image.new('RGB',(w,h),'white'); y=0
    for p in parts: out.paste(p,(0,y)); y+=p.height+8
    return out
def salva(im,p):
    if im.width>1000: im=im.resize((1000,int(im.height*1000/im.width)),Image.LANCZOS)
    os.makedirs(os.path.dirname(p),exist_ok=True); im.save(p,quality=68,method=6)
def ano_(ano):
    pdf=pdf_de(ano); t=textos_paginas(pdf); ini,gi=faixa(t,ano)
    if ini is None: print(ano,'não achei o início do caderno'); return
    pgs=r.paginas(pdf,(ini+1,gi)); print(ano,'OCR' if any(pg.get('ocr') for pg in pgs) else 'texto')
    B=blocos(pgs,ini,gi); g,an=gabarito(t,gi,ano)
    pags=set(p for b in B for (p,_,_,_) in b['segs']); imgs=r.renderiza(pdf,DPI,pags)
    # textos de apoio
    textos=[]; recs=[]; ntx=0; grp=0; ult='q'
    for b in B:
        if b['k']=='t':
            im=monta(b['segs'],imgs)
            if im is None: continue
            if ult=='q' or b.get('novo'): grp+=1            # textos seguidos (sem questão no meio) formam um grupo
            ult='t'; ntx+=1; f=f'lt{ntx}'; salva(im,f'{OUT}/{ano}/{f}.webp')
            textos.append(dict(num=str(b['n']),file=f,grp=grp,sec='ing' if any(q['n']>20 for q in recs) else 'por'))
        elif b['k']=='q':
            n=b['n']
            if any(q['n']==n for q in recs): continue
            im=monta(b['segs'],imgs)
            if im is None: continue
            ult='q'; salva(im,f'{OUT}/{ano}/{n}.webp')
            txt=' '.join(b['lines']); sec='por' if n<=20 else 'ing'; ap=[]
            cita=[]
            for m in re.finditer(r'\b(?:textos?|text)\s+((?:\d+|[IVX]+)(?:\s*(?:,|e|ou|a|and|or)\s*(?:\d+|[IVX]+))*)',txt,re.I):
                for nu in re.findall(r'\d+|[IVX]+',m.group(1)):
                    cita.append({'I':'1','II':'2','III':'3','IV':'4','V':'5'}.get(nu.upper(),nu))
            for nu in cita:
                for tx in reversed(textos):
                    if tx['num']==nu and tx['sec']==sec and tx['file'] not in ap: ap.append(tx['file']); break
            if not ap and textos: ap=[tx['file'] for tx in textos if tx['grp']==textos[-1]['grp']]
            ap.sort(key=lambda f:int(f[2:]))
            recs.append(dict(ano=ano,n=n,m=sec,g=g.get(n),txt=txt,ap=ap))
    usados={f for q in recs for f in q['ap']}                  # textos que ninguém usa (coletânea da redação) saem
    for tx in textos:
        if tx['file'] not in usados:
            try: os.remove(f'{OUT}/{ano}/{tx["file"]}.webp')
            except OSError: pass
    json.dump(recs,open(f'{R}/out/imel_{ano}.json','w'),ensure_ascii=False)
    falta=[n for n in range(1,41) if n not in {q['n'] for q in recs}]; sg=[q['n'] for q in recs if not q['g']]
    print(ano,'páginas',ini+1,'a',gi,'| questões',len(recs),'textos',ntx,'| faltam',falta,'| sem gabarito',sg,'| anuladas',an,'| gab',len(g))
if __name__=='__main__':
    for a in sys.argv[1:]: ano_(int(a))
