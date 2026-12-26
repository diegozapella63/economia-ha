# EconomIA: instruções para quem continua o projeto (pessoa ou IA)

> Leia também o `PADROES.md`: os padrões da família, iguais em todos os apps. Este arquivo diz o que é só deste app e como cada padrão é feito aqui. O que mudou em cada versão (o pedido do dono e os nomes das funções) está no `HISTORICO.md`: procure nele (grep) antes de mexer numa parte; a versão nova entra no fim dele.

Leia isto antes de mexer. Vale para o Codex, o Claude ou qualquer outro assistente. O dono do projeto é o Diego
(diegozapella63), escreve em português do Brasil e espera respostas, textos de tela e documentação em português.

## O que é

App (add-on) do Home Assistant que compara a lista de compras da casa nas farmácias, mercados e pet shops perto do CEP
e no online. Faz parte de uma família de apps do mesmo dono, com o mesmo visual e as mesmas regras:
ResolvIA (tarefas), CronologIA (agenda), GerencIA (finanças), InventarIA (cômodos e equipamentos), MemorIA (anotações)
e CorrerIA (os apps no WhatsApp, no Claude e no Gemini: com a opção ligada, usa as ferramentas daqui; veja "CorrerIA" em
`docs/tecnico.md` e o contrato no CONTRATO.md do `diegozapella63/correria-ha`).

- `economia/app/server.py`: o servidor, **só biblioteca padrão do Python** (sem pip, sem dependências). Serve a página
  pelo ingress, faz as buscas, guarda tudo em `/data`. `voz.py`: o Falar (fala para texto do Home Assistant).
  `seguranca.py`: os cabeçalhos de segurança de toda resposta e a CSP da página (só rodam os scripts do próprio app),
  **o mesmo arquivo dos outros apps em Python** (o `tools/iguais.py` confere).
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
tests/run.sh                                              # unitários e integração (só Python)
tests/e2e/run.sh                                          # visuais (um arquivo por assunto; pip install playwright; python3 -m playwright install chromium)
tests/run.sh --cobertura                                  # cobertura de linhas do servidor (98%; o GitHub exige 97%)
python3 tools/cobertura_tela.py [ec_lista ...]            # cobertura da tela (linhas, caminhos e funções), pelos visuais
python3 tools/montar_pagina.py --conferir                 # a página do add-on está em dia com a fonte?
python3 tools/prints_readme.py                            # refaz as imagens do README (docs/*.png), com o exemplo embutido
```

Para abrir o painel fora do Home Assistant (dados numa pasta qualquer):

```bash
OFERTAS_DATA=/tmp/economia OFERTAS_PORT=8099 OFERTAS_ALLOW_ALL=1 python3 economia/app/server.py
```

Variáveis só para testes: `OFERTAS_VTEX_TESTE` (lojas VTEX falsas), `OFERTAS_ML_API`/`OFERTAS_ML_AUTH` (Mercado Livre),
`OFERTAS_OFF` (Open Food Facts), `OFERTAS_SHOPEE_API`, `OFERTAS_ALIEXPRESS_API`, `OFERTAS_OVERPASS`, `OFERTAS_GOOGLE_PLACES`, `OFERTAS_BRAVE`,
`OFERTAS_GRAPH`, `OFERTAS_RDAP_BR`/`OFERTAS_RDAP_COM` (desde quando existe um site), `OFERTAS_HA_API`/`OFERTAS_HA_WS`, `OFERTAS_CASA`, `OFERTAS_VOZ_SIMULADA`. O `tests/apoio.py` tem as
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
   ramo `pronto` (`git push origin HEAD:pronto`): o `main` anda sozinho quando a imagem do app está guardada (`PADROES.md`,
   **Toda mudança**), e o Home Assistant oferece a atualização.

## Arquivos iguais em todos os apps

A lista fica em `tools/iguais.py` e as regras, em **Arquivos iguais** e **Os apps conversam** do `PADROES.md`.

## Regras que não mudam

- **Dados pessoais só dentro do Home Assistant** (`/data`). O GitHub tem só o código. Nunca mandar o e-mail do dono
  (ou de ninguém) para serviço externo, cabeçalho ou URL.
- **Chaves e senhas** (Shopee, AliExpress, SerpApi, Google, Brave, Instagram, Mercado Livre) ficam só em `/data/segredos.json` (modo 600) e
  **nunca voltam para a página** (a API devolve só "tem chave"). Ninguém pede chave pelo chat: o usuário cola no app.
- **Toda resposta da rede é lida pelo `_le(r, limite)`** (1.153.0), nunca com o `r.read` direto: a que chega cortada no meio conta como a
  conexão que caiu. Uma API que para no meio passa pelo `_api_parou`, para os preços de antes dos outros itens ficarem.
- **Não contornar bloqueios**: nada de burlar verificação de robô (captcha, Cloudflare, "playwright-bot-bypass"),
  nada de fingir ser o usuário, nada de usar login ou chave que a loja não abriu para nós. Respeitar o `robots.txt`
  (`robots_permite`) e o `Content-Signal: ai-input=no`. Site bloqueado fica de fora e o app diz por quê.
  Já decidido assim: Catálogos Ofertas (verificação de robô), Raia (403), Tiendeo (sem downloads), VipCommerce (busca só
  com chave da plataforma), SiteMercado (token de sessão), Instabuy (bloqueia o IP por horas). A consulta da NFC-e da SEF/SC (`sat.sef.sc.gov.br`, a página do QR code da nota; conferido em 28/11/2026): o `robots.txt` do site não deixa robôs entrarem, então a nota é lida pela foto (`ler_arquivo` com `nota`). O plano grátis do Brave
  não serve para guardar preços.
- **Primeiro o que não gasta IA** (busca direta VTEX, busca do site, páginas de produto, catálogos, Shopee, AliExpress, folhetos);
  a IA do Home Assistant (`ai_task.generate_data`) entra por último, só para o que faltou, e pode ser desligada.
- **A Conversa (`POST /api/chat`, `conversar` no servidor) só usa tarefa de IA** (`ia_da_conversa`: `ai_task.*`, ou o
  Claude e o Gemini do CorrerIA desde a 1.119.0), nunca um assistente `conversation.*`, que pode mexer na casa. A IA só **sugere** ações (`acoes_validas` confere
  cada uma com a lista); quem faz é a página, quando a pessoa toca no botão.
- O casamento item × produto é **aprendido** (vocabulário das lojas, seção da loja, código de barras, previsor do
  Mercado Livre), não uma lista fixa de palavras. Veja "Casamento do item com o produto" em `docs/tecnico.md`.

## Jeito da interface

- Textos em português claro e curto, sem jargão; botões com verbos ("Salvar e testar", "Pôr na lista").
- Mesmo visual dos outros apps da família (Barlow e Barlow Condensed, cores por tokens, tema claro e escuro, abas).
- **Mais é um menu**, como no GerencIA e no InventarIA, não uma tela de ajustes: Lojas, Reposição, Combustíveis, **Configurações** (abas
  Integrações, Casa, Dados, Aparência e Opções) e, por último, **Sobre**, cada um na sua tela. A tela aberta fica em
  `ui.maisTela` e ocupa uma entrada no histórico: o Voltar do celular, o ‹ Mais e arrastar para a direita voltam ao menu.
  Nada de misturar uma função do app com as configurações (veja "Mais: o menu" em `docs/tecnico.md`).
- Celular primeiro (390 px, a referência da família; nada sai da tela em 320 px), e no computador a barra lateral a partir de 1000 px.
- A página precisa funcionar também sem o add-on (modo exemplo), sem erros no console.
- **Inativos no fim, recolhidos**: o que está inativo, cancelado, encerrado, arquivado ou ignorado de propósito (por uma opção, como Nunca considerar) fica numa seção no fim da lista, recolhida por padrão, com o nome e a contagem (ex.: **Arquivados (3)**); abre num toque. Vale para todos os apps da família. Aqui: `<details class="inativas">`, aberto só até sair do app: as **Inativas (N)** de Mais › Lojas, as **Escondidas (N)** das Ofertas (`#dealsInat`) e os cupons **Vencidos (N)** (`#ticketsInat`).
- **Caixas de seleção no visual do app**: nenhuma janela nativa do celular. Toda caixa de seleção abre pelo selectsheet.js; sugestões de texto (no lugar do `<datalist>`) e horários (sem AM/PM) também no visual do app; a caixa fechada igual aos outros campos (altura, cantos, seta), no claro e no escuro. Aqui: `select.field` (com a seta do app) e `data-sug="<nome>"` no campo, com as sugestões em `SUG_FONTES[nome]` (a lista `.sug-box` embaixo dele), nunca `list=`.

**Padrão da família**: as regras de todos os apps estão no `PADROES.md` (igual nos 8 repositórios; leia antes de mexer). Como cada uma é feita aqui:
- Ícones: `iconesTitulos` (`T_IC`, pelas palavras de `T_PAL`) e `iconesBotoes` (`B_PAL`), no `iniciar()`; o `tests/e2e/ec_familia.py` confere.
- **Reposição** (1.46.0, Mais › Reposição): o que se compra de tempos em tempos (`config.reposicao`), que aparece no cartão **Para repor** do **Agora** do vencido até 7 dias antes (1.134.0, `repNoAgora` na página e `repor_no_agora` no servidor, a mesma conta; até a 1.133.0, **Hora de repor**, só no dia); com as chaves de **Opções › Reposição** (`config.repor`, desligadas de início), o item pode ser escolhido entre os remédios do CronologIA (`remedios` no `share/cronologia/integracao.json`) e os consumíveis do InventarIA (`/api/integracao/consumiveis`, com a chave do `share/inventario/integracao.json`). Só o nome escolhido fica guardado aqui; mudar esses formatos exige mudar os outros apps junto (veja "Reposição" em `docs/tecnico.md`). 1.46.3: os consumíveis do InventarIA 1.82.0 vêm com `duracao_dias` (sem `quantidade`); o item da fonte leva `dias` e o **A cada** já vem com ela (`repFonte`: 30 → 1 mês, 7 → 1 semana). 1.153.6: sem resposta do InventarIA vale a última leitura (`INV_LIDO`, 7 dias, com o `aviso`); quem é o consumível de um nome, `consumivel_de` no servidor e `consDe` na página (o igual, o `tambem` do InventarIA 1.226.1, o parecido); de onde o item conta, `repor_desde` e `repDesde` (a compra anotada lá, pelo Dura até menos a duração).
- **Comprei hoje → Reposição → InventarIA** (1.49.0, com o InventarIA 1.87.0): na página, o `[data-comprei]` chama `repComprou(produto)`: o item da Reposição com o nome igual ou parecido (`repParecido`/`repChave`, a regra do `nome_parecido` do servidor) recomeça de hoje, o consumível do InventarIA com esse nome é avisado (`repAvisaInventario` → `POST /api/reposicao/comprado {nome, dias?}` → `inventario_comprado` → `POST <InventarIA>/api/integracao/consumiveis/comprado`, só com `repor.inventario` ligado; 404 de lá não é erro; o Desfazer manda o Dura até de antes pelo `POST /api/reposicao/desfeito`, depois do aviso da compra: `repDesfazInventario`; 1.153.9: os dois saem da fila da página, `mandaInv`, que espera a conexão) e o cartão `#repComprou` pergunta **Dura quanto tempo?** (`REP_DUR`; a escolha grava `cada`/`unidade`, cria o item da Reposição se não havia, com `origem: inventario` quando é um consumível, e manda os `dias` ao InventarIA; **Agora não** fecha). A ferramenta `comprei` do CorrerIA faz o mesmo (`dura_dias`; a Reposição vai em `repor` no diário, que o `aplicar_diario` junta). 1.153.6: com o InventarIA fechado, a compra e o Desfazer esperam na `INV_FILA` (`_inventario_compra`, com a `_INV_TRAVA`, nunca dentro da `_cfg_trava`) e vão na ordem, com o `em` (o dia, só na que chega noutro dia); 400, 404 e 409 são respostas: nada a fazer. Mudar o formato exige mudar o InventarIA junto.
- **Hora de sair do CronologIA** (1.155.0): com `repor.sair` e a chave do Google, o `integracao.json` ganha `sair: /api/integracao/sair`; `POST {local, sair_em?, so_lugar?}` → `{lugar, endereco, lat, lon, minutos, sem_transito, km}` (`hora_de_sair`). As consultas param nas 4.500 do mês (`SAIR_LIMITE`).
- **CronologIA → EconomIA, as cores das pessoas** (1.139.0): o `pessoas` (`[{nome, pet, cor}]`, cada um com uma das 12 cores) do `share/cronologia/integracao.json` (`CRONOLOGIA_ARQ`; `OFERTAS_CRONOLOGIA` nos testes), lido pelo `economia/app/pessoas_cor.py` (o mesmo arquivo no InventarIA, no OdisseIA, no GerencIA e no CorrerIA; nunca mude só aqui). O `pessoas_aviso` põe a `cor` em cada pessoa achada pelo nome (o inteiro sem acento nem maiúsculas; senão, o primeiro nome que só uma tem); o `quemRecebe` da página pinta o botão (`.pick.pcor`, o `.pdot`). Sem o arquivo, sem o campo ou sem achar, o botão fica como antes.
- **A nota fiscal marca a lista** (1.158.0): com o InventarIA no `compras_de`, o `integracao.json` ganha `nota: true`, e o `POST /api/integracao/compras` aceita só dele `nota_ver {data, itens: [{nome, original?, un?}]}` → `{certos: [{produto, linhas}], duvidas: [{linha, opcoes}]}` (só lê), `nota_comprei {data, loja, total, itens: [{produto, valor, qtd}]}` → `{marcados, id}` e `nota_desfazer {id}`. Nada volta ao InventarIA. Na dúvida, o `_nota_casa` nunca marca: devolve as opções.
- **Compras no EconomIA** (1.47.0, para o InventarIA 1.85.0; 1.151.0, também para o CronologIA): com `repor.inventario`, `repor.cronologia` ou `repor.memoria` (1.154.0, o MemorIA; `compras_varios`) ligado, o app grava `share/economia/integracao.json` (`app`, `nome`, `versao`, `gravado_em`, `url`, `ip_url`, `chave` própria em `/data/integracao.key`, `compras: /api/integracao/compras`, `compras_de`: quem está ligado; 600, atômico; desligado, some; nenhum dado da casa) e responde, fora do ingress e só com `Authorization: Bearer <chave>` e o `X-App` de quem pede (sem ele, o InventarIA; 401 desligado ou chave errada: `COMPRAS_APPS`), em `GET /api/integracao/compras?nome=` → `{versao, nome, na_lista, vezes, ultima, compras (as 5 últimas datas), reposicao: {cada, unidade, texto, proxima, na_hora} ou null}` (`compras_de`: o `norm` do nome contra a lista, o histórico e a Reposição) e `POST {nome, acao: lista | repor, dias?}` → o mesmo, com `texto` (`compras_fazer`: o `_ferr_por` e o `_ferr_repor` das ferramentas, o diário e a revisão; `dias` é a duração do consumível, `_dias_em_cada`; 400 `{erro}`). 1.48.0: o nome casa pelo igual ou pelo parecido (`nome_parecido`: o mesmo tipo, a primeira palavra das `palavras_busca`, sem o plural, e as palavras de um dentro das do outro; primeiro o que tem todas as do nome, depois o de menos palavras de diferença; `_compras_achar`), a resposta ganha `item` (o nome do item daqui que casou), `reposicao.nome` e `listas` (os nomes das listas prontas, só com mais de uma), e o `POST` aceita `lista`; o Pôr na lista e o Repor usam o item parecido que já existe. 1.153.6: `POST {acao: na_lista, nomes: [...]}` → `{versao, na_lista: [nomes]}`, só leitura, e `desfazer: true` no `lista`, que devolve o item tirado como era (`_TIRADOS`); o `na_lista` não conta o que já foi comprado na rodada. 1.153.7: quem acha o item é o `_compras_do_nome(nome, …, app)` (o InventarIA pergunta pelo nome certo de um consumível dele; o CronologIA, por um remédio), e a Reposição da compra daqui é a do `_repor_do_nome` (na página, `repDoNome`): nunca a de outro consumível. Mudar o formato exige mudar o InventarIA e o CronologIA junto.
- **Falar** (1.46.0): o cartão dele em Integrações, depois do IA, com os textos dos outros apps (Pronto para ouvir · Transcreve com…, **Fala para texto** com **Automático: nome**, **Verificar de novo**, que lê os motores na hora com `?novo=1`, e **Como configurar**); as perguntas prontas da Conversa no meio, uma por linha; um site citado na tela é um link que abre o site (`a.site`).
- **Sub-opções**: o que só vale com uma chave ligada fica num quadro recuado logo abaixo dela (`.sub-op > .sub-box`: a IA embaixo de Usar IA, a lista `#sensLista` embaixo de **Criar sensores**).
- **Abas**: quando as abas não cabem na largura, a ponta de onde há mais some aos poucos, com uma seta (`marcaAbas`, `.abas-wrap`).
- Contrair e expandir: `aplicaDobras` e `alternaDobra`; a chave é o id do cabeçalho, em `economia.fechadas` no localStorage.

O aviso no celular (1.101.0, `economia/app/avisos.py`, o do GerencIA) vale para as lojas novas e os benefícios novos, em Opções › Lojas, com o componente da família (a chave, o Quem recebe e o Testar no meu celular, num quadro recuado embaixo do A cada); o **Avisar no celular** da rotina de compras continua fora da tela. O `config.yaml` não tem `panel_admin`: fica como está, no padrão do Home Assistant (o painel só para administradores), até o dono decidir outra coisa. No meio da barra fica o **+** (Adicionar, desde a 1.107.0) e o **Buscar ofertas** fica no **Agora**; Integrações põe as integrações próprias (Shopee, Google, Brave, Mercado Livre, Instagram, Lista do Home Assistant) entre o Uso da IA e os Sensores, e o Falar fica dentro da IA do Home Assistant (**Para falar**); a cor da casa em `config.json` (`cor`, `cor_dia`; `corDaCasa()` na página, com a cópia do aparelho em `ofertas-bairro:ui` só para o script do `<head>`); a paleta em `CORES` (as regras `:root[data-cor]` geradas das 12 cores); a Conversa ocupa uma entrada no histórico no celular (`histChat`, `fechaChat(depois)`).

## Ideias combinadas

As duas que o dono quis (em 29/11/2026: "pode desconsiderar todos, menos esses"), os descontos fixos por loja e o custo
do deslocamento no roteiro, foram feitas na 1.70.0. As outras (Promoção de verdade? na tela, Hora de estocar, dia da semana
de cada loja, reduflação, resumo semanal no celular, orçamento do mês, alerta de preço-alvo e o papel toalha com tamanho
errado) ficaram de fora: não proponha de novo.

**Teclado no celular** (1.46.5): em `economia/pagina/teclado.js` (embutido pelo `tools/montar_pagina.py`, como o `textareas.js`), o `tecladoCalmo` (o mesmo código do `teclado.js` dos outros apps): com o foco num campo de texto, ou quando o teclado muda a altura da tela, as páginas em volta do app (a do Home Assistant) voltam para o começo; a página do próprio app não é tocada.

## Regras deste app

O que o dono pediu e ainda vale só aqui (entre parênteses, a versão de origem; o detalhe no `HISTORICO.md`):

- A ferramenta `agora` do CorrerIA (leitura, relida a cada minuto) não conta como uso; devolve o que está para repor (o mesmo do Para repor da tela), o que acaba no InventarIA em até 7 dias e cada item da **Agora** (`tipo` repor, inventario ou compras, `AGORA_MAX` 40, o `total` conta todos: o CorrerIA separa por `tipo` e corta ele mesmo); «na lista» é na lista padrão. (1.65.0, 1.97.0, 1.133.0, 1.134.0)
- Os **odiados** do InventarIA somem de tudo: estado da página, `dados_lista`, Conversa, ferramentas e o «Não traga» da busca (`sem_odiados`); os **amados** ganham o `blocoAmado` no item. Formato vindo do InventarIA 1.178.0: mudar junto. (1.105.0)
- A exceção: o **Escolher a marca** mostra os odiados no fim, em cinza, e a `escolher_marca` do CorrerIA diz «Vocês não gostam» (a pessoa vê e escolhe). O Amar e o Odiar de lá gravam no InventarIA pelo `POST /api/integracao/gostos` (1.179.3), só o nome, o tipo e o gosto; os `amados` de fora do inventário vêm no `/api/integracao/consumiveis`. O item **sem marca** é o `item_generico` (a regra no `docs/tecnico.md`). (1.110.0)
- Casamento de produto (1.110.0): o nome do item dentro de outro produto não é o item (`COMPOSTOS`, `_sem_outros`), o Parecido nunca troca o tipo do produto (`palavras_tipo`) e nunca é o Mais barato, e preço sem tamanho ou fora do comum fica em `a_parte`, fora da economia.
- Routes do Google (1.117.0): a casa nunca vai para o registro, os testes nem o `/data/rotas.json` (lá, só o resumo sha256); a recusa explica na tela e a distância volta à linha reta. O custo da viagem só volta se o dono pedir o carro de novo (saiu no 1.109.0).
- Esse preço está bom? (1.118.0): a pergunta à web leva só o produto e o tamanho (nunca o CEP, a casa ou a cidade). Desde a 1.125.0 vai pelo `chamar_ai_task(..., uso="busca")`, a IA de pesquisar, com o Usar IA; o `busca_web.py` saiu.
- Achar parecidos (1.116.0; até a 1.123.0, Comparar pelo sentido; até a 1.124.0, o cartão Achar as ofertas certas; desde a 1.125.0, a caixa `#iaSentido` no cartão da IA, que vai com o Usar IA): o transporte fica só no `sentido.py` (sem nada do app, para virar arquivo igual); os limites (`SENTIDO_ACEITA`, `SENTIDO_MARGEM`, `SENTIDO_RECUSA`) só mudam medidos pelo `tests/ia/embeddings.py`. Sem nada ligado ou com erro, a comparação é a das letras.
- Claude e Gemini pelo CorrerIA (1.119.0): o `central_ia.py` é o mesmo do GerencIA (mude lá e copie; nunca só aqui). Toda chamada da IA passa pelo `chamar_ai_task` (um lugar só com o `ai_task/generate_data` e o `central_ia.gerar(`: o `tests/test_central_ia.py` confere); a de pesquisar é pelo CorrerIA só quando o `central.json` diz `pesquisar` (o `central_pesquisa`; 1.125.0), e o pedido vai com `pesquisar=True` (`USOS_WEB`: a busca e o Avaliar); a escolhida que saiu fica na caixa só com o nome, o porquê no alto do cartão, e nunca vira outra IA.
- O CEP e o endereço da casa nunca saem por uma ferramenta do CorrerIA: o `cep` sem CEP pergunta qual é, o `opcoes` diz só `tem_cep` e o `mudar_opcoes` não repete o número. A tela continua com o endereço. (1.113.0)
- Exemplos, testes e docs nunca levam dados da casa do dono: cidade «Exemplópolis», CEPs 01001-000 e 01000-000, coordenadas perto de -23,50 / -46,65, mercado «Solaris». (1.103.1)
- Só na tela, de propósito (sem ferramenta no CorrerIA): chaves das integrações, **Usar IA** e a IA de cada uso, a opção CorrerIA, adicionar o site de uma loja, **Comparar com IA**, restaurar, importar e **Começar do zero**. (1.64.0)
- Em **Mais › Configurações › Dados**, o Começar do zero e as restaurações tiram da lista do Home Assistant o que o app pôs lá (`_sincronizar_logo`); o `sincronizar_lista` esquece o uid do que ele mesmo tirou. (1.66.0)
- A nota de compra é lida pela foto (`ler_arquivo` com `nota`, 1 a 6 fotos): nada fica guardado e o pedido manda deixar de fora CPF, nome, endereço e cartão. (1.62.0, 1.90.0)
- Lojas, páginas e APIs só abrem pelo `_abridor_internet` (todo IP `is_global`, cada redirecionamento conferido, só http e https); `OFERTAS_REDE_LOCAL=1` é só dos testes. (1.94.17)
- O botão do meio da barra é o **+ Adicionar** (`#tabAdd`: Adicionar item, ou Nova reposição em Reposição); o **Buscar ofertas** fica no **Agora** (`#buscar`) e, no computador, no alto (`#buscarTop`). (1.107.0)
- O id da tela do **Agora** continua `lista` (`irPara('lista')`, `data-lado="lista"`, o clique na marca do alto): «Minha lista» é só o nome antigo. (1.67.2, 1.80.0)
- O **Desconto fixo** por loja vale para qualquer loja, pelo nome (`desc_chave`: `mkt:`, lojas postas à mão e postos). (1.100.0)
- O **Simular carrinho** do **Roteiro** só existe para lojas VTEX e pede CEP de rua (o geral, final 000, não é atendido); sem CEP, manda salvar em **Configurações › Casa**. (1.104.0, 1.104.1)
- **Combustíveis**: o tipo **Postos de combustível** do Onde (`config.postos`) liga o menu e o quadro de Opções (desligado, somem); a distância é a do Onde; só a cidade do CEP fica guardada; a ANP só é lida com o robots.txt conferido. (1.63.0, 1.100.0)
- O custo do deslocamento do **Roteiro** é km × preço do litro ÷ km por litro, só com `config.roteiro.carro.ligado`; o `km_l` se escreve sem «,0» («10 km por litro»). (1.70.0, 1.78.1)
- O histórico de preços (`/data/precos_dia.json`) e os preços pagos (`/data/pagos.json`) ficam fora do `config.json` (a página o regrava) e entram no backup, na restauração e no Começar do zero. (1.58.0, 1.61.0)
- Gráficos e Relatório (1.112.0): as contas e os desenhos ficam no `graficos.py` (puro; o PDF pelo `pdf.py`, o mesmo do InventarIA e do GerencIA); o servidor junta os dados em `dados_graficos`. Os registros novos, `/data/gastos.json` (o total de cada compra, 400 dias, 600) e `/data/combustivel_mes.json` (a ANP de cada mês, 36 meses, 600), estão no `DADOS_COPIA` e no `ARQ_BACKUP`. O **Mostrar itens** do Relatório começa desligado (`ui.relItens`, no aparelho). O combustível (gráfico e `gasolina` do indicadores) só com `postos_on(cfg)`.
- **Ordem dos cartões** dos Gráficos (1.122.0) e do Relatório (1.151.0), cada um com a sua: o botão no fim da própria tela (`#grOrdem`, `#relOrdem`: `.ordem-fim`), nunca em Configurações; a janela (`abreOrdem(tela)`) tem uma linha por cartão que a tela tem (ícone, nome, alça `.grip[data-arrasta]`, chave `[data-mostrar]`) e o «Voltar à ordem de sempre» (desativado na ordem de sempre; volta só a ordem). No `config.json`, `graficos_ordem` (vazia: a de sempre), `graficos_ocultos`, `relatorio_ordem` e `relatorio_ocultos`, gravados só pelo `POST /api/graficos/ordem` (no diário) e guardados no Começar do zero; a conta no `graficos.py` (`CARTOES`, `ordem_graficos`, `cartoes_a_mostrar`) e no espelho da página (`CARTOES`, `ordemCartoes`, `cartoesAMostrar`): um gráfico novo entra nos dois. O PDF sai na ordem do Relatório, sem os escondidos dele; o cabeçalho e a marca não mudam de lugar.
- Uma oferta «está na lista» quando o servidor diz (`ofertas_na_lista`, a regra do Buscar item; a página pergunta pelo `POST /api/ofertas/da-lista`): nada de outra conta de nomes na página. (1.151.0)
- Comprar um item é sempre o `compraHoje(its, lista)` da página (o Comprei hoje, o Selecionar e o Comprar agora) e o `_comprei_um` do servidor: a data, o comprado da lista pronta e a Reposição andam juntos. O preço pago vai à parte (`POST /api/pago`, `pago_guardar`), com o Desfazer dele. (1.152.0)
- `PUT /api/config` responde 409 com o `config` gravado quando a revisão da página não está no `DIARIO` nem veio da mesma página (`X-Pagina`); a página junta o que mudou por cima do gravado (`juntaTres`) e manda de novo. (1.94.14, 1.144.0)
- Rota que responde cedo (403, 409, «espere») lê ou descarta o corpo antes (`_corpo_pequeno`, `_descartar`, `_permitido`); senão a conexão cai no Windows. Gravação de JSON: trava por arquivo, atômica, `fsync`. (1.94.13, 1.94.16, 1.94.19)
- O **Adicionar** do CorrerIA abre a tela do próprio app (`?novo=item|reposicao&janela=1`, `/novo/item`, `/novo/reposicao`; o `X-Ingress-Path` fica em `/data/tela.txt`). (1.79.0)
- Na **Reposição**, o **Agrupar por**, o Procurar e o Abrir tudo ficam no alto; apagar é dentro da janela, com Desfazer; **Adicionar e abrir outro** na janela. (1.98.0, 1.105.0)
- O **Grupo Nenhum** do Agrupar por é um grupo só, «Itens», com o `#listaDobrar` sempre à vista. (1.105.0)
- O **Exemplo** só existe fora do Home Assistant (`NO_HA`). Sem resposta do servidor, a página diz que está sem conexão e tenta de novo: a lista do exemplo nunca aparece no lugar da casa nem é gravada. A casa nova começa vazia. (1.144.0)
- O `config.json` que não abre nunca é gravado por cima: volta a versão boa mais nova (`_abrir_config`, `_voltar_versao`) ou a tela pede para restaurar. Toda leitura dele passa pelo `ler_config`. (1.144.0)
- O preço guardado só sai quando a loja dele respondeu pelo item: loja fora do ar não apaga preço (`_consultou`, `_mudo`). (1.144.0)
- O texto do programa e o código de um erro vão para o Registro, nunca para a tela: a frase é uma constante do servidor (`com_motivo`) e a página lê a resposta pelo `lida`. O `tests/test_textos.py` confere, com as frases combinadas para os 8 apps. (1.144.0)
- A cor do app são duas: a `--accent` só em fundo, com a `--on-accent` em cima, e a `--accent-text` em letra, ícone e contorno. No tema claro, trocar uma pela outra não se lê. (1.144.0)
- A IA se escolhe só dentro do app: o `config.yaml` não tem opções (`opcao_ia_migrar` passou a antiga, uma vez). (1.144.0)
- Um serviço de preço com chave é uma linha do **Mais fontes de preço** (`#fontes > .fonte`), nunca um cartão solto, e a mensagem que manda ligar diz «… › Integrações › Mais fontes de preço». (1.153.0)
- O Reclame Aqui só mostra a empresa do mesmo site ou, sem ele, a única com o nome igual (`_empresa_certa`); na dúvida, nenhuma. (1.153.0)
- A lista da Farmácia Popular (`economia/app/farmacia_popular.json`) é **gerada** do PDF do Ministério da Saúde: `python3 -I tools/farmacia_popular.py lista.pdf`, nunca à mão; ao trocar, atualize o mês nos testes. O `farmacia_popular.confere` só diz sim com certeza (o código de barras ou, sem ele, os princípios ativos e a dose iguais): na dúvida, nada. (1.157.0)
- O preço de um site com menos de 6 meses é marcado na leitura (`marca_sites_novos`, dentro do `sem_odiados`; o `ofertas.json` não muda): `a_parte: "novo"` e `sites_novos` no item, `site_novo` (o dia) na oferta, no tamanho e no Comparar preço. Quem lê as ofertas passa pelo `sem_odiados`, e uma conta nova de «o menor preço» deixa o `site_novo` de fora. (1.156.0)
