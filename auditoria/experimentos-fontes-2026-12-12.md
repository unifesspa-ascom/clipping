# Experimentos de cobertura e extração — 12/12/2026

## Trafilatura 2.4.0

Rodadas isoladas [1](https://github.com/unifesspa-ascom/clipping/actions/runs/49016070179) e [2](https://github.com/unifesspa-ascom/clipping/actions/runs/49017470851), com 17 e 23 páginas. Os dois extratores receberam os mesmos bytes HTML, sem persistir texto integral ou alterar `dados/`. Os 93 testes do coletor passaram. Foram respeitadas as regras de acesso e mantidos os rótulos históricos.

| Grupo | Total | Resultado |
| --- | ---: | --- |
| Pendências | 24 | 11 candidatas a evidência adicional, 2 menções confirmadas por ambos, 10 inconclusivas, 1 acesso indisponível |
| Controle positivo | 8 | 7 ambos detectam menção, 1 somente extrator atual |
| Controle sem menção | 6 | Nenhuma nova menção |
| Controle incidental | 2 | 1 credencial de autoria reconhecida, 1 menção eleitoral detectada por ambos |

As 11 candidatas não são novas matérias nem validações. ValorFinal é página de processos seletivos; Senado exige avaliação de natureza institucional; várias publicações sobre Conexão Lilás compartilham conteúdo e não são observações independentes. O filtro inicial de negativos era restritivo e foi corrigido na rodada 2. Não há amostra aleatória nem referência independente de precisão/recall. Recomendação: usar a biblioteca como apoio à triagem humana, sem substituir o extrator nem decidir pertinência ou tom. Nenhuma dependência foi instalada em produção.

## Media Cloud

O [diagnóstico do catálogo](https://github.com/unifesspa-ascom/clipping/actions/runs/49017637996) confirmou três coleções monitoradas: Pará (30 fontes), Brasil estadual/local (1.482), Brasil nacional (171). A coleção paraense foi lida integralmente; as duas outras foram amostradas em 100 fontes cada. O catálogo retornou 30 coleções na pesquisa Brazil, inclusive coleções estaduais já potencialmente abrangidas pela coleção nacional/local. Não aumentar o conjunto de IDs sem comparar fontes e resultados marginais.

Na coleção paraense, os domínios de foco encontrados foram AN10, Correio de Carajás, DOL, G1, O Liberal, Sumaúma e Tapajós de Fato. Portal Pebão, Carajás O Jornal, Sudeste Paraense, Portal Debate Carajás, Zé Dudu e Carajás em Foco não apareceram nessa coleção específica. Busca individual no catálogo foi iniciada em branch experimental. Ausência na coleção não prova ausência no Media Cloud.

## Próximos passos

1. Verificar presença individual dos portais regionais no catálogo; testar apenas fontes com evidência de cobertura marginal.
2. Revisar as 11 candidatas com critérios de escopo, sem modificar identificadores ou revisões compartilhadas.
3. Testar extração complementar em amostra independente de datas/veículos; não automatizar decisões.
4. Aguardar coleta regular para avaliar GDELT DOC e alternativas regionais; último diagnóstico de produção ainda precede essas mudanças.
5. Avaliar Currents com controle positivo e buscas diretas permitidas nos jornais nacionais.

[Evidência estruturada (metadados, sem texto integral)](experimentos-fontes-2026-12-12.json).
