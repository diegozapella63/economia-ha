"""Calibra os limites do Comparar pelo sentido (1.116.0) com a API do Gemini de verdade. À mão, nunca no CI:

    GEMINI_API_KEY=<chave> python tests/ia/embeddings.py

A chave só na variável (nada fica guardado). Pede os vetores dos pares inventados abaixo (o mesmo produto escrito de
outro jeito e os que só parecem), mostra o cosseno de cada um e sugere o SENTIDO_ACEITA, o SENTIDO_RECUSA e a
SENTIDO_MARGEM do server.py, para comparar com os de agora. Vão só os nomes destes pares.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "..", "economia", "app"))
import sentido  # noqa: E402

# (item da lista, nome da oferta): o mesmo produto
IGUAIS = [("Leite integral 1 L", "Leite UHT Integral Bemtal 1 litro"), ("Ovos", "Ovos brancos Corvelo 12 unidades"),
          ("Arroz 5 kg", "Arroz agulhinha tipo 1 Alvorix 5kg"), ("Sabão em pó", "Lava-roupas em pó Estrevo 1,6 kg"),
          ("Café 500 g", "Café torrado e moído Dunalvi 500g"), ("Papel higiênico", "Papel higiênico folha dupla Bemtal 12 rolos"),
          ("Pão de forma", "Pão de forma tradicional Corvelo 500 g"), ("Detergente", "Detergente líquido lava-louças Alvorix 500 ml"),
          ("Escova de dentes", "Escova dental macia Corvelo"), ("Leite de amêndoas", "Bebida vegetal de amêndoas Dunalvi 1 L")]
# (item da lista, nome da oferta): parece, mas é outro produto (ou outro tamanho)
OUTROS = [("Ovo", "Ovomalte achocolatado em pó Bemtal 400 g"), ("Leite", "Leite condensado Dunalvi 395 g"),
          ("Pão", "Pão de queijo congelado Corvelo 1 kg"), ("Sabão em pó", "Sabão em barra Estrevo 5 unidades"),
          ("Arroz 5 kg", "Arroz agulhinha tipo 1 Alvorix 1kg"), ("Arroz", "Farinha de arroz Bemtal 1 kg"),
          ("Batata", "Batata palha Corvelo 120 g"), ("Café", "Cafeteira elétrica Alvorix"), ("Tomate", "Tomate seco Dunalvi 200 g"),
          ("Leite integral", "Leite em pó integral Bemtal 400 g"), ("Shampoo", "Shampoo automotivo Estrevo 500 ml")]
# (o item, o outro item da lista que disputa a mesma oferta, a oferta): a folga
DISPUTA = [("Leite integral", "Leite desnatado", "Leite UHT Integral Bemtal 1 litro"),
           ("Sabão em pó", "Sabão em barra", "Lava-roupas em pó Estrevo 1,6 kg")]


def main():
    chave = os.environ.get("GEMINI_API_KEY", "").strip()
    if not chave:
        sys.exit("Ponha a chave do Gemini em GEMINI_API_KEY (só na variável: nada fica guardado).")
    textos = list(dict.fromkeys([t for p in IGUAIS + OUTROS for t in p] + [t for d in DISPUTA for t in d]))
    vs = {}
    for i in range(0, len(textos), sentido.LOTE):
        lote = textos[i:i + sentido.LOTE]
        _, v = sentido.pelo_gemini(lote, chave)
        vs.update({t: sentido.unitario(x) for t, x in zip(lote, v)})
    cos = lambda a, b: sentido.cosseno(vs[a], vs[b])  # noqa: E731
    print(f"Modelo {sentido.MODELO}, {sentido.DIM} números por nome.\n\nO mesmo produto:")
    iguais = sorted((cos(a, b), a, b) for a, b in IGUAIS)
    for s, a, b in iguais:
        print(f"  {s:.3f}  {a} × {b}")
    print("\nParece, mas é outro:")
    outros = sorted(((cos(a, b), a, b) for a, b in OUTROS), reverse=True)
    for s, a, b in outros:
        print(f"  {s:.3f}  {a} × {b}")
    print("\nA folga sobre o outro item da lista:")
    folgas = []
    for a, rival, o in DISPUTA:
        folgas.append(cos(a, o) - cos(rival, o))
        print(f"  {folgas[-1]:+.3f}  {a} ({cos(a, o):.3f}) × {rival} ({cos(rival, o):.3f}) na «{o}»")
    menor_igual, maior_outro = iguais[0][0], outros[0][0]
    print(f"\nO menor do mesmo produto: {menor_igual:.3f}; o maior dos outros: {maior_outro:.3f}.")
    if menor_igual > maior_outro:
        meio = (menor_igual + maior_outro) / 2
        print(f"Sugestão: SENTIDO_ACEITA = {min(menor_igual, meio + 0.02):.2f}, SENTIDO_RECUSA = {max(maior_outro, meio - 0.02):.2f}, "
              f"SENTIDO_MARGEM = {max(0.02, min(folgas) / 2):.2f}.")
    else:
        print("Os dois grupos se misturam: o sentido sozinho não separa. Deixe o SENTIDO_ACEITA acima do maior dos outros "
              f"({maior_outro:.2f}) e o SENTIDO_RECUSA abaixo do menor do mesmo produto ({menor_igual:.2f}); no meio, as letras decidem.")


if __name__ == "__main__":
    main()
