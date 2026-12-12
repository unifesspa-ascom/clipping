"""Sonda real usando o mesmo adaptador do coletor, sem alterar dados."""
import sys
import json
from pathlib import Path
from datetime import date
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import coletar as c
def main():
    base=json.loads((ROOT/"dados/clipping.json").read_text())
    urls={c.limpar_url(x.get("link")) for x in base}
    avisos=[]
    rel=[]
    for termo in c.TERMOS_BASE:
        try:
            itens=c.consulta_tavily(termo,date(2026,12,5),date(2026,12,13),avisos)
            rel.append({"termo":termo,"status":"ok","itens":[
                {"titulo":x["titulo"],"url":x["link"],"data":x["data"],
                 "ja_no_acervo":x["link"] in urls,
                 "mencao_metadados":c.cita(c.norm(x["titulo"]+" "+x["resumo"]))}
                for x in itens]})
        except Exception as exc:
            rel.append({"termo":termo,"status":"erro","erro":c.diagnostico_erro(exc)})
            break
    resultado={"testes":rel,"avisos":avisos,"chamadas":c.REQUISICOES_API.get("tavily",0),
               "nota":"Metadados apenas; sem aprovação ou importação."}
    Path("diagnostico-tavily.json").write_text(json.dumps(resultado,ensure_ascii=False,indent=2),encoding="utf-8")
    print("TAVILY_DIAGNOSTICO",json.dumps(resultado,ensure_ascii=False),flush=True)
    return int(any(x["status"]!="ok" for x in rel))
if __name__=="__main__":
    sys.exit(main())
