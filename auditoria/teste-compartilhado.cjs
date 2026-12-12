const {chromium}=require('playwright');
const assert=require('node:assert/strict'),fs=require('node:fs'),http=require('node:http');
const fixture=[{titulo:'Pesquisa de teste',veiculo:'Jornal A',data:'2026-11-01',verificada:true},{titulo:'Extensão de teste',veiculo:'Jornal B',data:'2026-11-02',verificada:true}];
const server=http.createServer((req,res)=>{
 if(req.url==='/'){res.setHeader('Content-Type','text/html; charset=utf-8');res.end(fs.readFileSync('index.html'));}
 else if(req.url==='/clipping-sync.js'){res.setHeader('Content-Type','application/javascript');res.end(fs.readFileSync('clipping-sync.js'));}
 else if(req.url==='/dados/clipping.json')res.end(JSON.stringify(fixture));
 else if(req.url==='/dados/revisoes.json')res.end(JSON.stringify({over:{},manuais:[],veiculos:{}}));
 else if(req.url.startsWith('/dados/'))res.end('{}');else{res.statusCode=404;res.end();}
});
(async()=>{let browser;await new Promise(r=>server.listen(0,'127.0.0.1',r));try{
 browser=await chromium.launch({headless:true});const rows=new Map(),errors=[];
 let writes=0,unavailable=false;
 const mock=async route=>{
 const req=route.request(),u=new URL(req.url()),method=req.method(),body=req.postDataJSON(),role=req.headers().authorization;
 const headers={'access-control-allow-origin':'*','access-control-allow-methods':'GET,POST,PATCH,OPTIONS','access-control-allow-headers':'*'};
 const send=(status,data)=>route.fulfill({status,headers,contentType:'application/json',body:JSON.stringify(data)});
 if(method==='OPTIONS')return route.fulfill({status:204,headers});
 if(u.pathname.endsWith('/token'))return send(200,{access_token:body.email?.startsWith('viewer')?'viewer':'admin',refresh_token:'refresh-mock',expires_in:3600});
 if(u.pathname.endsWith('/logout'))return route.fulfill({status:204,headers});
 if(unavailable)return send(503,{});
 if(u.pathname.endsWith('/clipping_membros'))return send(200,[{perfil:role==='Bearer viewer'?'visualizador':'administrador'}]);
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
 async function open(){const page=await browser.newPage({acceptDownloads:true});page.on('pageerror',e=>errors.push(e.message));page.on('dialog',d=>d.accept());await page.route('https://lmsnjvyegdfoexzqlyhk.supabase.co/**',mock);await page.goto('http://127.0.0.1:'+server.address().port+'/');await page.locator('#anoPeriodo option').first().waitFor({state:'attached'});return page;}
 async function login(page,email='admin@example.invalid'){await page.locator('#syncEntrar').click();await page.locator('#syncEmail').fill(email);await page.locator('#syncSenha').fill('senha-ficticia');await page.locator('#syncSubmit').click();await page.locator('#appClipping').waitFor({state:'visible'});await page.locator('#tipoPeriodo').selectOption('y');await page.locator('#tabNoticias').click();await page.locator('.item').first().waitFor();}
 const a=await open(),b=await open();
 const item=p=>p.locator('.item').filter({hasText:'Pesquisa de teste'});
 const tone=(p,t)=>item(p).locator('[data-v="'+t+'"]');
 assert.equal(await a.locator('#appClipping').isVisible(),false);
 assert.equal(await a.evaluate(()=>window.__clip.todas().length),0);
 assert.equal(await a.locator('#syncBackup').isVisible(),true);
 const local=JSON.stringify({over:{alegado:{tom:'Negativo'}},manuais:[],veiculos:{}});
 await a.evaluate(v=>localStorage.setItem('clipping-ascom-revisoes-v1',v),local);
 await a.reload();await a.locator('#syncEntrar').waitFor();
 const download=a.waitForEvent('download');await a.locator('#syncBackup').click();
 assert.equal(JSON.stringify(JSON.parse(fs.readFileSync(await (await download).path(),'utf8'))),local);
 assert.equal(writes,0);
 await login(a);await login(b);
 assert.equal(await tone(a,'Negativo').getAttribute('aria-pressed'),'false');
 assert.equal(await a.locator('#btnNew').isEnabled(),true);
 await tone(a,'Positivo').click();await a.waitForFunction(()=>window.__clip.todas().some(x=>x.tom==='Positivo'));assert.equal(writes,1);
 await tone(b,'Negativo').click();await b.waitForFunction(()=>document.querySelector('#syncStatus').textContent.includes('Conflito'));assert.equal(writes,1);
 await b.waitForFunction(()=>window.__clip.todas().some(x=>x.tom==='Positivo'));
 await b.locator('#btnLote').click();await b.locator('[data-lote="Neutro"]').click();await b.waitForFunction(()=>document.querySelector('#loteBody').textContent.includes('Fim da fila'));
 assert.equal(writes,2);await b.locator('[data-lote="fim"]').click();
 await a.locator('#syncAtualizar').click();await a.waitForFunction(()=>window.__clip.todas().some(x=>x.tom==='Neutro'));
 await a.locator('#tabRelatorio').click();assert.match(await a.locator('#rgiRelatorio').innerText(),/100%/);
 const viewer=await open();await login(viewer,'viewer@example.invalid');assert.equal(await tone(viewer,'Negativo').isDisabled(),true);assert.equal(await viewer.locator('#btnNew').isDisabled(),true);
 unavailable=true;await a.locator('#syncAtualizar').click();await a.waitForFunction(()=>document.querySelector('#syncStatus').textContent.includes('Sem conexão'));assert.equal(await a.locator('#btnRgiCsv').isDisabled(),true);
 unavailable=false;await a.locator('#syncAtualizar').click();await a.waitForFunction(()=>document.querySelector('#syncStatus').textContent.includes('Sincronizado'));
 await a.locator('#btnNew').click();
 await a.locator('#nTitulo').fill('Cadastro manual de teste');
 await a.locator('#nVeic').fill('Jornal manual');
 await a.locator('#nData').fill('01112026');
 await a.locator('#nLink').fill('https://example.invalid/manual');
 await a.locator('#nTom').selectOption('Positivo');
 await a.locator('#formNew [type="submit"]').click();
 await a.locator('#dlgNew').waitFor({state:'hidden'});
 await b.locator('#syncAtualizar').click();
 await b.waitForFunction(()=>window.__clip.todas().some(x=>x.manual&&x.titulo==='Cadastro manual de teste'&&x.tom==='Positivo'));
 assert.equal([...rows.values()].filter(r=>r.campos.cadastro_manual).length,1);
 const manualExport=a.waitForEvent('download');await a.locator('#btnExport').click();
 const manualData=JSON.parse(fs.readFileSync(await (await manualExport).path(),'utf8'));
 assert.equal(manualData.manuais.find(m=>m.titulo==='Cadastro manual de teste').tom,'Positivo');
 assert.equal(Object.values(manualData.over).some(m=>m.cadastro_manual),false);
 await a.locator('#syncSair').click();await a.locator('#acessoClipping').waitFor({state:'visible'});assert.equal(await a.evaluate(()=>localStorage.getItem('clipping-ascom-revisoes-v1')),local);
 assert.equal(await a.evaluate(()=>window.__clip.todas().length),0);assert.equal(await a.locator('#appClipping').isVisible(),false);
 assert.deepEqual(errors,[]);console.log('OK: modo compartilhado, conflito, lote, RGI, visualizador, falha de rede e preservação do backup local (API simulada).');
 }finally{if(browser)await browser.close();server.close();}})().catch(e=>{console.error(e);process.exitCode=1;});
