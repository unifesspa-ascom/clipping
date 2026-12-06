"""Diagnóstico isolado: não modifica dados nem divulga credenciais."""
import datetime as dt
import json
import os
import re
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
    if source == "currents":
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
    else:
        from mediacloud.api import SearchApi, DirectoryApi
        directory = DirectoryApi(token)
        collections = directory.collection_list(name='Brazil', limit=100).get('results', [])
        ids = sorted({int(x['id']) for x in collections if 'brazil' in str(x.get('name','')).lower()})
        if not ids:
            raise ValueError('Colecoes brasileiras nao encontradas')
        print('mediacloud colecoes brasileiras:', len(ids))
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
                      "data":str(item.get("publish_date") or item.get("published") or ""),
                      "dominio":key[0],"ja_na_base":key in known}
    return list(found.values())

def main():
    end = dt.date.today()
    start = end - dt.timedelta(days=5)
    known = {canonical(x["link"]) for x in json.loads((ROOT/"dados/clipping.json").read_text(encoding="utf-8")) if x.get("link")}
    report = {"inicio":str(start),"fim":str(end),"limite":"Amostra inicial, sem paginação; novidade por URL, não validação editorial.","fontes":{}}
    for source, secret in (("currents","NEWS_API_TOKEN"),("mediacloud","MEDIACLOUD_API_TOKEN"),("worldnews","WORLDNEWS_API_TOKEN")):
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
        print(source,status,len(items))
    Path("diagnostico-apis.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    return 0 if all(x["status"]=="ok" for x in report["fontes"].values()) else 1

if __name__ == "__main__":
    raise SystemExit(main())
