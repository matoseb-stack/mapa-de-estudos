"""Acrescenta Português (1–20) e Inglês (21–40) do IME ao banco (questoes/ime-linguagens.json), sem apagar Mat/Fís/Quí.
Número exibido = n + 40 (Mat 1–15, Fís 16–30, Quí 31–40, Port. 41–60, Ing. 61–80); imagens em questoes/ime/<ano>/l<n>.webp e lt<k>.webp.
Depois: atualizar QB_INDICE_IME no index.html (este script faz), rodar provas_dados.py e resumo.py."""
import json,glob,os,re,shutil,collections
import monta_banco as mb
R=mb.R; REPO=mb.REPO
def main():
    itens=[]
    for f in sorted(glob.glob(R+'/out/imel_20*.json')):
        for q in json.load(open(f)):
            g=q['g']
            if not g or g.startswith('('): continue          # anuladas ficam de fora
            q['r']='ABCDE'.index(g); q['txt']=mb.limpa(re.sub(r'^\s*\d{1,2}\s*[ªº°]?\s*QUEST[ÃA]O\s*(?:Valor:\s*[\d,]+)?\s*','',q['txt'],flags=re.I)); q['tk']=mb.toks(q['txt']); itens.append(q)
    mb.classifica(itens,mb.banco())
    L=[]
    for q in itens:
        a=q['ano']; n=q['n']; base=f'questoes/ime/{a}'; N=n+40
        c=[f'![Texto de apoio]({base}/{ap}.webp)' for ap in q['ap']]+[f'![Questão {N}]({base}/l{n}.webp)']
        L.append(dict(id=f'ime{a}-{N}',p='ime',ano=a,n=N,dia=1,m=q['m'],t=q['t'],c='\n\n'.join(c),i='',a=[['',''] for _ in range(5)],r=q['r'],d=0,x=0,b=q['txt'],o=f'{base}/l{n}.webp'))
        os.makedirs(f'{REPO}/{base}',exist_ok=True)
        shutil.copy(f'{R}/out/imel/{a}/{n}.webp',f'{REPO}/{base}/l{n}.webp')
        for ap in q['ap']:
            dst=f'{REPO}/{base}/{ap}.webp'
            if not os.path.exists(dst): shutil.copy(f'{R}/out/imel/{a}/{ap}.webp',dst)
    L.sort(key=lambda r:(r['ano'],r['n']))
    json.dump(L,open(f'{REPO}/questoes/ime-linguagens.json','w'),ensure_ascii=False,separators=(',',':'))
    ip=f'{REPO}/questoes/indice-ime.json'; ind=json.load(open(ip))
    cnt=collections.Counter((r['m'],r['t']) for r in L)
    ind['areas']['linguagens']={'n':len(L),'topicos':[[m,t,n] for (m,t),n in sorted(cnt.items())]}
    ind['fonte']='IME (Instituto Militar de Engenharia) — prova objetiva de Matemática, Física e Química e as 40 questões de Português e Inglês do concurso do CFG, com gabaritos oficiais (cópia íntegra do Eu Militar); questões anuladas ficaram de fora'
    json.dump(ind,open(ip,'w'),ensure_ascii=False,separators=(',',':'))
    h=open(f'{REPO}/index.html').read()
    novo='const QB_INDICE_IME='+json.dumps(ind,ensure_ascii=False,separators=(',',':'))+';'
    h2=re.sub(r'^const QB_INDICE_IME=\{.*\};$',lambda m:novo,h,count=1,flags=re.M)
    assert h2!=h; open(f'{REPO}/index.html','w').write(h2)
    print(len(L),'questões de língua;',collections.Counter(r['m'] for r in L),'anos',sorted({r['ano'] for r in L}))
if __name__=='__main__': main()
