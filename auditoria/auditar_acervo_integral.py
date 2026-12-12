"""Auditoria integral dos metadados/cache e leitura de candidatas no WordPress.
Somente diagnóstico. Nenhuma exclusão automática, nenhuma mutação em dados/."""
import collections, concurrent.futures, json, sys, re, urllib.parse
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import coletar as c
from retrospectiva_sete_portais import obter, chave, DOMINIOS, INICIO, FIM
from auxiliar_trafilatura import AcessoIndisponivel

def auditar(r, cache):
    url=r.get("link",""); st=c.situacao_editorial(r)
    l=cache.get(url) or cache.get(c.limpar_url(url)) or {}
    escopo=c.motivo_nao_jornalistico(r) or c.motivo_mencao_incidental(r) or ("rede_social" if c.eh_rede_social(url) else "")
    metadados=c.cita(c.norm(r.get("titulo","")+" "+r.get("resumo","")))
    corpo=bool(l.get("ok") and l.get("corpo_confirmado"))
    if escopo: classe="tipo_fora_escopo"
    elif corpo and l.get("m") and not l.get("bio"): classe="cache_mencao_corpo"
    elif corpo and not l.get("m") and not l.get("margem") and not metadados: classe="cache_sem_mencao"
    elif corpo and l.get("bio"): classe="cache_bio_autor"
    elif metadados: classe="mencao_metadados"
    else: classe="inconclusivo"
    return {"id":c.id_da_pagina(r["titulo"],r["veiculo"]),"url":url,"titulo":r["titulo"],"data":r["data"],"veiculo":r["veiculo"],"situacao":st,"motivo":r.get("motivo",""),"descarte_auditado":bool(r.get("descarte_auditado")),"evidencia":classe,"regra_escopo":escopo,"cache_versao":l.get("v"),"cache_atual":l.get("v")==c.CACHE_VERSAO,"cache_mencoes":l.get("m"),"cache_corpo":corpo,"trecho":str(l.get("ini") or r.get("resumo") or "")[:240]}

def ler_portal(dom, candidatas, base):
    fila={chave(x["url"]):x for x in candidatas if x["dominio"]==dom}
    host=urllib.parse.urlsplit(next((r["link"] for r in base if c.dominio_de(r.get("link",""))==dom),"https://"+dom)).netloc
    achados={}; avisos=[]
    for termo in c.TERMOS_BASE:
        for pagina in range(1,7):
            params={"search":termo,"after":INICIO+"T00:00:00","before":FIM+"T23:59:59","per_page":20,"page":pagina,"orderby":"date","order":"desc","_fields":"id,link,title,date,content"}
            try:
                data,h=obter("https://"+host+"/wp-json/wp/v2/posts?"+urllib.parse.urlencode(params),dom)
                if not isinstance(data,list): raise ValueError("estrutura")
                for x in data:
                    k=chave(x.get("link"))
                    if k not in fila or k in achados: continue
                    r=fila[k]; conteudo=x.get("content",{}); bruto=conteudo.get("rendered","")
                    texto=c.limpar_resumo(bruto,1000000)
                    normal=c.norm(texto); n=c.mencoes(normal)
                    titulo=c.limpar_resumo(x.get("title",{}).get("rendered",""),500)
                    legivel=bool(not conteudo.get("protected") and len(normal)>=180 and c.norm(titulo)==c.norm(r["titulo"]) and c.data_api(x.get("date"))==r["data"])
                    classe="mencao_corpo" if legivel and n and not c.mencao_so_na_bio(normal) else "bio_autor" if legivel and n else "sem_mencao_corpo" if legivel and not c.cita(c.norm(titulo)) else "inconclusivo"
                    achados[k]={**r,"evidencia":classe,"mencoes":n,"caracteres":len(texto),"trecho":c.limpar_resumo(c.trecho_da_mencao(texto),240) if n else ""}
                paginas=h.get("X-WP-TotalPages")
                if (paginas is not None and pagina>=int(paginas)) or len(data)<20: break
            except Exception as e:
                avisos.append({"termo":termo,"pagina":pagina,"erro":str(e) if isinstance(e,AcessoIndisponivel) else type(e).__name__,"http":getattr(e,"code",None)})
                break
        if avisos and (avisos[-1].get("http") in (401,403,429,503) or avisos[-1]["erro"].startswith("robots")): break
    itens=[achados.get(k,{**r,"evidencia":"inconclusivo","mencoes":None,"trecho":""}) for k,r in fila.items()]
    return {"dominio":dom,"avisos":avisos,"itens":itens,"resumo":dict(collections.Counter(x["evidencia"] for x in itens))}

def main():
    path=ROOT/"dados/clipping.json"; antes=path.read_bytes(); base=json.loads(antes)
    cache=c.carregar_cache()
    audit=[auditar(r,cache) for r in base]
    resumo={}
    for st in ("valida","pendente","institucional","descartada"):
        resumo[st]=dict(collections.Counter(x["evidencia"] for x in audit if x["situacao"]==st))
    print("AUDITORIA_RESUMO",json.dumps(resumo,ensure_ascii=False),flush=True)
    for x in audit:
        if x["situacao"] in ("institucional","descartada") or x["evidencia"] in ("cache_sem_mencao","cache_bio_autor","tipo_fora_escopo"):
            print("AUDITORIA_ITEM",json.dumps({k:v for k,v in x.items() if k!="trecho"},ensure_ascii=False),flush=True)
    Path("auditoria-acervo.json").write_text(json.dumps({"total":len(base),"cache_registros":len(cache),"resumo":resumo,"itens":audit},ensure_ascii=False,indent=2),encoding="utf-8")
    candidatas=json.loads((ROOT/"auditoria/candidatas-retrospectiva-sete-portais.json").read_text())["candidatas"]
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        portais=[]
        for x in pool.map(lambda dom:ler_portal(dom,candidatas,base),DOMINIOS):
            portais.append(x)
            print("TRIAGEM_PORTAL",json.dumps(x,ensure_ascii=False),flush=True)
    Path("triagem-retrospectiva.json").write_text(json.dumps(portais,ensure_ascii=False,indent=2),encoding="utf-8")
    assert path.read_bytes()==antes
if __name__=="__main__":main()
