import json, sys, time
from pathlib import Path
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import coletar as c
dominios=["correiodecarajas.com.br","debatecarajas.com.br","zedudu.com.br","carajasojornal.com.br","portalcanaa.com.br"]
base=json.loads(Path("dados/clipping.json").read_text(encoding="utf-8"))
out=[]
for dom in dominios:
    itens=[r for r in base if r.get("dominio")==dom and not r.get("descartada") and "unifesspa" in c.norm(r["titulo"])]
    itens=sorted(itens,key=lambda r:r["data"])
    amostra=[itens[i] for i in sorted(set(round(k*(len(itens)-1)/7) for k in range(8)))] if itens else []
    for r in amostra:
        leitura=c.ler_artigo(r["link"],r["titulo"])
        item={"dominio":dom,"titulo":r["titulo"],"link":r["link"],"leitura":leitura}
        out.append(item)
        print(dom,leitura.get("diagnostico_leitura"),leitura.get("m"),flush=True)
        time.sleep(2)
    print(dom,dict(Counter(x["leitura"].get("diagnostico_leitura") for x in out if x["dominio"]==dom)),flush=True)
Path("diagnostico-portais.json").write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding="utf-8")
