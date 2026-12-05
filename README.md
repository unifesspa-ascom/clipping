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
