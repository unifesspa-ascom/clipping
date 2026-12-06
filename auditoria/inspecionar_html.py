import json, re, sys, time
from pathlib import Path
from collections import Counter
from html.parser import HTMLParser
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import coletar as c

class Estrutura(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags=Counter()
        self.classes=Counter()
        self.metadados=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        self.tags[tag]+=1
        if tag in ("div","section","article","main","p"):
            for k in ("class","id","itemprop"):
                for v in (a.get(k) or "").split():
                    self.classes[(tag,k,v)]+=1
        if tag=="meta" and (a.get("property") or a.get("name") or a.get("itemprop")):
            self.metadados.append(a.get("property") or a.get("name") or a.get("itemprop"))

class Rastro(c.ExtratorEditorial):
    def __init__(self):
        super().__init__()
        self.atributos=[]
        self.achados=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if "entry-content" in (a.get("class") or "").split():
            self.achados.append({"ancestrais":[{"tag":t,"bloqueado":b,"classe":v} for (t,b,_),v in zip(self.pilha,self.atributos)],"alvo":a.get("class")})
        n=len(self.pilha)
        super().handle_starttag(tag,attrs)
        if len(self.pilha)>n:
            self.atributos.append((a.get("class") or "")+" "+(a.get("id") or "")+" "+(a.get("aria-label") or "")+" aria-hidden="+str(a.get("aria-hidden")))
    def handle_endtag(self,tag):
        super().handle_endtag(tag)
        self.atributos=self.atributos[:len(self.pilha)]

base=json.loads(Path("dados/clipping.json").read_text(encoding="utf-8"))
dominios=["correiodecarajas.com.br"]
out=[]
for dom in dominios:
    itens=[r for r in base if r.get("dominio")==dom and not r.get("descartada") and "unifesspa" in c.norm(r["titulo"]) and c.dominio_de(r["link"])==dom]
    for r in itens[:2]:
        try:
            pag=c.baixar(r["link"]).decode("utf-8","replace")
            p=Estrutura()
            p.feed(pag)
            corpo,confirmado=c.extrair_editorial(pag)
            rast=Rastro()
            rast.feed(pag)
            print("RASTRO",json.dumps(rast.achados,ensure_ascii=False),flush=True)
            dado={"dominio":dom,"link":r["link"],"titulo":r["titulo"],"tamanho_html":len(pag),"tags":dict(p.tags),"classes":[[list(k),v] for k,v in p.classes.most_common(150)],"metadados":p.metadados,"corpo_tamanho":len(corpo),"confirmado":confirmado,"jsonld_articlebody":bool(re.search(r'"articleBody"\s*:',pag)),"amostra_corpo":corpo[:450]}
            out.append(dado)
            print(json.dumps(dado,ensure_ascii=False),flush=True)
        except Exception as e:
            out.append({"dominio":dom,"link":r["link"],"erro":str(e)})
        time.sleep(2)
Path("estrutura-portais.json").write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding="utf-8")
