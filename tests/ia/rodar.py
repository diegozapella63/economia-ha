"""Rodada da IA do EconomIA com as 25 perguntas do perguntas.json: roda à mão, nunca no CI (pergunta à IA de verdade).

    ECONOMIA_HA_URL=http://homeassistant.local:8123 ECONOMIA_HA_TOKEN=<token> python tests/ia/rodar.py [--ia ai_task.x]
        [--so 1,6,8] [--saida PASTA]

A IA é a do Home Assistant do dono (ai_task.generate_data, a mesma do CorrerIA), com o endereço e o token só nas variáveis
de ambiente: nada disso vai para arquivo nem para a saída. A casa é de teste (montar_casa: dados inventados, numa pasta
temporária, sem internet nem Home Assistant): o server.py do repositório com a lista, as ofertas, os preços e os cupons
daqui. Para cada pergunta, a IA recebe as ferramentas do EconomIA (as do /api/integracao/ferramentas, com o prefixo
economia_) e responde no formato do CorrerIA ({"chamar": [...], "resposta": ""}); as de leitura rodam na casa de teste e o
resultado volta para ela (até RODADAS idas e voltas); as de gravar não rodam: ficam anotadas como a proposta, como no
CorrerIA antes do «sim». A pergunta com anexo (a foto da nota) fica de fora.

Grava <saida>/ia_<data>.json (a pergunta, as ferramentas com os argumentos, as rodadas e a resposta) e imprime a nota de cada
uma: a ferramenta esperada (1 ponto), os argumentos-chave (1 ponto) e a resposta sem os trechos do nao_deve (1 ponto).
"""
import argparse
import json
import os
import re
import sys
import tempfile
import time
import unicodedata
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta

AQUI = os.path.dirname(os.path.abspath(__file__))
TESTS = os.path.dirname(AQUI)
if TESTS not in sys.path:
    sys.path.insert(0, TESTS)

PERGUNTAS = os.path.join(AQUI, "perguntas.json")
RODADAS = 3
FORMATO = """Responda somente com JSON válido, sem markdown e sem texto antes ou depois, neste formato:
{"chamar":[{"ferramenta":"","argumentos":{},"resumo":""}],"resposta":""}
- Para ler: as ferramentas em "chamar" (até 4) e "resposta" vazia; você recebe os resultados e responde depois.
- Para mudar (as marcadas "grava"): as ações em "chamar", cada uma com "resumo"; a pessoa confirma antes. Em "resposta", no máximo uma frase.
- Com o que precisa: "chamar" vazio e a resposta em "resposta"."""


def sem_acento(t):
    return unicodedata.normalize("NFD", str(t)).encode("ascii", "ignore").decode("ascii").lower()


def carregar():
    with open(PERGUNTAS, encoding="utf-8") as f:
        return json.load(f)["perguntas"]


# ---------- a casa de teste: dados inventados (Ana, Beto, Mercado Solaris, Mercado Lume, Farmácia Aurora) ----------
def montar_casa():
    """O server.py numa pasta temporária, sem internet, com a casa de teste. Devolve (S, pasta)."""
    from apoio import CEP, categoria, servidor
    S, pasta, _ = servidor()
    # 1.139.1: o «hoje» do servidor (o hoje_br, UTC−3), não o do computador: depois das 21h de Brasília, com o relógio em UTC
    # (o GitHub, ou o TZ que o Windows não entende), o date.today() já era amanhã e a picanha «de ontem» ainda valia
    hoje = date.fromisoformat(S.hoje_br())
    ontem, semana = (hoje - timedelta(days=1)).isoformat(), (hoje + timedelta(days=6)).isoformat()
    S.pedir_busca = lambda *a, **k: "agora"  # nenhuma busca de verdade: as lojas não são consultadas
    S.combustivel_estado = lambda **k: {"cidade": "", "produtos": [], "buscando": False, "erro": "Os Postos de combustível estão desligados."}
    lista = [{"produto": "Arroz 5 kg", "compras": []}, {"produto": "Leite integral"}, {"produto": "Leite desnatado"},
             {"produto": "Café Beto 500 g", "compras": [(hoje - timedelta(days=d)).isoformat() for d in (40, 26, 12)]},
             {"produto": "Papel higiênico"}, {"produto": "Detergente"}]
    cfg = {"cep": CEP, "categorias": ["mercados", "farmacias"], "raio_km": 10, "lista": lista, "correria": True, "usar_ia": False,
           "reposicao": [{"nome": "Sabonete", "cada": 1, "unidade": "mes", "desde": (hoje - timedelta(days=40)).isoformat()}]}
    S.gravar_config(cfg)
    visto = {"em": datetime.now().astimezone().isoformat(timespec="seconds"), "via": "site"}
    of = {"versao": 2, "gerado_em": visto["em"], "categorias": [
        categoria("mercados", [("solaris", "Mercado Solaris", 1.2), ("lume", "Mercado Lume", 8.0)], ofertas=[
            {"id": "o1", "rede": "solaris", "produto": "Arroz Alvorix 1 kg", "preco_normal": 7.9, "preco_oferta": 5.99},
            {"id": "o2", "rede": "lume", "produto": "Arroz Alvorix 5 kg", "preco_normal": 29.9, "preco_oferta": 24.9},
            {"id": "o3", "rede": "solaris", "produto": "Farinha de arroz Bemtal 1 kg", "preco_normal": 12.0, "preco_oferta": 8.5},
            {"id": "o4", "rede": "solaris", "produto": "Ovos brancos Corvelo 12 un", "preco_normal": 14.0, "preco_oferta": 10.9},
            {"id": "o5", "rede": "lume", "produto": "Ovomalte achocolatado 400 g", "preco_normal": 15.0, "preco_oferta": 9.9},
            {"id": "o6", "rede": "solaris", "produto": "Leite condensado Dunalvi 395 g", "preco_normal": 8.0, "preco_oferta": 5.49},
            {"id": "o7", "rede": "solaris", "produto": "Picanha kg", "preco_normal": 89.9, "preco_oferta": 59.9, "valido_ate": ontem},
            {"id": "o8", "rede": "lume", "produto": "Café Beto 500 g", "preco_normal": 22.9, "preco_oferta": 18.9, "valido_ate": semana},
            {"id": "o9", "rede": "solaris", "produto": "Sabão em pó Estrevo 1,6 kg", "preco_normal": 25.0, "preco_oferta": 19.9}],
            cupons=[{"rede": "solaris", "codigo": "SOL10", "beneficio": "R$ 10 de desconto", "condicao": "acima de R$ 150",
                     "valido_ate": semana, "status": "confirmado"},
                    {"rede": "solaris", "codigo": "VELHO", "beneficio": "Cupom vencido", "valido_ate": ontem, "status": "confirmado"}]),
        categoria("farmacias", [("aurora", "Farmácia Aurora", 0.8)], ofertas=[
            {"id": "f1", "rede": "aurora", "produto": "Shampoo Brisa Suave 300 ml", "preco_normal": 24.0, "preco_oferta": 18.0}])],
        "lista": [
            {"produto": "Arroz 5 kg", "precos": {"solaris": 27.9, "lume": 24.9}, "base": {"quantidade": 5, "unidade": "kg"},
             "vistos": {"solaris": visto, "lume": visto}},
            {"produto": "Leite integral", "precos": {"solaris": 5.29, "lume": 5.69}, "base": {"quantidade": 1, "unidade": "L"}},
            {"produto": "Leite desnatado", "precos": {"solaris": 5.49}, "base": {"quantidade": 1, "unidade": "L"}},
            {"produto": "Café Beto 500 g", "precos": {"solaris": 21.5, "lume": 18.9}, "base": {"quantidade": 0.5, "unidade": "kg"}},
            {"produto": "Papel higiênico", "precos": {"lume": 22.9}, "base": {"quantidade": 12, "unidade": "un"}}]}
    S.gravar_json(S.OFERTAS, of)
    return S, pasta


# ---------- a IA do Home Assistant ----------
def instrucoes(S, pergunta, historico):
    ferr = []
    for f in S.FERRAMENTAS_CORRERIA:
        e = f.get("entrada") or {}
        ferr.append(f"- economia_{f['nome']}" + (" (grava)" if f["grava"] else "") + f": {f['descricao']} Entrada: "
                    + json.dumps(e.get("properties") or {}, ensure_ascii=False, separators=(",", ":"))
                    + (f" Obrigatórios: {', '.join(e['required'])}." if e.get("required") else ""))
    partes = ["Você é o CorrerIA, o assistente dos apps da casa, no WhatsApp. Quem está conversando: Ana. Agora: "
              + datetime.now().strftime("%d/%m/%Y %H:%M") + ".",
              "Converse em português do Brasil, curto e direto. Use as ferramentas para ver os dados de verdade antes de responder: "
              "não invente números, nomes nem itens. Se faltar um dado essencial, pergunte.",
              S.CORRERIA_INSTRUCOES if isinstance(getattr(S, "CORRERIA_INSTRUCOES", None), str) else "",
              "As ferramentas:", "\n".join(ferr), FORMATO, "A conversa:", f"Ana: {pergunta}"]
    partes += historico
    return "\n\n".join(p for p in partes if p)


def perguntar_ia(url, token, entidade, texto):
    corpo = {"task_name": "EconomIA: perguntas de teste", "instructions": texto}
    if entidade:
        corpo["entity_id"] = entidade
    req = urllib.request.Request(url.rstrip("/") + "/api/services/ai_task/generate_data?return_response=true",
                                 data=json.dumps(corpo).encode("utf-8"), method="POST",
                                 headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        resp = json.loads(r.read().decode("utf-8") or "{}")
    dado = (resp.get("service_response") or {}).get("data") if isinstance(resp, dict) else None
    if isinstance(dado, dict):
        return dado
    m = re.search(r"\{.*\}", str(dado or ""), re.S)
    try:
        return json.loads(m.group(0)) if m else {"resposta": str(dado or "")}
    except ValueError:
        return {"resposta": str(dado or "")}


def usar(S, nome, args):
    """Uma ferramenta na casa de teste: as de leitura rodam; as de gravar só ficam anotadas."""
    f = next((x for x in S.FERRAMENTAS_CORRERIA if x["nome"] == nome), None)
    if not f:
        return f"Ferramenta desconhecida: economia_{nome}."
    if f["grava"]:
        return "(proposta anotada: o CorrerIA pede o sim da pessoa antes de gravar)"
    try:
        return str(S.usar_ferramenta(nome, args if isinstance(args, dict) else {}, "Teste"))[:8000]
    except S.ErroFerramenta as e:
        return f"Erro: {e}"


def rodar_uma(S, p, url, token, entidade):
    chamadas, historico, resposta, t = [], [], "", time.time()
    for _ in range(RODADAS):
        r = perguntar_ia(url, token, entidade, instrucoes(S, p["pergunta"] + (f" ({p['contexto']})" if p.get("contexto") else ""), historico))
        pedidas = [c for c in (r.get("chamar") or []) if isinstance(c, dict)][:4]
        resposta = str(r.get("resposta") or "")
        if not pedidas:
            break
        res = []
        for c in pedidas:
            nome = str(c.get("ferramenta") or "").removeprefix("economia_")
            args = c.get("argumentos") if isinstance(c.get("argumentos"), dict) else {}
            saida = usar(S, nome, args)
            chamadas.append({"ferramenta": nome, "argumentos": args, "resultado": saida[:600]})
            res.append(f"Resultado de economia_{nome} {json.dumps(args, ensure_ascii=False)}:\n{saida}")
        if all(next((x["grava"] for x in S.FERRAMENTAS_CORRERIA if x["nome"] == c["ferramenta"]), False) for c in chamadas[-len(pedidas):]):
            break  # só gravações: o CorrerIA mostraria a proposta e esperaria o sim
        historico.append("\n\n".join(res))
    return {"n": p["n"], "pergunta": p["pergunta"], "chamadas": chamadas, "resposta": resposta, "segundos": round(time.time() - t, 1)}


# ---------- a nota ----------
def _tem(valor, chave):
    if isinstance(chave, (int, float)) and not isinstance(chave, bool):
        try:
            return abs(float(valor) - chave) < 0.01
        except (TypeError, ValueError):
            return False
    return sem_acento(chave) in re.sub(r"\s+", " ", sem_acento(valor))


def pontuar(p, r, props, cep=""):
    """(pontos, máximo, motivos): a ferramenta esperada, os argumentos-chave (os que a ferramenta chamada tem: cada um com
    todas as palavras) e a resposta sem o nao_deve. props: {ferramenta: os nomes dos argumentos dela}."""
    esperadas = {e["ferramenta"] for e in p["esperado"]}
    certas = [c for c in r["chamadas"] if c["ferramenta"] in esperadas]
    pts, motivos = 0, []
    if certas:
        pts += 1
    else:
        motivos.append("não chamou " + " nem ".join(sorted(esperadas)) + (f" (chamou {', '.join(c['ferramenta'] for c in r['chamadas'])})" if r["chamadas"] else ""))

    def args_ok(c):
        rel = {k: v for k, v in (p.get("chaves") or {}).items() if k in props.get(c["ferramenta"], ())}
        return all(k in c["argumentos"] and all(_tem(c["argumentos"][k], x) for x in v) for k, v in rel.items())
    if any(args_ok(c) for c in certas):
        pts += 1
    elif certas:
        motivos.append("argumentos sem " + "; ".join(f"{k}: {', '.join(map(str, v))}" for k, v in (p.get("chaves") or {}).items()))
    ruins = [x for x in p.get("nao_deve") or [] if sem_acento(x.replace("$CEP", cep[:5])) in sem_acento(r["resposta"])]
    if not ruins:
        pts += 1
    else:
        motivos.append("a resposta tem " + ", ".join(ruins))
    return pts, 3, motivos


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--ia", default=os.environ.get("ECONOMIA_IA", ""), help="a entidade ai_task.* (sem ela, a padrão do Home Assistant)")
    ap.add_argument("--so", default="", help="só estas perguntas (os números, separados por vírgula)")
    ap.add_argument("--saida", default=os.path.join(tempfile.gettempdir(), "economia-ia"))
    a = ap.parse_args()
    url, token = os.environ.get("ECONOMIA_HA_URL", ""), os.environ.get("ECONOMIA_HA_TOKEN", "")
    if not url or not token:
        sys.exit("Ponha o endereço e o token do Home Assistant em ECONOMIA_HA_URL e ECONOMIA_HA_TOKEN (só na variável: nada fica guardado).")
    so = {int(x) for x in a.so.split(",") if x.strip().isdigit()}
    S, pasta = montar_casa()
    from apoio import CEP, limpa
    props = {f["nome"]: set((f.get("entrada") or {}).get("properties") or {}) for f in S.FERRAMENTAS_CORRERIA}
    out, total, maximo = [], 0, 0
    try:
        for p in carregar():
            if (so and p["n"] not in so) or p.get("anexo"):
                continue
            try:
                r = rodar_uma(S, p, url, token, a.ia)
            except (urllib.error.URLError, OSError, ValueError) as e:
                r = {"n": p["n"], "pergunta": p["pergunta"], "chamadas": [], "resposta": "", "erro": type(e).__name__}
            pts, mx, motivos = pontuar(p, r, props, CEP)
            r.update(pontos=pts, motivos=motivos, esperado=p["esperado"], errado=p["errado"])
            out.append(r)
            total, maximo = total + pts, maximo + mx
            print(f"{p['n']:>2}. {pts}/{mx} {p['pergunta']}" + (f"  ({'; '.join(motivos)})" if motivos else ""), flush=True)
    finally:
        limpa(pasta)
    os.makedirs(a.saida, exist_ok=True)
    arq = os.path.join(a.saida, f"ia_{datetime.now():%Y%m%d-%H%M}.json")
    with open(arq, "w", encoding="utf-8") as f:
        json.dump({"em": datetime.now().isoformat(timespec="seconds"), "ia": a.ia or "padrão", "nota": [total, maximo], "perguntas": out},
                  f, ensure_ascii=False, indent=1)
    print(f"Nota: {total}/{maximo} ({round(100 * total / maximo) if maximo else 0}%). O detalhe ficou em {arq}")


if __name__ == "__main__":
    main()
