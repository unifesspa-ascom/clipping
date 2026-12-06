"""Revalidação isolada: preserva a base original, gera propostas por lote."""
import argparse
import json
import sys
import time
from pathlib import Path
from collections import Counter
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import coletar as c

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--lote", type=int, required=True)
    p.add_argument("--lotes", type=int, default=6)
    a = p.parse_args()
    if not 0 <= a.lote < a.lotes:
        p.error("lote inválido")
    base = json.loads(Path("dados/clipping.json").read_text(encoding="utf-8"))
    aptas = [r for r in base if c.situacao_editorial(r) in ("valida", "pendente")]
    itens = aptas[a.lote::a.lotes]
    out = Path("resultados") / ("lote-%02d.json" % a.lote)
    out.parent.mkdir(exist_ok=True)
    propostas = []
    c.CACHE_TEXTOS.clear()
    for i, original in enumerate(itens, 1):
        r = dict(original)
        try:
            c.aplicar_verificacao(r)
            # Nunca promover nem descartar automaticamente durante esta auditoria.
            if r.get("descartada") and c.motivo_nao_jornalistico(r):
                status = "fora_escopo"
            elif r.get("evidencia_corpo") and not r.get("descartada"):
                status = "corpo_confirmado"
            elif r.get("descartada") and r.get("verificada"):
                status = "revisar_descarte"
            else:
                status = "evidencia_insuficiente"
            propostas.append({"original": original, "proposta": r, "resultado": status, "situacao_original": c.situacao_editorial(original), "diagnostico": r.get("diagnostico_leitura", "indisponivel")})
        except Exception as exc:
            propostas.append({"original": original, "resultado": "erro", "erro": str(exc)[:300]})
        out.write_text(json.dumps({"lote": a.lote, "esperados": len(itens), "processados": len(propostas), "resultados": propostas}, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"{i}/{len(itens)}: {propostas[-1]['resultado']}", flush=True)
        time.sleep(c.PAUSA_VERIFICACAO)
    print("Resumo:", dict(Counter(r["resultado"] for r in propostas)), flush=True)
    print("Diagnosticos:", dict(Counter(r.get("diagnostico", "erro") for r in propostas)), flush=True)
    print("Situacoes originais:", dict(Counter(c.situacao_editorial(r["original"]) for r in propostas)), flush=True)

if __name__ == "__main__":
    main()
