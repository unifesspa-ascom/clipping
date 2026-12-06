# Acompanhamento do clipping 2027

Atualizado em 2026-12-06. Esta é a trilha de retomada da auditoria; não substitui os relatórios imutáveis das execuções anteriores.

## Situação final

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

`dados/ultima_coleta.json` registra uma execução real de 06/12/2026 com 1.274 registros naquele momento, 193 consultas, 8 falhas e 35 novas matérias. É um instantâneo histórico, não o total atual; não foi sobrescrito. Naquela execução, GDELT falhou em 3 de 4 consultas; fontes com novas matérias incluíram Estado do Pará Online (15), Alertas do Google (9), Berokan FM (5), Google (3), Bing (1), Portal Amazônia (1) e DOL Carajás (1). Os outros resultados por fonte constam no próprio arquivo.

## Cobertura histórica e eficiência das fontes

| Fonte | Intervalo/evidência existente | Resultado e decisão |
| --- | --- | --- |
| Media Cloud | Busca anual paginada com referência de 268 URLs distintas; triagem versionada de 117 itens (76 confirmados, 31 pendentes, 9 duplicados, 1 descartado). | Não repetir sem necessidade: a triagem não reconcilia com o conjunto de 268. Os erros de consultas mensais antigas não preservaram status HTTP. |
| GDELT | Janela histórica disponível documentada no coletor: 90 dias; execução de 06/12/2026 consultou quatro termos/janelas. | 3/4 consultas falharam por limite HTTP 429; isso não significa ausência de notícias. Implementado respeito a `Retry-After`, backoff limitado, espera e detecção de resposta de limite/truncamento. |
| Currents | Teste de controle anterior confirmou funcionamento; amostras retrospectivas anteriores cobriram janelas de até 30 dias, sem resultado na amostra. | Integrado à coleta diária com teto local de 200 chamadas por dia UTC, janelas de até sete dias e paginação. Resultado zero de uma amostra não foi usado para excluir a fonte. |
| GNews | Amostra anterior sem resultado; histórico gratuito limitado a 30 dias e plano sujeito a restrição acadêmica/não comercial. | Código mantido para diagnóstico local, mas removido da rotina automática e do workflow enquanto a elegibilidade institucional não estiver confirmada. Limite de 40 chamadas/dia UTC se usado localmente. |
| NewsAPI.ai / Event Registry | Artefatos anteriores documentam busca de 2026-01-01 a 2026-12-06; créditos gratuitos não renováveis. | Sem novas chamadas ou consumo nesta etapa; não integrado à rotina diária. |
| The News API | Erro HTTP 403 anterior; corpo não preservado. | Não é possível distinguir autenticação, parâmetro ou restrição de plano. Sem nova tentativa até confirmar endpoint permitido. |
| NewsData.io | Plano gratuito anterior documentado com histórico de 48 horas e uso limitado a testes/projetos pessoais. | Não atende à recuperação anual nem a uso institucional contínuo; não integrado. |
| World News API | Diagnóstico anterior gerou candidatos que foram removidos do relatório corrente. | Não integrado: termos não permitem armazenar/copiar/transformar resultados sem autorização escrita. O histórico Git não foi reescrito e ainda pode conter os dados antigos. |
| Google, Bing e veículos locais | Execução diária de 06/12/2026: Google 3 novas, Bing 1; Portal Amazônia 1, DOL Carajás 1, Estado do Pará Online 15 e Berokan FM 5. | Mantidos. Bing é limitado a 30 dias; a rotina diária reaproveita janela recente e não representa cobertura histórica completa. |

Não houve nova recuperação desde 01/01/2026 nesta etapa: os artefatos disponíveis foram examinados e não foram repetidas consultas já realizadas. O arquivo `auditoria/validacao-retrospectiva-apis.json` é um instantâneo antigo de 1.274 registros/1.276 após sua própria validação; não deve ser interpretado como o acervo atual de 1.279.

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
