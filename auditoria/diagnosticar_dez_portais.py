"""Diagnóstico limitado de canais regionais conhecidos; sem alterar a base."""
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from html.parser import HTMLParser

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from auxiliar_trafilatura import robots_permite, ROBOTS, origem, UA, OPENER, AcessoIndisponivel
import coletar as c

DOMINIOS = ("paraonline.com.br", "portalpara24horas.com.br", "revistaamazonia.com.br",
            "falaseriocarajas.com.br", "aprovinciadopara.com.br", "radiocarajasfm.com.br",
            "paineldeempregospara.com.br", "carajasdefato.com.br",
            "redenoticiasdamazonia.com.br", "paramais.com.br")

class Descoberta(HTMLParser):
    def __init__(self):
        super().__init__()
        self.feeds = []
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "link" and a.get("type") in ("application/rss+xml", "application/atom+xml"):
            self.feeds.append(a.get("href", ""))

def consultar(url, dominio):
    for _ in range(4):
        if c.dominio_de(url).removeprefix("www.") != dominio:
            raise AcessoIndisponivel("redirecionamento_externo")
        if not robots_permite(url):
            raise AcessoIndisponivel("robots_nao_autorizado_ou_indisponivel")
        regra = ROBOTS[origem(url)]
        atraso = regra.crawl_delay(UA) if not isinstance(regra, bool) else None
        if atraso and atraso > 10:
            raise AcessoIndisponivel("crawl_delay_superior_ao_orcamento")
        time.sleep(max(2, atraso or 0))
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "identity"})
        try:
            with OPENER.open(req, timeout=15) as r:
                bruto = r.read(2*1024*1024+1)
                if len(bruto)>2*1024*1024:
                    raise AcessoIndisponivel("tamanho_excedido")
                return bruto, url, r.headers.get_content_type()
        except urllib.error.HTTPError as exc:
            if exc.code in (301,302,303,307,308) and exc.headers.get("Location"):
                url = urllib.parse.urljoin(url,exc.headers["Location"])
                continue
            raise
    raise AcessoIndisponivel("redirecionamentos_excedidos")

def main():
    arquivo = ROOT/"dados/clipping.json"
    original = arquivo.read_bytes()
    base = json.loads(original)
    urls = {c.limpar_url(r.get("link")) for r in base}
    rel = []
    for dom in DOMINIOS:
        regs = [r for r in base if (r.get("dominio") or "").removeprefix("www.")==dom and c.limpar_url(r.get("link"))]
        host = urllib.parse.urlsplit(sorted(regs,key=lambda r:r.get("data",""),reverse=True)[0]["link"]).netloc if regs else dom
        if host.removeprefix("www.") != dom: host = dom
        raiz = "https://"+host
        item = {"dominio":dom,"raiz":raiz,"canais":[]}
        canais = [("home",raiz+"/"),("wordpress",raiz+"/wp-json/wp/v2/posts?"+urllib.parse.urlencode({"search":"Unifesspa","per_page":5,"_fields":"link,title,date"})),
                  ("rss",raiz+"/feed/"),("sitemap",raiz+"/sitemap_index.xml")]
        for nome,url in canais:
            resultado={"canal":nome,"url":url}
            try:
                bruto,final,tipo=consultar(url,dom)
                resultado.update(status=200,final=final,tipo=tipo)
                if nome=="home":
                    p=Descoberta();p.feed(bruto.decode("utf-8","replace"))
                    resultado["feeds_descobertos"]=[urllib.parse.urljoin(final,x) for x in p.feeds if x][:6]
                    if resultado["feeds_descobertos"]:
                        feed=resultado["feeds_descobertos"][0]
                        if c.dominio_de(feed).removeprefix("www.")==dom and c.limpar_url(feed)!=c.limpar_url(raiz+"/feed/"):
                            canais.append(("rss_descoberto",feed))
                elif nome=="wordpress":
                    dados=json.loads(bruto)
                    resultado["estrutura_valida"]=isinstance(dados,list) and all(isinstance(x,dict) and x.get("link") and x.get("date") for x in dados)
                    if resultado["estrutura_valida"]:
                        resultado["itens"]=[{"url":c.limpar_url(x["link"]),"titulo":c.limpar_resumo(str(x.get("title",{}).get("rendered",""))),"data":x["date"][:10],"ja_no_acervo":c.limpar_url(x["link"]) in urls} for x in dados]
                else:
                    xml=ET.fromstring(bruto)
                    tag=xml.tag.split("}")[-1]
                    resultado["estrutura_valida"]=tag in (("rss","feed") if nome.startswith("rss") else ("urlset","sitemapindex"))
                    resultado["tipo_xml"]=tag
                    if nome.startswith("rss") and resultado["estrutura_valida"]:
                        resultado["entradas"]=sum(x.tag.split("}")[-1] in ("item","entry") for x in xml.iter())
            except urllib.error.HTTPError as exc:
                resultado.update(status=exc.code,erro="HTTPError")
                item["canais"].append(resultado)
                if exc.code in (401,403,429,503): break
                continue
            except AcessoIndisponivel as exc:
                resultado["erro"]=str(exc)
            except Exception as exc:
                resultado["erro"]=c.diagnostico_erro(exc)
            item["canais"].append(resultado)
        rel.append(item)
        print("PORTAL",json.dumps(item,ensure_ascii=False),flush=True)
    assert arquivo.read_bytes()==original
    Path("diagnostico-dez-portais.json").write_text(json.dumps({"gerado_em":datetime.now(timezone.utc).isoformat(),"portais":rel},ensure_ascii=False,indent=2),encoding="utf-8")

if __name__=="__main__":
    main()
