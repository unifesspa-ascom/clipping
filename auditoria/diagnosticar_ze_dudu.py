"""Compara a contribuição marginal do Zé Dudu com as coleções já ativas."""
import json
import os
import sys
from datetime import date, datetime, timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import coletar as c
from mediacloud.api import SearchApi

def main():
    api=SearchApi(os.environ["MEDIACLOUD_API_TOKEN"])
    api.TIMEOUT_SECS=30
    api.RATE_LIMIT_PER_MINUTE=5
    acervo=json.loads((ROOT/"dados/clipping.json").read_text())
    conhecidas={c.limpar_url(r["link"]) for r in acervo if r.get("link")}
    inicio,fim=date(2026,11,12),date(2026,12,11)
    consulta='Unifesspa OR "Universidade Federal do Sul e Sudeste do Pará"'
    rel={"inicio":str(inicio),"fim":str(fim),"testes":[],"nota":"Até três páginas de 50 por conjunto. Apenas metadados; não incorpora notícias."}
    for nome, filtros in (("colecoes_atuais",{"collection_ids":[38379286,38379250,34412257]}),
                          ("ze_dudu",{"source_ids":[84566]})):
        item={"grupo":nome,"itens":[],"completo":False}
        cursor=None
        vistos=set()
        try:
            for _ in range(3):
                pagina,cursor=api.story_list(consulta,start_date=inicio,end_date=fim,
                    platform="onlinenews-mediacloud",page_size=50,pagination_token=cursor,**filtros)
                for x in pagina:
                    u=x.get("url") or ""
                    if not u.startswith(("https://","http://")): continue
                    url=c.limpar_url(u)
                    if url in vistos: continue
                    vistos.add(url)
                    item["itens"].append({"url":url,"titulo":x.get("title"),
                        "veiculo":x.get("media_name"),"data":str(x.get("publish_date") or "")[:10],
                        "ja_no_acervo":url in conhecidas})
                if cursor is None:
                    item["completo"]=True
                    break
        except Exception as exc:
            item["erro"]=c.diagnostico_erro(exc)
        rel["testes"].append(item)
        if item.get("erro"): break
    if len(rel["testes"])==2:
        urls={x["url"] for x in rel["testes"][0]["itens"]}
        rel["adicionais_na_amostra"]=[x for x in rel["testes"][1]["itens"] if x["url"] not in urls]
    rel["gerado_em"]=datetime.now(timezone.utc).isoformat()
    Path("diagnostico-zek.json").write_text(json.dumps(rel,ensure_ascii=False,indent=2),encoding="utf-8")
    print("ZE_DUDU",json.dumps(rel,ensure_ascii=False),flush=True)
if __name__=="__main__":
    main()
