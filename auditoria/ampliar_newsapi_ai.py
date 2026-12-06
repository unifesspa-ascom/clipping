"""Recuperação limitada da NewsAPI.ai: período recente, sem publicar ou exceder cota programada."""
import datetime as dt
import json, os, time
import urllib.request as ur
import urllib.error as ue
import urllib.parse as up
from pathlib import Path
from diagnosticar_apis import canonical, summarize

end = dt.date.today()
start = end - dt.timedelta(days=29)
known = {canonical(x["link"]) for x in json.loads(Path("dados/clipping.json").read_text(encoding="utf-8")) if x.get("link")}
token = os.environ.get("NEWSAPI_AI_TOKEN")
if not token:
    raise SystemExit("Secret ausente")
report = {"inicio": str(start), "fim": str(end), "fontes": {}}
rows = []
calls = 0
stop = False
for term in ("Unifesspa", "Universidade Federal do Sul e Sudeste do Pará"):
    stats = {"paginas": 0, "retornos": 0, "status": "ok"}
    report["fontes"][term] = stats
    for page in range(1, 6):
        payload = {"action": "getArticles", "apiKey": token, "keyword": term,
                   "keywordSearchMode": "phrase", "lang": "por",
                   "dateStart": str(start), "dateEnd": str(end),
                   "resultType": "articles", "articlesCount": 100,
                   "articlesPage": page, "articlesSortBy": "date",
                   "forceMaxDataTimeWindow": 31}
        calls += 1
        try:
            req = ur.Request("https://eventregistry.org/api/v1/article/getArticles",
                             data=json.dumps(payload).encode(), headers={"Content-Type":"application/json"})
            with ur.urlopen(req, timeout=30) as res:
                data=json.load(res)
            result=data.get("articles")
            if not isinstance(result,dict) or not isinstance(result.get("results"),list):
                stats["status"]="resposta_inesperada";stop=True;break
            items=result["results"]
            stats["paginas"]+=1
            stats["retornos"]+=len(items)
            stats["total_api"]=result.get("totalResults")
            stats["paginas_api"]=result.get("pages")
            rows.extend(items)
            print("PAGINA",term,page,len(items),"total_api",result.get("totalResults"),flush=True)
            if len(items)<100 or page>=int(result.get("pages") or 999):break
            time.sleep(1)
        except ue.HTTPError as exc:
            stats["status"]="HTTP_"+str(exc.code);stop=True;break
        except Exception as exc:
            stats["status"]="erro_"+type(exc).__name__;stop=True;break
    if stop:break
for row in rows:
    row["publish_date"]=row.get("date") or row.get("dateTime") or ""
items=summarize(rows, known)
items=[x for x in items if str(start)<=x["data"][:10]<=str(end)]
report.update({"consultas":calls,"retornos":len(rows),"urls_distintas":len(items),
               "novas_por_url":sum(not x["ja_na_base"] for x in items),"itens":items})
Path("ampliacao-newsapi-ai.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
print("BALANCO",json.dumps({k:v for k,v in report.items() if k!="itens"},ensure_ascii=False),flush=True)
