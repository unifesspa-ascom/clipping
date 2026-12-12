const { chromium }=require('playwright');
const assert=require('node:assert/strict'),fs=require('node:fs'),http=require('node:http');
const server=http.createServer((req,res)=>{res.setHeader('Content-Type','text/html; charset=utf-8');res.end(fs.readFileSync('piloto/index.html'));});
(async()=>{let browser;await new Promise(r=>server.listen(0,'127.0.0.1',r));
try{
 browser=await chromium.launch({headless:true});
 let row=null;
 const mock=async route=>{
   const req=route.request(),u=new URL(req.url()),method=req.method(),body=req.postDataJSON();
   const headers={'access-control-allow-origin':'*','access-control-allow-methods':'GET,POST,PATCH,OPTIONS','access-control-allow-headers':'*'};
   const send=(status,data)=>route.fulfill({status,headers,contentType:'application/json',body:JSON.stringify(data)});
   if(method==='OPTIONS')return route.fulfill({status:204,headers});
   if(u.pathname.endsWith('/token'))return send(200,{access_token:body.email==='externo@example.invalid'?'externo':'editor'});
   if(u.pathname.endsWith('/logout'))return route.fulfill({status:204,headers});
   if(u.pathname.endsWith('/clipping_membros'))return send(200,req.headers().authorization==='Bearer externo'?[]:[{perfil:'administrador'}]);
   if(u.pathname.endsWith('/clipping_revisoes')){
     if(method==='GET')return send(200,row?[row]:[]);
     if(method==='POST'&&row)return send(409,{});
     if(method==='PATCH'&&u.searchParams.get('versao')!=='eq.'+row?.versao)return send(200,[]);
     row={noticia_id:'piloto_sync_2026',campos:body.campos,versao:method==='POST'?1:body.versao,atualizado_em:new Date().toISOString()};
     return send(200,[row]);
   }
   return send(404,{});
 };
 const url='http://127.0.0.1:'+server.address().port+'/';
 async function abrir(email){const page=await browser.newPage();await page.route('https://lmsnjvyegdfoexzqlyhk.supabase.co/**',mock);await page.goto(url);await page.locator('#email').fill(email);await page.locator('#senha').fill('senha-ficticia');await page.locator('#entrar').click();return page;}
 const a=await abrir('teste@example.invalid'),b=await abrir('teste@example.invalid');
 await a.locator('#painel').waitFor();await b.locator('#painel').waitFor();
 assert.equal(await a.locator('#senha').inputValue(),'');
 await a.locator('[data-tom="Positivo"]').click();
 await a.waitForFunction(()=>document.querySelector('#estado').textContent==='Tom: Positivo');
 await b.waitForFunction(()=>document.querySelector('#estado').textContent==='Tom: Positivo',{},{timeout:10000});
 await b.locator('[data-tom="Neutro"]').click();
 await b.waitForFunction(()=>document.querySelector('#estado').textContent==='Tom: Neutro');
 assert.equal(row.versao,2);
 await a.locator('#atualizar').click();
 await a.waitForFunction(()=>document.querySelector('#estado').textContent==='Tom: Neutro');
 const c=await abrir('externo@example.invalid');await c.waitForFunction(()=>document.querySelector('#mensagem').textContent.includes('Não foi possível entrar'));
 assert.equal(await c.locator('#painel').isVisible(),false);
 await a.locator('#sair').click();await a.locator('#login').waitFor();
 assert.equal(await a.locator('#painel').isVisible(),false);
 console.log('OK: login, autorização, atualização entre sessões, versão, logout; API simulada.');
}finally{if(browser)await browser.close();server.close();}})().catch(e=>{console.error(e);process.exitCode=1;});
