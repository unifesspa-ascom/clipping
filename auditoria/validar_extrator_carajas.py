"""Validação do extrator com páginas públicas; sem alterações no acervo."""
import json
import sys
import time
import urllib.request
import urllib.robotparser
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import coletar

ORIGIN = "https://carajasemfoco.com.br"
CONTROLES = {"10611": 0, "10607": 1, "10540": 1}

def main():
    robot = urllib.robotparser.RobotFileParser()
    try:
        with urllib.request.urlopen(urllib.request.Request(ORIGIN+"/robots.txt", headers={"User-Agent":coletar.UA}), timeout=20) as res:
            robot.parse(res.read(500000).decode("utf-8","replace").splitlines())
    except Exception as exc:
        report = {"robots":"indisponível","erro":coletar.diagnostico_erro(exc), "controles":{}, "itens":[], "validacao_confirmada":False}
        Path("validacao-carajas.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
        print(json.dumps(report,ensure_ascii=False,indent=2))
        raise SystemExit("Robots indisponível: validação não executada.")
    regs = json.loads((ROOT/"dados/clipping.json").read_text(encoding="utf-8"))
    itens = []
    for reg in regs:
        url = reg.get("link","")
        if reg.get("dominio") != "carajasemfoco.com.br" or coletar.dominio_de(url) != "carajasemfoco.com.br":
            continue
        id_ = url.split("/noticia/")[-1].split("/")[0]
        status = coletar.situacao_editorial(reg)
        if status not in {"pendente","valida"} and id_ not in CONTROLES:
            continue
        item = {"id":id_, "url":url, "situacao_anterior":status}
        if not robot.can_fetch(coletar.UA,url):
            item["resultado"] = "robots_nao_autoriza"
        else:
            time.sleep(max(2,robot.crawl_delay(coletar.UA) or 0))
            try:
                coletar.CACHE_TEXTOS.clear()
                sit, leitura = coletar.verificar(reg)
                item.update({"resultado":sit,"mencoes":leitura.get("m",0),
                             "corpo_confirmado":leitura.get("corpo_confirmado",False),
                             "diagnostico":leitura.get("diagnostico_leitura","")})
            except Exception as exc:
                item.update({"resultado":"erro","erro":coletar.diagnostico_erro(exc)})
        itens.append(item)
    controles = {}
    for item in itens:
        if item["id"] in CONTROLES:
            esperado = CONTROLES[item["id"]]
            controles[item["id"]] = (item.get("diagnostico") == "corpo_identificado_template_carajas"
                and item.get("corpo_confirmado") and bool(item.get("mencoes")) == bool(esperado)
                and item["resultado"] == ("sim" if esperado else "nao"))
    report = {"controles":controles,"resumo":dict(Counter(x["resultado"] for x in itens)),"itens":itens,
              "validacao_confirmada":set(controles) == set(CONTROLES) and all(controles.values())}
    print(json.dumps(report,ensure_ascii=False,indent=2))
    Path("validacao-carajas.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    if set(controles) != set(CONTROLES) or not all(controles.values()):
        raise SystemExit("Controle não confirmado; não integrar automaticamente.")
if __name__ == "__main__":
    main()
