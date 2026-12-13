import sys,os,json,re
import ita_recorta as r
R=r.R; OUT=f'{R}/out/ita'; os.makedirs(OUT,exist_ok=True)
DPI=170
def salva(im,path,maxw=1100):
    os.makedirs(os.path.dirname(path),exist_ok=True)
    if im.width>maxw: im=im.resize((maxw,int(im.height*maxw/im.width)),r.Image.LANCZOS)
    im.save(path,quality=80,method=6)
def ano_(ano):
    r.ANO[0]=ano; pdf=f'{R}/ita/fase1_{ano}.pdf'; pgs=r.paginas(pdf); Q,AP,SH=r.segmentos(pgs); g=r.gabarito(f'{R}/ita/gabarito_{ano}.pdf')
    pags=set(p for q in Q.values() for (p,_,_) in q['segs'])|set(p for v in AP.values() for (p,_,_) in v)|set(p for v in SH.values() for (p,_,_) in v)
    imgs=r.renderiza(pdf,DPI,pags); recs=[]
    for m,segs in AP.items():
        if segs:
            im=r.monta(segs,imgs,pgs,DPI)
            if im: salva(im,f'{OUT}/{ano}/apoio-{m}.webp')
    for k,segs in SH.items():
        im=r.monta(segs,imgs,pgs,DPI)
        if im: salva(im,f'{OUT}/{ano}/texto-{k[0]}-{k[1]}.webp')
    for n,q in sorted(Q.items()):
        im=r.monta(q['segs'],imgs,pgs,DPI)
        if im is None: print('SEM IMAGEM',ano,n); continue
        salva(im,f'{OUT}/{ano}/{n}.webp')
        recs.append(dict(ano=ano,n=n,m=q['m'],g=g.get(n),sh=q['sh'],apoio=bool(AP.get(q['m'])),txt=' '.join(q['lines'])))
    json.dump(recs,open(f'{R}/out/ita_{ano}.json','w'),ensure_ascii=False)
    print(ano,len(recs),'imagens')
if __name__=='__main__':
    for a in sys.argv[1:]: ano_(int(a))
