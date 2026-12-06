"""Releitura respeitosa de pendências; gera evidências sem alterar o acervo."""
import collections
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import coletar


def motivo_pendencia(reg):
    if not reg.get("verificada"):
        return "conteudo_nao_confirmado"
    dominio = reg.get("dominio") or coletar.dominio_de(reg.get("link", ""))
    if dominio in coletar.DOMINIOS_EDITORIAL_AMBIGUO:
        return "veiculo_exige_classificacao_editorial"
    if str(reg.get("link", "")).lower().split("?", 1)[0].endswith(".pdf"):
        return "documento_exige_validacao_editorial"
    if reg.get("situacao_editorial") == "pendente":
        return "situacao_pendente_registrada_sem_justificativa"
    return "situacao_pendente_sem_causa_automatica"


def resultado_evidencia(situacao, leitura):
    if not leitura.get("ok"):
        return "pagina_indisponivel_ou_insuficiente"
    if situacao == "nao":
        return "texto_legivel_sem_mencao_institucional"
    if leitura.get("m", 0) and leitura.get("corpo_confirmado"):
        return "mencao_no_corpo_confirmado"
    if leitura.get("m", 0):
        return "mencao_detectada_estrutura_editorial_inconclusiva"
    if leitura.get("margem"):
        return "mencao_fora_do_corpo_editorial"
    return "conteudo_inconclusivo"


def registro_auditoria(reg, buscada, situacao=None, leitura=None, erro=None):
    leitura = leitura or {}
    return {
        "data": reg.get("data", ""),
        "veiculo": reg.get("veiculo", ""),
        "titulo": reg.get("titulo", ""),
        "url": coletar.limpar_url(reg.get("link", "")),
        "fontes": reg.get("fontes", []),
        "situacao_preservada": coletar.situacao_editorial(reg),
        "motivo_pendencia": motivo_pendencia(reg),
        "releitura_executada": buscada,
        "resultado_evidencia": (
            resultado_evidencia(situacao, leitura) if buscada and not erro else
            "erro_na_releitura" if erro else
            "classificacao_editorial_ja_exige_revisao"),
        "diagnostico_leitura": leitura.get("diagnostico_leitura", ""),
        "mencoes_encontradas": leitura.get("m", 0),
        "corpo_confirmado": bool(leitura.get("corpo_confirmado")),
        "erro": erro or "",
        "decisao_automatica": False,
    }


def auditar(registros, baixar_fn=coletar.baixar, pausa=1.5):
    pendentes = [r for r in registros if coletar.situacao_editorial(r) == "pendente"]
    a_reler = [r for r in pendentes if not r.get("verificada")]
    coletar.CACHE_TEXTOS.clear()
    resultados = []
    for pos, reg in enumerate(pendentes, 1):
        if reg.get("verificada"):
            resultados.append(registro_auditoria(reg, False))
        else:
            try:
                situacao, leitura = coletar.verificar(reg, baixar_fn)
                resultados.append(registro_auditoria(reg, True, situacao, leitura))
            except Exception as exc:
                erro = coletar.diagnostico_erro(exc)
                resultados.append(registro_auditoria(reg, True, erro=erro))
            if baixar_fn is coletar.baixar and pos < len(pendentes):
                time.sleep(pausa)
        if pos % 10 == 0:
            print(f"Pendências auditadas: {pos}/{len(pendentes)}", flush=True)
    resumo = {
        "pendentes_total": len(pendentes),
        "releituras_executadas": len(a_reler),
        "revisao_editorial_preexistente": len(pendentes) - len(a_reler),
        "por_resultado": dict(collections.Counter(x["resultado_evidencia"] for x in resultados)),
        "por_diagnostico": dict(collections.Counter(
            x["diagnostico_leitura"] or "sem_diagnostico" for x in resultados if x["releitura_executada"])),
        "decisoes_automaticas": sum(x["decisao_automatica"] for x in resultados),
    }
    return {
        "gerado_em_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "nota": "A releitura não altera o acervo nem aprova ou descarta matérias. Evidências inconclusivas permanecem pendentes.",
        "resumo": resumo,
        "itens": resultados,
    }


def main():
    registros = coletar.carregar()
    relatorio = auditar(registros)
    destino = Path("resultado-pendencias.json")
    destino.write_text(json.dumps(relatorio, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(relatorio["resumo"], ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
