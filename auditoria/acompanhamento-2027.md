# Acompanhamento do clipping 2027

Atualizado em 13/12/2026, após PR #73. Os dados desta seção são da base bruta do GitHub, não do painel com as revisões compartilhadas. Evidências históricas abaixo não representam os números atuais.

## Estado operacional — 13/12/2026

| Situação editorial | Base bruta (todos os registros) |
| --- | ---: |
| Válida, incluindo categoria institucional legada | 779 |
| Pendente | 171 |
| Descartada | 74 |
| Total | 1.024 |

CSV estático: 950 registros não descartados. No recorte de 2026 até 13/12, a base bruta possui 777 válidos, 171 pendentes e 74 descartados, antes da consolidação de cópias na interface e das revisões compartilhadas. A categoria institucional externa deixou de ser separada. O RGI deve usar a exportação autenticada anual, não a simples contagem do CSV estático. O escopo ampliado requer validação formal.

Coleta prevista diariamente às 20h43 em Marabá (23h43 UTC): Google, Bing, Alertas, Media Cloud, Tavily, WordPress, RSS, sitemaps e buscas direcionadas. GDELT, Currents e GNews fora da rotina. O agendamento pode atrasar; a interface alerta a ausência de atualização do último ciclo noturno após o prazo de 22h43 e/ou 30h; antes do prazo, a coleta da noite anterior continua válida. O horário anterior permanece registrado apenas nas evidências históricas. Não executar novas buscas históricas ou duplicar o cron indiscriminadamente.

### Procedimento de virada e recuperação

- O coletor determina o dia civil em America/Belem; timestamps de execução e cotas de APIs permanecem em UTC. A janela de sete dias cruza o fim do exercício sem apagar o histórico.
- No primeiro acesso em 2027, selecionar o novo ano mesmo sem notícias novas; conferir também o recorte de 2026, inclusive o RGI. Testes cobrem os dois lados da meia-noite local.
- Caso não haja atualização após a tolerância: verificar Actions, resultado de coleta, etapa de gravação e publicação do Pages. Se o evento não rodou ou falhou, decidir por execução manual da rotina usual após confirmar que não há coleta em curso, respeitando as cotas. Se falhar a gravação, recuperar o artefato da execução sem sobrescrever decisões editoriais.
- Backup editorial lógico em destino privado, com conferência de completude, contagens, integridade e checksum; um run sem arquivo armazenado não é backup concluído. Manter cópia institucional externa restrita e testar restauração em ambiente isolado antes de depender exclusivamente da rotina. Não guardar exportações do banco em repositório público.
- Antes do fechamento de 2026, resolver pertinência e sentimento, conferir os dados exportados e validar o indicador com a área responsável. Não atribuir automaticamente tom ou meta.

### Contribuição histórica registrada após PR #53 (não teste controlado; números históricos)
| Fonte | Válidas com a fonte registrada | Válidas com somente essa fonte registrada |
| --- | ---: | ---: |
| Google | 314 | 129 |
| Alerta do Google | 155 | 65 |
| Correio de Carajás | 151 | 70 |
| Media Cloud | 88 | 78 |
| Bing | 67 | 15 |
| Portal Debate Carajás | 44 | 22 |
| Zé Dudu | 32 | 20 |
| Tavily | 1 | 0 |
| GDELT | 0 | 0 |

As fontes se sobrepõem; exclusividade é proveniência gravada, não garantia de que outras fontes seriam incapazes de localizar a matéria. Não somar linhas. Portais com múltiplos rótulos de canais não foram agrupados nesta tabela. Tavily permanece com teto baixo como complemento, sem evidência de ganho exclusivo até o momento.

### Critérios de fechamento e manutenção

- Rotina de coleta ativa e sem GDELT; sem repetir coletas extraordinárias.
- Pendências de conteúdo são fila editorial normal, não requisito para reescrever o software. Tom é exclusivamente humano.
- Virada de ano dinâmica em America/Belem; teste de regressão do painel incluído neste PR.
- PR #51 experimental não integrado: teste sintético aprovado, mas validação real bloqueada por HTTP 403 no robots.txt; não tentar contornar. O extrator atual permanece em uso.
- Login e revisão compartilhada no Supabase; testes automatizados simulados não substituem verificação com conta autorizada. Arquivos estáticos e revisões legadas no repositório público não são protegidos pelo login.
- Manter backup privado, acompanhar falhas e uso de cotas. Nenhuma alteração de Supabase, credenciais, classificação editorial ou nova coleta nesta etapa.
- Verificar publicação do Pages e confirmar login, classificação e relatório com conta autorizada antes de declarar aceite institucional.

---

## Histórico — estado de 06/12/2026 (não vigente)

Atualizado em 06/12/2026. Esta página começa pelo estado atual; as seções seguintes preservam evidências históricas identificadas como tal. Os relatórios de execução permanecem em seus arquivos de origem.

## Situação atual — revisão final

### Acervo e decisões editoriais

O acervo continua com 1.279 registros. A revisão editorial individual das 25 matérias legíveis alterou apenas a situação e o motivo desses registros; não alterou títulos, veículos, URLs, datas ou identificadores, e `dados/revisoes.json` permaneceu intacto.

| Situação editorial | Antes desta revisão | Atual |
| --- | ---: | ---: |
| Válida | 660 | 660 |
| Pendente | 145 | 126 |
| Comunicação institucional externa | 49 | 49 |
| Descartada | 425 | 444 |
| **Total** | **1.279** | **1.279** |

O CSV contém 835 matérias não descartadas (antes: 854). As 19 matérias legíveis sem menção institucional foram descartadas individualmente por não apresentarem vínculo com a Unifesspa; as seis com menção confirmada no corpo continuam pendentes, pois a evidência disponível não esclarece se a universidade teve participação substantiva. As outras 120 pendências não foram alteradas.

#### Dezenove textos legíveis sem menção institucional

Em todos os casos, a auditoria anterior confirmou o corpo editorial legível e zero ocorrências dos termos de pesquisa autorizados. Os títulos e assuntos abaixo foram verificados individualmente; não há indicação de participação, pesquisa, ação ou impacto institucional da Unifesspa.

| Data | Veículo | Matéria | Resultado |
| --- | --- | --- | --- |
| 05/12/2026 | Berokan FM | Forças de segurança do Pará identificam três pessoas em ocorrências de incêndios nas últimas 24 horas | Descartada: relato de segurança pública sem relação institucional. |
| 10/11/2026 | Gazeta Carajás | Última semana para se inscrever no estágio da Vale Metais Básicos | Descartada: programa de estágio da Vale sem participação da universidade. |
| 10/11/2026 | Gazeta Carajás | Por 12 a 1, Domingos do Açaí é reeleito presidente da Câmara de Itupiranga | Descartada: eleição legislativa municipal sem relação institucional. |
| 10/11/2026 | Gazeta Carajás | Polícia intercepta van e prende passageiro com cocaína e crack em São Geraldo do Araguaia | Descartada: ocorrência policial local sem relação institucional. |
| 10/11/2026 | Gazeta Carajás | Parauapebas discute estratégias para avançar na avaliação dos indicadores do Selo Unicef | Descartada: agenda municipal do Selo Unicef sem relação institucional. |
| 10/11/2026 | Gazeta Carajás | Pai é preso em Belém suspeito de manter filho de 14 anos em cárcere privado | Descartada: ocorrência policial em Belém sem relação institucional. |
| 10/11/2026 | Gazeta Carajás | PF resgata 7 mulheres escravizadas em Novo Progresso | Descartada: operação policial e trabalhista sem relação institucional. |
| 10/11/2026 | Gazeta Carajás | PF apreende quatro toneladas de barbatanas de tubarão em Belém | Descartada: fiscalização ambiental sem relação institucional. |
| 10/11/2026 | Gazeta Carajás | Motorista foge após causar acidente com três carros em São Luís | Descartada: ocorrência de trânsito sem relação institucional. |
| 10/11/2026 | Gazeta Carajás | Monstro é preso por estuprar de criança de 13 anos em Ananindeua | Descartada: ocorrência policial sem relação institucional. |
| 10/11/2026 | Gazeta Carajás | Homem é preso após dupla se passar por policiais e agredir vítima em Tailândia | Descartada: ocorrência policial sem relação institucional. |
| 10/11/2026 | Gazeta Carajás | Homem morre após ser encontrado desacordado em poço no MA | Descartada: ocorrência no Maranhão sem relação institucional. |
| 10/11/2026 | Gazeta Carajás | Governo pede retirada de 348 perfis de influenciadores que divulgam bets ilegais | Descartada: ação nacional contra publicidade de apostas sem relação institucional. |
| 10/11/2026 | Gazeta Carajás | Exportações de minérios de metais preciosos disparam 900% e as de ferro caem 27% | Descartada: indicador econômico sem relação institucional. |
| 10/11/2026 | Gazeta Carajás | Dom Eliseu terá R$ 514 mil para ações de emergência após temporais | Descartada: repasse municipal sem relação institucional. |
| 10/11/2026 | Gazeta Carajás | BR-155 entre Marabá e Redenção é o 9º pior trecho rodoviário do Brasil | Descartada: avaliação rodoviária sem vínculo institucional demonstrado. |
| 10/11/2026 | Gazeta Carajás | Adolescente de 14 anos é resgatado de banheiro trancado e pai é preso em Belém | Descartada: ocorrência policial sem relação institucional. |
| 10/11/2026 | Gazeta Carajás | Adolescente de 13 anos morre em acidente de moto em Novo Repartimento | Descartada: ocorrência de trânsito sem relação institucional. |
| 10/11/2026 | Gazeta Carajás | Acidente na Bulgária: engavetamento com 50 veículos deixa 11 mortos | Descartada: acidente internacional sem relação institucional. |

#### Seis menções confirmadas no corpo — mantidas pendentes

| Data | Veículo | Matéria | Motivo para manter pendente |
| --- | --- | --- | --- |
| 27/11/2026 | Ufopa | Estudantes da Ufopa compartilham saberes da língua Wai Wai e da Libras | Três menções no corpo; não ficou claro se a Unifesspa participa ou coorganiza a atividade ou se é referência contextual. |
| 26/11/2026 | CNPq/GOV.BR | Chamada de apoio a eventos de empreendedorismo e inovação apoiará 11 ações no 1º semestre de 2027 | Uma menção; não foi possível confirmar se a universidade é proponente ou organizadora de algum evento selecionado. |
| 19/11/2026 | Jornal de Uberaba | Obras em presídios e combate ao crime na Amazônia Legal terão mais recursos | Uma menção; não há evidência de destinação de recursos ou ação à Unifesspa. |
| 12/11/2026 | Jornal de Uberaba | Congresso aprova reforço orçamentário para ministérios e Judiciário | Uma menção; não há evidência de destinação orçamentária à Unifesspa. |
| 07/11/2026 | Surgiu | UFNT inicia articulação para levar doutorado em Educação a Tocantinópolis | Duas menções em contexto regional; não foi confirmada participação direta da Unifesspa na proposta de doutorado. |
| 05/11/2026 | Correio de Carajás | Feira literária promove valorização da literatura negra em Marabá | Três menções; a evidência não esclarece se a Unifesspa organiza/participa do evento ou apenas cede o espaço. |

A tentativa de reler diretamente essas seis páginas nesta revisão foi bloqueada por falha de resolução DNS do ambiente. Não houve tentativa de contornar bloqueios; os seis casos permanecem pendentes para decisão editorial humana. A evidência da releitura anterior está em `auditoria/auditoria-pendencias-2026-12-06.json`.

### Interface de revisão

O cartão da notícia agora exibe o motivo da pendência, quando registrado. Quando não há motivo específico, informa se o texto não pôde ser confirmado ou quais pontos editoriais ainda devem ser verificados. A situação continua editável pela jornalista; nenhuma matéria foi validada ou teve tom atribuído automaticamente.

### Validação desta revisão

- 89 testes Python aprovados (`python -m unittest -v teste_coletar`).
- Teste Playwright aprovado, incluindo a exibição do motivo específico e a mensagem de fallback para matéria pendente.
- Integridade conferida contra `origin/main`: 1.279 identidades `(data, veículo, título, URL)` preservadas; exatamente 25 registros tiveram apenas situação/motivo/verificação alterados; 835 linhas de notícias no CSV; `dados/revisoes.json` permaneceu idêntico byte a byte.

### Coleta e automações

| Execução | Resultado comprovado |
| --- | --- |
| Coleta manual 47706033010, 06/12/2026 | 157 consultas, 0 falhas, 0 notícias novas; acervo de 1.279. Não houve nova busca histórica. |
| Coleta agendada 47681568955, 06/12/2026 | A coleta terminou, mas a gravação falhou porque o `git push` foi rejeitado como non-fast-forward após avanço de `main`. O run anterior chegou a produzir 35 registros novos no checkout de 1.274 registros; essa gravação não foi publicada. |
| Workflow atual em `main` | O passo de gravação agora busca `origin/main`, reaplica o commit da coleta com rebase e só então envia; essa proteção não existia no commit executado pelo run agendado que falhou. |

Na execução manual bem-sucedida, Media Cloud consultou uma vez e retornou seis duplicatas; Currents fez quatro chamadas (4/200 do teto diário configurado) sem resultados; GDELT fez duas consultas sem resultados ou HTTP 429; Google fez quatro consultas/21 duplicatas; Bing fez duas/14 duplicatas. A referência anterior era 193 consultas e oito falhas, em janela/estado diferentes, portanto não é uma comparação controlada. O teste de retentativa do GDELT não substitui uma resposta 429 real.

O workflow está agendado diariamente às 09:17 UTC. Às 22:09 UTC de 06/12/2026, ainda não havia execução agendada posterior disponível para verificar; não foi disparada uma nova coleta. A próxima execução esperada é 07/12/2026 às 09:17 UTC.

### Publicação desta revisão

PR #17 foi integrado à `main` em 06/12/2026 às 22:16 UTC, no commit `e869796ec04eb3c9c04a09bee3439eedeb7979d1`. O run de validação do PR `47708913056` passou. No push à `main`, o run `47709055746` inicialmente ficou em `action_required` sem jobs; a segunda tentativa executou com sucesso os 89 testes Python e o Playwright. Nenhuma permissão foi alterada.

O deployment do GitHub Pages `47709054499` concluiu com sucesso; a API do Pages reportou `built` para o commit integrado. A URL pública está configurada como `https://unifesspa-ascom.github.io/clipping/`; a leitura HTTP direta deste ambiente continua limitada por resolução DNS.

## Evidências históricas

### Referência anterior à revisão editorial final

No acervo com 1.279 registros, antes desta revisão, havia 660 válidas, 145 pendentes, 49 de comunicação institucional externa e 425 descartadas; o CSV tinha 854 matérias não descartadas. Distribuição por ano: 2026: 1.271; 2025: 1; 2024: 2; 2023: 1; 2019: 2; 2014: 2.

As fontes podem se repetir por matéria, portanto as contagens abaixo não são aditivas. Fontes mais frequentes: Google 424, Alertas do Google 303, Correio de Carajás 168, Diário do Pará 158, Bing 104, Media Cloud 80, Portal Debate Carajás 62, Zé Dudu 46, Correio de Carajás (feed) 43 e Portal Amazônia 34. Veículos mais frequentes: Correio de Carajás 198, Diário do Pará 162, Portal Debate Carajás 62, Zé Dudu 51, Portal Amazônia 38, O Liberal 38, Gazeta Carajás 35, Carajás em Foco 29, Carajás O Jornal 29 e DOL Carajás 25.

Um grupo de identidade duplicada já existia no acervo inicial (mesmo título, veículo, URL e data; ambos descartados). Foi preservado, sem consolidação.

### Auditoria original das 145 pendências

O workflow `Auditar pendências editoriais`, run `47706795797`, releu 100 itens e encontrou 45 já verificados que ainda exigiam decisão editorial. O resultado por item está em `auditoria/auditoria-pendencias-2026-12-06.json`.

| Resultado da releitura | Itens originais |
| --- | ---: |
| Texto legível sem menção institucional | 19 |
| Menção confirmada no corpo | 6 |
| Menção detectada, estrutura editorial inconclusiva | 12 |
| Menção fora do corpo editorial | 6 |
| Conteúdo inconclusivo | 21 |
| Página indisponível ou insuficiente | 36 |
| Classificação editorial já exige revisão | 45 |
| **Total** | **145** |

As 36 páginas indisponíveis/insuficientes incluíram 24 respostas HTTP 403, uma 404, uma 429, um erro de URL/rede, dois erros de leitura/valor e sete páginas insuficientes/incompatíveis. Nenhum paywall, bloqueio ou rate limit foi contornado. As 19 matérias sem menção foram resolvidas nesta revisão; as seis com menção confirmada e as demais 120 seguem pendentes. Menção textual isolada não foi tratada como prova de vínculo.

### Recuperação retrospectiva e reconciliação Media Cloud

A recuperação anual do Media Cloud consultou seis páginas para 01/01/2026–05/12/2026 e retornou 268 URLs distintas. Antes da triagem, 151 já existiam no acervo; das outras 117, 76 foram validadas e incorporadas, 31 ficaram pendentes, nove foram duplicatas do mesmo veículo e uma ficou fora de escopo. Assim, 227 URLs constam do acervo atual (151 preexistentes + 76 validadas); as outras 41 têm disposição conhecida. Nenhuma URL ficou sem análise. O detalhamento está em `auditoria/reconciliacao-mediacloud-2026.json`.

Não houve nova recuperação histórica nesta etapa. As consultas anteriores foram aproveitadas; lacunas além da janela permitida pelas fontes gratuitas permanecem sem cobertura certificada.

### Coletas e eficiência histórica das fontes

| Métrica | Referência anterior | Coleta real de 06/12/2026 |
| --- | ---: | ---: |
| Consultas | 193 | 157 |
| Falhas | 8 | 0 |
| Notícias novas | 35 | 0 |
| Registros no acervo ao fim | 1.274 | 1.279 |

A referência e a coleta atual têm janelas/estados diferentes. Na coleta real, 557 retornos brutos foram contabilizados como 102 duplicados, 446 fora do intervalo e nove fora de escopo (redes sociais ou conteúdo institucional/dados). Nenhuma notícia nova válida ou pendente foi produzida. Duas matérias existentes receberam apenas fontes de descoberta adicionais; nenhuma classificação editorial foi alterada. O detalhamento das 84 entradas de fonte está em `dados/ultima_coleta.json`, e os metadados dos resultados em `dados/ultima_coleta_resultados.json`.

| Fonte | Consultas | Brutos | Duplicados | Fora do intervalo/escopo | Falhas | Novas válidas |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Media Cloud | 1 | 6 | 6 | 0 | 0 | 0 |
| Google Notícias | 4 | 21 | 21 | 0 | 0 | 0 |
| Bing Notícias | 2 | 14 | 14 | 0 | 0 | 0 |
| GDELT | 2 | 0 | 0 | 0 | 0 | 0 |
| Currents API | 4 | 0 | 0 | 0 | 0 | 0 |
| Alertas do Google | 2 | 15 | 6 | 9 fora de escopo | 0 | 0 |

Currents confirmou funcionamento real, embora sem retorno nessa janela; o consumo foi 4/200 chamadas do limite diário do coletor. GDELT não recebeu HTTP 429 nessa coleta; `Retry-After`, backoff limitado, bloqueios e truncamento foram verificados por testes automatizados. As demais fontes locais, feeds e sitemaps não apresentaram falhas nesta execução; muitos itens estavam fora da janela recente. GNews, NewsData.io, NewsAPI.ai/Event Registry, The News API e World News API não foram chamados.

### Fontes e limites documentados

| Fonte | Janela/condição observada | Decisão operacional |
| --- | --- | --- |
| Currents API | Plano gratuito indica 250 requisições/dia, até 20 resultados por chamada e até 30 dias de histórico; rotina limitada a 200 chamadas/dia UTC e consulta recente de sete dias. | Ativa na coleta diária; contadores persistidos antes da chamada. |
| GDELT | Aproximadamente 90 dias; sem credencial. | Ativo; erro 429 é falha, nunca ausência de notícia. |
| Bing | Histórico gratuito documentado de até 30 dias. | Ativo para janela recente; não cobre o ano inteiro. |
| Media Cloud | Recuperação anual paginada concluída em 268 URLs. | Ativo em uso diário conservador; sem repetição histórica redundante. |
| GNews | Plano gratuito restrito a uso acadêmico/não comercial; elegibilidade institucional não confirmada. | Código diagnóstico, fora do workflow; teto interno de 40 chamadas/dia se usado localmente. |
| NewsData.io | Histórico gratuito de 48 horas e uso limitado a testes/projetos pessoais. | Não atende à recuperação anual nem ao uso institucional contínuo. |
| NewsAPI.ai / Event Registry | Créditos gratuitos não renováveis; recuperação anterior documentada até 06/12/2026. | Não integrada à rotina diária; consumo histórico não quantificável pelos artefatos preservados. |
| The News API | HTTP 403 anterior; corpo do erro não preservado. | Não repetir até confirmar endpoint permitido e causa do erro na conta. |
| World News API | Termos não permitem armazenar/copiar/transformar resultados sem autorização escrita. | Não integrada; dados derivados foram removidos do relatório corrente, sem reescrever histórico Git. |
| Google Alerts e fontes locais | Buscas, RSS, sitemaps e APIs WordPress exercitados conforme disponibilidade. | Ativos; não garantem arquivo histórico completo. |

Os termos ativos de pesquisa permanecem exclusivamente `Unifesspa` e `Universidade Federal do Sul e Sudeste do Pará`. Nenhum nome de gestor foi incluído. A coleta diária não inclui publicações de redes sociais; falsos positivos e respostas incompletas continuam possíveis.

### Repercussão, qualidade e publicação

O agrupamento automático identifica repercussão entre veículos sem consolidar inserções distintas. No exemplo “Unifesspa terá vestibular próprio para ingresso em 2027”, havia quatro registros, mas três URLs distintas e três veículos (Correio de Carajás, Portal Canaã Notícias e Berokan FM); o indicador corrigido reportou três inserções e três veículos, preservando todos os quatro registros originais. A execução de referência encontrou 83 grupos na janela válida.

PR #15 integrou a preparação técnica, com 87 testes Python e teste Playwright aprovados à época. PR #16 integrou a etapa operacional e os ajustes de repercussão; os workflows de teste e GitHub Pages concluíram para o merge `ddf4a82`. Runs de teste inicialmente em `action_required` foram reexecutados com sucesso sem ampliar permissões; as configurações administrativas específicas não puderam ser lidas por HTTP 403. A publicação mais recente foi confirmada pela API do Pages como `built`; o acesso HTTP ao site e às páginas externas permaneceu limitado por falha de DNS neste ambiente.

O arquivo `auditoria/validacao-retrospectiva-apis.json` é um instantâneo anterior, de 1.274 registros/1.276 após sua validação, e não representa o acervo atual. O coletor não persiste texto integral das matérias nem respostas que possam conter credenciais.

## Manutenção e retomada

1. Conferir o run agendado seguinte no GitHub Actions e os arquivos `dados/consumo_apis.json`, `dados/ultima_coleta.json` e `dados/ultima_coleta_resultados.json`; diferenciar zero resultados, falha de fonte e falha de publicação.
2. Não repetir a recuperação anual do Media Cloud nem outras consultas históricas já concluídas sem justificativa documentada de intervalo, paginação, truncamento e cota.
3. Manter GNews fora da rotina até confirmar elegibilidade institucional; não persistir resultados de World News sem autorização escrita.
4. Antes de alterar o acervo, preservar JSON, CSV e revisões, trabalhar em branch separada e comparar os registros por título, veículo e URL.
5. A arquitetura compartilhada com OIDC/SSO, API autorizada, banco institucional e trilha de auditoria é uma etapa futura com a CTIC; não faz parte desta revisão.
