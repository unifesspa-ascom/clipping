const {chromium}=require('playwright');
const assert=require('node:assert/strict'),fs=require('node:fs'),http=require('node:http');
const fixture=[{titulo:'Pesquisa de teste',veiculo:'Jornal A',data:'2026-11-01',verificada:true},{titulo:'Extensão de teste',veiculo:'Jornal B',data:'2026-11-02',verificada:true}];
const server=http.createServer((req,res)=>{
 if(req.url==='/'){res.setHeader('Content-Type','text/html; charset=utf-8');res.end(fs.readFileSync('index.html'));}
 else if(req.url.split('?')[0]==='/clipping-sync.js'){res.setHeader('Content-Type','application/javascript');res.end(fs.readFileSync('clipping-sync.js'));}
 else if(req.url==='/dados/clipping.json')res.end(JSON.stringify(fixture));
 else if(req.url==='/dados/revisoes.json')res.end(JSON.stringify({over:{},manuais:[],veiculos:{}}));
 else if(req.url.startsWith('/dados/'))res.end('{}');else{res.statusCode=404;res.end();}
});
(async()=>{let browser;await new Promise(r=>server.listen(0,'127.0.0.1',r));try{
 browser=await chromium.launch({headless:true});const rows=new Map(),errors=[];
 let writes=0,unavailable=false,refreshes=0,passwords=0,revoked=false;
 const mock=async route=>{
 const req=route.request(),u=new URL(req.url()),method=req.method(),body=req.postDataJSON(),role=req.headers().authorization;
 const headers={'access-control-allow-origin':'*','access-control-allow-methods':'GET,POST,PATCH,OPTIONS','access-control-allow-headers':'*'};
 const send=(status,data)=>route.fulfill({status,headers,contentType:'application/json',body:JSON.stringify(data)});
 if(method==='OPTIONS')return route.fulfill({status:204,headers});
 if(u.pathname.endsWith('/token')){if(u.searchParams.get('grant_type')==='refresh_token'){refreshes++;if(revoked)return send(400,{});return send(200,{access_token:'admin',refresh_token:'refresh-new',expires_in:3600});}passwords++;return send(200,{access_token:body.email?.startsWith('viewer')?'viewer':'admin',refresh_token:'refresh-mock',expires_in:3600,user:{email:body.email}});}
 if(u.pathname.endsWith('/logout'))return route.fulfill({status:204,headers});
 if(unavailable)return send(503,{});
 if(u.pathname.endsWith('/clipping_membros'))return send(200,[{perfil:role==='Bearer viewer'?'visualizador':'administrador'}]);
 if(u.pathname.endsWith('/rpc/clipping_autoria'))return send(200,[...rows.values()].map(r=>({noticia_id:r.noticia_id,versao:r.versao,tom:r.campos.tom,classificador:'admin@example.invalid',classificado_em:r.atualizado_em,ultimo_editor:'admin@example.invalid',alterado_em:r.atualizado_em})).slice(Number(u.searchParams.get('offset')||0),Number(u.searchParams.get('offset')||0)+500));
 if(u.pathname.endsWith('/rpc/clipping_historico_materia'))return send(200,role==='Bearer viewer'?[]:[{versao:1,responsavel:'admin@example.invalid',ocorrido_em:'2026-11-03T12:00:00Z',anterior:{tom:'Pendente'},novo:{tom:'Positivo'}}]);
 if(u.pathname.endsWith('/clipping_rgi_fechamentos'))return send(200,[]);
 if(u.pathname.endsWith('/clipping_revisoes')){
 if(method==='GET'){const after=u.searchParams.get('noticia_id')?.slice(3)||'';return send(200,[...rows.values()].filter(r=>r.noticia_id>after).sort((a,b)=>a.noticia_id.localeCompare(b.noticia_id)));}
 if(role==='Bearer viewer')return send(403,{});
 const id=method==='POST'?body.noticia_id:u.searchParams.get('noticia_id').slice(3),old=rows.get(id);
 if(method==='POST'&&old)return send(409,{});
 if(method==='PATCH'&&u.searchParams.get('versao')!=='eq.'+old?.versao)return send(200,[]);
 const row={noticia_id:id,campos:body.campos,versao:method==='POST'?1:body.versao,atualizado_em:new Date().toISOString()};
 rows.set(id,row);writes++;return send(200,[row]);}
 return send(404,{});
 };
 async function open(){const page=await browser.newPage({acceptDownloads:true});await page.clock.install();page.on('pageerror',e=>errors.push(e.message));page.on('dialog',d=>d.accept());await page.route('https://lmsnjvyegdfoexzqlyhk.supabase.co/**',mock);await page.goto('http://127.0.0.1:'+server.address().port+'/');await page.locator('#anoPeriodo option').first().waitFor({state:'attached'});return page;}
 async function login(page,email='admin@example.invalid',remember=false){await page.locator('#syncRemember').setChecked(remember);await page.locator('#syncEmail').fill(email);await page.locator('#syncSenha').fill('senha-ficticia');await page.locator('#syncSubmit').click();await page.locator('#appClipping').waitFor({state:'visible'});await page.locator('#tabNoticias').click();await page.locator('#tipoPeriodo').selectOption('y');await page.locator('.item').first().waitFor();}
 const a=await open(),b=await open();
 const item=p=>p.locator('.item').filter({hasText:'Pesquisa de teste'});
 const tone=(p,t)=>item(p).locator('[data-v="'+t+'"]');
 assert.equal(await a.locator('#appClipping').isVisible(),false);
 assert.equal(await a.evaluate(()=>window.__clip.todas().length),0);
 assert.equal(await a.locator('#syncBackup').count(),0);assert.equal(await a.locator('#syncForm').isVisible(),true);
 const local=JSON.stringify({over:{alegado:{tom:'Negativo'}},manuais:[],veiculos:{}});
 await a.evaluate(v=>localStorage.setItem('clipping-ascom-revisoes-v1',v),local);
 await a.reload();await a.locator('#syncForm').waitFor();
 assert.equal(await a.evaluate(()=>localStorage.getItem('clipping-ascom-revisoes-v1')),local);
 assert.equal(writes,0);
 await login(a);await login(b);
 assert.equal(await a.locator('#syncIdentidade').innerText(),'admin@example.invalid');
 assert.equal(await a.locator('#tabColeta').isVisible(),true);
 await a.locator('#tabColeta').click();assert.equal(await a.locator('#viewColeta').isVisible(),true);assert.equal(await a.locator('#viewPainel').isVisible(),false);await a.locator('#tabNoticias').click();
 // Filtros acima da listagem, com recolhimento acessível e preservação dos valores.
 const filtrosViewport=a.viewportSize();
 await a.setViewportSize({width:1600,height:900});
 assert.equal(await a.locator('#camposFiltros').isVisible(),true);
 assert.equal(await a.locator('#viewNoticias aside.filters').count(),0);
 assert.equal(await a.locator('#camposFiltros').evaluate(el=>getComputedStyle(el).gridTemplateColumns.split(' ').length),3);
 assert.equal(await a.locator('#fTom').isVisible(),false);
 assert.equal(await a.locator('#fEditorial').isVisible(),false);
 assert.equal(await a.locator('#quickMaterias').isVisible(),true);
 assert.equal(await a.locator('#btnLote').isVisible(),false);
 assert.equal(await a.locator('#btnMultiLote').isVisible(),false);
 assert.ok(await a.locator('#viewNoticias .layout').evaluate(el=>{
   const f=el.querySelector('.filters').getBoundingClientRect(),l=el.querySelector('#lista').getBoundingClientRect();
   return Math.abs(f.width-l.width)<2&&l.top>f.bottom;
 }));
 await a.locator('#fVeic').selectOption('Jornal A');
 assert.equal(await a.locator('.item').count(),1);
 await a.locator('#toggleFiltros').click();
 assert.equal(await a.locator('#camposFiltros').isVisible(),false);
 assert.equal(await a.locator('#toggleFiltros').getAttribute('aria-expanded'),'false');
 assert.match(await a.locator('#resumoFiltros').innerText(),/Jornal A/);
 assert.equal(await a.locator('.item').count(),1);
 await a.locator('#limpar').click();
 assert.doesNotMatch(await a.locator('#resumoFiltros').innerText(),/Jornal A/);
 assert.equal(await a.locator('.item').count(),2);
 await a.locator('#toggleFiltros').click();
 assert.equal(await a.locator('#fVeic').inputValue(),'');
 await a.setViewportSize({width:390,height:800});
 assert.equal(await a.locator('#camposFiltros').evaluate(el=>getComputedStyle(el).gridTemplateColumns.split(' ').length),2);
 assert.ok(await a.locator('#viewNoticias').evaluate(el=>el.scrollWidth<=el.clientWidth+2));
 await a.setViewportSize(filtrosViewport);
 // Atalhos dos indicadores e ações contextuais.
 assert.equal(await a.locator('#btnNew').isVisible(),true);
 assert.equal(await a.locator('#btnBol').isVisible(),true);
 const periodoOriginal=await a.locator('#periodo').inputValue();
 await a.locator('#tabPainel').click();
 assert.equal(await a.locator('.periodbar').isVisible(),false);
 assert.equal(await a.locator('#btnNew').isVisible(),false);
 assert.equal(await a.locator('#btnBol').isVisible(),false);
 await a.locator('[data-kpi="pendente"]').click();
 assert.equal(await a.locator('#fEditorial').inputValue(),'pendente');
 assert.equal(await a.locator('#periodo').inputValue(),periodoOriginal);
 assert.equal(await a.locator('#tabValidacao').getAttribute('aria-selected'),'true');
 assert.equal(await a.locator('#btnNew').isVisible(),false);
 await a.locator('#tabPainel').click();
 // Os rótulos SVG devem manter aproximadamente 12 px visuais em telas distintas.
 const viewportOriginal=a.viewportSize();
 for(const width of [1600,1280,390]){
   await a.setViewportSize({width,height:800});
   await a.waitForFunction(()=>{
     const el=document.querySelector('#evoPanel .trend-chart text');
     if(!el)return false;
     const m=el.getScreenCTM();
     return m&&Math.abs(parseFloat(getComputedStyle(el).fontSize)*Math.hypot(m.a,m.b)-12)<0.5;
   });
 }
 await a.setViewportSize(viewportOriginal);
 assert.equal(await a.locator('#evoPanel .gridline').first().evaluate(el=>getComputedStyle(el).vectorEffect),'non-scaling-stroke');
 assert.equal(await a.locator('#kpis .kpi').count(),3);
 assert.equal(await a.locator('[data-kpi="veiculos"]').count(),0);
 assert.equal(await a.locator('#btnRankingCompleto').count(),0);
 await a.locator('#tabRelatorio').click();
 assert.equal(await a.locator('#relatorioRanking').isVisible(),true);
 await a.locator('#abrirVeiculos').click();
 assert.equal(await a.locator('#veiculosDetalhe').isVisible(),true);
 await a.locator('[data-veic="Jornal A"]').click();
 assert.equal(await a.locator('#fEditorial').inputValue(),'valida');
 assert.equal(await a.locator('#fVeic').inputValue(),'Jornal A');
 assert.equal(await a.locator('.item').count(),1);
 await a.locator('#tabPainel').click();
 await a.locator('[data-kpi="valida"]').click();
 assert.equal(await a.locator('#fEditorial').inputValue(),'valida');
 assert.equal(await a.locator('#fVeic').inputValue(),'');
 assert.equal(await a.locator('#periodo').inputValue(),periodoOriginal);
 assert.equal(await tone(a,'Negativo').getAttribute('aria-pressed'),'false');
 assert.equal(await a.locator('#btnNew').isEnabled(),true);
 await tone(a,'Positivo').click();await a.waitForFunction(()=>window.__clip.todas().some(x=>x.tom==='Positivo'));assert.equal(writes,1);
 await a.clock.fastForward(15000);await a.waitForFunction(()=>document.querySelector('#lista').textContent.includes('Classificada por admin@example.invalid'));
 await item(a).locator('[data-act="historico"]').click();await a.waitForFunction(()=>document.querySelector('#historicoBody').textContent.includes('admin@example.invalid'));assert.match(await a.locator('#historicoBody').innerText(),/Pendente.*Positivo/s);await a.locator('#dlgHistorico [data-close]').click();
 await tone(b,'Negativo').click();await b.waitForFunction(()=>document.querySelector('#syncStatus').textContent.includes('Conflito'));assert.equal(writes,1);
 await b.waitForFunction(()=>window.__clip.todas().some(x=>x.tom==='Positivo'));
 await b.locator('#tabClassificar').click();
 await b.locator('#btnLote').click();
 const tituloFila=await b.locator('#loteBody h4').innerText();
 await b.locator('[data-lote="pular"]').click();assert.match(await b.locator('#loteBody').innerText(),/Fim da fila/);assert.equal(writes,1);
 await b.locator('[data-lote="voltar"]').click();assert.equal(await b.locator('#loteBody h4').innerText(),tituloFila);assert.equal(writes,1);
 await b.locator('[data-lote="Neutro"]').click();await b.waitForFunction(()=>document.querySelector('#loteBody').textContent.includes('Fim da fila'));
 assert.equal(writes,2);await b.locator('[data-lote="fim"]').click();
 await a.clock.fastForward(15000);await a.waitForFunction(()=>window.__clip.todas().some(x=>x.tom==='Neutro'));
 await a.locator('#tabRgi').click();assert.match(await a.locator('#rgiRelatorio').innerText(),/100%/);
 assert.equal(await a.locator('#btnNew').isVisible(),false);
 assert.equal(await a.locator('#btnBol').isVisible(),false);
 const viewer=await open();await login(viewer,'viewer@example.invalid');assert.equal(await tone(viewer,'Negativo').isDisabled(),true);assert.equal(await viewer.locator('#btnNew').isDisabled(),true);assert.equal(await viewer.locator('#tabColeta').isVisible(),false);assert.equal(await viewer.locator('[data-act="historico"]').count(),0);
 unavailable=true;await a.clock.fastForward(15000);await a.waitForFunction(()=>document.querySelector('#syncStatus').textContent.includes('Sem conexão'));assert.equal(await a.locator('#btnRgiCsv').isDisabled(),true);assert.equal(await a.locator('#notice').isVisible(),true);
 unavailable=false;await a.clock.fastForward(15000);await a.waitForFunction(()=>document.querySelector('#syncStatus').textContent.includes('Sincronizado'));assert.equal(await a.locator('#notice').isVisible(),false);
 await a.locator('#tabNoticias').click();
 assert.equal(await a.locator('#btnNew').isVisible(),true);
 assert.equal(await a.locator('#btnBol').isVisible(),true);
 await a.locator('#btnNew').click();
 await a.locator('#nTitulo').fill('Cadastro manual de teste');
 await a.locator('#nVeic').fill('Jornal manual');
 await a.locator('#nData').fill('01112026');
 await a.locator('#nLink').fill('https://example.invalid/manual');
 await a.locator('#nTom').selectOption('Positivo');
 await a.locator('#formNew [type="submit"]').click();
 await a.locator('#dlgNew').waitFor({state:'hidden'});
 await b.clock.fastForward(15000);
 await b.waitForFunction(()=>window.__clip.todas().some(x=>x.manual&&x.titulo==='Cadastro manual de teste'&&x.tom==='Positivo'));
 assert.equal([...rows.values()].filter(r=>r.campos.cadastro_manual).length,1);
 assert.equal([...rows.values()].find(r=>r.campos.cadastro_manual).campos.tom,'Positivo');
 assert.equal(await a.locator('#btnExport').count(),0);assert.equal(await a.locator('#syncAtualizar').count(),0);
 await a.locator('#syncSair').click();await a.locator('#acessoClipping').waitFor({state:'visible'});assert.equal(await a.evaluate(()=>localStorage.getItem('clipping-ascom-revisoes-v1')),local);
 assert.equal(await a.evaluate(()=>window.__clip.todas().length),0);assert.equal(await a.locator('#appClipping').isVisible(),false);
 const remembered=await open();await login(remembered,'admin@example.invalid',true);
 const saved=await remembered.evaluate(()=>JSON.parse(localStorage.getItem(ClippingSync.storageKey)));assert.equal(saved.refresh,'refresh-mock');assert.equal(Object.hasOwn(saved,'password'),false);
 const nPasswords=passwords;await remembered.reload();await remembered.locator('#appClipping').waitFor({state:'visible'});assert.equal(passwords,nPasswords);
 await remembered.evaluate(()=>{const k=ClippingSync.storageKey,v=JSON.parse(localStorage.getItem(k));v.expires=1;localStorage.setItem(k,JSON.stringify(v));});await remembered.reload();await remembered.locator('#appClipping').waitFor({state:'visible'});assert.equal(refreshes,1);assert.equal(passwords,nPasswords);
 await remembered.locator('#syncSair').click();await remembered.locator('#acessoClipping').waitFor({state:'visible'});assert.equal(await remembered.evaluate(()=>localStorage.getItem(ClippingSync.storageKey)),null);
 await remembered.reload();await remembered.locator('#syncForm').waitFor();assert.equal(await remembered.locator('#appClipping').isVisible(),false);
 await login(remembered,'admin@example.invalid',true);revoked=true;await remembered.evaluate(()=>{const k=ClippingSync.storageKey,v=JSON.parse(localStorage.getItem(k));v.expires=1;localStorage.setItem(k,JSON.stringify(v));});await remembered.reload();await remembered.waitForFunction(()=>document.querySelector('#syncLoginStatus').textContent.includes('Sessão expirada'));assert.equal(await remembered.evaluate(()=>localStorage.getItem(ClippingSync.storageKey)),null);
 // As filas separadas limitam cada lote à validação ou à classificação correspondente.
 // Decisões vazias não são salvas e cada atualização usa sua versão individual.
 rows.clear();fixture.push({titulo:'Pendência de teste',veiculo:'Jornal C',data:'2026-11-03',link:'https://example.invalid/pendencia',verificada:false,situacao_editorial:'pendente'});
 const multi=await open();await login(multi);await multi.locator('#tabValidacao').click();
 assert.equal(await multi.locator('#btnMultiLote').isVisible(),true);
 await multi.locator('#btnMultiLote').click();
 assert.equal(await multi.locator('[data-multi-pos]').count(),1);
 assert.equal(await multi.locator('#multiSalvar').isDisabled(),true);
 const nAntes=writes;
 const escolha=(nome)=>multi.locator('.avaliacao-linha').filter({hasText:nome}).locator('select');
 // O cartão recebe foco inicial; O abre a matéria original sem fechar o lote.
 assert.match(await multi.evaluate(()=>document.activeElement.textContent),/Pendência de teste/);
 const original=multi.locator('.avaliacao-linha').first().locator('h4 a');
 assert.equal(await original.getAttribute('target'),'_blank');
 await multi.context().route('https://example.invalid/pendencia',route=>route.fulfill({status:200,contentType:'text/html',body:'<h1>Matéria de teste</h1>'}));
 const novaAba=multi.waitForEvent('popup');await multi.keyboard.press('o');
 const aberta=await novaAba;await aberta.waitForURL('https://example.invalid/pendencia');
 await aberta.close();assert.equal(await multi.locator('#dlgLote').isVisible(),true);
 await multi.locator('.avaliacao-linha').first().focus();
 await multi.keyboard.press('5');assert.equal(await escolha('Pendência de teste').inputValue(),'descartar');
 await multi.keyboard.press('ArrowUp');await multi.keyboard.press('0');
 assert.equal(await escolha('Pendência de teste').inputValue(),'');
 await multi.keyboard.press('4');assert.equal(await escolha('Pendência de teste').inputValue(),'validar');
 await multi.keyboard.press('ArrowUp');await multi.keyboard.press('2');
 assert.equal(await escolha('Pendência de teste').inputValue(),'validar:Neutro');
 assert.match(await multi.locator('#avaliacaoStatus').innerText(),/1 decisão/);
 assert.equal(writes,nAntes);
 await multi.keyboard.press('Control+Enter');
 await multi.waitForFunction(()=>document.querySelector('#loteBody').textContent.includes('Fim da fila'));
 assert.equal(writes,nAntes+1);
 assert.equal([...rows.values()].some(r=>r.campos.tom==='Neutro'&&r.campos.situacao_editorial==='valida'),true);
 assert.equal(await multi.evaluate(()=>window.__clip.todas().find(x=>x.titulo==='Pendência de teste').tom),'Neutro');
 await multi.locator('[data-multi="fechar"]').click();
 await multi.locator('#tabClassificar').click();
 await multi.locator('#btnMultiLote').click();
 assert.equal(await multi.locator('[data-multi-pos]').count(),2);
 const antesClassificacao=writes;
 await multi.locator('.avaliacao-linha').first().focus();
 await multi.keyboard.press('1');assert.equal(await escolha('Extensão de teste').inputValue(),'Positivo');
 assert.match(await multi.evaluate(()=>document.activeElement.textContent),/Pesquisa de teste/);
 assert.match(await multi.locator('#avaliacaoStatus').innerText(),/1 decisão/);
 assert.equal(writes,antesClassificacao);
 await multi.keyboard.press('Control+Enter');
 await multi.waitForFunction(()=>document.querySelector('#loteBody').textContent.includes('Fim da fila'));
 assert.equal(writes,antesClassificacao+1);
 assert([...rows.values()].some(r=>r.campos.tom==='Positivo'));
 assert.equal(await multi.evaluate(()=>window.__clip.todas().find(x=>x.titulo==='Pesquisa de teste').tom),'Pendente');
 await multi.locator('[data-multi="fechar"]').click();
 await multi.locator('#btnMultiLote').click();
 assert.equal(await multi.locator('[data-multi-pos]').count(),1);
 await escolha('Pesquisa de teste').selectOption('Negativo');
 await multi.locator('#dlgLote [data-close]').click();
 assert.equal(writes,antesClassificacao+1);
 // Conflito em uma decisão posterior: as anteriores permanecem confirmadas.
 fixture.push({titulo:'Outra pesquisa de teste',veiculo:'Jornal D',data:'2026-11-04',verificada:true});
 const concorrente=await open();await login(concorrente);await concorrente.locator('#tabClassificar').click();
 await concorrente.locator('#btnMultiLote').click();
 assert.equal(await concorrente.locator('[data-multi-pos]').count(),2);
 const alvo=concorrente.locator('.avaliacao-linha').filter({hasText:'Pesquisa de teste'}).filter({hasNotText:'Outra pesquisa de teste'});
 // A matéria mais recente é gravada primeiro; a segunda foi revisada em outra sessão.
 await concorrente.locator('.avaliacao-linha').filter({hasText:'Outra pesquisa de teste'}).locator('select').selectOption('Positivo');
 await alvo.locator('select').selectOption('Negativo');
 await multi.locator('.item').filter({hasText:'Pesquisa de teste'}).locator('[data-v="Neutro"]').click();
 await multi.waitForFunction(()=>window.__clip.todas().find(x=>x.titulo==='Pesquisa de teste').tom==='Neutro');
 const antesConflito=writes;
 await concorrente.locator('#multiSalvar').click();
 await concorrente.waitForFunction(()=>document.querySelector('#avaliacaoStatus').textContent.includes('As escolhas restantes'));
 assert.equal(await concorrente.locator('#dlgLote').isVisible(),true);
 assert.equal(await alvo.locator('select').inputValue(),'Negativo');
 assert.equal(await concorrente.locator('#multiSalvar').isDisabled(),true);
 await concorrente.locator('#dlgLote [data-close]').click();
 assert.equal(writes,antesConflito+1);
 assert.equal(await concorrente.evaluate(()=>window.__clip.todas().find(x=>x.titulo==='Pesquisa de teste').tom),'Neutro');
 assert.equal(await concorrente.evaluate(()=>window.__clip.todas().find(x=>x.titulo==='Outra pesquisa de teste').tom),'Positivo');
 assert.deepEqual(errors,[]);console.log('OK: modo compartilhado, conflito, lote, RGI, visualizador, falha de rede e preservação do backup local (API simulada).');
 }finally{if(browser)await browser.close();server.close();}})().catch(e=>{console.error(e);process.exitCode=1;});
