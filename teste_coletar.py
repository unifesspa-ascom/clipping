#!/usr/bin/env python3
"""Testes do coletor. Não acessam a internet: todas as páginas são simuladas.

Rodar:  python teste_coletar.py
O trecho mais frágil é o que descobre o endereço real dos links do Google Notícias; se o Google mudar
o formato, é aqui que se percebe, e não com o clipping já cheio de matérias erradas.
"""
import base64, email.message, json, os, shutil, tempfile, unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import MagicMock, Mock, patch

import coletar as c
from auditoria import auditar_pendentes

HOJE = c.hoje_local().isoformat()
ENCHE = "Este é o corpo da matéria com texto suficiente para a verificação levar a sério. " * 8


def pagina(corpo, data=None, titulo="Matéria de teste do clipping"):
    meta = f'<meta property="article:published_time" content="{data}T10:00:00-03:00">' if data else ""
    return (f"<html><head>{meta}</head><body><nav>Unifesspa menu</nav>"
            f"<article><h1>{titulo}</h1>{corpo} {ENCHE}</article>"
            f"<footer>Unifesspa rodapé</footer></body></html>")


class TestViradaExercicio(unittest.TestCase):
    def test_data_local_na_virada_utc_e_maraba(self):
        self.assertEqual(c.hoje_local(datetime(2027, 1, 1, 0, 5, tzinfo=timezone.utc)), date(2026, 12, 31))
        self.assertEqual(c.hoje_local(datetime(2027, 1, 1, 2, 59, tzinfo=timezone.utc)), date(2026, 12, 31))
        self.assertEqual(c.hoje_local(datetime(2027, 1, 1, 3, 0, tzinfo=timezone.utc)), date(2027, 1, 1))

    def test_janela_de_sete_dias_preserva_exercicio_anterior(self):
        hoje = c.hoje_local(datetime(2027, 1, 1, 23, 43, tzinfo=timezone.utc))
        self.assertEqual(hoje - timedelta(days=7), date(2026, 12, 25))
        self.assertEqual(hoje, date(2027, 1, 1))


class TestExclusoesConfirmadas(unittest.TestCase):
    def test_normaliza_e_rejeita_lista_invalida(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "exclusoes.json"
            with patch.object(c, "EXCLUSOES_PATH", p):
                self.assertEqual(c.carregar_exclusoes(), set())
                p.write_text(json.dumps({"itens": [{"url": "https://example.org/a/?utm_source=x"}]}))
                self.assertEqual(c.carregar_exclusoes(), {"https://example.org/a"})
                p.write_text(json.dumps({"itens": [{"url": "invalida"}]}))
                with self.assertRaises(ValueError):
                    c.carregar_exclusoes()


class TestQuatroPortaisDezembro(unittest.TestCase):
    def test_canais_confirmados(self):
        for dom, nome in (("cksonline.com.br", "cksonline.com.br"), ("ver-o-fato.com.br", "Ver-o-Fato")):
            self.assertEqual(c.LOCAIS_WORDPRESS["https://" + dom], nome)
            self.assertEqual(c.NOMES_POR_DOMINIO[dom], nome)
        self.assertEqual(c.LOCAIS_FEED_EXTRA["https://estadodoparaonline.com"], "Estado do Pará Online")
        self.assertNotIn("https://estadodoparaonline.com", c.LOCAIS_WORDPRESS)
        self.assertEqual(c.LOCAIS_SEM_FEED["belem.com.br"], "Belém.com.br")
        self.assertNotIn("https://belem.com.br", c.LOCAIS_WORDPRESS)
        self.assertNotIn("https://belem.com.br", c.LOCAIS_FEED_EXTRA)
        hoje = c.hoje_local()
        tarefas = list(c.tarefas_extras(["feeds"], hoje, hoje, hoje))
        for nome in ("cksonline.com.br", "Ver-o-Fato", "Estado do Pará Online"):
            self.assertEqual(sum(t[0] == nome + " (feed)" for t in tarefas), 1)
        self.assertFalse(any(t[3] == "Belém.com.br" for t in tarefas))


class TestSitemapsRegionaisDezembro(unittest.TestCase):
    def test_canais_e_limites(self):
        cks = "https://cksonline.com.br/news-sitemap.xml"
        estado = "https://estadodoparaonline.com/sitemap-noticias.xml"
        self.assertEqual(c.SITEMAPS_NOTICIAS[cks], "cksonline.com.br")
        self.assertEqual(c.SITEMAPS_NOTICIAS[estado], "Estado do Pará Online")
        self.assertEqual(c.LIMITES_LEITURA_SITEMAP[estado], 100)
        hoje = c.hoje_local()
        tarefas = list(c.tarefas_extras(["sitemaps"], hoje, hoje, hoje))
        self.assertEqual(sum(x[0] == "cksonline.com.br (sitemap)" for x in tarefas), 1)
        self.assertEqual(sum(x[0] == "Estado do Pará Online (sitemap)" for x in tarefas), 1)

    def test_limite_especifico_e_aviso_sem_data(self):
        url = "https://estadodoparaonline.com/sitemap-noticias.xml"
        itens = "".join(f"<url><loc>https://estadodoparaonline.com/{i}</loc>"
                        f"<news:news><news:title>Noticia {i}</news:title>"
                        "<news:publication_date>2026-12-12T10:00:00Z</news:publication_date>"
                        "</news:news></url>" for i in range(101))
        itens += "<url><loc>https://estadodoparaonline.com/sem-data</loc><news:news><news:title>Sem data</news:title></news:news></url>"
        xml = ('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
               'xmlns:news="http://www.google.com/schemas/sitemap-news/0.9">' + itens + '</urlset>')
        avisos = []
        with patch.object(c, "filtrar_mencao", return_value=[]) as filtrar:
            c.consulta_sitemap_news(url, "Estado do Pará Online", lambda _: xml.encode(), avisos)
            self.assertEqual(len(filtrar.call_args.args[0]), 101)
            self.assertEqual(filtrar.call_args.kwargs["limite"], 100)
        self.assertTrue(any("101 entradas" in x for x in avisos))


class TestFalaSerioCarajas(unittest.TestCase):
    def test_busca_direcionada_sem_api_ou_feed(self):
        dom = "falaseriocarajas.com.br"
        self.assertEqual(c.LOCAIS_SEM_FEED[dom], "Fala Sério Carajás")
        self.assertEqual(c.NOMES_POR_DOMINIO[dom], "Fala Sério Carajás")
        self.assertNotIn("https://" + dom, c.LOCAIS_WORDPRESS)
        self.assertNotIn("https://" + dom, c.LOCAIS_FEED_EXTRA)
        hoje = c.hoje_local()
        tarefas = list(c.tarefas(["sites"], hoje, hoje, 7, hoje))
        self.assertTrue(any(t[0] == "Fala Sério Carajás" for t in tarefas))
        self.assertTrue(any(t[0] == "Fala Sério Carajás (Bing)" for t in tarefas))


class TestPrecisaoColetaDezembro(unittest.TestCase):
    def test_wordpress_intervalo_inclusivo_e_avisos(self):
        from urllib.parse import urlsplit, parse_qs
        avisos = []
        def baixar(url):
            q = parse_qs(urlsplit(url).query)
            self.assertEqual(q["after"], ["2026-12-06T00:00:00"])
            self.assertEqual(q["before"], ["2026-12-13T23:59:59"])
            self.assertEqual(q["order"], ["desc"])
            return json.dumps([{"link": f"https://v.com/{i}", "title": {"rendered": "Unifesspa"},
                                "date": d + "T10:00:00"} for i, d in enumerate(
                                    ["2026-12-14", "2026-12-13", "2026-12-06", "2026-12-05"])]).encode()
        itens = c.consulta_wp_rest("https://v.com", "V", "Unifesspa", date(2026,12,6),
                                   baixar, avisos, date(2026,12,13))
        self.assertEqual([x["data"] for x in itens], ["2026-12-13", "2026-12-06"])
        self.assertTrue(any("2 resultados fora do intervalo" in x for x in avisos))

    def test_indicio_em_link_relacionado_apenas_no_diagnostico(self):
        r = {"titulo": "Prefeitura divulga vagas", "resumo": "Seleção municipal. Leia mais: Unifesspa publica edital", "verificada": False}
        self.assertTrue(c.pista_apenas_em_recomendacao(r))
        self.assertFalse(c.pista_apenas_em_recomendacao(dict(r, verificada=True)))
        self.assertFalse(c.pista_apenas_em_recomendacao(dict(r, evidencia_corpo=True)))
        self.assertFalse(c.pista_apenas_em_recomendacao(dict(r, descartada=True)))
        self.assertFalse(c.pista_apenas_em_recomendacao(dict(r, titulo="Unifesspa publica edital")))
        self.assertFalse(c.pista_apenas_em_recomendacao(dict(r, resumo="A Unifesspa participa. Leia mais: Unifesspa publica edital")))
        self.assertFalse(c.pista_apenas_em_recomendacao(dict(r, resumo="Seleção municipal. Leia mais: notícia regional")))
        self.assertFalse(c.pista_apenas_em_recomendacao(dict(r, resumo="Pesquisa da Unifesspa")))

    def test_pista_sem_corpo_apenas_no_diagnostico(self):
        reg = {"titulo": "Conta de luz muda", "resumo": "Tarifa de energia",
               "verificada": False, "mencoes": 2, "diagnostico_leitura": "sem_bloco_editorial"}
        self.assertTrue(c.pista_apenas_em_pagina_nao_editorial(reg, "V (feed)"))
        self.assertTrue(c.pista_apenas_em_pagina_nao_editorial(reg, "V (sitemap)"))
        self.assertFalse(c.pista_apenas_em_pagina_nao_editorial(reg, "Google"))
        self.assertFalse(c.pista_apenas_em_pagina_nao_editorial(dict(reg, titulo="Unifesspa estuda energia"), "V (feed)"))
        self.assertFalse(c.pista_apenas_em_pagina_nao_editorial(dict(reg, resumo="Pesquisa da Unifesspa"), "V (feed)"))
        self.assertFalse(c.pista_apenas_em_pagina_nao_editorial(dict(reg, verificada=True), "V (feed)"))
        self.assertFalse(c.pista_apenas_em_pagina_nao_editorial(dict(reg, diagnostico_leitura="corpo_identificado"), "V (feed)"))


class TestTriagemDocumentosDezembro(unittest.TestCase):
    def test_caminhos_de_documentos_e_catalogos(self):
        casos = {
            "https://trabalhopronto.com.br/graduacao/direito": "catálogo",
            "https://valorfinal.com.br/concursos/orgao/universidade": "edital",
            "https://valorfinal.com.br/concursos/edital/universidade__52-2026": "edital",
            "https://esabere.com/index.php/cadips/article/view/362/317": "artigo científico",
            "https://atlaspublico.com.br/regulacao/dou/lei-n-15535": "Diário Oficial",
            "https://www.entretextosassessoria.com.br/grupos/807423-grupo": "cadastro de grupo",
            "https://revista.unifacear.edu.br/rem/es/article/view/626": "artigo científico",
        }
        for url, trecho in casos.items():
            with self.subTest(url=url):
                reg = {"link": url, "titulo": "Unifesspa"}
                self.assertIn(trecho, c.motivo_nao_jornalistico(reg))

    def test_nao_bloqueia_noticias_por_dominio_ou_assunto(self):
        for url in (
            "https://atlaspublico.com.br/noticias/unifesspa-abre-selecao",
            "https://atlaspublico.com.br/senado/noticias/credito-especial",
            "https://valorfinal.com.br/noticias/concurso-unifesspa",
            "https://esabere.com/noticias/projeto-unifesspa",
            "https://trabalhopronto.com.br/blog/projeto-unifesspa",
            "https://jornal.example/graduacao/direito",
            "https://entretextosassessoria.com.br/blog/noticia-unifesspa",
            "https://revista.unifacear.edu.br/noticias/projeto-unifesspa",
            "https://pciconcursos.com.br/noticias/unifesspa-abre-edital",
        ):
            self.assertFalse(c.motivo_nao_jornalistico({"link": url, "titulo": "Unifesspa abre edital"}))

    def test_preserva_registro_e_marca_descarte(self):
        reg = {"link": "https://trabalhopronto.com.br/graduacao/direito",
               "titulo": "Onde tem Direito", "data": "2026-12-10",
               "situacao_editorial": "pendente"}
        antes = dict(reg)
        self.assertEqual(c.higienizar_registros([reg]), 1)
        self.assertTrue(reg["descartada"])
        self.assertEqual(c.situacao_editorial(reg), "descartada")
        self.assertEqual({k: reg[k] for k in antes}, antes)


class TestTermosInstitucionais(unittest.TestCase):
    def test_somente_sigla_e_nome_completo(self):
        esperados = {"Unifesspa", "Universidade Federal do Sul e Sudeste do Pará"}
        self.assertEqual(set(c.TERMOS), esperados)
        self.assertEqual(set(c.TERMOS_BASE), esperados)
        self.assertEqual(set(c.TERMOS_SITES), esperados)
        self.assertEqual(set(c.ALERTAS_RSS.values()), esperados)
        self.assertIn("currents", c.FONTES)
        self.assertNotIn("currents", c.FONTES_ROTINA)
        self.assertNotIn("gnews", c.FONTES_ROTINA)
        self.assertIn("gdelt", c.FONTES)
        self.assertNotIn("gdelt", c.FONTES_ROTINA)
        hoje = c.hoje_local()
        self.assertFalse(any(t[0] == "GDELT" for t in c.tarefas(c.FONTES_ROTINA, hoje, hoje, 7, hoje)))
        self.assertTrue(any(t[0] == "GDELT" for t in c.tarefas(["gdelt"], hoje, hoje, 7, hoje)))
        hoje = c.hoje_local()
        tarefas = list(c.tarefas(
            ["google", "bing", "gdelt", "currents", "gnews", "locais", "sites"],
            hoje, hoje, 7, hoje))
        self.assertEqual({t[-1] for t in tarefas}, esperados)


class TestAuditoriaPendentes(unittest.TestCase):
    def test_releitura_nao_altera_situacao_editorial(self):
        reg = {"data": "2026-12-01", "veiculo": "Jornal", "titulo": "Matéria",
               "link": "https://jornal.example/materia", "verificada": False}
        original = dict(reg)
        with patch.object(c, "verificar", return_value=("nao", {
                "ok": True, "m": 0, "corpo_confirmado": True,
                "diagnostico_leitura": "corpo_identificado"})):
            report = auditar_pendentes.auditar([reg], baixar_fn=lambda _url: b"", pausa=0)
        self.assertEqual(reg, original)
        item = report["itens"][0]
        self.assertEqual(item["situacao_preservada"], "pendente")
        self.assertEqual(item["motivo_pendencia"], "conteudo_nao_confirmado")
        self.assertEqual(item["resultado_evidencia"], "texto_legivel_sem_mencao_institucional")
        self.assertFalse(item["decisao_automatica"])

    def test_pendencia_editorial_preexistente_nao_rele_envia_pagina(self):
        reg = {"data": "2026-12-01", "veiculo": "Jornal", "titulo": "Matéria",
               "link": "https://jornal.example/materia", "verificada": True,
               "situacao_editorial": "pendente"}
        downloader = Mock(side_effect=AssertionError("não deve requisitar"))
        report = auditar_pendentes.auditar([reg], baixar_fn=downloader)
        self.assertEqual(downloader.call_count, 0)
        self.assertEqual(report["resumo"]["revisao_editorial_preexistente"], 1)
        self.assertEqual(report["itens"][0]["resultado_evidencia"],
                         "classificacao_editorial_ja_exige_revisao")
        self.assertEqual(report["itens"][0]["motivo_pendencia"],
                         "situacao_pendente_registrada_sem_justificativa")


class Base(unittest.TestCase):
    def setUp(self):
        self.pasta = Path(tempfile.mkdtemp())
        (self.pasta / "dados").mkdir()
        c.PASTA = self.pasta / "dados"
        c.JSON_PATH = c.PASTA / "clipping.json"
        c.CSV_PATH = c.PASTA / "clipping.csv"
        c.CACHE_PATH = c.PASTA / "cache_textos.json"
        c.RESUMO_PATH = c.PASTA / "ultima_coleta.json"
        c.VEICULOS_PATH = c.PASTA / "veiculos_sem_nome.json"
        c.REVISOES_PATH = c.PASTA / "revisoes.json"
        c.RESULTADOS_PATH = c.PASTA / "ultima_coleta_resultados.json"
        c.USO_APIS_PATH = c.PASTA / "consumo_apis.json"
        c.CACHE_TEXTOS = {}
        c.REQUISICOES_API.clear()
        c.USO_APIS.clear()
        c.USO_APIS_VALIDO = True
        c.USO_APIS_ATIVO = False
        self.baixados = []
        self.paginas = {}

    def tearDown(self):
        shutil.rmtree(self.pasta, ignore_errors=True)

    def baixar(self, url):
        self.baixados.append(url)
        for chave, valor in self.paginas.items():
            if chave in url:
                return valor if isinstance(valor, bytes) else valor.encode("utf-8")
        raise RuntimeError("sem resposta para " + url)


class TestUtilidades(Base):
    def test_norm_tira_acento_e_maiuscula(self):
        self.assertEqual(c.norm("Pará, Sudeste!"), "para sudeste")

    def test_limpar_url_tira_rastreador_e_barra(self):
        self.assertEqual(c.limpar_url("https://X.com/noticia/?utm_source=fb&id=3"),
                         "https://x.com/noticia?id=3")

    def test_limpar_url_invalida_nao_vira_barra(self):
        for url in (None, "", "/", "/noticia", "javascript:alert(1)", "https://", "https://a b.com", "https://a.com:abc"):
            with self.subTest(url=url):
                self.assertEqual(c.limpar_url(url), "")

    def test_limpar_resumo_corta_e_tira_marcacao(self):
        r = c.limpar_resumo("<p>Olá <b>mundo</b></p> " + "palavra " * 100)
        self.assertTrue(r.startswith("Olá mundo"))
        self.assertLessEqual(len(r), 244)

    def test_dominio_sem_www(self):
        self.assertEqual(c.dominio_de("https://www.Correio.com.br/a"), "correio.com.br")


class TestLeitura(Base):
    def test_texto_ignora_menu_e_rodape(self):
        texto = c.texto_do_html(pagina("Corpo da notícia."))
        self.assertIn("Corpo da notícia", texto)
        self.assertNotIn("menu", texto)
        self.assertNotIn("rodapé", texto)

    def test_data_declarada_pelo_site(self):
        self.assertEqual(c.data_do_html(pagina("x", "2026-03-04")), "2026-03-04")
        self.assertEqual(c.data_do_html('<html>"datePublished":"2026-05-06T08:00:00Z"</html>'), "2026-05-06")
        self.assertEqual(c.data_do_html("<html>sem data</html>"), "")

    def test_data_absurda_e_ignorada(self):
        futuro = (c.hoje_local() + timedelta(days=400)).isoformat()
        self.assertEqual(c.data_do_html(pagina("x", futuro)), "")
        self.assertEqual(c.data_do_html(pagina("x", "1998-01-01")), "")

    def test_endereco_google_formato_antigo(self):
        bruto = b"\x08\x13\x22\x20https://veiculo.com/materia\xd2\x01\x00"
        id_ = base64.urlsafe_b64encode(bruto).decode().rstrip("=")
        achado = c.endereco_google(f"https://news.google.com/rss/articles/{id_}?oc=5", self.baixar)
        self.assertEqual(achado, "https://veiculo.com/materia")

    def test_google_nao_resolvido_preserva_link_original(self):
        link = "https://news.google.com/rss/articles/ABC"
        reg = materia("Notícia da Unifesspa", link)
        with patch.object(c, "endereco_google", return_value=""):
            c.aplicar_verificacao(reg, self.baixar)
        self.assertEqual(reg["link"], link)
        self.assertFalse(reg["verificada"])

    def test_leitura_nao_requisita_url_invalida(self):
        downloader = Mock(side_effect=AssertionError("URL inválida não deve ser requisitada"))
        leitura = c.ler_artigo("/", "Notícia", downloader)
        self.assertFalse(leitura["ok"])
        self.assertEqual(leitura["final"], "")
        downloader.assert_not_called()

    def test_le_a_materia_uma_vez_so(self):
        self.paginas["veiculo.com/a"] = pagina("A Unifesspa abriu vagas.", "2026-02-01")
        r1 = c.ler_artigo("https://veiculo.com/a", "Matéria de teste do clipping", self.baixar)
        r2 = c.ler_artigo("https://veiculo.com/a", "Matéria de teste do clipping", self.baixar)
        self.assertEqual(r1, r2)
        self.assertEqual(len(self.baixados), 1, "a segunda leitura tem de vir do cache")
        self.assertEqual(r1["m"], 1)
        self.assertEqual(r1["pub"], "2026-02-01")
        self.assertIn("A Unifesspa abriu vagas", r1["ini"])

    def test_mencao_so_no_menu_nao_conta_mas_nao_descarta(self):
        self.paginas["v.com/menu"] = ("<html><body><header>Portal Unifesspa Notícias</header>"
                                      "<article><h1>Chuva alaga avenida</h1>A chuva alagou a avenida. "
                                      + ENCHE + "</article></body></html>")
        r = c.ler_artigo("https://v.com/menu", "Chuva alaga avenida", self.baixar)
        self.assertTrue(r["ok"])
        self.assertEqual(r["m"], 0)
        self.assertTrue(r["margem"])
        reg = materia("Chuva alaga avenida", "https://v.com/menu")
        c.aplicar_verificacao(reg, self.baixar)
        self.assertNotIn("descartada", reg, "citação só no cabeçalho não autoriza descartar")
        self.assertFalse(reg["verificada"])

    def test_pagina_compactada_e_descompactada(self):
        import gzip as g
        self.paginas["v.com/gz"] = g.compress(pagina("A Unifesspa assinou o convênio.",
                                                     titulo="Convênio assinado").encode("utf-8"))
        r = c.ler_artigo("https://v.com/gz", "Convênio assinado", lambda u: self.baixar(u))
        self.assertTrue(r["ok"])
        self.assertEqual(r["m"], 1)

    def test_pagina_curta_nao_conclui_nada(self):
        self.paginas["veiculo.com/b"] = "<html>aceite os cookies</html>"
        self.assertFalse(c.ler_artigo("https://veiculo.com/b", "Qualquer", self.baixar)["ok"])


def materia(titulo, link, data=HOJE):
    return {"data": data, "veiculo": "Veículo", "titulo": titulo, "link": link,
            "termos": ["Unifesspa"], "dominio": c.dominio_de(link), "fontes": ["Google"], "resumo": ""}


class TestVerificacao(Base):
    def test_cita_no_texto_fica(self):
        self.paginas["v.com/a"] = pagina("A Unifesspa abriu vagas.", titulo="Novidade em Marabá")
        r = c.aplicar_verificacao(materia("Novidade em Marabá", "https://v.com/a"), self.baixar)
        self.assertNotIn("descartada", r)
        self.assertTrue(r["verificada"])

    def test_nao_cita_e_descartada(self):
        self.paginas["v.com/b"] = pagina("Vestibular Unifesp 2027 abre inscrições.", titulo="Vestibular Unifesp 2027")
        r = c.aplicar_verificacao(materia("Vestibular Unifesp 2027", "https://v.com/b"), self.baixar)
        self.assertTrue(r["descartada"])
        self.assertIn("não cita", r["motivo"])

    def test_pagina_inacessivel_sem_pista_fica_pendente(self):
        # Sem conseguir ler a matéria, não há evidência suficiente para descartá-la automaticamente.
        r = c.aplicar_verificacao(materia("Qualquer", "https://v.com/sem-resposta"), self.baixar)
        self.assertNotIn("descartada", r)
        self.assertFalse(r["verificada"])
        self.assertIn("inconclusiva", r["motivo"].lower())

    def test_pagina_inacessivel_mas_resumo_cita_fica(self):
        # O título não ajuda, mas o resumo que a busca trouxe já cita a universidade: fica, mesmo
        # sem conseguir ler a matéria.
        reg = materia("Qualquer", "https://v.com/sem-resposta")
        reg["resumo"] = "Durante o evento, a Unifesspa recebeu uma homenagem."
        r = c.aplicar_verificacao(reg, self.baixar)
        self.assertNotIn("descartada", r)
        self.assertFalse(r["verificada"])

    def test_rede_social_e_sempre_descartada(self):
        # Instagram, Facebook e YouTube não são imprensa e, mesmo citando a universidade de verdade,
        # nunca entram no clipping.
        reg = materia("Foto no Instagram", "https://www.instagram.com/p/abc123/")
        reg["resumo"] = "Parabenizo, em nome da Unifesspa, a professora homenageada."
        r = c.aplicar_verificacao(reg, self.baixar)
        self.assertTrue(r["descartada"])
        self.assertIn("rede social", r["motivo"])
        self.assertEqual(self.baixados, [], "não tenta nem ler a página de rede social")

    def test_local_de_votacao_e_descartado(self):
        self.paginas["v.com/c"] = pagina("Seção na Universidade Federal do Sul e Sudeste do Pará, 51ª zona.", titulo="Resultado das eleições 2026 em Rondon do Pará")
        r = c.aplicar_verificacao(
            materia("Resultado das eleições 2026 em Rondon do Pará", "https://v.com/c"), self.baixar)
        self.assertTrue(r["descartada"])
        self.assertIn("incidental", r["motivo"])

    def test_mencao_so_na_bio_do_autor_e_descartada(self):
        # Coluna de opinião sobre outro assunto, que só cita a Unifesspa na credencial de quem
        # assina, no fim do texto (como de fato costuma vir, sem nada depois): não é cobertura
        # da universidade.
        recheio = "Este texto fala de literatura e não tem nenhuma relação com a universidade. " * 10
        corpo = (f"<article><h1>Coluna de livros</h1>{recheio}"
                 "Graduada em Letras pela UFPA; bacharela em Direito pela UNIFESSPA e leitora voraz, "
                 "por amor e vocação.</article>")
        self.paginas["v.com/h"] = f"<html><body>{corpo}</body></html>"
        r = c.aplicar_verificacao(materia("Coluna de livros", "https://v.com/h"), self.baixar)
        self.assertTrue(r["descartada"])
        self.assertIn("credencial", r["motivo"])

    def test_professor_da_unifesspa_nao_e_tratado_como_bio(self):
        # Cobertura de verdade sobre um professor ("o professor Fulano, da Unifesspa, foi premiado")
        # não pode ser confundida com a bio de quem assina o texto.
        recheio = "Em poucas linhas: outros assuntos do dia, sem relação com a universidade. " * 10
        corpo = (f"<article><h1>Coluna de notas</h1>{recheio}"
                 "O professor Fulano de Tal, da Universidade Federal do Sul e Sudeste do Pará "
                 f"(Unifesspa), foi reconhecido com um prêmio nacional. {recheio}</article>")
        self.paginas["v.com/i"] = f"<html><body>{corpo}</body></html>"
        r = c.aplicar_verificacao(materia("Coluna de notas", "https://v.com/i"), self.baixar)
        self.assertNotIn("descartada", r)

    def test_mencao_fora_da_bio_alem_da_bio_nao_e_descartada(self):
        # Quando há menção real em outro trecho, além da bio de quem assina, a matéria fica.
        self.paginas["v.com/j"] = pagina(
            "A Unifesspa lançou um edital de bolsas para estudantes. "
            "Graduada em Letras pela UFPA; bacharela em Direito pela UNIFESSPA e leitora voraz.",
            titulo="Notícia com bio")
        r = c.aplicar_verificacao(materia("Notícia com bio", "https://v.com/j"), self.baixar)
        self.assertNotIn("descartada", r)

    def test_restaura_quando_passa_a_citar(self):
        self.paginas["v.com/d"] = pagina("A Unifesspa anunciou o resultado.", titulo="Notícia")
        reg = materia("Notícia", "https://v.com/d")
        reg["descartada"] = True
        reg["motivo"] = "O texto da matéria não cita a Unifesspa."
        self.assertNotIn("descartada", c.aplicar_verificacao(reg, self.baixar))

    def test_resumo_troca_pelo_trecho_da_mencao_em_boletim(self):
        # Coluna/boletim de vários assuntos: o resumo trazido pela busca descreve a coluna inteira
        # (o primeiro assunto, sobre outra coisa), mas o texto lido tem, mais adiante, um parágrafo
        # de verdade sobre a Unifesspa. O resumo deve passar a mostrar esse trecho, não a descrição
        # genérica da coluna.
        recheio = "Um assunto qualquer que não tem nada a ver. " * 20
        corpo = (f"<article><h1>Coluna de hoje</h1>{recheio}"
                 "Em Poucas Linhas: o professor Abílio, da Unifesspa, foi premiado pela Unicamp. "
                 f"{recheio}</article>")
        self.paginas["v.com/f"] = f"<html><body>{corpo}</body></html>"
        reg = materia("Coluna de hoje", "https://v.com/f")
        reg["resumo"] = "Mais tradicional coluna do jornalismo paraense, fala de política e economia."
        c.aplicar_verificacao(reg, self.baixar)
        self.assertNotIn("descartada", reg)
        self.assertIn("Unifesspa", reg["resumo"])
        self.assertIn("Abílio", reg["resumo"])

    def test_resumo_nao_usa_corpo_sem_confirmacao(self):
        from unittest.mock import patch
        reg = materia("Notícia", "https://v.com/sem-bloco")
        leitura = {"m": 1, "ok": True, "ini": "Unifesspa em recomendação lateral", "corpo_confirmado": False}
        with patch.object(c, "verificar", return_value=("?", leitura)):
            c.aplicar_verificacao(reg, self.baixar)
        self.assertEqual(reg["resumo"], "")
        self.assertFalse(reg["verificada"])

    def test_resumo_nao_usa_texto_sem_mencao(self):
        from unittest.mock import patch
        reg = materia("Notícia", "https://v.com/sem-mencao")
        leitura = {"m": 0, "ok": True, "ini": "Outra notícia", "corpo_confirmado": True}
        with patch.object(c, "verificar", return_value=("nao", leitura)):
            c.aplicar_verificacao(reg, self.baixar)
        self.assertEqual(reg["resumo"], "")
        self.assertTrue(reg["descartada"])

    def test_resumo_existente_que_ja_cita_e_preservado(self):
        # Quando o resumo que já veio da busca já fala da Unifesspa, não há por que trocar.
        self.paginas["v.com/g"] = pagina("A Unifesspa também participou.", titulo="Notícia")
        reg = materia("Notícia", "https://v.com/g")
        reg["resumo"] = "A Unifesspa lançou um edital de bolsas para estudantes de graduação."
        c.aplicar_verificacao(reg, self.baixar)
        self.assertEqual(reg["resumo"], "A Unifesspa lançou um edital de bolsas para estudantes de graduação.")

    def test_nomeia_veiculo_quando_so_havia_o_dominio(self):
        self.paginas["v.com/e"] = pagina("A Unifesspa participou do evento.", titulo="Notícia")
        reg = materia("Notícia", "https://v.com/e")
        reg["veiculo"] = "v.com"
        reg["dominio"] = "v.com"
        c.NOMES_POR_DOMINIO["v.com"] = "Veículo Batizado"
        try:
            c.aplicar_verificacao(reg, self.baixar)
        finally:
            c.NOMES_POR_DOMINIO.pop("v.com")
        self.assertEqual(reg["veiculo"], "Veículo Batizado")

    def test_guarda_link_real_data_e_resumo(self):
        bruto = b"\x08\x13\x22\x20https://correiodecarajas.com.br/x\xd2\x01\x00"
        id_ = base64.urlsafe_b64encode(bruto).decode().rstrip("=")
        self.paginas["correiodecarajas.com.br/x"] = pagina("A Unifesspa inaugurou o prédio.", "2026-04-02", "Prédio novo")
        reg = materia("Prédio novo", f"https://news.google.com/rss/articles/{id_}", data="2026-04-09")
        c.aplicar_verificacao(reg, self.baixar)
        self.assertEqual(reg["link"], "https://correiodecarajas.com.br/x")
        self.assertEqual(reg["veiculo"], "Veículo", "o nome já existente é preservado")
        self.assertEqual(reg["data"], "2026-04-02", "a data do site corrige a do agregador")
        self.assertEqual(reg["data_feed"], "2026-04-09")
        self.assertTrue(reg["resumo"])


class TestTavily(Base):
    def test_filtros_datas_e_cota(self):
        chamadas = []
        def post(payload, token):
            chamadas.append(payload)
            return {"results": [
                {"url": "https://jornal.example/materia", "title": "Unifesspa",
                 "published_date": "Wed, 09 Dec 2026 10:00:00 GMT", "content": "Notícia"},
                {"url": "https://dados.unifesspa.edu.br/page", "title": "Unifesspa",
                 "published_date": "2026-12-09"},
                {"url": "https://jornal.example/sem-data", "title": "Unifesspa"},
                {"url": "https://revistaedugeo.com.br/citationstylelanguage/get/abc", "title": "Untitled", "published_date": "2026-12-09"},
                {"url": "https://jornal.example/antiga", "title": "Unifesspa",
                 "published_date": "2025-12-09"}]}
        c.REQUISICOES_API.clear()
        avisos = []
        with patch.dict(os.environ, {"TAVILY_API_KEY": "teste"}):
            for _ in range(4):
                itens = c.consulta_tavily("Unifesspa", date(2026,12,5), date(2026,12,13), avisos, post)
                self.assertEqual(len(itens), 1)
                self.assertEqual(itens[0]["data"], "2026-12-09")
            self.assertEqual(c.consulta_tavily("Unifesspa", date(2026,12,5), date(2026,12,13), avisos, post), [])
        self.assertEqual(len(chamadas), 4)
        self.assertTrue(chamadas[0]["filter_by_published_date"])
        self.assertEqual(chamadas[0]["search_depth"], "advanced")
        self.assertFalse(chamadas[0]["auto_parameters"])
        self.assertTrue(any("teto diário" in a for a in avisos))

    def test_rotina_e_janela(self):
        self.assertIn("tavily", c.FONTES)
        self.assertIn("tavily", c.FONTES_ROTINA)
        fim = date(2026,12,12)
        self.assertEqual(len(list(c.tarefas(["tavily"], fim-timedelta(days=7), fim, 7, fim))), 2)


class TestAPIs(Base):
    def test_gnews_respeita_cota_diaria_persistida(self):
        respostas = []

        def baixar(url):
            respostas.append(url)
            return json.dumps({"totalArticles": 0, "articles": []}).encode()

        c.LIMITES_REQUISICOES_API["gnews"] = 1
        self.addCleanup(c.LIMITES_REQUISICOES_API.update, {"gnews": 40})
        estado, valido = c.carregar_consumo_apis()
        self.assertTrue(valido)
        c.USO_APIS.update(estado)
        c.USO_APIS_ATIVO = True
        avisos = []
        with patch.dict(os.environ, {"GNEWS_API_TOKEN": "test-token"}):
            c.consulta_gnews("Unifesspa", date(2026, 3, 1), date(2026, 3, 8), baixar, avisos)
            c.USO_APIS.clear()
            estado, valido = c.carregar_consumo_apis()
            self.assertTrue(valido)
            c.USO_APIS.update(estado)
            c.REQUISICOES_API.clear()
            c.consulta_gnews("Unifesspa", date(2026, 3, 1), date(2026, 3, 8), baixar, avisos)
        self.assertEqual(len(respostas), 1)
        self.assertEqual(json.loads(c.USO_APIS_PATH.read_text())["requests"]["gnews"], 1)
        self.assertTrue(any("teto diário" in aviso for aviso in avisos))

    def test_contador_diario_invalido_bloqueia_api(self):
        c.USO_APIS_PATH.write_text("{", encoding="utf-8")
        estado, valido = c.carregar_consumo_apis()
        self.assertFalse(valido)
        c.USO_APIS_VALIDO = False
        c.USO_APIS_ATIVO = True
        chamadas = []
        avisos = []
        with patch.dict(os.environ, {"GNEWS_API_TOKEN": "test-token"}):
            itens = c.consulta_gnews(
                "Unifesspa", date(2026, 3, 1), date(2026, 3, 8),
                lambda url: chamadas.append(url), avisos)
        self.assertEqual(itens, [])
        self.assertEqual(chamadas, [])
        self.assertTrue(any("contador diário" in aviso.lower() for aviso in avisos))

    def test_currents_pagina_em_janelas_e_normaliza_data(self):
        chamadas = []

        def baixar(url):
            chamadas.append(url)
            pagina_api = int(c.urllib.parse.parse_qs(c.urllib.parse.urlsplit(url).query)["page_number"][0])
            quantidade = 20 if pagina_api == 1 else 1
            noticias = [{
                "title": f"Notícia {i}",
                "author": "Portal",
                "url": f"https://portal.example/noticia-{pagina_api}-{i}",
                "published": "2026-03-04T10:00:00Z",
                "description": "Unifesspa em destaque",
            } for i in range(quantidade)]
            return json.dumps({"status": "ok", "news": noticias}).encode()

        c.REQUISICOES_API.clear()
        with patch.dict(os.environ, {"NEWS_API_TOKEN": "test-token"}):
            itens = c.consulta_currents(
                "Universidade Federal do Sul e Sudeste do Pará",
                date(2026, 3, 1), date(2026, 3, 8), baixar, [])
        self.assertEqual(len(itens), 21)
        self.assertEqual(itens[0]["data"], "2026-03-04")
        self.assertEqual(c.padronizar(itens[0])["veiculo"], "portal.example")
        self.assertEqual(len(chamadas), 2)
        self.assertEqual(
            c.urllib.parse.parse_qs(c.urllib.parse.urlsplit(chamadas[0]).query)["keywords"],
            ['"Universidade Federal do Sul e Sudeste do Pará"'])

    def test_gnews_respeita_linguagem_paginacao_e_nao_guarda_token(self):
        chamadas = []

        def baixar(url):
            chamadas.append(url)
            return json.dumps({
                "totalArticles": 1,
                "articles": [{"title": "Notícia Unifesspa", "description": "Resumo",
                              "url": "https://portal.example/a",
                              "publishedAt": "2026-03-04T10:00:00Z",
                              "source": {"name": "Portal"}}],
            }).encode()

        c.REQUISICOES_API.clear()
        with patch.dict(os.environ, {"GNEWS_API_TOKEN": "test-token"}):
            itens = c.consulta_gnews("Unifesspa", date(2026, 3, 1), date(2026, 3, 8), baixar, [])
        params = c.urllib.parse.parse_qs(c.urllib.parse.urlsplit(chamadas[0]).query)
        self.assertEqual(params["lang"], ["pt"])
        self.assertEqual(params["country"], ["br"])
        self.assertEqual(params["token"], ["test-token"])
        self.assertEqual(itens[0]["data"], "2026-03-04")
        self.assertNotIn("test-token", json.dumps(itens))

    def test_gdelt_repete_mensagem_de_limite_e_detecta_truncamento(self):
        respostas = iter([b"Please limit your requests", b'{"articles":[]}'])
        self.assertEqual(
            c.consulta_gdelt("Unifesspa", date(2026, 3, 1), date(2026, 3, 2),
                             lambda _url: next(respostas)), [])
        with self.assertRaisesRegex(RuntimeError, "limite/indisponibilidade"):
            c.consulta_gdelt("Unifesspa", date(2026, 3, 1), date(2026, 3, 2),
                             lambda _url: b"Please limit your requests")
        artigos = [{"title": f"Matéria {i}", "domain": "portal.example",
                    "seendate": "20260304120000", "url": f"https://portal.example/{i}"}
                   for i in range(c.LIMITE_GDELT)]
        avisos = []
        c.coletar_gdelt("Unifesspa", date(2026, 3, 4), date(2026, 3, 5),
                        lambda _url: json.dumps({"articles": artigos}).encode(), avisos)
        self.assertTrue(any("truncada" in aviso for aviso in avisos))

    def test_gdelt_unifica_termos_e_preserva_janela(self):
        hoje = date(2026, 12, 12)
        tarefas = list(c.tarefas(["gdelt"], hoje-timedelta(days=7), hoje, 7, hoje))
        self.assertEqual(len(tarefas), 1)
        downloader = Mock(return_value=b'{"articles":[]}')
        self.assertEqual(tarefas[0][2](downloader, []), [])
        params = c.urllib.parse.parse_qs(c.urllib.parse.urlsplit(downloader.call_args.args[0]).query)
        self.assertEqual(params["query"], ['("Unifesspa" OR "Universidade Federal do Sul e Sudeste do Pará") sourcelang:portuguese'])
        self.assertEqual(params["startdatetime"], ["20261205000000"])
        self.assertEqual(params["enddatetime"], ["20261212235959"])

    def test_gdelt_retry_after_longo_sem_alterar_outras_fontes(self):
        headers = email.message.Message()
        headers["Retry-After"] = "120"
        erro = c.urllib.error.HTTPError("https://example.test", 429, "Too Many Requests", headers, None)
        with patch.object(c, "gdelt_baixar_uma_vez", side_effect=[erro, b'{"articles":[]}']) as baixar, patch("time.sleep") as dormir:
            self.assertEqual(c.consulta_gdelt("Unifesspa", date(2026, 12, 1), date(2026, 12, 2)), [])
        self.assertEqual(baixar.call_count, 2)
        dormir.assert_called_once_with(120.0)
        self.assertIsNone(c.espera_retentativa("120", 0))
        headers.replace_header("Retry-After", "3600")
        with patch.object(c, "gdelt_baixar_uma_vez", side_effect=erro) as baixar, patch("time.sleep") as dormir:
            with self.assertRaises(c.urllib.error.HTTPError):
                c.consulta_gdelt("Unifesspa", date(2026, 12, 1), date(2026, 12, 2))
        self.assertEqual(baixar.call_count, 1)
        dormir.assert_not_called()

    def test_gdelt_respostas_vazias_invalidas_nao_sao_sucesso(self):
        for corpo in (b"", b"{}", b'{"articles":null}', b'{"articles":[null]}'):
            with self.subTest(corpo=corpo):
                downloader = Mock(return_value=corpo)
                with self.assertRaises(c.GDELTRespostaInvalida):
                    c.consulta_gdelt("Unifesspa", date(2026, 12, 1), date(2026, 12, 2), downloader)
                self.assertEqual(downloader.call_count, c.GDELT_TENTATIVAS)

    def test_buscas_direcionadas_portais_com_falha(self):
        hoje = date(2026, 12, 12)
        tarefas = list(c.tarefas(["sites"], hoje-timedelta(days=7), hoje, 7, hoje))
        for dom, nome in c.LOCAIS_FALLBACK_BUSCA.items():
            for fonte in (nome+" (Google direcionado)", nome+" (Bing)"):
                ts = [t for t in tarefas if t[0] == fonte]
                self.assertEqual(len(ts), 2)
                self.assertTrue(all(t[3] == nome for t in ts))
                downloader = Mock(return_value=b'<rss><channel/></rss>')
                ts[0][2](downloader, [])
                params = c.urllib.parse.parse_qs(c.urllib.parse.urlsplit(downloader.call_args.args[0]).query)
                self.assertIn("site:"+dom, params["q"][0])

    def test_baixar_respeita_retry_after(self):
        headers = email.message.Message()
        headers["Retry-After"] = "2"
        erro = c.urllib.error.HTTPError(
            "https://example.test", 429, "Too Many Requests", headers, None)
        resposta = MagicMock()
        resposta.__enter__.return_value.read.return_value = b"ok"
        with patch("urllib.request.urlopen", side_effect=[erro, resposta]), \
                patch("time.sleep") as dormir:
            self.assertEqual(c.baixar("https://example.test"), b"ok")
        dormir.assert_called_once_with(2.0)


class TestFontes(Base):
    def test_google_noticias(self):
        self.paginas["news.google.com/rss/search"] = """<rss><channel><item>
            <title>Unifesspa abre vagas - Correio de Carajás</title>
            <link>https://news.google.com/rss/articles/ABC</link>
            <pubDate>Tue, 06 Oct 2026 12:00:00 GMT</pubDate>
            <source url="https://correiodecarajas.com.br">Correio de Carajás</source>
            </item></channel></rss>"""
        itens = c.consulta("Unifesspa", date(2026, 10, 1), date(2026, 10, 8), self.baixar)
        self.assertEqual(len(itens), 1)
        self.assertEqual(itens[0]["titulo"], "Unifesspa abre vagas")
        self.assertEqual(itens[0]["data"], "2026-10-06")
        self.assertEqual(itens[0]["dominio"], "correiodecarajas.com.br")

    def test_api_do_wordpress(self):
        self.paginas["wp-json/wp/v2/posts"] = json.dumps([
            {"link": "https://v.com/1", "title": {"rendered": "Unifesspa &amp; Vale"},
             "date": "2026-09-30T09:00:00", "excerpt": {"rendered": "<p>Trecho da matéria.</p>"}}])
        itens = c.consulta_wp_rest("https://v.com", "Veículo", "Unifesspa", date(2026, 9, 1), self.baixar)
        self.assertEqual(itens[0]["titulo"], "Unifesspa & Vale")
        self.assertEqual(itens[0]["data"], "2026-09-30")
        self.assertEqual(itens[0]["resumo"], "Trecho da matéria.")

    def test_busca_local_usa_feed_quando_nao_ha_api(self):
        self.paginas["feed=rss2"] = """<rss><channel><item><title>Unifesspa em Canaã</title>
            <link>https://v.com/2</link><pubDate>Mon, 28 Sep 2026 10:00:00 GMT</pubDate>
            <description>Resumo</description></item></channel></rss>"""
        itens = c.consulta_local("https://v.com", "Veículo", "Unifesspa", date(2026, 9, 1), self.baixar)
        self.assertEqual(len(itens), 1)
        self.assertTrue(any("wp-json" in u for u in self.baixados), "tenta a API antes do feed")

    def test_feed_geral_filtra_pelo_texto(self):
        self.paginas["/feed/"] = """<rss><channel>
            <item><title>Obra em Marabá</title><link>https://v.com/a</link>
              <pubDate>Mon, 28 Sep 2026 10:00:00 GMT</pubDate><description>Sem pista no resumo</description></item>
            <item><title>Congresso na Unifesspa</title><link>https://v.com/b</link>
              <pubDate>Mon, 28 Sep 2026 11:00:00 GMT</pubDate><description>x</description></item>
            <item><title>Trânsito parado</title><link>https://v.com/c</link>
              <pubDate>Mon, 28 Sep 2026 12:00:00 GMT</pubDate><description>y</description></item>
            </channel></rss>"""
        self.paginas["v.com/a"] = pagina("Obra entregue pela Unifesspa.")
        self.paginas["v.com/c"] = pagina("Nada a ver com a universidade.")
        itens = c.consulta_feed("https://v.com", "Veículo", date(2026, 9, 1), self.baixar)
        self.assertEqual(sorted(x["titulo"] for x in itens), ["Congresso na Unifesspa", "Obra em Marabá"])

    def test_feed_indisponivel_registra_falha(self):
        with self.assertRaisesRegex(RuntimeError, "feed indisponível"):
            c.consulta_feed("https://v.com", "Veículo", c.hoje_local(), self.baixar)

    def test_feed_html_nao_e_rss(self):
        self.paginas["/feed/"] = "<html><body>Bloqueado</body></html>"
        with self.assertRaisesRegex(ValueError, "formato RSS inválido"):
            c.consulta_feed("https://v.com", "Veículo", c.hoje_local(), self.baixar)

    def test_feed_valido_vazio(self):
        self.paginas["/feed/"] = "<rss><channel></channel></rss>"
        self.assertEqual(c.consulta_feed("https://v.com", "Veículo", c.hoje_local(), self.baixar), [])

    def test_api_indisponivel_avisa_e_busca_feed(self):
        self.paginas["feed=rss2"] = "<rss><channel></channel></rss>"
        avisos = []
        self.assertEqual(c.consulta_local("https://v.com", "Veículo", "Unifesspa", c.hoje_local(), self.baixar, avisos), [])
        self.assertEqual(len(avisos), 1)
        self.assertIn("WordPress API indisponível", avisos[0])

    def test_feed_parcial_preserva_resultados(self):
        def baixar(url):
            if "paged=2" in url:
                raise RuntimeError("falha simulada")
            return b'<rss><channel><item><title>Unifesspa</title><link>https://v.com/a</link><pubDate>Mon, 28 Sep 2026 10:00:00 GMT</pubDate></item></channel></rss>'
        avisos = []
        itens = c.consulta_feed("https://v.com", "Veículo", date(2026,9,1), baixar, avisos)
        self.assertEqual(len(itens), 1)
        self.assertIn("interrompido", avisos[0])

    def test_portais_canais_alternativos(self):
        self.assertNotIn("http://www.an10.com.br", c.LOCAIS_WORDPRESS)
        self.assertEqual(c.LOCAIS_SEM_FEED["an10.com.br"], "Jornal A Notícia (AN10)")
        self.assertIn("https://portalamazonia.com", c.LOCAIS_APENAS_API)
        tarefas = list(c.tarefas_extras(["feeds"], c.hoje_local(), c.hoje_local(), c.hoje_local()))
        self.assertFalse(any(x[0] == "Portal Amazônia (feed)" for x in tarefas))

    def test_ampliacao_regional_preserva_nomes_historicos(self):
        dominios = ("paraonline.com.br", "portalpara24horas.com.br", "radiocarajasfm.com.br", "paramais.com.br")
        tarefas = list(c.tarefas_extras(["feeds"], c.hoje_local(), c.hoje_local(), c.hoje_local()))
        for dominio in dominios:
            self.assertEqual(c.LOCAIS_WORDPRESS["https://" + dominio], dominio)
            self.assertEqual(c.NOMES_POR_DOMINIO[dominio], dominio)
            self.assertNotIn("https://" + dominio, c.LOCAIS_APENAS_API)
            self.assertEqual(sum(x[3] == dominio for x in tarefas), 1)
            self.assertEqual(c.nome_por_endereco("https://" + dominio + "/noticia"), dominio)
        for dominio in ("falaseriocarajas.com.br", "carajasdefato.com.br"):
            self.assertNotIn("https://" + dominio, c.LOCAIS_WORDPRESS)

    def test_segunda_etapa_regional_preserva_nomes_historicos(self):
        portais = (("aprovinciadopara.com.br","A Província do Pará"),("redenoticiasdamazonia.com.br","redenoticiasdamazonia.com.br"),("paineldeempregospara.com.br","paineldeempregospara.com.br"))
        tarefas = list(c.tarefas_extras(["feeds"], c.hoje_local(), c.hoje_local(), c.hoje_local()))
        for dominio, nome in portais:
            self.assertEqual(c.LOCAIS_WORDPRESS["https://" + dominio], nome)
            self.assertEqual(c.NOMES_POR_DOMINIO[dominio], nome)
            self.assertEqual(c.nome_por_endereco("https://" + dominio + "/noticia"), nome)
            self.assertEqual(sum(x[3] == nome for x in tarefas), 1)
        for dominio in ("revistaamazonia.com.br", "falaseriocarajas.com.br", "carajasdefato.com.br"):
            self.assertNotIn("https://" + dominio, c.LOCAIS_WORDPRESS)

    def test_amazonia_api_vazia_nao_tenta_rss(self):
        self.paginas["wp-json/wp/v2/posts"] = "[]"
        self.assertEqual(c.consulta_local("https://portalamazonia.com", "Portal Amazônia", "Unifesspa", c.hoje_local(), self.baixar, []), [])
        self.assertEqual(len(self.baixados), 1)

    def test_feed_respeita_o_limite_de_leituras(self):
        itens = [c._item(f"Matéria {i}", "V", f"https://v.com/{i}", HOJE, f"https://v.com/{i}")
                 for i in range(10)]
        for i in range(10):
            self.paginas[f"v.com/{i}"] = pagina("Fala da Unifesspa.")
        guardados = c.filtrar_mencao(itens, self.baixar, limite=3)
        self.assertEqual(len(guardados), 3)
        self.assertEqual(len(self.baixados), 3)

    def test_alerta_do_google(self):
        self.paginas["alerts/feeds"] = """<?xml version="1.0" encoding="utf-8"?>
            <feed xmlns="http://www.w3.org/2005/Atom">
            <entry><title type="html">Ramo estudantil na &lt;b&gt;Unifesspa&lt;/b&gt; - Correio</title>
              <link href="https://www.google.com/url?rct=j&amp;url=https://correiodecarajas.com.br/ramo&amp;ct=ga"/>
              <published>2026-10-15T09:00:00Z</published>
              <content type="html">O ramo do IEEE na &lt;b&gt;Unifesspa&lt;/b&gt; come&#231;ou.</content></entry>
            <entry><title type="html">Arquivos IEEE - Correio</title>
              <link href="https://www.google.com/url?rct=j&amp;url=https://correiodecarajas.com.br/tag/ieee&amp;ct=ga"/>
              <published>2026-10-15T09:00:00Z</published><content type="html">x</content></entry>
            <entry><title type="html">Sem endereço</title>
              <link href="https://www.google.com/url?rct=j&amp;ct=ga"/>
              <published>2026-10-15T09:00:00Z</published><content type="html">y</content></entry>
            </feed>"""
        itens = c.consulta_alerta("https://www.google.com/alerts/feeds/1/2", "Unifesspa", self.baixar)
        self.assertEqual(len(itens), 1, "página de tag e entrada sem endereço ficam de fora")
        self.assertEqual(itens[0]["titulo"], "Ramo estudantil na Unifesspa - Correio")
        self.assertEqual(itens[0]["link"], "https://correiodecarajas.com.br/ramo")
        self.assertEqual(itens[0]["data"], "2026-10-15")
        self.assertEqual(itens[0]["resumo"], "O ramo do IEEE na Unifesspa começou.")

    def test_lista_paginada_nao_e_materia(self):
        self.assertFalse(c.eh_materia("https://v.com/page/6940"))
        self.assertFalse(c.eh_materia("https://v.com/?s=unifesspa"))
        self.assertTrue(c.eh_materia("https://v.com/noticia-sobre-a-unifesspa"))

    def test_sitemap_de_noticias(self):
        self.paginas["sitemap-news.xml"] = """<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"
            xmlns:news="http://www.google.com/schemas/sitemap-news/0.9">
            <url><loc>https://g.com/1</loc><news:news><news:title>Unifesspa firma parceria</news:title>
              <news:publication_date>2026-10-14T08:00:00-03:00</news:publication_date></news:news></url>
            <url><loc>https://g.com/2</loc><news:news><news:title>Chuva alaga avenida</news:title>
              <news:publication_date>2026-10-14T09:00:00-03:00</news:publication_date></news:news></url>
            </urlset>"""
        self.paginas["g.com/2"] = pagina("Sem relação com a universidade.")
        itens = c.consulta_sitemap_news("https://g.com/sitemap-news.xml", "Gazeta Carajás", self.baixar)
        self.assertEqual([x["titulo"] for x in itens], ["Unifesspa firma parceria"])
        self.assertEqual(itens[0]["data"], "2026-10-14")


class TestTermos(Base):
    def test_nome_de_dirigente_sozinho_nao_conta(self):
        self.assertEqual(c.mencoes(c.norm("O professor Francisco Ribeiro da Costa, de outra cidade")), 0)

    def test_nome_de_dirigente_com_a_universidade_conta(self):
        self.assertEqual(c.mencoes(c.norm("O reitor Francisco Ribeiro da Costa, da Unifesspa, assinou")), 2)

    def test_homonimo_do_reitor_e_descartado(self):
        self.paginas["v.com/hom"] = pagina("Francisco Ribeiro da Costa, vereador em outro estado, votou.",
                                           titulo="Vereador vota projeto")
        r = c.aplicar_verificacao(materia("Vereador vota projeto", "https://v.com/hom"), self.baixar)
        self.assertTrue(r["descartada"])

    def test_lista_veiculos_sem_nome(self):
        regs = [materia("A", "https://novoportal.com.br/1"), materia("B", "https://novoportal.com.br/2"),
                materia("C", "https://correiodecarajas.com.br/3")]
        for r in regs:
            r["veiculo"] = "novoportal.com.br" if "novoportal" in r["link"] else "Correio de Carajás"
        fora = materia("D", "https://outro.com/4")
        fora["descartada"] = True
        achados = c.veiculos_sem_nome(regs + [fora])
        self.assertEqual([(x["dominio"], x["materias"]) for x in achados], [("novoportal.com.br", 2)])
        self.assertEqual(achados[0]["nomes"], ["novoportal.com.br"])


class TestNomes(Base):
    def test_g1_amp_e_editorias(self):
        original = "https://g1.globo.com/pa/para/noticia/x.ghtml"
        amp = "https://g1.globo.com/google/amp/pa/para/noticia/x.ghtml?utm_source=teste"
        self.assertEqual(c.nome_g1(amp), "G1 Pará")
        self.assertEqual(c.chave_indice_url(amp), c.chave_indice_url(original))
        self.assertNotEqual(c.chave_indice_url(original), c.chave_indice_url(original.replace("x.ghtml", "y.ghtml")))
        antigo = {"titulo": "Título antigo", "veiculo": "G1", "dominio": "g1.globo.com", "link": original, "data": "2026-12-01"}
        novo = dict(antigo, titulo="Título novo", link=amp, veiculo="G1 Pará")
        self.assertIs(c.Indice([antigo]).achar(novo), antigo)
        self.assertIsNone(c.Indice([antigo]).achar(dict(antigo, link=original.replace('x.ghtml','outro.ghtml'))))
        self.assertEqual(c.padronizar(novo, "G1")["veiculo"], "G1 Pará")
        self.assertEqual(c.nome_g1("https://news.google.com/rss/articles/ABC", "g1.globo.com", "G1 Pará"), "G1 Pará")

    def test_g1_do_para_e_separado_do_nacional(self):
        self.assertEqual(c.nome_por_endereco("https://g1.globo.com/pa/para/noticia/x"), "G1 Pará")
        self.assertEqual(c.nome_por_endereco("https://g1.globo.com/pa/santarem-regiao/noticia/x"), "G1 Santarém e Região")
        self.assertEqual(c.nome_por_endereco("https://g1.globo.com/educacao/noticia/y"), "G1")
        self.assertEqual(c.nome_por_endereco("https://g1.globo.com/pe/pernambuco/noticia/z"), "G1 Pernambuco")

    def test_link_do_google_ainda_nao_resolvido_fica_com_o_nome_do_dominio(self):
        self.assertEqual(c.nome_por_endereco("https://news.google.com/rss/articles/ABC", "g1.globo.com"), "G1 — editoria não identificada")

    def test_dominio_desconhecido_nao_ganha_nome(self):
        self.assertEqual(c.nome_por_endereco("https://sitequalquer.com.br/x"), "")

    def test_identificador_igual_ao_da_pagina(self):
        # Mesmo cálculo do javascript da página (djb2 em base 36), conferido contra ele.
        self.assertEqual(c.id_da_pagina("Matéria X", "G1"), "a92j654")
        self.assertEqual(c.id_da_pagina("Unifesspa lança curso", "Correio de Carajás"), "a16felrj")

    def test_renomear_leva_as_revisoes_junto(self):
        regs = [materia("Eleição em Rondon", "https://g1.globo.com/pa/para/noticia/1"),
                materia("Nota nacional", "https://g1.globo.com/educacao/noticia/2"),
                materia("Coluna", "https://www.zedudu.com.br/post/3")]
        regs[0]["veiculo"] = "g1"; regs[0]["dominio"] = "g1.globo.com"
        regs[1]["veiculo"] = "G1"; regs[1]["dominio"] = "g1.globo.com"
        regs[2]["veiculo"] = "ZÉ DUDU"; regs[2]["dominio"] = "zedudu.com.br"
        revisoes = {"over": {c.id_da_pagina("Eleição em Rondon", "g1"): {"tom": "Neutro"}},
                    "veiculos": {"g1": "Nacional"}, "manuais": []}
        mudancas = c.renomear_veiculos(regs, revisoes)
        self.assertEqual([r["veiculo"] for r in regs], ["G1 Pará", "G1", "Zé Dudu"])
        self.assertIn(c.id_da_pagina("Eleição em Rondon", "G1 Pará"), revisoes["over"],
                      "o tom classificado tem de acompanhar o novo nome")
        self.assertEqual(revisoes["over"][c.id_da_pagina("Eleição em Rondon", "G1 Pará")]["tom"], "Neutro")
        self.assertEqual(revisoes["veiculos"], {"G1 Pará": "Nacional"})
        self.assertEqual(sum(m[2] for m in mudancas), 2)

    def test_renomear_de_ponta_a_ponta(self):
        reg = materia("Coluna", "https://www.zedudu.com.br/post/3")
        reg["veiculo"] = "ZÉ DUDU"; reg["dominio"] = "zedudu.com.br"
        c.JSON_PATH.write_text(json.dumps([reg]), encoding="utf-8")
        c.REVISOES_PATH.write_text(json.dumps(
            {"over": {c.id_da_pagina("Coluna", "ZÉ DUDU"): {"tom": "Positivo"}}, "veiculos": {}, "manuais": []}),
            encoding="utf-8")
        self.assertEqual(c.principal(["--renomear"], self.baixar), 0)
        self.assertEqual(json.loads(c.JSON_PATH.read_text(encoding="utf-8"))[0]["veiculo"], "Zé Dudu")
        rev = json.loads(c.REVISOES_PATH.read_text(encoding="utf-8"))
        self.assertIn(c.id_da_pagina("Coluna", "Zé Dudu"), rev["over"])
        self.assertEqual(len(self.baixados), 0, "renomear não acessa a internet")


class TestArquivo(Base):
    def test_nao_duplica_pelo_endereco(self):
        indice = c.Indice([materia("Título de um jeito", "https://v.com/a/?utm_source=x")])
        self.assertIsNotNone(indice.achar(materia("Título de outro jeito", "https://v.com/a")))

    def test_indice_nao_une_registros_por_url_invalida(self):
        a = materia("Primeira matéria", "/")
        b = materia("Outra matéria", "/")
        indice = c.Indice([a])
        self.assertIsNone(indice.achar(b))
        self.assertEqual(indice.por_url, {})
        self.assertIs(indice.achar(a), a)

    def test_nao_duplica_pelo_titulo_e_veiculo(self):
        indice = c.Indice([materia("Mesma matéria", "https://v.com/a")])
        self.assertIsNotNone(indice.achar(materia("Mesma  matéria!", "https://outro.com/b")))

    def test_planilha_nao_leva_as_descartadas(self):
        boa = materia("Fica", "https://v.com/a")
        ruim = materia("Sai", "https://v.com/b")
        ruim["descartada"] = True
        c.salvar([boa, ruim])
        planilha = c.CSV_PATH.read_text(encoding="utf-8-sig")
        self.assertIn("Fica", planilha)
        self.assertNotIn("Sai", planilha)

    def test_planilha_tem_coluna_de_resumo(self):
        reg = materia("Com resumo", "https://v.com/a")
        reg["resumo"] = "Primeiras linhas da matéria."
        c.salvar([reg])
        planilha = c.CSV_PATH.read_text(encoding="utf-8-sig")
        self.assertIn("Resumo", planilha.splitlines()[0])
        self.assertIn("Primeiras linhas da matéria.", planilha)

    def test_inconclusiva_permanece_pendente_no_csv(self):
        reg = materia("Leitura não conclusiva", "https://v.com/a")
        reg.update({"verificada": False, "motivo": "Leitura inconclusiva; aguarda revisão editorial."})
        c.salvar([reg])
        salvo = json.loads(c.JSON_PATH.read_text(encoding="utf-8"))[0]
        self.assertFalse(salvo.get("descartada", False))
        self.assertEqual(salvo["situacao_editorial"], "pendente")
        self.assertIn("pendente", c.CSV_PATH.read_text(encoding="utf-8-sig"))


class TestRotina(Base):
    def test_reverificacao_limpa_o_que_ja_estava_salvo(self):
        self.paginas["v.com/a"] = pagina("A Unifesspa divulgou o edital.", titulo="Edital")
        self.paginas["v.com/b"] = pagina("Vestibular Unifesp 2027.", titulo="Vestibular Unifesp")
        c.JSON_PATH.write_text(json.dumps([materia("Edital", "https://v.com/a"),
                                           materia("Vestibular Unifesp", "https://v.com/b")]),
                               encoding="utf-8")
        self.assertEqual(c.principal(["--reverificar"], self.baixar), 0)
        salvos = {r["titulo"]: r for r in json.loads(c.JSON_PATH.read_text(encoding="utf-8"))}
        self.assertTrue(salvos["Vestibular Unifesp"]["descartada"])
        self.assertNotIn("descartada", salvos["Edital"])
        self.assertTrue(c.CACHE_PATH.exists(), "o cache evita reler tudo na próxima vez")

    def test_reverificacao_revisa_descartadas_e_listas_eleitorais(self):
        self.paginas["v.com/a"] = pagina("Agora a Unifesspa aparece no texto.", titulo="Voltou")
        self.paginas["v.com/c"] = pagina("Seção na Universidade Federal do Sul e Sudeste do Pará, 51ª zona.",
                                         titulo="Resultado das eleições 2026 em Xinguara")
        antiga = materia("Voltou", "https://v.com/a")
        antiga.update({"verificada": True, "descartada": True,
                       "motivo": "O texto da matéria não cita a Unifesspa."})
        eleicao = materia("Resultado das eleições 2026 em Xinguara", "https://v.com/c")
        eleicao.update({"verificada": True, "mencoes": 2})
        c.JSON_PATH.write_text(json.dumps([antiga, eleicao]), encoding="utf-8")
        self.assertEqual(c.principal(["--reverificar"], self.baixar), 0)
        salvos = {r["titulo"]: r for r in json.loads(c.JSON_PATH.read_text(encoding="utf-8"))}
        self.assertNotIn("descartada", salvos["Voltou"], "descarte antigo é revisto quando a leitura melhora")
        self.assertTrue(salvos["Resultado das eleições 2026 em Xinguara"]["descartada"],
                        "lista de locais de votação sai, mesmo citando a universidade mais de uma vez")

    def test_coleta_diaria_de_ponta_a_ponta(self):
        termos = c.TERMOS
        c.TERMOS = ["Unifesspa"]
        try:
            self.paginas["news.google.com/rss/search"] = f"""<rss><channel>
                <item><title>Unifesspa lança curso - Correio de Carajás</title>
                  <link>https://correiodecarajas.com.br/novo</link>
                  <pubDate>{c.hoje_local().strftime('%a, %d %b %Y')} 12:00:00 GMT</pubDate>
                  <source url="https://correiodecarajas.com.br">Correio de Carajás</source></item>
                <item><title>Vestibular Unifesp 2027 - Blog do Vestibular</title>
                  <link>https://blog.com/unifesp</link>
                  <pubDate>{c.hoje_local().strftime('%a, %d %b %Y')} 12:00:00 GMT</pubDate>
                  <source url="https://blog.com">Blog do Vestibular</source></item>
                </channel></rss>"""
            self.paginas["correiodecarajas.com.br/novo"] = pagina("A Unifesspa lançou o curso.", titulo="Unifesspa lança curso")
            self.paginas["blog.com/unifesp"] = pagina("A Unifesp, de São Paulo, abriu inscrições.", titulo="Vestibular Unifesp 2027")
            self.assertEqual(c.principal(["--dias", "1", "--fontes", "google"], self.baixar), 0)
        finally:
            c.TERMOS = termos
        salvos = {r["titulo"]: r for r in json.loads(c.JSON_PATH.read_text(encoding="utf-8"))}
        self.assertNotIn("descartada", salvos["Unifesspa lança curso"])
        self.assertTrue(salvos["Vestibular Unifesp 2027"]["descartada"])
        numeros = json.loads(c.RESUMO_PATH.read_text(encoding="utf-8"))
        self.assertEqual(numeros["novas"], 2)
        self.assertTrue(numeros["quando"].endswith("+00:00"))
        self.assertEqual(numeros["fim"], c.hoje_local().isoformat())
        self.assertIn("tipo_execucao", numeros)
        self.assertEqual(numeros["descartadas"], 1)
        auditoria = json.loads(c.RESULTADOS_PATH.read_text(encoding="utf-8"))
        self.assertEqual(len(auditoria["itens"]), 2)
        self.assertEqual(numeros["saude_fontes"]["Google"]["novas_validas"], 1)
        self.assertEqual(numeros["saude_fontes"]["Google"]["falsos_positivos"], 1)

    def test_coleta_ignora_links_de_rede_social(self):
        termos = c.TERMOS
        c.TERMOS = ["Unifesspa"]
        try:
            self.paginas["news.google.com/rss/search"] = f"""<rss><channel>
                <item><title>Unifesspa lança curso - Correio de Carajás</title>
                  <link>https://correiodecarajas.com.br/novo</link>
                  <pubDate>{c.hoje_local().strftime('%a, %d %b %Y')} 12:00:00 GMT</pubDate>
                  <source url="https://correiodecarajas.com.br">Correio de Carajás</source></item>
                <item><title>Foto da Unifesspa - Instagram</title>
                  <link>https://www.instagram.com/p/xyz987/</link>
                  <pubDate>{c.hoje_local().strftime('%a, %d %b %Y')} 12:00:00 GMT</pubDate>
                  <source url="https://www.instagram.com">Instagram</source></item>
                </channel></rss>"""
            self.paginas["correiodecarajas.com.br/novo"] = pagina("A Unifesspa lançou o curso.", titulo="Unifesspa lança curso")
            self.assertEqual(c.principal(["--dias", "1", "--fontes", "google"], self.baixar), 0)
        finally:
            c.TERMOS = termos
        salvos = {r["titulo"]: r for r in json.loads(c.JSON_PATH.read_text(encoding="utf-8"))}
        self.assertIn("Unifesspa lança curso", salvos)
        self.assertNotIn("Foto da Unifesspa", salvos, "link de rede social nem chega a ser salvo")
        self.assertFalse(any("instagram.com" in url for url in self.baixados),
                          "nunca tenta ler a página do Instagram")

    def test_falha_quando_quase_tudo_da_erro(self):
        termos = c.TERMOS
        c.TERMOS = ["Unifesspa"]
        try:
            self.assertEqual(c.principal(["--dias", "1", "--fontes", "google"], self.baixar), 1)
        finally:
            c.TERMOS = termos


class TestHigienizacao(unittest.TestCase):
    def test_preserva_registros_e_descarta_apenas_fora_do_escopo(self):
        regs = [
            {"dominio": "studocu.com", "titulo": "Material de estudo"},
            {"dominio": "pciconcursos.com.br", "titulo": "Concursos com vagas para Professor"},
            {"dominio": "pciconcursos.com.br", "titulo": "Unifesspa anuncia novo concurso"},
            {"dominio": "jornal-novo.com.br", "titulo": "Unifesspa lança curso"},
            {"dominio": "periodicos.ufmg.br", "titulo": "Artigo científico"},
            {"dominio": "jornal.com.br", "titulo": "Matéria antiga", "descartada": True, "motivo": "Anterior"},
        ]
        self.assertEqual(c.higienizar_registros(regs), 3)
        self.assertEqual(len(regs), 6)
        self.assertFalse(regs[2].get("descartada", False))
        self.assertFalse(regs[3].get("descartada", False))
        self.assertEqual(regs[5]["motivo"], "Anterior")
        self.assertEqual(c.higienizar_registros(regs), 0)

class TestConsolidacao(unittest.TestCase):
    def test_indice_url_prefere_validada(self):
        a = {"titulo": "Título completo", "veiculo": "Carajás O Jornal", "data": "2026-12-11", "link": "https://carajasojornal.com.br/noticia", "dominio": "carajasojornal.com.br", "verificada": True, "situacao_editorial": "valida"}
        b = dict(a, titulo="Título truncado", verificada=False, situacao_editorial="pendente")
        self.assertIs(c.Indice([a, b]).achar(b), a)
        self.assertIs(c.Indice([b, a]).achar(b), a)

    def test_variantes_oliberal_preservam_id_e_fontes(self):
        a = {"titulo": "Notícia", "veiculo": "O Liberal", "data": "2026-03-31",
             "link": "https://www.oliberal.com/maraba/noticia-1.1104203", "fontes": ["Google"], "verificada": True, "situacao_editorial": "valida"}
        b = dict(a, link="https://www.oliberal.com/maraba/not-cia-1.1104203", fontes=["Auditoria histórica"])
        distinto = dict(a, link="https://www.oliberal.com/maraba/noticia-1.1104204")
        pendente = dict(b, situacao_editorial="pendente")
        out = c.consolidar_urls_iguais([a, b, distinto, pendente])
        self.assertEqual(len(out), 3)
        self.assertEqual(out[0]["fontes"], ["Google", "Auditoria histórica"])
        self.assertEqual(out[0]["titulo"], a["titulo"])
        self.assertEqual(out[-1]["situacao_editorial"], "pendente")

    def test_consolida_identicos_sem_perder_fontes(self):
        a = {"titulo": "Notícia", "veiculo": "Jornal", "data": "2026-10-01", "link": "https://jornal.com/a", "fontes": ["Google"], "termos": ["Unifesspa"]}
        b = dict(a, fontes=["Bing"], termos=["Universidade"])
        diferente = dict(a, titulo="Outro título")
        descartada = dict(a, descartada=True)
        out = c.consolidar_urls_iguais([a, b, diferente, descartada])
        self.assertEqual(len(out), 3)
        self.assertEqual(out[0]["fontes"], ["Google", "Bing"])
        self.assertEqual(out[0]["termos"], ["Unifesspa", "Universidade"])
        self.assertEqual(out[1]["titulo"], "Outro título")
        self.assertTrue(out[2]["descartada"])

class TestDataAuditada(unittest.TestCase):
    def test_ignora_time_generico(self):
        self.assertEqual(c.data_do_html('<time datetime="2018-07-11">Arquivo</time>'), "")

    def test_prefere_data_publicacao(self):
        self.assertEqual(c.data_do_html('<time datetime="2018-07-11">Arquivo</time><meta property="article:published_time" content="2026-10-27T15:29:00">'), "2026-10-27")

class TestMencaoIncidentalAuditada(unittest.TestCase):
    def test_resultado_eleitoral_por_secao(self):
        r = {"titulo": "Unifesspa, 51ª zona eleitoral: resultado da votação", "link": "https://g1.globo.com/pa/para/eleicoes/2026/noticia/exemplo", "resumo": ""}
        self.assertTrue(c.motivo_mencao_incidental(r))
        r["titulo"] = "Pesquisa da Unifesspa analisa eleições"
        self.assertFalse(c.motivo_mencao_incidental(r))

    def test_descarte_auditado_nao_reabre(self):
        r = {"titulo": "Notícia duplicada", "link": "https://example.org/a", "descartada": True, "descarte_auditado": True, "motivo": "Duplicata confirmada"}
        self.assertEqual(c.aplicar_verificacao(r), r)
        self.assertTrue(r["descartada"])

class TestTriagemEditorial(unittest.TestCase):
    def test_categorias(self):
        self.assertEqual(c.situacao_editorial({"dominio": "jornal.com.br", "verificada": True}), "valida")
        self.assertEqual(c.situacao_editorial({"dominio": "jornal.com.br", "verificada": False}), "pendente")
        self.assertEqual(c.situacao_editorial({"dominio": "ufopa.edu.br", "verificada": True}), "valida")
        self.assertEqual(c.situacao_editorial({"situacao_editorial": "institucional", "verificada": True}), "valida")
        self.assertEqual(c.situacao_editorial({"dominio": "rondonoficial.com.br", "verificada": True}), "valida")
        self.assertEqual(c.situacao_editorial({"situacao_editorial": "institucional", "descartada": True}), "descartada")
        self.assertEqual(c.situacao_editorial({"situacao_editorial": "institucional", "verificada": False}), "pendente")
        self.assertEqual(c.situacao_editorial({"dominio": "gov.br", "verificada": True, "link": "https://gov.br/edital.pdf"}), "pendente")
        self.assertEqual(c.situacao_editorial({"dominio": "gov.br", "verificada": True, "situacao_editorial": "pendente"}), "pendente")
        self.assertEqual(c.situacao_editorial({"dominio": "ufopa.edu.br", "situacao_editorial": "valida", "verificada": True}), "valida")
        self.assertEqual(c.situacao_editorial({"dominio": "agenciapara.com.br", "verificada": True}), "valida")
        self.assertEqual(c.situacao_editorial({"descartada": True}), "descartada")

    def test_classificacao_explicita_preservada(self):
        self.assertEqual(c.situacao_editorial({"situacao_editorial": "valida", "verificada": False}), "valida")

class TestEvidenciaEditorial(Base):
    def test_recomendacao_interna_nao_valida(self):
        url = "https://v.com/futebol"
        self.paginas["v.com/futebol"] = pagina("O time venceu. " + ENCHE + '<div class="related-posts">Unifesspa anuncia curso</div>', titulo="Futebol regional")
        reg = materia("Futebol regional", url)
        reg["resumo"] = "Unifesspa anuncia curso"
        c.aplicar_verificacao(reg, self.baixar)
        self.assertFalse(reg["verificada"])
        self.assertFalse(reg["evidencia_corpo"])

    def test_sem_bloco_editorial_fica_pendente(self):
        self.paginas["v.com/solta"] = "<html><body>Notícia sobre a Unifesspa. " + ENCHE + "</body></html>"
        reg = c.aplicar_verificacao(materia("Notícia sobre a Unifesspa", "https://v.com/solta"), self.baixar)
        self.assertFalse(reg["verificada"])

    def test_cadastro_e_artigo_nao_sao_noticias(self):
        for url in ["https://atlaspublico.com.br/empresa/123", "https://revistaedugeo.com.br/pt/article/view/1", "https://gov.br/cnpq/chamadas/edital.pdf", "https://ufpi.br/images/editais/errata.pdf"]:
            self.assertTrue(c.motivo_nao_jornalistico(materia("Unifesspa", url)))
        self.assertFalse(c.motivo_nao_jornalistico(materia("Unifesspa publica edital", "https://correiodecarajas.com.br/unifesspa-publica-edital")))

class TestElementorEditorial(unittest.TestCase):
    def test_widget_editorial_nao_e_descartado(self):
        for classe in ("entry-content", "elementor-widget-theme-post-content", "td-post-content"):
            with self.subTest(classe=classe):
                pag = '<html><head><title>Unifesspa no título</title></head><body><div class="elementor-widget-wrap"><div class="elementor-widget ' + classe + '"><p>A Unifesspa inaugurou laboratório. ' + ENCHE + '</p></div></div><article class="elementor-post">Outra notícia ' + ENCHE + '</article></body></html>'
                corpo, ok = c.extrair_editorial(pag)
                self.assertTrue(ok)
                self.assertIn("inaugurou laboratório", corpo)
                self.assertNotIn("Outra notícia", corpo)
                self.assertNotIn("no título", corpo)

    def test_recomendacao_elementor_nao_confirma_mencao(self):
        pag = '<body><div class="elementor-widget-theme-post-content"><p>Futebol regional. ' + ENCHE + '</p><div class="elementor-widget-posts"><article class="elementor-post">Unifesspa abre curso.</article></div></div></body>'
        corpo, ok = c.extrair_editorial(pag)
        self.assertTrue(ok)
        self.assertNotIn("Unifesspa", corpo)

class TestAstraEditorial(unittest.TestCase):
    def test_classe_de_layout_no_body_nao_bloqueia_artigo(self):
        pag = '<html><body class="wp-theme-astra ast-right-sidebar"><main><article class="ast-article-single"><div class="entry-content"><p>A Unifesspa inaugurou laboratório. ' + ENCHE + '</p><aside>Outra notícia</aside><div class="sidebar">Recomendação indevida</div></div></article></main></body></html>'
        corpo, ok = c.extrair_editorial(pag)
        self.assertTrue(ok)
        self.assertIn("inaugurou laboratório", corpo)
        self.assertNotIn("Outra notícia", corpo)
        self.assertNotIn("Recomendação indevida", corpo)

class TestMediaCloud(unittest.TestCase):
    def test_secret_ausente_e_fonte_visivel(self):
        from unittest.mock import patch
        with patch.dict(c.os.environ, {}, clear=True):
            self.assertEqual(len(list(c.tarefas(["mediacloud"],c.hoje_local(),c.hoje_local(),7,c.hoje_local()))),1)
            with self.assertRaisesRegex(RuntimeError,"secret ausente"):
                c.consulta_mediacloud(c.hoje_local(),c.hoje_local())

    def test_paginacao_e_metadados(self):
        from unittest.mock import patch, Mock
        import types
        client=Mock()
        client.story_list.side_effect=[([{"title":"Unifesspa","url":"https://exemplo.com/noticia","publish_date":"2026-12-01","media_name":"Exemplo"}],"cursor"),([],None)]
        api=types.ModuleType("mediacloud.api")
        api.SearchApi=Mock(return_value=client)
        package=types.ModuleType("mediacloud")
        package.api=api
        with patch.dict(c.os.environ,{"MEDIACLOUD_API_TOKEN":"fake"}), patch.dict(c.sys.modules,{"mediacloud":package,"mediacloud.api":api}):
            items=c.consulta_mediacloud(date(2026,12,1),date(2026,12,5))
        self.assertEqual(len(items),1)
        self.assertEqual(items[0]["data"],"2026-12-01")
        self.assertEqual(client.story_list.call_args.kwargs["pagination_token"],"cursor")
        self.assertEqual(client.story_list.call_args.kwargs["collection_ids"],[38379286,38379250,34412257])

    def test_erro_nao_expoe_token(self):
        from unittest.mock import patch, Mock
        import types
        api=types.ModuleType("mediacloud.api")
        api.SearchApi=Mock(side_effect=ValueError("TOKEN_SECRETO"))
        package=types.ModuleType("mediacloud")
        package.api=api
        with patch.dict(c.os.environ,{"MEDIACLOUD_API_TOKEN":"TOKEN_SECRETO"}), patch.dict(c.sys.modules,{"mediacloud":package,"mediacloud.api":api}):
            with self.assertRaisesRegex(RuntimeError,"^Media Cloud: ValueError$"):
                c.consulta_mediacloud(c.hoje_local(),c.hoje_local())


if __name__ == "__main__":
    unittest.main(verbosity=2)
