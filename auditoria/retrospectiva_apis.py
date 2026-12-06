"""Amostragem retrospectiva sem alteração do acervo. Limites explícitos, sem cobrança autorizada."""
import sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[1]))
from diagnosticar_apis import canonical, summarize, search, TERMS, request
import coletar as c
import os, json, datetime as dt, time, urllib.error as ue
from pathlib import Path

today=dt.date.today()
epoch=dt.date(2026,1,1)
known={canonical(x["link"]) for x in json.loads(Path("dados/clipping.json").read_text(encoding="utf-8")) if x.get("link")}
report={}
def collect(source, secret, start, end, step):
    token=os.environ.get(secret) if secret else None
    rows=[]; windows=[]; cur=start
    if secret and not token:
        report[source]={"status":"secret_ausente"};return
    while cur<=end:
        stop=min(end,cur+dt.timedelta(days=step-1))
        status="ok"; before=len(rows)
        try:
            if source=="gdelt":
                for term in TERMS:
                    rows.extend(c.consulta_gdelt(term,cur,stop+dt.timedelta(days=1)))
                    time.sleep(6)
            elif source=="mediacloud":
                rows.extend(c.consulta_mediacloud(cur,stop))
            elif source=="newsapi_ai":
                # Uma consulta de arquivo por termo, sem paginação, para limitar créditos.
                rows.extend(search(source,token,cur,stop))
            else:
                rows.extend(search(source,token,cur,stop))
        except ue.HTTPError as e: status="HTTP_"+str(e.code)
        except Exception as e: status="erro_"+type(e).__name__
        windows.append({"inicio":str(cur),"fim":str(stop),"status":status,"retornos":len(rows)-before})
        print(source,str(cur),str(stop),status,len(rows)-before,flush=True)
        if status in ("HTTP_401","HTTP_402","HTTP_403","HTTP_429"):break
        cur=stop+dt.timedelta(days=1)
    # Normaliza também o formato produzido pelo coletor.
    rows=[dict(x,title=x.get("title") or x.get("titulo"),publish_date=x.get("publish_date") or x.get("data")) for x in rows if isinstance(x,dict)]
    items=summarize(rows,known)
    for item in items:
        item["dentro_2026"]=str(epoch)<=item["data"][:10]<=str(today)
    report[source]={"janelas":windows,"retornos":len(rows),"urls_distintas":len(items),"novas_por_url":sum(not x["ja_na_base"] for x in items),"itens":items}
    print("TOTAL",source,len(rows),len(items),report[source]["novas_por_url"],flush=True)
    Path("retrospectiva-apis.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")

# Media Cloud já teve recuperação anual; esta execução reconsulta em blocos mensais.
collect("mediacloud","MEDIACLOUD_API_TOKEN",epoch,today,31)
collect("gdelt",None,max(epoch,today-dt.timedelta(days=89)),today,15)
collect("currents","NEWS_API_TOKEN",max(epoch,today-dt.timedelta(days=29)),today,7)
collect("worldnews","WORLDNEWS_API_TOKEN",max(epoch,today-dt.timedelta(days=29)),today,7)
collect("gnews","GNEWS_API_TOKEN",max(epoch,today-dt.timedelta(days=29)),today,7)
collect("newsdata","NEWSDATA_API_TOKEN",today-dt.timedelta(days=1),today,2)
# Teste limitado de acesso ao arquivo, não uma varredura exaustiva.
collect("newsapi_ai","NEWSAPI_AI_TOKEN",epoch,today,366)
# Endpoint de busca geral: teste único, interrompido se plano não autorizar.
collect("thenews","THENEWS_API_TOKEN",today-dt.timedelta(days=5),today,6)
