"""Diagnóstico somente leitura do template de notícias. Sem persistência de HTML."""
import json
import re
import sys
import time
import urllib.request
import urllib.robotparser
from html.parser import HTMLParser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import coletar

ORIGIN = "https://carajasemfoco.com.br"
URLS = [
    ORIGIN + "/noticia/10611/universitarios-de-canaa-desenvolvem-jogo-para-ensinar-tecnologia",
    ORIGIN + "/noticia/10607/unifesspa-deixa-o-sisu-e-anuncia-selecao-propria-com-1-360-vagas-para-2027",
    ORIGIN + "/noticia/10540/maraba-tera-unidade-de-referencia-para-atendimento-a-populacao-trans",
]
class Estrutura(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.markers = []
        self.mentions = []
        self.headings = []
        self.void = coletar.ExtratorEditorial.VAZIOS
        self.texts = []
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        label = tag + "".join("." + x for x in (a.get("class") or "").split()[:5]) + ("#" + a["id"] if a.get("id") else "")
        if a.get("itemprop"):
            label += "[itemprop=" + a["itemprop"] + "]"
        if tag not in self.void:
            self.stack.append((tag, label))
    def handle_endtag(self, tag):
        for i in range(len(self.stack)-1,-1,-1):
            if self.stack[i][0] == tag:
                del self.stack[i:]
                break
    def handle_data(self, data):
        if any(tag in {"script","style","head","noscript"} for tag,_ in self.stack):
            return
        n = coletar.norm(data)
        path = [label for _, label in self.stack[-9:]]
        if any(tag == "h1" for tag,_ in self.stack):
            self.headings.append(path)
        if "o conteudo de cada comentario" in n or "mostrar mais comentarios" in n:
            self.markers.append(path)
        if coletar.cita(n):
            self.mentions.append(path)

def main():
    report = {"robots":None, "paginas":[]}
    robot = urllib.robotparser.RobotFileParser()
    try:
        req = urllib.request.Request(ORIGIN + "/robots.txt", headers={"User-Agent":coletar.UA})
        with urllib.request.urlopen(req, timeout=20) as r:
            robot.parse(r.read(500000).decode("utf-8","replace").splitlines())
        report["robots"] = "consultado"
    except Exception as exc:
        report["robots"] = "indisponível: " + type(exc).__name__
        print(json.dumps(report,ensure_ascii=False,indent=2))
        return
    for url in URLS:
        item = {"url":url}
        try:
            if not robot.can_fetch(coletar.UA,url):
                item["status"] = "não autorizado por robots.txt"
                report["paginas"].append(item)
                continue
            time.sleep(max(2, robot.crawl_delay(coletar.UA) or 0))
            raw = coletar.baixar(url).decode("utf-8","replace")
            parser = Estrutura()
            parser.feed(raw)
            body, confirmado = coletar.extrair_editorial(raw)
            item.update({"status":"lido", "h1":parser.headings[:3], "limite_comentarios":parser.markers[:4],
                         "caminhos_mencoes":parser.mentions[:20],
                         "extrator_atual":{"corpo_confirmado":confirmado,"mencoes":coletar.mencoes(coletar.norm(body)),
                                           "comprimento":len(body)},
                         "articleBody_presente":bool(re.search(r'"articleBody"\\s*:',raw))})
        except Exception as exc:
            item["status"] = "inconclusivo: " + coletar.diagnostico_erro(exc)
        report["paginas"].append(item)
    print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__ == "__main__":
    main()
