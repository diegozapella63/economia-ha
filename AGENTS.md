# EconomIA: instruções para quem continua o projeto (pessoa ou IA)

> Leia também o `PADROES.md`: os padrões da família, iguais em todos os apps. Este arquivo diz o que é só deste app e como cada padrão é feito aqui.

Leia isto antes de mexer. Vale para o Codex, o Claude ou qualquer outro assistente. O dono do projeto é o Diego
(diegozapella63), escreve em português do Brasil e espera respostas, textos de tela e documentação em português.

## O que é

App (add-on) do Home Assistant que compara a lista de compras da casa nas farmácias, mercados e pet shops perto do CEP
e no online. Faz parte de uma família de apps do mesmo dono, com o mesmo visual e as mesmas regras:
ResolvIA (tarefas), CronologIA (agenda), GerencIA (finanças), InventarIA (cômodos e equipamentos), MemorIA (anotações)
e CorrerIA (os apps no WhatsApp, no Claude e no Gemini: com a opção ligada, usa as ferramentas daqui; veja "CorrerIA" em
`docs/tecnico.md` e o contrato no AGENTS.md do `diegozapella63/correria-ha`).

- `economia/app/server.py`: o servidor, **só biblioteca padrão do Python** (sem pip, sem dependências). Serve a página
  pelo ingress, faz as buscas, guarda tudo em `/data`. `voz.py`: o Falar (fala para texto do Home Assistant).
- `economia/app/itens_comuns.txt`: a lista pronta das sugestões ao digitar um item (itens comuns e as marcas mais
  vendidas com o produto delas), **gerada** por `tools/itens_comuns.py` (as linhas de produtos de cada fabricante ficam em
  `tools/itens_marcas.py`): mude lá e rode `python3 tools/itens_comuns.py`.
- `economia/pagina/selectsheet.js`: as caixas de seleção no visual do app, **o mesmo arquivo dos outros apps** (ao
  mudar, copie para os outros); o `montar_pagina.py` põe dentro da página.
- `economia/pagina/painel.html`: **a fonte da página** (HTML + CSS + JS ES5 num arquivo só, sem framework). Roda sozinha
  com os dados de exemplo e, dentro do add-on, com `api/estado`.
- `economia/app/www/index.html`: a página do add-on, **gerada**. Nunca edite à mão: edite a fonte e rode
  `python3 tools/montar_pagina.py` (troca o Google Fonts pelas fontes embutidas em `www/fonts`).
- `economia/config.yaml`: o add-on (versão, slug `ofertas_do_bairro`, ingress na porta 8099).
- `economia/CHANGELOG.md`: o que mudou em cada versão, para o usuário. `economia/DOCS.md`: o manual (aba Documentação
  do Home Assistant). `docs/tecnico.md`: **como cada parte funciona por dentro** (leia a seção do que for mexer).
- `tests/`: unitários e integração (`unittest`) e `tests/e2e/` visuais (Playwright). Veja `tests/README.md`.

## Rodar e testar

```bash
tests/run.sh                                              # unitários e integração (550, ~1 min, só Python)
tests/e2e/run.sh                                          # visuais (21 telas a 390 px; pip install playwright; python3 -m playwright install chromium)
tests/run.sh --cobertura                                  # cobertura de linhas do servidor (98%; o GitHub exige 97%)
python3 tools/montar_pagina.py --conferir                 # a página do add-on está em dia com a fonte?
python3 tools/prints_readme.py                            # refaz as imagens do README (docs/*.png), com o exemplo embutido
```

Para abrir o painel fora do Home Assistant (dados numa pasta qualquer):

```bash
OFERTAS_DATA=/tmp/economia OFERTAS_PORT=8099 OFERTAS_ALLOW_ALL=1 python3 economia/app/server.py
```

Variáveis só para testes: `OFERTAS_VTEX_TESTE` (lojas VTEX falsas), `OFERTAS_ML_API`/`OFERTAS_ML_AUTH` (Mercado Livre),
`OFERTAS_OFF` (Open Food Facts), `OFERTAS_SHOPEE_API`, `OFERTAS_ALIEXPRESS_API`, `OFERTAS_OVERPASS`, `OFERTAS_GOOGLE_PLACES`, `OFERTAS_BRAVE`,
`OFERTAS_GRAPH`, `OFERTAS_HA_API`/`OFERTAS_HA_WS`, `OFERTAS_CASA`, `OFERTAS_VOZ_SIMULADA`. O `tests/apoio.py` tem as
lojas falsas (`LojasFalsas`) e carrega o servidor numa pasta de dados temporária (`servidor()`); o `tests/ha_falso.py`
é o Home Assistant falso (IA, listas, fala para texto). Veja `tests/README.md`.

Toda mudança de comportamento vem com teste. Bug corrigido ganha o teste que o pegaria.

## Lançar uma versão (sempre que algo muda para o usuário)

1. Versão nova num lugar só: `economia/config.yaml` (`version`). O servidor lê de lá (o Dockerfile copia o config.yaml para
   `/app`) e o `tools/montar_pagina.py` põe na página do add-on, no lugar do `'__VERSAO__'` da fonte.
2. `economia/CHANGELOG.md`: entrada nova no alto, em português, dizendo o que muda para quem usa.
3. `docs/tecnico.md`: a seção técnica do que mudou (nomes de funções, arquivos, regras). `economia/DOCS.md` quando muda
   algo que o usuário vê.
4. `python3 tools/montar_pagina.py`, depois os testes (unitários, integração e visuais) todos passando.
5. Commit com mensagem `EconomIA x.y.z: resumo em português` (como nos outros apps da família), `git pull --rebase` e push no
   `main`. O Home Assistant oferece a atualização sozinho.

## Arquivos iguais em todos os apps

A lista fica em `tools/iguais.py` e as regras, em **Arquivos iguais** e **Os apps conversam** do `PADROES.md`.

## Regras que não mudam

- **Dados pessoais só dentro do Home Assistant** (`/data`). O GitHub tem só o código. Nunca mandar o e-mail do dono
  (ou de ninguém) para serviço externo, cabeçalho ou URL.
- **Chaves e senhas** (Shopee, AliExpress, Google, Brave, Instagram, Mercado Livre) ficam só em `/data/segredos.json` (modo 600) e
  **nunca voltam para a página** (a API devolve só "tem chave"). Ninguém pede chave pelo chat: o usuário cola no app.
- **Não contornar bloqueios**: nada de burlar verificação de robô (captcha, Cloudflare, "playwright-bot-bypass"),
  nada de fingir ser o usuário, nada de usar login ou chave que a loja não abriu para nós. Respeitar o `robots.txt`
  (`robots_permite`) e o `Content-Signal: ai-input=no`. Site bloqueado fica de fora e o app diz por quê.
  Já decidido assim: Catálogos Ofertas (verificação de robô), Raia (403), Tiendeo (sem downloads), VipCommerce (busca só
  com chave da plataforma), SiteMercado (token de sessão), Instabuy (bloqueia o IP por horas). A consulta da NFC-e da SEF/SC (`sat.sef.sc.gov.br`, a página do QR code da nota; conferido em 28/11/2026): o `robots.txt` do site não deixa robôs entrarem, então a nota é lida pela foto (`ler_arquivo` com `nota`). O plano grátis do Brave
  não serve para guardar preços.
- **Primeiro o que não gasta IA** (busca direta VTEX, busca do site, páginas de produto, catálogos, Shopee, AliExpress, folhetos);
  a IA do Home Assistant (`ai_task.generate_data`) entra por último, só para o que faltou, e pode ser desligada.
- **A Conversa (`POST /api/chat`, `conversar` no servidor) só usa tarefa de IA** (`ia_da_conversa`: `ai_task.*`),
  nunca um assistente `conversation.*`, que pode mexer na casa. A IA só **sugere** ações (`acoes_validas` confere
  cada uma com a lista); quem faz é a página, quando a pessoa toca no botão.
- O casamento item × produto é **aprendido** (vocabulário das lojas, seção da loja, código de barras, previsor do
  Mercado Livre), não uma lista fixa de palavras. Veja "Casamento do item com o produto" em `docs/tecnico.md`.

## Jeito da interface

- Textos em português claro e curto, sem jargão; botões com verbos ("Salvar e testar", "Pôr na lista").
- Mesmo visual dos outros apps da família (Barlow e Barlow Condensed, cores por tokens, tema claro e escuro, abas).
- **Mais é um menu**, como no GerencIA e no InventarIA, não uma tela de ajustes: Casa, Lojas, Reposição, **Configurações** (abas
  Integrações, Dados, Aparência e Opções) e, por último, **Sobre**, cada um na sua tela. A tela aberta fica em
  `ui.maisTela` e ocupa uma entrada no histórico: o Voltar do celular, o ‹ Mais e arrastar para a direita voltam ao menu.
  Nada de misturar uma função do app com as configurações (veja "Mais: o menu" em `docs/tecnico.md`).
- Celular primeiro (390 px, a referência da família; nada sai da tela em 320 px), e no computador a barra lateral a partir de 1000 px.
- A página precisa funcionar também sem o add-on (modo exemplo), sem erros no console.
- **Inativos no fim, recolhidos**: o que está inativo, cancelado, encerrado, arquivado ou ignorado de propósito (por uma opção, como Nunca considerar) fica numa seção no fim da lista, recolhida por padrão, com o nome e a contagem (ex.: **Arquivados (3)**); abre num toque. Vale para todos os apps da família. Aqui: `<details class="inativas">`, aberto só até sair do app: as **Inativas (N)** de Mais › Lojas, as **Escondidas (N)** das Ofertas (`#dealsInat`) e os cupons **Vencidos (N)** (`#ticketsInat`).
- **Caixas de seleção no visual do app**: nenhuma janela nativa do celular. Toda caixa de seleção abre pelo selectsheet.js; sugestões de texto (no lugar do `<datalist>`) e horários (sem AM/PM) também no visual do app; a caixa fechada igual aos outros campos (altura, cantos, seta), no claro e no escuro. Aqui: `select.field` (com a seta do app) e `data-sug="<nome>"` no campo, com as sugestões em `SUG_FONTES[nome]` (a lista `.sug-box` embaixo dele), nunca `list=`.

**Padrão da família**: as regras de todos os apps estão no `PADROES.md` (igual nos 8 repositórios; leia antes de mexer). Como cada uma é feita aqui:
- Ícones: `iconesTitulos` (`T_IC`, pelas palavras de `T_PAL`) e `iconesBotoes` (`B_PAL`), no `iniciar()`; o `tests/e2e/ec_familia.py` confere.
- **Reposição** (1.46.0, Mais › Reposição): o que se compra de tempos em tempos (`config.reposicao`), que na hora aparece no cartão **Hora de repor** da Minha lista; com as chaves de **Opções › Reposição** (`config.repor`, desligadas de início), o item pode ser escolhido entre os remédios do CronologIA (`remedios` no `share/cronologia/integracao.json`) e os consumíveis do InventarIA (`/api/integracao/consumiveis`, com a chave do `share/inventario/integracao.json`). Só o nome escolhido fica guardado aqui; mudar esses formatos exige mudar os outros apps junto (veja "Reposição" em `docs/tecnico.md`). 1.46.3: os consumíveis do InventarIA 1.82.0 vêm com `duracao_dias` (sem `quantidade`); o item da fonte leva `dias` e o **A cada** já vem com ela (`repFonte`: 30 → 1 mês, 7 → 1 semana).
- **Comprei hoje → Reposição → InventarIA** (1.49.0, com o InventarIA 1.87.0): na página, o `[data-comprei]` chama `repComprou(produto)`: o item da Reposição com o nome igual ou parecido (`repParecido`/`repChave`, a regra do `nome_parecido` do servidor) recomeça de hoje, o consumível do InventarIA com esse nome é avisado (`repAvisaInventario` → `POST /api/reposicao/comprado {nome, dias?}` → `inventario_comprado` → `POST <InventarIA>/api/integracao/consumiveis/comprado`, só com `repor.inventario` ligado; 404 de lá não é erro) e o cartão `#repComprou` pergunta **Dura quanto tempo?** (`REP_DUR`; a escolha grava `cada`/`unidade`, cria o item da Reposição se não havia, com `origem: inventario` quando é um consumível, e manda os `dias` ao InventarIA; **Agora não** fecha). A ferramenta `comprei` da CorrerIA faz o mesmo (`dura_dias`; a Reposição vai em `repor` no diário, que o `aplicar_diario` junta). Mudar o formato exige mudar o InventarIA junto.
- **Compras no EconomIA** (1.47.0, para o InventarIA 1.85.0): com `repor.inventario` ligado, o app grava `share/economia/integracao.json` (`app`, `nome`, `versao`, `gravado_em`, `url`, `ip_url`, `chave` própria em `/data/integracao.key`, `compras: /api/integracao/compras`; 600, atômico; desligado, some; nenhum dado da casa) e responde, fora do ingress e só com `Authorization: Bearer <chave>` (401 desligado ou chave errada), em `GET /api/integracao/compras?nome=` → `{versao, nome, na_lista, vezes, ultima, compras (as 5 últimas datas), reposicao: {cada, unidade, texto, proxima, na_hora} ou null}` (`compras_de`: o `norm` do nome contra a lista, o histórico e a Reposição) e `POST {nome, acao: lista | repor, dias?}` → o mesmo, com `texto` (`compras_fazer`: o `_ferr_por` e o `_ferr_repor` das ferramentas, o diário e a revisão; `dias` é a duração do consumível, `_dias_em_cada`; 400 `{erro}`). 1.48.0: o nome casa pelo igual ou pelo parecido (`nome_parecido`: o mesmo tipo, a primeira palavra das `palavras_busca`, sem o plural, e as palavras de um dentro das do outro; primeiro o que tem todas as do nome, depois o de menos palavras de diferença; `_compras_achar`), a resposta ganha `item` (o nome do item daqui que casou), `reposicao.nome` e `listas` (os nomes das listas prontas, só com mais de uma), e o `POST` aceita `lista`; o Pôr na lista e o Repor usam o item parecido que já existe. Mudar o formato exige mudar o InventarIA junto.
- **Falar** (1.46.0): o cartão dele em Integrações, depois do IA, com os textos dos outros apps (Pronto para ouvir · Transcreve com…, **Fala para texto** com **Automático: nome**, **Verificar de novo**, que lê os motores na hora com `?novo=1`, e **Como configurar**); as perguntas prontas da Conversa no meio, uma por linha; um site citado na tela é um link que abre o site (`a.site`).
- **Sub-opções**: o que só vale com uma chave ligada fica num quadro recuado logo abaixo dela (`.sub-op > .sub-box`: a IA embaixo de Usar IA, a lista `#sensLista` embaixo de **Criar sensores**).
- **Abas**: quando as abas não cabem na largura, a ponta de onde há mais some aos poucos, com uma seta (`marcaAbas`, `.abas-wrap`).
- Contrair e expandir: `aplicaDobras` e `alternaDobra`; a chave é o id do cabeçalho, em `economia.fechadas` no localStorage.

Aqui não há aviso no celular ainda (o **Avisar no celular** da rotina fica de fora da tela até existir; quando entrar, é o componente da família: Quem recebe, Testar no meu celular, o horário e o A cada, como no GerencIA). O `config.yaml` não tem `panel_admin`: fica como está, no padrão do Home Assistant (o painel só para administradores), até o dono decidir outra coisa. A ação principal do meio é o **Buscar** (não há outra aba Buscar); Integrações põe as integrações próprias (Shopee, Google, Brave, Mercado Livre, Instagram, Lista do Home Assistant) entre o Uso da IA e os Sensores, e o Falar fica dentro da IA do Home Assistant (**Para falar**); a cor da casa em `config.json` (`cor`, `cor_dia`; `corDaCasa()` na página, com a cópia do aparelho em `ofertas-bairro:ui` só para o script do `<head>`); a paleta em `CORES` (as regras `:root[data-cor]` geradas das 12 cores); a Conversa ocupa uma entrada no histórico no celular (`histChat`, `fechaChat(depois)`).

1.54.3 (o dono: "revisar as 20 perguntas padrões da IA, tem algumas muito específicas"): as **perguntas prontas** da Conversa (as 6 à vista e as 20 do Mais perguntas, `PERG_APP`) são gerais e valem em qualquer casa: nada de itens, valores, lojas ou nomes inventados («Comprei o pão», «Quanto custa o arroz em cada mercado?»); o pedido com o detalhe é o que a pessoa escreve. Vale em todos os apps da família.

## Ideias combinadas

As duas que o dono quis (em 29/11/2026: "pode desconsiderar todos, menos esses"), os descontos fixos por loja e o custo
do deslocamento no roteiro, foram feitas na 1.70.0. As outras (Promoção de verdade? na tela, Hora de estocar, dia da semana
de cada loja, reduflação, resumo semanal no celular, orçamento do mês, alerta de preço-alvo e o papel toalha com tamanho
errado) ficaram de fora: não proponha de novo.

**Teclado no celular** (1.46.5): em `economia/pagina/teclado.js` (embutido pelo `tools/montar_pagina.py`, como o `textareas.js`), o `tecladoCalmo` (o mesmo código do `teclado.js` dos outros apps): com o foco num campo de texto, ou quando o teclado muda a altura da tela, as páginas em volta do app (a do Home Assistant) voltam para o começo; a página do próprio app não é tocada.

1.48.1: na Conversa, no celular (`noCelular()`: `(hover: none) and (pointer: coarse)`, o dedo como jeito principal), o Enter é uma linha nova e o botão envia (`enterkeyhint="enter"`); com teclado de verdade, o Enter envia. Vale em todos os apps da família. Na Minha lista, o Histórico (`#histBtn`) e o Código de barras (`#codBtn`) são quadrinhos (`.ler-tile.hist-btn`) da `.ler-tiles`, na linha de baixo (os da IA levam o `so-ia` cada um). Os vinhos das sugestões ficam em `"Vinhos"` no `tools/itens_marcas.py`.

1.51.0: as lembranças da casa (a Memória da IA do CorrerIA 1.28.0, em `share/correria/lembrancas.json`: `{lembrancas: [frases]}`) vão na frente de toda instrução da IA daqui, logo depois da guarda, só com a opção CorrerIA ligada: `lembrancas_da_casa()` no server.py (relido uma vez por minuto; `ECONOMIA_LEMBRANCAS` troca o arquivo nos testes), usada no `chamar_ai_task`.

1.52.0 (o dono: "e se eu não usar o CorrerIA e só decidir usar o InventarIA e o ResolvIA?"; "memória compartilhada"; "deixa claro na observação das opções que a memória é compartilhada"): a **Memória da IA** é uma só, da casa, de todos os apps, em `share/familia/memoria_ia.json` (`{versao: 1, gravado_em, lista: [{id, texto, em, app, quem?}]}`, até 60 frases de 240 letras, 600; `MEMORIA_IA_ARQ` troca o arquivo nos testes), e não depende mais da opção CorrerIA nem do arquivo do CorrerIA (o `share/correria/lembrancas.json` acabou). `economia/app/memoria_ia.py` (igual nos quatro apps em Python); no server.py, `MEMORIA_ARQ` (a pasta acima do `OFERTAS_SHARE`), `lembrancas_da_casa()` = `memoria_ia.para_a_ia` (no `chamar_ai_task`), `memoria_estado()`, `memoria_mudar(c, quem)` e as rotas `GET`/`POST /api/memoria-ia` (`{acao: nova, texto}` | `{acao: apagar, id}` → `{lista, max}`; 400 `{erro}`); na página, a seção `#memoriaIa` (`so-ia`) logo antes do Falar (`carregaMemoria`, `pintaMemoria`, `mudaMemoria`; o modo exemplo imita). É dado da casa na pasta share do Home Assistant, sem chave nem senha. Testes: `tests/test_memoria_ia.py`, `tests/test_memoria_ia_api.py`, o trecho no `tests/test_ia.py` e `tests/e2e/ec_memoria.py`. O texto do cartão é o mesmo em todos os apps: «Uma memória só, da casa, compartilhada por todos os apps: o que você escreve aqui a IA lembra em toda conversa, em qualquer um deles.» A memória não entra no Exportar nem no Começar do zero de um app.

1.52.1: a vez de gravar a Memória da IA entre os apps (`memoria_ia.py: `_vez``: uma pasta `memoria_ia.json.trava` ao lado do arquivo, criada num passo só; espera até 3 s, tira a que ficou de um app que caiu, há mais de 10 s, e sem a vez grava assim mesmo; o arquivo temporário leva um sufixo ao acaso). Antes, dois apps gravando no mesmo instante liam a mesma lista e um apagava a frase do outro (num teste com 40 gravações simultâneas, uma se perdia). Um caminho que não é uma pasta não prende o app (espera só o prazo).

1.52.2 (o dono: "esses campos com scroll quebram as pernas"): o campo da Memória da IA cresce com o texto (`field-sizing: content`, até 40vh), sem rolagem dentro dele; uma linha continua com 50 px e o tamanho puxado pelo canto continua guardado.

1.52.2: a Conversa abre sempre no chat (`abreChat` zera `CHAT.menu`, `CHAT.rapidas` e `CHAT.ed`; o `ec_chat` confere).


1.53.0: as ferramentas `mudar_item`, `nova_lista` e `guardar_cupom` (diários `campos`, `nova_lista` e `cupom`).

1.54.0: **Selecionar** na Minha lista (`SELL`, `entraSel`, `saiSel`, `pintaSel`, `selFaz`, `#selBar`; o histórico como o do Comparar) e o `mudar_item` com `lista` e `setor: automatico` (ver `docs/tecnico.md`; teste `ec_selecionar`).

1.54.4 (a revisão dos padrões da família, `PADROES.md`: todo botão com texto tem ícone): `bIc(k)` (o `<svg class="b-ic">` de um `T_IC`) nos botões feitos depois do `iniciar()`, que o `iconesBotoes` não alcança: o **Mandar encarte** e o **Adicionar site** do `#semPrecos`. O `ec_ofertas` confere.

1.55.0 (o dono, no ResolvIA: "Tirar foto não funciona (abre a galeria) e Escolher fotos… nada acontece"; "veja se esse bug tem em outros apps"): o app do Home Assistant no Android ignora o `capture` e perde o que se escolhe com `multiple` (`haAndroid()`). O **Tirar foto** do clipe da Conversa abre a câmera do app (`abreCam('chat')`, a mesma do Código de barras, `#codCamUI.livre`: sem a guia, sem o Escolher foto e sem ler o código; o botão manda a foto para o `poeArqs`); sem câmera (http) ou sem permissão, o seletor (`escolheArqChat`). No Android, os `#encArq`, `#fotoArq` e `#cupArq` (no `iniciar()`) e o Escolher fotos da Conversa ficam sem `multiple`. O `ec_chat` confere a câmera (com um `getUserMedia` de mentira).

1.56.0 (o dono: "do mesmo jeito que criamos esse agrupar por… [nos Consumíveis do InventarIA]… a gente precisa adicionar ele em outros locais"): Minha lista › Agrupar por: `#listaAgrupar` (`pintaAgrupar`: o título `.agrupar-l` com `data-agrupar-dobra`, `ui.agruparFechado`; o `.seg.agrupar-seg` com `data-agrupar`, `ui.agrupar`; fora do Selecionar), `opcoesAgrupar` (Nenhum, Onde comprar com mais de um setor ligado, Loja), `gruposLista` (Onde comprar pelo `setorDe`; Loja pelo `lojaDe`, a escolha, a melhor compra ou o mais barato, como o `precoResumido`) e, no `pintaLista`, o `cartao` de cada item dentro dos grupos (`li.wish-grp` com o `.grp-h`, `data-grupo`, `ui.gruposLista`). Teste: `tests/e2e/ec_agrupar.py`.

1.57.0 (o dono: "cada tela tem tamanho de fonte diferente… documenta nos padrões.md e aplica ele em todos os apps"): o `.agrupar-l` no padrão do **O alto das listas** do `PADROES.md`; o `opcoesAgrupar` com o `nenhum` por último e o `agruparLista` começando na primeira. Nos testes visuais, o `pagina(..., agrupar="nenhum")` do `base_e2e.py` (o `ec_agrupar` passa `None`). Teste: `ec_agrupar`.

1.58.0 (o dono, às ferramentas que faltavam para o CorrerIA: "pode seguir em todas"): o **histórico de preços** (a ideia «Promoção de verdade?»): `anotar_precos(cfg, of, hoje)` (chamado pelo `gravar_json` quando o arquivo é o `OFERTAS`; o `mais_barato` de cada item do `dados_lista`, o menor do dia) grava `/data/precos_dia.json` (`{norm(produto): {nome, dias: {AAAA-MM-DD: [preço, loja]}}}`, até 400 dias e 600 itens; no `ARQ_BACKUP`, no restaurar e no zerar) e a ferramenta `historico_precos` (`produto` opcional: `_ferr_historico_precos`, `_resumo_precos`, `_contra_media`; sem produto, os itens da lista com o de hoje contra a média, o que mais caiu primeiro). Para a etapa Promoção de verdade das rondas do CorrerIA 1.41.0. Na tela ainda não aparece. Teste: `test_historico_precos` no `tests/test_correria.py`.

1.59.0 (o dono: "pode adicionar esses também"): as ferramentas `lojas` (leitura: as acompanhadas e as inativas do `redes_acompanhadas`, por tipo, com a distância), `mudar_loja` (`loja`, `acompanhar`: o `_aplicar_loja`, o `lojas.ignorar` e o `lojas.manter` de Mais › Lojas; o diário `loja`, que o `aplicar_diario` junta) e `buscar_agora` (grava, para esperar o Sim; `itens` opcional, até 8 da lista: o `buscar` ou o `buscar_itens` da tela numa thread, pelo `buscar_agora_correria`, fora do `FERR_IMPL`; uma busca rodando não começa outra; sem CEP, erro). Para a etapa Preços de hoje das rondas do CorrerIA 1.41.0. Testes: `test_lojas_e_mudar_loja` e `test_buscar_agora` no `tests/test_correria.py`.

1.60.0 (o dono: "Histórico de preços na tela do EconomIA: hoje só a IA vê; um gráfico no item da lista. Pode seguir"): o `api/estado` leva `precos_dia` (`precos_da_tela`: `{produto: [[dia, preço, loja]]}` dos itens da lista com dois dias ou mais, os últimos 120); na página, `PRECOS_DIA`, `contraMedia` e o `blocoHistorico(x)` no `cartao` (entre o `detalhesCompra` e o `blocoSimilares`): um `details.i-det.i-hist` (`data-det="<item>|hist"`, aberto no `DET_ABERTO`) com o título «Histórico de preços · 13% abaixo da média», o `svg.hist-graf` (a `.hist-linha`, a `.hist-media` tracejada e o `.hist-ponto` de hoje; o tempo no eixo de baixo), as datas (`.hist-datas`) e as duas linhas (hoje e a média; o menor e o maior); com menos de 7 dias, o aviso de poucos dias. Testes: `tests/e2e/ec_historico.py` e o `test_historico_precos`.

1.61.0 (o dono, à nota de compra numa foto só: "pode fazer todos"): a ferramenta `comprei` com `preco_pago` e `loja` (o que a pessoa disse ou a nota traz): `anotar_pago` grava `/data/pagos.json` (`{norm(produto): [[dia, preço, loja]]}`, as últimas 40 de cada, até 600 itens; no `ARQ_BACKUP`, no restaurar e no zerar; fora do `config.json`, que a página regrava), também numa compra já anotada; o `historico_precos` de um item diz «Você pagou: …» (`pagos_de`). A CorrerIA 1.42.0 usa na nota de compra (lê com o `ler_arquivo`, lança no GerencIA e anota aqui). Teste: `test_comprei_com_o_preco_pago` no `tests/test_correria.py`.

1.62.0 (o dono, à nota de compra numa foto só: "faz primeiro o lote 1"): o `ler_arquivo` do CorrerIA com `nota: true`: `ler_nota_correria(bruto, mime, dica)` (o `instrucoes_nota`, a chamada «EconomIA: ler nota» pela IA de fotos; a foto sai da pasta de mídia no fim) devolve a loja, a data (só uma que existe, até hoje), o total (o da nota ou a soma) e o preço de cada item, com «[na lista: «nome»]» nos que casam pelo `nome_parecido`; nada fica guardado, e o pedido manda deixar de fora CPF, nome, endereço e cartão (a saída não tem campo para eles). A CorrerIA 1.42.0 propõe o `gerencia_lancar` com o total e o `economia_comprei` de cada item da lista. A consulta da nota na SEF/SC pelo QR code não foi feita: daqui não deu para conferir se a página abre sem verificação de robô. Teste: `test_ler_arquivo_a_nota_de_compra` no `tests/test_correria.py`.

1.63.0 (o dono: "Preço do combustível (ANP) no EconomIA. Pode seguir também"): `economia/app/anp.py` (os arquivos das quatro últimas semanas da pesquisa de preços da ANP, lidos linha a linha; só a cidade do CEP fica guardada, em `/data/combustivel.json`), `combustivel_estado(buscar)` e `combustivel_buscar` (em segundo plano, com o robots.txt conferido pelo `agreg_permite`; de novo só com mais de `COMB_DIAS` 3 dias), a rota `GET /api/combustivel[?buscar=1]`, a ferramenta `combustivel` (`produto` opcional) e o cartão **Combustível** em Mais › Casa (`#combustivel`, `carregaComb`, `pintaComb`). Conferido em 28/11/2026: o robots.txt do gov.br deixa abrir os arquivos e o formato é o do arquivo de verdade (ponto e vírgula, DD/MM/AAAA, vírgula decimal). Ver "Combustível (ANP)" em `docs/tecnico.md`. Testes: `tests/test_anp.py` e `tests/e2e/ec_combustivel.py`.

1.64.0 (o dono: "Pq cada coisa que tento usar na IA não funciona?… Eu te pedi uma análise aprofundada"; à auditoria da tela contra as ferramentas: "Segue"): as ferramentas `opcoes`, `mudar_opcoes`, `esconder_oferta`, `nunca_mostrar`, `clube`, `escolher_loja`, `apagar_cupom`, `tirar_da_reposicao`, `editar_lista` e `fazer_backup`; cada mudança entra no diário como `refaz` (`_refaz`, o `aplicar_diario` roda a mesma ferramenta de novo). Ficam só na tela, de propósito: as chaves das integrações (Shopee, AliExpress, Google, Brave, Instagram, Mercado Livre), o Usar IA e a IA de cada uso, a opção CorrerIA, adicionar o site de uma loja (o app confere o site na hora, com o robots.txt), o Comparar com IA (as fotos), restaurar, importar e Começar do zero. Ver "1.64.0, o que só a tela fazia" em `docs/tecnico.md`.

1.65.0 (o dono, no CorrerIA: "colocar algumas coisas do tipo agora com os dados da tela cheia, para que o correria vire uma centralzinha de infos"; à pergunta do que entra: "Resumo de cada app"): a ferramenta de leitura `agora` (logo depois da `lista`; `_ferr_agora`, `AGORA_MAX` 8): `{linhas: [{texto, detalhe?, tom?}], total}`, o que está na hora de repor e ainda não está na lista (como o Hora de repor da Minha lista) e quantos itens a lista tem. Não conta como uso (o CorrerIA 1.52.0 pede a cada minuto). Ver "1.65.0, o agora" em `docs/tecnico.md`. Testes: `test_1_65_agora` e o `test_rota` no `tests/test_correria.py`.

1.65.1 (o dono, no Agora do CorrerIA: "faltou ícones… o ícone da lista de compras, ícone do remédio"): cada linha do `agora` leva o `tipo` (`repor` ou `compras`), que o CorrerIA 1.53.0 transforma no ícone. Teste: `test_1_65_agora`.

1.66.0 (o dono: "o restaurar backup deve estar dentro de um botão de backups, igual o ver versões"; "começar do zero é começar do zero mesmo, fora as configurações"; "botões de apagar devem ser sempre assim nesse tom vermelho"; "em vez de escrever desligado… colocar o que o recurso faz"; "o correria serve para whatsapp e qualquer agente com MCP"): a janela da família (`abreJanela`, `fechaJanela`, `#janela`, uma entrada `{janela: true}` no histórico) com os Backups (`#bkVer`, ao lado do `#bkCriar`) e as Versões anteriores; o Começar do zero tira da lista do HA o que o app pôs lá (`_sincronizar_logo` no `/api/zerar` e nas restaurações; o `sincronizar_lista` esquece o uid do que ele mesmo tirou); o `.perigo` com o contorno vermelho; as frases das chaves sem «Ligado»/«Desligado»; o sensor da IA só com o Usar IA. Ver "1.66.0" em `docs/tecnico.md`.

1.66.1 (o «Como escrever» do PADROES.md: "uma ideia por frase; até 20 palavras"): as frases de mais de 25 palavras da tela ficaram mais curtas (o `#bannerTxt` do exemplo; o `ec_buscar` confere).

1.67.0 (a revisão dos padrões da família, o PADROES.md: «Nova coisa no fim da lista», os campos das janelas, o alto das telas, os cabeçalhos e «Apagar sempre em vermelho»): o **Nova reposição** (`#repNova`) no fim da `#repLista` abre o `#repForm` na janela da família (`abreRep`, o `JN.aoFechar` devolve o formulário ao `#repFormCasa`); os `.jn-campo` com o `.jn-tit` e o **A cada** que fecha (`pintaCada`, `alternaCada`); o `#screenTitle` com o `.tela-ic` de 44 px e 34 px; os cabeçalhos com 700 23 px e o `.h-ic` de 38 px; **Tirar da lista**, **Tirar**, o `.rm-apagar` do cupom e o ícone do Copiar. Ver «1.67.0» em `docs/tecnico.md`. Testes: `ec_reposicao` e `ec_lista`.

1.67.1 (o dono: "se eu clico em voltar enquanto está gravando não deve sair do app, só deve parar de gravar"; "se cliquei no botão anexos e clico em voltar, ele deve fechar a parte de anexos e não sair da tela"; "tirar o botão cancelar dessa parte em todos os apps"; "tira de todos os apps essa merda de recurso de abrir automático o teclado"): a gravação ocupa uma entrada no histórico (`gravNoHist`, `gravForaHist`, `histGrav`, `GRAV_VOLTA`) e o Voltar só para de gravar; com o menu do clipe ou as perguntas prontas abertos na Conversa, fecha só isso e devolve a entrada `chat`; o `tecladoCalmo` ganhou o «nada abre o teclado sozinho»: no celular (`(hover: none) and (pointer: coarse)`), o `HTMLElement.prototype.focus` num campo de texto só vale com um campo com o foco agora ou há menos de 1 s, ou depois do toque no campo, no rótulo dele ou numa área `[data-escrever]`; o `focusin` tira o foco que o navegador põe sozinho (a primeira caixa de um `<dialog>`) (no `teclado.js`). Teste: `ec_chat`.

1.67.2 (PADROES.md: a primeira aba é o Agora; o dono, à pergunta «Minha lista ou Agora?»: "Agora"): a aba `lista` se chama **Agora**, com o relógio (`TITULOS.lista`, o `#screenTitle`, o `IC_LADO.lista` e o `aria-label` do `#v-lista`); o `TELAS_CHAT` do server.py e os textos que falavam da Minha lista dizem Agora. O id da tela continua `lista`.

1.67.3 (o dono: "na primeira vez que eu clico em voltar até funciona, na segunda ele sai"): `ovQuer`, `ovChat` (no `pintaSug` e no `pintaArqs`: a entrada `ov`), `histOv` e o `OV_VOLTA`; o `fechaChat` volta todas as entradas da Conversa. A entrada do microfone e do menu do clipe é posta no toque que os abre e tirada quando fecham pelo botão; o `popstate` nunca põe entrada (o Chrome pula a entrada posta sem um toque e o Voltar seguinte saía do app). O `.mem-del` vermelho.

1.67.4 (o dono: "aqui o botão deve se chamar adicionar na memória, em todos os apps"): o `#memSalvar` diz «Adicionar na memória», com o +.

1.67.5 (a revisão tela por tela contra o PADROES.md; o dono: "nosso foco agora é estabilizar os apps arrumando coisas fora do padrão, telas desorganizadas"): o `#listaAgrupar` antes da `.lista-barra`, que começa pelo `#listaN` (a contagem) e tem o `#visLista` só com os ícones, o `#cmpBtn` (só o ícone até 430 px) e o `#selBtn` sem caixa, na cor do app; o cabeçalho `.sec-head.opps-h` das Oportunidades; o `.menu-list` num cartão; o `.group > h3` no estilo do título de campo, com o ícone do `iconesGrupos` (`G_PAL`, também depois do `pintaRoteiro` e das Lojas); o Salvar do `#ondeForm` na largura do cartão.

1.68.0 (o dono: "busca rápida de uma config, vale para todos os apps"; "busca rápida de memórias cadastradas vale para todos os apps"; "deixar o buscar igual os outros apps, direto num campo em cima"; "se eu altero algo e clico em fechar ou voltar, deve perguntar se quero mesmo descartar sem salvar ou salvar as alterações"): a busca rápida (`#cfgBusca`, `#cfgBuscaIn`, `#cfgBuscaX`, `#cfgBuscaNada`, `CFG_Q`, `aplicaBuscaCfg`: com algo escrito, os quatro `mp-*` de Configurações à vista e as abas escondidas; o cartão que não casa ganha a `.busca-fora`, sem mexer no `hidden` das opções; `#memBusca` com `aplicaBuscaMem`, com duas frases ou mais; `dobraTxt`); o `irPara` mostra o campo só em Configurações e limpa ao sair. A pergunta de salvar na janela da família (`JN.foto` e `JN.salvar` no `abreRep`; `fotoJn`, `mudouJn`, `pedeFechar` no X, no fundo, no Esc e no Cancelar; `#sairJn` com `sairDescartar` e `sairSalvar`; no `popstate`, o `history.forward()` com o `JN_PULA`). Teste: `tests/e2e/ec_reposicao.py`.

1.69.0 (o dono: "pode eliminar para sempre essa linha… ocupa espaço desnecessário, em todos os apps"; "no resolvia está sem bordas nas configs, o correria está excelente"; "em tela grande os botões lá de cima com labels"; "o botão de conversar deve abrir na lateral e não em tela nova"; "em nova linha mas à direita, gostei, faz assim"; "fui tentando usar tab, mas o tab foca em expandir/retrair, quando nunca deveria… muda da tela atrás"): o `#sync` só com a busca velha (`pintaSync`); no computador, saiu o `.panel` sem borda, o `.top-lbl` nos `.mic-top` do `.top-acts`, o `.chat` na lateral direita e os `.row-form` com 280 px à direita (também o `#mp-dados .row-form.dois`); o `pagina/teclas.js` (o do ResolvIA, no `IGUAIS` do `tools/montar_pagina.py`, chamado com `#janela .janela, #sairJn .sair-caixa, #chat`), o foco na `.janela` ao abrir (`abreJanela`) e o `tabIndex = -1` nos títulos que fecham (`aplicaDobras`, o `.grp-h`, o Agrupar por e o A cada). Os testes que liam o `#sync` (`ec_buscar`, `ec_busca_velha`) mudam no fechamento.

1.69.1 (o dono, com o print do rodapé do Mais: "Que explicação inútil é essa no rodapé?"; "Coloca a versão e objetivo e não coisas técnicas"; "Isso já não é até em nossos padrões?"): o `#maisPe` com a versão e a linha do Sobre, só no menu Mais (`hidden` em toda `ui.maisTela`). Teste: `ec_mais`.

1.69.2 (o dono, com o print de uma janela: "Esses botões de cores iguais quebram, os botões de adicionar/salvar devem ficar com outra cor, verde talvez, isso vale para todos os apps, pega um verde padrão que não tenha nas cores dos temas"): o botão cheio da ação principal em `#1e8e3e` com o texto branco (`var(--acao, #1e8e3e)`), fora da paleta; o PADROES.md diz isso em «A cor só no que importa».

1.70.0 (o dono: "as duas ideias combinadas: os descontos fixos por loja (cartão, cashback); o custo do deslocamento no roteiro, pelo preço do combustível que o app já busca vezes os quilômetros. Parte para este"): `config.descontos` (`{rede: {pct, como}}`; `desconto_pct`, `valor_loja` no `totais_por_loja` e no `dados_lista`; na página, `descDe`, `comDesc`, o `precoDe` com o `x.desc`, o `botaoDesc` de Mais › Lojas e a janela `abreDesconto`/`salvaDesconto`) e `config.roteiro.carro` (`{ligado, km_l, combustivel, litro}`; `kmRota`, `precoLitro`, `custoDesloc`, o `pl.custo` no `avaliaPlano`, no `melhorPlano` e na recomendação; a chave `#rotCarro` e o quadro `#rotCarroOp`; no servidor, `carro_cfg` e `preco_litro` no Roteiro da ferramenta). Ferramentas: `desconto_loja` e o `mudar_opcoes` com `carro`, `consumo_km_l`, `combustivel` e `preco_litro`. Ver «1.70.0» em `docs/tecnico.md`. Testes: `test_1_70_desconto_e_combustivel` e `ec_desconto_carro`.

1.70.1 (o dono: "No teclado tecla para cima e para baixo deveria de fato subir e descer a linha, vale para todos os apps"): o `teclas.js` (igual em todos) leva a seta para cima e para baixo à opção da linha de cima ou de baixo, a mais perto na mesma coluna (pelas posições na tela), e sem linha ali, numa janela, ao campo de antes ou ao seguinte (`pararEm(volta, ronda)`, sem dar a volta); o PADROES.md diz isso em «Teclado no computador» e, em «Tela grande», que os dois cartões de uma linha ficam com a altura do maior.

1.70.2 (o dono: "Tipo se eu apertar f2 ele abrir o adicionar, f4 ele clica no salvar"): o `teclas.js` (igual em todos) com o F2 (a opção `adicionar`: o seletor do + ou uma função; só sem janela aberta) e o F4 (`botaoPrincipal`: o botão verde, `PRINCIPAL` conferido pela cor `VERDE`, da janela de cima ou, sem janela, do `CARTAO` onde está o foco; o campo com o foco faz o `blur` antes, para entregar o `change`); no `pointerover`, o `title` com a tecla («Salvar (F4)»). O PADROES.md diz isso em «Teclado no computador». Aqui o F2 vai ao Agora com o foco no campo do produto novo (o `#novoItem`) e o `principal` é `button.btn`.

1.71.0 (o dono: "Em todas as telas de configurações, algum atalho para expandir e retrair TUDO"; "Botões de novo/adicionar xxxxx deve ter uma cor fixa entre os apps, pode ser cor laranja"; "A borda dos botões quando passa com o mouse está estranha… pode tirar"; "O agrupar por deve sempre aparecer, mesmo quando só tem 1 item"): o `pagina/dobrartudo.js` (igual em todos os apps; no `IGUAIS` do `tools/montar_pagina.py`) com o `#cfgDobrar` embaixo do `#cfgBusca` (o `irPara` mostra só em Configurações); o `button.btn.nova` (`#d9480f`) no Adicionar item, nos dois `type="submit"` Adicionar, no `#fotoAdd`, no `#repNova`, no `#memSalvar` e no Adicionar das perguntas; saíram os `:hover` do `.ghost`, do `.pick`, do `.copy`, do `.opp`, do `.ler-tile`, do `.menu-row` e do `.uplink`; o `pintaAgrupar` com um item. E (o dono: "Cadê o x no final das buscas… quando eu começo a digitar?"; "Documentar isso como padrão"): o `input[type="search"]::-webkit-search-cancel-button` pintado como o X da família (cinza, 36 px de toque, `opacity: 1` também sem o foco), e escondido onde o app desenha o X dele; o PADROES.md diz isso em «O X no fim de toda busca».

1.72.0 (o dono: "Só pressionar Scroll do meio no menu lateral deveria abrir uma nova página, mas nada acontece"): o `pagina/abanova.js` (igual em todos os apps; no `IGUAIS` do `tools/montar_pagina.py`) ligado depois do `dobrarTudo`; no `pintaLado`, o `data-caminho` de cada linha (`/`, `/roteiro`, `/ofertas`, `/mais`, `/ofertas/<categoria>`); o `abrirCaminho` lê o `home-assistant/properties` e abre a tela depois de os dados chegarem.

1.72.1 (o dono: "Deixa o abrir e o fechar ao lado da busca nas telas de configs dos apps"; "não deixa ele avulso, coloca uma linha e na direita coloca a opção"; "O voltar deve fechar a tela"): o `#cfgLinha` (`.busca-linha`) com o `#cfgBusca` e o `.dobrar-tudo#cfgDobrar` ao lado (o placeholder «Procurar»; o `irPara` mostra o `#cfgLinha` só em Configurações); o `.dobrar-linha` com a linha fina e sem nada com o botão escondido; no `popstate`, com a pergunta aberta (`sairAberto()`), o Voltar fecha a janela sem salvar (`fechaJanela(true)`).

1.73.0 (o dono: "faltou o abrir tudo e fechar tudo dentro das telas de cadastro do + principal"; "ou fazer assim, definir um padrão e aplicar em todos os apps", com o print do Novo quadro do CorrerIA; "nas telas de configurações o abrir tudo e fechar vale para todas as abas e não só a aba selecionada"): o `dobrartudo.js` (igual em todos) põe sozinho, logo depois do título de cada janela, a `.dobrar-linha.dt-janela` com o botão (`data-escopo="^…"`: a janela do botão, achada de novo pela posição quando a janela é desenhada de novo), e com o `data-todas` avisa o app (o evento `dobrartudo-todas`, `liga` e `espera`) para desenhar por um instante as outras abas. Aqui: `dobrarTudo.observar(document, {janelas: [{janela: '.jn-corpo', cabeca: '', cabecas: '.jn-campo.dobravel > [aria-expanded]'}]})`; nas Configurações, o `data-todas` no `#cfgDobrar` (o evento `dobrartudo-todas` mostra os quatro `mp-*` e o `aplicaBuscaCfg` volta à aba).

1.73.1 (o dono: "fizemos o recurso de com o clique do scroll abrir nova janela, não está funcionando"): o `abanova.js` (igual em todos) só aceitava o painel `/app/<slug>` e o `/hassio/ingress/<slug>`; pela barra lateral do Home Assistant o painel do app é `/<slug>` (o `frontend_url_path` do painel é o slug do app), e o `base()` devolvia null. O `PAINEL` aceita os três e a aba abre no mesmo painel em que o app está; dentro de outro app (a página em volta em `/api/hassio_ingress/`, `OUTRO_APP`), nada abre. Teste: `tests/abanova.test.mjs`, pelo `tests/test_abanova.py`.

1.74.0 (o dono: "colocar os filtros e o agrupar por dentro de algum card para ficar com as bordas padrões dos apps"; "agrupar e filtrar dentro de cards padrões"; "se as opções aparecem na barra lateral na tela, não faz sentido aparecer no mais, ajustar isto em todos os apps"; "se eu clico em adicionar dentro da lista de compras ele deve já sugerir por padrão a lista de compras… vale para todos os apps"): o `#listaAlto` (`.alto-lista`: o fundo, a borda, os cantos e o respiro do `.panel`) em volta do `#listaAgrupar`; o `pintaAgrupar` esconde os dois juntos e roda antes da lista vazia. O Mais (Casa, Lojas, Reposição, Configurações, Sobre) não tem nenhuma tela da barra lateral (Agora, Roteiro, Ofertas, Mais): fica igual no celular e no computador. O Adicionar (o `#addForm` e o F2) já põe o item na lista aberta (`listaAtual()`). Não há botões de subir e descer. Testes: `tests/test_painel_padroes.py`, `ec_agrupar` e `ec_desktop` (os visuais não rodaram aqui: sem o Playwright).

1.75.0 (o dono, com o print da barra da Conversa larga: "em modo tela cheia pode colocar os labels nos botões, isso vale para todos os apps"; o PADROES.md, em **Conversa**): o `.cb-n` em cada botão do `#chatForm` (o `#chatMicN` muda para Pronto no `pintaMicChat`), que o `@container` do `.chat-form` mostra a partir de 600 px.

1.75.1 (o dono, com o print de uma janela no computador: "esses scrolls dos apps são muito feios, não tem como melhorar?"; o PADROES.md, «Rolagem fina»): no fim do `<style>` do `pagina/painel.html` (a fonte; o `tools/montar_pagina.py` leva para a página do add-on), o `@media (hover:hover) and (pointer:fine)` (no celular, a do aparelho) com o `*::-webkit-scrollbar` (10 px; o `-thumb` no `color-mix` do `currentColor` a 22%, com a borda transparente de 3 px e o `background-clip: padding-box`; o `-track` e o `-corner` transparentes; o `-button` escondido) e, só onde não há `::-webkit-scrollbar` (`@supports not selector(...)`, o Firefox), o `scrollbar-width: thin` e o `scrollbar-color`. Saiu o `scrollbar-width: thin` do `#lado`: no Chrome 121 ou mais novo ele passa por cima do `::-webkit-scrollbar` e as setas voltam. A `.listas-bar` e as `.mais-abas` continuam sem barra. Teste: `tests/test_rolagem.py`.
