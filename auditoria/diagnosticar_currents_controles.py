"""Diagnóstico controlado Currents; máximo de 7 chamadas, somente metadados."""
import json
import os
import sys
import time
import urllib.request
import urllib.error
import urllib.parse
from pathlib import Path
from datetime import datetime, timezone
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import coletar as c

def main():
    token=os.environ["NEWS_API_TOKEN"]
    uso, valido=c.carregar_consumo_apis()
    if not valido or uso.get("requests",{}).get("currents",0)+7>200:
        raise RuntimeError("Contador inválido ou margem insuficiente")
    base=json.loads((ROOT/"dados/clipping.json").read_text())
    conhecidos={c.limpar_url(r["link"]) for r in base if r.get("link")}
    janela={"start_date":"2026-12-05T00:00:00Z","end_date":"2026-12-11T23:59:59Z","page_size":20,"page_number":1}
    testes=[
        ("feed_pt","latest-news",{"language":"pt","page_size":5}),
        ("controle_pt","search",{**janela,"language":"pt","keywords":"Brasil"}),
        ("sigla_atual","search",{**janela,"language":"pt","keywords":"Unifesspa"}),
        ("nome_atual","search",{**janela,"language":"pt","keywords":'"Universidade Federal do Sul e Sudeste do Pará"'}),
        ("nome_sem_aspas","search",{**janela,"language":"pt","keywords":"Universidade Federal do Sul e Sudeste do Pará"}),
        ("consulta_booleana","search",{**janela,"language":"pt","query":'Unifesspa OR "Universidade Federal do Sul e Sudeste do Pará"'}),
        ("controle_ufpa","search",{**janela,"language":"pt","keywords":"UFPA"}),
    ]
    rel=[]
    for nome, endpoint, params in testes:
        item={"teste":nome,"parametros":params}
        url="https://api.currentsapi.services/v1/"+endpoint+"?"+urllib.parse.urlencode(params)
        try:
            req=urllib.request.Request(url,headers={"Authorization":"Bearer "+token,"Accept":"application/json"})
            with urllib.request.urlopen(req,timeout=25) as response:
                data=json.load(response)
            noticias=data.get("news")
            if data.get("status")!="ok" or not isinstance(noticias,list):
                raise ValueError("resposta inesperada")
            itens=[{"titulo":x.get("title"),"url":x.get("url"),"data":x.get("published"),
                    "idioma":x.get("language"),"dominio":c.dominio_de(x.get("url") or ""),
                    "ja_no_acervo":c.limpar_url(x.get("url") or "") in conhecidos,
                    "mencao_metadados":c.cita(c.norm(str(x.get("title") or "")+" "+str(x.get("description") or "")))}
                   for x in noticias]
            item.update(status="ok",total=len(itens),notices_presentes=bool(data.get("notices")),itens=itens)
        except urllib.error.HTTPError as exc:
            item.update(status="erro",http=exc.code)
            rel.append(item)
            if exc.code in (401,403,429):
                break
            continue
        except Exception as exc:
            item.update(status="erro",tipo=type(exc).__name__)
        rel.append(item)
        time.sleep(2)
    report={"gerado_em":datetime.now(timezone.utc).isoformat(),"chamadas":len(rel),"testes":rel,
            "nota":"Teste isolado de primeira página, sem validar ou importar notícias; ausência de resultados não prova ausência de cobertura."}
    Path("diagnostico-currents.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print("CURRENTS",json.dumps(report,ensure_ascii=False),flush=True)

if __name__=="__main__":
    main()
