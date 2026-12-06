"""Diagnostica a disponibilidade das fontes regionais sem alterar o acervo."""
import json, sys
import xml.etree.ElementTree as ET
from pathlib import Path
from datetime import date,timedelta
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import coletar as c

def main():
    report=[]
    for site,nome in c.LOCAIS_WORDPRESS.items():
        result={"site":site,"veiculo":nome}
        for tipo,fn in (
            ("api",lambda: c.consulta_wp_rest(site,nome,"Unifesspa",date.today()-timedelta(days=7),avisos=avisos)),
            ("rss",lambda: c.consulta_wordpress(site,nome,"Unifesspa",date.today()-timedelta(days=7))),
            ("feed",lambda: c.consulta_feed(site,nome,date.today()-timedelta(days=7),avisos=avisos))):
            avisos=[]
            try:
                rows=fn()
                result[tipo]={"status":"aviso" if avisos else "ok","retornos":len(rows),"avisos":avisos}
            except Exception as exc:
                result[tipo]={"status":"falha","tipo":type(exc).__name__,"avisos":avisos}
        report.append(result)
        print(nome, json.dumps({k:v for k,v in result.items() if k not in ("site","veiculo")},ensure_ascii=False),flush=True)
    Path("diagnostico-cobertura.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
if __name__=="__main__":
    main()
