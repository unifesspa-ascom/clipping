"""Prepara inclusão conservadora sem alterar registros existentes."""
import csv
import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import coletar as c
from diagnosticar_apis import canonical

def main():
    base_path=Path("dados/clipping.json")
    base=json.loads(base_path.read_text(encoding="utf-8"))
    report=json.loads(Path("entrada/triagem-mediacloud.json").read_text(encoding="utf-8"))
    assert report["total"]==117 and len(report["itens"])==117
    idx=c.Indice(base)
    known={canonical(x["link"]) for x in base if x.get("link")}
    added=[]
    for row in report["itens"]:
        if row["resultado"]!="candidata_confirmada":
            continue
        r=dict(row["registro"])
        if not r.get("evidencia_corpo") or not r.get("verificada") or r.get("descartada") or c.situacao_editorial(r)!="valida":
            raise ValueError("Candidata sem evidência")
        if not ("2026-01-01"<=r["data"]<="2026-12-05"):
            continue
        if idx.achar(r) or canonical(r["link"]) in known:
            continue
        r["situacao_editorial"]="valida"
        r["origem_validacao"]="Media Cloud: confirmação automatizada do corpo"
        added.append(r)
        idx.add(r)
        known.add(canonical(r["link"]))
    out=Path("proposta")
    out.mkdir(exist_ok=True)
    combined=sorted(base+added,key=lambda r:(r["data"],r["veiculo"],r["titulo"]),reverse=True)
    (out/"clipping.json").write_text(json.dumps(combined,ensure_ascii=False,indent=1),encoding="utf-8")
    with (out/"clipping.csv").open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.writer(f,delimiter=";")
        w.writerow(["Data","Veículo","Título","Termos encontrados","Resumo","Link","Situação editorial"])
        for r in combined:
            if not r.get("descartada"):
                w.writerow([c.br(r["data"]),r["veiculo"],r["titulo"],", ".join(r["termos"]),r.get("resumo",""),r["link"],c.situacao_editorial(r)])
    (out/"triagem-mediacloud.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    assert len(combined)==len(base)+len(added)
    print(json.dumps({"base":len(base),"adicionadas":len(added),"total_proposto":len(combined)},ensure_ascii=False))

if __name__=="__main__":
    main()
