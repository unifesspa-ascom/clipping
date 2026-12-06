"""Recuperação limitada ao plano gratuito; não altera o acervo."""
import datetime as dt
import json
import os
import time
from pathlib import Path
from urllib.error import HTTPError
from diagnosticar_apis import canonical, request, ROOT, TERMS

def main():
    end=dt.date.today()
    start=end-dt.timedelta(days=29)
    known={canonical(r["link"]) for r in json.loads((ROOT/"dados/clipping.json").read_text(encoding="utf-8")) if r.get("link")}
    found={}
    calls=0
    reports=[]
    for term in TERMS:
        offset=0
        status="limite_local"
        available=None
        try:
            for _ in range(8):
                time.sleep(1.2)
                calls+=1
                data=request("https://api.worldnewsapi.com/search-news",
                    {"text":term,"language":"pt","earliest-publish-date":str(start)+" 00:00:00",
                     "latest-publish-date":str(end)+" 23:59:59","number":50,"offset":offset,
                     "sort":"publish-time","sort-direction":"ASC"},
                    {"x-api-key":os.environ["WORLDNEWS_API_TOKEN"]})
                page=data["news"]
                available=int(data["available"])
                for item in page:
                    url=item.get("url") or ""
                    if not url.startswith(("https://","http://")):
                        continue
                    key=canonical(url)
                    found[key]={"url":url,"titulo":str(item.get("title") or ""),
                                "data":str(item.get("publish_date") or "")[:10],
                                "veiculo":"","dominio":key[0],"ja_na_base":key in known}
                offset+=len(page)
                if offset>=available:
                    status="completo"
                    break
                if not page:
                    status="pagina_vazia"
                    break
        except HTTPError as exc:
            status="HTTP_"+str(exc.code)
        except Exception as exc:
            status="erro_"+type(exc).__name__
        reports.append({"termo":term,"status":status,"disponiveis":available,"retornos":offset})
        if status in ("HTTP_402","HTTP_429","HTTP_401","HTTP_403"):
            break
    items=list(found.values())
    report={"inicio":str(start),"fim":str(end),"consultas":calls,"custo_maximo_estimado":calls*1.5,
            "consultas_por_termo":reports,"urls_distintas":len(items),
            "ja_na_base":sum(x["ja_na_base"] for x in items),
            "novas_por_url":sum(not x["ja_na_base"] for x in items),
            "status":"completo" if len(reports)==len(TERMS) and all(x["status"]=="completo" for x in reports) else "parcial",
            "nota":"Novidade por URL, sem validação editorial; não publica conteúdo integral.","itens":items}
    Path("recuperacao-worldnews.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({k:v for k,v in report.items() if k!="itens"},ensure_ascii=False))
    return 0 if report["status"]=="completo" else 1

if __name__=="__main__":
    raise SystemExit(main())
