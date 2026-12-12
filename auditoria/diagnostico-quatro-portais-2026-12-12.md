# Diagnóstico de quatro portais — 12/12/2026

Execução: https://github.com/unifesspa-ascom/clipping/actions/runs/49032811712 (sucesso, sem alteração de dados).

| Portal | WordPress | RSS | Sitemap | Decisão |
|---|---|---|---|---|
| CKS Online | HTTP 200, JSON válido, 5 resultados | HTTP 200, 10 entradas | índice e news-sitemap.xml válidos como XML | API e RSS; preservar nome histórico cksonline.com.br |
| Ver-o-Fato | HTTP 200, JSON válido, 5 resultados | HTTP 200, 10 entradas | índice válido; news-sitemap.xml 404 | API e RSS |
| Estado do Pará Online | 404 | HTTP 200, 30 entradas | índice e sitemap-noticias.xml válidos como XML | RSS e busca direcionada existente |
| Belém.com.br | não testado: robots indisponível ou não autoriza | não testado | não testado | somente busca direcionada, sem contornar restrição |

O teste confirmou a estrutura do XML, não os campos obrigatórios de Google News Sitemap; portanto não adicionar os sitemaps à rotina até confirmar título e data de publicação no namespace news. Não reclassificar nem mudar IDs históricos. A leitura manual de duas matérias e a correção de um endereço do Google estão documentadas separadamente no PR #41.

A amostra WordPress de CKS e Ver-o-Fato contém candidatas adicionais; executar busca anual isolada, comparar URLs e títulos, e confirmar pertinência no corpo antes de importar.
