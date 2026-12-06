# Clipping de imprensa — ASCOM/Unifesspa

## Finalidade
Acompanhar inserções jornalísticas sobre a universidade. O tom (positivo, neutro ou negativo) é atribuído pela equipe de jornalismo, nunca automaticamente.

## Operação
- Selecione o período e a situação editorial no painel.
- Notícias validadas entram nos indicadores; pendentes, institucionais e descartadas ficam separadas.
- Antes de classificar uma notícia pendente, confirme o vínculo com a universidade e a natureza jornalística da publicação.
- Use classificação individual ou em lote para o tom.
- Exporte revisões ao terminar cada sessão de trabalho. Guarde o JSON em local institucional autorizado.
- Para mudar de computador, importe as revisões. Alterações locais existentes têm prioridade; não há resolução automática de conflitos entre profissionais.
- O armazenamento do navegador não é um banco de dados centralizado. Limpar dados do navegador pode apagar alterações não exportadas.
- Para compartilhar revisões via repositório, a pessoa autorizada deve revisar e atualizar dados/revisoes.json. Não publique informações internas ou pessoais nesse arquivo: o site é público.

## Relatórios
Apenas notícias aptas aos indicadores são contabilizadas. Percentuais de tom usam as matérias classificadas (positivas, neutras e negativas) como denominador. Quando não há classificação, o percentual é indisponível. O CSV do painel exporta notícias validadas do período e filtros escolhidos.

## Coleta
O coletor usa fontes abertas de notícias. Não inclui posts de redes sociais. Resultados incompletos, indisponibilidade, erros de data e falsos positivos ainda são possíveis. O diagnóstico da última coleta distingue falhas de consultas sem resultados novos. Não confundir o acervo coletado com a totalidade da imprensa.

## Rotina operacional para 2027
- A coleta automática roda diariamente às 09:17 UTC (06:17 em Marabá), com janela de sete dias. Também pode ser acionada manualmente no workflow Clipping.
- Fontes: Google Notícias, Bing, GDELT, buscas locais, feeds, sitemaps, alertas e Media Cloud. O cliente Media Cloud é instalado no workflow com versão fixada (5.2.0).
- O secret MEDIACLOUD_API_TOKEN deve permanecer nas configurações de Actions do repositório institucional. NEWS_API_TOKEN e WORLDNEWS_API_TOKEN são reservados aos diagnósticos complementares; não são necessários à coleta diária.
- Media Cloud: recuperação de 2026 acrescentou 76 matérias confirmadas automaticamente, preservando o acervo anterior. World News e Currents foram avaliadas, mas não demonstraram ganho de cobertura relevante no teste refinado.
- Portal Amazônia: consulta direta pela API WordPress; RSS indisponível no diagnóstico de 06/12/2026. AN10: busca restrita ao domínio pelo Google e Bing, pois os três canais diretos falharam naquele diagnóstico. Reavalie periodicamente os canais diretos, pois a situação pode mudar.
- Consulte Actions e dados/ultima_coleta.json após a coleta: consultas, falhas, avisos e saude_fontes. Zero notícias novas não significa necessariamente erro. Uma consulta parcial pode trazer resultados e avisos simultaneamente.
- Se houver falha, confira logs sem copiar credenciais, teste a fonte isoladamente e só então altere a configuração. Não repita consultas indiscriminadamente nem contorne bloqueios de acesso.
- Antes de mudanças históricas, preserve o JSON, CSV e revisões, use branch separada e compare os registros por título, veículo e link. A publicação via GitHub Pages ocorre após integração à main.

## Manutenção
- Python: python -m unittest -v teste_coletar
- Interface: npm install --no-save --no-package-lock playwright; npx playwright install chromium; node auditoria/teste-interface.cjs
- Verifique o workflow Testes do clipping antes de integrar alterações.
- A coleta retrospectiva isolada gera artefatos para avaliação, não publica automaticamente.
- Preserve as chaves de revisão (título e veículo) ao corrigir matérias; migre revisões se houver alteração desses campos.
- Não coloque tokens ou senhas no HTML, JSON ou repositório público.

## Auditoria de 2026
Os arquivos em auditoria/ documentam consolidação de cópias, pendências, fontes institucionais e resultados retrospectivos. Parte dos candidatos ainda requer leitura integral. A cobertura histórica não é certificada como exaustiva.

## Evolução futura
Autenticação institucional, armazenamento centralizado, controle de conflitos e histórico de revisões devem ser avaliados com a CTIC.
