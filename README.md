# Clipping de imprensa — ASCOM/Unifesspa

## Finalidade
Acompanhar inserções jornalísticas sobre a universidade. O tom (positivo, neutro ou negativo) é atribuído pela equipe de jornalismo, nunca automaticamente.

## Arquitetura atual
O site é estático e publicado pelo GitHub Pages. `dados/clipping.json` é o acervo usado pelo painel; `dados/clipping.csv` é sua exportação tabular. A coleta e a validação rodam em Python no GitHub Actions e atualizam os arquivos do repositório. O navegador mantém alterações locais em armazenamento local; a equipe pode exportar/importar `dados/revisoes.json`, mas não há banco compartilhado, autenticação institucional ou resolução automática de conflitos.

Tokens de provedores ficam exclusivamente nos GitHub Secrets e são lidos pelo workflow de coleta. Não inclua credenciais, dados pessoais ou informações internas nos arquivos públicos. O site não recebe credenciais de APIs.

## Fontes ativas e limites operacionais
A rotina diária consulta Google Notícias, Bing, GDELT, Currents API, Media Cloud, Google Alerts e fontes locais por busca, RSS, sitemaps ou API WordPress. A cobertura efetiva varia por fonte, janela, disponibilidade e limite; ausência de resultados não prova ausência de notícias.

| Fonte | Condição usada pela rotina |
| --- | --- |
| Google Notícias e Bing | Consultas recentes com os dois termos institucionais autorizados. O histórico gratuito do Bing é limitado a 30 dias. |
| GDELT DOC | Sem credencial; janela histórica de aproximadamente 90 dias. Consulta OR única para sigla e nome completo, até seis tentativas e orçamento de dez minutos por tarefa (incluindo subdivisões). Respeita Retry-After dentro desse orçamento; respostas inválidas não são contadas como ausência de notícias. |
| Currents API | Plano gratuito indica até 250 requisições/dia; o coletor limita o uso a 200/dia UTC, até 20 resultados por chamada e consulta a janela recente de sete dias. O limite de histórico informado pelo plano é de 30 dias. |
| Media Cloud | Token guardado em secret; integrado à rotina diária de forma conservadora. Recuperações históricas só devem ser feitas com intervalo e paginação justificados. |
| Google Alerts e fontes locais | Alertas, buscas restritas a domínios, RSS, sitemaps e APIs WordPress são consultados quando disponíveis; cada falha é isolada e registrada. |

GNews não está habilitado no workflow: seu plano gratuito restringe o uso a fins acadêmicos/não comerciais e a elegibilidade institucional não foi confirmada. O código permanece apenas para diagnóstico local, com teto interno de 40 chamadas/dia UTC. World News API não é integrada porque seus termos não autorizam persistência/transformação sem permissão escrita. NewsData.io, NewsAPI.ai/Event Registry e The News API não são fontes diárias por limitações de histórico, créditos não renováveis, restrições de plano ou erro 403 ainda não esclarecido. Não faça novas chamadas de teste sem confirmar elegibilidade e limites.

## Operação
- Selecione o período e a situação editorial no painel.
- Notícias validadas entram nos indicadores; pendentes, institucionais e descartadas ficam separadas.
- Cada notícia pendente exibe seu motivo quando registrado; se não houver motivo específico, a tela informa quais evidências ainda precisam de validação.
- Antes de classificar uma notícia pendente, confirme o vínculo com a universidade e a natureza jornalística da publicação.
- Use classificação individual ou em lote para o tom.
- Exporte revisões ao terminar cada sessão de trabalho. Guarde o JSON em local institucional autorizado.
- Para mudar de computador, importe as revisões. Alterações locais existentes têm prioridade; não há resolução automática de conflitos entre profissionais.
- O armazenamento do navegador não é um banco de dados centralizado. Limpar dados do navegador pode apagar alterações não exportadas.
- Para compartilhar revisões via repositório, a pessoa autorizada deve revisar e atualizar dados/revisoes.json. Não publique informações internas ou pessoais nesse arquivo: o site é público.

## Relatórios
Apenas notícias aptas aos indicadores são contabilizadas. Percentuais de tom usam as matérias classificadas (positivas, neutras e negativas) como denominador. Quando não há classificação, o percentual é indisponível. O CSV do painel exporta notícias validadas do período e filtros escolhidos.

O indicador institucional ASCOM-I01 / IN.PDI.81 é distinto da distribuição de tom: (positivas + neutras) / todas as matérias jornalísticas validadas × 100. O painel apresenta o recorte selecionado; a seção RGI na aba Relatório apura o ano selecionado, independentemente dos filtros da lista. Quando há matéria válida sem tom, base zero ou falha de carregamento da base/revisões, o resultado fica em branco; pendências editoriais ficam fora do universo até validação e mantêm a situação Em apuração. O sistema não declara resultado definitivo automaticamente. O relatório anual oferece PDF específico e CSV com campos da linha ASCOM-I01 do modelo RGI 2026 (G6–O6 e Q6). Meta formal e tema de materialidade permanecem em branco para validação da área responsável. Consolide as revisões locais e compartilhadas antes do fechamento. O relatório não certifica cobertura exaustiva da imprensa.

## Coleta
O coletor usa fontes abertas de notícias. Não inclui posts de redes sociais. Resultados incompletos, indisponibilidade, erros de data e falsos positivos ainda são possíveis. O diagnóstico da última coleta distingue falhas de consultas sem resultados novos. Não confundir o acervo coletado com a totalidade da imprensa.

## Rotina operacional para 2027
- A coleta automática roda diariamente às 09:17 UTC (06:17 em Marabá), com janela de sete dias; também pode ser acionada pelo workflow `Clipping`. O cliente Media Cloud é instalado pelo workflow na versão fixada 5.2.0.
- `MEDIACLOUD_API_TOKEN` e `NEWS_API_TOKEN` (Currents) são lidos apenas pelo workflow. Nunca os grave no acervo ou nos relatórios; `WORLDNEWS_API_TOKEN` e `GNEWS_API_TOKEN` não são usados pela rotina.
- Os tetos de consumo são persistidos em `dados/consumo_apis.json`. O contador é atualizado antes da chamada; estado inválido bloqueia APIs autenticadas para proteger as cotas.
- `dados/ultima_coleta.json` registra consultas, saúde, falhas, limites e totais por fonte; `dados/ultima_coleta_resultados.json` guarda metadados dos resultados, nunca o texto integral da matéria nem credenciais. Consulte esses arquivos e Actions após cada execução: zero notícias novas não significa necessariamente erro.
- Se a coleta terminar mas a etapa de gravação falhar (por exemplo, conflito `non-fast-forward`), confira logs e artefato de recuperação e reconcilie com `main` antes de iniciar outra coleta. O workflow atual busca e rebasa sobre a branch remota antes do push.
- O diagnóstico comprovado das coletas, a reconciliação histórica Media Cloud e as limitações de cada fonte estão em `auditoria/acompanhamento-2027.md` e `auditoria/reconciliacao-mediacloud-2026.json`. Não repita buscas históricas concluídas sem justificativa técnica; não contorne bloqueios ou limites.
- Portal Amazônia usou API WordPress no diagnóstico de 06/12/2026; o RSS estava indisponível. AN10 ficou restrito a buscas Google/Bing porque os canais diretos falharam. Reavalie os canais periodicamente.
- Antes de mudanças históricas, preserve JSON, CSV e revisões, trabalhe em branch separada e compare título, veículo e link. A publicação via GitHub Pages ocorre após integração à `main`.

### Revisão das fontes — 12/12/2026

- O teste BigQuery/GDELT GKG de 30 dias (12/11–11/12) encontrou duas URLs da Unifesspa, ambas já presentes no acervo. Não foi integrado à rotina; DOC e GKG têm mecanismos de pesquisa distintos.
- Portal Pebão, Carajás O Jornal e Sudeste Paraense apresentaram falhas nos canais diretos. Mantemos esses canais e acrescentamos buscas Google/Bing restritas ao domínio, sem forçar mudança de identificadores históricos. O workflow **Diagnóstico dos canais regionais** verifica HTTPS, WordPress, RSS e sitemaps, com e sem www, sem alterar os dados.
- O painel **Saúde e eficiência das fontes** mostra o diagnóstico da última coleta e a contribuição no período selecionado, considerando registros validados e fontes de procedência registradas. Exclusividade significa uma única fonte registrada, não prova de cobertura exclusiva; registros sem fonte e possíveis duplicidades devem ser considerados.
- Currents permanece em avaliação: zero registros atribuídos no acervo em 12/12/2026. Não remover até verificar a resposta e a cobertura com amostra conhecida.
- A conciliação de URLs duplicadas fica separada da atualização do coletor; preservar identificadores e classificações existentes e importadas antes de consolidar.

## Manutenção
- Python: python -m unittest -v teste_coletar
- Interface: npm install --no-save --no-package-lock playwright; npx playwright install chromium; node auditoria/teste-interface.cjs
- A suíte Python tem 89 testes; a suíte Playwright valida navegação, filtros, revisão, exportações, persistência e responsividade. Execute ambas após mudanças no coletor, acervo ou interface.
- Verifique o workflow Testes do clipping antes de integrar alterações.
- Após a coleta diária, confira Actions, `dados/ultima_coleta.json`, `dados/ultima_coleta_resultados.json` e `dados/consumo_apis.json`. Diferencie zero resultados de falha, limite ou gravação não publicada; não dispare coletas repetidas para confirmar uma execução.
- Para uma revisão extraordinária, o workflow manual `Auditar pendências editoriais` relê apenas itens ainda não verificados e gera evidências sem salvar o texto das matérias. A auditoria de 06/12/2026 cobriu 145 pendências: 100 foram relidas e 45 já estavam verificadas. Na revisão final, 19 casos legíveis sem menção foram descartados com justificativa individual; seis menções confirmadas e outras 120 pendências continuam aguardando decisão editorial. Houve 36 páginas indisponíveis/insuficientes (incluindo 24 HTTP 403 e um 429); nenhum bloqueio foi contornado. O relatório por registro está em `auditoria/auditoria-pendencias-2026-12-06.json`; a decisão dos 25 casos legíveis está em `auditoria/acompanhamento-2027.md`.
- A coleta retrospectiva isolada gera artefatos para avaliação, não publica automaticamente.
- Preserve as chaves de revisão (título e veículo) ao corrigir matérias; migre revisões se houver alteração desses campos.
- Não coloque tokens ou senhas no HTML, JSON ou repositório público.

## Auditoria de 2026
Os arquivos em auditoria/ documentam consolidação de cópias, pendências, fontes institucionais e resultados retrospectivos. Parte dos candidatos ainda requer leitura integral. A cobertura histórica não é certificada como exaustiva.

## Acesso obrigatório e revisões compartilhadas
A página exige conta individual autorizada no Supabase para consultar o painel, classificar matérias e gerar relatórios. O login do aplicativo não protege os arquivos estáticos do GitHub Pages, que permanecem públicos. As novas revisões e seu histórico são protegidos pelo banco e pelas políticas RLS.
- A classificação individual e em lote, a pertinência editorial e os relatórios usam revisões compartilhadas. A consulta é atualizada a cada 15 segundos fora do lote; conflitos exigem revisar a versão atual. Não há gravação local alternativa.
- A entrada apresenta somente o formulário de login. Os dados legados no armazenamento local não são alterados nem apagados; preserve os arquivos de backup já exportados para a migração administrativa. Não publique esses arquivos no GitHub. A migração deve comparar IDs e conflitos antes de gravar e identificar a procedência histórica.
- Cadastros manuais novos são gravados no banco compartilhado com ID único, validação de campos e histórico. Importação de arquivos e alteração geral de veículos continuam desativadas até implementação específica. Notícias manuais já publicadas no repositório continuam disponíveis para revisão. O registro fictício do piloto é excluído do acervo e dos relatórios.
- Testes de interface e sincronização utilizam API simulada. O piloto foi validado em duas sessões reais. A implantação não importa automaticamente as classificações históricas nem cria contas para usuários.
- Use apenas chave publicável no navegador; nunca inclua senha, chave privada ou credenciais de serviço no repositório.

## Evolução futura
Recomenda-se avaliar com a CTIC uma aplicação cliente-servidor com autenticação institucional real via OIDC/SSO, API autorizada no backend, PostgreSQL gerenciado institucionalmente, papéis por equipe e trilha de auditoria transacional para classificações. Segredos de provedores devem permanecer no gerenciador de segredos do ambiente de execução, nunca no navegador. A migração precisa incluir exportação/importação, controle de conflitos e cópia de segurança; esta recomendação não altera a arquitetura estática atual.
