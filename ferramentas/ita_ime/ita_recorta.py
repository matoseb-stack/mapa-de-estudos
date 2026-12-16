import re,subprocess,sys,os,json,unicodedata,html
from PIL import Image
R=os.path.dirname(os.path.abspath(__file__))
def norm(s): return ''.join(c for c in unicodedata.normalize('NFD',s) if unicodedata.category(c)!='Mn').upper().strip()
SUBJ={"FISICA":"fis","PORTUGUES":"por","INGLES":"ing","MATEMATICA":"mat","QUIMICA":"qui"}
def paginas(pdf,rng=None):
    out=pdf+'.bbox.html'
    subprocess.run(['pdftotext','-bbox-layout',pdf,out],check=True)
    h=open(out,errors='ignore').read()
    pgs=[]
    for pm in re.finditer(r'<page width="([\d.]+)" height="([\d.]+)">(.*?)</page>',h,re.S):
        W,H=float(pm.group(1)),float(pm.group(2)); ls=[]
        for l in re.finditer(r'<line xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</line>',pm.group(3),re.S):
            t=html.unescape(' '.join(re.findall(r'>([^<]*)</word>',l.group(5)))).strip()
            ls.append(dict(x0=float(l.group(1)),y0=float(l.group(2)),x1=float(l.group(3)),y1=float(l.group(4)),t=t))
        pgs.append(dict(W=W,H=H,lines=sorted(ls,key=lambda z:(z['y0'],z['x0']))))
    for pi,pg in enumerate(pgs):
        if not pg['lines'] and (rng is None or rng[0]<=pi+1<=rng[1]): pg['lines']=ocr_linhas(pdf,pi,pg['W'],pg['H']); pg['ocr']=True
    return pgs
def ocr_linhas(pdf,pi,W,H,dpi=200):
    d=os.path.join(os.path.dirname(pdf),'ocr_'+os.path.basename(pdf)[:-4]); os.makedirs(d,exist_ok=True)
    f=f'{d}/p{pi+1}.png'
    if not os.path.exists(f): subprocess.run(['pdftoppm','-r',str(dpi),'-f',str(pi+1),'-l',str(pi+1),'-png','-singlefile',pdf,f[:-4]],check=True,stderr=subprocess.DEVNULL)
    t=f'{d}/p{pi+1}.tsv'
    if not os.path.exists(t):
        r=subprocess.run(['tesseract',f,'-','-l','por','--psm','4','tsv'],capture_output=True,text=True); open(t,'w').write(r.stdout)
    k=72.0/dpi; ls={}
    for row in open(t).read().splitlines()[1:]:
        c=row.split('\t')
        if len(c)<12 or c[0]!='5' or not c[11].strip(): continue
        key=(c[2],c[3],c[4]); x0,y0,w,h=int(c[6]),int(c[7]),int(c[8]),int(c[9])
        l=ls.setdefault(key,dict(x0=x0*k,y0=y0*k,x1=(x0+w)*k,y1=(y0+h)*k,w=[]))
        l['x0']=min(l['x0'],x0*k); l['y0']=min(l['y0'],y0*k); l['x1']=max(l['x1'],(x0+w)*k); l['y1']=max(l['y1'],(y0+h)*k); l['w'].append((x0,c[11]))
    out=[]
    for l in ls.values():
        l['ws']=[(x*k,w) for x,w in sorted(l['w'])]; l['t']=' '.join(w for _,w in sorted(l['w'])); del l['w']; out.append(l)
    return sorted(out,key=lambda z:(z['y0'],z['x0']))
def segmentos(pgs):
    """devolve {n:{'segs':[(pag,y0,y1)],'m':mat,'txt':...}}, apoio:{mat:[segs]}"""
    Q={}; AP={}; cur=None; subj=None; apo=None; SH={}
    for pi,pg in enumerate(pgs):
        H=pg['H']
        ls=[l for l in pg['lines'] if not (re.fullmatch(r'\d{1,3}',l['t']) and l['y0']>H*0.88)]
        if not ls: continue
        top=min(min(l['y0'] for l in ls),H*0.06); bot=max(max(l['y1'] for l in ls),H*0.93)
        marks=[]
        for l in ls:
            nl=norm(l['t']); m=re.match(r'^QUESTAO\s+(\d+)\s*[\.\)]',nl)
            if not m and re.fullmatch(r'QUESTAO',nl):   # o número caiu em outra linha (raiz quadrada, fração...)
                for l2 in ls:
                    if l2 is not l and abs(l2['y0']-l['y0'])<22 and l2['x0']>l['x0']-4:
                        m2=re.search(r'(\d{1,2})\s*[\.\)]',norm(l2['t'])[:14])
                        if m2: m=m2; break
            if m: marks.append(('q',int(m.group(1)),l['y0'])); continue
            ms=re.search(r'QUESTOES\s+(?:DE\s+)?(\d{1,2})\s+(?:A|AO|ATE|E)\s+(\d{1,2})',nl)
            if ms and not nl.startswith('QUESTAO ') and int(ms.group(2))>int(ms.group(1)) and l['x0']<120: marks.append(('s',(int(ms.group(1)),int(ms.group(2))),l['y0'])); continue
            n=norm(l['t'])
            if n in SUBJ and (l['x1']-l['x0'])<260: marks.append(('h',SUBJ[n],l['y0'],l['y1']))
        marks.sort(key=lambda z:z[2])
        first=marks[0][2] if marks else bot+4
        # continuação da questão aberta no topo desta página
        above=[l for l in ls if l['y1']<=first-2]
        if above and isinstance(cur,tuple):
            SH[cur[1]].append((pi,top-3,first-3))
        elif above and (cur is not None) :
            Q[cur]['segs'].append((pi,top-3,first-3)); Q[cur]['lines']+=[l['t'] for l in above]
        elif above and apo is not None:
            AP[apo].append((pi,top-3,first-3))
        for k,mk in enumerate(marks):
            nxt=marks[k+1][2] if k+1<len(marks) else bot+4
            if mk[0]=='s':
                key=mk[1]; SH[key]=[(pi,mk[2]-3,nxt-3)]; cur=('s',key); apo=None
            elif mk[0]=='q':
                n=mk[1]; cur=n; apo=None
                Q[n]=dict(segs=[(pi,mk[2]-3,nxt-3)],m=subj,lines=[l['t'] for l in ls if mk[2]-3<=l['y0']<nxt-3])
            else:
                subj=mk[1]; cur=None; apo=subj; AP.setdefault(subj,[])
                if nxt-mk[3]>12 and any(mk[3]-1<=l['y0']<nxt-3 for l in ls): AP[subj].append((pi,mk[3]+1,nxt-3))
    FAIXAS={2020:[(1,15,'fis'),(16,30,'por'),(31,40,'ing'),(41,55,'mat'),(56,70,'qui')]}
    for a,b,mm in FAIXAS.get(ANO[0],[]):
        for n in range(a,b+1):
            if n in Q: Q[n]['m']=mm
    for n,q in Q.items():
        q['sh']=[k for k in SH if k[0]<=n<=k[1]]
    return Q,AP,SH
ANO=[0]
def renderiza(pdf,dpi,pags):
    d=os.path.join(os.path.dirname(pdf),'r_'+os.path.basename(pdf)[:-4]); os.makedirs(d,exist_ok=True)
    out={}
    for p in sorted(set(pags)):
        f=f'{d}/p{p+1}.png'
        if not os.path.exists(f): subprocess.run(['pdftoppm','-r',str(dpi),'-f',str(p+1),'-l',str(p+1),'-png','-singlefile',pdf,f[:-4]],check=True)
        out[p]=Image.open(f).convert('RGB')
    return out
def trim(im,pad=10):
    from PIL import ImageChops
    bg=Image.new('RGB',im.size,'white'); bb=ImageChops.difference(im,bg).convert('L').point(lambda v:255 if v>18 else 0).getbbox()
    if not bb: return im
    return im.crop((max(0,bb[0]-pad),max(0,bb[1]-pad),min(im.width,bb[2]+pad),min(im.height,bb[3]+pad)))
def monta(segs,imgs,pgs,dpi):
    k=dpi/72.0; parts=[]
    for (pi,y0,y1) in segs:
        im=imgs[pi]; y0=max(0,int(y0*k)); y1=min(im.height,int(y1*k))
        if y1-y0<6: continue
        parts.append(trim(im.crop((int(18*k),y0,im.width-int(18*k),y1)),6))
    if not parts: return None
    w=max(p.width for p in parts); h=sum(p.height for p in parts)+8*(len(parts)-1)
    out=Image.new('RGB',(w,h),'white'); y=0
    for p in parts: out.paste(p,(0,y)); y+=p.height+8
    return out
def gabarito(pdf):
    t=subprocess.run(['pdftotext','-layout',pdf,'-'],capture_output=True,text=True).stdout
    g={}
    for n,l in re.findall(r'\b(\d{1,2})\s+([A-E]|\(\*+\))(?=\s|$)',t): g.setdefault(int(n),l)
    return g
if __name__=='__main__':
    ano=int(sys.argv[1]); ANO[0]=ano; pdf=f'{R}/ita/fase1_{ano}.pdf'; dpi=170
    pgs=paginas(pdf); Q,AP,SH=segmentos(pgs)
    g=gabarito(f'{R}/ita/gabarito_{ano}.pdf')
    por={}
    for n,q in Q.items(): por.setdefault(q['m'],[]).append(n)
    print(ano,'questões',len(Q),{k:(min(v),max(v),len(v)) for k,v in por.items()},'gab',len(g),'apoio',{k:len(v) for k,v in AP.items()},'textos',sorted(SH))
    miss=[n for n in Q if n not in g]; print(' sem gabarito:',miss,' anuladas:',[n for n,l in g.items() if l.startswith('(')])
