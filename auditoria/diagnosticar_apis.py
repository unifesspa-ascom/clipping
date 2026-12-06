"""Diagnóstico isolado: não modifica dados nem divulga credenciais."""
import datetime as dt
import json
import os
import re
import time
import urllib.parse as up
import urllib.request as ur
import urllib.error as ue
from pathlib import Path

TERMS = ("Unifesspa", "Universidade Federal do Sul e Sudeste do Pará")
ROOT = Path(__file__).resolve().parents[1]

def canonical(url):
    p = up.urlsplit(url)
    return (p.netloc.lower().removeprefix("www."), p.path.rstrip("/"),
            tuple(sorted((k,v) for k,v in up.parse_qsl(p.query)
                         if not k.lower().startswith("utm_") and k.lower() not in ("fbclid","gclid"))))

def request(url, params, headers):
    req = ur.Request(url + "?" + up.urlencode(params), headers=headers)
    with ur.urlopen(req, timeout=30) as response:
        return json.load(response)

def search(source, token, start, end):
    if source == "currents_refinado":
        for label, term, lang in [("sigla_pt", TERMS[0], "pt"), ("nome_pt", TERMS[1], "pt"), ("sigla_brasil", TERMS[0], None), ("controle_pt", "universidade", "pt")]:
            params = {"keywords":term, "start_date":str(start)+"T00:00:00Z", "end_date":str(end)+"T23:59:59Z", "page_size":20}
            if lang: params["language"] = lang
            else: params.update({"language":"pt", "country":"BR"})
            try:
                data = request("https://api.currentsapi.services/v1/search", params, {"Authorization":"Bearer "+token})
                items = data.get("news")
                if not isinstance(items,list): raise ValueError("Resposta inesperada")
                print("currents", label, "retornos", len(items), "avisos", len(data.get("notices") or []))
                if label != "controle_pt": yield from items
            except ue.HTTPError as exc:
                print("currents", label, "HTTP", exc.code)
            time.sleep(1.2)
    elif source == "currents":
        for term in TERMS:
            data = request("https://api.currentsapi.services/v1/search",
                {"keywords":term,"language":"pt","start_date":str(start)+"T00:00:00Z",
                 "end_date":str(end)+"T23:59:59Z","page_size":20},
                {"Authorization":"Bearer "+token})
            if data.get("status") != "ok" or not isinstance(data.get("news"),list):
                raise ValueError("Resposta inesperada")
            for item in data["news"]:
                yield item
    elif source == "worldnews":
        for term in TERMS:
            data = request("https://api.worldnewsapi.com/search-news",
                {"text":term,"language":"pt","earliest-publish-date":str(start)+" 00:00:00",
                 "latest-publish-date":str(end)+" 23:59:59","number":10},
                {"x-api-key":token})
            if not isinstance(data.get("news"),list):
                raise ValueError("Resposta inesperada")
            yield from data["news"]
    elif source in ("newsdata", "newsapi_ai", "thenews", "gnews"):
        for term in TERMS:
            phrase = '"' + term + '"'
            if source == "newsdata":
                data = request("https://newsdata.io/api/1/latest",
                    {"apikey": token, "q": phrase, "language": "pt"}, {})
                if data.get("status") != "success":
                    raise ValueError("Resposta inesperada")
                items = data.get("results")
            elif source == "newsapi_ai":
                data = request("https://eventregistry.org/api/v1/article/getArticles",
                    {"apiKey": token, "keyword": phrase, "lang": "por",
                     "dateStart": str(start), "dateEnd": str(end),
                     "resultType": "articles", "articlesCount": 10,
                     "articlesSortBy": "date"}, {})
                items = data.get("articles", {}).get("results")
            elif source == "thenews":
                data = request("https://api.thenewsapi.com/v1/news/all",
                    {"api_token": token, "search": phrase, "language": "pt",
                     "published_after": str(start), "published_before": str(end)+"T23:59:59",
                     "limit": 3}, {})
                items = data.get("data")
            else:
                data = request("https://gnews.io/api/v4/search",
                    {"apikey": token, "q": phrase, "lang": "pt", "max": 10,
                     "from": str(start)+"T00:00:00Z", "to": str(end)+"T23:59:59Z"}, {})
                items = data.get("articles")
            if not isinstance(items, list):
                raise ValueError("Resposta inesperada")
            yield from items
            time.sleep(1.2)
    else:
        from mediacloud.api import SearchApi
        # Colecoes selecionadas na pesquisa manual da ASCOM.
        ids = [38379286, 38379250, 34412257]
        print('mediacloud colecoes configuradas:', len(ids))
        client = SearchApi(token)
        stories, next_page = client.story_list(
            'Unifesspa OR "Universidade Federal do Sul e Sudeste do Pará"',
            start_date=start, end_date=end, collection_ids=ids, page_size=20)
        yield from stories

def summarize(items, known):
    found = {}
    for item in items:
        url = item.get("url") or item.get("link") or ""
        if not isinstance(url,str) or up.urlsplit(url).scheme not in ("http","https"):
            continue
        key = canonical(url)
        found[key] = {"url":url,"titulo":str(item.get("title") or ""),
                      "data":str(item.get("publish_date") or item.get("published") or item.get("pubDate") or item.get("published_at") or item.get("publishedAt") or item.get("date") or ""),
                      "dominio":key[0],"ja_na_base":key in known}
    return list(found.values())

def main():
    end = dt.date.today()
    start = end - dt.timedelta(days=5)
    known = {canonical(x["link"]) for x in json.loads((ROOT/"dados/clipping.json").read_text(encoding="utf-8")) if x.get("link")}
    report = {"inicio":str(start),"fim":str(end),"limite":"Amostra inicial, sem paginação; novidade por URL, não validação editorial.","fontes":{}}
    sources = (("newsdata","NEWSDATA_API_TOKEN"),("newsapi_ai","NEWSAPI_AI_TOKEN"),("thenews","THENEWS_API_TOKEN"),("gnews","GNEWS_API_TOKEN"))
    if os.environ.get("DIAGNOSTICO_APIS") == "currents":
        sources = (("currents_refinado","NEWS_API_TOKEN"),)
    elif os.environ.get("DIAGNOSTICO_APIS") != "novas":
        sources = (("currents","NEWS_API_TOKEN"),("mediacloud","MEDIACLOUD_API_TOKEN"),("worldnews","WORLDNEWS_API_TOKEN"))
    for source, secret in sources:
        token = os.environ.get(secret)
        rows = []
        status = "ok"
        if not token:
            status = "secret_ausente"
        else:
            try:
                for item in search(source,token,start,end):
                    rows.append(item)
            except ue.HTTPError as exc:
                status = "HTTP_"+str(exc.code)
            except Exception as exc:
                # Nunca imprimir mensagens de exceção: podem conter credenciais.
                response = getattr(exc, "response", None)
                code = getattr(response, "status_code", None)
                status = "erro_"+type(exc).__name__ + ("_HTTP_"+str(code) if isinstance(code,int) else "")
        items = summarize(rows,known)
        report["fontes"][source] = {"status":status,"retornos":len(rows),"urls_distintas":len(items),
            "novas_por_url":sum(not x["ja_na_base"] for x in items),"itens":items}
        print(source, status, "retornos", len(rows), "URLs", len(items), "novas", sum(not x["ja_na_base"] for x in items))
    Path("diagnostico-apis.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    return 0 if all(x["status"]=="ok" for x in report["fontes"].values()) else 1

if __name__ == "__main__":
    raise SystemExit(main())
