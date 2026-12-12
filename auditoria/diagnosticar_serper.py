"""Teste pontual do Serper: quatro chamadas, sem persistir texto de terceiros.
Compara URLs com o acervo; datas dos resultados são pistas, não datas verificadas.
"""
import json
import os
import sys
import time
import urllib.request
import urllib.error
from datetime import datetime, timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import coletar as c

class SemRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def main():
    token=os.environ.get("SERPER_API_KEY")
    if not token:
        print("SERPER_API_KEY ausente")
        return 1
    original=(ROOT/"dados/clipping.json").read_bytes()
    base=json.loads(original)
    urls={c.limpar_url(r.get("link")) for r in base}
    opener=urllib.request.build_opener(SemRedirect)
    rel={"inicio":"2026-12-05","fim":"2026-12-12","testes":[],"nota":"Uma página por termo e modo. Datas de snippets não confirmadas; URLs candidatas não são notícias validadas."}
    parar=False
    for modo,chave in (("search","organic"),):
        for termo in c.TERMOS_BASE:
            q='"'+termo+'"'
            item={"modo":modo,"termo":termo}
            try:
                payload={"q":q,"gl":"br","hl":"pt-br","num":10,"tbs":"qdr:w"}
                req=urllib.request.Request("https://google.serper.dev/"+modo,
                    data=json.dumps(payload,ensure_ascii=False).encode("utf-8"),
                    headers={"X-API-KEY":token,"Content-Type":"application/json"},
                    method="POST")
                with opener.open(req,timeout=30) as response:
                    data=json.load(response)
                if not isinstance(data,dict) or not isinstance(data.get(chave),list):
                    raise ValueError("estrutura inesperada")
                candidatos=[]
                vistos=set()
                for x in data[chave]:
                    if not isinstance(x,dict): continue
                    link=c.limpar_url(x.get("link"))
                    if not link or link in vistos: continue
                    vistos.add(link)
                    titulo=str(x.get("title") or "").strip()
                    dom=c.dominio_de(link)
                    reg={"titulo":titulo,"veiculo":str(x.get("source") or dom),
                         "dominio":dom,"link":link,"resumo":""}
                    escopo=bool(c.eh_proprio(reg) or c.eh_rede_social(link) or
                                not c.eh_materia(link) or c.motivo_nao_jornalistico(reg))
                    redirecionamento = dom == "google.com" or dom.endswith(".google.com")
                    candidatos.append({"url":"" if redirecionamento else link,"redirecionamento_google":redirecionamento,"titulo":titulo,"data_informada":x.get("date"),
                                       "dominio":dom,"ja_no_acervo":link in urls,
                                       "fora_escopo_indicativo":escopo,
                                       "mencao_metadados":c.cita(c.norm(titulo+" "+str(x.get("snippet") or "")))})
                item.update(status="ok",total=len(data[chave]),itens=candidatos)
            except urllib.error.HTTPError as exc:
                item.update(status="erro",http=exc.code)
                parar=True
            except Exception as exc:
                item.update(status="erro",tipo=type(exc).__name__)
                parar=True
            rel["testes"].append(item)
            if parar: break
            time.sleep(1)
        if parar: break
    assert (ROOT/"dados/clipping.json").read_bytes()==original
    rel["chamadas"]=len(rel["testes"])
    rel["gerado_em"]=datetime.now(timezone.utc).isoformat()
    Path("diagnostico-serper.json").write_text(json.dumps(rel,ensure_ascii=False,indent=2),encoding="utf-8")
    print("SERPER_DIAGNOSTICO",json.dumps(rel,ensure_ascii=False),flush=True)
    return int(parar)
if __name__=="__main__":
    sys.exit(main())
