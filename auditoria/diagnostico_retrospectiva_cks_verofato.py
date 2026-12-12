"""Diagnóstico somente leitura: retrospectiva WordPress e estrutura de sitemaps."""
import html
import json
import re
import time
import unicodedata
import urllib.parse
import urllib.request
import urllib.robotparser
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path

AGENT = "ClippingUnifesspa/1.0 (diagnostico institucional)"
START, END = "2026-01-01", "2026-12-12"
TERMS = ("Unifesspa", "Universidade Federal do Sul e Sudeste do Pará")
ROOT = Path(__file__).resolve().parents[1]
PORTALS = ("https://cksonline.com.br", "https://ver-o-fato.com.br")
SITEMAPS = ("https://cksonline.com.br/news-sitemap.xml",
            "https://estadodoparaonline.com/sitemap-noticias.xml")
MAX_PAGES = 20
robots = {}

def request(url):
    p = urllib.parse.urlsplit(url)
    origin = f"{p.scheme}://{p.netloc}"
    if origin not in robots:
        rp = urllib.robotparser.RobotFileParser()
        with urllib.request.urlopen(urllib.request.Request(origin + "/robots.txt", headers={"User-Agent": AGENT}), timeout=20) as resp:
            rp.parse(resp.read(500000).decode("utf-8", "replace").splitlines())
        robots[origin] = rp
    if not robots[origin].can_fetch(AGENT, url):
        raise PermissionError("robots.txt não autoriza")
    time.sleep(max(1.0, robots[origin].crawl_delay(AGENT) or 0))
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENT}), timeout=30) as resp:
        raw = resp.read(15_000_001)
        if len(raw) > 15_000_000:
            raise ValueError("resposta acima do limite")
        return raw, resp.headers

class Plain(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.skip = 0
    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.skip += 1
    def handle_endtag(self, tag):
        if tag in ("script", "style") and self.skip:
            self.skip -= 1
    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)

def plain(s):
    p = Plain()
    p.feed(s or "")
    return " ".join(" ".join(p.parts).split())

def norm(s):
    s = unicodedata.normalize("NFKD", html.unescape(s or ""))
    s = "".join(c for c in s if not unicodedata.combining(c))
    return " ".join(re.findall(r"[a-z0-9]+", s.lower()))

def urlkey(s):
    p = urllib.parse.urlsplit(s or "")
    return p.netloc.lower().removeprefix("www.") + p.path.rstrip("/")

def domain(s):
    return urllib.parse.urlsplit(s).netloc.lower().removeprefix("www.")

def titlekey(s):
    return norm(re.sub(r"\s*[-–|]\s*(CKS Online|Ver-o-Fato)\s*$", "", s, flags=re.I))

def mentions(s):
    n = norm(s)
    return sum(len(re.findall(r"\b" + re.escape(norm(t)) + r"\b", n)) for t in TERMS)

def main():
    base = json.loads((ROOT / "dados/clipping.json").read_text(encoding="utf-8"))
    excl = json.loads((ROOT / "dados/exclusoes_confirmadas.json").read_text(encoding="utf-8"))["itens"]
    urls = {urlkey(x["link"]) for x in base}
    titles = {(x.get("dominio", "").removeprefix("www."), titlekey(x["titulo"])) for x in base}
    excluded = {urlkey(x["url"]) for x in excl}
    results = {"base":len(base), "consultas":[], "candidatas":[], "sitemaps":[], "limite":"Busca textual de WordPress; não garante cobertura de todo o portal."}
    posts = {}
    for site in PORTALS:
        for term in TERMS:
            q = {"portal":site,"termo":term,"paginas":0,"retornos":0,"completa":False}
            try:
                seen = set()
                for page in range(1, MAX_PAGES+1):
                    params = {"search":term,"after":START+"T00:00:00","before":END+"T23:59:59",
                              "per_page":20,"page":page,"orderby":"date","order":"desc",
                              "_fields":"id,date,link,title,content"}
                    raw, headers = request(site+"/wp-json/wp/v2/posts?"+urllib.parse.urlencode(params))
                    data = json.loads(raw)
                    if not isinstance(data, list):
                        raise ValueError("resposta não é lista")
                    q["paginas"] += 1
                    q["retornos"] += len(data)
                    ids = {x["id"] for x in data}
                    if ids & seen:
                        raise ValueError("paginação repetida")
                    seen.update(ids)
                    for post in data:
                        date = post["date"][:10]
                        if START <= date <= END and domain(post["link"]) == domain(site):
                            posts[(site,post["id"])] = post
                    total_pages = headers.get("X-WP-TotalPages")
                    if (total_pages and page >= int(total_pages)) or len(data)<20:
                        q["completa"] = True
                        break
                if not q["completa"]:
                    q["aviso"] = "limite de páginas atingido"
            except Exception as exc:
                q["erro"] = f"{type(exc).__name__}: {str(exc)[:250]}"
            results["consultas"].append(q)
    results["unicos_wp"] = len(posts)
    counts = {}
    for (site, _), post in posts.items():
        title = plain(post["title"]["rendered"])
        link = post["link"]
        body = plain(post.get("content",{}).get("rendered",""))
        count = mentions(body)
        if urlkey(link) in urls or (domain(site), titlekey(title)) in titles:
            status = "ja_no_acervo"
        elif urlkey(link) in excluded:
            status = "exclusao_confirmada"
        elif count == 0:
            status = "sem_mencao_no_corpo"
        else:
            status = "candidata_revisao"
            results["candidatas"].append({"data":post["date"][:10],"titulo":title,"url":link,
                                         "mencoes_corpo":count,"mencoes_titulo":mentions(title)})
        counts[status] = counts.get(status,0)+1
    results["triagem"] = counts
    for address in SITEMAPS:
        info = {"url":address}
        try:
            raw,_ = request(address)
            root = ET.fromstring(raw)
            ns = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
            news = "{http://www.google.com/schemas/sitemap-news/0.9}"
            entries = list(root.iter(ns+"url"))
            valid = [x for x in entries if x.findtext(ns+"loc") and x.findtext(news+"news/"+news+"title") and x.findtext(news+"news/"+news+"publication_date")]
            info.update({"raiz":root.tag,"urls":len(entries),"metadados_news_completos":len(valid),
                         "datas_amostra":[x.findtext(news+"news/"+news+"publication_date") for x in valid[:5]]})
        except Exception as exc:
            info["erro"] = f"{type(exc).__name__}: {str(exc)[:250]}"
        results["sitemaps"].append(info)
    output = json.dumps(results,ensure_ascii=False,indent=2)
    Path("diagnostico-retrospectiva.json").write_text(output,encoding="utf-8")
    print(output)

if __name__ == "__main__":
    main()
