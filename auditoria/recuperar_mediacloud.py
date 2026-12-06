"""Recuperação histórica isolada, sem escrita no acervo."""
import csv
import datetime as dt
import json
import os
from pathlib import Path
from diagnosticar_apis import canonical, ROOT
from mediacloud.api import SearchApi

def main():
    start, end = dt.date(2026,1,1), dt.date(2026,12,5)
    ids = [38379286,38379250,34412257]
    base = json.loads((ROOT/"dados/clipping.json").read_text(encoding="utf-8"))
    known = {canonical(x["link"]):x for x in base if x.get("link")}
    rows, seen, tokens = {}, set(), set()
    raw = pages = 0
    status = "incompleto"
    cursor = None
    try:
        client = SearchApi(os.environ["MEDIACLOUD_API_TOKEN"])
        for _ in range(100):
            page, cursor = client.story_list(
                'Unifesspa OR "Universidade Federal do Sul e Sudeste do Pará"',
                start_date=start,end_date=end,collection_ids=ids,
                platform="onlinenews-mediacloud",page_size=50,pagination_token=cursor)
            pages += 1
            raw += len(page)
            for item in page:
                url = item.get("url") or ""
                if not url.startswith(("http://","https://")):
                    continue
                key = canonical(url)
                old = known.get(key)
                rows[key] = {"url":url,"titulo":str(item.get("title") or ""),
                    "data":str(item.get("publish_date") or "")[:10],
                    "veiculo":str(item.get("media_name") or ""),
                    "dominio":key[0],"ja_na_base":old is not None,
                    "situacao_anterior": ("descartada" if old.get("descartada") else old.get("situacao_editorial","sem_rotulo")) if old else "",
                    "id_mediacloud":str(item.get("id") or "")}
            if cursor is None:
                status = "completo"
                break
            if cursor in tokens:
                status = "cursor_repetido"
                break
            tokens.add(cursor)
    except Exception as exc:
        status = "erro_"+type(exc).__name__
    items = sorted(rows.values(),key=lambda x:(x["data"],x["url"]))
    report = {"inicio":str(start),"fim":str(end),"colecoes":ids,
        "referencia_manual":268,"status":status,"paginas":pages,"retornos":raw,
        "urls_distintas":len(items),"ja_na_base":sum(x["ja_na_base"] for x in items),
        "novas_por_url":sum(not x["ja_na_base"] for x in items),
        "nota":"Novidade por URL, não validação editorial. Nenhuma alteração no acervo.","itens":items}
    Path("recuperacao-mediacloud.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    with open("recuperacao-mediacloud.csv","w",encoding="utf-8-sig",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=["url","titulo","data","veiculo","dominio","ja_na_base","situacao_anterior","id_mediacloud"],delimiter=";")
        writer.writeheader()
        for item in items:
            writer.writerow({k:("'"+v if isinstance(v,str) and v.startswith(("=","+","-","@","\t","\r")) else v) for k,v in item.items()})
    print(json.dumps({k:v for k,v in report.items() if k!="itens"},ensure_ascii=False))
    return 0 if status=="completo" else 1

if __name__=="__main__":
    raise SystemExit(main())
