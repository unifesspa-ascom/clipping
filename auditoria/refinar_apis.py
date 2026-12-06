"""Compara busca estrita com evidência nos metadados, sem gravar no acervo."""
import datetime as dt
import json
import os
import re
import sys
import unicodedata
from pathlib import Path
from urllib.error import HTTPError
from diagnosticar_apis import canonical, request, ROOT

TERMS = ('"Unifesspa"', '"Universidade Federal do Sul e Sudeste do Pará"')

def normalize(value):
    return re.sub(r"\s+", " ", "".join(c for c in unicodedata.normalize("NFKD",str(value).lower()) if not unicodedata.combining(c))).strip()

def relevant(item):
    txt=normalize(" ".join(str(item.get(k) or "") for k in ("title","description","text","summary")))
    return bool(re.search(r"\bunifesspa\b|\buniversidade federal do sul e sudeste do para\b",txt))

def main():
    end=dt.date.today()
    start=end-dt.timedelta(days=5)
    known={canonical(r["link"]) for r in json.loads((ROOT/"dados/clipping.json").read_text(encoding="utf-8")) if r.get("link")}
    report={"inicio":str(start),"fim":str(end),"fontes":{}}
    for source,secret in (("worldnews","WORLDNEWS_API_TOKEN"),("currents","NEWS_API_TOKEN")):
        result={"consultas":[],"itens":[]}
        found={}
        token=os.environ.get(secret)
        if not token:
            result["consultas"].append({"status":"secret_ausente"})
        else:
            for term in TERMS:
                try:
                    if source=="worldnews":
                        data=request("https://api.worldnewsapi.com/search-news",{"text":term,"language":"pt","earliest-publish-date":str(start)+" 00:00:00","latest-publish-date":str(end)+" 23:59:59","number":10},{"x-api-key":token})
                    else:
                        data=request("https://api.currentsapi.services/v1/search",{"keywords":term,"language":"pt","start_date":str(start)+"T00:00:00Z","end_date":str(end)+"T23:59:59Z","page_size":20},{"Authorization":"Bearer "+token})
                        if data.get("status")!="ok":
                            raise ValueError("resposta inesperada")
                    rows=data["news"]
                    if not isinstance(rows,list):
                        raise ValueError("resposta inesperada")
                    result["consultas"].append({"termo":term,"status":"ok","retornos":len(rows),"com_mencao":sum(relevant(x) for x in rows)})
                    for item in rows:
                        url=item.get("url") or ""
                        if not isinstance(url,str) or not url.startswith(("https://","http://")):
                            continue
                        key=canonical(url)
                        found[key]={"url":url,"titulo":str(item.get("title") or ""),"data":str(item.get("publish_date") or item.get("published") or "")[:10],"mencao_metadados":relevant(item),"ja_na_base":key in known}
                except HTTPError as exc:
                    result["consultas"].append({"termo":term,"status":"HTTP_"+str(exc.code)})
                    if exc.code in (401,402,403,429):
                        break
                except Exception as exc:
                    result["consultas"].append({"termo":term,"status":"erro_"+type(exc).__name__})
        result["itens"]=list(found.values())
        result["urls_distintas"]=len(found)
        result["com_mencao"]=sum(x["mencao_metadados"] for x in found.values())
        result["novas_com_mencao"]=sum(x["mencao_metadados"] and not x["ja_na_base"] for x in found.values())
        report["fontes"][source]=result
        print(source,json.dumps({k:v for k,v in result.items() if k!="itens"},ensure_ascii=False))
    Path("diagnostico-refinado.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    return 0 if all(len(x["consultas"])==2 and all(y["status"]=="ok" for y in x["consultas"]) for x in report["fontes"].values()) else 1

if __name__=="__main__":
    sys.exit(main())
