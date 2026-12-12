"""Sonda de buscas próprias e URLs candidatas Media Cloud: somente leitura."""
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode, urljoin, urlsplit
from html.parser import HTMLParser
from comparar_extratores import baixar_pagina, AcessoIndisponivel, analisar_html, c, ROOT

# Endereços candidatos: apenas a busca da Folha foi confirmada no índice público.
BUSCAS = {
    "G1": ("https://g1.globo.com/busca/", {}),
    "Folha": ("https://search.folha.uol.com.br/search", {"site": "online"}),
    "Estadão": ("https://www.estadao.com.br/busca/", {}),
    "UOL": ("https://busca.uol.com.br/", {}),
}
CANDIDATAS = [
    ("Correio do Pará", "Médico veterinário de 25 anos morre após acidente na BR-222, em Marabá", "https://correiodopara.com.br/medico-veterinario-de-25-anos-morre-apos-acidente-na-br-222-em-maraba"),
    ("Agência Tocantins", "Obras em presídios e combate ao crime na Amazônia Legal terão mais recursos", "https://www.agenciatocantins.com.br/noticia/112999/obras-em-presidios-e-combate-ao-crime-na-amazonia-legal-terao-mais-recursos"),
    ("ac24horas", "Sem atendimento, pessoas trans recorrem a hormônios veterinários em Marabá", "https://ac24horas.com/2026/11/17/sem-atendimento-pessoas-trans-recorrem-a-hormonios-veterinarios-em-maraba"),
    ("Agência Tocantins", "Congresso aprova reforço orçamentário para ministérios e Judiciário", "https://www.agenciatocantins.com.br/noticia/112682/congresso-aprova-reforco-orcamentario-para-ministerios-e-judiciario"),
    ("Estadão", "Congresso dá aval para créditos suplementares e especiais; veja o que foi aprovado", "https://www.estadao.com.br/economia/congresso-aval-creditos-suplementares-especiais-veja-o-que-foi-aprovado"),
    ("TNOnline", "Congresso dá aval para créditos suplementares e especiais; veja o que foi aprovado", "https://tnonline.uol.com.br/noticias/economia/congresso-da-aval-para-creditos-suplementares-e-especiais-veja-o-que-foi-aprovado-1173322"),
    ("Diário do Grande ABC", "Congresso dá aval para créditos suplementares e especiais; veja o que foi aprovado", "https://www.dgabc.com.br/Noticia/4368412/congresso-da-aval-para-creditos-suplementares-e-especiais-veja-o-que-foi-aprovado")
]

class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links=[]
        self.current=None
        self.title=""
        self.in_title=False
        self.meta={}
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=="a": self.current=[a.get("href",""),""]
        if tag=="title": self.in_title=True
        if tag=="meta":
            name=a.get("property") or a.get("name")
            if name in ("og:title","article:published_time"): self.meta[name]=a.get("content","")
    def handle_data(self,data):
        if self.current: self.current[1]+=" "+data
        if self.in_title: self.title+=data
    def handle_endtag(self,tag):
        if tag=="a" and self.current:
            self.links.append(self.current)
            self.current=None
        if tag=="title": self.in_title=False

def leitura(url):
    bruto, final=baixar_pagina(url)
    html=bruto.decode("utf-8","replace")
    p=Links()
    p.feed(html)
    return bruto,final,p

def main():
    path=ROOT/"dados/clipping.json"
    original=path.read_bytes()
    base=json.loads(original)
    conhecidas={c.limpar_url(r["link"]) for r in base if r.get("link")}
    resultados={"buscas":[],"candidatas":[],"nota":"Buscas exploratórias sem paginação. Links com termo no título/URL são apenas candidatos; zero não prova ausência. Nenhuma decisão editorial nem alteração de dados."}
    for nome,(url,extra) in BUSCAS.items():
        for termo in ("Unifesspa","Brasil"):
            item={"veiculo":nome,"termo":termo}
            try:
                bruto,final,p=leitura(url+"?"+urlencode({"q":termo,**extra}))
                links=[]
                vistos=set()
                for href,titulo in p.links:
                    link=c.limpar_url(urljoin(final,href))
                    titulo=" ".join(titulo.split())
                    if not link.startswith(("https://","http://")) or not c.eh_materia(link): continue
                    if link in vistos or len(titulo)<12: continue
                    if termo=="Unifesspa" and not c.cita(c.norm(titulo+" "+link)): continue
                    if c.dominio_de(link) not in ("g1.globo.com","www1.folha.uol.com.br","folha.uol.com.br","estadao.com.br","noticias.uol.com.br","economia.uol.com.br","uol.com.br"): continue
                    vistos.add(link)
                    links.append({"url":link,"titulo":titulo[:300],"ja_no_acervo":link in conhecidas})
                item.update(status="lido",titulo_pagina=p.title.strip()[:200],links=links[:20],quantidade_links=len(links))
            except AcessoIndisponivel as exc:
                item.update(status="indisponivel",erro=str(exc))
                resultados["buscas"].append(item)
                # Não tentar outro termo quando acesso não autorizado.
                break
            except Exception as exc:
                item.update(status="erro",erro=c.diagnostico_erro(exc))
                resultados["buscas"].append(item)
                break
            resultados["buscas"].append(item)
    for nome,titulo,url in CANDIDATAS:
        item={"veiculo":nome,"titulo":titulo,"url":url}
        try:
            bruto,final,p=leitura(url)
            item.update(status="lido",url_final=c.limpar_url(final),
                        titulo_pagina=p.meta.get("og:title") or p.title.strip(),
                        data_pagina=c.data_do_html(bruto.decode("utf-8","replace")),
                        comparacao=analisar_html({"titulo":titulo,"veiculo":nome,"link":url},bruto,final))
        except AcessoIndisponivel as exc:
            item.update(status="indisponivel",erro=str(exc))
        except Exception as exc:
            item.update(status="erro",erro=c.diagnostico_erro(exc))
        resultados["candidatas"].append(item)
    assert path.read_bytes()==original
    resultados["gerado_em"]=datetime.now(timezone.utc).isoformat()
    Path("diagnostico-buscas-nacionais.json").write_text(json.dumps(resultados,ensure_ascii=False,indent=2),encoding="utf-8")
    print("BUSCAS_CANDIDATAS",json.dumps(resultados,ensure_ascii=False),flush=True)
if __name__=="__main__":
    main()
