"""Diagnóstico de canais públicos; não coleta nem modifica matérias."""
import json
import time
import urllib.error
import urllib.request
import urllib.parse
from pathlib import Path

DOMINIOS = ("portalpebao.com.br", "carajasojornal.com.br", "sudesteparaense.com")
CANAIS = {"home": "/", "wordpress": "/wp-json/wp/v2/posts?per_page=1&_fields=link,title",
          "rss": "/feed/", "sitemap": "/sitemap_index.xml", "sitemap_wp": "/wp-sitemap.xml"}
UA = "ClippingASCOM/1.0 (diagnostico de canais publicos)"

def verificar(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "identity"})
    try:
        with urllib.request.urlopen(req, timeout=12) as resposta:
            inicio = resposta.read(4096).lstrip().lower()
            return {"status": resposta.status, "destino": resposta.geturl(),
                    "tipo": resposta.headers.get_content_type(),
                    "parece_rss": b"<rss" in inicio or b"<feed" in inicio,
                    "parece_json": inicio.startswith(b"[") or inicio.startswith(b"{"),
                    "parece_sitemap": b"<sitemapindex" in inicio or b"<urlset" in inicio}
    except urllib.error.HTTPError as exc:
        return {"status": exc.code, "erro": type(exc).__name__,
                "retry_after": exc.headers.get("Retry-After", "") if exc.headers else ""}
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        motivo = getattr(exc, "reason", exc)
        return {"erro": type(exc).__name__, "motivo": type(motivo).__name__,
                "detalhe": str(motivo)[:160]}

def main():
    linhas = []
    for dominio in DOMINIOS:
        for host in (dominio, "www." + dominio):
            for canal, caminho in CANAIS.items():
                url = "https://" + host + caminho
                resultado = verificar(url)
                item = {"dominio": dominio, "host": host, "canal": canal, **resultado}
                linhas.append(item)
                print(json.dumps(item, ensure_ascii=False), flush=True)
                time.sleep(2)
                if resultado.get("status") in (429, 503):
                    # Respeita limitação do servidor e deixa os demais canais desse host para outra execução.
                    break
    Path("diagnostico-canais.json").write_text(json.dumps(linhas, ensure_ascii=False, indent=2), encoding="utf-8")

if __name__ == "__main__":
    main()
