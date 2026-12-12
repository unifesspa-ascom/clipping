"""Releitura dos registros da base, por domínio, sem modificar acervo.
Respeita robots.txt; pausa por domínio; sem reintentar bloqueios."""
import collections, concurrent.futures, json, sys
from pathlib import Path
from datetime import datetime, timezone
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import coletar as c
from auxiliar_trafilatura import baixar_pagina, AcessoIndisponivel, DOMINIOS_BLOQUEADOS
import trafilatura

def revisar(r):
    url=r.get("link",""); dom=c.dominio_de(url)
    item={"id":c.id_da_pagina(r["titulo"],r["veiculo"]),"url":url,"titulo":r["titulo"],"veiculo":r["veiculo"],"data":r["data"],"situacao":c.situacao_editorial(r),"motivo_original":r.get("motivo","")}
    tipo=c.motivo_nao_jornalistico(r) or c.motivo_mencao_incidental(r) or ("rede_social" if c.eh_rede_social(url) else "")
    if tipo:
        return dict(item,evidencia="tipo_fora_escopo",motivo_tipo=tipo)
    if not c.limpar_url(url) or dom=="news.google.com" or not c.eh_materia(url):
        return dict(item,evidencia="url_nao_elegivel")
    try:
        bruto, final=baixar_pagina(url)
        try: html=bruto.decode("utf-8")
        except UnicodeDecodeError: html=bruto.decode("latin-1")
        principal,estrutura=c.extrair_editorial(html)
        n1=c.mencoes(c.norm(principal))
        texto=trafilatura.extract(bruto,url=final,favor_precision=True,include_comments=False,include_tables=False) or ""
        n2=c.mencoes(c.norm(texto))
        titulo_ok=c.leu_de_verdade(r["titulo"],c.norm(principal)) and c.leu_de_verdade(r["titulo"],c.norm(texto))
        bio1=c.mencao_so_na_bio(c.norm(principal));bio2=c.mencao_so_na_bio(c.norm(texto))
        metadados=c.cita(c.norm(r["titulo"]+" "+r.get("resumo","")))
        margem=c.cita(c.norm(c.texto_do_html(html,False))) and not n1 and not n2
        if estrutura and n1 and n2 and not bio1 and not bio2: e="dupla_evidencia_mencao"
        elif n1 or n2: e="mencao_requer_contexto"
        elif estrutura and titulo_ok and min(len(principal),len(texto))>=300 and not metadados and not margem: e="dupla_leitura_sem_mencao"
        else: e="inconclusivo"
        trecho=c.limpar_resumo(c.trecho_da_mencao(texto if n2 else principal),240) if n1 or n2 else ""
        return dict(item,evidencia=e,final=final,mencoes_original=n1,mencoes_trafilatura=n2,corpo_estrutural=estrutura,titulo_conferido=titulo_ok,bio_original=bio1,bio_trafilatura=bio2,mencao_metadados=metadados,mencao_margem=margem,trecho=trecho)
    except Exception as exc:
        return dict(item,evidencia="acesso_inconclusivo",erro=str(exc) if isinstance(exc,AcessoIndisponivel) else c.diagnostico_erro(exc))

def grupo(regs):
    resultados=[]
    # Uma origem/domínio por trabalhador; nenhuma concorrência dentro do portal.
    for r in regs:
        resultados.append(revisar(r))
    return resultados

def main():
    p=ROOT/"dados/clipping.json"; original=p.read_bytes(); base=json.loads(original)
    grupos=collections.defaultdict(list)
    for r in base: grupos[c.dominio_de(r.get("link",""))].append(r)
    for regs in grupos.values():
        regs.sort(key=lambda r:({"descartada":0,"institucional":1,"pendente":2,"valida":3}.get(c.situacao_editorial(r),4),r.get("data","")))
    fila=sorted(grupos.values(),key=len,reverse=True)
    resultados=[]
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        fs=[pool.submit(grupo,rs) for rs in fila]
        for f in concurrent.futures.as_completed(fs):
            itens=f.result();resultados.extend(itens)
            print("DOMINIO_REVISADO",json.dumps({"dominio":c.dominio_de(itens[0]["url"]),"total":len(itens),"evidencias":dict(collections.Counter(x["evidencia"] for x in itens))},ensure_ascii=False),flush=True)
            for x in itens:
                if x["situacao"]!="valida" or x["evidencia"]!="dupla_evidencia_mencao":
                    print("REVISAO",json.dumps(x,ensure_ascii=False),flush=True)
    assert len(resultados)==len(base) and p.read_bytes()==original
    resumo={st:dict(collections.Counter(x["evidencia"] for x in resultados if x["situacao"]==st)) for st in ("valida","pendente","institucional","descartada")}
    Path("releitura-integral.json").write_text(json.dumps({"gerado_em":datetime.now(timezone.utc).isoformat(),"total":len(base),"resumo":resumo,"itens":resultados,"nota":"Leitura técnica, não decisão editorial. Sem alterações, sem exclusões automáticas; bloqueios e falhas são inconclusivos."},ensure_ascii=False,indent=2),encoding="utf-8")
    print("RESUMO_RELEITURA",json.dumps(resumo,ensure_ascii=False),flush=True)
if __name__=="__main__":main()
