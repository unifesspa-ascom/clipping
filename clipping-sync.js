/* Cliente de revisões compartilhadas. Chave publicável; autorização no PostgreSQL/RLS. */
(function(){
'use strict';
const api="https://lmsnjvyegdfoexzqlyhk.supabase.co",key="sb_publishable_P_F4Afdmz3MyhbW1qqCEEA_Z61werFz";
const safe=id=>typeof id==='string'&&/^[a-zA-Z0-9_-]{1,100}$/.test(id)&&!['__proto__','prototype','constructor','piloto_sync_2026'].includes(id);
const STORAGE='clipping-ascom-auth-lmsnjvyegdfoexzqlyhk-v1';
function stored(){try{const v=JSON.parse(localStorage.getItem(STORAGE)||'null');return v&&typeof v.id==='string'&&typeof v.token==='string'&&v.token&&typeof v.refresh==='string'&&v.refresh&&Number.isFinite(v.expires)?v:null;}catch(e){return null;}}
const locked=fn=>navigator.locks?.request?navigator.locks.request(STORAGE,fn):fn();
class ClippingSync{
 constructor(){this.token='';this.refresh='';this.expires=0;this.perfil='';this.rows=Object.create(null);this.autoria=Object.create(null);this.email='';this.persistId='';this.fechamentos=[];this.fechamentosOk=false;}
 reset(){this.token='';this.refresh='';this.expires=0;this.perfil='';this.rows=Object.create(null);this.autoria=Object.create(null);this.email='';this.persistId='';this.fechamentos=[];this.fechamentosOk=false;}
 clear(){try{if(this.persistId&&stored()?.id===this.persistId)localStorage.removeItem(STORAGE);}catch(e){}this.reset();}
 remember(){if(!this.persistId)return;try{localStorage.setItem(STORAGE,JSON.stringify({id:this.persistId,token:this.token,refresh:this.refresh,expires:this.expires}));}catch(e){this.persistId='';}}
 adopt(v){this.persistId=v.id;this.token=v.token;this.refresh=v.refresh;this.expires=v.expires;try{const p=this.token.split('.')[1];const claims=JSON.parse(new TextDecoder().decode(Uint8Array.from(atob(p.replace(/-/g,'+').replace(/_/g,'/')),c=>c.charCodeAt(0))));this.email=typeof claims.email==='string'?claims.email:'';}catch(e){/* Identificação apenas visual; autorização permanece no servidor. */}}
 checkStored(){if(!this.persistId)return;const v=stored();if(!v||v.id!==this.persistId){this.reset();throw Object.assign(Error('Sessão encerrada neste navegador'),{status:401});}this.adopt(v);}
 async restore(){const v=stored();if(!v||!navigator.locks?.request)return false;this.adopt(v);try{await this.load();return true;}catch(e){if([400,401,403].includes(e.status))this.clear();else this.reset();throw e;}}
 async request(path,options={}){
  if(options.auth!==false){this.checkStored();if(this.token&&this.expires<Date.now()+30000)await this.renew();}
  const headers={apikey:key,'Content-Type':'application/json',...options.headers};
  if(options.auth!==false&&this.token)headers.Authorization='Bearer '+this.token;
  const r=await fetch(api+path,{method:options.method||'GET',headers,body:options.body===undefined?undefined:JSON.stringify(options.body),cache:'no-store',credentials:'omit',redirect:'error',signal:AbortSignal.timeout(20000)});
  if(!r.ok){const e=new Error('Falha na comunicação com o banco');e.status=r.status;throw e;}
  return r.status===204?null:r.json();
 }
 session(res){if(!res?.access_token||!res.refresh_token)throw Error('Sessão inválida');this.token=res.access_token;this.refresh=res.refresh_token;this.expires=Date.now()+Number(res.expires_in||3600)*1000;this.email=res.user?.email||this.email;}
 async renew(){return locked(async()=>{this.checkStored();if(this.expires>=Date.now()+30000)return;if(!this.refresh)throw Object.assign(Error('Sessão expirada'),{status:401});try{this.session(await this.request('/auth/v1/token?grant_type=refresh_token',{auth:false,method:'POST',body:{refresh_token:this.refresh}}));this.remember();}catch(e){if([400,401,403].includes(e.status)){this.clear();e.status=401;}throw e;}});}
 async login(email,password,persist=false){this.clear();try{this.session(await this.request('/auth/v1/token?grant_type=password',{auth:false,method:'POST',body:{email,password}}));await this.load();this.email=email;await locked(async()=>{if(persist&&navigator.locks?.request){this.persistId=crypto.randomUUID();this.remember();}else{try{localStorage.removeItem(STORAGE);}catch(e){}}});}catch(e){this.clear();throw e;}}
 async logout(){try{if(this.token)await this.request('/auth/v1/logout?scope=local',{method:'POST'});}finally{await locked(async()=>this.clear());}}
 async load(){
  const m=await this.request('/rest/v1/clipping_membros?select=perfil&ativo=eq.true');if(!Array.isArray(m)||m.length!==1||!['administrador','editor','visualizador'].includes(m[0].perfil))throw Object.assign(Error('Sem autorização'),{status:403});
  const rows=Object.create(null);let after='';
  while(true){const page=await this.request('/rest/v1/clipping_revisoes?select=noticia_id,campos,versao,atualizado_em&order=noticia_id.asc&limit=500'+(after?'&noticia_id=gt.'+encodeURIComponent(after):''));
   if(!Array.isArray(page))throw Error('Resposta inválida');if(!page.length)break;
   for(const row of page)if(safe(row.noticia_id))rows[row.noticia_id]=row;
   const last=page[page.length-1].noticia_id;if(last===after||typeof last!=='string')throw Error('Paginação inválida');after=last;
  }
  const autoria=Object.create(null);try{let offset=0;while(true){const page=await this.request('/rest/v1/rpc/clipping_autoria?order=noticia_id.asc&limit=500&offset='+offset);if(!Array.isArray(page)||!page.length)break;let added=0;for(const a of page)if(safe(a.noticia_id)){if(!Object.hasOwn(autoria,a.noticia_id))added++;autoria[a.noticia_id]=a;}if(!added||page.length<500)break;offset+=page.length;}}catch(e){/* Metadados opcionais não bloqueiam a edição. */}
  let fechamentos=[],fechamentosOk=false;
  try{const lista=await this.request('/rest/v1/clipping_rgi_fechamentos?select=ano,versao,encerrado_em,registrado_em,motivo,dados,campos&order=ano.asc,versao.desc');
   if(!Array.isArray(lista)||lista.some(r=>!Number.isInteger(r.ano)||!Number.isInteger(r.versao)||!r.dados||!Array.isArray(r.campos)||r.campos.length!==10))throw Error('Fechamentos inválidos');
   fechamentos=lista;fechamentosOk=true;
  }catch(e){/* Falha isolada: não impede operação editorial; RGI nunca recai no cálculo vivo. */}
  const mudouRgi=this.fechamentosOk!==fechamentosOk||JSON.stringify(this.fechamentos)!==JSON.stringify(fechamentos);
  this.fechamentos=fechamentos;this.fechamentosOk=fechamentosOk;
  this.perfil=m[0].perfil;const changed=mudouRgi||JSON.stringify(this.rows)!==JSON.stringify(rows)||JSON.stringify(this.autoria)!==JSON.stringify(autoria);this.rows=rows;this.autoria=autoria;return changed;
 }
 async fecharRgi(payload){
  if(this.perfil!=='administrador'||!this.fechamentosOk||!this.token)throw Object.assign(Error('Sem autorização'),{status:403});
  const rows=await this.request('/rest/v1/clipping_rgi_fechamentos',{method:'POST',headers:{Prefer:'return=representation'},body:payload});
  if(!Array.isArray(rows)||rows.length!==1||rows[0].ano!==payload.ano||rows[0].versao!==payload.versao)throw Error('Fechamento não confirmado');
  await this.load();
  if(!this.fechamentosOk||!this.fechamentos.some(r=>r.ano===payload.ano&&r.versao===payload.versao))throw Error('Fechamento não confirmado na leitura');
 }
 version(id){return this.rows[id]?.versao||0;}
 canEdit(){return ['administrador','editor'].includes(this.perfil);}
 async save(id,patch,expected){
  if(!safe(id)||!this.canEdit()||!this.token)throw Object.assign(Error('Sem autorização'),{status:403});
  const old=this.rows[id],version=this.version(id);
  if(version!==expected)throw Object.assign(Error('Versão desatualizada'),{status:409});
  const campos={...(old?.campos||{}),...patch};
  const rows=version?await this.request('/rest/v1/clipping_revisoes?noticia_id=eq.'+encodeURIComponent(id)+'&versao=eq.'+version,{method:'PATCH',headers:{Prefer:'return=representation'},body:{campos,versao:version+1}}):await this.request('/rest/v1/clipping_revisoes',{method:'POST',headers:{Prefer:'return=representation'},body:{noticia_id:id,campos}});
  if(!Array.isArray(rows)||rows.length!==1||rows[0].noticia_id!==id||rows[0].versao!==version+1)throw Object.assign(Error('Conflito de revisão'),{status:409});
  this.rows[id]=rows[0];return rows[0];
 }
}
ClippingSync.storageKey=STORAGE;
window.ClippingSync=ClippingSync;
})();