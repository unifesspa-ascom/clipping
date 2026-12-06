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
- Fontes diárias: Google Notícias, Bing, GDELT, Currents, buscas locais, feeds, sitemaps, alertas e Media Cloud. Os clientes de APIs são chamados diretamente por HTTPS; o cliente Media Cloud é instalado no workflow com versão fixada (5.2.0).
- Os secrets MEDIACLOUD_API_TOKEN e NEWS_API_TOKEN (Currents) são lidos apenas pelo workflow diário. Nunca os grave no acervo ou nos relatórios. WORLDNEWS_API_TOKEN e GNEWS_API_TOKEN não são usados pelo workflow.
- Tetos gratuitos por dia UTC, persistidos em `dados/consumo_apis.json`: Currents até 200 requisições (250/dia no plano gratuito; até 20 resultados por chamada e sete dias por janela); GNews até 40 requisições (100/dia, até 10 artigos por chamada). O consumo é gravado antes de cada chamada; se o contador estiver inválido, as chamadas autenticadas são bloqueadas para proteger as cotas. A rotina diária usa Currents com janela máxima de 30 dias, consultando a janela recente de sete dias. Currents permite uso comercial com atribuição e link ao editor original. GNews não roda automaticamente nem está habilitado no workflow: o plano gratuito restringe o uso a fins acadêmicos/não comerciais, e a elegibilidade deste clipping institucional não está confirmada; o código fica disponível apenas para diagnóstico local após validação dos termos vigentes.
- World News API não é integrada: os termos proíbem armazenar, copiar ou transformar os resultados sem autorização escrita prévia, incompatível com um acervo persistente. O relatório histórico atual foi sanitizado; commits anteriores ainda existem no histórico Git, que não foi reescrito.
- NewsData.io é gratuito para testes/projetos pessoais e oferece somente 48 horas de histórico; NewsAPI.ai/Event Registry tem créditos gratuitos não renováveis e não inclui arquivo histórico gratuito. The News API retornou HTTP 403; a documentação descreve `endpoint_access_restricted`, mas o corpo do erro não foi preservado para confirmar se esse foi o motivo nesta conta. Não repetir nem tentar outro endpoint sem confirmação do plano. Essas fontes não entram na coleta diária. O GDELT só alcança os três meses recentes; bloqueios são registrados como falhas e recebem backoff, nunca como ausência de notícias.
- Media Cloud: a recuperação anual paginada de 01/01/2026 a 05/12/2026 cobriu seis páginas e 268 URLs distintas. A reconciliação em `auditoria/reconciliacao-mediacloud-2026.json` encontrou 151 URLs já existentes antes da triagem e 76 das 117 candidatas validadas no acervo atual; as outras 41 foram classificadas como 31 pendentes, 9 duplicatas do mesmo veículo e 1 fora de escopo. Todas as 268 URLs estão contabilizadas, sem candidatas novas não analisadas. Uma duplicata entre veículos diferentes continua sendo repercussão, não deduplicação. Erros mensais anteriores não guardaram status HTTP; novos diagnósticos preservam tipo/status sem mensagem ou credenciais.
- O arquivo `dados/ultima_coleta_resultados.json` registra metadados (fonte, consulta, data, título, URL e resultado) da última coleta. Não persiste texto integral de matérias nem respostas que possam conter credenciais. `dados/ultima_coleta.json` registra saúde, falhas, limites e totais por fonte.
- Coleta real de 06/12/2026 (workflow 47706033010): janela 29/11–06/12, 157 consultas, zero falhas, zero matérias novas e acervo mantido em 1.279 registros. A referência anterior era 193 consultas e 8 falhas. Foram 557 retornos brutos: 102 duplicados, 446 fora do intervalo e 9 retornos fora de escopo por serem redes sociais ou conteúdo institucional/dados, sem novas matérias válidas ou pendentes.
- Nessa execução, Media Cloud fez 1 consulta e retornou 6 duplicatas; Currents fez 4 requisições reais (4/200 do limite diário) sem resultados; GDELT fez 2 consultas sem resultados nem HTTP 429; Google fez 4 consultas/21 duplicatas e Bing 2/14 duplicatas. O detalhamento individual das 84 fontes consultadas está em `dados/ultima_coleta.json`. Como GDELT não recebeu 429 nesta execução, o caminho de retentativa foi verificado pelos testes automatizados, não por uma resposta 429 real.
- Portal Amazônia: consulta direta pela API WordPress; RSS indisponível no diagnóstico de 06/12/2026. AN10: busca restrita ao domínio pelo Google e Bing, pois os três canais diretos falharam naquele diagnóstico. Reavalie periodicamente os canais diretos, pois a situação pode mudar.
- Consulte Actions e dados/ultima_coleta.json após a coleta: consultas, falhas, avisos e saude_fontes. Zero notícias novas não significa necessariamente erro. Uma consulta parcial pode trazer resultados e avisos simultaneamente.
- Se houver falha, confira logs sem copiar credenciais, teste a fonte isoladamente e só então altere a configuração. Não repita consultas indiscriminadamente nem contorne bloqueios de acesso.
- Antes de mudanças históricas, preserve o JSON, CSV e revisões, use branch separada e compare os registros por título, veículo e link. A publicação via GitHub Pages ocorre após integração à main.

## Manutenção
- Python: python -m unittest -v teste_coletar
- Interface: npm install --no-save --no-package-lock playwright; npx playwright install chromium; node auditoria/teste-interface.cjs
- Verifique o workflow Testes do clipping antes de integrar alterações.
- Para uma revisão extraordinária, o workflow manual `Auditar pendências editoriais` relê apenas itens ainda não verificados e gera evidências sem salvar o texto das matérias. A auditoria de 06/12/2026 cobriu as 145 pendências: 100 foram relidas e 45 já estavam verificadas, mas ainda exigiam decisão editorial. Houve 36 páginas indisponíveis/insuficientes (incluindo 24 HTTP 403 e um 429); não foram contornados bloqueios. As 145 permaneceram pendentes, sem decisão automática. O relatório por registro está em `auditoria/auditoria-pendencias-2026-12-06.json`.
- A coleta retrospectiva isolada gera artefatos para avaliação, não publica automaticamente.
- Preserve as chaves de revisão (título e veículo) ao corrigir matérias; migre revisões se houver alteração desses campos.
- Não coloque tokens ou senhas no HTML, JSON ou repositório público.

## Auditoria de 2026
Os arquivos em auditoria/ documentam consolidação de cópias, pendências, fontes institucionais e resultados retrospectivos. Parte dos candidatos ainda requer leitura integral. A cobertura histórica não é certificada como exaustiva.

## Evolução futura
Recomenda-se avaliar com a CTIC uma aplicação cliente-servidor com autenticação institucional real via OIDC/SSO, API autorizada no backend, PostgreSQL gerenciado institucionalmente, papéis por equipe e trilha de auditoria transacional para classificações. Segredos de provedores devem permanecer no gerenciador de segredos do ambiente de execução, nunca no navegador. A migração precisa incluir exportação/importação, controle de conflitos e cópia de segurança; esta recomendação não altera a arquitetura estática atual.
