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
