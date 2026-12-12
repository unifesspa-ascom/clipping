"""Consulta limitada ao catálogo Media Cloud, sem pesquisa de matérias.
Não grava dados de produção nem expõe tokens ou respostas brutas do SDK.
"""
import json
import os
import sys
from pathlib import Path
from datetime import datetime, timezone
from urllib.parse import urlsplit
from mediacloud.api import DirectoryApi

ATUAIS = (38379286, 38379250, 34412257)
FOCO = ("correiodecarajas.com.br", "portalpebao.com.br", "carajasojornal.com.br",
        "sudesteparaense.com", "debatecarajas.com.br", "zedudu.com.br", "portalcanaa.com.br",
        "carajasemfoco.com.br", "gazetacarajas.com", "an10.com.br",
        "dol.com.br", "oliberal.com", "diariodopara.com.br", "g1.globo.com",
        "portalamazonia.com", "tapajosdefato.com.br", "sumauma.com")
MAX_CHAMADAS = 8

def dominio(url):
    try:
        p = urlsplit(url if "://" in url else "https://" + url)
        return (p.hostname or "").removeprefix("www.").lower()
    except ValueError:
        return ""

def colecao(x):
    return {k: x.get(k) for k in ("id", "name", "platform", "monitored", "public")}

def fonte(x):
    return {k: x.get(k) for k in ("id", "name", "homepage", "pub_country", "pub_state",
                                     "primary_language", "media_type")}

def main():
    api = DirectoryApi(os.environ["MEDIACLOUD_API_TOKEN"])
    api.TIMEOUT_SECS = 25
    api.RATE_LIMIT_PER_MINUTE = 5
    chamadas = 0
    rel = {"gerado_em": datetime.now(timezone.utc).isoformat(),
           "colecoes_atuais": [], "buscas_catalogo": [], "amostras_fontes": [],
           "erros": [], "nota": "Metadados do catálogo, não cobertura de notícias. Amostras truncadas não comprovam ausência de fonte."}
    def consultar(nome, fn):
        nonlocal chamadas
        if chamadas >= MAX_CHAMADAS:
            return None
        chamadas += 1
        try:
            return fn()
        except Exception as exc:
            status = getattr(getattr(exc, "response", None), "status_code", None)
            rel["erros"].append({"operacao": nome, "tipo": type(exc).__name__, "http": status})
            # Parar em limitação ou erro de autorização, sem contornar cotas.
            if status in (401, 403, 429):
                chamadas = MAX_CHAMADAS
            return None
    for cid in ATUAIS:
        x = consultar("colecao_atual_"+str(cid), lambda cid=cid: api.collection(cid))
        if isinstance(x, dict):
            rel["colecoes_atuais"].append(colecao(x))
    for termo in ("Pará", "Brazil"):
        x = consultar("colecoes_"+termo, lambda termo=termo: api.collection_list(
            platform=DirectoryApi.PLATFORM_ONLINE_NEWS, name=termo, limit=100, offset=0))
        if isinstance(x, dict):
            rel["buscas_catalogo"].append({"termo": termo, "total": x.get("count"),
                "truncada": bool(x.get("next")), "colecoes": [colecao(v) for v in x.get("results", [])]})
    for cid in ATUAIS:
        x = consultar("fontes_"+str(cid), lambda cid=cid: api.source_list(
            collection_id=cid, limit=100, offset=0))
        if isinstance(x, dict):
            fontes = [fonte(v) for v in x.get("results", [])]
            encontradas = sorted({dominio(v["homepage"] or "") for v in fontes} & set(FOCO))
            rel["amostras_fontes"].append({"colecao_id": cid, "total": x.get("count"),
                "truncada": bool(x.get("next")), "quantidade_lida": len(fontes),
                "dominios_foco_encontrados": encontradas, "fontes": fontes})
    rel["limite_chamadas_metodos"] = MAX_CHAMADAS
    Path("diagnostico-diretorio-mediacloud.json").write_text(json.dumps(rel, ensure_ascii=False, indent=2), encoding="utf-8")
    resumo = dict(rel)
    resumo["amostras_fontes"] = [{k:v for k,v in a.items() if k!="fontes"} for a in rel["amostras_fontes"]]
    print("CATALOGO", json.dumps(resumo, ensure_ascii=False), flush=True)

if __name__ == "__main__":
    main()
