"""Validação de artefato já coletado: não consulta APIs, não altera registros antigos."""
import csv, json, sys, time
from pathlib import Path
from urllib.parse import urlsplit
from datetime import date
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import coletar as c
base=Path("dados/clipping.json")
regs=json.loads(base.read_text(encoding="utf-8"))
original=json.dumps(regs,ensure_ascii=False,sort_keys=True)
index=c.Indice(regs)
report={"newsapi_ai":json.loads(Path("entrada/ampliacao-newsapi-ai.json").read_text(encoding="utf-8"))}
audit=[]; added=[]
def valid_date(value):
    try:return "2026-01-01"<=date.fromisoformat(value).isoformat()<=date.today().isoformat()
    except (TypeError,ValueError):return False
for source, result in report.items():
    for item in result.get("itens",[]):
        if item.get("ja_na_base"):continue
        link=item["url"]; titulo=item["titulo"]; d=item["data"][:10]
        entry={"fonte":source,"titulo":titulo,"url":link,"data":d}
        audit.append(entry)
        if not titulo or not valid_date(d) or urlsplit(link).scheme not in ("http","https"):
            entry["resultado"]="metadados_invalidos";continue
        it=c.padronizar(c._item(titulo,"",link,d,link))
        if index.achar(it):
            entry["resultado"]="duplicada";continue
        if c.eh_proprio(it) or c.eh_rede_social(link) or not c.eh_materia(link):
            entry["resultado"]="fora_escopo";continue
        reg=dict(it,termos=["Unifesspa"],fontes=[source])
        try:c.aplicar_verificacao(reg)
        except Exception as exc:
            entry["resultado"]="erro_"+type(exc).__name__;continue
        finally:time.sleep(1)
        if index.achar(reg):
            entry["resultado"]="duplicada_apos_redirecionamento";continue
        if not valid_date(reg.get("data")):
            entry["resultado"]="data_fora_escopo";continue
        state=c.situacao_editorial(reg)
        # Exigir leitura confirmada, e não aceitar mera palavra-chave da API.
        if state!="valida" or not reg.get("evidencia_corpo"):
            entry["resultado"]=state if state!="valida" else "sem_evidencia_corpo"
            entry["motivo"]=reg.get("motivo","")
            continue
        reg["situacao_editorial"]="valida"
        index.add(reg);added.append(reg);entry["resultado"]="incorporada"
assert json.dumps(regs,ensure_ascii=False,sort_keys=True)==original
out=sorted(regs+added,key=lambda r:(r["data"],r["veiculo"],r["titulo"]),reverse=True)
base.write_text(json.dumps(out,ensure_ascii=False,indent=1),encoding="utf-8")
with open(c.CSV_PATH,"w",newline="",encoding="utf-8-sig") as f:
    w=csv.writer(f,delimiter=";")
    w.writerow(["Data","Veículo","Título","Termos encontrados","Resumo","Link","Situação editorial"])
    for r in out:
        if not r.get("descartada"):
            w.writerow([c.br(r["data"]),r["veiculo"],r["titulo"],", ".join(r["termos"]),r.get("resumo",""),r["link"],c.situacao_editorial(r)])
from collections import Counter
counts=dict(Counter(x["resultado"] for x in audit))
Path("auditoria/validacao-ampliacao-newsapi.json").write_text(json.dumps({"originais":len(regs),"novas":len(added),"total":len(out),"resultados":counts,"candidatas":audit},ensure_ascii=False,indent=2),encoding="utf-8")
print("BALANCO",json.dumps(counts,ensure_ascii=False),"originais",len(regs),"novas",len(added),"total",len(out))
