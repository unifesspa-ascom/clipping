# Acompanhamento do clipping 2027

Atualizado em 2026-12-06. Esta é a trilha de retomada da auditoria; não substitui os relatórios imutáveis das execuções anteriores.

## Encerramento da etapa anterior — preparação técnica

- PR #15 foi integrado em `main` pelo commit `a09f347ddeaffe2510ceaf389e49ee469fe2e765`.
- O workflow remoto `Testes do clipping` passou na branch e novamente em `main` (87 testes Python e teste Playwright).
- As implantações do GitHub Pages após o merge e após finalizar este relatório concluíram com sucesso; a API de Pages informa estado `built` para a publicação mais recente em `main`.
- A verificação HTTP direta de `https://unifesspa-ascom.github.io/clipping/` foi bloqueada por falha de resolução DNS deste ambiente. A API do GitHub confirmou que o JSON publicado em `main` tem o mesmo hash do arquivo validado localmente.
- Nenhuma API ou credencial foi chamada nesta etapa. Não foram consumidos créditos nesta execução.
- Nenhum registro foi acrescentado, removido ou consolidado nesta etapa. JSON e CSV foram regenerados após reclassificar como pendentes os 66 itens cujo conteúdo não pôde ser lido.
- As revisões manuais (`dados/revisoes.json`) foram preservadas.
- Notícias novas válidas, pendentes ou descartadas incorporadas nesta etapa: zero; buscas não foram repetidas.

## Referência do acervo

Os números iniciais foram calculados a partir de `main:dados/clipping.json`; os atuais usam `situacao_editorial` do coletor. O deslocamento entre estados é exclusivamente a reclassificação dos 66 casos não legíveis.

| Estado editorial | Inicial | Atual |
| --- | ---: | ---: |
| Válida | 660 | 660 |
| Pendente | 79 | 145 |
| Institucional externa | 49 | 49 |
| Descartada | 491 | 425 |
| **Total no JSON** | **1.279** | **1.279** |

| Ano da publicação | Registros |
| --- | ---: |
| 2026 | 1.271 |
| 2025 | 1 |
| 2024 | 2 |
| 2023 | 1 |
| 2019 | 2 |
| 2014 | 2 |

O CSV contém as 854 matérias não descartadas. As referências de fonte podem se repetir por matéria; portanto, a contagem abaixo não é aditiva. Principais fontes por quantidade de vínculos: Google 424, Alertas do Google 303, Correio de Carajás 168, Diário do Pará 158, Bing 104, Media Cloud 80, Portal Debate Carajás 62, Zé Dudu 46, Correio de Carajás (feed) 43 e Portal Amazônia 34. Principais veículos: Correio de Carajás 198, Diário do Pará 162, Portal Debate Carajás 62, Zé Dudu 51, Portal Amazônia 38, O Liberal 38, Gazeta Carajás 35, Carajás em Foco 29, Carajás O Jornal 29 e DOL Carajás 25.

Há um grupo de identidade duplicada já presente no acervo inicial (mesmo título, veículo, URL e data; ambos descartados). Foi mantido, sem consolidação, para não remover registros legados; nenhuma duplicidade nova foi introduzida nesta etapa.

O diagnóstico anterior a esta etapa registrava 1.274 registros naquele momento, 193 consultas, 8 falhas e 35 matérias novas; esses valores são a referência histórica, não a coleta mais recente. A coleta real descrita abaixo atualizou `dados/ultima_coleta.json` e `dados/ultima_coleta_resultados.json` no commit `3ec5e22`, sem acrescentar registros.

## Cobertura histórica e eficiência das fontes

| Fonte | Intervalo/evidência existente | Resultado e decisão |
| --- | --- | --- |
| Media Cloud | Recuperação anual paginada de 01/01/2026 a 05/12/2026: 6 páginas e 268 URLs distintas; 151 já existiam, 117 foram triadas (76 confirmadas, 31 pendentes, 9 duplicatas do mesmo veículo, 1 fora de escopo). | Reconciliação completa em `auditoria/reconciliacao-mediacloud-2026.json`: 227 URLs no acervo atual (151 preexistentes + 76 validadas), 41 não incorporadas com disposição conhecida e nenhuma nova sem análise. A coleta diária fez uma consulta real, retornou 6 duplicatas e não falhou. |
| GDELT | Janela histórica disponível documentada no coletor: 90 dias; coleta real de 06/12/2026 consultou dois termos/janelas na janela recente e recebeu zero itens/zero falhas. | A execução anterior teve 3/4 consultas com HTTP 429; esta não recebeu 429, portanto não exercitou a retentativa em produção. O teste automatizado confirma `Retry-After`, espera limitada, detecção de mensagem de limite e aviso de truncamento. |
| Currents | Teste de controle anterior confirmou funcionamento; coleta real de 06/12/2026 executou quatro requisições com sucesso e zero resultados. | Integração real confirmada; consumo foi 4/200 do teto diário UTC. Resultado zero nesta janela não foi tratado como falha nem usado para excluir a fonte. |
| GNews | Amostra anterior sem resultado; histórico gratuito limitado a 30 dias e plano sujeito a restrição acadêmica/não comercial. | Código mantido para diagnóstico local, mas removido da rotina automática e do workflow enquanto a elegibilidade institucional não estiver confirmada. Limite de 40 chamadas/dia UTC se usado localmente. |
| NewsAPI.ai / Event Registry | Artefatos anteriores documentam busca de 2026-01-01 a 2026-12-06; créditos gratuitos não renováveis. | Sem novas chamadas ou consumo nesta etapa; não integrado à rotina diária. |
| The News API | Erro HTTP 403 anterior; corpo não preservado. | Não é possível distinguir autenticação, parâmetro ou restrição de plano. Sem nova tentativa até confirmar endpoint permitido. |
| NewsData.io | Plano gratuito anterior documentado com histórico de 48 horas e uso limitado a testes/projetos pessoais. | Não atende à recuperação anual nem a uso institucional contínuo; não integrado. |
| World News API | Diagnóstico anterior gerou candidatos que foram removidos do relatório corrente. | Não integrado: termos não permitem armazenar/copiar/transformar resultados sem autorização escrita. O histórico Git não foi reescrito e ainda pode conter os dados antigos. |
| Google, Bing e veículos locais | Execução diária de 06/12/2026: Google 3 novas, Bing 1; Portal Amazônia 1, DOL Carajás 1, Estado do Pará Online 15 e Berokan FM 5. | Mantidos. Bing é limitado a 30 dias; a rotina diária reaproveita janela recente e não representa cobertura histórica completa. |

Não houve nova recuperação histórica desde 01/01/2026 nesta etapa: os artefatos disponíveis foram examinados e não foram repetidas consultas já realizadas. O arquivo `auditoria/validacao-retrospectiva-apis.json` é um instantâneo antigo de 1.274 registros/1.276 após sua própria validação; não deve ser interpretado como o acervo atual de 1.279.

Não há medidor de créditos nos artefatos históricos; o consumo anterior de NewsAPI.ai e dos planos de teste não pode ser quantificado com segurança. Nesta etapa não houve chamadas a provedores nem novos créditos consumidos.

## Implementação e validação

- Termos ativos de busca permanecem somente `Unifesspa` e `Universidade Federal do Sul e Sudeste do Pará`; nenhum nome de gestor foi incluído.
- Falhas de leitura agora deixam o registro pendente, em vez de descartá-lo automaticamente. Tom editorial continua manual.
- A auditoria da coleta guarda metadados, nunca texto integral ou tokens. Os contadores diários de Currents/GNews são persistidos antes das chamadas; estado inválido bloqueia APIs autenticadas e não interrompe fontes abertas.
- Inputs do workflow são passados ao shell por variáveis de ambiente e argumentos Bash em array, não interpolados como código de shell.
- World News foi removido da coleta/diagnóstico e os dados derivados foram removidos do relatório corrente. Não houve reescrita do histórico Git.
- Testes offline do coletor: 87 aprovados. Teste de interface Playwright aprovado para contagens, classificação, relatórios, exportações, persistência, navegação por teclado e larguras de 320–1.280 px; workflow YAML válido; JSON/CSV e preservação do acervo/revisões conferidos.
- O site permanece responsivo e sem redesign; os testes visuais existentes passaram.

## Operação após a integração

1. Na próxima coleta diária, conferir `dados/consumo_apis.json`, `dados/ultima_coleta.json` e `dados/ultima_coleta_resultados.json`; diferenciar limite/falha de zero resultados.
2. Não repetir a recuperação anual já registrada. Reabrir apenas lacunas históricas justificadas e anotar intervalo, paginação, truncamento e créditos antes de consultar.
3. Manter GNews fora da rotina até confirmar a elegibilidade institucional nos termos vigentes; não persistir resultados de World News sem autorização escrita.
4. Conferir a URL pública quando a resolução DNS estiver disponível neste ambiente.

## Segunda etapa operacional — resultados comprovados

Atualizado em 06/12/2026. A coleta real foi executada pelo workflow diário `Clipping`, run `47706033010`, usando a configuração ativa e os secrets apenas no runner. A janela foi 29/11/2026–06/12/2026. Nenhuma API histórica foi repetida.

### Integridade e reconciliação

- O acervo permaneceu com 1.279 registros; CSV com 854 linhas de notícias não descartadas; revisões manuais permaneceram idênticas. Os multiconjuntos de `(data, veículo, título, URL)` antes/depois são iguais. Dois registros existentes apenas receberam fontes de descoberta adicionais (`Media Cloud` e/ou `DOL Carajás (Bing)`); nenhuma classificação editorial mudou.
- A recuperação anual do Media Cloud teve 268 URLs distintas: 151 já estavam no acervo antes da triagem; das 117 restantes, 76 foram validadas e incorporadas; 31 continuam pendentes, 9 são duplicatas confirmadas do mesmo veículo e 1 foi descartada por estar fora do escopo. As 76 validadas constam do acervo atual. Todas as 268 URLs estão reconciliadas e zero permanecem sem análise.

### Coleta real e fontes

| Métrica | Execução de referência | Execução real 06/12 |
| --- | ---: | ---: |
| Consultas | 193 | 157 |
| Falhas | 8 | 0 |
| Notícias novas | 35 | 0 |
| Registros no acervo ao final | 1.274 | 1.279 |

A referência anterior é de outro instantâneo de coleta, portanto não representa uma comparação controlada de idêntica janela. Na nova execução, os 557 retornos brutos foram contabilizados como 102 duplicados, 446 fora do intervalo e 9 retornos fora de escopo; estes nove eram links de redes sociais ou conteúdos institucionais/dados. Nenhum resultado novo válido ou pendente foi produzido. As métricas individualizadas das 84 entradas de fonte estão em `dados/ultima_coleta.json`; os metadados dos 557 resultados estão em `dados/ultima_coleta_resultados.json`.

| Fonte ativa | Consultas | Resultados brutos | Duplicados | Fora do intervalo/escopo | Falhas | Novas válidas |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Media Cloud | 1 | 6 | 6 | 0 | 0 | 0 |
| Google Notícias | 4 | 21 | 21 | 0 | 0 | 0 |
| Bing Notícias | 2 | 14 | 14 | 0 | 0 | 0 |
| GDELT | 2 | 0 | 0 | 0 | 0 | 0 |
| Currents API | 4 | 0 | 0 | 0 | 0 | 0 |
| Alertas do Google | 2 | 15 | 6 | 9 fora de escopo | 0 | 0 |

Currents realizou 4 de até 200 requisições diárias e confirmou sua operação real, embora sem retorno nessa janela. GDELT não recebeu HTTP 429 nesta execução; a retentativa com `Retry-After`, backoff limitado, detecção de bloqueio e truncamento foi conferida pelo conjunto automatizado (89 testes Python aprovados). As demais entradas de fontes locais, feeds e sitemaps também não tiveram falhas; grande parte dos resultados de feed ficou fora do intervalo de sete dias. GNews, NewsData.io, NewsAPI.ai/Event Registry, The News API e World News API não foram chamados: continuam fora da coleta diária por restrições ou sustentabilidade já documentadas.

### Lacunas históricas

- Não foi repetida a recuperação anual já executada pelo Media Cloud. Ela terminou em 05/12/2026, foi paginada em seis páginas e as 268 URLs estão reconciliadas; 31 das novas candidatas ainda dependem de validação editorial.
- GDELT tem janela documentada de aproximadamente 90 dias; Bing e Currents têm janelas gratuitas mais curtas. NewsData.io oferece 48 horas, NewsAPI.ai/Event Registry depende de créditos não renováveis, GNews tem restrição de uso e World News não autoriza armazenamento sem permissão. Essas fontes não fecham, de forma permanente e autorizada, as lacunas dos meses mais antigos.
- As buscas locais, RSS e sitemaps disponíveis já foram exercitados nas recuperações anteriores e não oferecem garantia de arquivo completo. Como as consultas históricas já realizadas não apresentaram novo intervalo justificável, não houve nova chamada. A cobertura segue não exaustiva e as lacunas não podem ser quantificadas como “zero notícias ausentes”.

### Pendências editoriais, repercussão e workflows

- A releitura real das 145 pendências foi executada pelo workflow `Auditar pendências editoriais`, run `47706795797`; o detalhamento por registro está em `auditoria/auditoria-pendencias-2026-12-06.json`. Foram relidas 100 páginas não verificadas; 45 registros já estavam verificados e permaneceram encaminhados à revisão editorial.
- Entre as 100 releituras: 19 páginas legíveis sem menção institucional; 6 com menção confirmada no corpo; 12 com menção detectada, mas estrutura editorial inconclusiva; 6 menções fora do corpo editorial; 21 conteúdos inconclusivos; e 36 páginas indisponíveis ou insuficientes para leitura. As 36 últimas se distribuem em 24 HTTP 403, 1 HTTP 404, 1 HTTP 429, 1 erro de URL/rede, 2 erros de leitura/valor e 7 páginas insuficientes/incompatíveis. Nenhum paywall, bloqueio ou rate limit foi contornado.
- Das 45 já verificadas que continuam pendentes, 6 têm domínio que exige classificação editorial e 39 têm situação pendente registrada sem justificativa mais específica no acervo. As 145 mantiveram a situação `pendente`; o relatório registra zero decisões automáticas. As leituras de menção não foram tratadas como aprovação: data, vínculo e natureza jornalística continuam sujeitos a decisão editorial.
- A função real de agrupamento, executada sobre as 660 notícias válidas, encontrou 83 grupos em toda a janela disponível. No exemplo “Unifesspa terá vestibular próprio para ingresso em 2027”, o acervo contém quatro registros mas apenas três URLs distintas e três veículos (Correio de Carajás, Portal Canaã Notícias e Berokan FM). O indicador agora conta três inserções e três veículos, sem remover nem alterar os quatro registros originais.
- Execuções automáticas de teste inicialmente concluíram com `action_required` e sem jobs. Reexecuções autorizadas dos workflows de `push` e da PR concluíram com sucesso; a fila atual de `action_required` ficou vazia. Nenhuma permissão foi ampliada. As configurações administrativas de Actions não puderam ser lidas pelo token (HTTP 403), então a evidência aponta para uma liberação prévia do workflow, mas não permite identificar a configuração exata nem impedir recorrência futura sem acesso administrativo.
