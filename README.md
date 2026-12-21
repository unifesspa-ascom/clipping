# Clipping de imprensa — ASCOM/Unifesspa

[Acessar o painel](https://unifesspa-ascom.github.io/clipping/) · [Execuções da coleta](https://github.com/unifesspa-ascom/clipping/actions/workflows/clipping.yml)

Ferramenta institucional para acompanhar publicações da imprensa e de instituições externas sobre a Universidade Federal do Sul e Sudeste do Pará. A coleta é automatizada; a validação editorial e a classificação do tom (positivo, neutro ou negativo) são atribuições da equipe de jornalismo. Não são captadas postagens de redes sociais.

## 1. Arquitetura e responsabilidades

| Componente | Responsabilidade |
| --- | --- |
| GitHub Actions + Python | Coleta diária, verificação do vínculo institucional, normalização, deduplicação de novos resultados e publicação do acervo. |
| GitHub Pages + `index.html` | Painel, filtros, notícias, classificação individual/em lote e relatórios. |
| `clipping-sync.js` + Supabase | Login por e-mail/senha, leitura e gravação compartilhada, controle de versão e histórico. |
| `dados/clipping.json` | Acervo automatizado, com metadados e evidências de triagem. |
| `dados/clipping.csv` | Exportação estática do coletor, sem as novas revisões compartilhadas. Para dados editoriais atualizados, use os relatórios do painel autenticado. |
| `dados/revisoes.json` | Revisões e cadastros manuais legados, preservados como camada histórica; não é destino de novas classificações. |

O painel combina o acervo do GitHub, revisões legadas e revisões compartilhadas no Supabase. Notícias cadastradas manualmente após a integração também ficam no banco compartilhado. A coleta não depende de uma sessão de usuário.

**Limite de privacidade:** a página exige login, mas os arquivos estáticos publicados no GitHub Pages e no repositório público continuam acessíveis diretamente. As novas revisões e seu histórico são protegidos por autenticação e Row Level Security (RLS) no Supabase. Não publique dados internos, senhas, chaves privadas ou backups editoriais no GitHub. O navegador usa apenas a chave publicável do Supabase. Tokens das fontes ficam nos GitHub Secrets.

## 2. Uso pela equipe

1. Acesse o painel e entre com uma conta autorizada.
2. Nas abas Validar notícias, Classificar notícias e Acervo de notícias, selecione o ano e a periodicidade; a Visão geral, o Relatório de imprensa e o Indicador RGI apresentam o exercício anual do ano selecionado, sem os seletores no topo. No Acervo de notícias, use os filtros rápidos para separar validadas, pendentes e descartadas. A categoria de publicações institucionais externas foi unificada ao acervo: registros legados verificados e não descartados são elegíveis como validados, respeitando revisões explícitas; registros sem verificação permanecem pendentes.
3. Antes de validar, confirme a pertinência à universidade, a data e a pertinência editorial da publicação externa. A tela informa motivos de pendência quando registrados.
4. Use **Avaliar em lotes** nas filas editoriais para revisar até dez publicações por página, respeitando o período e os filtros. Escolha o tom de matérias validadas; nas pendentes, valide, valide e classifique de uma vez ou descarte se estiver fora do escopo. Deixe sem decisão o que ainda exige leitura. Clique em Salvar decisões e confirme; somente as escolhas explícitas são gravadas. No cartão em foco, use 1/2/3 para positiva/neutra/negativa (também validam uma pendência), 4 para validar sem tom, 5 para descartar uma pendência, 0 para limpar a decisão, setas para navegar, O para abrir a notícia em nova aba e Ctrl+Enter para salvar com confirmação. Os títulos com link também abrem em nova aba. Tab mantém a navegação normal. A opção Classificar uma a uma mantém a fila anterior com atalhos de teclado. O tom não é inferido automaticamente. Em caso de conflito ou falha no salvamento do lote, as gravações já confirmadas permanecem, as demais não são confirmadas e a fila deve ser reaberta após verificar o estado atual.
5. Na aba Relatório de imprensa, consulte a cobertura anual; na aba Indicador RGI do menu principal, consulte a apuração institucional. Salve cada documento separadamente em PDF. O CSV das matérias validadas, com títulos, veículos, datas, tom e links, é opcional para auditoria e análise. Não é necessário exportar revisões para preservar o trabalho editorial. Os campos do RGI continuam disponíveis em CSV próprio.

As alterações são gravadas no banco compartilhado e consultadas a cada 15 segundos fora do lote. Não há botão de sincronização manual nem exportação de revisões na interface; a cópia de segurança privada é uma operação administrativa separada. Avisos de sincronização aparecem apenas em falhas. A exportação de notícias e relatórios continua disponível. Em caso de conflito, reveja a versão atual antes de editar novamente. A edição fica bloqueada quando não há sincronização confirmada. Não existe modo alternativo de gravação local.

Perfis: administrador, editor e visualizador. A administração de usuários e permissões é realizada de forma autorizada no Supabase. A classificação histórica exportada antes da migração deve ser preservada e importada administrativamente após conciliação de IDs e conflitos; não deve ser publicada no GitHub. O login não migra dados legados automaticamente. A importação por arquivo na interface e a alteração global de veículos permanecem desativadas. O piloto permanece disponível para testes isolados e seu registro fictício não entra no acervo.

## 3. Fontes e limites operacionais

Os termos de pesquisa institucional são somente **Unifesspa** e **Universidade Federal do Sul e Sudeste do Pará**.

| Fonte | Condição da rotina |
| --- | --- |
| Google Notícias | Pesquisa em janelas de datas, com subdivisão quando há indício de truncamento. |
| Bing Notícias | Busca recente; janela disponível de até aproximadamente 30 dias. |
| Google Alertas | RSS dos alertas configurados para os dois termos. |
| Media Cloud | Pesquisa textual via cliente Python 5.2.0, token em secret; preservar cotas e não repetir retrospectivas concluídas sem justificativa. |
| Tavily | Complemento de busca textual, com limites descritos abaixo. |
| Portais regionais | WordPress, RSS, sitemaps e buscas restritas ao domínio pelo Google/Bing. |

Portal Amazônia usa API WordPress sem RSS; AN10 usa buscas direcionadas. Portal Pebão, Carajás O Jornal e Sudeste Paraense mantêm os canais diretos e contam também com Google e Bing direcionados após falhas observadas em 12/12/2026. O diagnóstico isolado de canais regionais testa HTTPS, WordPress, RSS e sitemaps com e sem www.

**Ampliação regional (12/12/2026):** [diagnóstico isolado de dez portais](https://github.com/unifesspa-ascom/clipping/actions/runs/49023405144): oito tiveram API WordPress e RSS válidos, 13 URLs de 2026 não coincidiram com os endereços do acervo na amostra de até cinco resultados por portal. Isso não equivale a 13 notícias inéditas ou validadas. Primeira ampliação: Pará Online, Portal Pará 24 Horas, Rádio Carajás FM e Pará Mais, com evidência de títulos diretamente relacionados à universidade e URLs candidatas. Preservar os nomes históricos por domínio para não modificar IDs de matérias; a deduplicação e triagem habituais permanecem. Segunda ampliação: A Província do Pará, Rede Notícias da Amazônia e Painel de Empregos Pará, após confirmação de vínculo no corpo de matérias de 2026. Mantidos os nomes históricos dos três veículos (inclusive o nome textual de A Província do Pará). Revista Amazônia permanece em avaliação, pois a amostra de 2026 não trouxe endereços inéditos e há nomes históricos divergentes; Fala Sério Carajás e Carajás de Fato não apresentaram API/RSS nos caminhos testados. Ver [revisão das 13 candidatas](auditoria/revisao-portais-regionais-2026-12-12.md). Não executar retrospectiva nem importar candidatas automaticamente a partir do diagnóstico. Nenhuma alteração de acervo ou Supabase nesta ampliação.

**Tavily:** fonte complementar da rotina; duas consultas avançadas por janela de oito dias, máximo de quatro chamadas/dia UTC (oito créditos). Usa secret `TAVILY_API_KEY`, sem respostas de IA, imagens ou texto integral. O teto local não inclui uso da conta em outros aplicativos nem o diagnóstico isolado de duas chamadas; mantenha cobrança de excedentes desabilitada. [Teste real](https://github.com/unifesspa-ascom/clipping/actions/runs/49022156225): 99 testes aprovados, duas consultas bem-sucedidas, uma publicação candidata inédita (Diário Contábil), e um registro bibliográfico fora de escopo. Nenhuma notícia importada pelo diagnóstico.

**Fontes fora da rotina:** GDELT DOC retirado da coleta padrão em 13/12/2026, após recorrência de HTTP 429 e zero resultados na última coleta. Continua disponível apenas por seleção explícita `--fontes gdelt`; preservar código, limites, proveniência e registros históricos. Não repetir testes de acesso sem justificativa. Currents foi desativado por baixa contribuição observada (teste de sete consultas em 12/12/2026: controles gerais responderam, quatro variantes institucionais e UFPA retornaram zero). Permanece disponível explicitamente com `--fontes currents`, com o teto interno de 200 chamadas/dia UTC; não é chamado pela coleta padrão.  BigQuery/GDELT GKG encontrou duas URLs em 30 dias (12/11–11/12/2026), ambas já no acervo; não adiciona notícias inéditas nesse teste. Não substituir a pesquisa textual DOC por GKG. GNews está fora da rotina por elegibilidade não confirmada; o código diagnóstico tem teto interno de 40 chamadas/dia. World News API, NewsData.io, NewsAPI.ai/Event Registry e The News API ficaram fora da rotina por restrições de termos, plano, histórico, créditos ou falhas de acesso. Não execute testes adicionais sem verificar autorização e limites.

## 4. Coleta, operação e monitoramento

O workflow **Clipping** está programado diariamente para 23:43 UTC (20:43 em Marabá), com o parâmetro `--dias 7`. Também pode ser executado manualmente com datas e fontes selecionadas. O intervalo de datas do coletor é inclusivo. Não repita coletas indiscriminadamente.

```bash
python -m unittest -v teste_coletar
python coletar.py --dias 7
python coletar.py --inicio 2026-12-01 --fim 2026-12-12 --fontes google,sites
```

Os comandos de coleta modificam a base local. Para análises extraordinárias, use uma cópia ou branch separada e revise os resultados antes de publicar. Configure os tokens autorizados em variáveis de ambiente para testes locais e não os grave nos arquivos. O workflow instala o cliente Media Cloud na versão 5.2.0.

| Arquivo | Função |
| --- | --- |
| `dados/cache_textos.json` | Cache de verificações de páginas; evita releituras desnecessárias. |
| `dados/consumo_apis.json` | Contadores diários persistidos para controlar cotas; estado inválido bloqueia chamadas autenticadas. |
| `dados/ultima_coleta.json` | Diagnóstico da última execução, falhas, avisos e totais por fonte. |
| `dados/ultima_coleta_resultados.json` | Metadados dos retornos e decisões de triagem; não contém o texto integral das matérias. |
| `dados/veiculos_sem_nome.json` | Diagnóstico de veículos sem identificação padronizada. |

Tokens usados pela rotina: `MEDIACLOUD_API_TOKEN` e `TAVILY_API_KEY`. `NEWS_API_TOKEN` permanece disponível exclusivamente para execução explícita de Currents. GNews e World News não recebem chamadas na rotina.

Na seção **Saúde e eficiência das fontes**, confira o resultado da última coleta e a contribuição das fontes no período selecionado. Exclusivas significa que há uma única fonte registrada; não prova que outra fonte não teria encontrado a notícia. A soma por fonte pode exceder o total de registros, a proveniência histórica pode estar incompleta e duplicidades não conciliadas podem influenciar as contagens. Falhas e avisos não equivalem a zero notícias.

Se a publicação da coleta falhar, consulte logs e artefato de recuperação antes de repetir. O workflow faz rebase sobre main antes de enviar o commit. Não contorne bloqueios de portais ou limites de APIs.

## 5. Relatórios e RGI

Somente publicações externas validadas (imprensa e instituições) entram nos indicadores. O relatório RGI também exibe o progresso da triagem (validadas e descartadas sobre todos os registros do exercício) e o progresso da classificação de sentimento (classificadas sobre as validadas). Pendentes de validação e descartadas ficam separadas. A origem institucional, isoladamente, não determina a situação editorial. A distribuição de tom usa as matérias classificadas como denominador.

**Repercussão:** agrupamento estimado de publicações validadas sobre a mesma pauta, sem alterar o acervo. Ordenação por número de veículos/domínios distintos e, em caso de empate, URLs únicas; não mede audiência, visualizações, engajamento ou pessoas alcançadas. Intermediários de busca não contam como veículo quando há identificação editorial. Separa pautas com Unifesspa identificada no título ou consolidação editorial explícita das demais pautas com vínculo institucional. A regra restrita à divulgação do edital de Medicina de 04–12/12/2026 foi conferida no acervo bruto validado (14 URLs, 13 domínios), evitando fragmentação por títulos distintos; não agrupa o PSR geral nem atribui tom. Os totais autenticados podem variar com as revisões. As demais pautas usam similaridade de títulos/resumos e janela máxima de sete dias; não há garantia de agrupamento perfeito. Os links permitem conferir cada inserção.

**Apresentação:** seções numeradas, margens A4 laterais efetivas de 18 mm (8 mm da folha + 10 mm internos), margem superior de 18 mm e inferior de 19 mm por página, com 4 mm internos adicionais no início e fim do documento. Na janela de impressão, usar A4 e margens Padrão: com margens Nenhuma, o padding lateral protege o conteúdo, mas a margem vertical entre páginas e os rodapés não são garantidos. Mantém identificação institucional, paginação no Chromium compatível, tabelas e hierarquia visual em Montserrat. O PDF geral inclui a tabela da evolução mesmo quando recolhida na tela; o RGI é exportado separadamente.

O indicador **ASCOM-I01 / IN.PDI.81** usa outra fórmula:

`(positivas + neutras) / todas as publicações externas validadas × 100`

A aba Indicador RGI apura o exercício selecionado independentemente dos filtros da lista e oferece PDF e CSV com os campos G6–O6 e Q6 do modelo RGI 2026. O resultado fica em branco se houver matérias válidas sem tom, base igual a zero ou dados/revisões indisponíveis. A seção apresenta a fórmula em fração, com valores apurados e situação; os cartões de progresso abrem a avaliação em lotes ou a revisão individual. Os botões Copiar transferem o valor exato da célula oficial, sem rótulos; campos vazios e dados indisponíveis não podem ser copiados. A nota metodológica completa fica na seção 07 do Relatório de imprensa; o RGI oferece atalho para ela e mantém o texto exigido no campo O6 e a referência no PDF. Os botões interativos não são impressos. Pendências mantêm a situação **Em apuração**; a situação **Preliminar** não equivale a fechamento oficial. O escopo ampliado do indicador, a meta e o tema de materialidade devem ser validados pela área responsável antes do fechamento oficial. A cobertura de publicações externas não é comprovadamente exaustiva.

### Encerramento anual do RGI

O RGI de 2026 foi encerrado em **21/12/2026**. O Supabase mantém a tabela `clipping_rgi_fechamentos`, com uma versão imutável da apuração (totais, campos da planilha, identificadores das matérias e metadados da origem). O PDF, CSV e botões de cópia utilizam essa versão, e não as contagens atuais. Os campos da extração original são preservados literalmente, inclusive a situação originalmente sugerida; o aviso da aba identifica o encerramento administrativo. Somente membros ativos leem os registros; somente administradores podem inserir nova versão, sem permissão de alterar ou excluir versões anteriores. Se a leitura dos fechamentos falhar, a aba RGI bloqueia exportações e não substitui os dados oficiais por cálculos vivos.

A coleta, validação, classificação, Visão geral e Relatório de imprensa continuam normalmente. Notícias publicadas em 2026 permanecem no exercício de 2026, mesmo que coletadas posteriormente; não alteram o RGI entregue. Em 01/01/2027 (horário de Marabá), o painel seleciona o novo exercício automaticamente. Um exercício aberto utiliza a apuração corrente; o administrador pode encerrá-lo quando não houver pendências e registrar eventual retificação formal com motivo e nova versão. A versão anterior permanece consultável no seletor. Nunca retifique apenas porque houve nova coleta. Os rótulos de células seguem o modelo 2026 e devem ser conferidos com o modelo vigente nos próximos anos.

## 6. Manutenção e testes

```bash
python -m unittest -v teste_coletar
npm install --no-save --no-package-lock playwright@1.56.1
npx playwright install chromium
node auditoria/teste-interface.cjs
node auditoria/teste-piloto.cjs
node auditoria/teste-compartilhado.cjs
```

Os testes Python usam páginas simuladas. Os testes de interface e sincronização usam API simulada; o piloto já foi validado em duas sessões reais. O GitHub Actions executa as suítes de teste nos PRs pertinentes. Não fixe a quantidade de testes no README: ela aumenta com as mudanças.

Workflows operacionais: Clipping, Testes do clipping, Testes do piloto de sincronização, Diagnóstico dos canais regionais. Os demais workflows de auditoria e diagnóstico mantidos servem a análises extraordinárias, não à coleta diária: auditoria de pendências, resumos, APIs, portais, HTML, cobertura, revalidação editorial e retrospectiva isolada de 2026. Revise datas, credenciais e finalidade antes de rodar um workflow manual. Os relatórios históricos permanecem em `auditoria/`.

Antes de alterar títulos, nomes de veículos ou consolidar URLs, concilie IDs (derivados de título e veículo), revisões legadas e compartilhadas. Preserve os arquivos já exportados pela equipe. Não execute renomeação ou consolidação em massa sem avaliar a migração de revisões no Supabase.

## 7. Auditoria e histórico

**Trafilatura (apoio à triagem):** workflow manual **Auditoria complementar Trafilatura**. Escolha intervalo, offset e limite (1–20 URLs), consulte o artefato `evidencias-trafilatura` em CSV/JSON. Compara os mesmos bytes HTML com o extrator original, respeita robots.txt e interrompe novos acessos ao domínio diante de 401/403/429/503. Não modifica a base, cache ou Supabase, não guarda texto integral nem decide classificação. A seleção considera as pendências da base estática; confira a situação atual no painel antes de revisar. O offset é estável apenas para uma mesma versão do acervo e recorte. Não há instalação de Trafilatura na coleta diária.

- [Acompanhamento operacional e decisões de 2026/2027](auditoria/acompanhamento-2027.md)
- [Reconciliação histórica Media Cloud](auditoria/reconciliacao-mediacloud-2026.json)
- [Auditoria de pendências de 06/12/2026](auditoria/auditoria-pendencias-2026-12-06.json)
- [Revisão de resumos](auditoria/revisao-resumos-2026.json)
- [Experimentos de extração e cobertura de 12/12/2026](auditoria/experimentos-fontes-2026-12-12.md)
- [Continuação: Currents, Zé Dudu e URLs candidatas](auditoria/experimentos-fontes-continuidade-2026-12-12.md)

Os JSONs de auditoria são evidências históricas, não números atuais do acervo. Em 12/12/2026, o teste BigQuery não trouxe URLs inéditas; a análise do acervo identificou dez grupos de URLs HTTP(S) idênticas, com seis registros validados excedentes. A conciliação fica separada para preservar classificações. Currents está fora da rotina; a cobertura marginal do Media Cloud segue em avaliação.

### Limpeza de dezembro de 2026

Foram retirados da versão corrente os workflows de etapas únicas concluídas, vinculados a branches antigas, artefatos específicos e períodos históricos já reconciliados, e seus scripts exclusivos. Os relatórios produzidos foram preservados. Todo o código removido continua recuperável no [commit anterior à limpeza](/unifesspa-ascom/clipping/tree/4d3786eb312e2a15ced0f5e65043ac0acde51e8a).

Workflows retirados:
- `.github/workflows/consolidar-mediacloud.yml`
- `.github/workflows/incorporacao-mediacloud.yml`
- `.github/workflows/incorporar-resumos.yml`
- `.github/workflows/recuperacao-mediacloud.yml`
- `.github/workflows/validacao-mediacloud.yml`
- `.github/workflows/teste-real-mediacloud.yml`
- `.github/workflows/validar-ampliacao-newsapi.yml`
- `.github/workflows/validar-retrospectiva-apis.yml`

Scripts retirados:
- `auditoria/preparar_incorporacao_mediacloud.py`
- `auditoria/recuperar_mediacloud.py`
- `auditoria/validar_mediacloud.py`
- `auditoria/validar_ampliacao_newsapi.py`
- `auditoria/validar_retrospectiva_apis.py`

## 8. Evolução

Prioridades de manutenção: acompanhar a coleta diária e a classificação editorial, preservar revisões e conciliar duplicidades somente quando necessário. Não ampliar fontes nem repetir retrospectivas sem evidência de lacuna. O extrator experimental Carajás em Foco (PR #51) fica fora da rotina enquanto a validação real estiver bloqueada. Avaliar com a CTIC autenticação institucional via OIDC/SSO, governança de acesso e, se for necessário restringir o acervo estático, hospedagem/API com autorização efetiva. O Supabase já centraliza revisões, contas e histórico; não é necessário migrar novamente essa função.

**Backup editorial:** As revisões confirmadas ficam no Supabase. O backup editorial automatizado utiliza repositório privado separado, diariamente às 18h de Marabá (21h UTC), com acesso ao banco somente para leitura, exportação consistente de revisões, histórico e membros, compressão gzip, criptografia age e manifesto SHA-256. A auditoria diária é independente da coleta. A restauração deve ser testada em ambiente isolado, com a chave privada sob custódia autorizada; nunca publicar backups ou credenciais no repositório público. A existência do workflow não comprova execução ou restauração bem-sucedida.


**Ampliação regional (12/12/2026):** CKS Online e Ver-o-Fato: WordPress e RSS; Estado do Pará Online: RSS complementar à busca direcionada; Belém.com.br: somente Google/Bing direcionados, acesso direto não confirmado. [Diagnóstico](auditoria/diagnostico-quatro-portais-2026-12-12.md).

**Sitemaps confirmados (12/12/2026):** CKS Online (13/13 entradas com metadados news) e Estado do Pará Online (83/83). Complementam as fontes existentes; não substituem a triagem de corpo. Limite de 100 novas leituras por consulta apenas para Estado do Pará Online; aviso quando o total de entradas ultrapassa o limite. Páginas em cache e títulos pertinentes continuam a ser considerados. Diagnóstico: https://github.com/unifesspa-ascom/clipping/actions/runs/49034768933. Ver auditoria/retrospectiva-cks-verofato-2026-12-12.md.


**Fala Sério Carajás (13/12/2026):** buscas direcionadas Google/Bing; três publicações históricas verificadas em páginas originais, com URLs e datas distintas. API/RSS/sitemap não confirmados nesta etapa. Nome padronizado para novas coletas conforme notícia de Medicina já existente; nomes históricos não migrados. Revista Amazônia e Carajás de Fato permanecem em avaliação. Ver auditoria/fala-serio-2026-12-13.md.


**Precisão de coleta (13/12/2026):** WordPress recebe `after`/`before` inclusivos, ordem decrescente, filtro local adicional e avisos de respostas fora da janela, página repetida ou limite de paginação. O RSS de busca continua como fallback. Em feed geral/sitemap, uma candidata nova cuja única menção vem de uma página sem bloco editorial identificado e cujo título/resumo não menciona a universidade fica no diagnóstico `candidata_sem_evidencia`, sem entrada automática no acervo. Não se trata de descarte definitivo; os metadados ficam em ultima_coleta_resultados.json. Notícias com pista explícita permanecem elegíveis à revisão. Registros existentes e classificações não são alterados por esta mudança.


**Triagem de documentos e catálogos (13/12/2026):** regras restritas a caminhos específicos de ACAD (catálogos de graduação), ValorFinal (cadastros e fichas de editais), Cadernos de InterPesquisas (artigos acadêmicos) e Atlas Público (reproduções do DOU). Não bloqueiam notícias dos mesmos domínios. Os dez registros foram marcados como descartados no PR #52, preservando registros e IDs. Não altera Supabase. Ver auditoria/triagem-documentos-2026-12-13.md.


**Interface (13/12/2026):** navegação principal lateral em telas amplas e quatro botões identificados em telas menores; Visão geral, Matérias, Relatório de imprensa e Indicador RGI. A Visão geral é um resumo executivo: cards de indicadores, rosca da situação do acervo, série temporal de volume a partir de zero com tabela de dados, saúde e eficiência das fontes e atalho ao ranking completo. Tom, abrangência, ranking e repercussão ficam exclusivamente no Relatório de imprensa. A consulta de todos os veículos, com acesso às respectivas matérias, fica no ranking do relatório. O relatório geral usa rosca de distribuição de tom e barras agrupadas mensais (positivas, neutras e negativas), com tabela que inclui matérias sem tom e total. A Visão geral mantém a série temporal do volume total. Ambas usam escala iniciada em zero e preservam as fórmulas dos indicadores. O relatório de imprensa tem sete seções numeradas, com notícias de maior repercussão, matérias negativas e metodologia; a seleção automática de destaques individuais foi removida. Os PDFs do relatório geral e do RGI são independentes. A tipografia de todo o painel e dos relatórios é Montserrat, com fontes de sistema como fallback. As quatro abas usam o mesmo cabeçalho de página (título e subtítulo diretamente sobre o fundo, sem cartão); os relatórios mantêm a identificação institucional na impressão.


**Sessão persistente:** a opção Manter-me conectado permite restaurar a sessão local do Supabase sem armazenar a senha, usando tokens de sessão e renovação no armazenamento do navegador, com bloqueio de renovação entre abas compatíveis. A autorização de membro ativo é novamente verificada na restauração e nas consultas. Sair remove a sessão local e solicita revogação da sessão correspondente. Não use a opção em computadores compartilhados. O armazenamento local é acessível a scripts da mesma origem (inclusive outros projetos GitHub Pages dessa origem); a proteção forte requer origem isolada e arquitetura de sessão apropriada. Não altera o prazo dos tokens nem políticas do Supabase.

### Qualidade do acervo — auditoria de 13/12/2026

A exibição usa aliases explícitos por domínio e nome original, sem alterar os IDs das revisões. G1, GOV.BR e MSN não foram fundidos automaticamente, pois podem agregar origens distintas. URLs alternativas de O Liberal são consolidadas somente quando coincidem o código editorial do CMS, título, veículo, data, situação e verificação; as fontes e termos são preservados. A consolidação também é aplicada na leitura do painel, antes de sobrepor as revisões, para não depender de nova coleta. Não se realizou coleta nem consulta aos links externos nesta etapa.

### Abrangência das fontes — primeira etapa (13/12/2026)

A abrangência representa o foco editorial ou o âmbito de atuação da instituição: local (município), regional (conjunto de municípios ou região interestadual), estadual (um estado), nacional (Brasil). Não é medida de audiência, nem localização do fato. A classificação explícita da matéria e a tabela de revisões prevalecem sobre o catálogo padrão. Fontes sem evidência suficiente continuam sem classificação. O Portal Debate e Portal Debate Carajás passam a ter a mesma abrangência regional.

Evidências para as fontes prioritárias: [Debate Carajás](https://debatecarajas.com.br/portal-debate-e-o-4o-site-de-noticias-mais-acessado-do-para-e-lidera-entre-os-veiculos-do-interior/), [Zé Dudu](https://www.zedudu.com.br/), [DOL Carajás](https://dol.com.br/carajas/cidades/maraba/922780/dol-carajas-completa-4-anos-levando-as-noticias-do-sul-do-para-ao-mundo?d=1), [Carajás O Jornal](https://carajasojornal.com.br/), [Portal Canaã](https://portalcanaa.com.br/equipe/), [Gazeta Carajás](https://www.gazetacarajas.com/), [Pará Online](https://paraonline.com.br/), [Portal Amazônia](https://portalamazonia.com/sobre/), [PEBSP](https://www.pebsp.com/sobre-nos/), [Carajás em Foco](https://carajasemfoco.com.br/pagina/1/quem-somos), [Infopebas](https://www.infopebas.com/sobre/), [MPF](https://www.mpf.mp.br/o-mpf/o-mpf), [Andifes](https://www.andifes.org.br/sobre-a-andifes/). G1 Pará é a edição estadual; Folha e Terra são fontes nacionais; prefeituras foram classificadas pelo âmbito municipal. O catálogo é conservador e não modifica os IDs nem os registros originais.

### Abrangência das fontes — segunda etapa (13/12/2026)

Acrescentadas 56 entradas ao catálogo de exibição. Classificações por foco editorial ou área de atuação institucional, não audiência. Evidências consultadas: [CKS Online](https://cksonline.com.br/cks-online-e-homenageado-pela-acip-por-sua-contribuicao-a-comunicacao-regional-e-cobertura-da-provincia-mineral-de-carajas/), [campi da Ufopa](https://www.ufopa.edu.br/ufopa/institucional/campi/), [campi da UFCA](https://www.ufca.edu.br/instituicao/campi/), [Tribuna do Sertão](https://www.tribunadosertao.com.br/quem-somos), [Hiroshi Bogéa](https://hiroshibogea.com.br/category/regiao-sudeste-do-para/), [Fato Regional](https://fatoregional.com.br/sobre/), [O POVO](https://especiais.opovo.com.br/90anos/90anoshistorias.html), [O Tempo](https://www.otempo.com.br/quem-somos), [Hora Brasil](https://www.horabrasil.com.br/sobre-nos/), [Destak Jornal](https://destakjornal.com.br/), [Fala Sério](https://falaseriocarajas.com.br/), [Rede Brasil](https://www.redebrasileiradetv.com.br/assessoria-de-imprensa), [Ver-o-Fato](https://ver-o-fato.com.br/anuncios/), [Portal Canaã Notícias](https://portalcanaanoticias.com.br/). As demais entradas são classificações iniciais por identidade conhecida da fonte ou âmbito formal do órgão, sujeitas à confirmação editorial. Fontes internacionais não foram forçadas à categoria nacional; Pará 24 Horas permanece indefinido por escopo misto. Entre Textos permanece indefinido: o site atualmente se apresenta como plataforma de escrita acadêmica, não como veículo jornalístico. Recomenda-se verificar individualmente a pertinência das publicações dessa fonte, sem descarte automático.

### Saúde da coleta — horário e atualização diária

O cron foi alterado para 20h43 de Marabá (23h43 UTC). O GitHub Actions pode atrasar ou descartar eventos agendados em períodos de carga elevada ([documentação oficial](https://docs.github.com/en/actions/how-tos/troubleshoot-workflows)). A interface converte a última coleta para America/Belem, interpretando horários antigos sem fuso como UTC (runner histórico), e alerta se não houver atualização registrada desde o início do último ciclo noturno cujo prazo de tolerância (22h43) já venceu, ou se houver mais de 30 horas sem atualização. Antes das 22h43, uma coleta da noite anterior (inclusive quando termina após a meia-noite) continua válida para o ciclo anterior. Esse alerta é de atualização publicada, não prova de execução pontual do cron. O coletor passa a gravar UTC com offset explícito, tipo de execução e recorte. A tolerância de duas horas é um parâmetro operacional, não uma garantia de serviço. Não há disparo adicional automático, preservando as cotas das fontes.

### Fila de revisão de pertinência

A fila de revisão de pertinência fica na aba Validar notícias. O botão Revisar pertinência aparece quando há pendências no período e nos filtros atuais; os botões de triagem do Indicador RGI abrem filas do exercício anual. Cada item apresenta título, fonte, data, resumo, link e motivo da pendência. Teclas 1/2/3: validar, descartar ou manter pendente e avançar; seta direita pula, Z desfaz a última decisão registrada na sessão, Esc fecha. A classificação de sentimento continua separada. A gravação utiliza a versão da revisão compartilhada para detectar conflitos; nenhum descarte ou validação ocorre sem ação do usuário. A fila mostra decisões registradas e itens não decididos, inclusive ao terminar.

### Operação editorial — atualização de 17/12/2026

As filas Validar notícias e Classificar notícias separam pertinência e sentimento; o Acervo de notícias permite consulta e edição individual conforme permissões. Administradores e editores podem alterar revisões; visualizadores apenas consultam. A autoria é acessível a membros ativos e o histórico detalhado a administradores. RLS protege as tabelas compartilhadas, mas não os arquivos estáticos públicos. A meta anual e o tema de materialidade do RGI dependem de confirmação institucional; não presumir valores nem declarar cumprimento da meta sem evidência.
