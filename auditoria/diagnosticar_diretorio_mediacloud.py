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
    alvos = [
        ("Portal Pebão", "portalpebao.com.br", "Pebão"),
        ("Carajás O Jornal", "carajasojornal.com.br", "Carajás"),
        ("Sudeste Paraense", "sudesteparaense.com", "Sudeste Paraense"),
        ("Portal Debate Carajás", "debatecarajas.com.br", "Debate Carajás"),
        ("Zé Dudu", "zedudu.com.br", "Zé Dudu"),
        ("Carajás em Foco", "carajasemfoco.com.br", "Carajás em Foco"),
        ("Gazeta Carajás", "gazetacarajas.com", "Gazeta Carajás"),
        ("Diário do Pará", "diariodopara.com.br", "Diário do Pará"),
    ]
    rel = {"gerado_em": datetime.now(timezone.utc).isoformat(),
           "buscas": [], "erros": [],
           "nota": "Pesquisa pelo nome no catálogo. Ausência nesta consulta não comprova ausência no índice. Uma fonte cadastrada não comprova cobertura de notícias."}
    for nome, alvo, termo in alvos:
        try:
            x = api.source_list(platform=DirectoryApi.PLATFORM_ONLINE_NEWS,
                                name=termo, limit=100, offset=0)
            fontes = [fonte(v) for v in x.get("results", [])]
            exatos = [v for v in fontes if dominio(v["homepage"] or "") == alvo]
            item = {"alvo": nome, "dominio": alvo, "termo": termo,
                    "total": x.get("count"), "truncada": bool(x.get("next")),
                    "correspondencias_dominio": exatos,
                    "candidatos": fontes}
            rel["buscas"].append(item)
        except Exception as exc:
            status = getattr(getattr(exc, "response", None), "status_code", None)
            rel["erros"].append({"alvo": nome, "tipo": type(exc).__name__, "http": status})
            if status in (401, 403, 429):
                break
    Path("diagnostico-diretorio-mediacloud.json").write_text(json.dumps(rel, ensure_ascii=False, indent=2), encoding="utf-8")
    print("CATALOGO_ALVOS", json.dumps(rel, ensure_ascii=False), flush=True)

if __name__ == "__main__":
    main()
