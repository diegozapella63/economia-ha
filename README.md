# EconomIA para Home Assistant

![EconomIA](economia/logo.png)

Um App do Home Assistant para **economizar nas compras da casa**: uma **lista de compras única** comparada nas **farmácias, mercados e pet shops perto do seu CEP** e no **online** (iFood, Mercado Livre, Amazon e outros), com o **melhor tamanho** de cada produto, um **roteiro** de onde comprar cada item e **leitura por IA** de encartes, prints e mensagens do WhatsApp.

<p align="center">
  <img src="docs/inicio.png" width="24%" alt="Agora com o cupom de economia">
  <img src="docs/lista.png" width="24%" alt="Item da lista com a melhor compra">
  <img src="docs/roteiro.png" width="24%" alt="Roteiro de compras em 2 paradas">
  <img src="docs/ofertas.png" width="24%" alt="Ofertas dos mercados perto de casa">
</p>

## Instalação

Precisa do Home Assistant 2025.8 ou mais novo.

1. No Home Assistant: **Configurações → Aplicativos → Loja de aplicativos**.
2. No menu **⋮ → Repositórios**, adicione:
   ```
   https://github.com/diegozapella63/economia-ha
   ```
3. Procure **EconomIA** na loja, toque em **Instalar** e depois em **Iniciar**.
4. Ative **Mostrar na barra lateral**.

Ou adicione o repositório direto pelo botão:

[![Adicionar o repositório ao Home Assistant](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fdiegozapella63%2Feconomia-ha)

O Home Assistant baixa o app já montado. As atualizações aparecem sozinhas, com o botão **Atualizar**.

A busca começa pelo que não gasta IA (os sites das lojas, os folhetos e a Shopee). Para o resto, o app usa a IA do seu Home Assistant (Anthropic, OpenAI, Google Gemini...) com busca na web; para ler fotos, uma tarefa de IA que aceite imagens. Escolha e teste em **Mais › Configurações › Integrações › IA**; com o CorrerIA, o Claude e o Gemini de lá também entram nas caixas de conversar e de ler fotos (a chave fica só no CorrerIA).

## O que tem

- **Cupom de economia** saindo da impressora, no alto do Agora: quanto dá para economizar na sua lista e os itens que mais economizam, além das oportunidades do dia.
- **Agora**: uma lista única para farmácias, mercados, pet shops e online, com um ícone por item e o ritmo de compra de cada um ("deve acabar em 6 dias"). O **Histórico** põe de volta, com um toque, o que já esteve na lista.
- **Código de barras**: foto ou números do código, no Android também o QR Code novo das embalagens (GS1), e o produto entra na lista; o mesmo produto é achado nas lojas mesmo com outro nome.
- **Sugestões ao digitar**: o nome do item sugere o que já esteve na lista e os nomes que as lojas usam, sem marca e sem tamanho.
- **Listas prontas** (opcional): Compra semanal, Compra mensal…, cada uma com o seu ícone, fixas para usar em toda compra (o que já foi comprado fica marcado até Começar de novo), com a tela e o Roteiro na lista escolhida; quantidade e lista resumida.
- **"Quis dizer…?"**: corrige o nome escrito errado pelas palavras dos produtos das lojas.
- **Onde comprar**: cada item fica num setor (mercado, farmácia ou pet shop), e só as lojas dele contam. O **Agrupar por** junta a lista por setor ou por loja.
- **Melhor tamanho**: compara o preço por litro, quilo ou unidade (1 L, galão de 5 L, 5 × 1 L, kits online com frete) e diz quanto tempo dura no seu ritmo.
- **Sua escolha e similares**: o ✓ fixa a loja ou o tamanho que você prefere, mesmo que não seja o mais barato, e **Buscar similares** mostra os produtos parecidos da mesma seção da loja, marcando os mais em conta pelo preço do quilo ou do litro (guardados para a próxima vez).
- **Escolher a marca**: no item sem marca («Leite»), o **Buscar item** traz as marcas das lojas com busca no site, com a foto, o preço e o preço por litro; o que vocês amam no alto, o que odeiam no fim (e dá para marcar ali, no InventarIA). Escolha uma e ela entra na lista.
- **De graça na Farmácia Popular**: o remédio da lista ou da Reposição que o programa do governo dá ganha a etiqueta De graça, com o que levar e a busca das farmácias
- **Site novo**: a oferta de uma loja da internet com o site de menos de 6 meses ganha uma etiqueta vermelha e não conta como o menor preço. Tocar na loja, no Comparar preço, mostra desde quando o site existe.
- **Avaliar**: a estrela no item, nos Similares e no Comparar tamanhos procura as avaliações de verdade do produto (a nota em cada loja, no Mercado Livre, na Amazon e no Reclame Aqui, prós, contras e o que se repete), tudo com o link, e diz se é melhor ou pior que o da lista.
- **Histórico de preços**: o app guarda o menor preço de cada item a cada busca. O gráfico mostra o preço de hoje contra a média, o menor e o maior.
- **Comparar com IA**: marque de 2 a 6 opções dos cartões e a IA diz qual levar, se a marca é confiável e quanto rende de verdade.
- **Roteiro de compras**: diga em até quantas lojas topa parar e o app testa as combinações, mostra onde comprar cada item (no tamanho que compensa mais), a ordem e a rota no Maps. Na loja, **Comprar agora** abre os itens daquela parada numa tela só, para marcar, com o total no pé e a tela sem apagar.
- **Quanto pagou?**, no aviso do Comprei hoje: o preço pago vai para o histórico do item e para os Gráficos.
- **Mandar a lista**: um texto por loja, com os preços e o total, pelo compartilhar do celular.
- **Avisos no celular** (opcionais): loja nova perto de casa, benefício novo e item da lista que baixou de preço.
- **Combustíveis**: em **Mais › Combustíveis**, a média e os postos mais baratos de cada combustível na sua cidade, pela pesquisa da ANP.
- **Gráficos e Relatório**: em **Mais › Gráficos**, o pago acima do menor preço, a economia de verdade, o gasto por mês e por loja, a Reposição real × planejada e o combustível, cada um com a frase do que está bom ou ruim; em **Mais › Relatório**, o mesmo para guardar, com o **Baixar PDF** e o **Mostrar itens**. Nos dois, a **Ordem dos cartões** muda a ordem e esconde os que você não usa.
- **Lojas perto de casa pelo mapa**: a zona Casa do Home Assistant e o OpenStreetMap (e o Google Maps, com chave) dizem quais lojas existem perto, com a distância certa. **Encontrar lojas** e **Testar agora** mostram de onde sai o preço de cada loja, com o passo a passo em "Como foi testado".
- **Primeiro o que não gasta IA**: preço direto no site dos mercados que permitem (Giassi, Angeloni e outros testados sozinhos), a busca e as páginas de produto do site (Cobasi, Bistek), a página de ofertas das lojas pequenas, a Amazon, o Google Shopping e o Mercado Livre pelo SerpApi, a Shopee e o AliExpress pela API de afiliados e o folheto da semana (Kimbino, Portafolhetos, Seus Folhetos e Catálogos Ofertas) ou o encarte do Instagram, lidos uma vez pela IA. A busca na web com IA entra por último, só para o que faltou.
- **Ofertas e cupons** das lojas perto do seu CEP, com o motivo de cada destaque e o botão "Não mostrar". Dá para ordenar pelo maior desconto ou pelo menor preço e ver só as do que está na sua lista.
- **Encartes dos sites**: abre a página de ofertas do mercado do bairro, lê o encarte (imagem ou PDF) com IA e traz os preços. Loja sem preço aparece marcada, com atalho para adicionar o site ou mandar o encarte por foto.
- **Online**: iFood, Rappi, Mercado Livre, Amazon e outros, com frete ou taxa de entrega somados e as assinaturas (Prime, Meli+, Clube iFood), e os mercados da região que entregam no seu CEP (até a distância que você escolher, com a entrega conferida pelo site ou por você), separados.
- **Clubes**: toque em "Sou do clube" na loja e o preço de clube entra nas contas; **Benefícios do clube** pede à IA o que o clube dá, com a fonte. Cupons da carteira do app entram por print. O **desconto fixo** de uma loja (cartão da loja, cashback) entra no preço dela.
- **Leitura por IA**: prints, lista escrita à mão ou mensagem do WhatsApp viram itens da lista.
- **Falar**: o microfone no alto da tela; o Home Assistant transcreve e a IA separa os itens para você conferir.
- **Conversa com a IA**: o balão ao lado do microfone. Pergunte sobre a tela aberta ou sobre qualquer assunto; a IA vê a sua lista, os preços e as ofertas e só sugere (pôr na lista, buscar o preço, abrir uma tela), e nada muda sem o seu toque. Em cada oferta, **Vale a pena?** pede à IA a avaliação do produto. A **Memória da IA** é uma só, da casa, compartilhada por todos os apps da família.
- **No celular e no computador**: arraste para o lado para trocar de aba; no computador, barra lateral com as telas e as ofertas por tipo de loja, e as ações no alto à direita.
- **Lista por voz**: sincroniza com a lista de compras do Home Assistant (Assist, Alexa, Google Tasks), com os passos para ligar a Alexa.
- **Nota fiscal**: a nota lida no [InventarIA](https://github.com/diegozapella63/inventario-ha) marca os itens comprados, com o preço, a loja e o dia.
- **Mais fontes de preço**, opcionais, num cartão só: SerpApi (Amazon, Google Shopping, Mercado Livre e a nota das lojas no Reclame Aqui), Shopee, AliExpress, Google Places (as lojas pequenas e, com a Routes API, os km de carro, a melhor ordem do Roteiro e a hora de sair que o CronologIA avisa), Brave Search (o site das lojas sem site) e o Instagram das lojas. As chaves ficam só no Home Assistant.
- **De quando é cada preço**: o que não veio na última busca diz o dia em que foi visto, e Lojas mostra a que parou de responder.
- **Uso da IA**: quantas chamadas a busca, a leitura de fotos, o Falar e a Conversa fizeram por dia, erros de cota e tokens estimados, com o sensor `sensor.economia_ia_hoje` para painel e automação, além de `sensor.economia_melhor_loja` (onde a lista sai mais barata), `binary_sensor.economia_oferta` (um item da lista em oferta), `sensor.economia_hora_de_repor` (os itens da Reposição na hora de repor) e `sensor.economia_gasolina` (o preço da gasolina e com qual abastecer).
- **Reposição**: o que você compra de tempos em tempos (de quanto em quanto tempo cada item volta). Do vencido até 7 dias antes, o item aparece em **Para repor**, no alto do Agora. Dá para pôr ali os remédios do CronologIA e os consumíveis do InventarIA; o **Comprei hoje** conta de novo a duração do consumível lá no InventarIA. O que acabou ou acaba em até 7 dias no InventarIA aparece em **Acabando no InventarIA**, também no Agora, com a foto e o **Pôr na lista**; o toque na linha abre a ficha no InventarIA.
- **Selecionar** no Agora: marcar vários e dar **Comprei hoje**, **Alterar** ou **Tirar da lista** de uma vez, com Desfazer.
- **CorrerIA**: com o [CorrerIA](https://github.com/diegozapella63/CorrerIA-ha), a lista, os preços, as ofertas e os cupons no WhatsApp e em qualquer IA com MCP, e nas **Rondas** de compras, da chegada das compras e da casa. A foto de uma lista vira itens, e a foto da nota anota o preço que você pagou. A reposição e a lista aparecem nos **Gráficos** do CorrerIA, e o combustível num quadro de lá.
- **Perfil da casa**: quem mora, pets, restrições e interesses decidem o que aparece.
- **Mais, um menu** como nos outros apps: Lojas, Reposição, Combustíveis, Gráficos, Relatório, Configurações (Integrações, Casa, Dados, Aparência e Opções, com **Usar IA**, a Memória da IA, sensores opcionais, tema claro ou escuro, as 12 cores da família e a Cor do dia) e Sobre.
- **Dados**: exportar para Excel e JSON, backup na pasta share (um por semana, sozinho), importar, versões anteriores e começar do zero.

Mais detalhes em [economia/DOCS.md](economia/DOCS.md).

## Seus dados

Sua lista, perfil e ofertas ficam só no seu Home Assistant, em arquivos abertos (JSON) na pasta do app, e entram nos backups do Home Assistant. Este repositório tem apenas o código do app.

## Estrutura

```
repository.yaml               repositório de apps
economia/                     o app (config, Dockerfile, ícone, manual e mudanças)
economia/app/server.py        servidor, busca e leitura por IA (só biblioteca padrão do Python)
economia/app/voz.py           Falar: fala para texto do Home Assistant (o mesmo módulo do GerencIA)
economia/pagina/painel.html   fonte da página (HTML, CSS e JavaScript num arquivo só, sem framework)
economia/app/www/             a página do add-on, montada da fonte, e as fontes
tests/                        testes unitários, de integração e visuais (veja tests/README.md)
tools/                        montar a página, cobertura dos testes e as imagens deste README
docs/                         imagens deste README e detalhes técnicos
```

## Desenvolvimento

```bash
OFERTAS_ALLOW_ALL=1 OFERTAS_DATA=/tmp/economia OFERTAS_PORT=8099 \
  python3 economia/app/server.py                       # abre em http://127.0.0.1:8099
python3 tools/montar_pagina.py                         # depois de mexer em economia/pagina/painel.html
tests/run.sh                                           # testes unitários e de integração (--cobertura: a cobertura)
tests/e2e/run.sh                                       # testes visuais (Playwright)
python3 tools/prints_readme.py                         # refaz as imagens deste README
```

Sem `ofertas.json`, a página mostra um exemplo embutido. `OFERTAS_HA_API` aponta para uma API do Home Assistant de teste e `SUPERVISOR_TOKEN` define a chave. Rotas e formato dos arquivos em [docs/tecnico.md](docs/tecnico.md). O `AGENTS.md` explica a estrutura, como testar e como lançar uma versão (vale para qualquer pessoa ou assistente de IA). Os testes rodam no GitHub a cada push.

## Créditos

Fontes [Barlow](https://fonts.google.com/specimen/Barlow) e [Barlow Condensed](https://fonts.google.com/specimen/Barlow+Condensed) (SIL Open Font License).
