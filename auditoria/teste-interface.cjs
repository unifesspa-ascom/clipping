const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const http = require('node:http');
const fs = require('node:fs');
const fixture = [
 {titulo:'Registro antigo fora do marco',veiculo:'Jornal antigo',data:'2025-12-31',link:'https://example.org/antiga',termos:['Unifesspa'],verificada:true},
 {titulo:'Pesquisa da Unifesspa',veiculo:'Jornal A',data:'2026-11-01',link:'https://example.org/a',termos:['Unifesspa'],verificada:true},
 {titulo:'Calendário da Unifesspa',veiculo:'Jornal B',data:'2026-11-02',link:'https://example.org/b',termos:['Unifesspa'],verificada:true},
 {titulo:'Notícia pendente',veiculo:'Jornal C',data:'2026-11-04',link:'https://example.org/d',termos:['Unifesspa'],verificada:false,motivo:'Página indisponível; vínculo institucional não confirmado.'},
 {titulo:'Comunicado institucional',veiculo:'Prefeitura',data:'2026-11-05',link:'https://example.org/e',termos:['Unifesspa'],verificada:false,situacao_editorial:'institucional'},
 {titulo:'Conteúdo fora do escopo',veiculo:'Diretório',data:'2026-11-03',link:'https://example.org/c',termos:['Unifesspa'],descartada:true,motivo:'Não jornalístico'}
];
const realArchive=JSON.parse(fs.readFileSync('dados/clipping.json','utf8')).filter(r=>{
 if(r.descartada)return false;
 if(r.situacao_editorial==='institucional')return r.verificada===true&&!/\.pdf(?:[?#]|$)/i.test(r.link||'');
 if(['valida','pendente'].includes(r.situacao_editorial))
   return r.situacao_editorial==='valida';
 return !(r.verificada===false&&!r.manual);
});
const shared = {over:{},manuais:[],veiculos:{}};
const server=http.createServer((req,res)=>{
 if(req.url==='/dados/clipping.json')res.end(JSON.stringify(fixture));
 else if(req.url==='/dados/revisoes.json')res.end(JSON.stringify(shared));
 else if(req.url.startsWith('/dados/'))res.end('{}');
 else if(req.url.split('?')[0]==='/clipping-sync.js'){res.setHeader('Content-Type','application/javascript');res.end(fs.readFileSync('clipping-sync.js'));}
 else if(req.url==='/'){res.setHeader('Content-Type','text/html; charset=utf-8');res.end(fs.readFileSync('index.html'));}
 else {res.statusCode=404;res.end();}
});
(async()=>{
 await new Promise(r=>server.listen(0,'127.0.0.1',r));
 let browser;
 try{
 browser=await chromium.launch({headless:true});
 const page=await browser.newPage({acceptDownloads:true});
 const errors=[];page.on('pageerror',e=>errors.push(e.message));
 page.on('dialog',d=>d.accept());
 const rows=new Map();let fechamentos=[],falhaFechamentos=false;
 await page.route('https://lmsnjvyegdfoexzqlyhk.supabase.co/**',async route=>{
 const req=route.request(),u=new URL(req.url()),method=req.method(),body=req.postDataJSON();
 const headers={'access-control-allow-origin':'*','access-control-allow-methods':'GET,POST,PATCH,OPTIONS','access-control-allow-headers':'*'};
 const send=(status,data)=>route.fulfill({status,headers,contentType:'application/json',body:JSON.stringify(data)});
 if(method==='OPTIONS')return route.fulfill({status:204,headers});
 if(u.pathname.endsWith('/token'))return send(200,{access_token:'admin',refresh_token:'mock-refresh',expires_in:3600});
 if(u.pathname.endsWith('/clipping_membros'))return send(200,[{perfil:'administrador'}]);
 if(u.pathname.endsWith('/clipping_rgi_fechamentos'))return falhaFechamentos?send(503,{}):send(200,fechamentos);
 if(u.pathname.endsWith('/clipping_revisoes')){
 if(method==='GET'){const after=u.searchParams.get('noticia_id')?.slice(3)||'';return send(200,[...rows.values()].filter(r=>r.noticia_id>after).sort((a,b)=>a.noticia_id.localeCompare(b.noticia_id)));}
 const id=method==='POST'?body.noticia_id:u.searchParams.get('noticia_id').slice(3),old=rows.get(id);
 if(method==='POST'&&old)return send(409,{});
 if(method==='PATCH'&&u.searchParams.get('versao')!=='eq.'+old?.versao)return send(200,[]);
 const row={noticia_id:id,campos:body.campos,versao:method==='POST'?1:body.versao,atualizado_em:new Date().toISOString()};rows.set(id,row);return send(200,[row]);}
 return send(404,{});
 });
 async function entrar(){await page.locator('#syncRemember').uncheck();await page.locator('#syncEmail').fill('admin@example.invalid');await page.locator('#syncSenha').fill('senha-ficticia');await page.locator('#syncSubmit').click();await page.locator('#appClipping').waitFor({state:'visible'});}
 await page.goto('http://127.0.0.1:'+server.address().port+'/');
 await page.locator('#anoPeriodo option').first().waitFor({state:'attached'});await entrar();await page.locator('#tabNoticias').click();
 await page.locator('#anoPeriodo').selectOption('2026');
 await page.locator('#tipoPeriodo').selectOption('m');
 await page.locator('#periodo').selectOption('m:2026-11');
 await page.locator('[data-tab="noticias"]').click();await page.locator('.item').first().waitFor();
 assert.equal(await page.locator('#tituloMaterias').innerText(),'Acervo de notícias');
 assert.equal(await page.locator('#viewNoticias').getAttribute('aria-labelledby'),'tabNoticias');
 assert.equal(await page.locator('#anoPeriodo option[value="2025"]').count(),0);
 assert.equal(await page.locator('#periodo option[value^="q:"]').count(),0);
 await page.locator('#tipoPeriodo').selectOption('t');
 await page.locator('#periodo').selectOption('t:2026:4');
 assert.equal(await page.evaluate(()=>window.__clip.faixa('t:2026:4').ini),'2026-10-01');
 await page.locator('#tipoPeriodo').selectOption('m');
 await page.locator('#periodo').selectOption('m:2026-11');
 assert.equal(await page.locator('.item').count(),5);
 assert.equal(await page.locator('#classProgress').isVisible(),false);
 await page.locator('#tabValidacao').click();
 assert.equal(await page.locator('#tituloMaterias').innerText(),'Aguardando validação');
 assert.deepEqual(await page.locator('.item').evaluateAll(es=>es.map(e=>e.dataset.editorial)),['pendente','pendente']);
 assert.equal(await page.locator('#classProgress').isVisible(),false);
 await page.locator('#tabClassificar').click();
 assert.equal(await page.locator('.item').count(),2);
 assert.deepEqual(await page.locator('.item').evaluateAll(es=>es.map(e=>e.dataset.editorial)),['valida','valida']);
 assert.equal(await page.locator('#classProgress').isVisible(),true);
 assert.equal(await page.locator('#navClassificar').innerText(),'2');
 await page.locator('[data-tab="relatorio"]').click();
 assert.match(await page.locator('#viewRelatorio').innerText(),/2 matérias ainda sem classificação/);
 assert.equal(await page.locator('#viewRelatorio #rgiRelatorio').count(),0);
 await page.locator('#btnIrRgi').click();
 assert.equal(await page.locator('#tabRgi').getAttribute('aria-selected'),'true');
 assert.equal(await page.locator('#viewRgi').isVisible(),true);
 assert.equal(await page.locator('#viewRelatorio').isVisible(),false);
 assert.equal(await page.locator('#btnRgiTom').innerText(),'Classificar tom (2)');
 assert.equal(await page.locator('#btnRgiValidar').innerText(),'Revisar pertinência (2)');
 assert.match(await page.locator('.rgi-formula').innerText(),/Todas as matérias validadas/);
 assert.equal(await page.locator('.rgi-resultado b').innerText(),'—');
 assert.equal(await page.getByRole('button',{name:'Copiar campo G6',exact:true}).isDisabled(),true);
 assert.equal(await page.getByRole('button',{name:'Copiar campo H6',exact:true}).isDisabled(),true);
 await page.locator('#btnRgiValidarLote').click();
 assert.equal(await page.locator('#fEditorial').inputValue(),'pendente');
 assert.equal(await page.locator('#loteTitulo').innerText(),'Avaliar em lotes');
 assert.equal(await page.locator('#loteBody .avaliacao-linha').count(),2);
 await page.keyboard.press('Escape');
 await page.locator('[data-tab="rgi"]').click();
 await page.locator('#btnRgiTomLote').click();
 assert.equal(await page.locator('#fEditorial').inputValue(),'valida');
 assert.equal(await page.locator('#fTom').inputValue(),'Pendente');
 assert.equal(await page.locator('#loteBody .avaliacao-linha').count(),2);
 await page.keyboard.press('Escape');
 await page.locator('[data-tab="rgi"]').click();
 await page.locator('#btnRgiValidar').click();
 assert.equal(await page.locator('#tipoPeriodo').inputValue(),'y');
 assert.equal(await page.locator('#fEditorial').inputValue(),'pendente');
 assert.equal(await page.locator('.item').count(),2);
 assert.equal(await page.locator('#dlgLote').isVisible(),true);
 assert.match(await page.locator('#loteTitulo').innerText(),/Revisar pertinência/);
 assert.match(await page.locator('#loteBody').innerText(),/Pendência:/);
 const primeiro=await page.locator('#loteBody h4').innerText();
 await page.keyboard.press('1');
 await page.waitForFunction(()=>document.querySelector('#loteBody').textContent.includes('2 de 2'));
 assert.equal(await page.evaluate(t=>window.__clip.todas().find(r=>r.titulo===t).situacao_editorial,primeiro),'valida');
 await page.keyboard.press('z');
 await page.waitForFunction(()=>document.querySelector('#loteBody').textContent.includes('1 de 2'));
 assert.equal(await page.evaluate(t=>window.__clip.todas().find(r=>r.titulo===t).situacao_editorial,primeiro),'pendente');
 await page.locator('[data-lote="descartar"]').click();
 await page.waitForFunction(()=>document.querySelector('#loteBody').textContent.includes('2 de 2'));
 assert.equal(await page.evaluate(t=>window.__clip.todas().find(r=>r.titulo===t).descartada,primeiro),true);
 await page.locator('[data-lote="pular"]').click();
 await page.waitForFunction(()=>document.querySelector('#loteBody').textContent.includes('Fim da fila'));
 await page.locator('[data-lote="desfazer"]').click();
 await page.locator('#loteBody h4').filter({hasText:primeiro}).waitFor({state:'visible'});
 assert.equal(await page.evaluate(t=>window.__clip.todas().find(r=>r.titulo===t).descartada,primeiro),false);
 assert.equal(await page.evaluate(t=>window.__clip.todas().find(r=>r.titulo===t).tom,primeiro),'Pendente');
 await page.locator('[data-lote="fim"]').click();
 await page.locator('[data-tab="rgi"]').click();
 await page.locator('#btnRgiTom').click();
 assert.equal(await page.locator('#tipoPeriodo').inputValue(),'y');
 assert.equal(await page.locator('#fEditorial').inputValue(),'valida');
 assert.equal(await page.locator('#fTom').inputValue(),'Pendente');
 assert.equal(await page.locator('#dlgLote').isVisible(),true);
 assert.match(await page.locator('#loteBody').innerText(),/1 de 2/);
 await page.locator('[data-lote="fim"]').click();
 await page.locator('#limpar').click();
 await page.locator('#tipoPeriodo').selectOption('m');
 await page.locator('#periodo').selectOption('m:2026-11');
 await page.locator('[data-tab="relatorio"]').click();

 assert(!/mesmo mês do ano anterior/i.test(await page.locator('#viewRelatorio').innerText()));
 assert.match(await page.locator('#viewRelatorio').innerText(),/—/);
 await page.emulateMedia({media:'print'});
 assert.equal(await page.getByText('2 matérias ainda sem classificação.',{exact:true}).isVisible(),true);
 await page.emulateMedia({media:'screen'});
 await page.locator('[data-tab="noticias"]').click();
 await page.locator('.item').filter({hasText:'Pesquisa da Unifesspa'}).locator('[data-v="Positivo"]').click();
 await page.locator('#tabClassificar').click();await page.locator('#btnLote').click();
 assert.equal(await page.getByRole('link',{name:'Ler matéria original ↗'}).count(),1);
 await page.locator('[data-lote="Neutro"]').click();
 await page.waitForFunction(()=>document.querySelector('#loteBody').textContent.includes('Fim da fila'));
 await page.locator('[data-lote="fim"]').click();
 assert.equal(await page.evaluate(()=>window.__clip.todas().filter(x=>x.tom==='Positivo').length),1);
 assert.equal(await page.evaluate(()=>window.__clip.todas().filter(x=>x.tom==='Neutro').length),1);
 await page.locator('[data-tab="relatorio"]').click();
 assert.match(await page.locator('#viewRelatorio').innerText(),/50%/);
 assert.equal(await page.locator('#viewRelatorio>section').first().getAttribute('id'),'relatorioGeral');
 assert.match(await page.locator('#relatorioGeral').innerText(),/as avaliações são salvas no banco compartilhado/i);
 assert.equal(await page.locator('#relatorioTom .donut-figure').count(),1);
 assert.match(await page.locator('#relatorioGeral').evaluate(el=>getComputedStyle(el).fontFamily),/^Montserrat/);
 assert.equal(await page.locator('link[href*="Atkinson"]').count(),0);
 assert.match(await page.locator('#relatorioTom .donut-legend').innerText(),/Positivas[\s\S]*50%/);
 assert.equal(await page.locator('#relatorioEvolucao .tom-chart').count(),1);
 assert.equal(await page.locator('#relatorioEvolucao .trend-line').count(),0);
 assert.match(await page.locator('#relatorioEvolucao').innerText(),/Distribuição do tom por mês/);
 assert.equal(await page.locator('#relatorioEvolucao .tom-bar').count(),36);
 assert.equal(await page.locator('#relatorioEvolucao .tom-bar[data-tom="Positivo"][data-valor="1"]').count(),1);
 assert.equal(await page.locator('#relatorioEvolucao .tom-bar[data-tom="Neutro"][data-valor="1"]').count(),1);
 assert.equal(await page.locator('#relatorioEvolucao .tom-bar[data-tom="Negativo"][data-valor="0"]').count(),12);
 const mensal=await page.evaluate(()=>{
   const c=window.__clip;
   const ev=c.evolucao([{data:'2027-01-02',tom:'Positivo'},{data:'2027-01-03',tom:'Positivo'},{data:'2027-01-04',tom:'Negativo'},{data:'2027-01-05',tom:'Pendente'}],{ini:'2027-01-01',fim:'2027-01-10'},'mes');
   return {modo:ev.modo,serie:ev.serie,html:c.tomMensalHtml(ev)};
 });
 assert.equal(mensal.modo,'mes');
 assert.deepEqual(mensal.serie,[{label:'jan/27',n:4,Positivo:2,Neutro:0,Negativo:1,Pendente:1}]);
 assert.match(mensal.html,/data-tom="Negativo" data-valor="1"/);
 assert.doesNotMatch(mensal.html,/data-tom="Pendente"/);
 assert.doesNotMatch(mensal.html,/NaN|Infinity/);
 assert.equal(await page.locator('#relatorioEvolucao details').getAttribute('open'),null);
 assert.equal(await page.locator('#viewRelatorio .section-number').count(),7);
 assert.equal(await page.locator('#viewRelatorio').getByRole('heading',{name:'Destaques do período',exact:true}).count(),0);
 assert.deepEqual(await page.locator('#viewRelatorio section').filter({has:page.locator('.section-number')}).locator('h2').allTextContents(),['Tom da cobertura','Distribuição do tom por mês','Abrangência dos veículos','Ranking de veículos','Notícias de maior repercussão','Matérias negativas (0)','Como estes números foram apurados']);
 await page.locator('#relatorioEvolucao details summary').click();
 const materiasDownload=page.waitForEvent('download');await page.locator('#btnCsv2').click();
 const materiasCsv=fs.readFileSync(await (await materiasDownload).path(),'utf8');
 assert.match(materiasCsv,/"Data";"Veículo";"Título";"Tom"/);
 assert.match(materiasCsv,/"Link"/);assert.match(materiasCsv,/Pesquisa da Unifesspa/);
 await page.emulateMedia({media:'print'});
 await page.evaluate(()=>document.body.classList.add('geral-print'));
 const margensgeral=await page.locator('#appClipping > main.wrap').evaluate(el=>{
   const css=getComputedStyle(el);
   return [css.paddingTop,css.paddingRight,css.paddingBottom,css.paddingLeft].map(parseFloat);
 });
 assert(margensgeral.every((n,i)=>Math.abs(n-([4,10,4,10][i]*96/25.4))<0.2),JSON.stringify(margensgeral));
 assert.equal(await page.locator('#relatorioGeral').isVisible(),true);
 assert.equal(await page.locator('#rgiRelatorio').isVisible(),false);
 assert.equal(await page.locator('#relatorioEvolucao table').isVisible(),true);
 // A tabela deve caber na área útil e os números não podem quebrar.
 assert.ok(await page.locator('#relatorioRanking table').evaluate(el=>el.getBoundingClientRect().width<=el.parentElement.getBoundingClientRect().width+2));
 assert.ok(await page.locator('#relatorioRanking table td.n').evaluateAll(els=>els.length>0&&els.every(el=>getComputedStyle(el).whiteSpace==='nowrap')));
 const pdfGeral=await page.pdf({preferCSSPageSize:true,printBackground:true});
 assert.equal(pdfGeral.subarray(0,5).toString(),'%PDF-');
 assert(pdfGeral.length>10000);
 await page.evaluate(()=>document.body.classList.remove('geral-print'));
 await page.emulateMedia({media:'screen'});
 await page.locator('#tabRgi').click();
 assert.equal(await page.locator('#viewRelatorio').isVisible(),false);
 assert.equal(await page.locator('#viewRgi').isVisible(),true);
 assert.equal(await page.locator('.periodbar').isVisible(),false);
 assert.match(await page.locator('#rgiRelatorio').evaluate(el=>getComputedStyle(el).fontFamily),/^Montserrat/);
 const rgi=page.locator('#rgiRelatorio');
 assert.match(await rgi.innerText(),/100%/);
 assert.equal(await page.locator('.rgi-resultado b').innerText(),'100%');
 assert.match(await page.locator('.rgi-formula').innerText(),/\(1 \+ 1\) ÷ 2 × 100/);
 assert.equal(await page.locator('#rgiRelatorio .metodo-item').count(),0);
 await page.locator('#btnMetodologiaRgi').click();
 assert.equal(await page.locator('#tabRelatorio').getAttribute('aria-selected'),'true');
 assert.equal(await page.locator('#relatorioMetodologia .metodo-item').count(),3);
 assert.equal(await page.locator('#relatorioMetodologia .section-number').textContent(),'Seção 07');
 assert.equal(await page.locator('#relatorioMetodologia').evaluate(el=>document.activeElement===el),true);
 await page.locator('#tabRgi').click();
 await page.evaluate(()=>{Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:async text=>{window.__copiedRgi=text;}}});});
 await page.getByRole('button',{name:'Copiar campo G6',exact:true}).click();
 assert.equal(await page.evaluate(()=>window.__copiedRgi),'100');
 assert.match(await page.locator('#rgiCopyFeedback').innerText(),/G6 copiado/);
 await page.getByRole('button',{name:'Copiar campo I6',exact:true}).click();
 assert.equal(await page.evaluate(()=>window.__copiedRgi),'2');
 await page.evaluate(()=>{navigator.clipboard.writeText=async()=>{throw Error('bloqueio simulado');};});
 await page.getByRole('button',{name:'Copiar campo J6',exact:true}).click();
 assert.match(await page.locator('#rgiCopyFeedback').innerText(),/Não foi possível copiar/);

 assert.equal(await page.locator('#rgiProgresso progress').count(),2);
 assert.deepEqual(await page.locator('#rgiProgresso progress').evaluateAll(es=>es.map(e=>[e.value,e.max])),[[3,5],[2,2]]);
 const qualidade=await page.evaluate(()=>{
   const c=window.__clip;
   const a={titulo:'Notícia',veiculo:'O Liberal',data:'2026-03-31',link:'https://www.oliberal.com/maraba/noticia-1.1104203',fontes:['Google'],verificada:true,situacao_editorial:'valida'};
   const b={...a,link:'https://www.oliberal.com/maraba/not-cia-1.1104203',fontes:['Auditoria histórica']};
   const out=c.consolidarCopiasBase([a,b,{...b,situacao_editorial:'pendente'}]);
   return {n:out.length,fontes:out[0].fontes,originais:a.fontes,
     nomes:[c.nomeFonte({dominio:'maraba.pa.gov.br',veiculo:'maraba.pa.gov.br'}),c.nomeFonte({dominio:'msn.com',veiculo:'Estadão on MSN'}),c.nomeFonte({dominio:'g1.globo.com',veiculo:'G1 Pará'})]};
 });
 assert.deepEqual(qualidade,{n:2,fontes:['Google','Auditoria histórica'],originais:['Google'],nomes:['Prefeitura de Marabá','Estadão on MSN','G1 Pará']});
 const reconciliacao=await page.evaluate(()=>{
   const c=window.__clip;
   const a={titulo:'Título completo',veiculo:'Carajás O Jornal',data:'2026-12-11',link:'https://carajasojornal.com.br/noticia',fontes:['Feed'],verificada:true,situacao_editorial:'valida'};
   const b={...a,titulo:'Título truncado ...',fontes:['Google'],verificada:false,situacao_editorial:'pendente'};
   const out=c.reconciliarUrlsBase([b,a],()=>false);
   return {n:out.length,titulo:out[0].titulo,fontes:out[0].fontes,originais:a.fontes,
     protegido:c.reconciliarUrlsBase([a,b],()=>true).length,
     datas:c.reconciliarUrlsBase([a,{...b,data:'2026-12-12'}],()=>false).length};
 });
 assert.deepEqual(reconciliacao,{n:1,titulo:'Título completo',fontes:['Feed','Google'],originais:['Feed'],protegido:2,datas:2});
 assert.deepEqual(await page.evaluate(()=>['Portal Debate','Portal Debate Carajás','DOL Carajás','G1 Pará','G1','Portal Amazônia','PEBSP Portal de Educação','Prefeitura de Parauapebas','Fonte desconhecida'].map(v=>window.__clip.veicAlcance(v))),['Regional','Regional','Regional','Estadual','Nacional','Regional','Nacional','Local','']);
 assert.deepEqual(await page.evaluate(()=>['Ufopa','UFCA','Fato Regional','O POVO','O Tempo','Hora Brasil','CPT Nacional','xinguara.pa.gov.br','BBC','entretextosassessoria.com.br'].map(v=>window.__clip.veicAlcance(v))),['Regional','Regional','Regional','Estadual','Estadual','Nacional','Nacional','Local','','']);
 const saude=await page.evaluate(()=>{
   const c=window.__clip, coleta={quando:'2026-12-13T01:31:48'};
   return {legado:c.coletaLocal(coleta.quando),utc:c.coletaLocal('2026-12-13T01:31:48+00:00'),
     manha:c.estadoAtualizacao(coleta,new Date('2026-12-13T11:00:00Z')).alerta,
     antes:c.estadoAtualizacao(coleta,new Date('2026-12-14T01:42:59Z')).alerta,
     depois:c.estadoAtualizacao(coleta,new Date('2026-12-14T01:43:00Z')).alerta,
     atual:c.estadoAtualizacao({quando:'2026-12-14T00:15:00Z'},new Date('2026-12-14T01:43:00Z')).alerta,
     madrugada:c.estadoAtualizacao({quando:'2026-12-14T04:15:00Z'},new Date('2026-12-14T11:00:00Z')).alerta,
     falhaManha:c.estadoAtualizacao(coleta,new Date('2026-12-14T11:00:00Z')).alerta,
     virada:c.estadoAtualizacao({quando:'2027-01-01T00:15:00Z'},new Date('2027-01-01T11:00:00Z')).alerta,
     viradaAtrasada:c.estadoAtualizacao({quando:'2026-12-31T01:00:00Z'},new Date('2027-01-01T11:00:00Z')).alerta,
     invalida:c.estadoAtualizacao({quando:'inválido'},new Date('2026-12-14T01:43:00Z')).alerta};
 });
 assert.match(saude.legado,/12\/12\/2026.*22:31/);
 assert.equal(saude.legado,saude.utc);
 assert.deepEqual([saude.manha,saude.antes,saude.depois,saude.atual,saude.madrugada,saude.falhaManha,saude.virada,saude.viradaAtrasada,saude.invalida],[false,false,true,false,false,true,false,true,true]);
 assert.match(await rgi.innerText(),/Em apuração/);
 assert.match(await rgi.innerText(),/2 em validação · 1 descartadas/);
 const rgiDownload=page.waitForEvent('download');await page.locator('#btnRgiCsv').click();
 const rgiCsv=fs.readFileSync(await (await rgiDownload).path(),'utf8');
 assert(rgiCsv.includes('"G6";"Resultado 2026";"100"'));
 assert(rgiCsv.includes('"I6";"Numerador";"2"'));
 assert(rgiCsv.includes('"J6";"Denominador";"2"'));
 assert(rgiCsv.includes('"H6";"Meta 2026";""'));
 const checks=await page.evaluate(()=>{
   const f={ini:'2026-01-01',fim:'2026-12-31'};
   const item=(tom,extra={})=>({data:'2026-11-01',tom,situacao_editorial:'valida',...extra});
   const calc=(rows,loaded=true)=>window.__clip.rgiDados(rows,f,loaded);
   return [
     calc([item('Positivo'),item('Neutro'),item('Negativo'),item('Pendente')]),
     calc([item('Positivo'),item('Neutro'),item('Negativo'),item('Positivo',{situacao_editorial:'institucional',verificada:false}),item('Neutro',{descartada:true})]),
     calc([item('Positivo'),item('Neutro',{situacao_editorial:'institucional',verificada:true}),item('Negativo',{situacao_editorial:'institucional',verificada:true,link:'https://gov.br/a.pdf'})]),
     calc([]),calc([item('Negativo')]),calc([item('Positivo')],false)
   ].map(d=>[d.num,d.total,d.resultado,d.situacao]);
 });
 assert.deepEqual(checks,[[2,4,null,'Em apuração'],[2,3,66.67,'Em apuração'],[2,2,100,'Em apuração'],[0,0,null,'Em apuração'],[0,1,0,'Preliminar'],[1,1,null,'Indisponível']]);
 const eficiencia=await page.evaluate(()=>window.__clip.eficienciaFontes([
   {fontes:['Google','Google','Bing'],verificada:true},
   {fontes:['Google'],verificada:true},
   {fontes:['GDELT'],situacao_editorial:'pendente'},
   {fontes:['GDELT'],descartada:true},
   {verificada:true}
 ]));
 assert.equal(eficiencia.total,3);
 assert.equal(eficiencia.semFonte,1);
 assert.deepEqual(eficiencia.cont.Google,{total:2,exclusivas:1});
 assert.deepEqual(eficiencia.cont.Bing,{total:1,exclusivas:0});
 assert.deepEqual(eficiencia.cont.GDELT,{total:0,exclusivas:0});
 assert.match(await page.locator('#eficienciaFontesBody').textContent(),/Contribuição no exercício selecionado/);
 await page.emulateMedia({media:'print'});
 await page.evaluate(()=>document.body.classList.add('rgi-print'));
 const margensrgi=await page.locator('#appClipping > main.wrap').evaluate(el=>{
   const css=getComputedStyle(el);
   return [css.paddingTop,css.paddingRight,css.paddingBottom,css.paddingLeft].map(parseFloat);
 });
 assert(margensrgi.every((n,i)=>Math.abs(n-([4,10,4,10][i]*96/25.4))<0.2),JSON.stringify(margensrgi));
 assert.equal(await rgi.isVisible(),true);
 assert.equal(await page.getByRole('heading',{name:'Tom da cobertura',exact:true}).isVisible(),false);
 const pdfRgi=await page.pdf({preferCSSPageSize:true,printBackground:true});
 assert.equal(pdfRgi.subarray(0,5).toString(),'%PDF-');
 assert(pdfRgi.length>10000);
 await page.evaluate(()=>document.body.classList.remove('rgi-print'));
 await page.emulateMedia({media:'screen'});

 await page.locator('[data-tab="noticias"]').click();
 await page.locator('[data-editorial="pendente"].quick-filter').click();
 assert.equal(await page.locator('.item').count(),2);
 assert.match(await page.locator('.item').filter({hasText:'Notícia pendente'}).innerText(),/Pendência: Página indisponível; vínculo institucional não confirmado\./);
 assert.match(await page.locator('.item').filter({hasText:'Comunicado institucional'}).innerText(),/O conteúdo da página não foi confirmado/);
 assert.equal(await page.locator('#fEditorial option[value="institucional"]').count(),0);
 assert.equal(await page.locator('.item select option[value="institucional"]').count(),0);
 delete fixture.find(r=>r.titulo==='Notícia pendente').motivo;
 await page.reload();
 await page.locator('#anoPeriodo option').first().waitFor({state:'attached'});await entrar();await page.locator('#tabNoticias').click();
 await page.locator('#anoPeriodo').selectOption('2026');
 await page.locator('#tipoPeriodo').selectOption('m');
 await page.locator('#periodo').selectOption('m:2026-11');
 await page.locator('[data-tab="noticias"]').click();
 await page.locator('[data-editorial="pendente"].quick-filter').click();
 assert.match(await page.locator('.item').filter({hasText:'Notícia pendente'}).innerText(),/O conteúdo da página não foi confirmado/);
 assert.equal(await page.locator('.item').count(),2);
 await page.locator('[data-editorial="descartada"].quick-filter').click();
 assert.equal(await page.locator('.item').count(),1);
 await page.locator('[data-editorial="todas"].quick-filter').click();
 assert.equal(await page.locator('.item').count(),5);
 const csvPromise=page.waitForEvent('download'); await page.locator('#btnCsv').click();
 const csv=fs.readFileSync(await (await csvPromise).path(),'utf8');
 assert(!csv.includes('Conteúdo fora do escopo'));
 assert(!csv.includes('Notícia pendente'));
 assert(!csv.includes('Comunicado institucional'));
 assert.equal(rows.size,3); // duas classificações e uma revisão de pertinência restaurada, mantida no histórico.
 assert.equal([...rows.values()].filter(r=>r.campos.situacao_editorial==='pendente'&&r.campos.descartada===false).length,1);
 for(const id of ['btnExport','btnClearLocal','btnRgiBackup','syncAtualizar'])assert.equal(await page.locator('#'+id).count(),0);
 assert.equal(await page.locator('#notice').isVisible(),false);
 assert.equal(await page.locator('#btnImportRev').count(),0);
 assert.equal(await page.locator('#inputRev').count(),0);
 await page.reload();await page.locator('#anoPeriodo option').first().waitFor({state:'attached'});await entrar();await page.locator('#tabNoticias').click();await page.locator('#anoPeriodo').selectOption('2026');await page.locator('#tipoPeriodo').selectOption('m');await page.locator('#periodo').selectOption('m:2026-11');await page.locator('[data-tab="noticias"]').click();await page.locator('.item').first().waitFor();
 assert.equal(await page.evaluate(()=>window.__clip.todas().filter(x=>x.tom==='Positivo'||x.tom==='Neutro').length),2);
 assert.equal(await page.evaluate(()=>window.__clip.todas().length),5);
 await page.locator('[data-tab="painel"]').click();
 assert.equal(await page.locator('#repercussaoPanel,#tomPanel,#alcancePanel,#rankingPanel').count(),0);
 assert.equal(await page.locator('#btnRankingCompleto').count(),0);
 await page.locator('#tabRelatorio').click();
 assert.equal(await page.locator('#relatorioRanking').isVisible(),true);
 assert.equal(await page.locator('#tabRelatorio').getAttribute('aria-selected'),'true');
 await page.locator('#tabPainel').click();
 assert.equal(await page.locator('#viewNoticias').isVisible(),false);
 const grupos=await page.evaluate(()=>{
   const fixture=[
     {titulo:'Unifesspa anuncia seleção própria com 1360 vagas',data:'2026-12-04',veiculo:'Jornal A'},
     {titulo:'Unifesspa anuncia seleção própria com 1360 vagas',data:'2026-12-05',veiculo:'Jornal B'},
     {titulo:'Unifesspa anuncia seleção própria com 1360 vagas',data:'2026-11-01',veiculo:'Jornal C'},
     {titulo:'Unifesspa inaugura laboratório de química',data:'2026-12-05',veiculo:'Jornal D'}
   ];
   return window.__clip.gruposRepercussao(fixture).map(g=>({n:g.registros.length,v:g.veiculos}));
 });
 assert.deepEqual(grupos,[{n:2,v:2}]);
 assert.deepEqual(await page.evaluate(()=>{const c=window.__clip; const base='https://g1.globo.com/';return [c.nomeG1({link:base+'pa/para/noticia/x'}),c.nomeG1({link:base+'google/amp/pa/santarem-regiao/noticia/x'}),c.nomeG1({link:base+'pe/pernambuco/noticia/x'}),c.nomeG1({link:base+'educacao/noticia/x'}),c.nomeG1({link:'https://news.google.com/rss/articles/abc',dominio:'g1.globo.com',veiculo:'G1'}),c.veicAlcance('G1 Santarém e Região'),c.veicAlcance('G1 Pernambuco'),c.urlPauta({link:base+'google/amp/pa/para/noticia/x'})===c.urlPauta({link:base+'pa/para/noticia/x'})];}),['G1 Pará','G1 Santarém e Região','G1 Pernambuco','G1','G1 — editoria não identificada','Regional','Estadual',true]);
 const repercussaoReal=await page.evaluate(rows=>{
   const g=window.__clip.gruposRepercussao(rows).find(x=>
     x.registros.some(r=>r.titulo.toLowerCase().includes('vestibular próprio')));
   return g&&{n:g.registros.length,v:g.veiculos,links:new Set(g.registros.map(r=>r.link)).size};
 },realArchive);
 assert.deepEqual(repercussaoReal,{n:3,v:3,links:3});
 const medicina=await page.evaluate(rows=>{const g=window.__clip.gruposRepercussao(rows).find(x=>x.titulo==='Unifesspa · edital da primeira turma de Medicina (2027)');return g&&{n:g.registros.length,v:g.veiculos,direta:g.direta,links:new Set(g.registros.map(r=>r.link)).size};},realArchive);
 // O acervo real cresce com a validação de novas publicações. Preserve o piso auditado
  // de 16/12/2026 e a unicidade dos links, sem congelar o total da cobertura.
  assert(medicina && medicina.direta);
  assert(medicina.n >= 17 && medicina.v >= 16);
  assert.equal(medicina.n, medicina.links);
 const intermediarios=await page.evaluate(()=>window.__clip.gruposRepercussao([
 {titulo:'Unifesspa anuncia seleção própria com 1360 vagas',data:'2026-12-04',veiculo:'Jornal A',dominio:'news.google.com',link:'https://news.google.com/rss/articles/A'},
 {titulo:'Unifesspa anuncia seleção própria com 1360 vagas',data:'2026-12-05',veiculo:'Jornal B',dominio:'news.google.com',link:'https://news.google.com/rss/articles/B'}
 ]).map(g=>({n:g.registros.length,v:g.veiculos})));
 assert.deepEqual(intermediarios,[{n:2,v:2}]);
 await page.locator('[data-tab="relatorio"]').click();
 assert.match(await page.locator('#viewRelatorio').innerText(),/Notícias de maior repercussão/);
 assert.equal(await page.evaluate(()=>window.__clip.corrigirTexto("mistÃ©rio por trÃ¡s de ApolÃ´nio")),"mistério por trás de Apolônio");
 assert.equal(await page.evaluate(()=>window.__clip.corrigirTexto("SÃO PAULO e ciência")),"SÃO PAULO e ciência");
 const evo=await page.evaluate(()=>window.__clip.evolucao([{data:'2026-11-02',tom:'Positivo'}],{ini:'2026-11-01',fim:'2026-11-30'}));
 assert.equal(evo.modo,'dia');
 assert.equal(evo.max,1);
 assert.match(evo.html,/01\/11: 0 matéria/);
 assert.match(evo.html,/30\/11: 0 matéria/);
 assert.match(evo.html,/Dados do gráfico em tabela/);
 await page.locator('[data-tab="painel"]').click();
 assert.equal(await page.locator('.periodbar').isVisible(),false);
 assert.match(await page.locator('#recortePainel').innerText(),/Exercício 2026/);
 await page.locator('[data-tab="relatorio"]').click();
 assert.equal(await page.locator('.periodbar').isVisible(),false);
 await page.locator('[data-tab="noticias"]').click();
 assert.equal(await page.locator('.periodbar').isVisible(),true);
 await page.locator('#tipoPeriodo').selectOption('c');
 await page.locator('#cIni').fill('30112026');
 await page.locator('#cFim').fill('01112026');
 assert.match(await page.locator('#periodoStatus').innerText(),/Data inicial posterior/);
 await page.locator('#tipoPeriodo').selectOption('m');
 await page.locator('#periodo').selectOption('m:2026-11');
 await page.locator('[data-tab="painel"]').focus();
 await page.keyboard.press('ArrowDown');
 assert.equal(await page.locator('[data-tab="validacao"]').getAttribute('aria-selected'),'true');
 assert.equal(await page.locator('#fEditorial').inputValue(),'pendente');
 assert.equal(await page.locator('#tituloMaterias').innerText(),'Aguardando validação');
 assert.equal(await page.locator('#viewNoticias').getAttribute('aria-labelledby'),'tabValidacao');
 await page.keyboard.press('ArrowDown');
 assert.equal(await page.locator('#tabClassificar').getAttribute('aria-selected'),'true');
 assert.equal(await page.locator('#fTom').inputValue(),'Pendente');
 assert.equal(await page.locator('#tituloMaterias').innerText(),'A classificar');
 assert.equal(await page.locator('#viewNoticias').getAttribute('aria-labelledby'),'tabClassificar');
 assert.equal(await page.locator('#viewNoticias').isVisible(),true);
 await page.keyboard.press('End');
 const ultimaVisivel=await page.locator('.app-nav .tab:not([hidden])').last().getAttribute('data-tab');
 assert.equal(await page.locator('[data-tab="'+ultimaVisivel+'"]').getAttribute('aria-selected'),'true');
 assert.equal(await page.locator(ultimaVisivel==='coleta'?'#viewColeta':'#viewRgi').isVisible(),true);
 await page.keyboard.press('Home');
 assert.equal(await page.locator('[data-tab="painel"]').getAttribute('aria-selected'),'true');
 assert.equal(await page.locator('.app-nav .tab').count(),7);
 assert.equal(await page.locator('#tabValidacao svg,#tabClassificar svg').count(),2);
 const cabecalhos=[];
 for(const [tab,id] of [['painel','viewPainel'],['noticias','viewNoticias'],['relatorio','viewRelatorio'],['rgi','viewRgi']]){
   await page.locator('[data-tab="'+tab+'"]').click();
   const topo=await page.locator('#'+id).evaluate(el=>{
     const h=el.querySelector('.page-heading'),p=el.querySelector('.dashboard-intro'),hs=getComputedStyle(h),ps=getComputedStyle(p),a=el.getBoundingClientRect(),b=h.getBoundingClientRect();
     return {titulo:h.textContent,fonte:hs.fontFamily,tamanho:hs.fontSize,peso:hs.fontWeight,linha:hs.lineHeight,margem:hs.marginBottom,subFonte:ps.fontFamily,subTamanho:ps.fontSize,subCor:ps.color,subMargem:ps.marginBottom,x:Math.round(b.left-a.left),y:Math.round(b.top-a.top)};
   });
   cabecalhos.push(topo);
 }
 assert.deepEqual(cabecalhos.map(x=>x.titulo),['Visão geral','Acervo de notícias','Relatório de cobertura na imprensa','Indicador RGI']);
 const estilos=cabecalhos.map(({titulo,...resto})=>resto);
 assert(estilos.every(x=>JSON.stringify(x)===JSON.stringify(estilos[0])),JSON.stringify(cabecalhos));
 assert.equal(await page.locator('#viewRgi .report-identity').isVisible(),false);
 await page.emulateMedia({media:'print'});
 assert.equal(await page.locator('#viewRgi .report-identity').isVisible(),true);
 await page.emulateMedia({media:'screen'});
 await page.locator('#tabPainel').click();
 assert.equal(await page.locator('#viewPainel .donut-figure').count(),1);
 assert.equal(await page.locator('#evoPanel .trend-chart').count(),1);
 assert.match(await page.locator('#editorialPanel').innerText(),/Pendentes/);
 assert.doesNotMatch(await page.locator('#editorialPanel').innerText(),/Institucionais/);
 assert.equal(await page.locator('#tomPanel').count(),0);
 assert.equal(await page.evaluate(()=>{const ev=window.__clip.evolucao([],{ini:'2026-11-01',fim:'2026-11-01'});return /NaN|Infinity/.test(window.__clip.tendenciaHtml(ev));}),false);
 for(const width of [320,390,768,1280]){
   await page.setViewportSize({width,height:900});
   for(const tab of ['painel','validacao','classificar','noticias','relatorio','rgi']){
     await page.locator('[data-tab="'+tab+'"]').click();
     const size=await page.evaluate(()=>({w:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth}));
     assert(size.scroll<=size.w+1,'Overflow '+width+'px '+tab+': '+JSON.stringify(size));
   }
 }
 await page.emulateMedia({colorScheme:'dark'});
 assert.equal(await page.locator('#btnBol').evaluate(el=>getComputedStyle(el).color), 'rgb(16, 20, 15)');
 // O ano UTC muda três horas antes do ano civil de Marabá.
 await page.clock.setFixedTime(new Date('2027-01-01T02:59:00Z'));
 await page.reload();
 await page.locator('#anoPeriodo option[value="2026"]').waitFor({state:'attached'});
 if(!await page.locator('#appClipping').isVisible())await entrar();
 assert.equal(await page.locator('#anoPeriodo').inputValue(),'2026');
 assert.equal(await page.locator('#anoPeriodo option[value="2027"]').count(),0);
 // O painel deve iniciar 2027 mesmo antes da primeira coleta do ano.
 await page.clock.setFixedTime(new Date('2027-01-01T03:05:00Z'));
 await page.reload();
 await page.locator('#anoPeriodo option[value="2027"]').waitFor({state:'attached'});
 if(!await page.locator('#appClipping').isVisible())await entrar();
 assert.equal(await page.locator('#anoPeriodo').inputValue(),'2027');
 await page.locator('#tabNoticias').click();
 assert.equal(await page.locator('.item').count(),0);
 // A primeira notícia do novo exercício não altera o histórico de 2026.
 fixture.push({titulo:'Notícia de 2027 da Unifesspa',veiculo:'Jornal de teste',data:'2027-01-01',
   link:'https://example.org/2027',termos:['Unifesspa'],verificada:true,situacao_editorial:'valida'});
 await page.reload();
 await page.locator('#anoPeriodo option[value="2027"]').waitFor({state:'attached'});
 if(!await page.locator('#appClipping').isVisible())await entrar();
 assert.equal(await page.locator('#anoPeriodo').inputValue(),'2027');
 assert.equal(await page.locator('#anoPeriodo option[value="2026"]').count(),1);
 assert.equal(await page.locator('#tabNoticias').getAttribute('aria-selected'),'true');
 await page.locator('#tabPainel').click();
 assert.match(await page.locator('#recortePainel').innerText(),/Exercício 2027/);
 await page.locator('#tabNoticias').click();
 await page.locator('#tipoPeriodo').selectOption('m');
 assert.deepEqual(await page.locator('#periodo option').evaluateAll(els=>els.map(e=>e.value)),['m:2027-01']);
 assert.deepEqual(await page.evaluate(()=>{const f=window.__clip.faixa('m:2027-01');return [f.ini,f.fim,f.parcial]}),['2027-01-01','2027-01-01',true]);
 await page.locator('[data-tab="noticias"]').click();
 await page.locator('.item').first().waitFor();
 assert.match(await page.locator('#viewNoticias').innerText(),/Notícia de 2027 da Unifesspa/);
 assert.doesNotMatch(await page.locator('#viewNoticias').innerText(),/Pesquisa da Unifesspa/);
 await page.locator('#anoPeriodo').selectOption('2026');
 await page.locator('#tipoPeriodo').selectOption('m');
 await page.locator('#periodo').selectOption('m:2026-11');
 assert.match(await page.locator('#viewNoticias').innerText(),/Pesquisa da Unifesspa/);
 // Fechamento anual imutável: notícia tardia e revisões não alteram a versão entregue.
 const campos=[['G6','Resultado 2026','50'],['H6','Meta 2026',''],['I6','Numerador',1],['J6','Denominador',2],['K6','Situação 2026','Preliminar'],['L6','Fonte','Extração 21/12/2026'],['M6','Recorte','2026'],['N6','Explicação',''],['O6','Método',''],['Q6','Tema','']];
 fechamentos=[{ano:2026,versao:1,encerrado_em:'2026-12-21',dados:{total:2,num:1,cl:2,tons:{Positivo:1,Neutro:0,Negativo:1,Pendente:0},pend:0,desc:1,resultado:50,situacao:'Preliminar',disponivel:true},campos}];
 fixture.push({titulo:'Notícia tardia de 2026',veiculo:'Jornal A',data:'2026-12-22',verificada:true,situacao_editorial:'valida',tom:'Positivo'});
 await page.reload();await page.locator('#anoPeriodo option[value="2027"]').waitFor({state:'attached'});if(!await page.locator('#appClipping').isVisible())await entrar();
 await page.locator('#tabRgi').click();assert.doesNotMatch(await page.locator('#rgiRelatorio').innerText(),/Apuração encerrada/);
 await page.locator('#tabNoticias').click();await page.locator('#anoPeriodo').selectOption('2026');await page.locator('#tipoPeriodo').selectOption('y');
 assert.match(await page.locator('#viewNoticias').innerText(),/Notícia tardia de 2026/);
 await page.locator('#tabRgi').click();
 assert.match(await page.locator('#rgiRelatorio').innerText(),/Apuração encerrada em 21\/12\/2026/);
 assert.equal(await page.locator('.rgi-resultado b').innerText(),'50%');
 assert.equal(await page.locator('#btnRgiTom').count(),0);
 assert.equal(await page.locator('#btnRgiCsv').isEnabled(),true);
 const fechadoCsv=page.waitForEvent('download');await page.locator('#btnRgiCsv').click();const arquivo=await fechadoCsv;assert.match(arquivo.suggestedFilename(),/encerrado-v1/);
 const csvText=fs.readFileSync(await arquivo.path(),'utf8');assert.match(csvText,/"I6";"Numerador";"1"/);assert.match(csvText,/"J6";"Denominador";"2"/);
 falhaFechamentos=true;await page.reload();await page.locator('#anoPeriodo option[value="2027"]').waitFor({state:'attached'});if(!await page.locator('#appClipping').isVisible())await entrar();await page.locator('#tabNoticias').click();await page.locator('#anoPeriodo').selectOption('2026');await page.locator('#tabRgi').click();
 assert.equal(await page.locator('#btnRgiCsv').isDisabled(),true);assert.equal(await page.locator('.rgi-resultado b').innerText(),'—');assert.match(await page.locator('#rgiRelatorio').innerText(),/Fechamentos ou revisões indisponíveis/);
 assert.deepEqual(errors,[]);
 console.log('OK: contagens, relatório, impressão, classificação individual/em lote, CSV, persistência compartilhada e bloqueio de importação local.');
 }finally{if(browser)await browser.close();server.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
