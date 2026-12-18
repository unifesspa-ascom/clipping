#!/usr/bin/env python3
"""Coletor de clipping da Unifesspa (várias fontes, sem chave de acesso e sem custo).

Fontes:
  google    Google Notícias (busca por termo, em janelas de dias)
  bing      Bing Notícias (só devolve o último mês; serve para a rotina diária)
  gdelt     GDELT (base aberta de notícias; cobre cerca de 90 dias)
  locais    Busca no próprio site dos veículos locais (API do WordPress, ou o feed da pesquisa)
  sites     Google Notícias restrito a sites sem feed (DOL Carajás, Gazeta Carajás, G1 Pará)
  feeds     Feed geral dos veículos locais: tudo o que publicaram, filtrado aqui dentro
  sitemaps  Sitemap de notícias (últimas 48h) de veículos que não têm feed

Toda matéria nova é lida antes de entrar no clipping: a que não cita a universidade fica marcada
como descartada (não some, dá para ver e restaurar na página). A leitura também serve para guardar
o endereço real da matéria, a data que o site declara e o começo do texto.

Uso:
  python coletar.py --inicio 2026-01-01 --fim 2026-10-05      # histórico por período
  python coletar.py --dias 7                                  # rotina diária
  python coletar.py --reverificar                             # relê o que já está salvo, sem coletar
  python coletar.py --dias 30 --fontes bing,gdelt             # só algumas fontes
  python teste_coletar.py                                     # testes (não acessam a internet)

Os resultados ficam em dados/clipping.json e dados/clipping.csv. Rodar de novo
acrescenta o que for novo e não duplica o que já existe.
"""
import argparse, base64, csv, gzip, html, json, math, os, re, sys, time, unicodedata, urllib.error, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from datetime import date, datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from zoneinfo import ZoneInfo

FUSO_CLIPPING = ZoneInfo('America/Belem')

def hoje_local(agora=None):
    """Data civil de Marabá, independente do fuso do runner; cotas de APIs continuam em UTC."""
    return (agora if agora is not None else datetime.now(timezone.utc)).astimezone(FUSO_CLIPPING).date()


# ---- EDITE AQUI ------------------------------------------------------------
TERMOS = [
    "Unifesspa",
    "Universidade Federal do Sul e Sudeste do Pará",
]
# Todas as buscas institucionais usam os mesmos dois termos.
TERMOS_BASE = TERMOS[:]
TERMOS_SITES = TERMOS[:]
GDELT_BUSCA = "(" + " OR ".join(f'"{termo}"' for termo in TERMOS_BASE) + ")"

# Veículos locais com busca própria do WordPress (endereço do site -> nome no clipping).
# Para incluir outro veículo que use WordPress, acrescente uma linha.
LOCAIS_WORDPRESS = {
    "https://www.zedudu.com.br": "Zé Dudu",
    "https://correiodecarajas.com.br": "Correio de Carajás",
    "https://portalcanaa.com.br": "Portal Canaã",
    "https://portalpebao.com.br": "Portal Pebão",
    "https://hiroshibogea.com.br": "Blog do Hiroshi Bogéa",
    "https://debatecarajas.com.br": "Portal Debate Carajás",
    "https://pebinhadeacucar.com.br": "Pebinha de Açúcar",
    "https://fatoregional.com.br": "Fato Regional",
    "https://portalamazonia.com": "Portal Amazônia",
    "https://www.carajasojornal.com.br": "Carajás O Jornal",
    "https://www.infopebas.com": "Portal Infopebas",
    "https://chocopeba.com.br": "Portal Chocopeba",
    "https://sudesteparaense.com": "Sudeste Paraense",
    "https://www.canaanoticias.com.br": "Canaã Notícias",
    # Preservar os nomes históricos (domínio) para não alterar IDs editoriais.
    "https://paraonline.com.br": "paraonline.com.br",
    "https://portalpara24horas.com.br": "portalpara24horas.com.br",
    "https://radiocarajasfm.com.br": "radiocarajasfm.com.br",
    "https://paramais.com.br": "paramais.com.br",
    # Segunda etapa: nomes existentes no acervo, sem migração de IDs.
    "https://aprovinciadopara.com.br": "A Província do Pará",
    "https://redenoticiasdamazonia.com.br": "redenoticiasdamazonia.com.br",
    "https://paineldeempregospara.com.br": "paineldeempregospara.com.br",
    # Canais WordPress e RSS confirmados em 12/12/2026; preservar nomes históricos.
    "https://cksonline.com.br": "cksonline.com.br",
    "https://ver-o-fato.com.br": "Ver-o-Fato",
}
# RSS confirmado, sem API WordPress funcional.
LOCAIS_FEED_EXTRA = {"https://estadodoparaonline.com": "Estado do Pará Online"}
# Veículos com RSS indisponível no diagnóstico: manter o canal WordPress funcional.
LOCAIS_APENAS_API = {"https://portalamazonia.com"}
# Veículos sem feed: busca no Google Notícias e no Bing restrita ao site (domínio -> nome).
LOCAIS_SEM_FEED = {
    "an10.com.br": "Jornal A Notícia (AN10)",
    "gazetacarajas.com": "Gazeta Carajás",
    "dol.com.br": "DOL Carajás",
    "g1.globo.com/pa": "G1 Pará",
    # Sites que não permitem leitura automática direta (robots.txt) ou sem feed: só pela busca do Google e do Bing.
    "rondon-noticias.unifesspa.edu.br": "Rondon Notícias",
    "sindtifes.org.br": "Sindtifes-PA",
    "adunifesspa.org.br": "ADUNIFESSPA",
    "blogdobranco.com": "Blog do Branco",
    "carajasemfoco.com.br": "Carajás em Foco",
    "xinguaraativa.com.br": "Xinguara Ativa",
    "plantaocanaa.com.br": "Plantão Canaã",
    "romanews.com.br": "Roma News",
    "agenciapara.com.br": "Agência Pará",
    "oliberal.com": "O Liberal",
    "estadodoparaonline.com": "Estado do Pará Online",
    "belem.com.br": "Belém.com.br",  # acesso direto inconclusivo; apenas busca indexada
    "falaseriocarajas.com.br": "Fala Sério Carajás",  # busca indexada; API/RSS não confirmados
    "rbtv.com.br": "Rede Brasil de Televisão",
    "diariodopara.com.br": "Diário do Pará",
    "portalvocenews.com.br": "Você News",
    "uruatapera.com": "Uruá-Tapera",
    "portalespia.com.br": "Portal Espia",
    "portalavancapara.com.br": "Portal Avança Pará",
    "portalcanaanoticias.com.br": "Portal Canaã Notícias",
    "afnoticias.com.br": "AF Notícias",
    "radioberokanfm.com.br": "Berokan FM",
    "agazetadotapajos.com.br": "A Gazeta do Tapajós",
}
# Buscas independentes da API/RSS do portal, enquanto diagnosticamos seus canais diretos.
LOCAIS_FALLBACK_BUSCA = {
    "portalpebao.com.br": "Portal Pebão",
    "carajasojornal.com.br": "Carajás O Jornal",
    "sudesteparaense.com": "Sudeste Paraense",
}
# Quando o domínio aparece em qualquer fonte, o veículo recebe sempre o mesmo nome.
NOMES_POR_DOMINIO = {
    # Nomes históricos confirmados em dados/veiculos_sem_nome.json.
    "paraonline.com.br": "paraonline.com.br",
    "portalpara24horas.com.br": "portalpara24horas.com.br",
    "radiocarajasfm.com.br": "radiocarajasfm.com.br",
    "paramais.com.br": "paramais.com.br",
    "aprovinciadopara.com.br": "A Província do Pará",
    "redenoticiasdamazonia.com.br": "redenoticiasdamazonia.com.br",
    "paineldeempregospara.com.br": "paineldeempregospara.com.br",
    "zedudu.com.br": "Zé Dudu",
    "correiodecarajas.com.br": "Correio de Carajás",
    "portalcanaa.com.br": "Portal Canaã",
    "portalpebao.com.br": "Portal Pebão",
    "gazetacarajas.com": "Gazeta Carajás",
    "hiroshibogea.com.br": "Blog do Hiroshi Bogéa",
    "debatecarajas.com.br": "Portal Debate Carajás",
    "pebinhadeacucar.com.br": "Pebinha de Açúcar",
    "fatoregional.com.br": "Fato Regional",
    "portalamazonia.com": "Portal Amazônia",
    "rondon-noticias.unifesspa.edu.br": "Rondon Notícias",
    "sindtifes.org.br": "Sindtifes-PA",
    "adunifesspa.org.br": "ADUNIFESSPA",
    "blogdobranco.com": "Blog do Branco",
    "carajasemfoco.com.br": "Carajás em Foco",
    "carajasojornal.com.br": "Carajás O Jornal",
    "infopebas.com": "Portal Infopebas",
    "chocopeba.com.br": "Portal Chocopeba",
    "an10.com.br": "Jornal A Notícia (AN10)",
    "sudesteparaense.com": "Sudeste Paraense",
    "canaanoticias.com.br": "Canaã Notícias",
    "xinguaraativa.com.br": "Xinguara Ativa",
    "plantaocanaa.com.br": "Plantão Canaã",
    "romanews.com.br": "Roma News",
    "agenciapara.com.br": "Agência Pará",
    "oliberal.com": "O Liberal",
    "estadodoparaonline.com": "Estado do Pará Online",
    "rbtv.com.br": "Rede Brasil de Televisão",
    "diariodopara.com.br": "Diário do Pará",
    "dol.com.br": "DOL Carajás",
    "g1.globo.com": "G1",
    "valor.globo.com": "Valor Econômico",
    "folha.uol.com.br": "Folha de S.Paulo",
    "uol.com.br": "UOL Notícias",
    "cnnbrasil.com.br": "CNN Brasil",
    "otempo.com.br": "O Tempo",
    "bbc.com": "BBC",
    "brasil247.com": "Brasil 247",
    "theconversation.com": "The Conversation",
    "esquerdadiario.com.br": "Esquerda Diário",
    "revistacenarium.com.br": "Revista Cenarium",
    "tribunadosertao.com.br": "Tribuna do Sertão",
    "correiodopovo.com.br": "Correio do Povo",
    "gazetadigital.com.br": "Gazeta Digital",
    "infoeducacao.com.br": "InfoEducação",
    "ver-o-fato.com.br": "Ver-o-Fato",
    "cksonline.com.br": "cksonline.com.br",
    "belem.com.br": "Belém.com.br",
    "falaseriocarajas.com.br": "Fala Sério Carajás",
    "horabrasil.com.br": "Hora Brasil",
    "guaranyjunior.com.br": "Portal Guarany Júnior",
    "pebsp.com": "PEBSP Portal de Educação",
    "mpf.mp.br": "Ministério Público Federal",
    "andifes.org.br": "Andifes",
    "cptnacional.org.br": "CPT Nacional",
    "ufopa.edu.br": "Ufopa",
    "ufca.edu.br": "UFCA",
    "parauapebas.pa.gov.br": "Prefeitura de Parauapebas",
    "portalvocenews.com.br": "Você News",
    "uruatapera.com": "Uruá-Tapera",
    "portalespia.com.br": "Portal Espia",
    "portalavancapara.com.br": "Portal Avança Pará",
    "portalcanaanoticias.com.br": "Portal Canaã Notícias",
    "afnoticias.com.br": "AF Notícias",
    "radioberokanfm.com.br": "Berokan FM",
    "agazetadotapajos.com.br": "A Gazeta do Tapajós",
}
# Alertas do Google entregues em feed RSS. Criados na conta natalia.travassos@unifesspa.edu.br,
# em google.com/alerts, com "Enviar para: Feed RSS" e "Quantos: Ver todos". Para acrescentar um termo,
# crie o alerta lá e cole aqui o endereço do feed (o ícone de RSS ao lado do alerta).
ALERTAS_RSS = {
    "https://www.google.com/alerts/feeds/00735056655681025845/16891666913238257414": "Unifesspa",
    "https://www.google.com/alerts/feeds/00735056655681025845/13212456898336066722":
        "Universidade Federal do Sul e Sudeste do Pará",
}
# Nome por domínio e começo do caminho, para quando o mesmo site tem editoria com nome próprio.
# A regra do caminho é testada antes da regra do domínio.
NOMES_POR_CAMINHO = {
    "g1.globo.com/pa": "G1 Pará",
}
# Sitemap de notícias (lista o que o site publicou nas últimas 48h, com título e data).
# Serve para veículos sem feed, que só apareciam pela busca do Google.
SITEMAPS_NOTICIAS = {
    "https://www.gazetacarajas.com/sitemap-news.xml": "Gazeta Carajás",
    "https://cksonline.com.br/news-sitemap.xml": "cksonline.com.br",
    "https://estadodoparaonline.com/sitemap-noticias.xml": "Estado do Pará Online",
}
# Limites por canal: diagnóstico de 12/12 encontrou 13 e 83 entradas, respectivamente.
LIMITES_LEITURA_SITEMAP = {"https://estadodoparaonline.com/sitemap-noticias.xml": 100}
# Veículos próprios da universidade: não entram no clipping (é o que a imprensa publica sobre ela).
DOMINIOS_IGNORADOS = ["unifesspa.edu.br"]
# Exceções: veículos de dentro da universidade que a ASCOM quer acompanhar mesmo assim.
DOMINIOS_PERMITIDOS = ["rondon-noticias.unifesspa.edu.br"]
# Redes sociais: não são imprensa (é o Instagram/Facebook/YouTube de qualquer pessoa ou página, não
# cobertura jornalística), e a maioria nem pode ser lida pela verificação de texto (pede login ou
# JavaScript) — por isso ficavam "a classificar" para sempre em vez de serem descartadas. Nunca entram
# no clipping, mesmo quando citam a universidade.
DOMINIOS_REDES_SOCIAIS = [
    "instagram.com", "facebook.com", "fb.com", "fb.watch", "m.facebook.com",
    "youtube.com", "youtu.be", "twitter.com", "x.com", "tiktok.com",
    "linkedin.com", "threads.net", "pinterest.com", "t.me", "telegram.me", "kwai.com",
]
LIMITE_FEED = 100        # o Google devolve no máximo ~100 itens por consulta
LIMITE_GDELT = 250       # máximo de artigos por consulta do GDELT
PAUSA = 1.5              # segundos entre consultas, para não sobrecarregar o serviço
GDELT_TENTATIVAS = 6
GDELT_ORCAMENTO = 600     # segundos por tarefa, inclusive subdivisões de período
PAUSA_GDELT = 6          # o GDELT pede no mínimo 5 segundos entre consultas
LIMITE_PAGINAS_CURRENTS = 5  # plano gratuito: até 100 resultados por termo
LIMITE_PAGINAS_GNEWS = 5      # plano gratuito: até 50 resultados por termo
LIMITES_REQUISICOES_API = {"currents": 200, "gnews": 40, "tavily": 4}
REQUISICOES_API = {}
USO_APIS = {}
USO_APIS_VALIDO = True
USO_APIS_ATIVO = False
MAX_PAGINAS_WP = 40      # páginas de 10 itens por termo e veículo local
DIAS_GDELT = 90          # janela que o GDELT consegue consultar
DIAS_BING = 30           # janela que o Bing Notícias consegue consultar
MAX_PAGINAS_FEED = 2       # páginas do feed geral de cada veículo local
LIMITE_LEITURA_EXTRA = 25  # matérias lidas por consulta de feed/sitemap para decidir se citam a universidade
LIMITE_CACHE = 6000        # endereços guardados no cache de leitura
CACHE_VERSAO = 7           # mudou o jeito de ler a página: o que foi lido pela regra antiga é lido de novo
FONTES = ["google", "bing", "gdelt", "currents", "gnews", "locais",
          "sites", "feeds", "sitemaps", "alertas", "mediacloud", "tavily"]
FONTES_ROTINA = [fonte for fonte in FONTES if fonte not in {"gnews", "currents", "gdelt"}]
# Verificação do texto: a busca (principalmente a do Google e a do GDELT, que às vezes devolvem
# matéria que não fala da universidade mesmo com o termo entre aspas) traz matérias que não falam da
# universidade. Antes de entrar no clipping, o texto da matéria é lido e conferido; quando não dá para
# ler, o título e o resumo que a própria busca já trouxe servem de pista. O que não cita a Unifesspa
# (ou não tem pista alguma de que cite) fica marcado como "descartada" (não some: dá para ver e
# restaurar na página, marcando "Mostrar matérias descartadas"). Link de rede social nunca entra.
VERIFICAR_TEXTO = True
PAUSA_VERIFICACAO = 1.0
# Aparece no texto da matéria (comparado sem acento e sem maiúsculas).
PADRAO_UNIVERSIDADE = re.compile(r"\bunifesspa\b|universidade federal do sul e sudeste do para")
# Nomes de dirigentes só valem quando a universidade também aparece: sozinho, um nome pega homônimo
# (há outros Francisco Ribeiro da Costa pelo Brasil) e a matéria entraria sem ser da Unifesspa.
PADRAO_DIRIGENTES = re.compile(
    r"\bfrancisco ribeiro da costa\b|\blucelia cardoso cavalcante\b|\blucelia cavalcante\b")

def mencoes(texto):
    """Quantas vezes a universidade é citada. Nome de dirigente conta junto, nunca sozinho."""
    n = len(PADRAO_UNIVERSIDADE.findall(texto))
    return n + len(PADRAO_DIRIGENTES.findall(texto)) if n else 0

def cita(texto):
    return mencoes(texto) > 0
# Endereços que não são matéria: páginas de tag, de categoria, de autor e listas paginadas, que os
# alertas do Google às vezes devolvem ("Arquivos IEEE", "Página: 6940").
PADRAO_NAO_MATERIA = re.compile(
    r"/(tag|tags|categoria|category|autor|author|page|pagina|arquivo|arquivos|busca|search|feed)(/|$)"
    r"|[?&]s=", re.I)
# Títulos de matérias que só listam locais de votação etc.: a Unifesspa aparece apenas como endereço.
PADRAO_INCIDENTAL = re.compile(
    r"zona eleitoral|locais? de votacao|resultado das eleicoes|apuracao|boca de urna|"
    r"confira a agenda dos presidenciaveis")
# Credencial de quem assina o texto (não quem é notícia): aparece sobretudo no fim de colunas e
# artigos assinados, dizendo a formação de quem escreveu, sem relação com o assunto da matéria
# (ex.: "... bacharela em Direito pela Unifesspa e leitora voraz"). "Professor(a)" fica de fora de
# propósito: normalmente é cobertura de verdade sobre alguém ("o professor Fulano, da Unifesspa,
# foi premiado..."), não uma bio de quem assina.
PADRAO_BIO_AUTOR = re.compile(
    r"\b(?:formad\w*|graduad\w*|graduand\w*|bacharel\w*|mestr[ae]\w*|doutor[ae]\w*|discente\w*|"
    r"alun[ao]\w*)(?:\s+\w+){0,4}?\s+(?:pela|da|na|do)\s+unifesspa\b")

def mencao_so_na_bio(texto):
    """Verdadeiro quando toda menção à universidade está numa credencial de quem assina o texto
    (geralmente nos últimos parágrafos) e não sobraria menção nenhuma fora dela."""
    achados = list(PADRAO_BIO_AUTOR.finditer(texto))
    if not achados or not cita(texto):
        return False
    corte = len(texto) * 0.6  # a bio costuma ficar nos últimos 40% do texto
    if any(a.start() < corte for a in achados):
        return False
    return not cita(PADRAO_BIO_AUTOR.sub(" ", texto))
# ----------------------------------------------------------------------------

PASTA = Path(__file__).parent / "dados"
JSON_PATH, CSV_PATH = PASTA / "clipping.json", PASTA / "clipping.csv"
CACHE_PATH, RESUMO_PATH = PASTA / "cache_textos.json", PASTA / "ultima_coleta.json"
VEICULOS_PATH, REVISOES_PATH = PASTA / "veiculos_sem_nome.json", PASTA / "revisoes.json"
EXCLUSOES_PATH = PASTA / "exclusoes_confirmadas.json"
RESULTADOS_PATH = PASTA / "ultima_coleta_resultados.json"
USO_APIS_PATH = PASTA / "consumo_apis.json"
UA = "Mozilla/5.0 (compatible; ClippingASCOM/1.0)"


def espera_retentativa(valor, tentativa):
    """Interpreta Retry-After sem esperar indefinidamente; o fallback cresce até 30 segundos."""
    if valor:
        try:
            segundos = float(valor)
        except ValueError:
            try:
                limite = parsedate_to_datetime(valor)
                if limite.tzinfo is None:
                    limite = limite.replace(tzinfo=timezone.utc)
                segundos = (limite - datetime.now(timezone.utc)).total_seconds()
            except (TypeError, ValueError, OverflowError):
                segundos = None
        if segundos is not None:
            return max(0, segundos) if segundos <= 60 else None
    return min(5 * (2 ** tentativa), 30)


def baixar(url, cabecalhos=None):
    headers = {"User-Agent": UA, "Accept-Encoding": "identity"}
    headers.update(cabecalhos or {})
    req = urllib.request.Request(url, headers=headers)
    for tentativa in range(3):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return descompactar(r.read())
        except urllib.error.HTTPError as e:
            if e.code not in (429, 503) or tentativa == 2:
                raise
            espera = e.headers.get("Retry-After", "") if e.headers else ""
            segundos = espera_retentativa(espera, tentativa)
            if segundos is None:
                raise
            time.sleep(segundos)

def descompactar(dados):
    """Alguns servidores mandam a página compactada mesmo sem ser pedido (foi o caso do Metrópoles).
    Sem desfazer isso, o texto vira lixo binário e a verificação decide no escuro."""
    if dados[:2] == b"\x1f\x8b":
        try:
            return gzip.decompress(dados)
        except Exception:
            return dados
    return dados


def norm(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def dominio_de(url):
    """Domínio sem 'www.' de um endereço (vazio se não for possível)."""
    try:
        h = urllib.parse.urlparse(url if "//" in url else "//" + url).netloc.lower()
    except Exception:
        return ""
    return h[4:] if h.startswith("www.") else h


def data_rfc(txt):
    try:
        return parsedate_to_datetime(txt).date().isoformat()
    except Exception:
        return ""


def data_api(txt):
    try:
        valor = str(txt or "").strip()
        if not valor:
            return ""
        if len(valor) == 10:
            return date.fromisoformat(valor).isoformat()
        return datetime.fromisoformat(valor.replace("Z", "+00:00")).date().isoformat()
    except (TypeError, ValueError, OverflowError):
        return ""


def _item(titulo, veiculo, dominio, data, link, resumo=""):
    dom = dominio_de(dominio) if dominio else ""
    return {"titulo": (titulo or "").strip(), "veiculo": (veiculo or "").strip(),
            "dominio": dom, "data": data, "link": (link or "").strip(),
            "resumo": limpar_resumo(resumo)}

def limpar_resumo(txt, limite=240):
    """Primeiras linhas da matéria, sem marcação, para a jornalista classificar o tom sem abrir o link."""
    txt = html.unescape(re.sub(r"(?s)<[^>]+>", " ", txt or ""))
    txt = re.sub(r"\s+", " ", txt).strip()
    if len(txt) > limite:
        txt = txt[:limite].rsplit(" ", 1)[0] + "..."
    return txt


# ---- Fonte 1: Google Notícias ----------------------------------------------
def consulta(termo, ini, fim, baixar_fn=baixar, site=None):
    """Itens do feed para um termo entre ini (inclusive) e fim (exclusive).
    Com site, restringe a busca a esse site (ex.: dol.com.br)."""
    base = termo if '"' in termo else f'"{termo}"'   # termo com aspas próprias é usado como foi escrito
    q = f'{base}' + (f' site:{site}' if site else '') + f' after:{ini.isoformat()} before:{fim.isoformat()}'
    url = "https://news.google.com/rss/search?" + urllib.parse.urlencode(
        {"q": q, "hl": "pt-BR", "gl": "BR", "ceid": "BR:pt-419"})
    raiz = ET.fromstring(baixar_fn(url))
    itens = []
    for it in raiz.iter("item"):
        titulo = (it.findtext("title") or "").strip()
        src = it.find("source")
        veiculo = (src.text or "").strip() if src is not None else ""
        dominio = (src.get("url") or "") if src is not None else ""
        if veiculo and titulo.endswith(" - " + veiculo):
            titulo = titulo[: -len(veiculo) - 3].strip()
        itens.append(_item(titulo, veiculo, dominio, data_rfc(it.findtext("pubDate")),
                           it.findtext("link")))
    return itens


def janelas(ini, fim, passo):
    d = ini
    while d <= fim:
        yield d, min(d + timedelta(days=passo), fim + timedelta(days=1))
        d += timedelta(days=passo)


def coletar_janela(termo, ini, fim, baixar_fn, avisos, site=None):
    itens = consulta(termo, ini, fim, baixar_fn, site)
    time.sleep(PAUSA if baixar_fn is baixar else 0)
    if len(itens) >= LIMITE_FEED and (fim - ini).days > 1:
        meio = ini + timedelta(days=(fim - ini).days // 2)
        return (coletar_janela(termo, ini, meio, baixar_fn, avisos, site)
                + coletar_janela(termo, meio, fim, baixar_fn, avisos, site))
    if len(itens) >= LIMITE_FEED:
        avisos.append(f"{termo} em {ini}: pode haver mais itens que o limite do feed")
    return itens


# ---- Fonte 2: Bing Notícias --------------------------------------------------
def consulta_bing(termo, intervalo, baixar_fn=baixar, site=None):
    """Bing Notícias em RSS. intervalo: 8 = últimos 7 dias, 9 = últimos 30 dias."""
    base = termo if '"' in termo else f'"{termo}"'
    q = base + (f' site:{site}' if site else '')
    url = "https://www.bing.com/news/search?" + urllib.parse.urlencode(
        {"q": q, "format": "rss", "setlang": "pt-BR", "cc": "BR", "qft": f'interval="{intervalo}"'})
    raiz = ET.fromstring(baixar_fn(url))
    itens = []
    for it in raiz.iter("item"):
        link = (it.findtext("link") or "").strip()
        qs = urllib.parse.parse_qs(urllib.parse.urlparse(link).query)
        real = qs.get("url", [link])[0]                   # o Bing embrulha o endereço real em 'url='
        veiculo = ""
        for ch in it:
            if ch.tag.split("}")[-1] == "Source":
                veiculo = (ch.text or "").strip()
        itens.append(_item((it.findtext("title") or "").strip(), veiculo, real,
                           data_rfc(it.findtext("pubDate")), real, it.findtext("description") or ""))
    return itens


# ---- Fonte 3: GDELT ----------------------------------------------------------
class GDELTRespostaInvalida(RuntimeError):
    pass


def gdelt_espera(retry_after, tentativa):
    """Respeita Retry-After em segundos ou data HTTP, sem encurtar o pedido."""
    fallback = min(15 * 2 ** tentativa, 240)
    if retry_after:
        try:
            segundos = float(retry_after)
        except ValueError:
            try:
                limite = parsedate_to_datetime(retry_after)
                if limite.tzinfo is None:
                    limite = limite.replace(tzinfo=timezone.utc)
                segundos = (limite - datetime.now(timezone.utc)).total_seconds()
            except (TypeError, ValueError, OverflowError):
                return fallback
        if math.isfinite(segundos):
            return max(PAUSA_GDELT, segundos)
    return fallback


def gdelt_baixar_uma_vez(url, timeout):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "identity"})
    with urllib.request.urlopen(req, timeout=timeout) as resposta:
        return descompactar(resposta.read())


def consulta_gdelt(termo, ini, fim, baixar_fn=baixar, prazo=None):
    """Consulta DOC, com uma única política de retry e orçamento próprio."""
    base = termo if '"' in termo else f'"{termo}"'
    q = f"{base} sourcelang:portuguese"
    url = "https://api.gdeltproject.org/api/v2/doc/doc?" + urllib.parse.urlencode({
        "query": q, "mode": "artlist", "format": "json", "maxrecords": LIMITE_GDELT, "sort": "datedesc",
        "startdatetime": ini.strftime("%Y%m%d") + "000000",
        "enddatetime": (fim - timedelta(days=1)).strftime("%Y%m%d") + "235959"})
    real = baixar_fn is baixar
    prazo = time.monotonic() + GDELT_ORCAMENTO if prazo is None else prazo
    for tentativa in range(GDELT_TENTATIVAS):
        restante = prazo - time.monotonic()
        if restante <= 0:
            raise TimeoutError("GDELT: orçamento de tempo esgotado")
        retry_after = ""
        try:
            corpo = (gdelt_baixar_uma_vez(url, min(30, restante)) if real else baixar_fn(url))
            corpo = corpo.decode("utf-8", "ignore").strip()
            try:
                dados = json.loads(corpo)
            except json.JSONDecodeError:
                dados = None
            if not isinstance(dados, dict) or not isinstance(dados.get("articles"), list):
                raise GDELTRespostaInvalida("GDELT: resposta inválida ou de limite/indisponibilidade")
            if any(not isinstance(a, dict) for a in dados["articles"]):
                raise GDELTRespostaInvalida("GDELT: lista de artigos inválida")
            break
        except urllib.error.HTTPError as exc:
            if exc.code not in (429, 502, 503, 504) or tentativa == GDELT_TENTATIVAS - 1:
                raise
            retry_after = exc.headers.get("Retry-After", "") if exc.headers else ""
            erro = exc
        except (GDELTRespostaInvalida, TimeoutError, urllib.error.URLError) as exc:
            if tentativa == GDELT_TENTATIVAS - 1:
                raise
            erro = exc
        espera = gdelt_espera(retry_after, tentativa)
        if espera >= prazo - time.monotonic():
            raise erro
        if real:
            time.sleep(espera)
    itens = []
    for a in dados["articles"]:
        sd = a.get("seendate", "")
        data = f"{sd[0:4]}-{sd[4:6]}-{sd[6:8]}" if len(sd) >= 8 else ""
        itens.append(_item(a.get("title"), a.get("domain"), a.get("domain") or a.get("url"),
                           data, a.get("url")))
    return itens


def coletar_gdelt(termo, ini, fim, baixar_fn, avisos, prazo=None):
    prazo = time.monotonic() + GDELT_ORCAMENTO if prazo is None else prazo
    itens = consulta_gdelt(termo, ini, fim, baixar_fn, prazo)
    if len(itens) >= LIMITE_GDELT and (fim - ini).days > 1:
        if baixar_fn is baixar:
            time.sleep(min(PAUSA_GDELT, max(0, prazo - time.monotonic())))
        meio = ini + timedelta(days=(fim - ini).days // 2)
        try:
            esquerda = coletar_gdelt(termo, ini, meio, baixar_fn, avisos, prazo)
            direita = coletar_gdelt(termo, meio, fim, baixar_fn, avisos, prazo)
            return esquerda + direita
        except (urllib.error.URLError, TimeoutError, GDELTRespostaInvalida) as exc:
            avisos.append(f"GDELT: subdivisão incompleta ({diagnostico_erro(exc)}); mantidos os resultados da consulta inicial, possivelmente truncados.")
            return itens
    if len(itens) >= LIMITE_GDELT:
        avisos.append(f"GDELT: limite de {LIMITE_GDELT} artigos atingido em {br(ini)}; "
                      "a resposta pode estar truncada.")
    if baixar_fn is baixar:
        time.sleep(min(PAUSA_GDELT, max(0, prazo - time.monotonic())))
    return itens


# ---- Fonte 4: busca própria de veículos locais (WordPress) ------------------
def consulta_wordpress(site, nome, termo, ini, baixar_fn=baixar):
    """Resultados da busca do próprio site (feed da pesquisa do WordPress), do mais novo para o mais antigo,
    até chegar a ini. A busca do site já filtra pelo termo."""
    base = termo if '"' in termo else f'"{termo}"'
    itens, vistos = [], set()
    for pag in range(1, MAX_PAGINAS_WP + 1):
        url = f"{site}/?" + urllib.parse.urlencode({"s": base, "feed": "rss2", "paged": pag})
        try:
            raiz = ET.fromstring(baixar_fn(url))
        except urllib.error.HTTPError as e:
            if e.code == 404 and pag > 1:  # página além do fim dos resultados
                break
            raise
        pagina = []
        for it in raiz.iter("item"):
            pagina.append(_item((it.findtext("title") or "").strip(), nome, it.findtext("link"),
                                data_rfc(it.findtext("pubDate")), it.findtext("link"),
                                it.findtext("description") or ""))
        pagina = [x for x in pagina if x["link"] not in vistos]
        if not pagina:   # fim dos resultados, ou site que ignora a paginação e repete a página
            break
        vistos.update(x["link"] for x in pagina)
        itens += pagina
        datas = [x["data"] for x in pagina if x["data"]]
        if datas and min(datas) < ini.isoformat():
            break
        time.sleep(PAUSA if baixar_fn is baixar else 0)
    return itens


# ---- Fonte 4b: API de busca do WordPress ------------------------------------
def consulta_wp_rest(site, nome, termo, ini, baixar_fn=baixar, avisos=None, fim=None):
    """Busca pela API do WordPress (/wp-json), mais confiável que o feed da pesquisa e já paginada.
    Devolve [] quando o site não tem a API aberta, e aí vale a busca antiga."""
    base = termo.strip('"')
    itens, vistos = [], set()
    fora_intervalo = 0
    for pag in range(1, MAX_PAGINAS_WP + 1):
        parametros = {"search": base, "per_page": 20, "page": pag, "orderby": "date", "order": "desc",
                      "after": ini.isoformat() + "T00:00:00",
                      "_fields": "link,title,date,excerpt"}
        if fim is not None:
            parametros["before"] = fim.isoformat() + "T23:59:59"
        url = f"{site}/wp-json/wp/v2/posts?" + urllib.parse.urlencode(parametros)
        try:
            dados = json.loads(baixar_fn(url).decode("utf-8", "ignore"))
        except Exception as exc:
            if avisos is not None:
                avisos.append(f'{nome}: WordPress API indisponível na página {pag} ({type(exc).__name__})')
            break
        if not isinstance(dados, list):
            if avisos is not None:
                avisos.append(f'{nome}: resposta WordPress inválida na página {pag}')
            break
        if not dados:
            break
        antes = len(vistos)
        datas_pagina = []
        for a in dados:
            titulo = html.unescape(re.sub(r"(?s)<[^>]+>", " ", (a.get("title") or {}).get("rendered", "")))
            if a.get("link") in vistos:
                continue
            vistos.add(a.get("link"))
            data = (a.get("date") or "")[:10]
            if data:
                datas_pagina.append(data)
            if data and (data < ini.isoformat() or (fim is not None and data > fim.isoformat())):
                fora_intervalo += 1
                continue
            itens.append(_item(titulo.strip(), nome, a.get("link"), data,
                               a.get("link"), (a.get("excerpt") or {}).get("rendered", "")))
        if len(vistos) == antes:   # página repetida
            if avisos is not None:
                avisos.append(f"{nome}: WordPress repetiu página {pag}; paginação interrompida.")
            break
        if len(datas_pagina) == len(dados) and max(datas_pagina) < ini.isoformat():
            break
        if len(dados) < 20:
            break
        time.sleep(PAUSA if baixar_fn is baixar else 0)
    else:
        if avisos is not None:
            avisos.append(f"{nome}: WordPress atingiu limite de {MAX_PAGINAS_WP} páginas.")
    if fora_intervalo and avisos is not None:
        avisos.append(f"{nome}: WordPress devolveu {fora_intervalo} resultados fora do intervalo apesar dos filtros.")
    return itens


def consulta_local(site, nome, termo, ini, baixar_fn=baixar, avisos=None, fim=None):
    """Busca no próprio veículo: tenta a API do WordPress e, se não houver, o feed da pesquisa."""
    itens = consulta_wp_rest(site, nome, termo, ini, baixar_fn, avisos, fim)
    if site in LOCAIS_APENAS_API:
        if not itens and avisos and any(f"{nome}: WordPress" in av for av in avisos):
            raise RuntimeError(f"{nome}: API indisponível")
        return itens
    return itens if itens else consulta_wordpress(site, nome, termo, ini, baixar_fn)


# ---- Fonte 6: feed geral dos veículos locais --------------------------------
def consulta_feed(site, nome, ini, baixar_fn=baixar, avisos=None):
    """Tudo o que o veículo publicou recentemente (feed geral), filtrado aqui dentro. Não depende da
    busca do site nem de o Google ter indexado a matéria."""
    itens, vistos = [], set()
    for pag in range(1, MAX_PAGINAS_FEED + 1):
        url = f"{site}/feed/" + (f"?paged={pag}" if pag > 1 else "")
        try:
            raiz = ET.fromstring(baixar_fn(url))
        except Exception as exc:
            if pag == 1:
                raise RuntimeError(f'{nome}: feed indisponível ({type(exc).__name__})') from None
            if avisos is not None:
                avisos.append(f'{nome}: feed interrompido na página {pag} ({type(exc).__name__})')
            break
        if raiz.tag != 'rss' or raiz.find('channel') is None:
            if pag == 1:
                raise ValueError(f'{nome}: formato RSS inválido')
            if avisos is not None:
                avisos.append(f'{nome}: formato RSS inválido na página {pag}')
            break
        pagina = [_item((it.findtext("title") or "").strip(), nome, it.findtext("link"),
                        data_rfc(it.findtext("pubDate")), it.findtext("link"),
                        it.findtext("description") or "")
                  for it in raiz.iter("item")]
        pagina = [x for x in pagina if x["link"] not in vistos]
        if not pagina:
            break
        vistos.update(x["link"] for x in pagina)
        itens += pagina
        if [x["data"] for x in pagina if x["data"]] and min(x["data"] for x in pagina if x["data"]) < ini.isoformat():
            break
        time.sleep(PAUSA if baixar_fn is baixar else 0)
    recentes = [x for x in itens if x["data"] >= ini.isoformat()]
    return filtrar_mencao(recentes, baixar_fn)


# ---- Fonte 7: sitemap de notícias -------------------------------------------
NS_MAPA = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
NS_NOTICIA = "{http://www.google.com/schemas/sitemap-news/0.9}"

def consulta_sitemap_news(endereco, nome, baixar_fn=baixar, avisos=None):
    """Matérias das últimas 48h declaradas pelo próprio site no sitemap de notícias, com título e data.
    É o caminho para veículos sem feed, que hoje só aparecem se o Google indexar."""
    raiz = ET.fromstring(baixar_fn(endereco))
    itens = []
    for u in raiz.iter(NS_MAPA + "url"):
        link = (u.findtext(NS_MAPA + "loc") or "").strip()
        noticia = u.find(NS_NOTICIA + "news")
        titulo = (noticia.findtext(NS_NOTICIA + "title") or "").strip() if noticia is not None else ""
        data = (noticia.findtext(NS_NOTICIA + "publication_date") or "")[:10] if noticia is not None else ""
        if link and titulo and data:
            itens.append(_item(titulo, nome, link, data, link))
    limite = LIMITES_LEITURA_SITEMAP.get(endereco, LIMITE_LEITURA_EXTRA)
    if avisos is not None and len(itens) > limite:
        avisos.append(f"{nome}: sitemap com {len(itens)} entradas; limite de {limite} leituras novas, além das páginas em cache e títulos pertinentes.")
    return filtrar_mencao(itens, baixar_fn, limite=limite)


# ---- Fonte 8: alertas do Google (entrega em feed RSS) -----------------------
NS_ATOM = "{http://www.w3.org/2005/Atom}"

def eh_materia(link):
    """Falso para página de tag, de categoria, de autor e lista paginada, que não são matéria."""
    try:
        caminho = urllib.parse.urlsplit(link)
    except Exception:
        return True
    return not PADRAO_NAO_MATERIA.search(caminho.path + "?" + caminho.query)


def consulta_alerta(endereco, termo, baixar_fn=baixar):
    """Matérias de um alerta do Google. O alerta já entrega o endereço real do veículo, a data e um
    trecho do texto, e alcança veículos que ninguém mapeou aqui."""
    raiz = ET.fromstring(baixar_fn(endereco))
    itens = []
    for e in raiz.iter(NS_ATOM + "entry"):
        marcado = e.findtext(NS_ATOM + "title") or ""
        titulo = re.sub(r"(?s)<[^>]+>", "", html.unescape(marcado)).strip()
        alvo = e.find(NS_ATOM + "link")
        bruto = alvo.get("href") if alvo is not None else ""
        try:   # o alerta embrulha o endereço real em 'url='
            link = urllib.parse.parse_qs(urllib.parse.urlsplit(bruto).query).get("url", [""])[0]
        except Exception:
            link = ""
        data = (e.findtext(NS_ATOM + "published") or "")[:10]
        if titulo and link and eh_materia(link):
            itens.append(_item(titulo, "", link, data, link, e.findtext(NS_ATOM + "content") or ""))
    return itens


# ---- Verificação do texto da matéria ----------------------------------------
# Cada matéria é lida uma única vez; o resultado fica guardado em dados/cache_textos.json,
# para que rodar de novo não custe nada.
CACHE_TEXTOS = {}

def carregar_cache():
    global CACHE_TEXTOS
    try:
        CACHE_TEXTOS = json.loads(CACHE_PATH.read_text(encoding="utf-8")) if CACHE_PATH.exists() else {}
    except Exception:
        CACHE_TEXTOS = {}
    return CACHE_TEXTOS

def salvar_cache():
    PASTA.mkdir(exist_ok=True)
    exclusoes = carregar_exclusoes()
    itens = [(k, v) for k, v in CACHE_TEXTOS.items() if limpar_url(k) not in exclusoes and limpar_url(v.get("final")) not in exclusoes][-LIMITE_CACHE:]
    CACHE_PATH.write_text(json.dumps(dict(itens), ensure_ascii=False), encoding="utf-8")

def limpar_url(url):
    """URL HTTP(S) absoluta sem rastreadores; vazia se o endereço for inválido."""
    if not isinstance(url, str) or not url.strip():
        return ""
    try:
        p = urllib.parse.urlsplit(url.strip())
        if p.scheme not in ("http", "https") or not p.hostname or p.username or p.password:
            return ""
        if any(ch.isspace() for ch in p.netloc):
            return ""
        _ = p.port
    except (ValueError, TypeError):
        return ""
    q = [(k, v) for k, v in urllib.parse.parse_qsl(p.query)
         if not k.lower().startswith(("utm_", "fbclid", "gclid", "amp"))]
    caminho = p.path.rstrip("/") or "/"
    return urllib.parse.urlunsplit((p.scheme, p.netloc.lower(), caminho, urllib.parse.urlencode(q), ""))

def carregar_exclusoes():
    """Referências mínimas de exclusões confirmadas: não são registros do clipping."""
    if not EXCLUSOES_PATH.exists():
        return set()
    bruto = json.loads(EXCLUSOES_PATH.read_text(encoding="utf-8"))
    itens = bruto["itens"]
    urls = {limpar_url(x["url"]) for x in itens}
    if "" in urls or len(urls) != len(itens):
        raise ValueError("Lista de exclusões inválida ou duplicada")
    return urls


def endereco_google(link, baixar_fn=baixar):
    """Endereço real de uma matéria cujo link é do Google Notícias (que só redireciona pelo navegador).
    Devolve '' se não conseguir."""
    try:
        id_ = urllib.parse.urlparse(link).path.rstrip("/").split("/")[-1]
        bruto = base64.urlsafe_b64decode(id_ + "=" * (-len(id_) % 4))
        # Formato antigo: o endereço vem escrito dentro do próprio código.
        m = re.search(rb"https?://[\x21-\x7e]+", bruto)
        if m and b"AU_yqL" not in bruto:
            return m.group(0).decode("ascii", "ignore")
        # Formato novo: pergunta ao próprio Google (mesma chamada que o navegador faz).
        pag = baixar_fn(f"https://news.google.com/rss/articles/{id_}").decode("utf-8", "ignore")
        ts = re.search(r'data-n-a-ts="(\d+)"', pag)
        sg = re.search(r'data-n-a-sg="([^"]+)"', pag)
        if not (ts and sg):
            return ""
        carga = ["Fbv4je", json.dumps(
            ["garturlreq", [["X", "X", ["X", "X"], None, None, 1, 1, "BR:pt-419", None, 1, None, None, None,
                             None, None, 0, 1], "X", "X", 1, [1, 1, 1], 1, 1, None, 0, 0, None, 0],
             id_, int(ts.group(1)), sg.group(1)]), None, "generic"]
        corpo = urllib.parse.urlencode({"f.req": json.dumps([[carga]])}).encode()
        req = urllib.request.Request(
            "https://news.google.com/_/DotsSplashUi/data/batchexecute", data=corpo,
            headers={"User-Agent": UA, "Content-Type": "application/x-www-form-urlencoded;charset=UTF-8"})
        with urllib.request.urlopen(req, timeout=30) as r:
            resp = r.read().decode("utf-8", "ignore")
        bloco = json.loads(resp.split("\n\n", 1)[1])
        return json.loads(bloco[0][2])[1]
    except Exception:
        return ""

def _sem_enfeite(pag, estrito):
    """Tira scripts e navegação. No modo estrito tira também cabeçalho e barra lateral, onde ficam
    menus e caixas de "veja também"; no modo largo eles ficam, porque é lá que às vezes está a citação."""
    tags = "script|style|noscript|svg|nav|footer|form" + ("|header|aside" if estrito else "")
    pag = re.sub(r"(?is)<(" + tags + r")\b.*?</\1>", " ", pag)
    return re.sub(r"(?is)<!--.*?-->", " ", pag)

def texto_do_html(pag, estrito=True):
    """Texto da página inteira, fora os enfeites. É nele que se procura a menção: a universidade
    costuma aparecer em lista ou tabela, que ficam fora de <article>."""
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"(?s)<[^>]+>", " ", _sem_enfeite(pag, estrito)))).strip()

class ExtratorEditorial(HTMLParser):
    """Extrai blocos semânticos, ignorando recomendações e elementos acessórios."""
    VAZIOS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}
    BLOQUEADOS = {"head", "script", "style", "noscript", "svg", "nav", "footer", "form", "aside"}
    ACESSORIOS = re.compile(r"(?:^|[\s_-])(?:related|recommendations?|recommended|recommendation|recirculation|sidebar|share|social|comments?|newsletter|advertisement|publicidade|leia[-_ ]tambem|veja[-_ ]tambem|noticias[-_ ]relacionadas|mais[-_ ]noticias)(?:$|[\s_-])", re.I)

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.pilha = []
        self.blocos = []
        self.geral = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        classes = " ".join(str(a.get(k) or "") for k in ("class", "id", "aria-label"))
        tokens = set((a.get("class") or "").split())
        bloqueio = (tag in self.BLOQUEADOS or bool(self.ACESSORIOS.search(classes)) or a.get("aria-hidden") == "true"
                    or bool(tokens & {"elementor-post", "elementor-widget-posts", "elementor-widget-theme-post-excerpt", "elementor-widget-theme-post-title", "elementor-widget-theme-post-navigation", "elementor-widget-nav-menu", "cmplz-cookiebanner", "addtoany_content"}))
        # Classes de layout do tema no body (ex.: ast-right-sidebar) não são barras laterais.
        if tag in {"html", "body"}:
            bloqueio = False
        bloco = None
        if not bloqueio and not any(x[1] for x in self.pilha):
            if tokens & {"elementor-widget-theme-post-content", "td-post-content", "entry-content"}:
                bloco = (5, [])
            elif tag == "article":
                bloco = (3, [])
            elif a.get("itemprop") == "articleBody" or re.search(r"(?:^|[\s_-])(?:article[-_]body|entry[-_]content|post[-_]content|materia[-_]texto|texto[-_]materia)(?:$|[\s_-])", classes, re.I):
                bloco = (4, [])
            elif tag == "main":
                bloco = (1, [])
            if bloco is not None:
                self.blocos.append(bloco)
        if tag not in self.VAZIOS:
            self.pilha.append((tag, bloqueio, bloco))

    def handle_endtag(self, tag):
        for i in range(len(self.pilha)-1, -1, -1):
            if self.pilha[i][0] == tag:
                del self.pilha[i:]
                break

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in self.VAZIOS:
            self.handle_endtag(tag)

    def handle_data(self, data):
        if any(x[1] for x in self.pilha):
            return
        self.geral.append(data)
        for _, _, bloco in self.pilha:
            if bloco is not None:
                bloco[1].append(data)

def extrair_editorial(pag):
    parser = ExtratorEditorial()
    try:
        parser.feed(pag)
    except Exception:
        return "", False
    candidatos = [(p, " ".join(" ".join(t).split())) for p, t in parser.blocos]
    candidatos = [(p, t) for p, t in candidatos if len(t) >= 180]
    if candidatos:
        p, t = max(candidatos, key=lambda x: (x[0], len(x[1])))
        return t, p >= 3
    return " ".join(" ".join(parser.geral).split()), False


def texto_principal(pag):
    """Só o corpo da matéria, para servir de resumo."""
    corpo = _sem_enfeite(pag, True)
    m = re.search(r"(?is)<article\b.*?</article>", corpo) or re.search(r"(?is)<main\b.*?</main>", corpo)
    if m:
        corpo = m.group(0)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"(?s)<[^>]+>", " ", corpo))).strip()

# Procura a própria menção (não a versão sem acento usada em mencoes()), para recortar o resumo em
# volta dela.
PADRAO_TRECHO = re.compile(
    r"unifesspa|sul\s+e\s+sudeste\s+do\s+par[áa]|francisco\s+ribeiro\s+da\s+costa|"
    r"luc[eé]lia\s+(?:cardoso\s+)?cavalcante", re.I)

def trecho_da_mencao(texto, janela=140):
    """Recorte do texto em volta da primeira menção à universidade. Boletins e colunas que reúnem
    vários assuntos numa só página (ex.: "Em Poucas Linhas") têm, no começo do texto, um assunto
    qualquer; sem isso, o resumo mostrava sempre esse começo, mesmo quando a Unifesspa só aparece
    bem mais adiante."""
    m = PADRAO_TRECHO.search(texto)
    if not m:
        return texto
    ini, fim = max(0, m.start() - janela), min(len(texto), m.end() + janela)
    trecho = texto[ini:fim]
    return ("(…) " if ini > 0 else "") + trecho + (" (…)" if fim < len(texto) else "")

def leu_de_verdade(titulo, texto):
    """A página lida é mesmo a matéria? Se o próprio título não aparece no texto, o que veio foi aviso
    de assinatura, página de erro ou lixo, e aí não dá para afirmar que a matéria não cita a universidade."""
    palavras = [p for p in norm(titulo).split() if len(p) > 3]
    if not palavras:
        return True
    achadas = sum(1 for p in palavras if p in texto)
    return achadas >= max(2, int(len(palavras) * 0.6))

def data_do_html(pag):
    """Data que a própria matéria declara (aaaa-mm-dd), ou '' se não houver.
    O GDELT grava a data em que viu a matéria, não a da publicação; esta corrige."""
    for padrao in (r'article:published_time"[^>]*content="([^"]+)"',
                   r'content="([^"]+)"[^>]*property="article:published_time"',
                   r'"datePublished"\s*:\s*"([^"]+)"'):
        m = re.search(padrao, pag, re.I)
        if not m:
            continue
        d = re.match(r"(\d{4})-(\d{2})-(\d{2})", m.group(1).strip())
        if d:
            try:
                achada = date.fromisoformat(d.group(0))
            except ValueError:
                continue
            if date(2000, 1, 1) <= achada <= hoje_local() + timedelta(days=1):
                return achada.isoformat()
    return ""

def ler_artigo(link, titulo="", baixar_fn=baixar):
    """Lê a matéria (uma vez só) e devolve o endereço real, o nº de menções, a data e o começo do texto."""
    guardado = CACHE_TEXTOS.get(link)
    if guardado and guardado.get("v") == CACHE_VERSAO and guardado.get("final") != "/":
        return guardado
    final = link if limpar_url(link) else ""
    if final and "news.google.com" == dominio_de(final):
        final = endereco_google(final, baixar_fn) or ""
    if not limpar_url(final):
        final = ""
    r = {"final": limpar_url(final), "m": 0, "pub": "", "ini": "", "ok": False, "v": CACHE_VERSAO}
    if final:
        try:
            bruto = descompactar(baixar_fn(final))
            try:
                pag = bruto.decode("utf-8")
            except UnicodeDecodeError:
                pag = bruto.decode("latin-1")
        except Exception as exc:
            pag = ""
            r["diagnostico_leitura"] = ("http_" + str(exc.code) if isinstance(exc, urllib.error.HTTPError) else type(exc).__name__)
        principal, estrutural = extrair_editorial(pag) if pag else ("", False)
        corpo = norm(principal)
        todo = norm(texto_do_html(pag, False)) if pag else ""
        n = mencoes(corpo)
        # Página vazia, bloqueio, muro de assinatura ou lixo compactado: não dá para concluir nada.
        # Com menção achada, a leitura serviu, mesmo que o resto da página tenha vindo capado.
        if len(todo) >= 300 and (n or leu_de_verdade(titulo, todo)):
            bruto_ini = principal
            r = {"final": limpar_url(final), "m": n, "pub": data_do_html(pag),
                 "ini": limpar_resumo(trecho_da_mencao(bruto_ini) if n else bruto_ini), "ok": True,
                 "margem": bool(not n and cita(todo)), "bio": bool(n and mencao_so_na_bio(corpo)),
                 "corpo_confirmado": estrutural,
                 "v": CACHE_VERSAO}
    if not final:
        r["diagnostico_leitura"] = "redirecionamento_nao_resolvido"
    elif r.get("ok"):
        r["diagnostico_leitura"] = "corpo_identificado" if r.get("corpo_confirmado") else "sem_bloco_editorial"
    else:
        r.setdefault("diagnostico_leitura", "pagina_insuficiente_ou_incompativel")
    CACHE_TEXTOS[link] = r
    return r

def filtrar_mencao(itens, baixar_fn=baixar, limite=LIMITE_LEITURA_EXTRA):
    """Fica só com as matérias que citam a universidade. Decide pelo título e pelo resumo; quando esses
    não bastam, lê o texto (até `limite` leituras novas por consulta; as já lidas antes não contam)."""
    fica, lidas = [], 0
    for it in itens:
        if cita(norm(it["titulo"] + " " + it.get("resumo", ""))):
            fica.append(it)
            continue
        if it["link"] not in CACHE_TEXTOS:
            if lidas >= limite:
                continue
            lidas += 1
            time.sleep(PAUSA_VERIFICACAO if baixar_fn is baixar else 0)
        r = ler_artigo(it["link"], it["titulo"], baixar_fn)
        if r["ok"] and r["m"]:
            fica.append(it)
    return fica

def pista_apenas_em_pagina_nao_editorial(reg, fonte):
    """Candidata de feed geral/sitemap sem pista no título/resumo e sem corpo confirmado.
    Não é descarte editorial: preservar metadados no diagnóstico para auditoria."""
    return (fonte.endswith((" (feed)", " (sitemap)"))
            and not reg.get("descartada") and not reg.get("verificada")
            and reg.get("diagnostico_leitura") == "sem_bloco_editorial"
            and bool(reg.get("mencoes"))
            and not cita(norm(reg["titulo"] + " " + reg.get("resumo", ""))))


def candidata_sem_vinculo(reg):
    """Sem evidência institucional: diagnóstico técnico, não descarte editorial."""
    return (not reg.get("descartada") and not reg.get("verificada")
            and not reg.get("evidencia_corpo") and not reg.get("mencoes")
            and not cita(norm(reg.get("titulo", "") + " " + (reg.get("resumo") or ""))))


def pista_apenas_em_recomendacao(reg):
    """Mantém no diagnóstico, não no acervo, indícios restritos a links relacionados.
    Nunca descarta matéria com título pertinente ou vínculo confirmado no corpo."""
    if reg.get("descartada") or reg.get("verificada") or reg.get("evidencia_corpo"):
        return False
    if cita(norm(reg.get("titulo", ""))):
        return False
    resumo = reg.get("resumo") or ""
    marcador = re.search(r"(?:^|\s)(?:leia\s+mais|veja\s+tamb[eé]m|not[ií]cias\s+relacionadas|conte[uú]do\s+relacionado)\s*:", resumo, re.I)
    return bool(marcador and not cita(norm(resumo[:marcador.start()]))
                and cita(norm(resumo[marcador.end():])))


def verificar(it, baixar_fn=baixar):
    """Confere se a matéria cita a Unifesspa. Devolve (situação, leitura):
    'sim', 'nao' (leu o texto e não achou, ou não há como ler e nem o título nem o resumo dão pista
    de que cite) ou '?' (não foi possível ler a matéria, mas título ou resumo dão algum indício)."""
    pista = norm(it["titulo"] + " " + it.get("resumo", ""))
    n_pista = mencoes(pista)
    r = ler_artigo(it["link"], it["titulo"], baixar_fn)
    if n_pista and not r["ok"]:
        return "?", dict(r, m=n_pista)
    if not r["ok"]:
        return "?", r
    if r["m"]:
        # Quando a única menção no texto é a credencial de quem assina (ex.: coluna de opinião que
        # termina com "bacharel pela Unifesspa"), não conta como cobertura da universidade.
        if r.get("bio"):
            return "nao", r
        return ("sim" if r.get("corpo_confirmado") else "?"), r
    if n_pista or r.get("margem") or not r.get("corpo_confirmado"):   # evidência insuficiente: revisar
        return "?", r
    return "nao", r

# Triagem conservadora: fontes explicitamente não jornalísticas revisadas na auditoria.
DOMINIOS_NAO_JORNALISTICOS = {
    "ocupabrasil.com.br",
    "forproex.ufrj.br",
    "even3.com.br",
    "revistas.ufg.br",
    "ojs.revistadcs.com",
    "govinfo.com.br",
    "ceps.ufpa.br",
    "studocu.com",
    "mapacultural.pa.gov.br",
    "cms.stf.jus.br",
    "aluno.com.br",
    "indigenascientistas.one",
    "scholar.google.fr",
    "somos.ufmg.br",
    "notadecorte.ia.br",
    "preprints.scielo.org",
    "seeklogo.com",
    "querolicitacao.com.br",
    "ojs.veredasjournal.com",
    "empresas.listapa.com.br",
    "mapadoacerto.com.br",
    "latindex.org",
    "vouprafaculdade.com.br",
    "sitedoenem.com.br",
    "livrosabertos.abcd.usp.br",
    "docsity.com",
    "cursosdoportal.com.br",
    "comperve.ufrn.br",
    "researchgate.net",
    "redeintegra.mec.gov.br",
    "portal.amelica.org",
    "pubs.acs.org",
    "hotmart.com",
    "wfkadvogados.com",
    "revistaaposta.com",
    "seletivo.profei.com.br",
    "proceedings.science",
    "revista.rbc.org.br",
    "gabaritopro.com",
    "fotto.com.br",
    "concursos.estrategia.com",
    "collegematcher.com",
    "sisusimulator.com.br",
    "jusbrasil.com.br",
    "enemhub.com.br",
    "superprof.co.mz",
    "educa.fcc.org.br",
    "reeleito.com.br",
    "plataformaassaad.com.br",
    "dialogosmediterranicos.com.br",
    "questoes.grancursosonline.com.br",
}

def motivo_nao_jornalistico(reg):
    """Identifica conteúdo inequivocamente fora do escopo, sem bloquear veículos novos."""
    dom = (reg.get("dominio") or dominio_de(reg.get("link", ""))).lower()
    titulo = norm(reg.get("titulo", ""))
    caminho = urllib.parse.unquote(urllib.parse.urlsplit(reg.get("link", "")).path).lower()
    if dom == "orcid.org" or dom.endswith(".orcid.org"):
        return "Conteúdo não jornalístico: perfil ou serviço ORCID."
    if dom.startswith("sigaa.") and caminho.startswith("/sigaa/public/docente/"):
        return "Conteúdo não jornalístico: perfil docente no SIGAA."
    if dom == "volitivo.com.br" or dom.endswith(".volitivo.com.br"):
        return "Conteúdo não jornalístico: banco de questões de concursos (Volitivo)."
    if caminho.endswith(".pdf") and (
            "/chamadas/" in caminho or "/editais/" in caminho or "/anais/" in caminho):
        return "Conteúdo não jornalístico: PDF de chamada, edital ou trabalho acadêmico."
    # Regras por tipo de página, não por palavras isoladas do título.
    if dom == "entretextosassessoria.com.br" and caminho.startswith("/grupos/"):
        return "Conteúdo não jornalístico: ficha de cadastro de grupo de pesquisa."
    if dom == "revista.unifacear.edu.br" and re.search(r"/article/view/\d+", caminho):
        return "Conteúdo não jornalístico: artigo científico em periódico."
    if dom == "trabalhopronto.com.br" and caminho.startswith("/graduacao/"):
        return "Conteúdo não jornalístico: catálogo de cursos de graduação."
    if dom == "valorfinal.com.br" and caminho.startswith(("/concursos/orgao/", "/concursos/edital/")):
        return "Conteúdo não jornalístico: cadastro ou reprodução estruturada de edital."
    if dom == "esabere.com" and caminho.startswith("/index.php/cadips/article/view/"):
        return "Conteúdo não jornalístico: artigo científico em periódico."
    if dom == "atlaspublico.com.br" and caminho.startswith("/regulacao/dou/"):
        return "Conteúdo não jornalístico: reprodução de ato do Diário Oficial da União."
    if (dom in {"revistaedugeo.com.br", "periodicorease.pro.br", "recima21.com.br", "educacaotecnologica.com.br"}
            and "/article/view/" in caminho):
        return "Conteúdo não jornalístico: artigo científico em periódico."
    if ((dom == "atlaspublico.com.br" and caminho.startswith(("/empresa/", "/concursos/")))
            or (dom == "stricto.social.br" and caminho.startswith("/estados/"))
            or (dom == "asmecbeneficios.com" and caminho.startswith("/entidades-vinculadas"))
            or (dom == "www2.mppa.mp.br" and caminho == "/estagio-de-nivel-superior.htm")
            or (dom == "hubpolitico.com.br" and "/proposicao/" in caminho)
            or (dom == "guiadeguarnicoes.com" and caminho == "/maraba-pa")
            or (dom == "mondru.com" and caminho.startswith(("/livros/", "/autores/")))
            or (dom == "ubi.pt" and caminho.startswith("/pessoa/"))
            or (dom == "embrapa.br" and "/equipe/-/empregado/" in caminho)):
        return "Conteúdo não jornalístico: cadastro, perfil, catálogo, guia ou página de consulta."
    if dom in DOMINIOS_NAO_JORNALISTICOS or dom.startswith("periodicos."):
        return "Conteúdo não jornalístico: fonte acadêmica, cadastro, documento ou serviço de consulta."
    if dom == "pciconcursos.com.br" and titulo.startswith("concursos com vagas"):
        return "Conteúdo não jornalístico: listagem de vagas."
    if titulo in ("noticias", "unifesspa o liberal", "noticias jader barbalho"):
        return "Conteúdo não jornalístico: página de índice ou categoria."
    return ""

def motivo_mencao_incidental(reg):
    """Resultados eleitorais por seção: universidade usada exclusivamente como local de votação."""
    titulo = norm(reg.get("titulo", ""))
    resumo = norm(reg.get("resumo", ""))
    link = reg.get("link", "")
    if ("g1.globo.com/pa/para/eleicoes/" in link
            and re.search(r"zona eleitoral|resultado da votacao|resultado das eleicoes", titulo + " " + resumo)
            and re.search(r"zona eleitoral|secao eleitoral", titulo + " " + resumo)):
        return "Menção incidental: universidade utilizada como local de votação."
    return ""


def higienizar_registros(regs):
    """Preserva os registros e seus identificadores, marcando apenas descartes novos."""
    n = 0
    for reg in regs:
        motivo = motivo_nao_jornalistico(reg) or motivo_mencao_incidental(reg)
        if motivo and not reg.get("descartada"):
            reg["descartada"] = True
            reg["motivo"] = motivo
            n += 1
    return n

def aplicar_verificacao(reg, baixar_fn=baixar):
    """Confere a matéria e aproveita a leitura para guardar o endereço real (no lugar do redirecionamento
    do Google), a data que o site declara e o começo do texto. Descarta quando leu a matéria e a
    universidade não aparece, quando é menção de passagem em lista de locais de votação e agenda,
    quando a única menção
    é a credencial de quem assina o texto, ou quando é link de rede social (Instagram, Facebook,
    YouTube etc.: não é imprensa)."""
    if reg.get("descarte_auditado") and reg.get("descartada"):
        return reg
    motivo_escopo = motivo_nao_jornalistico(reg) or motivo_mencao_incidental(reg)
    if motivo_escopo:
        reg["descartada"] = True
        reg["motivo"] = motivo_escopo
        return reg
    if reg.pop("motivo", None):  # resultado de uma verificação anterior: refaz do zero
        reg.pop("descartada", None)
    if eh_rede_social(reg.get("link", "")):
        reg["verificada"] = True
        reg["mencoes"] = 0
        reg["descartada"] = True
        reg["motivo"] = ("Link de rede social (Instagram, Facebook, YouTube etc.): o clipping "
                          "acompanha a imprensa, não publicações em redes sociais.")
        return reg
    situacao, r = verificar(reg, baixar_fn)
    reg["diagnostico_leitura"] = r.get("diagnostico_leitura", "indisponivel")
    reg["verificada"] = situacao != "?"
    reg["evidencia_corpo"] = bool(r.get("corpo_confirmado") and r.get("m") and situacao == "sim")
    reg["mencoes"] = r["m"]
    final_valido = limpar_url(r.get("final"))
    if final_valido and dominio_de(final_valido) != "news.google.com":
        reg["link"] = final_valido
        reg["dominio"] = dominio_de(final_valido)
        # O nome do veículo só é trocado quando não havia um de verdade: a página identifica cada
        # matéria por título e veículo, e trocar o nome perderia o tom já classificado pela jornalista.
        if not reg.get("veiculo") or reg["veiculo"] in ("Sem identificação", reg["dominio"]):
            padronizar(reg)
    if eh_rede_social(reg.get("link", "")):
        reg["descartada"] = True
        reg["motivo"] = "Link de rede social após redirecionamento."
        return reg
    motivo_escopo = motivo_nao_jornalistico(reg) or motivo_mencao_incidental(reg)
    if motivo_escopo:
        reg["descartada"] = True
        reg["motivo"] = motivo_escopo
        return reg
    if r.get("pub") and r["pub"] != reg.get("data") and not reg.get("data_fonte"):
        reg["data_feed"] = reg.get("data")
        reg["data"] = r["pub"]
    if r.get("ini") and r.get("corpo_confirmado") and situacao == "sim" and (not reg.get("resumo") or not cita(norm(reg["resumo"]))):
        # Troca o resumo (geralmente a descrição genérica trazida pela busca) pelo trecho lido na
        # própria matéria quando esse trecho de fato fala da Unifesspa e o resumo anterior não fala:
        # em boletins e colunas de vários assuntos (ex.: "Em Poucas Linhas"), a busca costuma trazer
        # a descrição do boletim inteiro, não do parágrafo que interessa.
        reg["resumo"] = r["ini"]
    if situacao == "nao":
        reg["descartada"] = True
        if r.get("bio"):
            reg["motivo"] = ("A Unifesspa só aparece na credencial de quem assina o texto (formação "
                              "ou vínculo), não no assunto da matéria.")
        elif r["ok"]:
            reg["motivo"] = "O texto da matéria não cita a Unifesspa."
    elif situacao == "?":
        reg["motivo"] = "Leitura inconclusiva; aguarda revisão editorial."
    elif situacao == "sim" and PADRAO_INCIDENTAL.search(norm(reg["titulo"])) \
            and not cita(norm(reg["titulo"])):
        reg["descartada"] = True
        reg["motivo"] = "Menção apenas incidental (local de votação ou lista de agenda)."
    return reg

# ---- Utilidades -------------------------------------------------------------
def eh_proprio(item):
    alvo = (item["dominio"] + " " + item["veiculo"]).lower()
    if any(d in alvo for d in DOMINIOS_PERMITIDOS):
        return False
    return any(d in alvo for d in DOMINIOS_IGNORADOS)


def eh_rede_social(link):
    """Verdadeiro para link do Instagram, Facebook, YouTube e afins: não é imprensa."""
    dom = dominio_de(link)
    return any(dom == d or dom.endswith("." + d) for d in DOMINIOS_REDES_SOCIAIS)


def lerdata(txt):
    """Aceita dd/mm/aaaa (padrão brasileiro) ou aaaa-mm-dd."""
    txt = txt.strip()
    if re.fullmatch(r"\d{1,2}/\d{1,2}/\d{4}", txt):
        d, m, a = map(int, txt.split("/"))
        return date(a, m, d)
    return date.fromisoformat(txt)


def br(d):
    """Data (objeto ou texto aaaa-mm-dd) em dd/mm/aaaa."""
    if isinstance(d, str):
        d = date.fromisoformat(d)
    return d.strftime("%d/%m/%Y")


def carregar():
    if JSON_PATH.exists():
        return json.loads(JSON_PATH.read_text(encoding="utf-8"))
    return []


def chave_url_editorial(link):
    """Reconhece URLs alternativas de uma mesma matéria do O Liberal pelo código do CMS."""
    u = urllib.parse.urlsplit(link or "")
    if u.hostname in ("oliberal.com", "www.oliberal.com"):
        m = re.search(r"-(1\.\d+)/?$", u.path)
        if m:
            return "oliberal.com:cms:" + m.group(1)
    return link


def consolidar_urls_iguais(regs):
    """Une cópias com título, veículo, data e identidade de URL, sem alterar IDs de revisão."""
    vistos = {}
    saida = []
    for reg in regs:
        chave = (reg.get("titulo"), reg.get("veiculo"), reg.get("data"), chave_url_editorial(reg.get("link")), reg.get("situacao_editorial"), reg.get("verificada"))
        if reg.get("descartada") or not reg.get("link") or chave not in vistos:
            saida.append(reg)
            if not reg.get("descartada") and reg.get("link"):
                vistos[chave] = reg
            continue
        anterior = vistos[chave]
        for campo in ("fontes", "termos"):
            anterior[campo] = list(dict.fromkeys(anterior.get(campo, []) + reg.get(campo, [])))
        for campo, valor in reg.items():
            if not anterior.get(campo) and valor:
                anterior[campo] = valor
    return saida


def situacao_editorial(reg):
    if reg.get("descartada") or reg.get("duplicata_de"):
        return "descartada"
    if reg.get("situacao_editorial") in ("valida", "pendente"):
        return reg["situacao_editorial"]
    # Imprensa e canais de instituições externas seguem o mesmo critério.
    if urllib.parse.urlsplit(reg.get("link", "")).path.lower().endswith(".pdf"):
        return "pendente"
    if not reg.get("verificada"):
        return "pendente"
    return "valida"


def resultado_coleta(reg, fonte, consulta, resultado, motivo=""):
    """Metadados de auditoria sem texto integral de matérias nem credenciais de APIs."""
    return {
        "fonte": fonte,
        "consulta": consulta,
        "data": str(reg.get("data") or "")[:10],
        "veiculo": (reg.get("veiculo") or "")[:120],
        "titulo": (reg.get("titulo") or "")[:500],
        "url": limpar_url(reg.get("link") or ""),
        "resultado": resultado,
        "motivo": (motivo or "")[:240],
    }


def salvar(regs):
    higienizar_registros(regs)
    regs[:] = consolidar_urls_iguais(regs)
    for reg in regs:
        g1 = nome_g1(reg.get("link", ""), reg.get("dominio", ""), reg.get("veiculo", ""))
        if g1:
            reg["veiculo_editorial"] = g1  # mantém veiculo original, usado no ID das revisões
        if not reg.get("descartada"):
            reg["situacao_editorial"] = situacao_editorial(reg)
    PASTA.mkdir(exist_ok=True)
    regs.sort(key=lambda r: (r["data"], r["veiculo"], r["titulo"]), reverse=True)
    JSON_PATH.write_text(json.dumps(regs, ensure_ascii=False, indent=1), encoding="utf-8")
    with open(CSV_PATH, "w", newline="", encoding="utf-8-sig") as f:   # utf-8-sig: abre certo no Excel
        w = csv.writer(f, delimiter=";")
        w.writerow(["Data", "Veículo", "Título", "Termos encontrados", "Resumo", "Link", "Situação editorial"])
        for r in regs:
            if r.get("descartada"):
                continue
            w.writerow([br(r["data"]), nome_g1(r.get("link", ""), r.get("dominio", ""), r["veiculo"]) or r["veiculo"], r["titulo"], ", ".join(r["termos"]),
                        r.get("resumo", ""), r["link"], situacao_editorial(r)])


class Indice:
    """Evita duplicar a mesma matéria vinda de fontes diferentes.
    Duas matérias são a mesma se tiverem o mesmo título e o mesmo veículo, ou o mesmo título e o mesmo
    domínio. Registros antigos (sem domínio) também casam por título e data."""

    def __init__(self, regs):
        self.por_veic, self.por_dom, self.por_data, self.por_url = {}, {}, {}, {}
        for r in regs:
            self.add(r)

    def add(self, r):
        t = norm(r["titulo"])
        url = chave_indice_url(r.get("link"))
        if url:
            anterior = self.por_url.get(url)
            if not anterior or not (anterior.get("verificada") and not anterior.get("descartada") and situacao_editorial(anterior) == "valida"):
                self.por_url[url] = r
        self.por_veic[t + "|" + norm(r["veiculo"])] = r
        if r.get("dominio"):
            self.por_dom[t + "|" + r["dominio"]] = r
        else:
            self.por_data[t + "|" + r["data"]] = r

    def achar(self, it):
        t = norm(it["titulo"])
        url = chave_indice_url(it.get("link"))
        exato = self.por_url.get(url) if url else None
        if exato:
            return exato
        candidato = (self.por_veic.get(t + "|" + norm(it["veiculo"]))
                     or (self.por_dom.get(t + "|" + it["dominio"]) if it["dominio"] else None)
                     or self.por_data.get(t + "|" + it["data"]))
        # Duas URLs editoriais reais distintas do G1 podem ser inserções independentes.
        if (candidato and dominio_de(url) == "g1.globo.com"
                and dominio_de(candidato.get("link", "")) == "g1.globo.com"
                and url != chave_indice_url(candidato.get("link"))):
            return None
        return candidato


G1_UFS = {
    "ac": "Acre",
    "al": "Alagoas",
    "ap": "Amapá",
    "am": "Amazonas",
    "ba": "Bahia",
    "ce": "Ceará",
    "df": "Distrito Federal",
    "es": "Espírito Santo",
    "go": "Goiás",
    "ma": "Maranhão",
    "mt": "Mato Grosso",
    "ms": "Mato Grosso do Sul",
    "mg": "Minas Gerais",
    "pa": "Pará",
    "pb": "Paraíba",
    "pr": "Paraná",
    "pe": "Pernambuco",
    "pi": "Piauí",
    "rj": "Rio de Janeiro",
    "rn": "Rio Grande do Norte",
    "rs": "Rio Grande do Sul",
    "ro": "Rondônia",
    "rr": "Roraima",
    "sc": "Santa Catarina",
    "sp": "São Paulo",
    "se": "Sergipe",
    "to": "Tocantins"
}
def nome_g1(link, dominio="", veiculo=""):
    """Distingue editorias por URL real, não pelo nome fornecido pelo agregador."""
    try:
        u = urllib.parse.urlsplit(link or "")
        host = (u.hostname or "").removeprefix("www.")
    except ValueError:
        return ""
    if host == "g1.globo.com":
        caminho = re.sub(r"^/google/amp(?=/)", "", u.path)
        partes = caminho.strip("/").split("/")
        if partes[:2] == ["pa", "santarem-regiao"]:
            return "G1 Santarém e Região"
        return "G1 " + G1_UFS[partes[0]] if partes[0] in G1_UFS else "G1"
    if host == "news.google.com" and dominio == "g1.globo.com":
        return veiculo if veiculo.startswith("G1 ") else "G1 — editoria não identificada"
    return ""


def chave_indice_url(link):
    """Identidade da publicação: a versão AMP do G1 é a mesma URL editorial."""
    url = limpar_url(link)
    if not url:
        return ""
    u = urllib.parse.urlsplit(url)
    if (u.hostname or "").removeprefix("www.") == "g1.globo.com":
        return urllib.parse.urlunsplit(("https", "g1.globo.com",
            re.sub(r"^/google/amp(?=/)", "", u.path), u.query, ""))
    return url


def nome_por_endereco(link, dominio=""):
    """Nome do veículo pelo domínio e, quando faz diferença, pelo começo do caminho (G1 Pará contra o
    G1 nacional). Devolve '' quando o domínio não está mapeado."""
    g1 = nome_g1(link, dominio)
    if g1:
        return g1
    dom = (dominio or dominio_de(link) or "").lower()
    if not dom:
        return ""
    caminho = ""
    try:
        partes = urllib.parse.urlsplit(link)
        if "news.google.com" not in partes.netloc:   # link ainda não resolvido: só o domínio serve
            caminho = partes.path
    except Exception:
        caminho = ""
    for chave, nome in NOMES_POR_CAMINHO.items():
        d, _, prefixo = chave.partition("/")
        if (dom == d or dom.endswith("." + d)) and caminho.startswith("/" + prefixo):
            return nome
    for d, nome in NOMES_POR_DOMINIO.items():
        if dom == d or dom.endswith("." + d):
            return nome
    return ""


def padronizar(it, nome_forcado=None):
    """Dá ao veículo o mesmo nome em todas as fontes."""
    g1 = nome_g1(it.get("link", ""), it.get("dominio", ""), nome_forcado or it.get("veiculo", ""))
    if g1:
        it["veiculo"] = g1
    elif nome_forcado:
        it["veiculo"] = nome_forcado
    else:
        achado = nome_por_endereco(it.get("link", ""), it["dominio"])
        if achado:
            it["veiculo"] = achado
    if not it["veiculo"]:
        it["veiculo"] = it["dominio"] or "Sem identificação"
    return it


def id_da_pagina(titulo, veiculo):
    """O mesmo identificador que a página calcula para cada matéria (título e veículo). É por isso que
    renomear um veículo exige levar junto as revisões já feitas."""
    h = 5381
    for ch in (titulo or "") + "|" + (veiculo or ""):
        h = (h * 33 + ord(ch)) & 0xFFFFFFFF
    letras, n, saida = "0123456789abcdefghijklmnopqrstuvwxyz", h, ""
    while n:
        saida = letras[n % 36] + saida
        n //= 36
    return "a" + (saida or "0")


def renomear_veiculos(regs, revisoes=None):
    """Põe todo mundo com o mesmo nome de veículo e leva junto as revisões (tom, assunto, alcance),
    que a página guarda por título e veículo. Devolve o que mudou, para conferência."""
    mudancas, de_para = {}, {}
    for r in regs:
        novo = nome_por_endereco(r.get("link", ""), r.get("dominio", ""))
        antigo = r.get("veiculo", "")
        if not novo or novo == antigo:
            continue
        mudancas[(antigo, novo)] = mudancas.get((antigo, novo), 0) + 1
        de_para[id_da_pagina(r.get("titulo", ""), antigo)] = id_da_pagina(r.get("titulo", ""), novo)
        if antigo:
            de_para.setdefault("veiculo:" + antigo, novo)
        r["veiculo"] = novo
    if revisoes is not None:
        over = revisoes.get("over") or {}
        revisoes["over"] = {de_para.get(k, k): v for k, v in over.items()}
        veics = revisoes.get("veiculos") or {}
        if veics:
            revisoes["veiculos"] = {de_para.get("veiculo:" + k, k): v for k, v in veics.items()}
    return sorted(([a, b, n] for (a, b), n in mudancas.items()), key=lambda x: -x[2])


def consulta_mediacloud(ini, fim):
    """Fonte autenticada; somente metadados, com verificação editorial pelo coletor."""
    token = os.environ.get("MEDIACLOUD_API_TOKEN")
    if not token:
        raise RuntimeError("Media Cloud: secret ausente")
    try:
        from mediacloud.api import SearchApi
        client = SearchApi(token)
        cursor = None
        vistos = set()
        itens = []
        for _ in range(20):
            page, cursor = client.story_list(
                'Unifesspa OR "Universidade Federal do Sul e Sudeste do Pará"',
                start_date=ini, end_date=fim,
                collection_ids=[38379286,38379250,34412257],
                platform="onlinenews-mediacloud", page_size=50, pagination_token=cursor)
            for item in page:
                url = item.get("url") or ""
                if not url.startswith(("http://","https://")):
                    continue
                itens.append(_item(item.get("title"), item.get("media_name"),
                    dominio_de(url), str(item.get("publish_date") or "")[:10], url))
            if cursor is None:
                return itens
            if cursor in vistos:
                raise ValueError("cursor repetido")
            vistos.add(cursor)
        raise ValueError("limite de paginação atingido")
    except Exception as exc:
        # Registra somente tipo e status HTTP; mensagens do SDK podem conter dados sensíveis.
        raise RuntimeError("Media Cloud: " + diagnostico_erro(exc)) from None


def diagnostico_erro(exc):
    status = getattr(exc, "code", None)
    resposta = getattr(exc, "response", None)
    if not isinstance(status, int):
        status = getattr(resposta, "status_code", None) or getattr(resposta, "status", None)
    if not isinstance(status, int):
        achado = re.search(r"\bHTTP[ _](\d{3})\b", str(exc))
        status = int(achado.group(1)) if achado else None
    return type(exc).__name__ + (f" HTTP {status}" if isinstance(status, int) and 100 <= status <= 599 else f" (código do parser {status})" if isinstance(status, int) else "")


def _reservar_requisicao_api(fonte, avisos):
    limite = LIMITES_REQUISICOES_API[fonte]
    if USO_APIS_ATIVO and not USO_APIS_VALIDO:
        aviso = "Contador diário de APIs inválido; chamadas autenticadas bloqueadas para proteger as cotas."
        if aviso not in avisos:
            avisos.append(aviso)
        return None
    data_utc = datetime.now(timezone.utc).date().isoformat()
    if USO_APIS_ATIVO and USO_APIS.get("utc_date") != data_utc:
        USO_APIS.clear()
        USO_APIS.update({"utc_date": data_utc, "requests": {}})
    requests_hoje = USO_APIS.get("requests", {}) if USO_APIS_ATIVO else {}
    usadas = requests_hoje.get(fonte, 0) if USO_APIS_ATIVO else REQUISICOES_API.get(fonte, 0)
    if usadas >= limite:
        aviso = f"{fonte}: teto diário de {limite} requisições atingido; resultados restantes não consultados."
        if aviso not in avisos:
            avisos.append(aviso)
        return None
    REQUISICOES_API[fonte] = REQUISICOES_API.get(fonte, 0) + 1
    if USO_APIS_ATIVO:
        requests_hoje[fonte] = requests_hoje.get(fonte, 0) + 1
        USO_APIS["requests"] = requests_hoje
        USO_APIS_PATH.write_text(json.dumps(USO_APIS, ensure_ascii=False, indent=1), encoding="utf-8")
    return True


def _baixar_json_api(fonte, url, cabecalhos, baixar_fn, avisos):
    if not _reservar_requisicao_api(fonte, avisos):
        return None
    if baixar_fn is baixar:
        time.sleep(1)
        bruto = baixar_fn(url, cabecalhos)
    else:
        bruto = baixar_fn(url)
    try:
        return json.loads(bruto.decode("utf-8", "ignore"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise RuntimeError(f"{fonte}: resposta JSON inválida") from None


def carregar_consumo_apis():
    hoje_utc = datetime.now(timezone.utc).date().isoformat()
    if not USO_APIS_PATH.exists():
        return {"utc_date": hoje_utc, "requests": {}}, True
    try:
        dados = json.loads(USO_APIS_PATH.read_text(encoding="utf-8"))
        data_uso = date.fromisoformat(dados["utc_date"])
        requests_uso = dados["requests"]
        if not isinstance(requests_uso, dict) or any(
                type(n) is not int or n < 0 for n in requests_uso.values()):
            raise ValueError("contador inválido")
        if data_uso > date.fromisoformat(hoje_utc):
            raise ValueError("data futura no contador")
        if data_uso.isoformat() != hoje_utc:
            return {"utc_date": hoje_utc, "requests": {}}, True
        return {"utc_date": hoje_utc, "requests": requests_uso}, True
    except (OSError, KeyError, TypeError, ValueError, json.JSONDecodeError):
        return {"utc_date": hoje_utc, "requests": {}}, False


def _termo_exato_api(termo):
    return termo if len(termo.split()) == 1 else f'"{termo}"'


def consulta_currents(termo, ini, fim, baixar_fn=baixar, avisos=None):
    """Pesquisa Currents em janelas de até sete dias, com limite gratuito por termo."""
    avisos = avisos if avisos is not None else []
    token = os.environ.get("NEWS_API_TOKEN")
    if not token:
        raise RuntimeError("Currents API: secret ausente")
    itens = []
    for pagina in range(1, LIMITE_PAGINAS_CURRENTS + 1):
        parametros = {
            "keywords": _termo_exato_api(termo),
            "language": "pt",
            "start_date": ini.strftime("%Y-%m-%dT00:00:00Z"),
            "end_date": (fim - timedelta(days=1)).strftime("%Y-%m-%dT23:59:59Z"),
            "page_number": pagina,
            "page_size": 20,
        }
        url = "https://api.currentsapi.services/v1/search?" + urllib.parse.urlencode(parametros)
        dados = _baixar_json_api("currents", url, {"Authorization": "Bearer " + token},
                                 baixar_fn, avisos)
        if dados is None:
            break
        noticias = dados.get("news")
        if dados.get("status") != "ok" or not isinstance(noticias, list):
            raise RuntimeError("Currents API: resposta inesperada")
        for noticia in noticias:
            link = noticia.get("url") or ""
            itens.append(_item(noticia.get("title"), "", dominio_de(link),
                               data_api(noticia.get("published")), link,
                               noticia.get("description") or ""))
        if len(noticias) < 20:
            break
        if pagina == LIMITE_PAGINAS_CURRENTS:
            avisos.append(f"Currents API: limite de {LIMITE_PAGINAS_CURRENTS * 20} "
                          f"resultados possivelmente truncou {termo}.")
    return itens


def consulta_gnews(termo, ini, fim, baixar_fn=baixar, avisos=None):
    """Consulta GNews com janela gratuita, paginação limitada e token nunca registrado."""
    avisos = avisos if avisos is not None else []
    token = os.environ.get("GNEWS_API_TOKEN")
    if not token:
        raise RuntimeError("GNews: secret ausente")
    itens = []
    for pagina in range(1, LIMITE_PAGINAS_GNEWS + 1):
        parametros = {
            "q": _termo_exato_api(termo),
            "lang": "pt",
            "country": "br",
            "from": ini.strftime("%Y-%m-%dT00:00:00Z"),
            "to": (fim - timedelta(days=1)).strftime("%Y-%m-%dT23:59:59Z"),
            "max": 10,
            "page": pagina,
            "token": token,
        }
        url = "https://gnews.io/api/v4/search?" + urllib.parse.urlencode(parametros)
        dados = _baixar_json_api("gnews", url, {}, baixar_fn, avisos)
        if dados is None:
            break
        artigos = dados.get("articles")
        if not isinstance(artigos, list):
            raise RuntimeError("GNews: resposta inesperada")
        for artigo in artigos:
            link = artigo.get("url") or ""
            fonte = artigo.get("source") or {}
            itens.append(_item(artigo.get("title"), fonte.get("name") if isinstance(fonte, dict) else "",
                               dominio_de(link), data_api(artigo.get("publishedAt")), link,
                               artigo.get("description") or ""))
        total = dados.get("totalArticles")
        if len(artigos) < 10 or (isinstance(total, int) and total <= pagina * 10):
            break
        if pagina == LIMITE_PAGINAS_GNEWS:
            avisos.append(f"GNews: limite de {LIMITE_PAGINAS_GNEWS * 10} "
                          f"resultados possivelmente truncou {termo}.")
    return itens


TAVILY_EXCLUIR = ["orcid.org", "unifesspa.edu.br", "tavily.com", "wanderboat.ai",
                  "instagram.com", "facebook.com", "youtube.com", "linkedin.com",
                  "tiktok.com", "x.com", "twitter.com", "portaldatransparencia.gov.br"]

def _post_tavily(payload, token):
    """Uma chamada POST, sem retentativa automática nem credencial em URL/log."""
    req = urllib.request.Request("https://api.tavily.com/search",
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"},
        method="POST")
    with urllib.request.urlopen(req, timeout=35) as r:
        return json.load(r)


def consulta_tavily(termo, ini, fim, avisos=None, post_fn=None):
    """Busca avançada de 2 créditos, fim exclusivo; resultados passam pela triagem comum."""
    avisos = avisos if avisos is not None else []
    token = os.environ.get("TAVILY_API_KEY")
    if not token:
        raise RuntimeError("Tavily: secret ausente")
    if termo not in TERMOS_BASE:
        raise ValueError("Tavily: termo fora do escopo")
    if not _reservar_requisicao_api("tavily", avisos):
        return []
    payload = {"query": '"' + termo + '"', "topic": "news",
               "search_depth": "advanced", "max_results": 10,
               "start_date": ini.isoformat(), "end_date": fim.isoformat(),
               "filter_by_published_date": True, "include_published_date": True,
               "exact_match": True, "exclude_domains": TAVILY_EXCLUIR,
               "auto_parameters": False, "include_answer": False,
               "include_raw_content": False, "include_images": False,
               "include_usage": True}
    try:
        dados = (post_fn or _post_tavily)(payload, token)
    except Exception as exc:
        raise RuntimeError("Tavily: " + diagnostico_erro(exc)) from None
    if not isinstance(dados, dict) or not isinstance(dados.get("results"), list):
        raise RuntimeError("Tavily: resposta inesperada")
    itens = []
    for x in dados["results"]:
        if not isinstance(x, dict):
            continue
        url = limpar_url(x.get("url"))
        dom = dominio_de(url)
        if not url or any(dom == d or dom.endswith("." + d) for d in TAVILY_EXCLUIR):
            continue
        pub = data_api(x.get("published_date"))
        if not pub:
            try:
                pub = parsedate_to_datetime(str(x.get("published_date") or "")).date().isoformat()
            except (TypeError, ValueError, OverflowError):
                continue
        if not ini.isoformat() <= pub < fim.isoformat():
            continue
        titulo = str(x.get("title") or "").strip()
        if not titulo or norm(titulo) in {"untitled", "sem titulo"} or "/citationstylelanguage/" in urllib.parse.urlsplit(url).path.lower():
            continue
        reg = _item(titulo, "", dom, pub, url, str(x.get("content") or ""))
        if not motivo_nao_jornalistico(reg) and eh_materia(url) and not eh_rede_social(url):
            itens.append(reg)
    if len(dados["results"]) >= 10:
        avisos.append("Tavily: teto de 10 resultados por consulta; cobertura pode estar truncada.")
    return itens


def tarefas(fontes, ini, fim, janela, hoje):
    """Gera (fonte, descrição, função que devolve a lista de itens, nome forçado do veículo)."""
    if "tavily" in fontes:
        for termo in TERMOS_BASE:
            for i, f in janelas(ini, fim, 8):
                yield ("Tavily", f"{termo[:26]} {br(i)} a {br(f - timedelta(days=1))}",
                       lambda baixar_fn, avisos, t=termo, a=i, b=f: consulta_tavily(t, a, b, avisos), None, termo)
    if "mediacloud" in fontes:
        yield ("Media Cloud", f"{br(ini)} a {br(fim)}",
               lambda baixar_fn, avisos: consulta_mediacloud(ini, fim), None, "Unifesspa")
    ini_bing = max(ini, hoje - timedelta(days=DIAS_BING))
    ini_gdelt = max(ini, hoje - timedelta(days=DIAS_GDELT))
    if "google" in fontes:
        for termo in TERMOS:
            for i, f in janelas(ini, fim, janela):
                yield ("Google", f"{termo[:26]} {br(i)} a {br(f)}",
                       lambda baixar_fn, avisos, termo=termo, i=i, f=f: coletar_janela(termo, i, f, baixar_fn, avisos), None, termo)
    if "bing" in fontes:
        if ini < ini_bing:
            print(f"Aviso: o Bing Notícias só alcança os últimos {DIAS_BING} dias; consultando de {br(ini_bing)} em diante.")
        if fim >= ini_bing:
            intervalo = 8 if (hoje - ini_bing).days <= 7 else 9
            for termo in TERMOS_BASE:
                yield ("Bing", termo[:40],
                       lambda baixar_fn, avisos, termo=termo, iv=intervalo: consulta_bing(termo, iv, baixar_fn), None, termo)
    if "gdelt" in fontes:
        if ini < ini_gdelt:
            print(f"Aviso: o GDELT só alcança os últimos {DIAS_GDELT} dias; consultando de {br(ini_gdelt)} em diante.")
        if fim >= ini_gdelt:
            # Uma consulta institucional OR, em vez de duas. O rótulo de proveniência é a consulta, não uma menção confirmada.
            yield ("GDELT", f"Sigla OR nome completo {br(ini_gdelt)} a {br(fim)}",
                   lambda baixar_fn, avisos: coletar_gdelt(GDELT_BUSCA, ini_gdelt, fim + timedelta(days=1), baixar_fn, avisos), None, "Unifesspa")
    for fonte, nome, limite_dias, funcao in (
        ("currents", "Currents API", 30, consulta_currents),
        ("gnews", "GNews", 30, consulta_gnews),
    ):
        if fonte not in fontes:
            continue
        ini_fonte = max(ini, hoje - timedelta(days=limite_dias - 1))
        if ini < ini_fonte:
            print(f"Aviso: {nome} no plano gratuito só alcança os últimos {limite_dias} dias; "
                  f"consultando de {br(ini_fonte)} em diante.")
        if fim >= ini_fonte:
            for termo in TERMOS_BASE:
                for i, f in janelas(ini_fonte, fim, 7):
                    if fonte == "currents":
                        yield (nome, f"{termo[:26]} {br(i)} a {br(f - timedelta(days=1))}",
                               lambda baixar_fn, avisos, t=termo, a=i, b=f, fn=funcao:
                               fn(t, a, b, baixar_fn, avisos), None, termo)
                    else:
                        yield (nome, f"{termo[:26]} {br(i)} a {br(f - timedelta(days=1))}",
                               lambda baixar_fn, avisos, t=termo, a=i, b=f, fn=funcao:
                               fn(t, a, b, baixar_fn, avisos), None, termo)
    if "locais" in fontes:
        for site, nome in LOCAIS_WORDPRESS.items():
            for termo in TERMOS_BASE:
                yield (nome, termo[:40],
                       lambda baixar_fn, avisos, site=site, nome=nome, termo=termo: consulta_local(site, nome, termo, ini, baixar_fn, avisos, fim), nome, termo)
    if "sites" in fontes:
        for site, nome in {**LOCAIS_SEM_FEED, **LOCAIS_FALLBACK_BUSCA}.items():
            fonte_google = nome + " (Google direcionado)" if site in LOCAIS_FALLBACK_BUSCA else nome
            for termo in TERMOS_SITES:
                for i, f in janelas(ini, fim, max(janela, 14)):
                    yield (fonte_google, f"{termo[:22]} {br(i)} a {br(f)}",
                           lambda baixar_fn, avisos, termo=termo, site=site, i=i, f=f: coletar_janela(termo, i, f, baixar_fn, avisos, site), nome, termo)
                if fim >= ini_bing:
                    iv = 8 if (hoje - ini_bing).days <= 7 else 9
                    yield (nome + " (Bing)", termo[:40],
                           lambda baixar_fn, avisos, termo=termo, site=site, iv=iv: consulta_bing(termo, iv, baixar_fn, site), nome, termo)


def tarefas_extras(fontes, ini, fim, hoje):
    """Fontes que não dependem de busca: o feed geral de cada veículo e o sitemap de notícias."""
    if "feeds" in fontes:
        for site, nome in {**LOCAIS_WORDPRESS, **LOCAIS_FEED_EXTRA}.items():
            if site in LOCAIS_APENAS_API:
                continue
            yield (nome + " (feed)", "últimas publicadas",
                   lambda baixar_fn, avisos, site=site, nome=nome: consulta_feed(site, nome, ini, baixar_fn, avisos),
                   nome, "Feed do veículo")
    if "alertas" in fontes:
        for endereco, termo in ALERTAS_RSS.items():
            yield ("Alerta do Google", termo[:40],
                   lambda baixar_fn, avisos, e=endereco, termo=termo: consulta_alerta(e, termo, baixar_fn),
                   None, termo)
    if "sitemaps" in fontes:
        for endereco, nome in SITEMAPS_NOTICIAS.items():
            yield (nome + " (sitemap)", "últimas 48 horas",
                   lambda baixar_fn, avisos, e=endereco, nome=nome: consulta_sitemap_news(e, nome, baixar_fn, avisos),
                   nome, "Sitemap de notícias")


def veiculos_sem_nome(regs):
    """Domínios que já apareceram no clipping e ainda não têm nome próprio na lista acima. Serve para
    batizar os veículos a partir do que realmente aparece, em vez de adivinhar site por site."""
    conhecidos = set(NOMES_POR_DOMINIO)
    achados = {}
    for r in regs:
        if r.get("descartada"):
            continue
        dom = r.get("dominio") or dominio_de(r.get("link", ""))
        if not dom or any(dom == d or dom.endswith("." + d) for d in conhecidos):
            continue
        d = achados.setdefault(dom, {"dominio": dom, "materias": 0, "nomes": [], "exemplo": ""})
        d["materias"] += 1
        if r.get("veiculo") and r["veiculo"] not in d["nomes"]:
            d["nomes"].append(r["veiculo"])
        if not d["exemplo"]:
            d["exemplo"] = r.get("titulo", "")[:80]
    return sorted(achados.values(), key=lambda x: -x["materias"])


def registrar_resumo(numeros):
    """Guarda os números da coleta e, no GitHub, escreve o mesmo resumo na página do Actions,
    para dar para ver num relance se a coleta funcionou."""
    PASTA.mkdir(exist_ok=True)
    RESUMO_PATH.write_text(json.dumps(numeros, ensure_ascii=False, indent=1), encoding="utf-8")
    sem_nome = numeros.pop("sem_nome", [])
    VEICULOS_PATH.write_text(json.dumps(sem_nome, ensure_ascii=False, indent=1), encoding="utf-8")
    caminho = os.environ.get("GITHUB_STEP_SUMMARY")
    if not caminho:
        return
    linhas = [f"### Clipping de {br(numeros['quando'][:10])}", "",
              f"- Matérias novas: **{numeros['novas']}**",
              f"- Descartadas pela verificação do texto: {numeros['descartadas']}",
              f"- Total no clipping: {numeros['total']}",
              f"- Consultas: {numeros['consultas']}, falhas: {numeros['falhas']}", ""]
    if sem_nome:
        linhas += ["", f"**{len(sem_nome)} veículo(s) ainda sem nome próprio.** Os dez mais frequentes:", "",
                   "| Domínio | Matérias | Como aparece hoje |", "| --- | --- | --- |"]
        linhas += [f"| {v['dominio']} | {v['materias']} | {', '.join(v['nomes'][:2])} |" for v in sem_nome[:10]]
        linhas += [""]
    if numeros.get("por_fonte"):
        linhas += ["| Fonte | Novas | Duplicadas | Falsos positivos | Pendentes |",
                   "| --- | ---: | ---: | ---: | ---: |"]
        linhas += [
            f"| {k} | {v.get('novas', 0)} | {v.get('duplicadas', 0)} | "
            f"{v.get('falsos_positivos', 0)} | {v.get('pendentes', 0)} |"
            for k, v in sorted(numeros.get("saude_fontes", {}).items(),
                               key=lambda x: -x[1].get("novas", 0))
        ]
    try:
        with open(caminho, "a", encoding="utf-8") as f:
            f.write("\n".join(linhas) + "\n")
    except Exception:
        pass


def principal(argv=None, baixar_fn=baixar):
    global USO_APIS_VALIDO, USO_APIS_ATIVO
    ap = argparse.ArgumentParser()
    ap.add_argument("--inicio"); ap.add_argument("--fim")
    ap.add_argument("--dias", type=int, help="coleta só os últimos N dias")
    ap.add_argument("--reverificar", action="store_true",
                    help="não coleta nada novo: lê de novo o texto das matérias já salvas e descarta as que não citam a Unifesspa")
    ap.add_argument("--renomear", action="store_true",
                    help="não coleta nada: põe todo veículo com o mesmo nome e leva junto as revisões já feitas")
    ap.add_argument("--sem-verificacao", action="store_true", help="não lê o texto das matérias (como antes)")
    ap.add_argument("--janela", type=int, default=7, help="tamanho da janela em dias (padrão 7)")
    ap.add_argument("--fontes", default=",".join(FONTES_ROTINA),
                    help="fontes separadas por vírgula: " + ", ".join(FONTES)
                    + " (padrão: fontes da rotina, sem GNews e Currents)")
    a = ap.parse_args(argv)
    fontes = [f.strip() for f in a.fontes.split(",") if f.strip()]
    invalidas = [f for f in fontes if f not in FONTES]
    if invalidas:
        ap.error("fonte desconhecida: " + ", ".join(invalidas))
    hoje = hoje_local()
    if a.dias:
        ini, fim = hoje - timedelta(days=a.dias), hoje
    else:
        ini = lerdata(a.inicio) if a.inicio else date(hoje.year, 1, 1)
        fim = lerdata(a.fim) if a.fim else hoje

    regs = carregar()
    exclusoes = carregar_exclusoes()
    regs = [r for r in regs if limpar_url(r.get("link")) not in exclusoes]
    carregar_cache()
    for k in list(CACHE_TEXTOS):
        if limpar_url(k) in exclusoes or limpar_url(CACHE_TEXTOS[k].get("final")) in exclusoes:
            CACHE_TEXTOS.pop(k)
    if a.renomear:
        revisoes = None
        if REVISOES_PATH.exists():
            try:
                revisoes = json.loads(REVISOES_PATH.read_text(encoding="utf-8"))
            except Exception:
                revisoes = None
        mudancas = renomear_veiculos(regs, revisoes)
        salvar(regs)
        PASTA.mkdir(exist_ok=True)
        if revisoes is not None:
            REVISOES_PATH.write_text(json.dumps(revisoes, ensure_ascii=False, indent=1), encoding="utf-8")
        VEICULOS_PATH.write_text(json.dumps(veiculos_sem_nome(regs), ensure_ascii=False, indent=1),
                                 encoding="utf-8")
        for antigo, novo, n in mudancas:
            print(f"  {n:4} matéria(s): {antigo or '(sem nome)'} -> {novo}")
        print(f"Renomeação: {sum(m[2] for m in mudancas)} matéria(s) em {len(mudancas)} troca(s) de nome. "
              f"Revisões: {'migradas' if revisoes is not None else 'não há arquivo a migrar'}.")
        return 0
    if a.reverificar:
        # Entram as que não puderam ser lidas, as descartadas (um descarte merece revisão sempre que a
        # leitura melhora) e as de título de lista eleitoral, cuja regra mudou.
        pendentes = [r for r in regs if not r.get("verificada") or r.get("descartada")
                     or PADRAO_INCIDENTAL.search(norm(r["titulo"]))]
        antes = sum(1 for r in regs if r.get("descartada"))
        for k, r in enumerate(pendentes, 1):
            aplicar_verificacao(r, baixar_fn)
            time.sleep(PAUSA_VERIFICACAO if baixar_fn is baixar else 0)
            if k % 25 == 0:
                print(f"  {k}/{len(pendentes)} verificadas", flush=True)
        salvar(regs); salvar_cache()
        PASTA.mkdir(exist_ok=True)
        VEICULOS_PATH.write_text(json.dumps(veiculos_sem_nome(regs), ensure_ascii=False, indent=1),
                                 encoding="utf-8")
        depois = sum(1 for r in regs if r.get("descartada"))
        nao_lidas = sum(1 for r in pendentes if not r.get("verificada"))
        print(f"Reverificação: {len(pendentes)} matérias revistas, saldo de {depois - antes} descartadas "
              f"({depois} no total), {nao_lidas} não puderam ser lidas (mantidas). Clipping: {len(regs)}.")
        return 0
    indice = Indice(regs)
    novos, avisos, falhas, total_consultas, descartadas = 0, [], 0, 0, 0
    por_fonte, resultados_auditoria = {}, []
    saude_fontes = {}
    REQUISICOES_API.clear()
    USO_APIS.clear()
    estado_consumo, USO_APIS_VALIDO = carregar_consumo_apis()
    USO_APIS.update(estado_consumo)
    USO_APIS_ATIVO = True
    todas_tarefas = list(tarefas(fontes, ini, fim, a.janela, hoje)) + list(tarefas_extras(fontes, ini, fim, hoje))
    for fonte, desc, fn, nome, termo in todas_tarefas:
        total_consultas += 1
        saude = saude_fontes.setdefault(fonte, {
            "consultas": 0, "falhas": 0, "novas": 0, "resultados_brutos": 0,
            "duplicadas": 0, "fora_intervalo": 0, "fora_escopo": 0,
            "falsos_positivos": 0, "novas_validas": 0, "pendentes": 0,
        })
        saude["consultas"] += 1
        inicio_avisos = len(avisos)
        try:
            itens = fn(baixar_fn, avisos)
        except Exception as e:
            falhas += 1
            saude["falhas"] += 1
            erro = diagnostico_erro(e)
            saude.setdefault("erros", [])
            if erro not in saude["erros"]:
                saude["erros"].append(erro)
            print(f"  falha em {fonte} '{desc}': {erro}", file=sys.stderr)
            continue
        if len(avisos) > inicio_avisos:
            saude["avisos"] = saude.get("avisos", 0) + len(avisos) - inicio_avisos
            saude.setdefault("detalhes_avisos", []).extend(avisos[inicio_avisos:])
        saude["resultados_brutos"] += len(itens)
        achou = 0
        for it in itens:
            if not it["titulo"] or not it["data"] or not limpar_url(it.get("link")):
                resultados_auditoria.append(resultado_coleta(
                    it, fonte, desc, "dados_incompletos", "Sem título, data de publicação ou URL HTTP(S) válida."))
                continue
            if not (ini.isoformat() <= it["data"] <= fim.isoformat()):
                saude["fora_intervalo"] += 1
                resultados_auditoria.append(resultado_coleta(
                    it, fonte, desc, "fora_intervalo", "Data fora do intervalo solicitado."))
                continue
            it = padronizar(it, nome)
            dom_item = dominio_de(it["link"])
            if dom_item == "orcid.org" or dom_item.endswith(".orcid.org"):
                saude["fora_escopo"] += 1
                resultados_auditoria.append(resultado_coleta(it, fonte, desc, "fora_escopo", "Perfil ou serviço ORCID."))
                continue
            if dominio_de(it["link"]) == "volitivo.com.br" or dominio_de(it["link"]).endswith(".volitivo.com.br"):
                saude["fora_escopo"] += 1
                resultados_auditoria.append(resultado_coleta(it, fonte, desc, "fora_escopo", "Banco de questões de concursos (Volitivo)."))
                continue
            if eh_proprio(it) or not eh_materia(it["link"]) or eh_rede_social(it["link"]):
                saude["fora_escopo"] += 1
                resultados_auditoria.append(resultado_coleta(
                    it, fonte, desc, "fora_escopo", "Canal próprio, endereço fora do formato de publicação ou rede social."))
                continue
            if limpar_url(it.get("link")) in exclusoes:
                saude["fora_escopo"] += 1
                resultados_auditoria.append(resultado_coleta(it, fonte, desc, "fora_escopo", "Exclusão editorial confirmada anteriormente."))
                continue
            existente = indice.achar(it)
            if existente:
                saude["duplicadas"] += 1
                resultados_auditoria.append(resultado_coleta(it, fonte, desc, "duplicada"))
                if it["dominio"] and not existente.get("dominio"):
                    existente["dominio"] = it["dominio"]
                fs = existente.setdefault("fontes", [])
                if fonte not in fs:
                    fs.append(fonte)
                if termo not in existente["termos"]:
                    existente["termos"].append(termo)
                if it.get("resumo") and not existente.get("resumo"):
                    existente["resumo"] = it["resumo"]
                continue
            reg = {"data": it["data"], "veiculo": it["veiculo"], "titulo": it["titulo"],
                   "link": it["link"], "termos": [termo], "resumo": it.get("resumo", ""),
                   "dominio": it["dominio"], "fontes": [fonte]}
            if VERIFICAR_TEXTO and not a.sem_verificacao:
                aplicar_verificacao(reg, baixar_fn)
                time.sleep(PAUSA_VERIFICACAO if baixar_fn is baixar else 0)
                if reg.get("descartada"):
                    descartadas += 1
                    saude["falsos_positivos"] += 1
            if candidata_sem_vinculo(reg):
                saude["candidatas_sem_evidencia"] = saude.get("candidatas_sem_evidencia", 0) + 1
                resultados_auditoria.append(resultado_coleta(reg, fonte, desc, "candidata_sem_evidencia",
                    "Sem menção institucional no título, resumo ou leitura; encaminhada ao diagnóstico técnico."))
                continue
            if pista_apenas_em_recomendacao(reg):
                saude["candidatas_sem_evidencia"] = saude.get("candidatas_sem_evidencia", 0) + 1
                resultados_auditoria.append(resultado_coleta(reg, fonte, desc, "candidata_sem_evidencia",
                    "Indício restrito a seção de recomendações do resumo, sem confirmação no corpo. Mantida no diagnóstico, não no acervo."))
                continue
            if pista_apenas_em_pagina_nao_editorial(reg, fonte):
                saude["candidatas_sem_evidencia"] = saude.get("candidatas_sem_evidencia", 0) + 1
                resultados_auditoria.append(resultado_coleta(reg, fonte, desc, "candidata_sem_evidencia",
                    "Menção em página sem bloco editorial identificado; título/resumo sem pista. Mantida no diagnóstico, não no acervo."))
                continue
            if limpar_url(reg.get("link")) in exclusoes:
                saude["fora_escopo"] += 1
                resultados_auditoria.append(resultado_coleta(reg, fonte, desc, "fora_escopo", "Exclusão editorial confirmada após resolução de URL."))
                continue
            # A verificação pode resolver um redirecionamento para uma URL já indexada.
            # Não substituir uma decisão anterior nem criar outra cópia de uma notícia validada.
            g1 = nome_g1(reg.get("link", ""), reg.get("dominio", ""), reg.get("veiculo", ""))
            if g1:
                reg["veiculo"] = g1  # registro novo; ainda não possui revisão
            url_final = chave_indice_url(reg.get("link"))
            anterior = indice.por_url.get(url_final) if url_final else None
            if (anterior and not anterior.get("descartada") and anterior.get("verificada")
                    and situacao_editorial(anterior) == "valida"
                    and anterior.get("data") == reg.get("data")
                    and (anterior.get("veiculo") == reg.get("veiculo")
                         or (g1 and nome_g1(anterior.get("link", ""), anterior.get("dominio", ""), anterior.get("veiculo", "")) == g1))
                    and not reg.get("descartada")):
                for campo in ("fontes", "termos"):
                    anterior[campo] = list(dict.fromkeys(anterior.get(campo, []) + reg.get(campo, [])))
                saude["duplicadas"] += 1
                resultados_auditoria.append(resultado_coleta(reg, fonte, desc, "duplicada", "URL final já validada."))
                continue
            indice.add(reg); regs.append(reg); novos += 1; achou += 1
            situacao = situacao_editorial(reg)
            if situacao == "valida":
                saude["novas_validas"] += 1
            elif situacao == "pendente":
                saude["pendentes"] += 1
            resultados_auditoria.append(resultado_coleta(
                reg, fonte, desc, "falso_positivo" if reg.get("descartada") else situacao,
                reg.get("motivo", "")))
        por_fonte[fonte] = por_fonte.get(fonte, 0) + achou
        saude["novas"] += achou
        print(f"{fonte:18} {desc[:60]:60} {len(itens):4} itens, {achou} novos", flush=True)
    for fonte_api, nome_fonte in (
        ("tavily", "Tavily"),
        ("currents", "Currents API"),
        ("gnews", "GNews"),
    ):
        if nome_fonte in saude_fontes:
            saude_fontes[nome_fonte]["requisicoes_api"] = REQUISICOES_API.get(fonte_api, 0)
            saude_fontes[nome_fonte]["consumo_diario_utc"] = (
                USO_APIS.get("requests", {}).get(fonte_api, 0) if USO_APIS_VALIDO else None)
            saude_fontes[nome_fonte]["limite_diario"] = LIMITES_REQUISICOES_API[fonte_api]
    salvar(regs); salvar_cache()
    PASTA.mkdir(exist_ok=True)
    RESULTADOS_PATH.write_text(json.dumps({
        "quando": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "inicio": ini.isoformat(),
        "fim": fim.isoformat(),
        "observacao": "Metadados de resultados; sem texto integral de matérias ou credenciais.",
        "itens": resultados_auditoria,
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    registrar_resumo({"quando": datetime.now(timezone.utc).isoformat(timespec="seconds"), "novas": novos,
                      "inicio": ini.isoformat(), "fim": fim.isoformat(),
                      "tipo_execucao": os.environ.get("GITHUB_EVENT_NAME", "local"),
                      "descartadas": descartadas, "total": len(regs), "consultas": total_consultas,
                      "falhas": falhas, "por_fonte": por_fonte, "saude_fontes": saude_fontes,
                      "avisos": avisos, "consumo_api_diario": USO_APIS if USO_APIS_VALIDO else None,
                      "sem_nome": veiculos_sem_nome(regs)})
    print("\nNovas matérias por fonte:", ", ".join(f"{k} {v}" for k, v in por_fonte.items()) or "nenhuma")
    print(f"Descartadas pela verificação do texto: {descartadas}")
    print(f"Concluído: {novos} matérias novas, {len(regs)} no total. Consultas: {total_consultas}. Falhas: {falhas}.")
    for av in avisos:
        print("Aviso:", av)
    # Falhar de verdade quando a maior parte das consultas der erro: sinal verde com coleta quebrada
    # é pior que vermelho, porque ninguém percebe.
    if falhas and (not regs or falhas >= max(1, total_consultas // 2)):
        print("Erro: metade ou mais das consultas falhou.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(principal())
