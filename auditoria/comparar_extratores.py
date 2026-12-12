"""Experimento de extração: compara duas técnicas sobre o mesmo HTML.
Somente evidências; não escreve no acervo, cache persistente ou Supabase.
"""
import collections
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

def diversificar(regs, limite, vistos):
    saida, dominios = [], set()
    for r in sorted(regs, key=lambda x: (x.get("data", ""), x.get("link", "")), reverse=True):
        url = c.limpar_url(r["link"])
        dom = c.dominio_de(url)
        if url in vistos or dom in dominios:
            continue
        dominios.add(dom)
        vistos.add(url)
        saida.append(r)
        if len(saida) == limite:
            break
    return saida

def amostra(registros):
    regs = [r for r in registros if elegivel(r)]
    vistos = set()
    # Segunda rodada: intervalo mais antigo, para não repetir as pendências de 09–11/12.
    pend = [r for r in regs if c.situacao_editorial(r) == "pendente" and not r.get("verificada")
            and r.get("data", "") < "2026-12-09"]
    pos = [r for r in regs if c.situacao_editorial(r) == "valida" and r.get("verificada")
           and c.cita(c.norm(r.get("titulo", ""))) and r.get("data", "") < "2026-12-09"
           and c.dominio_de(r["link"]) not in {"fies.pro.br"}]
    neg = [r for r in regs if r.get("descartada") and r.get("verificada")
           and any(m in c.norm(r.get("motivo", "")) for m in ("sem men", "nao cita", "sem vinculo"))]
    incidental = [r for r in regs if r.get("descartada") and r.get("verificada")
                  and any(m in c.norm(r.get("motivo", "")) for m in ("incidental", "credencial"))]
    return [(grupo, r) for grupo, candidatos, limite in
            (("pendente", pend, 12), ("controle_positivo", pos, 4),
             ("controle_sem_mencao", neg, 5), ("controle_incidental", incidental, 3))
            for r in diversificar(candidatos, limite, vistos)]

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
    caminho = ROOT / "dados/clipping.json"
    antes = caminho.read_bytes()
    regs = json.loads(antes)
    resultados = []
    for grupo, r in amostra(regs):
        item = {"grupo": grupo, "titulo": r["titulo"], "veiculo": r["veiculo"],
                "data": r["data"], "url": c.limpar_url(r["link"]),
                "situacao_preservada": c.situacao_editorial(r)}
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
    resumo = {grupo: dict(collections.Counter(r["comparacao"] for r in resultados if r["grupo"] == grupo))
              for grupo in ("pendente", "controle_positivo", "controle_sem_mencao", "controle_incidental")}
    relatorio = {"gerado_em": datetime.now(timezone.utc).isoformat(),
                 "versao_trafilatura": trafilatura.__version__, "total": len(resultados),
                 "resumo": resumo, "decisoes_automaticas": 0,
                 "nota": "Segunda rodada: pendências anteriores a 09/12; controles ampliados. Amostra exploratória por domínio; controles baseados no acervo, não em nova leitura humana. Sem HTML ou texto integral persistido. Nenhuma revisão editorial modificada.",
                 "itens": resultados}
    Path("comparacao-extratores.json").write_text(json.dumps(relatorio, ensure_ascii=False, indent=2), encoding="utf-8")
    print("RESUMO", json.dumps(resumo, ensure_ascii=False), flush=True)

if __name__ == "__main__":
    main()
