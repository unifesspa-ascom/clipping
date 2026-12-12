# Serper — avaliação de cobertura marginal (12/12/2026)

## Evidências

| Execução | Chamadas | Resultados brutos | URLs intermediárias do Google |
| --- | ---: | ---: | ---: |
| [Inicial](https://github.com/unifesspa-ascom/clipping/actions/runs/49022425256) | 4 | 25 | 18 |
| [Segunda](https://github.com/unifesspa-ascom/clipping/actions/runs/49022557563) | 2 | 20 | 14 |
| [Terceira, pesquisa web filtrada](https://github.com/unifesspa-ascom/clipping/actions/runs/49025119638) | 4 | 40 | 30 |
| Total | 10 | 85 | 62 |

Resultados são ocorrências, não publicações distintas. Autenticação e chamadas search/news bem-sucedidas nos testes anteriores. O terceiro diagnóstico executou duas consultas por janela (semana e mês), uma para cada termo institucional, com exclusões de redes sociais e domínio próprio. Sem paginação, retries ou seguimento de redirecionamentos opacos. Quatro créditos explicitamente informados pela API nesse terceiro teste. Os controles locais de normalização e desembrulho de destinos HTTP(S) explícitos passaram.

## Comparação do terceiro teste

Base estática de 1.400 registros (blob `46df6daef118fa2ca54b198f70ac2b76efcc85c0`), sem considerar os cadastros manuais no Supabase. Dez ocorrências com URL direta: sete já presentes (três URLs jornalísticas distintas — G1, PCI Concursos, Ache Concursos), duas ocorrências de rede social (mesma URL) e uma página de despesas do Portal da Transparência, sem natureza de reportagem. Trinta ocorrências de redirecionamento opaco; vários títulos têm correspondências ou candidatos semelhantes no acervo (G1, Correio Braziliense, Conexão Lilás, Tô no Clima e outros). Sem endereço original não é possível confirmar o veículo ou novidade. Títulos similares não comprovam duplicidade entre veículos. Nenhuma notícia inédita confirmada, o que não prova ausência de cobertura marginal no índice completo.

## Decisão

Manter Serper fora da coleta diária, sem remover `SERPER_API_KEY`. O diagnóstico permanece isolado na branch `diagnostico-serper-dez2026`, commit `1706733d10968ddb7e95bc1ba007f00641d9c9e3`. Investigar com suporte do fornecedor a entrega de links de destino em resultados orgânicos antes de novos testes. Não repetir pesquisas idênticas nem resolver tokens opacos por métodos não documentados. Se houver solução, testar amostra limitada e comparar URLs, datas e relevância editorial contra acervo e fontes registradas, inclusive Tavily. A quantidade de créditos disponíveis na conta não foi verificada. Nenhuma alteração em dados/, Supabase, configuração de produção ou revisões.

## Atualização: endpoint oficial /resolve

O [comunicado oficial de 30/10/2026](https://serper.betteruptime.com/incident/1108349) documenta a restrição de redirecionamentos do Google e o endpoint /resolve. O contrato de lista foi identificado na [implementação pública de terceiros](https://github.com/smjahid012/serper-search-mcp-server/blob/main/src/tools/ResolveLinks.ts); a documentação detalhada do fornecedor requer login. Validação real: [quarta execução](https://github.com/unifesspa-ascom/clipping/actions/runs/49025723087), commit experimental `46a855ae9c0afd53253b7338c067d753a0a542b3`. Duas buscas semanais, 20 ocorrências, 14 links opacos, duas chamadas de resolução recuperaram oito links (57,1% dos opacos). A API informou 2 créditos de busca e 0 de resolução; sugeriu retry após 28 segundos em ambos os lotes. Sem retries neste teste. Após resolver: 8 ocorrências com URL já presente na base, 6 ocorrências sem ganho editorial (redes sociais, página de despesas e página de livro), 6 ainda opacas. Nenhuma notícia inédita confirmada. A decisão de não integrar permanece, mas o impedimento técnico foi parcialmente resolvido. Caso se justifique nova avaliação, usar amostra independente e respeitar retryAfter com orçamento explícito, sem repetir consultas idênticas. Os resultados refletem as ocorrências, não artigos distintos. Nenhuma alteração em dados/ ou Supabase.
