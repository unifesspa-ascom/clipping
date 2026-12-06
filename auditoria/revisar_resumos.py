"""Auditoria isolada de resumos: não altera a base nem classificações."""
import json
import sys
import time
from pathlib import Path
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import coletar as c

def main():
    base=json.loads(Path("dados/clipping.json").read_text(encoding="utf-8"))
    # Prioriza resumos vazios ou sem menção explícita, dentro do acervo elegível.
    targets=[r for r in base if c.situacao_editorial(r)=="valida" and
             (not r.get("resumo") or not c.cita(c.norm(r["resumo"])))]
    rows=[]
    for r in targets:
        status="sem_evidencia"
        proposed=""
        try:
            # Não reutilizar cache histórico de leitura para esta auditoria.
            c.CACHE_TEXTOS.pop(r["link"],None)
            situation,reading=c.verificar(dict(r))
            if situation=="sim" and reading.get("corpo_confirmado") and reading.get("m") and reading.get("ini") and c.cita(c.norm(reading["ini"])):
                proposed=reading["ini"]
                status="proposta" if proposed!=r.get("resumo","") else "inalterado"
            else:
                status=reading.get("diagnostico_leitura","sem_evidencia")
        except Exception as exc:
            status="erro_"+type(exc).__name__
        rows.append({"id":c.id_da_pagina(r["titulo"],r["veiculo"]),"titulo":r["titulo"],
                     "veiculo":r["veiculo"],"link":r["link"],"resumo_anterior":r.get("resumo",""),
                     "resumo_proposto":proposed,"resultado":status})
        if len(rows)%20==0:
            print("Resumos auditados:",len(rows),"/",len(targets),flush=True)
        time.sleep(c.PAUSA_VERIFICACAO)
    report={"base":len(base),"selecionados":len(targets),"resultados":dict(Counter(r["resultado"] for r in rows)),
            "nota":"Propostas automatizadas, sem alteração da base. Não abrange resumos que já citam a universidade.","itens":rows}
    Path("auditoria-resumos.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({k:v for k,v in report.items() if k!="itens"},ensure_ascii=False))
if __name__=="__main__":
    main()
