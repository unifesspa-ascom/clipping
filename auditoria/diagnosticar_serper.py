"""Diagnóstico Serper v4: duas pesquisas e até duas resoluções, sem importar notícias.
Compara buscas web recentes com o acervo estático; testa o endpoint oficial /resolve.
Não segue links opacos diretamente nem registra tokens de redirecionamento.
"""
import json
import os
import sys
import time
import urllib.request
import urllib.error
import urllib.parse
from datetime import datetime, timezone
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import coletar as c

class SemRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def endereco(link):
    """Aceita URL direta ou destino HTTP(S) explícito em redirect Google."""
    link = c.limpar_url(link)
    if not link:
        return "", "invalido"
    p = urllib.parse.urlsplit(link)
    dom = c.dominio_de(link)
    if dom == "google.com" or dom.endswith(".google.com"):
        if p.path in ("/url", "/goto"):
            for k, v in urllib.parse.parse_qsl(p.query):
                if k in ("url", "q"):
                    dest = c.limpar_url(v)
                    d = c.dominio_de(dest)
                    if dest and d != "google.com" and not d.endswith(".google.com"):
                        return dest, "destino_explicito"
        return "", "google_opaco"
    return link, "direto"

def chave_url(link):
    link = c.limpar_url(link)
    if not link:
        return ""
    p = urllib.parse.urlsplit(link)
    return (c.dominio_de(link), p.path.rstrip("/"), tuple(sorted(urllib.parse.parse_qsl(p.query))))

def auditar(item, base_urls, base_titulos):
    titulo = str(item.get("title") or "").strip()
    link, tipo = endereco(item.get("link"))
    dom = c.dominio_de(link) if link else ""
    reg = {"titulo": titulo, "veiculo": dom, "dominio": dom, "link": link, "resumo": ""}
    motivo = ""
    if link:
        if c.eh_rede_social(link):
            motivo = "rede_social"
        elif c.eh_proprio(reg):
            motivo = "site_proprio"
        elif dom == "gov.br" or dom.endswith(".gov.br"):
            motivo = "site_governamental_revisar_escopo"
        elif not c.eh_materia(link) or urllib.parse.urlsplit(link).path in ("", "/"):
            motivo = "pagina_nao_materia"
        elif c.motivo_nao_jornalistico(reg):
            motivo = "nao_jornalistico"
    existentes = base_urls.get(chave_url(link), []) if link else []
    t = c.norm(titulo)
    similares = base_titulos.get(t, []) if t else []
    if not similares and len(t) >= 35:
        similares = [r for k, rs in base_titulos.items() if len(k) >= 35 and (k.startswith(t) or t.startswith(k)) for r in rs]
    return {"titulo": titulo, "url": link, "tipo_url": tipo, "dominio": dom,
            "data_informada": item.get("date"), "motivo_escopo": motivo,
            "mencao_metadados": c.cita(c.norm(titulo+" "+str(item.get("snippet") or ""))),
            "ja_no_acervo": bool(existentes),
            "fontes_acervo": sorted({str(f) for r in existentes for f in r.get("fontes", [])}),
            "titulos_semelhantes": [{"veiculo": r.get("veiculo"), "titulo": r.get("titulo"), "link": r.get("link")} for r in similares[:5]]}

def main():
    token = os.environ.get("SERPER_API_KEY")
    if not token:
        print("SERPER_API_KEY ausente")
        return 1
    original = (ROOT/"dados/clipping.json").read_bytes()
    base = json.loads(original)
    base_urls, base_titulos = {}, {}
    for r in base:
        k = chave_url(r.get("link"))
        if k:
            base_urls.setdefault(k, []).append(r)
        t = c.norm(r.get("titulo") or "")
        if t:
            base_titulos.setdefault(t, []).append(r)
    # Controles puros; nenhum acesso externo.
    assert endereco("https://www.google.com/url?q=https%3A%2F%2Fexample.com%2Fa")[0] == "https://example.com/a"
    assert endereco("https://www.google.com/goto?url=CAESxyz") == ("", "google_opaco")
    assert chave_url("https://www.example.com/a/?utm_source=x") == chave_url("http://example.com/a")
    opener = urllib.request.build_opener(SemRedirect)
    filtros = " -site:unifesspa.edu.br -site:instagram.com -site:facebook.com -site:youtube.com -site:linkedin.com -site:tiktok.com"
    rel = {"versao": 4, "base_registros": len(base), "limite_buscas": 2, "limite_resolucoes": 2, "testes": [],
           "nota": "Metadados de pesquisa; datas e pertinência não confirmadas. Não inclui cadastros manuais do Supabase. Sem paginação ou retries."}
    parar = False
    for janela in ("qdr:w",):
        for termo in c.TERMOS_BASE:
            item = {"modo": "search", "termo": termo, "janela": janela}
            try:
                payload = {"q": '"'+termo+'"'+filtros, "gl": "br", "hl": "pt-br", "num": 10, "tbs": janela}
                req = urllib.request.Request("https://google.serper.dev/search",
                    data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                    headers={"X-API-KEY": token, "Content-Type": "application/json"}, method="POST")
                with opener.open(req, timeout=30) as response:
                    data = json.load(response)
                if not isinstance(data, dict) or not isinstance(data.get("organic"), list):
                    raise ValueError("estrutura inesperada")
                brutos = [dict(x) for x in data["organic"] if isinstance(x, dict)]
                opacos = [(i, x.get("link")) for i, x in enumerate(brutos)
                          if endereco(x.get("link"))[1] == "google_opaco"]
                resolucao = {"solicitados": len(opacos), "resolvidos": 0, "chamadas": 0}
                if opacos:
                    resolucao["chamadas"] = 1
                    try:
                        req_resolve = urllib.request.Request("https://google.serper.dev/resolve",
                            data=json.dumps({"links": [link for _, link in opacos]}).encode("utf-8"),
                            headers={"X-API-KEY": token, "Content-Type": "application/json"}, method="POST")
                        with opener.open(req_resolve, timeout=65) as response:
                            resp = json.load(response)
                        if not isinstance(resp, dict) or not isinstance(resp.get("links"), list) or len(resp["links"]) != len(opacos):
                            raise ValueError("estrutura inesperada")
                        resolucao.update(status="ok", creditos=resp.get("credits") if isinstance(resp.get("credits"), (int,float)) else None,
                                         retry_after=resp.get("retryAfter") if isinstance(resp.get("retryAfter"), (int,float)) else None)
                        for (i, _), dest in zip(opacos, resp["links"]):
                            url, tipo = endereco(dest)
                            if url:
                                brutos[i]["link"] = url
                                resolucao["resolvidos"] += 1
                    except urllib.error.HTTPError as exc:
                        resolucao.update(status="erro", http=exc.code)
                        parar = True
                    except Exception as exc:
                        resolucao.update(status="erro", tipo=type(exc).__name__)
                        parar = True
                itens = [auditar(x, base_urls, base_titulos) for x in brutos]
                item["resolucao"] = resolucao
                creditos = data.get("credits")
                item.update(status="ok", total=len(itens), creditos=creditos if isinstance(creditos,(int,float)) else None, itens=itens)
            except urllib.error.HTTPError as exc:
                item.update(status="erro", http=exc.code)
                parar = True
            except Exception as exc:
                item.update(status="erro", tipo=type(exc).__name__)
                parar = True
            rel["testes"].append(item)
            if parar:
                break
            time.sleep(1)
        if parar:
            break
    assert (ROOT/"dados/clipping.json").read_bytes() == original
    rel["chamadas"] = len(rel["testes"])
    rel["chamadas_resolve"] = sum(t.get("resolucao", {}).get("chamadas", 0) for t in rel["testes"])
    rel["gerado_em"] = datetime.now(timezone.utc).isoformat()
    Path("diagnostico-serper.json").write_text(json.dumps(rel, ensure_ascii=False, indent=2), encoding="utf-8")
    print("SERPER_DIAGNOSTICO", json.dumps(rel, ensure_ascii=False), flush=True)
    return int(parar)

if __name__ == "__main__":
    sys.exit(main())
