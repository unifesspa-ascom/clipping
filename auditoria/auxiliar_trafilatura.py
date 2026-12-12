"""Auditoria auxiliar de pendências, sem alterar o acervo ou revisões."""
import argparse
import collections
import csv
import json
import sys
import time
import urllib.error
import urllib.request
import urllib.parse
import urllib.robotparser
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import coletar as c
import trafilatura

UA = "ClippingASCOM/1.0"
MAX_BYTES = 4 * 1024 * 1024
ROBOTS = {}
DOMINIOS_BLOQUEADOS = set()
INTERVALO = 2

class AcessoIndisponivel(Exception):
    pass

class SemRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

OPENER = urllib.request.build_opener(SemRedirect)

def requisitar(url, limite=MAX_BYTES):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "identity"})
    with OPENER.open(req, timeout=12) as r:
        corpo = r.read(limite + 1)
        if len(corpo) > limite:
            raise AcessoIndisponivel("tamanho_excedido")
        return corpo, r.headers

def origem(url):
    p = urllib.parse.urlsplit(url)
    if p.scheme not in ("https", "http") or not p.hostname or p.username or p.password or p.port not in (None, 80, 443):
        raise AcessoIndisponivel("url_invalida")
    return f"{p.scheme}://{p.netloc}"

def robots_permite(url):
    host = origem(url)
    if host not in ROBOTS:
        parser = urllib.robotparser.RobotFileParser()
        try:
            bruto, _ = requisitar(host + "/robots.txt", 512000)
            parser.parse(bruto.decode("utf-8", "replace").splitlines())
            ROBOTS[host] = parser
        except urllib.error.HTTPError as exc:
            # 404/410 indicam ausência de robots.txt; outros códigos são inconclusivos.
            ROBOTS[host] = True if exc.code in (404, 410) else False
        except (OSError, AcessoIndisponivel):
            ROBOTS[host] = False
    regra = ROBOTS[host]
    return regra if isinstance(regra, bool) else regra.can_fetch(UA, url)

def baixar_pagina(url):
    # Não seguir redirecionamentos para outros domínios; não contornar restrições.
    dom = c.dominio_de(url)
    for _ in range(4):
        if dom in DOMINIOS_BLOQUEADOS:
            raise AcessoIndisponivel("dominio_suspenso_nesta_rodada")
        if c.dominio_de(url) != dom:
            raise AcessoIndisponivel("redirecionamento_externo")
        if not robots_permite(url):
            raise AcessoIndisponivel("robots_nao_autorizado_ou_indisponivel")
        regra = ROBOTS[origem(url)]
        atraso = regra.crawl_delay(UA) if not isinstance(regra, bool) else None
        if atraso and atraso > 10:
            raise AcessoIndisponivel("crawl_delay_superior_ao_orcamento")
        time.sleep(max(INTERVALO, atraso or 0))
        try:
            bruto, headers = requisitar(url)
        except urllib.error.HTTPError as exc:
            if exc.code in (401, 403, 429, 503):
                DOMINIOS_BLOQUEADOS.add(dom)
            if exc.code in (301, 302, 303, 307, 308) and exc.headers.get("Location"):
                url = urllib.parse.urljoin(url, exc.headers["Location"])
                continue
            raise
        if headers.get_content_type() not in ("text/html", "application/xhtml+xml"):
            raise AcessoIndisponivel("nao_html")
        return bruto, url
    raise AcessoIndisponivel("redirecionamentos_excedidos")

def elegivel(r):
    link = r.get("link", "")
    p = urllib.parse.urlsplit(link)
    return (p.scheme in ("http", "https") and bool(p.netloc) and p.path not in ("", "/")
            and not p.path.lower().endswith(".pdf") and c.dominio_de(link) != "news.google.com"
            and not c.eh_rede_social(link))

def selecionar(registros, inicio, fim, offset, limite):
    elegiveis = [r for r in registros if c.situacao_editorial(r) == "pendente"
                 and not r.get("verificada") and inicio <= r.get("data", "") <= fim
                 and elegivel(r) and c.limpar_url(r.get("link"))]
    vistos = set()
    fila = []
    for r in sorted(elegiveis, key=lambda r: (r["data"], r["veiculo"], r["titulo"]), reverse=True):
        url = c.limpar_url(r["link"])
        if url not in vistos:
            vistos.add(url)
            fila.append(r)
    return fila[offset:offset+limite], len(fila)


def analisar_html(reg, bruto, final):
    # Extrator original recebe os mesmos bytes, sem acessar a rede nem cache persistente.
    reg = dict(reg, link=final)
    c.CACHE_TEXTOS.clear()
    situacao, leitura = c.verificar(reg, lambda _url: bruto)
    c.CACHE_TEXTOS.clear()
    atual = {"situacao_tecnica": situacao, "legivel": bool(leitura.get("ok")),
             "corpo_confirmado": bool(leitura.get("corpo_confirmado")),
             "mencoes": leitura.get("m", 0), "bio": bool(leitura.get("bio")),
             "diagnostico": leitura.get("diagnostico_leitura", "")}
    texto = trafilatura.extract(bruto, url=final, favor_precision=True,
                                 include_comments=False, include_tables=False) or ""
    normal = c.norm(texto)
    mencoes = c.mencoes(normal)
    legivel = len(normal) >= 180
    bio = bool(mencoes and c.mencao_so_na_bio(normal))
    # Sem menção no texto extraído NÃO prova ausência de menção na página.
    nova = {"legivel": legivel, "caracteres": len(texto), "mencoes": mencoes, "bio": bio}
    evidencia_atual = atual["legivel"] and atual["corpo_confirmado"] and atual["mencoes"] > 0 and not atual["bio"] and situacao == "sim"
    evidencia_nova = legivel and mencoes > 0 and not bio
    if evidencia_nova and not evidencia_atual:
        comparacao = "candidata_nova_evidencia"
    elif evidencia_atual and not evidencia_nova:
        comparacao = "extrator_atual_preserva_evidencia"
    elif evidencia_atual and evidencia_nova:
        comparacao = "ambos_detectam_mencao"
    else:
        comparacao = "sem_evidencia_conclusiva"
    return {"atual": atual, "trafilatura": nova, "comparacao": comparacao}

def main():
    ap = argparse.ArgumentParser(description="Evidências para triagem humana; não altera registros.")
    ap.add_argument("--inicio", default="2026-01-01")
    ap.add_argument("--fim", default=datetime.now(timezone.utc).date().isoformat())
    ap.add_argument("--offset", type=int, default=0)
    ap.add_argument("--limite", type=int, default=12)
    args = ap.parse_args()
    from datetime import date
    if date.fromisoformat(args.inicio) > date.fromisoformat(args.fim):
        ap.error("intervalo invertido")
    if args.offset < 0 or not 1 <= args.limite <= 20:
        ap.error("offset >= 0; limite entre 1 e 20")
    caminho = ROOT / "dados/clipping.json"
    antes = caminho.read_bytes()
    regs = json.loads(antes)
    fila, total = selecionar(regs, args.inicio, args.fim, args.offset, args.limite)
    resultados = []
    for r in fila:
        item = {"titulo": r["titulo"], "veiculo": r["veiculo"],
                "data": r["data"], "url": c.limpar_url(r["link"]),
                "situacao_preservada": c.situacao_editorial(r),
                "id": c.id_da_pagina(r["titulo"], r["veiculo"])}
        try:
            bruto, final = baixar_pagina(r["link"])
            item.update(analisar_html(r, bruto, final))
        except AcessoIndisponivel as exc:
            item.update(comparacao="acesso_indisponivel", erro=str(exc))
        except Exception as exc:
            item.update(comparacao="erro", erro=c.diagnostico_erro(exc))
        resultados.append(item)
        print(json.dumps(item, ensure_ascii=False), flush=True)
    assert caminho.read_bytes() == antes
    resumo = dict(collections.Counter(r["comparacao"] for r in resultados))
    relatorio = {"gerado_em": datetime.now(timezone.utc).isoformat(),
                 "versao_trafilatura": trafilatura.__version__, "total_elegivel": total,
                 "inicio": args.inicio, "fim": args.fim, "offset": args.offset,
                 "total_analisado": len(resultados), "resumo": resumo,
                 "decisoes_automaticas": 0,
                 "nota": "Fila da base GitHub, sem acesso às revisões compartilhadas. Conferir a situação atual no painel. Não valida nem descarta notícias. Sem texto integral persistido.",
                 "itens": resultados}
    Path("resultado-trafilatura.json").write_text(json.dumps(relatorio, ensure_ascii=False, indent=2), encoding="utf-8")
    def segura(v):
        v = str(v)
        return "'" + v if v.lstrip().startswith(("=", "+", "-", "@")) or v.startswith(("\\t", "\\r")) else v
    with open("resultado-trafilatura.csv", "w", newline="", encoding="utf-8-sig") as out:
        w = csv.writer(out, delimiter=";")
        w.writerow(["ID", "Data", "Veículo", "Título", "URL", "Resultado técnico",
                    "Menções extrator atual", "Menções Trafilatura", "Erro", "Situação base"])
        for r in resultados:
            w.writerow([segura(v) for v in (r["id"], r["data"], r["veiculo"], r["titulo"],
                r["url"], r["comparacao"], r.get("atual", {}).get("mencoes", ""),
                r.get("trafilatura", {}).get("mencoes", ""), r.get("erro", ""), r["situacao_preservada"])])
    print("RESUMO", json.dumps(resumo, ensure_ascii=False), flush=True)

if __name__ == "__main__":
    main()
