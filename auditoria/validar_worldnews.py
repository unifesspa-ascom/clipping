"""Triagem conservadora dos resultados históricos World News API, sem escrever no acervo."""
import json
import sys
import time
from pathlib import Path
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import coletar as c
from diagnosticar_apis import canonical, ROOT

def main():
    source=json.loads(Path("entrada/recuperacao-worldnews.json").read_text(encoding="utf-8"))
    if source["status"]!="completo":
        raise ValueError("Recuperação incompleta")
    base=json.loads((ROOT/"dados/clipping.json").read_text(encoding="utf-8"))
    idx=c.Indice(base)
    known={canonical(x["link"]) for x in base if x.get("link")}
    rows=[]
    for x in source["itens"]:
        if x["ja_na_base"]:
            continue
        item=c.padronizar(c._item(x["titulo"],x["veiculo"],x["dominio"],x["data"],x["url"]))
        item.update(termos=["Unifesspa","Universidade Federal do Sul e Sudeste do Pará"],fontes=["World News API"])
        original=item["link"]
        result="pendente"
        try:
            if idx.achar(item) or canonical(original) in known:
                result="duplicata"
            elif c.eh_proprio(item) or c.eh_rede_social(original) or c.motivo_nao_jornalistico(item):
                result="fora_escopo"
            elif not item["titulo"] or not item["data"]:
                item["motivo"]="Metadados insuficientes"
            else:
                c.aplicar_verificacao(item)
                if idx.achar(item) or canonical(item["link"]) in known:
                    result="duplicata"
                elif item.get("descartada"):
                    # Um acesso frustrado não é evidência de ausência da universidade.
                    if not item.get("evidencia_corpo") and ("Não foi possível ler" in item.get("motivo","") or "texto da matéria não cita" in item.get("motivo","").lower()):
                        result="pendente"
                        item.pop("descartada",None)
                        item["verificada"]=False
                    else:
                        result="descartada"
                elif c.situacao_editorial(item)=="institucional":
                    result="institucional"
                elif item.get("evidencia_corpo") and c.situacao_editorial(item)=="valida":
                    result="candidata_confirmada"
                if result=="candidata_confirmada":
                    idx.add(item)
                    known.add(canonical(item["link"]))
                time.sleep(c.PAUSA_VERIFICACAO)
        except Exception as exc:
            result="pendente"
            item["erro_tipo"]=type(exc).__name__
        rows.append({"url_original":original,"resultado":result,"registro":item})
        if len(rows)%10==0:
            print("Triadas:",len(rows),flush=True)
    counts=dict(Counter(x["resultado"] for x in rows))
    report={"total":len(rows),"resultados":counts,"nota":"Confirmação automatizada, não revisão humana. Acervo intacto.","itens":rows}
    Path("triagem-worldnews.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({"total":len(rows),"resultados":counts},ensure_ascii=False))
    return 0
if __name__=="__main__":
    raise SystemExit(main())
