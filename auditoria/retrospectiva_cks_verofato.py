"""Retrospectiva regional de 2026, exclusivamente diagnóstica."""
import concurrent.futures
import json
import sys
import time
import urllib.error
import urllib.parse
from pathlib import Path
from datetime import datetime, timezone
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import coletar as c
from auxiliar_trafilatura import robots_permite, ROBOTS, origem, UA, OPENER, AcessoIndisponivel
DOMINIOS = ("cksonline.com.br","ver-o-fato.com.br")
INICIO, FIM = "2026-01-01", "2026-12-12"
MAX_PAGINAS = 6
POR_PAGINA = 20

def chave(url):
    url = c.limpar_url(url)
    if not url: return None
    p = urllib.parse.urlsplit(url)
    return (c.dominio_de(url), p.path, tuple(sorted(urllib.parse.parse_qsl(p.query))))

def obter(url, dom):
    for _ in range(4):
        if c.dominio_de(url) != dom: raise AcessoIndisponivel("redirecionamento_externo")
        if not robots_permite(url): raise AcessoIndisponivel("robots_nao_autorizado_ou_indisponivel")
        regra = ROBOTS[origem(url)]
        atraso = regra.crawl_delay(UA) if not isinstance(regra, bool) else None
        if atraso and atraso > 10: raise AcessoIndisponivel("crawl_delay_superior_ao_orcamento")
        time.sleep(max(2, atraso or 0))
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "identity"})
        try:
            with OPENER.open(req, timeout=15) as r:
                bruto = r.read(2*1024*1024+1)
                if len(bruto)>2*1024*1024: raise AcessoIndisponivel("tamanho_excedido")
                return json.loads(bruto), r.headers
        except urllib.error.HTTPError as e:
            if e.code in (301,302,303,307,308) and e.headers.get("Location"):
                url=urllib.parse.urljoin(url,e.headers["Location"])
                continue
            raise
    raise AcessoIndisponivel("redirecionamentos_excedidos")

def portal(dom, base):
    regs = [r for r in base if c.dominio_de(r.get("link","")) == dom]
    host = urllib.parse.urlsplit(regs[0]["link"]).netloc if regs else dom
    nome = c.LOCAIS_WORDPRESS.get("https://"+dom, dom)
    urls = {chave(r.get("link")): r for r in base if r.get("link")}
    titulos = {c.norm(r["titulo"]):r for r in regs}
    achados = {}
    consultas = []
    bloqueado = False
    for termo in c.TERMOS_BASE:
        info = {"termo":termo,"paginas":0,"total_informado":None,"concluida":False,"retornos":0}
        vistos = set()
        if bloqueado:
            info["erro"]="dominio_suspenso"
            consultas.append(info)
            continue
        for pagina in range(1,MAX_PAGINAS+1):
            params = {"search":termo,"after":INICIO+"T00:00:00","before":FIM+"T23:59:59","per_page":POR_PAGINA,"page":pagina,"orderby":"date","order":"desc","_fields":"id,link,title,date,excerpt,content"}
            try:
                dados,h=obter("https://"+host+"/wp-json/wp/v2/posts?"+urllib.parse.urlencode(params),dom)
                if not isinstance(dados,list): raise ValueError("estrutura inesperada")
                total=h.get("X-WP-Total"); paginas=h.get("X-WP-TotalPages")
                if total is not None: info["total_informado"]=int(total)
                info["paginas"]+=1; info["retornos"]+=len(dados)
                novos=0
                for x in dados:
                    if not isinstance(x,dict): raise ValueError("item inesperado")
                    url=c.limpar_url(x.get("link")); data=c.data_api(x.get("date")); titulo=c.limpar_resumo(str(x.get("title",{}).get("rendered","")),500)
                    k=chave(url)
                    if not k or k[0]!=dom or not titulo or not INICIO<=data<=FIM:
                        info["invalidos_ou_fora_periodo"]=info.get("invalidos_ou_fora_periodo",0)+1
                        continue
                    if k in vistos: continue
                    vistos.add(k); novos+=1
                    if k in achados:
                        if termo not in achados[k]["termos_busca"]: achados[k]["termos_busca"].append(termo)
                        continue
                    reg={"titulo":titulo,"veiculo":nome,"dominio":dom,"link":url,"data":data}
                    escopo=bool(c.eh_proprio(reg) or c.eh_rede_social(url) or not c.eh_materia(url) or c.motivo_nao_jornalistico(reg))
                    simil=titulos.get(c.norm(titulo))
                    conteudo=x.get("content",{})
                    texto=c.limpar_resumo(conteudo.get("rendered",""),1000000)
                    normal=c.norm(texto)
                    n=c.mencoes(normal)
                    legivel=bool(not conteudo.get("protected") and len(normal)>=180)
                    evidencia="mencao_corpo" if legivel and n and not c.mencao_so_na_bio(normal) else "bio_autor" if legivel and n else "sem_mencao_corpo" if legivel and not c.cita(c.norm(titulo)) else "inconclusivo"
                    achados[k]={"url":url,"titulo":titulo,"data":data,"termos_busca":[termo],"ja_no_acervo":k in urls,"titulo_igual_no_dominio":simil.get("link") if simil else None,"fora_escopo_indicativo":escopo,"evidencia":evidencia,"mencoes":n,"trecho":c.limpar_resumo(c.trecho_da_mencao(texto),240) if n else "","mencao_titulo_ou_excerpt":c.cita(c.norm(titulo+" "+c.limpar_resumo(str(x.get("excerpt",{}).get("rendered","")),2000)))}
                if dados and not novos:
                    info["erro"]="pagina_repetida_ou_sem_itens_elegiveis"; break
                if paginas is not None and pagina>=int(paginas):
                    info["concluida"]=True; break
                if not dados or len(dados)<POR_PAGINA:
                    info["concluida"]=True; break
            except urllib.error.HTTPError as e:
                info["erro"]="HTTP "+str(e.code)
                if e.code in (401,403,429,503): bloqueado=True
                break
            except Exception as e:
                info["erro"]=str(e) if isinstance(e,AcessoIndisponivel) else type(e).__name__
                if isinstance(e,AcessoIndisponivel): bloqueado=True
                break
        if not info["concluida"] and "erro" not in info: info["erro"]="limite_paginas"
        consultas.append(info)
    itens=list(achados.values())
    return {"dominio":dom,"registros_base":len(regs),"consultas":consultas,"total_unico":len(itens),"existentes":sum(x["ja_no_acervo"] for x in itens),"candidatas":[x for x in itens if not x["ja_no_acervo"]],"fora_escopo":sum(x["fora_escopo_indicativo"] for x in itens)}

def main():
    arquivo=ROOT/"dados/clipping.json"; original=arquivo.read_bytes(); base=json.loads(original)
    resultados=[]
    # Limite de 3 domínios simultâneos; cada domínio é consultado serialmente.
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        for item in pool.map(lambda dom:portal(dom,base),DOMINIOS):
            resultados.append(item)
            print("RETRO_PORTAL",json.dumps(item,ensure_ascii=False),flush=True)
    assert arquivo.read_bytes()==original
    rel={"gerado_em":datetime.now(timezone.utc).isoformat(),"inicio":INICIO,"fim":FIM,"base_registros":len(base),"portais":resultados,"nota":"Resultados da API WordPress; ausência de resultados não prova cobertura integral. Candidatas não validadas; sem alteração do acervo ou Supabase. Não persiste conteúdo integral."}
    Path("retrospectiva-cks-verofato.json").write_text(json.dumps(rel,ensure_ascii=False,indent=2),encoding="utf-8")
if __name__=="__main__": main()
