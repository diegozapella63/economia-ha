# EconomIA: detalhes técnicos

Painel de cupons, ofertas e lista de compras de farmácias, mercados e pet shops perto de casa, aberto pelo menu lateral do Home Assistant (ingress).

Todos os dados ficam no Home Assistant, na pasta `/data` do add-on:

| Arquivo | Quem grava | Conteúdo |
| --- | --- | --- |
| `config.json` | o painel | CEP, distância, categorias, lojas, lista, perfil, rotina, ofertas escondidas |
| `ofertas.json` | a busca de ofertas | lojas, cupons, ofertas e preços da lista |
| `pagos.json` | o Quanto pagou? da tela (1.152.0) e a ferramenta `comprei` do CorrerIA (1.61.0) | o preço pago de cada compra: `{produto: [[AAAA-MM-DD, preço, loja]]}`, as últimas 40 de cada (`anotar_pago`, `pagos_de`); fora do `config.json`, que a página regrava; vai no backup; o `historico_precos` diz «Você pagou» |
| `baixou.json` | o aviso Item da lista baixou de preço (1.152.0) | o que já foi avisado: `{produto: {preco, visto, voltou?}}`; vai no backup, para a mesma coisa não avisar duas vezes |
| `precos_dia.json` | a busca de ofertas (1.58.0) | o menor preço de cada item da lista em cada dia: `{produto: {nome, dias: {AAAA-MM-DD: [preço, loja]}}}`, até 400 dias e 600 itens (`anotar_precos`, chamado pelo `gravar_json` do `ofertas.json`); vai no backup; a ferramenta `historico_precos` do CorrerIA lê; 1.60.0: vai para a página no `precos_dia` do `api/estado` (`precos_da_tela`: só os itens da lista com dois dias ou mais, os últimos 120), que desenha o `blocoHistorico` no cartão do item |
| `mudas.json` | a busca de ofertas (1.153.0) | as lojas que não responderam nas últimas buscas: `{nome: {desde, vezes, em}}` (`anota_mudas`); fora do backup, sai no Começar do zero |
| `reclame_aqui.json` | o Comparar preço (1.153.0) | a nota de cada loja no Reclame Aqui por 30 dias: `{site ou nome: {hora, em, empresa}}`, até 200 (`reclame_aqui`); fora do backup, sai no Começar do zero |
| `sites_desde.json` | a busca, o Comparar preço e a janela da loja (1.156.0) | desde quando existe o site de cada loja: `{domínio: {desde (ou null), em}}`, até 500 (`site_desde`); fora do backup, sai no Começar do zero |
| `inventario-lido.json`, `inventario-fila.json` | o InventarIA (1.153.6) | a última resposta dele (`{dia, lido}`) e a compra ou o Desfazer que espera ele voltar (`[{acao, corpo, antes}]`), por até 7 dias; fora do backup, saem no Começar do zero e ao desligar **Consumíveis do InventarIA** |
| `inventario-feitos.json` | os avisos da página ao InventarIA (1.153.9) | `{k: a resposta}` dos últimos 200 já atendidos: o que a página manda outra vez, por não ter ouvido a resposta, não vai de novo; sai com os dois de cima |
| `chaves_recusadas.json` | o Testar das Integrações e a busca (1.153.0) | a chave que o serviço recusou: `{serviço: {de, msg}}`, com a marca da chave (16 letras do sha256), nunca a chave; outra chave guardada já não conta (`recusa_da_chave`); fora do backup |

Sem `ofertas.json`, o painel mostra as lojas e os preços de um exemplo embutido, com o aviso no alto. A lista é sempre a da
casa: a do exemplo só aparece fora do Home Assistant (1.144.0).

A fonte da página é `economia/pagina/painel.html` (a mesma da demonstração, com o Google Fonts); `python3 tools/montar_pagina.py`
gera `economia/app/www/index.html` com as fontes embutidas e o `economia/pagina/selectsheet.js` dentro da página (no
lugar do `<script src="selectsheet.js">`). O `selectsheet.js` é o mesmo arquivo em todos os apps da família (ResolvIA,
CronologIA, MemorIA, GerencIA e InventarIA): as caixas de seleção abrem uma janela no visual do app em vez da janela
do celular (a escolha entra na própria `<select>`, com os eventos `input` e `change`), com a cor de `--accent` e o
fundo e o texto de `--surface` e `--ink`; ao mudar, copie para os outros. Fechada, `select.field` tem `appearance: none` e a
seta do app (um `background-image`), com a altura e os cantos dos outros campos. Sugestões de texto, no lugar do
`<datalist>` (que no Android abre a lista do celular): o campo com `data-sug="<nome>"` mostra embaixo dele (`.sug-box`)
até 6 de `SUG_FONTES[nome]()` que combinam com o que foi digitado (`norm`, sem acento); tocar preenche (no `click`, com o
`pointerdown` barrado para o campo não perder o foco) e dispara `input` e `change`. Hoje: `#encLoja` (as lojas do tipo
da aba, `SUG_FONTES.encLojas`). O padrão da família (1.37.0) é feito depois de montar a tela, no `iniciar()`: `iconesTitulos` põe o ícone (`T_IC`, pelas palavras de `T_PAL`) antes do título de cada opção e campo, `iconesBotoes` (`B_PAL`) nos botões com texto, `aplicaDobras` deixa toda seção de Mais fechar e abrir pelo cabeçalho (a chave é o id do cabeçalho, guardada em `economia.fechadas` no localStorage; `alternaDobra`) e `marcaAbas` põe a seta e o esmaecido nas abas que não cabem. Os testes estão em `tests/` (veja `tests/README.md`) e as
instruções para quem continua o projeto, em `AGENTS.md`.

Tipografia: Barlow (texto) e Barlow Condensed (títulos e números), embutidas em `economia/app/www/fonts` como WOFF (subconjunto latino, licença SIL OFL em `fonts/OFL.txt`), para funcionar sem internet.

## Busca de ofertas

O botão **Buscar** chama `ai_task.generate_data` pela API do Home Assistant (`homeassistant_api: true`), uma vez por categoria ativa. A resposta é validada antes de gravar: ofertas e cupons sem URL de fonte são descartados, preços precisam ser números e a oferta precisa ser menor que o preço normal. Se uma categoria falhar, fica o resultado anterior dela.

## Rotas (relativas ao ingress)

| Método | Rota | O que faz |
| --- | --- | --- |
| GET | `/` | Página do painel. |
| GET | `/api/estado` | `{config, ofertas, usuario}`. 1.157.0: `farmacia_popular`: `{lista: "outubro de 2026", farmacias: o link da busca oficial, itens: {nome normalizado: {nome, para, codigo}}, ofertas: {produto: {...}}}`. `usuario` vem do cabeçalho `X-Remote-User-Display-Name` do ingress. |
| PUT | `/api/config` | Grava `config.json`. 1.157.0: devolve também o `de_graca`, os `itens` da Farmácia Popular já com o que entrou. Com a `rev` velha, 409 com o `config` de agora, e a página junta as duas mudanças (1.144.0, `juntaTres`); com o arquivo que não abriu, 503. |
| GET | `/api/reposicao/fontes` | Reposição: de cada app (`cronologia`, `inventario`), `{tem, ligado, itens: [{nome, detalhe}], aviso}`. Os itens só com a chave do app ligada (`config.repor`). |
| POST | `/api/reposicao/comprado` | `{nome, dias?, em?, k?}`: o Comprei hoje avisa o InventarIA (o consumível com esse nome volta a contar de hoje; com `dias`, 1 a 3650, a duração muda). `{ok, dura_ate?, aviso?}`; só com `repor.inventario` ligado. 1.153.9: `em`, o dia da compra, e `k`, o nome do aviso, um para cada (`mandaInv`, a fila da página). |
| POST | `/api/reposicao/desfeito` | `{nome, dura_ate, em?, k?}`: o Desfazer do Comprei hoje. O consumível do InventarIA volta ao Dura até de antes (1.153.0, `inventario_desfazer`). `{ok, dura_ate?, aviso?}`. |
| POST | `/api/integracao/compras` com `acao: nota_ver, nota_comprei ou nota_desfazer` | 1.158.0, só para o InventarIA: a nota fiscal lida lá contra a lista (`_nota_casa`), a compra com o preço, a loja e o dia da nota (`_compra_da_nota`) e o Desfazer (os 30 últimos, na memória) |
| GET, POST | `/api/integracao/compras` | Para o InventarIA e, 1.151.0, o CronologIA (fora do ingress, com a chave de `share/economia/integracao.json`; quem pede vem no `X-App`, sem ele é o InventarIA, e cada um só vale com a chave dele ligada: `repor.inventario`, `repor.cronologia`): `?nome=` → `{na_lista, vezes, ultima, compras, reposicao}`; `POST {nome, acao: lista, tirar_lista, repor ou tirar_repor, dias?}` faz e devolve o mesmo com `texto`; 401 `{erro}` com a opção a ligar. |
| POST | `/api/ofertas/da-lista` | `{itens: [nomes]}` (até 500) → `{da_lista: {id da oferta: [itens]}}`: quais ofertas vivas são um item da lista (1.151.0, `ofertas_na_lista`). |
| GET | `/api/novidades` | `{versoes: [{versao, itens}]}`: o que o `CHANGELOG.md` diz da versão que está rodando e das cinco de antes (1.151.0, `novidades.py`). |
| PUT | `/api/ofertas` | Grava `ofertas.json` (precisa ter `categorias`). |
| POST | `/api/chat` | Conversa: `{mensagens: [{de: "eu" ou "ia", texto}], tela}` → `{resposta, acoes}`. Ver "Conversa com a IA". |
| POST | `/api/buscar` | Começa a busca agora, uma categoria por vez, pela ação `ai_task.generate_data` do HA. No fim, faz uma pergunta só sobre os itens que ficaram sem preço. Com outra rodando, entra na fila (1.109.0): `{ok, fila}`. |
| POST | `/api/buscar-itens` | `{itens: ["Pó lava louça"]}` (até 8 itens da lista): busca só esses itens e junta ao `ofertas.json` atual. Nunca recusa (1.109.0): `{ok, itens: {nome: {estado: fila ou buscando, msg}}}`. |
| GET | `/api/busca` | Andamento: `{rodando, tipo, etapa, atual, total, erro, avisos, terminou_em, fila, tudo, comparando, itens}` (1.109.0: a fila, a busca de tudo, as ofertas do Comparar e o estado de cada item pedido). |
| GET | `/api/exportar/lista.xlsx` | Lista em Excel: loja mais barata, preços, economia e datas de compra. |
| GET | `/api/exportar/lista.json` | A mesma lista em JSON. |
| GET | `/api/todos` | Listas de tarefas (`todo.*`) do Home Assistant. |
| POST | `/api/sincronizar-lista` | Sincroniza agora com a lista escolhida em `config.sync`. |
| POST | `/api/ler-lista` | `{imagens: ["data:image/jpeg;base64,..."], texto}` (até 4 imagens, 16 MB no total). Devolve `{id}`. |
| GET | `/api/ler-lista?id=...` | `{status: "lendo|pronto|erro", itens: [{produto, quantidade, ja_na_lista}], erro}`. |
| GET | `/api/ias` | `{tarefas: [{id, nome, anexos}], agentes: [{id, nome}]}`: entidades `ai_task.*` e `conversation.*`. |
| POST | `/api/testar-ia` | `{uso: "busca"|"fotos"}` → `{ok, msg}`. A busca faz uma pergunta curta que exige busca na web. |
| GET | `/api/voz/status` | `{pronta, motor, idioma, nome, usando, escolha, escolha_sumiu, opcoes: [{id, nome, preferido}]}` ou `{pronta: false, motivo}`. `opcoes`: os assistentes de voz com fala para texto (`pipeline:{id}`) e as entidades `stt.*` que nenhum assistente usa. A escolha fica em `config.ia.voz`; em branco (ou se sumiu), vale o assistente preferido. |
| POST | `/api/voz` | Corpo: áudio PCM cru, 16 kHz, 16 bits, mono (até 2 min). Manda para `POST /api/stt/<motor>` do HA com o cabeçalho `X-Speech-Content` e devolve `{texto}`. O painel lê o texto em `/api/ler-lista` com `origem: "fala"`. |
| GET | `/api/versoes` | `{versoes: [{nome, quando, motivo, itens, cep}]}`: as 3 cópias mais recentes do `config.json`, em `/data/versoes`. |
| POST | `/api/versoes/guardar` | `{motivo: "importar"|"limpar"}`: guarda uma cópia agora. |
| POST | `/api/versoes/restaurar` | `{nome}`: guarda uma cópia do atual e volta para essa versão. Devolve `{config}`. |
| POST | `/api/dados/entendi` | 1.144.0: o aviso «Os dados não abriram» sai (o `voltou.json`). O `/api/estado` traz `dados`: `{voltou: quando}`, `{nao_abriu: true}` ou `{}`. |
| POST | `/api/ler-encarte` | `{imagens: ["data:image/jpeg;base64,..."], loja, categoria}` (até 8 imagens). A IA de fotos lê o encarte ou o print com o mesmo pedido do encarte do site; o resultado é juntado ao `ofertas.json` (loja com `fontes: ["Encarte"]`). Devolve `{id}`; o andamento sai em `GET /api/ler-lista?id=` com `{status, ofertas, precos, loja, itens}`. |
| GET | `/api/lojas-diretas` | `{lojas: [{id, nome, atende, loja, fixa}]}`: as lojas com busca direta e se atendem o CEP; as lidas pelas páginas de produto vêm com `paginas: true`. |
| GET | `/api/integracoes` | `{shopee: {app_id, tem_senha}, aliexpress: {app_key, tem_senha}, …}`. A senha nunca sai do add-on. |
| PUT | `/api/integracoes` | `{shopee: {app_id, secret}}` ou `{aliexpress: {app_key, secret}}` grava em `segredos.json` (modo 600); `secret` vazio mantém a senha guardada (do mesmo App ID/App Key); `null` apaga. |
| POST | `/api/integracoes/testar` | `{servico: "shopee" \| "aliexpress" \| …}` → `{ok, msg}`: uma consulta de teste na API. |
| POST | `/api/lojas-mapa/atualizar` | `{raio_km, categorias}`: lê o mapa agora (`forcar`) e junta as lojas ao `ofertas.json` (`mesclar_resultado` com `mapa`), sem buscar preços. Devolve `{ok, msg, lojas: {categoria: n}}`. |
| GET | `/api/lojas-mapa/teste` | `{rodando, atual, total, loja, terminou_em, resumo}`: andamento do teste de preço. |
| GET | `/api/lojas-mapa` | `{fontes, em, lojas: {categoria: [{nome, endereco, distancia_km, fonte}]}}`: as lojas do raio pelo mapa. |
| GET | `/api/folhetos` | `{lojas: [{nome, categoria, status: {fonte, folhetos, lidos, guardados, ofertas, ate, erro, em}}]}`. |
| GET | `/api/exportar/ofertas.json` | O `ofertas.json` da última busca. |
| GET | `/api/uso-ia` | `{hoje, semana, mes: {chamadas, erros, cota, tokens, imagens, segundos, tipos, ias}, dias: [{dia, chamadas, erros, cota}], ultimas: [...]}`. Também vai em `/api/estado` como `uso_ia`. |
| GET | `/api/saude` | Verificação simples. |
| POST | `/api/site-da-loja` | 1.156.0: `{loja, link}` → `{ok, site, desde: AAAA-MM-DD ou null, novo}`; `{ok: false, msg}` quando o registro do endereço não respondeu. |
| POST | `/api/reclame-aqui` | 1.153.0: `{loja, link}` → `{ok, empresa: {nome, link, site, reputacao, nota, resolve, reclamacoes} ou null, em}`; `{ok: false, msg}` sem a chave do SerpApi ou com o erro dele. |

### Busca direta nas lojas

Giassi e Angeloni (fixos) e as lojas achadas por `testa_site` usam a plataforma VTEX. Para cada item da lista, o add-on pergunta `GET {site}/api/checkout/pub/regions?country=BRA&postalCode={CEP}` (a loja que atende o CEP, guardada por 6 horas) e `GET {site}/api/io/_v/api/intelligent-search/product_search/?query={item}&regionId={região}`. Entram os produtos com estoque cujo nome ou categoria têm as palavras do item; o tamanho sai do nome ("250ml", "1L Caixa com 12"). O resultado vira a categoria `mercados`, com `fonte` no link do produto, e é juntado depois da IA, então vale mais. Não usa login nem IA. Para testar fora do HA, `OFERTAS_VTEX_TESTE` aponta para um servidor falso.

### Ordem da busca: primeiro o que não gasta IA

`busca_scripts` roda antes da IA: busca direta (VTEX), páginas de produto, Shopee e folhetos. As lojas com preço da lista vindo do site vão no pedido da IA ("já vieram direto do site delas: …") para ela não repetir. Os resultados dos scripts são juntados depois da IA e valem mais. `buscar_itens` só chama a IA para os itens com menos de 2 preços. Com `usar_ia: false`, `/api/buscar` roda só os scripts e junta ao `ofertas.json` atual (`mesclar_resultado`).

### Lojas testadas sozinhas (`lojas_site.json`)

Candidatas: as lojas de `lojas.adicionar` com site, as lojas das categorias físicas do `ofertas.json` com `site` e os mercados regionais de Online (o site sai dos links dos preços). Cada origem é testada uma vez por semana (`testa_site`): lê o `robots.txt` (regras de `User-agent: *`, com `*` e `$`, a regra mais longa vale) e só chama `/api/checkout/pub/regions` se `/api/checkout/pub/regions` e `/api/io/_v/api/intelligent-search/product_search/` forem permitidos. Resposta em lista = VTEX → entra em `VTEX_ACHADAS` e na busca direta, na categoria da loja. Se o `robots.txt` não vem, o motivo fica em `erro` e o texto da exceção em `detalhe`: 401/403/429 = "recusou o acesso de programas"; `RemoteDisconnected`, conexão resetada ou abortada, `EOF occurred` e `IncompleteRead` = "fechou a conexão sem responder" (proteção contra robôs; o add-on não tenta contornar). Esses dois casos marcam `bloqueio: true`; timeout, SSL e DNS têm texto próprio; o resto mostra o detalhe.

Sites das lojas do mapa: `osm_lojas` guarda `website`/`contact:website`/`brand:website`; `google_lojas` pede `places.websiteUri`. Sem site, `site_da_rede` reconhece redes conhecidas pelo nome sem palavras genéricas nem a cidade (`SITES_REDES`), igual ou, para as redes de `SITES_COM_FILIAL`, seguido do nome da filial; o `testa_site` confirma. `POST /api/lojas-mapa/atualizar` também chama `atualiza_diretas(max_novas=15)` em segundo plano.

### Teste de preço das lojas (`fontes_preco.json`)

Depois do `POST /api/lojas-mapa/atualizar`, `sonda_lojas` roda em segundo plano: `atualiza_diretas(max_novas=30)` e, para cada loja acompanhada das categorias físicas, `testa_preco_loja` tenta um termo de exemplo (`TERMO_TESTE`): VTEX liberada → `regiao_direta` + `busca_vtex`; páginas liberadas → `baixa_catalogo` + `procura_catalogo` + `preco_produto`; senão folheto guardado ou `achar_folhetos` (até 8 lojas novas). Resultado `{como: site|paginas|folheto|folheto_novo|ia|nenhum, exemplo, site, passos: ["✓ …", "✗ …"], em}` por categoria e nome; `marca_fontes` põe em cada loja (`preco_fonte`) ao gravar o `ofertas.json`.

### Páginas de produto (`catalogos/`)

Para origens com `paginas: true` que não são VTEX liberada: `baixa_catalogo` lê os `Sitemap:` do robots.txt (ou `/sitemap.xml`), segue o índice priorizando os sitemaps de produto (aceita .gz) e guarda as URLs de produto (VTEX: terminam em `/p`) por 1 dia, respeitando o robots.txt. Para cada item, as até 3 URLs cujo texto tem as palavras do item (`combina`) são abertas, uma a cada 0,3 s, e o preço sai do JSON-LD `Product` → `offers` (`price`/`lowPrice`, sem `OutOfStock`) ou da meta `product:price:amount`, guardado por 1 dia. Loja fora do raio (não está em `lojas_perto` nem em `lojas.adicionar`) entra em `online` com `frete: null, carrinho: true`.

### Lojas do raio pelo mapa (`lojas_mapa.json`)

`casa()` lê `GET /api/states/zone.home` (latitude e longitude). `osm_lojas` faz um POST ao Overpass (`OFERTAS_OVERPASS`) com `amenity=pharmacy`, `shop=chemist`, `shop~supermarket|convenience|wholesale|greengrocer|butcher` e `shop=pet` em `around:{raio},{lat},{lon}`; com `segredos.google.key`, `google_lojas` chama `places:searchNearby` (Places API New, `rankPreference: DISTANCE`, 20 por tipo) e `google_varredura` chama `places:searchText` (`OFERTAS_GOOGLE_TEXTO`) com "farmácia", "drogaria", "supermercado", "mercado" e "pet shop", `locationRestriction` no quadrado do raio, `rankPreference: DISTANCE`, até 3 páginas (`nextPageToken`) enquanto vierem lojas dentro do raio; só entram lugares com os tipos de `GOOGLE_TIPOS`. Lojas sem site depois disso (as só do OpenStreetMap, fora das redes de `SITES_REDES`) ganham o site por `google_site` (Text Search pelo nome, `locationBias` de 500 m, mesmo nome e até 400 m); a resposta fica em `lojas_mapa.json` › `sites` por 30 dias. Nomes todos em maiúsculas passam por `nome_bonito` (também os já registrados, em `aplica_mapa`). `site_loja`/`social_loja` separam site de verdade de rede social, WhatsApp, Linktree e apps de entrega (`REDES_SOCIAIS`): esses ficam em `social` e não são testados como site. `da_categoria` tira de farmácias e mercados as lojas de outra categoria: pelo `primaryType` do Google (`OUTRA_CATEGORIA`: `pet_store`, `veterinary_care`; em mercados também `pharmacy`/`drugstore`) e pelo nome (`NOME_FORA`: pet, vet, veterinária, animal, agropecuária); vale no OpenStreetMap, no Nearby e na busca por texto, e `aplica_mapa` remove as lojas só do mapa (`fontes == ["Mapa"]`) que não passam. Distância em linha reta (haversine). Lojas da mesma rede (`chave_loja`: sem "farmácia", "drogaria", "supermercado"…) ficam uma só, a filial mais perto, até 30 por categoria; guardado por 7 dias por casa, raio, categorias e fonte. O pedido de cada categoria leva a lista (`mapa_txt`), e `aplica_mapa` põe endereço e distância do mapa nas lojas de todas as fontes e acrescenta as do mapa que faltaram (`fontes: ["Mapa"]`).

### Folhetos (`folhetos.json`)

Candidatas (`lojas_folheto`): as lojas físicas acompanhadas (fora de `lojas.ignorar`, no raio ou em `lojas.manter`), do `ofertas.json` anterior e, depois da IA, as recém-achadas, mais `lojas.adicionar` sem site, menos as que têm preço pelo site. Até 8 lojas novas procuradas por busca e até 3 com folheto novo lido pela IA. O nome vira começos de endereço sem palavras genéricas nem a cidade (`bases_loja`: "Komprão Koch Atacadista" → `komprao`, `komprao-koch`). `achar_folhetos` tenta `https://www.kimbino.com.br/{base}/` (e `-atacadista`, `-supermercados`, `supermercados-{base}`…) e `https://seusfolhetos.com.br/{base}-ofertas`; o endereço achado fica guardado por 14 dias (loja inexistente: 7 dias). Na página da loja, os links de folheto (Kimbino: `/{loja}/…-{id}/`; Seus Folhetos: `/{loja}-ofertas/folheto-{id}-0`) e o período ("29/10/2026 - 01/11/2026") entre um link e o próximo; antes do link, só o texto que ainda não foi lido como do folheto anterior (sem data própria, a validade vem da página do folheto). Só entram os válidos hoje. Páginas do folheto: Kimbino, as imagens `kimbicdn.com/…/data/{pasta}/{página}.jpg` da pasta que mais aparece (prefere `/0x0/`); Seus Folhetos, as `/public/gimg/…/{id}-{w}-{h}.jpg` do tamanho comprido mais comum. Mais de 2 folhetos: a IA vê só as capas (até 8 por chamada) com a cidade do CEP (ViaCEP) e responde `sim|nao|nao_sei` (guardado em `_vale`). Até 2 folhetos por loja, até 12 páginas, 8 por chamada, com o pedido de `instrucoes_encarte`. A resposta fica em `itens[id].r` até `ate`, com os itens da lista guardados pelo nome. `precos_por_oferta` casa itens da lista com as ofertas do folheto sem IA.

### Shopee Afiliados

`POST https://open-api.affiliate.shopee.com.br/graphql`, corpo `{"query": "{productOfferV2(keyword: \"…\", sortType: 1, page: 1, limit: 20) {nodes {…}}}"}`, cabeçalho `Authorization: SHA256 Credential={AppId}, Timestamp={ts}, Signature={sha256_hex(AppId + ts + corpo + Secret)}`. Entram produtos com nota ≥ 4,5 cujo nome tem as palavras do item; preço `priceMin`, link `productLink` (não o de afiliado). Erros 10020/10030/10035 param as consultas seguintes. `OFERTAS_SHOPEE_API` troca o endereço nos testes.

### AliExpress Afiliados (1.40.0)

A chamada do SDK oficial (IOP): `POST https://api-sg.aliexpress.com/sync?app_key=…&method=aliexpress.affiliate.product.query&format=json&v=2.0&sign_method=md5&timestamp={ms}&sign=…`, com a consulta no corpo (`keywords`, `page_no`, `page_size`, `target_currency=BRL`, `target_language=PT`, `ship_to_country=BR`). `sign` = MD5 em maiúsculas de `Secret + nome1valor1nome2valor2… (todos os parâmetros, do endereço e do corpo, em ordem) + Secret` (`aliexpress_assina`). Erro do portão: `{"error_response": {code, msg, sub_msg}}` (`ALIEXPRESS_ERROS`: App Key, assinatura, limite, sem acesso); da consulta: `aliexpress_affiliate_product_query_response.resp_result.resp_code` (405 = nada achado; outro que não 200 = recusou). Produtos em `result.products.product[]`: preço `target_sale_price` só em `BRL` (`aliexpress_preco`), avaliação `evaluate_rate` ≥ 90%, o nome com as palavras do item (`combina`), link `product_detail_url` (não o de afiliado). `busca_aliexpress` roda depois da Shopee, com `online` nas categorias e `aliexpress` em `online.marketplaces` (`aliexpress_ligado`); com as chaves, `mkts_online` tira o AliExpress da IA. `relatorio.aliexpress` conta os preços achados; na página, `pelaApi(nome)` põe o **Preço pela API** (Shopee, AliExpress e, pelo SerpApi, Amazon e Mercado Livre; desde a 1.153.0, pela chave ligada: o `pela_api` do `/api/estado`). Salvar as chaves põe `aliexpress` em `online.marketplaces`. `OFERTAS_ALIEXPRESS_API` troca o endereço nos testes.

### SerpApi: Amazon Brasil, Google Shopping Brasil e Mercado Livre

Chave e opções (`amazon`, `shopping`, `ml`) ficam em `segredos.json` sob `serpapi`. Cache de 12 h em `serpapi_cache.json` (`SERPAPI_TTL`, até `SERPAPI_MAX_CACHE` = 300 itens + `_conta` com a cota mensal). `testar_serpapi` chama `GET /account` (`SERPAPI_CONTA`, 0 buscas gastas) e guarda `usadas`, `restam`, `mes` e `renova`. `busca_serpapi_shopping` (`engine=google_shopping`, `google_domain=google.com.br`, `gl=br`, `hl=pt`) busca preços para os marketplaces ativos e para lojas físicas acompanhadas que ainda não vieram do site (`_fisicas_shopping`), rodando antes das APIs diretas para que estas prevaleçam. `busca_serpapi_amazon` (`engine=amazon`, `amazon_domain=amazon.com.br`, `language=pt_BR`, `delivery_zip` pelo CEP) roda quando `serpapi_amazon_ligada(cfg)` está ativa, usa frete `0` para itens Prime com assinatura `prime`, extrai link direto `/dp/<ASIN>/` e tira a Amazon da IA (`mkts_online`). `OFERTAS_SERPAPI` e `OFERTAS_SERPAPI_CONTA` trocam os endereços nos testes.

1.153.0, o **Mercado Livre** (`busca_serpapi_ml`, `engine=mercado_libre`, `filters=ITEM_CONDITION:2230284`: só produto novo): roda com `serpapi_ml_ligado(cfg)` (a chave, a opção `ml` e o `mercadolivre` em `online.marketplaces`) e tira o Mercado Livre da IA. Sem a opção guardada, `serpapi_ml_opcao` liga só com a Amazon e o Google Shopping ligados. A propaganda (`/mclics/`, `click1.`) fica de fora, e o link sai sem o rastro do «#» (`_link_ml`). A Amazon e o Mercado Livre usam o mesmo `_busca_serpapi_loja`. O `_frete_serpapi` lê o grátis com condição («em pedidos acima de R$ 79») como `carrinho`. Quando o limite acaba no meio, `_serpapi_parou` anota os itens que faltavam como sem resposta, e o `_o_que_fica` guarda o preço de antes deles, também o do Google Shopping. O **Testar agora** das duas lojas pergunta ao SerpApi (`SERPAPI_LOJAS`), 1 busca do plano, guardada por 12 horas.

### Preços online e de quando são

Preço online: `{preco, frete, prazo_dias, obs}`; `frete: null` com `carrinho: true` quando a loja só mostra no carrinho (a IA responde `"frete": "carrinho"`). Lojas de `online` que não são marketplace ganham `regional: true`. Cada item da lista tem `vistos: {rede: {em, via}}` com `via` = `site`, `api`, `encarte` ou `web`.

### Uso da IA

As ações `ai_task.generate_data` e `conversation.process` não devolvem tokens nem custo. O add-on conta cada chamada em `uso_ia.json` (por dia, até 120 dias): tipo (`busca`, `itens`, `encarte`, `fotos`, `cupons`, `teste`), entidade, resultado (`ok`, `cota`, `formato`, `erro`), segundos, imagens e tokens estimados (caracteres do pedido e da resposta ÷ 4).
Com `config.sensores` ligado (vem desligado; na tela, **Criar sensores**, com a lista `#sensLista` num `.sub-box` embaixo), a cada chamada e na virada do dia publica `sensor.economia_ia_hoje` pela API de estados do HA: o estado é o número de chamadas de hoje (`state_class: total_increasing`) e os atributos trazem `erros`, `cota_excedida`, `tokens_texto_estimados`, `imagens`, `por_tipo`, `ultimos_7_dias`, `este_mes` e `ultima_chamada`. O sensor some se o HA reiniciar e volta no minuto seguinte. Desligado, o add-on apaga o sensor (`DELETE /api/states/...`) ao iniciar e quando a opção muda.

Os sensores da lista (1.21.0): `estados_lista(cfg, of)` monta `sensor.economia_melhor_loja` e `binary_sensor.economia_oferta`. A melhor loja usa `redes_acompanhadas` (as mesmas lojas do `dados_lista`, sem as online) e `valor_total` (o clube só nas lojas de `config.clubes`); para cada loja, conta os itens da lista com preço lá e soma `preço × qtd_item`; vence a que tem mais itens e, empatado, o menor total; `economia` soma `(média das lojas − preço lá) × qtd` nos itens dela. A oferta usa `_ofertas_vivas` (sem as escondidas e as de `nunca`) e a regra do `economia_preco`: todas as palavras do item (com mais de 2 letras e sem os números) no nome da oferta. `publica_sensores_lista` (no `laco_sincronizacao`, a cada minuto, e depois do `publica_sensor_uso`) só manda quando o corpo muda (`_sensores_lista["sig"]`) ou a cada 15 minutos; `remove_sensor_uso` apaga todos. 1.124.0 (`_revisao/sensores.md`, SE-EC1, SE-EC2 e SE-VA2): o `estados_lista` monta também o `sensor.economia_hora_de_repor` (`estado_hora_de_repor(cfg, hoje)`: os `itens_reposicao` com `repor_proxima <= hoje` fora da lista, a conta do `hora_de_repor` do `dados_graficos`; `itens` com `desde` e `proximos_7_dias` com `quando`, até `SENSOR_ITENS`) e, com o `postos_on`, o `sensor.economia_gasolina` (`estado_gasolina(hoje)`: o `graficos.combustivel` do `COMB_MES`, R$/L sem `device_class`, `etanol`, `abasteca_com` pelo `graficos.ETANOL_VALE` e `variacao_mes` só com o mês de antes seguido). O `_publica_sensores_lista` guarda em `_sensores_lista["pub"]` o que mandou e apaga o que saiu do `estados_lista` (a gasolina sem os Postos; forçado, também o que ficou de antes); o PUT do `/api/config` manda de novo, forçado, quando o `postos` muda com os sensores ligados. O `laco_sincronizacao` chama o `rodada_sensores(agora)`: a cada `CONFERIR_SENSORES` (300 s), um GET do primeiro de `sensores_mandados()` (em ordem alfabética, com o `sensor.economia_ia_hoje` quando `_sensor_dia["uso"]`); o 404 zera o `sig` e chama o `publica_sensor_uso` (o da IA e os da lista, na hora); outro erro espera a volta seguinte. O cartão **Sensores** do `painel.html` não tem mais o `so-ia`: os da lista não dependem da IA; o `#sensGas` some com o `semPostos`.
Com `config.usar_ia` em `false`, nenhuma chamada de IA sai: `/api/buscar`, `/api/ler-lista` e `/api/voz` respondem 400.

### O que compensa mais no roteiro (1.25.0)

`compensaDe(it, p, r)`: sem `it.escolha`, a `dica` do `melhorTamanho` (só com `principal` e numa loja física) vira a opção do item no `itensDoRoteiro` (`{y: {id, v: total do pacote, obs: o tamanho}, q: 1, auto: true}`, como uma escolha). Na parada, o item mostra o tamanho e "o que compensa mais".

### Benefícios do clube (1.24.0)

`POST /api/clube/beneficios {nome, clube}` (409 com a IA desligada): `beneficios_clube` chama `chamar_ai_task("EconomIA: clube <nome>", instrucoes_clube(...), uso="busca")` (tipo `clube` no Uso da IA), confere com `limpa_clube` (o nome do clube, custo, como entrar, até 8 benefícios com título, a fonte só se `url_ok`; sem clube, `{clube: null, beneficios: []}`) e guarda em `clubes.json` por `chave_loja(nome)`. `/api/estado` manda `clubes`; na página, `beneficiosHtml(c, l)` (ao lado do `clubeHtml`, nas lojas com clube ou já procuradas) e `buscaBeneficios(rid, lote)`; o aberto fica em `CLUBE_ABERTO`. **Benefícios de todas** (`#benTodas`, `beneficiosTodas`): `lojasBeneficios()` junta as lojas acompanhadas das abas com clube e os marketplaces de `online.marketplaces`, uma por `chaveLoja`, menos as procuradas há menos de `BEN_DIAS` (60, o `DIAS_CLUBE` do servidor), e chama `buscaBeneficios(rid, true)` uma de cada vez (sem o aviso nem abrir os benefícios de cada uma; um erro para o lote); `BEN_LOTE.parar` é o **Parar**, e o andamento vai em `#benTodasMsg`.

### Mercados da região que entregam (1.22.0)

`config.online.entrega_km` (na tela, 10, 15, 20, 30, 50 ou o Outro; `entrega_km(cfg)` aceita qualquer número maior que `raio_km`, até 50, e sem escolha usa 15 ou o primeiro pronto maior) e `online.entrega_sim` (nomes confirmados à mão). `mercados_da_regiao(cfg)` lê os mercados do mapa (`osm_lojas` com `tipos`: primeiro as redes de `REDES_REGIAO` pelo nome e pela marca, depois supermercados e atacados; com chave, `google_redes`, uma Text Search por rede com `locationBias` na distância de entrega, porque o Nearby traz só os 20 mais perto) entre `raio_km` e `entrega_km`, um por rede, sem as redes com loja no raio (`categoria_da_loja`), até 12, e confere a entrega com `testa_entrega(site, cep)`: `testa_site` (robots.txt e a VTEX) e a consulta `/api/checkout/pub/regions` (com vendedor: entrega; vazia: não entrega; sem consulta, bloqueado ou sem site: `atende: None`, com os passos). Guarda em `mercados_regiao.json` por 7 dias (a chave muda com a casa, o raio, a distância e o CEP). Lido no começo da busca, no **Encontrar lojas** e em `POST /api/regiao/atualizar` (a página chama ao ligar o interruptor ou mudar a distância). `aplica_regiao` (no `mesclar_resultado`) põe cada um em Online (`regional`, `distancia_km`, `lat`/`lon`, `entrega`, e `entrega.confirmada`); `candidatos_site` manda para a busca direta os que o site diz que entregam; `entrega_txt` diz à IA a distância e os que entregam (pelo site ou confirmados). Os que não entregam e não foram confirmados ficam fora das acompanhadas (`nao_entrega` no `redes_acompanhadas`; `acompanha` na página), e o raio deles é o de entrega (`raioDe(id)` na página). Na página: `pintaEntregaKm`, `atualizaRegiao`, `entregaHtml` e `entregaSim`; só a loja do raio da casa esconde o mesmo mercado em Online.

### Ofertas: lojas que aparecem e o Destaque

`acompanha(id)` na página: além de `lojas.ignorar`/`manter` e do raio, na aba Online o marketplace fora de `online.marketplaces` (`mktDe(nome)`) e os mercados da região com `online.mercados_entrega` desligado não contam. Ligar uma dessas lojas em Mais › Lojas (`setAcompanha`) liga também o marketplace na busca ou os mercados da região; desligar tira o marketplace da busca. 1.153.0: o `marcaMkt(id, on)` faz isso na linha da loja, na caixa `data-mkt` e nas Integrações (`marcaNasLojas`), e, ao marcar, tira as linhas `onli-…` da loja de `lojas.ignorar` (ficava escondida). Os botões de loja (`pintaFiltros`) mostram só as lojas com oferta para mostrar (`comOferta`; as escondidas não contam), e somem com menos de 2. As escondidas (`escondida(o)`: perfil, `perfil.nunca` e `ocultas`) ficam fora de `#deals`, no fim, em `#dealsInat` (`<details class="inativas">` **Escondidas (N)**, recolhido; aberto só até sair do app, em `OCULTAS_ABERTO`), com as mesmas ações (`acaoOferta`); os cupons vencidos (`valido_ate` antes de hoje), em `#ticketsInat` (**Vencidos (N)**, `VENCIDOS_ABERTO`). É a regra dos apps da família: inativos no fim, recolhidos, com o nome e a contagem, como as **Inativas (N)** de Mais › Lojas. O **Destaque para você** é um botão: volta o filtro para Todas e rola até a linha (`li[data-oferta]`), que pisca (`.achada`).

### CorrerIA (o WhatsApp e qualquer IA com MCP)

O contrato é o mesmo dos outros apps (AGENTS.md do CorrerIA). Com `correria: true` na configuração (**Mais › Configurações ›
Integrações › CorrerIA**, desligado por padrão e sem depender da IA), `publicar_correria` grava `share/economia/correria.json`
(`OFERTAS_SHARE`, modo 600, de uma vez): `app: "economia"`, `nome`, `assunto`, `versao` (a do `config.yaml`, `VERSAO`), `url`
(`http://<nome do contêiner>:8099`; `OFERTAS_URL_INTERNA` troca), `ip_url`, `chave` (própria, em `/data/correria.key`) e
`ferramentas: "/api/integracao/ferramentas"`. Sem `rota`: a conversa fica com a IA do CorrerIA. Grava no `main()` e quando
o PUT `/api/config` liga ou desliga; desligado, o arquivo some. A rota (`Painel._ferramentas`) não passa pelo ingress: vale
a chave (`Authorization: Bearer`, `hmac.compare_digest`) com a opção ligada; senão 401. `GET` → `{instrucoes, ferramentas}`
(`FERRAMENTAS_CORRERIA`); `POST {nome, argumentos, pessoa, cliente}` → `{texto}`, 400 `{erro}` (`ErroFerramenta`: o que
vale) ou 404. Ferramentas: `lista`, `preco`, `ofertas` (`categoria`, `loja`, `busca`, `limite` até 50; 1.151.0: `ordem`, `so_da_lista`), `cupons` (leitura,
com `redes_acompanhadas` e sem as escondidas) e `por_na_lista`, `tirar_da_lista`, `comprei` (`data` até hoje; 1.152.0: `outros` e `total_pago`), que gravam
como a tela (`entraNaLista`, `vaiProHistorico` → `vai_pro_historico`): o item é achado pelo nome igual ou pelo único que
contém o nome (`_indice_na_lista`). Cada gravação guarda a versão anterior, sobe a `rev` com `mudou_por: "CorrerIA"` (a
página avisa "pelo CorrerIA"; a próxima gravação tira) e entra no `DIARIO` (`novo` com o `item`, `saiu`, `compra`): a página
que gravar com a revisão velha junta pelo `aplicar_diario`. O último uso fica em `CORRERIA_USO` e vai no `/api/estado`
(`correria: {ligada, ultimo}`). `redes_acompanhadas` também tira, em Online, o marketplace fora de `online.marketplaces`
(`mkt_id`) e os mercados da região com `mercados_entrega` desligado (a mesma regra da página).

**1.51.0, Memória da IA**: o CorrerIA 1.28.0 grava em `share/correria/lembrancas.json` as frases que a casa pediu para a IA lembrar (`{lembrancas: [frases]}`); com a opção CorrerIA ligada aqui, `lembrancas_da_casa()` as põe logo depois da guarda `IA_SO_MATERIAL` em toda chamada do `chamar_ai_task` (relido uma vez por minuto; `ECONOMIA_LEMBRANCAS` troca o arquivo nos testes). Só leitura; nada sai do Home Assistant.

**1.62.0, `ler_arquivo` com `nota: true`**: a foto de uma nota ou cupom de compra (`ler_nota_correria`, `instrucoes_nota`, a chamada «EconomIA: ler nota»; na 1.134.1, `tarefa_ia("nota")`): a loja, a data, o total e o preço de cada item, com os que estão na lista (`nome_parecido`); nada fica guardado e a foto sai da pasta de mídia; sem CPF, nome, endereço ou cartão. 1.153.0: a linha diz quantos vieram («Leite integral (3): R$ 15,00», ou os quilos), para o `comprei` achar o preço de um, e o número que a IA manda como texto («43,00») vale.

**1.50.0, `ler_arquivo`**: ferramenta de leitura com `anexo: [image/jpeg, image/png, image/webp]` (o CorrerIA 1.24.0 manda a foto da conversa em `anexo`, fora dos argumentos; `usar_ferramenta(..., anexo=)`, `ler_arquivo_correria`): roda o `ler_lista` da página numa leitura só dela (`LEITURAS["correria-…"]`, apagada no fim), com os mesmos limites (até 6 MB), e devolve os itens em texto, marcando os que já estão na lista; nada é gravado. O pedido da rota aceita 12 MB.

**1.64.0, o que só a tela fazia** (a auditoria da tela contra as ferramentas): `opcoes` (leitura: `_ferr_opcoes`) e `mudar_opcoes` (`_ferr_mudar_opcoes`: `cep`, `raio_km`, `tipos`, a casa em `perfil`, `opcoes.listas`, `itens_sem_preco`, `encartes_auto`, `lojas_diretas`, `repor`, `sensores`; 1.151.0: `backup_sozinho`; depois de gravar, o `publica_sensor_uso`, como o PUT `/api/config`; o `integracao.json` é do `gravar_config`, pelo `integracao_conferir`), `esconder_oferta` (`ocultas`, pelo `idOf` da página), `nunca_mostrar` (`perfil.nunca_produtos`), `clube` (`clubes`), `escolher_loja` (`item.escolha = {rede, q: null, obs: ""}`, o Escolher da tela; `automatico` tira), `apagar_cupom` (`cupons_meus`), `tirar_da_reposicao`, `editar_lista` (`novo_nome`, `recomecar`: `comprados` vazio, `apagar`: tira dos itens e do roteiro) e `fazer_backup` (o `criar_backup`, fora do `FERR_IMPL`). A mudança de cada uma vai para o `DIARIO` como `{"tipo": "refaz", nome, args}` (`_refaz`), com os argumentos já resolvidos (`_id` da oferta, `_rede` da loja): o `aplicar_diario` roda a mesma ferramenta na configuração da página que gravou com a revisão velha (um erro ali é ignorado). Teste: `test_1_64_o_que_so_a_tela_fazia` no `tests/test_correria.py`.

### Conversa com a IA

1.89.0 (o dono: "pode enviar vários arquivos de uma vez"; "se eu coloco uma foto mesmo assim puder mandar um áudio junto?"):
o `CHAT_MAX_ARQ` e o `MAX_ARQ_CHAT` do servidor com 6, fotos e PDFs juntos (saiu o «Envie um PDF por vez» do `poeArqs` e do
`arquivos_chat`); o `escolheArqChat` com o `multiple` nas Fotos e no Arquivo (fora do app do Android, `haAndroid`); o
`CHAT.fonte` guarda de onde veio o último, e o `[data-chat-mais]` do `pintaArqs` (**Adicionar mais**) abre o mesmo; a câmera
da Conversa (`abreCam('chat')`) fica aberta: o `CAM.n`, a dica com quantas e o `#codCamPronto`, e fecha sozinha na sexta;
com arquivo e a caixa vazia, o `pintaEnvio` mostra o `#chatMic` (`.chat-falar2`, «Falar: junto com os arquivos») ao lado do
`#chatEnv`, e o que se fala vai para a caixa, como sempre; com arquivo, o `#chatQ` (o ✨) some.

1.92.0 (o dono: "nas conversas não tem como o CTRL V anexar a foto que está no clipboard?"): o `paste` do documento, com a
Conversa aberta (`CHAT.aberto`), sem esperar a IA nem gravar, manda as fotos e os PDFs da área de transferência ao `poeArqs`
(o mesmo do clipe, até o `CHAT_MAX_ARQ`; sem fonte antes, o `CHAT.fonte` vira `arquivo`, para o Adicionar mais); sem arquivo,
o texto colado segue para a caixa. Teste: o colar no `tests/e2e/ec_chat.py`.

1.45.0: ouvindo (`CHAT.voz === 'on'`), o `pintaMicChat` esconde o clipe e mostra o `#chatMicX` (Cancelar), que chama o
`paraVozChat` (o gravador é cancelado e nada vai para a caixa). No Uso da IA, `provedoresIA(ids)` devolve todos os
provedores das IAs em uso (pelo id e pelo nome) e o `#usoProv` ganha uma linha de cada (`NOTAS`): o Gemini no Google AI
Studio (Dashboard › Usage; os créditos, em Billing), o Claude no Claude Console (`/usage` e `/settings/billing`).

`conversar` no `server.py`. A página manda as últimas 12 mensagens (até 2000 letras cada; a mensagem da IA leva junto
"(Sugeri: …, feito)" com as ações e o que a pessoa fez) e a tela aberta. `contexto_chat` monta o que a IA vê: data e dia
da semana, tela, casa (`descreve_casa`), clubes, a lista com o mais barato e as compras (`dados_lista`, até 80 itens), o
histórico mais comprado fora da lista (15), as ofertas de maior desconto das lojas acompanhadas (`redes_acompanhadas`;
15, ou 40 na tela Ofertas; sem as escondidas) e os cupons válidos (confirmados e os do usuário). A IA é sempre uma tarefa
de IA (`ia_da_conversa`: a de fotos, a de busca ou a opção do add-on, só `ai_task.*`; sem nenhuma, a preferida do HA),
nunca `conversation.*`. A resposta pedida é `{"resposta", "acoes"}`; texto solto também vale como resposta. As ações
(`por_na_lista`, `tirar_da_lista`, `comprei`, `buscar`, `abrir`) passam por `acoes_validas`: item da lista pelo nome
normalizado (ou o único que contém o nome), produto novo só se não estiver na lista, tela que existe, sem repetidas, até 6.
Uso contado como `conversa`. **Vale a pena?** (cada oferta, 1.6.0) manda `web: true`: o uso vira `avaliar`, e `ia_da_conversa(web=True)` prefere a IA de busca (a de fotos depois), sempre só `ai_task.*`; as instruções pedem o veredito (Vale a pena, Depende ou Não vale) com a nota, as avaliações, as reclamações e o preço de costume pela busca na web. A página guarda a conversa no `localStorage` do aparelho (`ofertas-bairro:chat`, 40 mensagens). As perguntas prontas (`pintaSug`) são botões em linhas (`.chat-sug-l`, um embaixo do outro, com o ✨ `SVG_BRILHO` na frente), como nos outros apps.

### Leitura de fotos

As imagens são gravadas por um instante em `/media/economia` (o add-on mapeia a pasta `media`) e vão para `ai_task.generate_data` como `attachments` (`media-source://media_source/local/economia/...`). O arquivo é apagado depois da resposta.

### Sincronização com a lista do Home Assistant

A cada minuto (e quando o painel volta a ficar visível), o add-on lê a lista escolhida com `todo.get_items`:
item novo pendente entra na Minha lista (`origem: "ha"`); item que passa a concluído registra a compra do dia.
1.153.0: como no Comprei hoje da tela, ele também recomeça a Reposição do item (`_comprou_la`) e avisa o InventarIA
(`inventario_comprado`, fora da `_cfg_trava`; os consumíveis só são lidos quando há uma compra nova). O `de_la` do arquivo da
sincronização guarda o que a compra mudou (`{dia, rep, desde, con, dura_ate}`; a 1.152.0 guardava só o dia), e o item reaberto no
mesmo dia desfaz (`_reabriu_la`): a compra sai, a Reposição volta à data de onde contava (a que a pessoa mudou no meio fica) e o
InventarIA recebe `POST /api/integracao/consumiveis/desfazer {nome, dura_ate}`, o Dura até de antes. O InventarIA que não tem essa
rota responde 404, e lá o consumível segue contando de hoje.
No outro sentido, usa `todo.add_item` para itens novos do painel e para os que devem acabar em até um dia.
`config.json` tem `rev`, que sobe a cada gravação; se o painel salvar com uma revisão antiga, o servidor junta as mudanças que vieram do HA antes de gravar.

O servidor só aceita conexões do ingress (`172.30.32.2`). Para testar fora do HA:
`OFERTAS_ALLOW_ALL=1 OFERTAS_DATA=/tmp/ofertas python3 economia/app/server.py`

- 1.58.0 e 1.59.0: `historico_precos` (o `precos_dia.json`), `lojas`, `mudar_loja` (o diário `loja`: `{rede, ativa, manter}`; 1.153.0: com `mkt`, a loja online sai de `online.marketplaces` e volta, também a que a última busca não trouxe) e `buscar_agora` (o `buscar` ou o `buscar_itens` numa thread, com a mesma trava do `POST /api/buscar`).

## config.json

```json
{
  "cep": "01000-000",
  "raio_km": 2,
  "categorias": ["farmacias", "mercados", "petshops"],
  "lojas": {"ignorar": ["raia"], "manter": ["imperatriz"], "adicionar": [{"categoria": "mercados", "nome": "Mercado Salles", "site": "https://www.mercadosalles.com.br/ofertas"}]},
  "lista": [{"produto": "Café torrado e moído · 500 g", "compras": ["2026-09-20", "2026-09-30"]}],
  "perfil": {"adultos": 2, "criancas": 0, "bebes": 0, "pets": {"cachorro": 0, "gato": 1, "outros": 0}, "restricoes": [], "interesses": ["skincare", "cafe"], "nunca": ["alcool"]},
  "cotidiano": {"mercado": ["sab"], "farmacia": ["qua"], "avisar": "vespera", "estoque": "pouco|normal|bastante"},
  "roteiro": {"paradas": 2, "escopo": "tudo|acabando"},
  "ia": {"busca": "conversation.google_generative_ai", "fotos": "ai_task.google_ai_task"},
  "usar_ia": true,
  "sensores": false,
  "opcoes": {"itens_sem_preco": true, "encartes_auto": true, "lojas_diretas": true},
  "reposicao": [{"id": "r1ab2", "nome": "Filtro de água", "cada": 6, "unidade": "dia|semana|mes", "desde": "2026-11-04", "origem": "cronologia|inventario"}],
  "repor": {"cronologia": false, "inventario": false},
  "clubes": ["merc-condor"],
  "cupons_meus": [{"id": "meu-1", "rede": "farm-panvel", "beneficio": "20% em protetor solar", "codigo": null, "valido_ate": "2026-10-24"}],
  "ocultas": ["giassi-cerveja-12"]
}
```

## ofertas.json

```json
{
  "versao": 2,
  "gerado_em": "2026-10-19T07:52:00-03:00",
  "proxima_atualizacao": "2026-10-26T07:52:00-03:00",
  "lista": [{"produto": "Lysoform", "precos": {"giassi": 21.9, "atacadao": 17.49},
             "base": {"quantidade": 1, "unidade": "L"},
             "tamanhos": [{"rede": "atacadao", "embalagem": "Galão 5 L", "quantidade": 5, "preco": 79.9}]}],
  "categorias": [{
    "id": "mercados", "nome": "Mercados", "singular": "Mercado",
    "redes":   [{"id": "giassi", "nome": "Giassi", "curto": "Giassi", "nota": "texto opcional"}],
    "lojas":   [{"rede": "giassi", "distancia_km": 0.8, "horario": "Aberto até 22h", "fontes": ["Site", "Encarte"]}],
    "cupons":  [{"rede": "giassi", "codigo": "X", "valor": 10, "beneficio": "R$ 10 de desconto", "condicao": "Acima de R$ 100", "valido_ate": "2026-10-31", "status": "confirmado|testar|login"}],
    "ofertas": [{"id": "giassi-arroz-5kg", "rede": "giassi", "produto": "Arroz branco tipo 1 · 5 kg", "preco_normal": 27.9, "preco_oferta": 21.9,
                 "tipo": "promo|clube|atacado", "unidade": "kg", "condicao": "A partir de 12 unidades", "receita": "tarja|mip", "tags": ["alimentos"]}],
    "contas":  [{"rede": "condor", "libera": "Ofertas ativadas no Clube Condor", "status": "pendente|conectada"}]
  }]
}
```

- `lista[].links`: `{rede: URL}` da página do produto de cada preço; `tamanhos[].fonte` é o link de cada embalagem. Sem link, o painel abre a busca do produto na loja (Mercado Livre, Amazon, Shopee, Magalu) ou no Google.
- `relatorio`: `{categorias: {id: {ok, ofertas, lojas, precos} | {ok: false, erro}}, sem_preco: ["item"], falhas: []}`, da última busca. O registro do add-on mostra, por categoria, quantas lojas, ofertas e preços vieram e quantos foram descartados, e por quê.
- A IA recebe os itens da lista numerados e responde `"item": 1`; o add-on também aceita o nome exato ou parecido. Preço sem link é aceito (`fonte: null`); oferta sem preço "de" vira `tipo: "preco"` (ou `"encarte"`). Preço de loja pode ter `obs` com o produto achado: `{"preco": 32.9, "obs": "Finish 1 kg"}`.
- `ofertas[].id` precisa ser estável entre semanas: é o que o botão "Não mostrar" guarda.
- `redes[].id` é único entre todas as categorias.
- `lista[].produto` usa o mesmo texto da lista do `config.json`.
- `lista[].base` é o tamanho a que `precos` se refere, em `L`, `kg`, `un` (com `rotulo`, como `"rolo"`) ou `m`. `tamanhos` traz as outras embalagens, com a quantidade total na mesma unidade e o preço do pacote inteiro (online, com `frete` e `prazo_dias`). Ofertas podem ter `tamanho: {quantidade, unidade}` para mostrar o preço por litro ou quilo.
- Se duas categorias usarem bases diferentes para o mesmo item, os preços da segunda viram `tamanhos`.
- Encarte do site: para cada loja em `lojas.adicionar` com `site` (e até `OFERTAS_AUTO_ENCARTES`=2 lojas achadas pela busca com `site` e sem preço), o add-on baixa a página, pega as imagens grandes e PDFs (no Wix pede a versão de 1600 px; no `srcset`, separa só na vírgula com espaço ou depois de "1x"/"480w", porque o endereço do Wix tem vírgulas) e manda para a IA de fotos. Ofertas de encarte têm `encarte: true`, `valido_ate` e podem vir sem `preco_normal` (`tipo: "encarte"`). Lojas ganham `site`, `encarte_auto` ou `site_sem_encarte`.
- Os endereços que vêm das lojas e das páginas (o site, o encarte, o sitemap, as páginas de produto e o VTEX da loja: `baixar`, `pagina_resp`, `http_json`) abrem pelo `_abridor_internet` (a revisão completa de 9/12): o `ips_conferidos` resolve o nome e exige `is_global` em todos os endereços, a conexão vai nos IPs conferidos, um de cada vez até um responder (`_conexao_nos_ips` e `_ligar`, desde a 1.144.0; antes, só o primeiro; o nome fica no Host e no certificado), cada redirecionamento passa de novo pela conta (`_RedirecionaConferido`, só http e https) e o `_SoWeb` recusa file, ftp e data. `OFERTAS_REDE_LOCAL=1` (só nos testes, as lojas falsas em 127.0.0.1) pula a conta. As APIs fixas (ANP, Mercado Livre, Open Food Facts, Google, Brave, Shopee, AliExpress) e os outros apps da família ficam como estão.
- Loja com preço de clube: `precos[rede] = {"preco": 18.49, "clube": 16.99}`. O painel e a exportação usam `clube` só para as redes em `config.clubes`.
- `config.ia.busca` pode ser uma tarefa de IA (`ai_task.*`, chamada com `ai_task.generate_data`) ou um assistente de conversa (`conversation.*`, chamado com `conversation.process`); a leitura de fotos sempre usa tarefa de IA (`config.ia.fotos`).
- Categoria `online`: ofertas têm também `frete`, `prazo_dias`, `vendedor`, `oficial`, `importado` e `unidades`; na `lista`, o preço de um marketplace é um objeto `{"preco", "frete", "prazo_dias", "obs"}`. O painel compara `preco + frete` com o preço das lojas.
- `config.online`: `{"marketplaces": ["mercadolivre", "amazon"], "assinaturas": ["prime", "melimais"]}`. Sem o `marketplaces` (quem não escolheu), valem o Mercado Livre e a Amazon; 1.153.0: a lista vazia é nenhuma (`mkts_marcados`). Só com o Online ligado, nada marcado e os mercados que entregam desligados (`sem_onde_buscar`), a busca para com o `SEM_LOJA_ONLINE`; na página, o `erroVale` tira esse erro quando a pessoa marca uma.

### Etiquetas (`tags`) usadas pelo perfil

| Etiqueta | Efeito |
| --- | --- |
| `bebe` | Escondida se o perfil não tem crianças nem bebês. |
| `pet`, `gato`, `cachorro` | Escondida sem pets (`perfil.pets` com zero em tudo), ou se o animal não é o da casa. |
| `lactose`, `gluten`, `carnes`, `acucar` | Escondida pelas restrições (`vegetariano` usa `carnes`). |
| `alcool`, `medicamento`, `maquiagem`, `geriatrico` | Podem ir para "Nunca mostrar". |
| `skincare`, `cafe`, `bucal`, `suplementos`, `limpeza`, `carnes` | Interesses: sobem na lista. |

## Página de ofertas do site (sem IA)

Para lojas sem busca direta e sem sitemap, `testa_preco_loja` lê a página do site (a de `lojas.adicionar` com o mesmo nome vale mais que a do mapa; sem caminho, a inicial) com `ofertas_do_site`: `le_pagina_ofertas` respeita o `robots.txt` (`robots_permite` com o caminho), guarda o resultado em `paginas_ofertas.json` por 12 horas e devolve até 3 links do mesmo site com "oferta" ou "promo" no caminho; o primeiro também é lido se a página trouxe menos de 60 produtos. `ofertas_da_pagina` tenta, nesta ordem: `Product` do schema.org (também dentro de `ItemList`/`@graph`, sem os fora de estoque, via `produto_ld`); dados em `<script>` (`NOME_JSON` + `PRECO_JSON` vizinhos, na ordem em que aparecem; `sellingPrice`/`bestPrice` inteiros em centavos); e o texto (`blocos_da_pagina` junta "R$" + "159" + ",90" e marca `<del>/<s>` como riscado; `ofertas_texto` fecha um cartão a cada nome de produto novo, descarta parcelas e frete, e o riscado ou "De R$" vira `preco_normal`). Achou: `como: "ofertas_site"`, com `url` e `nome`. Na busca, `busca_paginas_ofertas` (até 8 lojas, logo depois das páginas de produto) passa as ofertas por `precos_por_oferta` e devolve a categoria com `_via: "site"` e até 20 ofertas.

## Escolha, economia e preço antigo

- **Escolha:** `lista[i].escolha = {rede, q, obs}`, com `q` nulo para o tamanho de sempre. `botaoEscolher` vai nos chips das lojas e nas linhas de `melhorTamanho`; `ehEscolha` compara loja, quantidade (`igualQ`) e nome. `escolhaDe(it, p)` acha a opção na busca atual (`precosDe` ou `opcoesTamanho`). `caixaEscolha` mostra "Sua escolha", a mais barata e o Desfazer. `itensDoRoteiro` troca o `p` do item pela escolha.
- **Economia do item:** `p[1].v - p[0].v`, ou `best.v - dc.porBase` com o tamanho que compensa. `oportunidades` soma a mesma diferença.
- **Preço antigo:** a busca pelo site (`_via: "site"`) devolve na categoria `_buscados` (itens) e `_redes_buscadas`. `mesclar_resultado` tira do resultado anterior o preço, o link, o visto e os tamanhos dessas lojas para esses itens antes de juntar o novo, menos os da loja que não respondeu pelo item (1.144.0, `_mudo`). `juntar_focada` apaga os dois campos antes de gravar.
- **Abas da Lojas:** `ui.lojasAba` (no navegador). Com `TERMO_LOJA`, todas as categorias aparecem.

## Histórico da lista

`config.historico` (até 300): `{produto, compras, saiu}`. `vaiProHistorico` recebe o que sai da lista (Tirar da lista, Limpar lista) e junta as compras se o item já estava lá; com mais de 300, ficam os mais comprados e os que saíram por último. `entraNaLista(nome)` é usado pelo Adicionar, pelos itens das fotos e pelo toque no histórico: tira do histórico e devolve as compras. O Desfazer do Limpar tira do histórico o que voltou. `pintaHist` ordena pelos mais comprados (depois a última compra e a saída), esconde o que já está na lista e filtra pelo que está escrito em `#novoItem`; o número no botão é o total.

## Categoria da loja nos preços sem IA

`lojas_perto_cat(cfg)` dá `{nome normalizado: categoria}` de todas as lojas físicas do raio (sem o limite de 20 de `lojas_perto`, que é só para o texto da IA) e das cadastradas pelo morador. `categoria_da_loja(nome, perto)` usa esse mapa (também por `mesma_loja`) e devolve "online" para quem não está nele. `busca_catalogos`, `busca_sites` (marketplace é sempre online) e `busca_direta` (só as VTEX achadas; Giassi e Angeloni continuam fixos) usam isso no lugar da categoria guardada em `lojas_site.json`. Na troca do preço antigo, `mesclar_resultado` também tira o id da mesma loja nas outras categorias (`merc-`, `farm-`, `pets-`, `onli-` + o mesmo slug).

## Loja sem localização

Na página, `semLocal(l)` (sem `distancia_km` e sem `mapaUrl`) tira a loja da aba física em `pintaLojas` (`grupo(c, 'local')`). Na aba Online (e na procura pelo nome), as lojas físicas sem localização aparecem em `grupo(c, 'semLocal')`, "<Categoria> sem localização", junto com as cadastradas que ainda não têm dados. No servidor, `lojas_perto_cat` só conta loja com distância dentro do raio (a cadastrada sem localização não entra), então `categoria_da_loja` a manda para online. `localiza_sem_local(cfg)`, chamado no Encontrar lojas, pergunta ao Google Text Search por "nome cidade" (viés de 20 km na Casa, até 10 consultas), fica com a mais perto de nome parecido (`mesma_loja`) e grava `distancia_km`, `lat`, `lon`, `endereco` e `place_id` na loja; o resultado fica em `locais.json` por 30 dias.

## Atacarejos no mapa

`GOOGLE_BUSCA["mercados"]` inclui "atacadista". Em `google_varredura`, lugar sem tipo de mercado (`GOOGLE_TIPOS`) ainda entra se o nome bater com `ATACAREJO` (atacad…, atacarejo, Assaí, Makro, Komprão), não bater com `ATACADO_FORA` (pisos, embalagens, construção, roupas, bebidas…) e tiver um tipo de `TIPOS_ATACADO` (wholesaler, warehouse_store, food_store, discount_store). Loja de site com preço que não está entre as lojas perto (`lojas_perto`) continua indo para Online como mercado que entrega.

## Peso e volume na VTEX

Em `busca_vtex`, item com `measurementUnit` de peso ou volume (kg, g, L, ml) e `unitMultiplier` diferente de 1: `Price` e `ListPrice` são por unidade de medida; o preço da embalagem é `Price × unitMultiplier` e o tamanho é o `unitMultiplier` nessa unidade. Com multiplicador 1 e sem tamanho no nome, o tamanho é 1 kg (ou 1 L).

## Casamento do item com o produto

`PACOTE_NOME` ("com 12", "c/ 6", "cx com 4") não conta "com 10%", "por cento", "off", "reais" nem "de desconto" como pacote.

Padrão de nome do varejo: tipo + marca + variante + tamanho. `casa_lista(item, textos)` casa o item com os produtos de uma busca de uma vez; `combina(item, produto)` é o mesmo para um produto só, sem tradução.

- **Tipo:** a primeira palavra do item (`palavras_busca`, sem tamanho e sem palavras vazias) tem de ser o tipo do produto (`cabeca_bate`): estar entre as 3 primeiras palavras do nome, sem números, sem outra palavra de tipo antes (`eh_tipo`: abre o nome em pelo menos 5 produtos e em metade das vezes que aparece, pelas contas de `stats_vocab`). Se o tipo do item não for palavra de tipo (item que começa pela marca, "Churu atum"), basta estar nas 4 primeiras. `palavra_bate`: igual ou prefixo de 4+ letras.
- **Outras palavras:** todas (até 3) ou 75% (mais de 3). Cada uma vale se estiver no texto, se for do vocabulário inicial (`EQUIVALENTES` → `FRAGRANCIAS`) ou, só quando nenhum produto do mesmo tipo na busca usa a palavra (`traduz`) e ela não é marca, se o texto tiver uma das `associadas(palavra)`.
- **`associadas(w)`:** palavras que, nos nomes de produto vistos (`vocabulario.json`: até 80.000 nomes sem tamanho, mais as marcas da VTEX), aparecem junto de w (ou da raiz, "perfumad") pelo menos 3 vezes, com lift ≥ 4, df ≤ 5% e sem ser marca, tipo (primeira palavra em mais de 30% das vezes) ou palavra de menos de 4 letras. As associações ficam em memória e são refeitas quando o vocabulário muda (`grava_vocab`, no fim de cada busca e teste).
- **Mais regras do tipo:** em `cabeca_bate`, mesmo quando o tipo do item não é palavra de tipo, produto cuja primeira palavra é um tipo que o item não cita (e o item não começa por marca) fica de fora. Com 4 palavras ou mais, `pi[1]` (a palavra logo depois do tipo) não pode faltar. A associação só conta com palavras do produto que não estão no item.
- **Parecido:** com 3 palavras ou mais, se nenhum produto casa inteiro, `casa_lista` devolve "parecido" (valor verdadeiro) para o produto a que só falta uma palavra que está em `traduz` (nenhum produto do mesmo tipo usa) e não está em `RESTRICOES`. Havendo algum casamento inteiro, os parecidos viram `False`. `combina` (um produto só, sem tradução) nunca dá parecido, então o parecido não guarda EAN.
- **De onde vem o vocabulário:** `aprende_nomes` é chamado com os produtos da busca VTEX (nome e marca), os resultados da busca do site e até 40.000 endereços de cada catálogo (sitemap).
- **Busca de novo:** `termo_nucleo` (tipo + marcas do item, com o acento que a pessoa escreveu) refaz a busca quando o item inteiro não casa nada, em `busca_vtex` (40 resultados) e `busca_do_site`. `procura_catalogo` filtra antes os endereços com o tipo.
- **EAN:** `busca_vtex` devolve `ean`. O candidato que casa firme (`combina`, sem tradução) guarda o EAN em `casados.json` (`guarda_casados`, até 20 por item). Em qualquer loja VTEX, produto com um desses EANs entra como candidato mesmo com outro nome.

## Seção da loja

`busca_vtex` devolve `secao` (o caminho mais fundo de `categories`, normalizado: "acougue/aves") e `secao_nome` (o último nível, como a loja escreve). `mesma_secao(a, b)`: igual, ou uma dentro da outra.

- **`filtra_secao(item, loja, cand, eans)`**, na busca direta, depois do casamento:
  1. Entre os casados firmes (`combina`), se algum está numa seção afim do item (`secao_afim`: o começo de uma palavra do item, `w[:max(4, len-2)]`, abre uma palavra da seção, para "bovina" × "Bovinos"), saem os firmes de seções que não são afins nem aprendidas (menos o EAN conhecido).
  2. As seções dos firmes que ficaram, mais as aprendidas daquela loja (`casados.json` › `secoes[loja]`, até 4), filtram os outros candidatos (parecido, associação). Candidato sem seção passa.
- **`guarda_casados(item, eans, loja, secoes)`** guarda o EAN e a seção só dos firmes que sobraram.

## Similares

O item com `similares: true` (na lista da config) ganha, na busca direta, `similares_vtex`:

1. A seção mais comum entre os candidatos que casaram, com pelo menos 2 níveis, e a unidade mais comum.
2. A busca por facetas da VTEX (`product_search/category-1/<slug>/category-2/<slug>`, slug como o da loja: minúsculas, sem acento, hífens). Se nenhum produto vier daquela seção, busca pelo nome dela (`secao_nome`).
3. Ficam os produtos da seção (ou de dentro dela), na mesma unidade, que não são candidatos: os 6 mais baratos por unidade (1.28.0: antes, só os 3 que saíam ao menos 2% mais baratos que o melhor candidato; agora a página marca esses).

`montar_item(…, similares={rede: [produtos]})` põe `similares` na entrada: rede, nome, preço, quantidade, unidade, fonte. O campo passa por `normalizar` (rede vira id), `juntar_item` (soma), `mesclar_resultado` (guarda os de antes e tira os da loja que acabou de ser consultada) e `item_ofertas` (um por loja e nome, o mais recente; os 6 mais baratos por unidade).

Página (1.28.0): o **Buscar similares** do pé do cartão (`data-sim`, ao lado do Buscar de novo; só com `lojas_diretas` ou com os similares já ligados, quando vira **Esconder similares**) liga `estado.lista[i].similares`, grava (`salvar` devolve a promessa) e chama `buscarItem`; com similares guardados há até 7 dias, mostra esses e não busca. `blocoSimilares` mostra tudo num `<details>` recolhido como o Comparar tamanhos (**Similares (n)**, aberto depois do toque): primeiro os da medida do item, do mais barato por unidade; os que saem ao menos 2% mais baratos que o melhor preço ganham `li.conta` e a contagem ("2 saem mais em conta que o item.").

**Pelo histórico** (1.30.0): `vaiProHistorico` (e `vai_pro_historico` no servidor) guarda `similares: true` na entrada do histórico, e `entraNaLista` (e o `economia_por_na_lista`) devolve o item com ela; `similares_salvos` manda também os do histórico, para o item que volta já mostrar os guardados.

**Pôr na lista e Trocar por este** (1.29.0): embaixo de cada similar (`.sim-acoes`, com o ✓ na mesma linha). `data-simpor` chama `entraNaLista(nome)` (respeita `podePor`); `data-simtroca` troca `produto` do item pelo nome do similar, tira `escolha`, `similares` e `ean`, leva o nome de antes ao histórico (`vaiProHistorico`, com as compras) e troca o `norm` nos `comprados` das listas. Os dois recusam um nome que já está na lista. O nome do similar quebra em mais de uma linha (`overflow-wrap:anywhere`), e `.i-det`, `.i-tam` e `.tam-list` têm `min-width:0`: o nome numa linha só empurrava o cartão para fora.

**Guardados** (1.28.0): `guardar_similares` (a cada `mesclar_resultado` e busca completa) põe os similares de cada item em `/data/similares.json` (`{norm(produto): {produto, em, itens}}`, até 300, os mais recentes; os mesmos de antes ficam com a data de quando foram achados) e `/api/estado` manda `similares` (`similares_salvos`: `{nome do item na lista: {em, itens}}`). Sem similares na última busca, `similaresDe` usa os guardados e o grupo diz "Da busca de dd/mm". A escolha de um similar é `{rede, q, obs: nome, sim: true}`; `ehEscolha` ignora essas escolhas, e `escolhaDe` resolve o similar por loja e nome (`ehSim`).

## "ou" no item

`alternativas(item)` divide em " ou ". `casa_lista` casa com cada lado e junta (True > parecido > False); `combina` herda. A busca direta e a busca do site buscam cada lado (`unicos` tira os repetidos pelo link). `procura_catalogo` aceita o tipo de qualquer lado. "ou" entrou em `VAZIAS_BUSCA`.

## Correção de digitação

`corrige_palavra(w)`, no jeito do SymSpell:

- **Quando corrige:** com 150 nomes ou mais no vocabulário, palavra de 4 letras ou mais, só letras, que nenhum nome visto usa (`df`) e que não é marca.
- **Índice:** cada palavra com `df ≥ 2` e cada versão dela sem uma letra (`_apagas1`), refeito quando o vocabulário muda (`corr_de` é o `stats`).
- **Escolha:** os candidatos são os que dividem alguma versão sem uma letra com a palavra digitada. Vale a de menor distância Damerau-Levenshtein (`_distancia`, até 1 com até 5 letras, até 2 acima), desempatando pela mais usada.

`corrige_texto(t)` corrige cada palavra (menos `VAZIAS_BUSCA` e unidades) e escreve com o acento das lojas (`vocab()["formas"]`, aprendido em `aprende_nomes` e guardado em `vocabulario.json`) e com a maiúscula de quem escreveu.

Onde é usado:

- `GET /api/corrigir?texto=`: o "Quis dizer…?" da página ao adicionar.
- `relatorio.sugestoes`: os itens sem preço, em `mesclar_resultado` e na busca completa.
- `busca_direta` e `busca_sites`: tentam o nome corrigido quando o escrito não casa nada.

## Quantidade e listas prontas

- **Quantidade**: `lista[].qtd` (2 a 99; sem o campo, 1). `qtdDe(it)` na página; `vezesDe(it, es)` dá 1 quando a escolha é uma embalagem ou um similar. Multiplica o preço do cartão, a economia, o cupom (`oportunidades`), o roteiro (`itensDoRoteiro` põe `n` em cada item; `avaliaPlano`, `economiaPlano`) e a duração no melhor tamanho (`dura(Q) = Q / (q0 × N) × ritmo`). No servidor, `qtd_item`; vai como `quantidade` no `dados_lista` (Exportar, Conversa, CorrerIA) e volta no Importar (coluna Quantidade).
- **Listas prontas** (`opcoes.listas`, desligado de começo): `listas: [{id, nome, icone?, comprados}]` (até 20), `lista[].listas: [id]` e `roteiro.listas: [id]` (1.23.0: uma só, no `.seg` `#rotListas`; 1.25.1: sem Todas, `listaRoteiro()`: a guardada, senão a lista aberta, senão a primeira), no config.json. A lista aberta é do aparelho (`ui.listaAtual`). `naListaAtual(it)` filtra a Minha lista e o cupom (`oportunidades`, e `calculaRoteiro(true)` para o roteiro do cupom); o Roteiro usa `roteiro.listas`. `entraNaLista` põe o item novo na lista aberta. Apagar uma lista tira o id dos itens e do roteiro.
- **Nenhuma** (1.17.0): com as listas ligadas não há "Todas". `ui.listaAtual = ''` é Nenhuma, os itens sem `listas`; `naLista(it, id)` vale para os dois (`''` ou `NENHUMA` = sem lista). No roteiro, `roteiro.listas` aceita `NENHUMA` (`'_nenhuma'`, que nunca é o id de uma lista: os ids têm o sufixo `-xxxx`); vazio = todas (as listas e Nenhuma), e o toque nunca deixa vazio. O Limpar lista, em Nenhuma, tira só os itens dela.
- **Sempre numa lista** (1.27.0): `temNenhuma()` (algum item sem `listas`); `listaAtual()` é a guardada, ou Nenhuma ('') enquanto `temNenhuma()`, ou a primeira lista; a barra e o `idsRoteiro()` só mostram Nenhuma com item; `podePor()` (listas desligadas, ou uma lista no `listaDoAdd()`; 1.108.0: sem lista nenhuma, o `abreAdd` não abre o Novo item e o aviso diz o `porBloqueado()`: Crie uma lista / Abra uma lista); `entraNaLista` devolve `null` sem lista aberta e a Conversa e o Adicionar à lista da IA avisam. O Mover não tem mais Nenhuma como destino; o tirar desta lista, sem outra lista, manda o item para o histórico. Os itens não têm mais os botões das listas (`linhaListas` saiu). No servidor, o `economia_por_na_lista` do CorrerIA pede `lista` (o nome; com uma lista só, ela) e, sem lista nenhuma, diz para criar uma no app; o item que já existe entra na lista pedida (diário `{tipo: "lista", produto, lista}`); o `economia_lista` diz em qual lista está cada item.
- **Lista fixa** (1.26.0): `listas[].comprados` são os `norm(produto)` marcados nesta rodada (até 300). O Comprei hoje, com uma lista aberta, grava a data em `compras` e marca o item; `comprado(it, id)` e `paraComprar(it)` (a lista aberta sem os comprados) alimentam o cupom (`oportunidades`; 1.153.0: sem economia para somar, o `cupomSemValor` diz o motivo) e o `itensDoRoteiro`. `pintaComprados` mostra **Comprados (n)** (`#wishComprados`, `<details class="inativas">`, aberto em `COMPRADOS_ABERTO` só até sair) com Desmarcar (`data-descomprar`); **Começar de novo** (`data-lrecomecar`) zera os `comprados`. Numa lista não há Limpar lista.
- **Ícone** (1.26.0): `listas[].icone`, um dos 12 de `ICONES_LISTA` (o resto é descartado ao ler); `rotuloLista(id)` põe o ícone na frente do nome nos botões (a barra, o item, o Roteiro e o Mover para); as mensagens ficam só com o nome. No formulário (Criar ou Editar, `LISTA_ED.icone`), um toque escolhe e um segundo tira.
- **Mover itens** (1.17.0): `LISTA_ED = {mover: de, alvo, sel}` e `pintaMover`; os destinos são as outras listas e, de uma lista, Nenhuma (`alvosMover`). Mover tira o id `de` do item e põe o `alvo` (Nenhuma: só tira).

## Preço online sem Online

`categoria_do_preco` devolve `None` para um preço online (categoria `online`, `frete` ou marketplace) quando a categoria Online não está na busca; antes ia para a primeira categoria física. (A Compra rápida, de 1.16.0 a 1.25, saiu na 1.26.0: as listas prontas fazem esse papel.)

## Sugestões ao digitar

`sugestoes_nomes(q, limite=8)` (rota `GET /api/sugestoes?q=`) tira do vocabulário os nomes genéricos que começam pelo texto:

- **Índice:** os nomes pela primeira palavra (`_por_primeira`), refeito quando o vocabulário muda (`prim_de` é o `stats`).
- **Completa e estende:** a última palavra digitada pode estar pela metade ("sab" → sabonete, sabao); o nome ganha uma palavra, passando pelas de ligação (`LIGA_SUG`: "sabao em" → "sabao em po").
- **Corta:** na marca (`vocab()["marcas"]`; desde a 1.12.0 também as de 2 e 3 palavras, "tio zeca"), na embalagem (`EMBALAGEM_SUG`) e em palavra de uma letra; completar a palavra digitada com uma marca, não.
- **Ordem:** pelo número de nomes vistos, no mínimo 2 (um nome visto uma vez pode ser estranho); o empate, em ordem alfabética.
- **Escrita:** com o acento das lojas (`formas`, ou `CURTAS_SUG` para as palavras de menos de 4 letras: pó, chá, pão) e a primeira letra maiúscula.

Na página, `SUG_FONTES.itens` junta o histórico (`ordemHist`, sem o que já está na lista; com o Histórico aberto, só as das lojas) e as do servidor, guardadas por texto (`SUG_NOMES`, até 60): enquanto a resposta não vem, valem as do começo do texto. O pedido espera 180 ms sem digitar e só sai do que a pessoa digitou (`isTrusted`). A lista entra depois da linha do campo (`.row-form`) e rola até aparecer inteira acima da barra de baixo.

## Código de barras

- **Leitura na página:** `lerCodigoFoto` usa o `BarcodeDetector` do navegador quando existe, com os formatos do `gs1.js` (1.153.0; igual no InventarIA): o EAN, o UPC-A, o GS1-128, o QR Code e o DataMatrix. `gs1.melhor` tira o EAN de tudo o que o leitor achou na imagem, e o QR Code de propaganda fica de fora; o campo dos números aceita também o texto ou o endereço do código (`gs1.ler`). Sem ele, `decodificaEAN`:
  - **Linhas:** a foto em 1100, 640 e 2200 px no lado maior, com 16 linhas deitadas e 16 em pé (média de 3 pixels), nos dois sentidos.
  - **Barras:** limiar local (meio entre o mínimo e o máximo numa janela de 1/14 da linha), depois as larguras das corridas.
  - **Leitura:** em `eanCorridas`, guarda de 3 com zona clara antes, 6 dígitos L/G (a paridade dá o 1º dígito), guarda central de 5, 6 dígitos R, guarda final. O EAN-8 tem 4 dígitos de cada lado.
  - **Aceite:** o dígito é o padrão de menor distância nas larguras normalizadas para 7 módulos (até 1,6). O código vale com dígito verificador certo e com 2 linhas concordando, ou se for a única leitura.
- **Produto:** `GET /api/produto-por-codigo?ean=` (`produto_por_ean`) valida o dígito, transforma UPC-A em EAN-13 e recusa código de circulação restrita (13 dígitos começando com 2). Procura primeiro em `busca_vtex(loja, ean)` nas lojas diretas (fixas primeiro), aceitando só o produto com `ean` igual. Depois tenta o Open Food Facts (`OFERTAS_OFF`, `/api/v2/product/{ean}.json`, User-Agent do projeto). `na_lista` diz se o código já é de um item (`ean` na config ou `casados.json`).
- **Item:** o item da lista ganha `ean`, também no histórico. `eans_da_lista` guarda esse código em `casados.json` no começo da busca direta. Se a busca pelo nome não traz um produto com esse código, `busca_vtex(loja, ean, 5)` traz.

## Previsor de categorias do Mercado Livre

`GET /sites/MLB/domain_discovery/search?limit=3&q=` com `Authorization: Bearer`. O token vem do OAuth do app da pessoa:

- **Autorização:** `ML_AUTH` (`auth.mercadolivre.com.br/authorization?response_type=code&client_id&redirect_uri`).
- **Código:** a pessoa cola o endereço de volta. `ml_conectar` tira o `code=` e troca em `POST /oauth/token` (`authorization_code`).
- **Renovação:** `ml_token` renova com `refresh_token`, que o Mercado Livre troca a cada uso. Com `invalid_grant` ou `invalid_client`, apaga o acesso e pede para autorizar de novo.
- **Cache:** `ml_prever(titulo)` guarda `[{d, c, n}]` (domínio, categoria, nome) em `categorias_ml.json` por 90 dias, até 8.000 nomes. Grava junto com o vocabulário (`grava_ml` em `grava_vocab`).
- **Limites:** no máximo `ML_POR_HORA` (400) consultas novas por hora. Com 429, pausa de 10 minutos.

`confere_ml(item, nomes)`: o alvo são o domínio e a categoria das 3 previsões de cada lado do item. Cada produto vale True se a 1ª previsão dele está no alvo, False se não está, None sem resposta. `filtra_ml` (no começo de `montar_item`, então vale para todas as fontes sem IA) só tira os False quando há pelo menos um True, e nunca tira o EAN conhecido do item.

Rotas:

- `GET /api/integracoes` › `ml`: `app_id`, `tem_senha`, `url_retorno`, `conectado`, `autorizar`, `erro`.
- `PUT {"ml": {app_id, secret, url_retorno}}` (`null` apaga). Mudar a URL ou a chave pede nova autorização.
- `POST /api/integracoes/ml/conectar {"codigo"}`.
- `POST /api/integracoes/testar {"servico": "ml"}`: classifica uma carne moída e um hambúrguer.

## Clube em cada loja

A seção "Clubes e cupons do app" virou só "Cupons do app"; o clube fica na linha de cada loja física (`clubeHtml`). `clubeDe` decide o rótulo: o nome do clube conferido (`CLUBES`, por expressão no nome da rede) — preço de membro: Amigo Giassi, Club Nissei, Bem Panvel, Clube DC, Clube PP, Mais Saúde (Raia/Drogasil), Clube Mais (Fort); ofertas ativadas no app: Clube Bistek, Super Clube (Imperatriz), Clube K (Komprão/Koch), Meu Atacadão, Sempre Bem (Pague Menos), Amigo Cobasi, Clubz (Petz), `null` para clube só de pontos ou cartão (`SEM_CLUBE`, como o Clube Angeloni: sem botão, a não ser que já esteja marcado), "Tem clube" quando a busca com IA marcou a loja (`contas` da categoria ou "Clube" nas fontes) e "Adicionar clube" nas outras. O toque liga e desliga a rede em `config.clubes` (o mesmo campo de antes). Com a IA desligada e algum clube marcado, `#clubeSemIA` avisa que o preço de clube só chega pela IA. `instrucoes_para` diz à IA de quais lojas daquela categoria o morador é sócio, para ela trazer o `preco_clube`.

## Rede sem loja

`aplica_mapa` tira lojas que só vieram do mapa e são de outra categoria (pet shop nas farmácias) e lojas duplicadas, mas a rede fica em `redes`, às vezes com ofertas. Na página, `acompanha` de uma rede sem loja numa categoria física segue a loja de mesmo nome da categoria (`GEMEA`, por `chaveLoja`), ou fica de fora; assim a rede não aparece nos filtros nem nas ofertas da tela Ofertas. `dados_lista` faz o mesmo no servidor. O botão **Encontrar lojas** também está em Mais › Lojas (`encontrarLojas`, com a mensagem em `#lojasAcharMsg`).

## Teste das lojas online

`POST /api/lojas-mapa/testar-loja` aceita `categoria: "online"`. `rede` é o id da rede da última busca ou `mkt:{id}` para um marketplace escolhido que ainda não tem loja (`MARKETPLACES`). `sonda_loja` acha o marketplace pelo nome (`mkt_id`, também "Magazine Luiza" → `magalu`) e chama `testa_marketplace`: Shopee pela Open API de afiliados (`shopee_produtos("café 500 g")`, `como: "api"`), depois `testa_site` no domínio de `MKT_SITES` e `busca_do_site` com "café". Busca que funcionou vai para `lojas_site.json` com `marketplace: true` e entra em `busca_sites`; `busca_catalogos` pula marketplace (`marketplace` ou `e_marketplace`), porque o sitemap deles tem milhões de páginas. O resultado fica em `fontes_preco.json["online"]` pelo nome e também em `mkt:{id}`; `marca_fontes` copia os `mkt:` para `fontes_mkt` da categoria Online, que a página usa nas linhas de marketplace sem loja. Rede regional (mercado que entrega) usa `testa_preco_loja` com a categoria Online.

Na página, as linhas de marketplace têm a mesma forma das redes (caixa `data-mkt`, "Entrega no seu CEP", Site, App, `fonteHtml`/`fonteOnline` + `botaoTestar`); desmarcar mexe em `online.marketplaces` e a linha vai para Inativas. O campo **Procurar loja na lista** (`TERMO_LOJA`, pelo `norm` do nome, não fica guardado) filtra redes, marketplaces e lojas adicionadas, abre as Inativas e esconde as categorias sem resultado. O filtro **Só sem fonte de preço** (`ui.soSemFonte`, guardado no navegador) usa `semFonte`: teste `nenhum`, ou `ia` com a IA desligada, ou "Sem preços" (`semPrecos`); online sem teste conta como sem fonte quando a IA está desligada (menos a Shopee com a API). As lojas adicionadas à mão, ainda sem teste, somem com o filtro ligado.

## Meta tags de produto (Magazord)

`preco_da_pagina`, depois do JSON-LD, lê as meta tags com `meta_tag` (`property`, `name` ou `itemprop`, com `content` antes ou depois): `product:price:amount`, `product:sale_price:amount`, `og:price:amount` e `og:price`, e fica com o menor. `product:availability`/`og:availability` com "out of stock", "oos", "esgotado" ou "indisponível" marca sem estoque. Nome: `og:title`, senão `<h1>`; sem os dois, `preco_produto` usa o texto do endereço. No teste, quando o item de exemplo não está no sitemap, `parece_produto` ordena até 5.000 endereços (+3 para `/p`, +2 para tamanho como "50ml", +1 para quatro palavras ou mais, −5 para categoria, marca, institucional, busca) e testa os 4 primeiros. A Fique Bem (Magazord) monta vitrine, categorias e busca por JavaScript e proíbe `/busca` no robots.txt; a página de produto traz `og:price` e `product:price:amount` com o preço do PIX.

## Catálogos Ofertas

Terceiro item de `AGREGADORES` (`catalogosofertas`). Página da loja: `/lojas/{slug}/ofertas-catalogos`; os folhetos são os links `/vista/ofertas/{nome}-{id}` cujo nome contém o slug da loja (os "encartes parecidos" de outras redes ficam de fora), com a validade "30 out. até 10 nov." (`periodo_mes`). Na página do encarte, a validade também vem da descrição ("30-10-2026 … 10-11-2026", `PERIODO_TRACO`) e as páginas são as imagens `/assets/uploads/flyers/{id}/{tamanho}/{nome}-{página}-{n}-{hash}.webp` (`CO_IMG`), que a página só traz em `260x270WebP`. `paginas_grandes` troca a pasta de tamanho pelos candidatos de `CO_TAMANHOS`, baixa a primeira página de cada um e mede a largura pelo cabeçalho (`tamanho_imagem`: WebP VP8/VP8L/VP8X, PNG, JPEG); vale o maior com pelo menos 700 px. O resultado fica em `catalogos_tamanho.json` por 30 dias (sem nenhum: tenta de novo em 7 dias, e o folheto fica com `pequeno: true`, sem ir para a IA). `agreg_permite` lê o `robots.txt` do site e do servidor de imagens uma vez por dia (regras de `User-agent: *`) e não abre o que for proibido.

`achar_folhetos` pede as páginas com `pagina_resp` (cabeçalho `Accept` de navegador e um `CookieJar` em memória, para os cookies que o site manda nos redirecionamentos) e tenta os slugs do mais comprido para o mais curto (`droga-raia` antes de `droga`). Página com menos de 3 KB que só redireciona (`redireciona_para`: meta refresh ou `location` em JS, no mesmo site) é seguida uma vez; redirecionamento para um caminho sem o nome da loja (a página inicial, por exemplo) conta como "não tem a loja". `pede_robo` reconhece verificação de robô pelos cabeçalhos (`x-amzn-waf-action`, `cf-mitigated: challenge`), por marcas fortes em qualquer página (título "Just a moment", `cf_chl_opt`, DataDome, PerimeterX) e por marcas fracas só em páginas com menos de 20 KB (`challenge-platform`, `awswaf`, Imperva, captcha, cookie posto em JS), porque páginas normais atrás do Cloudflare também carregam o script de `challenge-platform`. O motivo no diagnóstico vem só da página com o nome inteiro; página com menos de 2 KB vira "veio vazia (código, bytes, servidor)" e o começo dela vai para o log. Na página do encarte, a mesma página em JPEG e WebP fica com a WebP.

## Portafolhetos e sinais de conteúdo

`portafolhetos` usa `tipo: "kimbino"`: mesma estrutura de páginas (`/{loja}/` e `/{loja}/{nome}-{data}-{id}/`) e imagens no thumbor do `leafletscdn.com` (`KIMBI_IMG` aceita `kimbicdn` e `leafletscdn`). Ordem: Kimbino, Seus Folhetos, Portafolhetos, Catálogos Ofertas. `agreg_permite` vale para todos: página da loja, página do folheto e primeira imagem (servidor de imagens). Uma linha `Content-Signal: … ai-input=no` no robots.txt bloqueia o site inteiro (o folheto iria para a IA); `ai-train=no` não muda nada.

## Instagram (Business Discovery)

`segredos.instagram = {token, ig_id, usuario}`. `testar_instagram` acha a conta profissional pela chave (`GET me/accounts?fields=instagram_business_account{id,username}`), guarda `ig_id` e testa `GET {ig_id}?fields=business_discovery.username(instagram){username,media_count}`; a validade vem de `debug_token` (`expires_at` 0 = não vence). Base `GRAPH` (`OFERTAS_GRAPH`, padrão `https://graph.facebook.com/v26.0`). Erros: 190 chave vencida; 4/17/32/613 limite; 110 ou subcódigo 2207013 conta não comercial; 10/200 permissões.

Lojas com Instagram (`lojas_instagram`): `lojas.adicionar` com site do Instagram ou `@usuario` (a página converte para URL) e lojas das categorias com `social` do Instagram (`insta_handle`), dentro da distância ou mantidas. `insta_posts` pede `business_discovery.username(x){media.limit(12){id,caption,media_type,media_url,permalink,timestamp,children{media_type,media_url}}}` e guarda 12 horas em `instagram.json › contas`. `posts_encarte`: imagem ou carrossel dos últimos `INSTA_DIAS` (8) com legenda de oferta (`LEGENDA_OFERTA`), até 3, até 6 imagens cada. `busca_instagram` (no fim de `busca_scripts`, pula lojas que já têm preço pelo site) usa o que já foi lido e, com IA e `ler`, lê até `MAX_INSTA_NOVOS` (3) posts novos por busca com `instrucoes_encarte` + a legenda; guarda em `instagram.json › lidos[id]` com `ate` (validade do encarte, ou 7 dias depois do post), `r` nulo quando não tinha ofertas ou já venceu. O resultado passa por `resultado_folheto` e a loja ganha `fontes: ["Instagram"]`, `instagram` (link do post) e `instagram_ate`.

Encarte vencido: `ler_encarte` recusa quando a validade lida já passou; `le_pagina_ofertas` descarta as ofertas quando o texto da página diz "válidas … dd/mm/aa" e todas as datas já passaram. `marca_fontes` troca `folheto_novo`/`instagram_novo` por `folheto`/`instagram` quando a busca já leu.

## Testar agora (uma loja)

`POST /api/lojas-mapa/testar-loja {"categoria", "rede"}` começa `sonda_loja` numa thread (409 se já houver teste rodando) e a página acompanha por `GET /api/lojas-mapa/teste` (o mesmo `SONDA` do Encontrar lojas, com `total: 1`). `testa_preco_loja(..., forcar=True)` testa o site de novo (menos as lojas fixas), lê a página de ofertas e o Instagram sem o cache de 12 horas e apaga a memória de "não tem" dos sites de encartes para essa loja; a lista de produtos do site (sitemap) continua com o cache de um dia. O resultado vai para `fontes_preco.json` e para o `ofertas.json` (`marca_fontes`).

## Lojas repetidas

`chave_loja` ignora o que vem depois de " - ", " – " ou " | " (filial, bairro ou cidade), a não ser que antes do traço só haja palavras genéricas. `mesmo_lugar`: até 150 m e `difflib.SequenceMatcher` ≥ 0,8 entre as chaves (erro de digitação). Vale na junção do mapa (OpenStreetMap + Google) e no `aplica_mapa`, que também renomeia a rede para o nome do Google quando o casamento foi por lugar e tira as lojas só do mapa repetidas (fica a de mais fontes). Na página, o Online esconde o mercado regional cuja chave existe numa categoria física.

## Busca do site

`busca_do_site(origem, info, termo)`: tenta os modelos de `BUSCAS_SITE` (`/pesquisa?terms={}`, `/busca?q={}`, `/search?q={}`…), só os permitidos por `robots_permite`, e lê o resultado com `ofertas_da_pagina`, ficando com os produtos que `combina` com o termo. O modelo que funcionou fica em `lojas_site.json › {origem}.busca`; sem nenhum, `sem_busca` (tenta de novo em 7 dias, ou no Testar agora). No teste de preço vem antes da lista de produtos (sitemap), que é pesada: `como: "busca_site"`. Na busca, `busca_sites` (até `MAX_SITES_BUSCA` lojas e `ITENS_BUSCA_SITE` itens, 0,4 s entre pedidos) monta os preços com `montar_item`; loja fora do raio vai para Online com frete no carrinho.

Agropecuárias: `OSM_TIPOS.petshops` inclui `shop=agrarian`; `GOOGLE_BUSCA.petshops` inclui "agropecuária" e aceita o lugar sem o tipo `pet_store` quando o nome tem "agro" ou "ração" (`AGRO`).

## Site das lojas pela IA

`sites_por_ia(cfg, lojas)`: as lojas acompanhadas sem site por nenhum caminho (`sem_site`: informado em `lojas.adicionar`, `site` do mapa ou `site_da_rede`) vão numa pergunta só para a IA de busca (`instrucoes_sites`, até 15), que devolve `{"lojas": [{"n", "site"}]}`. Só entra site de verdade (`site_loja`: sem rede social, WhatsApp, iFood…). Fica em `sites_ia.json` por 30 dias, por nome normalizado, também o `null`. O `sonda_lojas` (Encontrar lojas) e o `sonda_loja` (Testar agora) passam o site como `_site_ia` para `testa_preco_loja`, que guarda `site_url` no resultado; `marca_fontes` põe esse site na loja.

`preco_da_pagina` sem schema.org nem `product:price:amount`: pega o título (og:title, h1 ou title) e o produto de `ofertas_json_embutido` + `ofertas_texto` com `SequenceMatcher` ≥ 0,6 contra ele; página com "esgotado", "indisponível" ou "avise-me" não conta. No teste de preço, sem o item de exemplo nas páginas do sitemap, testa 3 outros produtos.

## Brave Search

`segredos.brave.key`. `brave_busca` chama `GET {OFERTAS_BRAVE}?q=&country=BR&search_lang=pt-br&count=10` com `X-Subscription-Token` (401/403/422 = chave recusada, 429 = limite). `site_pelo_brave(nome, cidade)` busca "nome cidade" e fica com o primeiro resultado que não está em `NAO_SITE` (redes sociais, guias, CNPJ, marketplaces, apps de entrega, sites de encartes, gov.br…), passa em `site_loja` e tem no endereço ou no título uma palavra do nome (`chave_loja`, 4 letras ou mais, sem palavras genéricas nem a cidade; nome só genérico não busca). `sites_por_ia` usa o Brave primeiro (até 15 lojas, 1,1 s entre buscas, `via: "brave"`) e a IA para as que ficaram sem site e ainda não passaram por ela (`via: "ia"`). `forcar` (Testar agora) ignora os 30 dias.

## Textos que dependem de uma opção ou integração

A tela só diz que algo vai acontecer quando a opção ou a integração que faz isso está ligada:

- **Ordem da busca** (fim de Mais › Lojas): além de `so-ia`/`so-semia` (Usar IA), as etapas têm `so-diretas` (site da loja,
  busca do site, páginas de produto, página de ofertas: `opcoes.lojas_diretas`), `so-folhetos` (folheto da semana,
  Instagram e folhetos já lidos: `opcoes.folhetos`, que `busca_folhetos` e `busca_instagram` conferem) e `so-itens`
  (`opcoes.itens_sem_preco`). `pintaEtapas` põe `sem-diretas`, `sem-folhetos` e `sem-itens` no `<html>`.
- **Similares e código de barras**: só a busca direta traz similares (`similares_vtex`) e usa o código do item
  (`eans_da_lista`). Com `lojas_diretas` desligada, o cartão não tem o Buscar similares, `blocoSimilares` diz que ela está desligada e o
  item posto pelo código não promete ser achado nas lojas.
- **Integrações**: `carregaShopee` guarda a resposta de `/api/integracoes` em `INTEG`, e `pintaIntegSt` (também ao mudar
  Usar IA) escreve o estado do Instagram e da Shopee. Instagram: "os encartes … entram na busca" só com IA e
  `opcoes.folhetos`. Shopee ligada: "os preços vêm direto da Shopee" só com a aba Online (`busca_shopee` só roda com
  `online` nas categorias); desligada: "entra pela busca com IA" só com IA, a aba Online e `shopee` em
  `online.marketplaces` (`mkts_online`).
- **Lista do Home Assistant**: `#syncDesc` só com `sync.ativo` (sem lista, `sincronizar_lista` não faz nada).
- **Compras online** (`#onlineSec`): só com `online` em `estado.categorias`.
- **Loja adicionada à mão**: com `usar_ia: false`, nem o encarte do site (`ler_encarte`) nem o nome (no pedido da IA)
  entram na busca; a linha diz só "Adicionada por você" e o Adicionar, "adicionada".
- **Como foi testado**: `passo_ia(cfg, barrado, de)` é o último passo quando só sobra a IA. `barrado` = o site barra programas (`bloqueio` ou `robots.txt` que proíbe): com IA, "✓ O preço desta loja vem da busca na web da IA, que pesquisa em seu nome"; sem barrar, "Preço só pela busca na web com IA."; sem IA, diz onde ligar. No bloqueio, o passo do site não promete "Tento de novo amanhã" (o teste repete no dia seguinte do mesmo jeito). Na página, o selo é **Preço pela busca da IA**, e sem IA aparece "Ligue a IA para ter o preço".
- `quem_le(cfg, o_que)` fecha o passo do folheto ou do post novo: sem IA, "precisa da IA"; com IA e
  Folhetos desligados, "Folhetos desligados em Mais › Configurações › Opções"; só com os dois, "a IA lê na próxima busca".
- **Avisar no celular**: fora da tela enquanto o aviso no celular não existe; `cotidiano.avisar` continua na config.

## Reposição (1.46.0)

O que se compra de tempos em tempos. Tudo na página (a configuração inteira vai para `PUT /api/config`, como a lista):

- **Dados** (`normaliza`): `reposicao: [{id, nome, cada (1 a 365), unidade: dia|semana|mes, desde: AAAA-MM-DD, origem?: cronologia|inventario}]`
  (até 200) e `repor: {cronologia, inventario}` (as chaves de Opções, `true` só quando ligadas).
- **A conta**: `repProxima(r)` soma o `cada` ao `desde` (meses pelo calendário: o mesmo dia ou o último do mês); `repNoAgora(r)`
  (1.134.0; até a 1.133.0, `repNaHora`, só o do dia) vale do vencido até 7 dias antes, nunca antes de um dia da contagem
  (`diasAte(prox) <= min(7, ciclo - 1)`), pelo dia de São Paulo (`hojeSP`); o `repor_no_agora` do servidor faz a mesma conta
  para o `agora` e o `por_acabando`. O `sensor.economia_hora_de_repor` continua só com o vencido (os 7 dias vão em
  `proximos_7_dias`). `repQuando` escreve "amanhã", "em N dias" (até 60) ou "em DD/MM".
- **Minha lista**: o cartão `#repAgora` (Para repor; até a 1.133.0, Hora de repor), antes dos Itens da lista, com o
  `repNoAgoraLista()`, o mais atrasado primeiro, e o quando em cada linha (`repAgoraTxt`: «Venceu em DD/MM», «Hora de repor»,
  «Repor amanhã», «Repor em DD/MM»; a foto do InventarIA pelo `repFotoDe`). **Pôr na lista** (`data-rep-por`, `porOuTira`) põe na lista aberta (`poeNaSel`: `entraNaLista`, ou o id da lista
  aberta somado ao `listas` do item, ou o item tirado dos `comprados` dela; com as listas ligadas e nenhuma aberta, avisa como
  o Adicionar) e grava `desde` = hoje; com o item já na lista aberta (`naListaSel`, 1.133.0), o botão é **Tirar da lista**
  (`aria-pressed`, `tiraDaSel`: só desta lista se ele está em outras; senão, para o histórico), sem mexer no `desde`. Os dois
  avisam com o **Desfazer** (`SELL_DESFAZ` com a lista, o histórico, as listas e a reposição). **Pôr todos na lista**
  (`#repAgoraTodos`, `porTodos`, com 2 ou mais faltando). **Já tenho** (`data-rep-tenho`) não mexe na lista e grava `desde`
  = hoje. A página repinta ao voltar a ficar à vista e de 10 em 10 minutos (o dia vira com ela aberta).
- **Acabando no InventarIA** (1.133.0, `#invAgora`, `pintaInvAgora`): com `repor.inventario`, os consumíveis de
  `repFontes().inventario.itens` com `dura_ate` até hoje + 7 dias (`invAcabando`; sem os que estão no Hora de repor, pelo
  `norm` do nome), o mais perto primeiro, com «Acabou em DD/MM», «Acaba hoje», «Acaba amanhã» ou «Acaba em DD/MM»
  (`invAcabaTxt`). Cada linha tem o mesmo `botaoPorSel` (`data-inv-por`, `porOuTira`; 1.134.0: de contorno, `ghost big`, nos
  dois estados), e o `#invAgoraTodos` põe os que faltam (os dois Pôr todos na largura do cartão também no computador).
  1.134.0: a foto (`.rep-foto`, o `id` em `foto`, e a que falha sai pelo `REP_FOTO_FALHOU`) e, com o `painel` do
  `api/reposicao/fontes` (o `painel_inventario` do servidor: `/app/<slug>` pelo nome do contêiner no `url` do integracao.json
  do InventarIA) e o `id` do consumível, a parte da linha fora do botão é um `a.rep-ln` para `<painel>/i/<id>` (`target=_top`);
  o clique comum abre pelo `irNoHA` (o `pushState` e o `location-changed` na página do Home Assistant, como o CorrerIA nas
  Rondas), e o Ctrl + clique ou o botão do meio, numa aba nova. O InventarIA 1.186.0 abre a ficha em `/i/<id>` (o `haOpen`).
  Sem o painel (fora do Home Assistant, no exemplo), a linha é um `div.rep-ln`, sem o toque.
  A compra de um consumível (`repComprou`, `repAvisaInventario`) troca o `dura_ate` do `REP_F` pelo que o InventarIA responde.
- **Mais › Reposição** (`#mp-reposicao`, `pintaReposicao`): o campo (`data-sug="repor"`: a lista, o histórico e os itens dos
  outros apps), **Escolher de outro app** (`#repFonte`, uma caixa do `selectsheet.js` com um grupo por app; some sem nada para
  escolher), o **A cada** e a lista `#repLista` (tocar edita, `REP_EDIT`, sem mexer no `desde`; o X apaga). O nome mudado à mão
  perde a `origem`.
- **Os outros apps** (`reposicao_fontes` no servidor, `GET /api/reposicao/fontes`): `SHARE_CASA` é a pasta de cima do
  `OFERTAS_SHARE` (`/share`). **CronologIA**: `remedios` do `share/cronologia/integracao.json` (`[{nome, dose, vezes}]`, 1.106.0;
  sem a chave, "Atualize o CronologIA"). **InventarIA**: `GET <url ou ip_url>/api/integracao/consumiveis` com
  `Authorization: Bearer <chave>` do `share/inventario/integracao.json` (1.81.0; 404: "Atualize o InventarIA"; `ligado: false`:
  "Ligue Usar consumíveis no InventarIA"), sem proxy e com 6 s de espera. Com a chave de Opções desligada, nada é lido nem
  chamado. Na configuração, só o nome escolhido e a `origem`.
- **Com o InventarIA fechado** (1.153.6): `consumiveis_inventario` devolve a última resposta (`INV_LIDO`, com o `aviso`), e o
  `_inventario_compra` guarda a compra ou o Desfazer na `INV_FILA`, com o dia (`em`); o `laco_sincronizacao` pergunta a cada
  minuto enquanto há fila, e ela vai antes de uma leitura nova. A página lê as fontes de novo ao voltar para o app
  (`repVoltou`, no máximo uma vez por minuto) e a cada 10 minutos.
- **A compra anotada no InventarIA** (1.153.6): `repor_desde` (na página, `repDesde`) conta do `dura_ate` menos a duração, se é
  depois do `desde` do item e não passa de hoje. O consumível de um nome é o `consumivel_de` (`consDe`): o igual, o `tambem`
  (o nome de antes e os dos juntados, do InventarIA 1.226.1) e, por fim, o parecido.
- **Opções › Reposição** (`pintaRepOpcoes`): as duas chaves, cada uma com a linha do estado (quantos itens, o que falta no
  outro app ou "não está neste Home Assistant"). No exemplo (fora do add-on), uma casa inventada (`REP_EX`).
- **CorrerIA** (1.46.1): as ferramentas `reposicao` (ler), `repor` (pôr ou mudar o intervalo: `item`, `a_cada`, `unidade` dias|semanas|meses) e `reposto` (a contagem recomeça hoje), com a mesma conta da página (`repor_proxima`). 1.108.0: `repor_dias` (`item`, `dias` de -365 a 365, sem o zero), o − e o + da linha: o intervalo de agora em dias (até a próxima vez) mais os dados, de 1 a 365, em `unidade: dia`, o `desde` igual. As de gravar entram no diário com `tipo: "repor"` e o item inteiro, e o `aplicar_diario` troca o item (pelo id ou pelo nome) na configuração que a página grava com a revisão velha. O **Começar do zero** apaga a `reposicao` e deixa o `repor` (`FICA_NO_ZERO`).
- **Conversa** (1.46.2): o `contexto_chat` leva a Reposição (até `MAX_REPOR_CHAT` itens, o que está na hora primeiro), e as instruções levam a `FAMILIA_IA` (os outros apps da casa: a IA só vê os dados daqui e diz em qual app está o resto; a mesma frase em todos os apps).
- Testes: `tests/test_reposicao.py`, `tests/test_correria.py` (as ferramentas) e `tests/e2e/ec_reposicao.py`.

## Mais: o menu (1.3.0)

Como no GerencIA e no InventarIA, Mais é um menu (`#maisMenu`, `.menu-list` com um `.menu-row` por linha: o ícone no
`.h-ic`, o título e a linha em `.mb`, a seta `.chev`), e cada linha (`data-mais`) abre a sua tela: **Casa** (`#mp-casa`),
**Lojas** (`#mp-lojas`), **Configurações** (as abas `#maisAbas`: `#mp-integracoes`, `#mp-casa` desde a 1.98.0, `#mp-dados`, `#mp-aparencia` e
`#mp-opcoes`) e, por último, **Sobre** (`#sobreBtn`, `#mp-sobre`). Desde a 1.46.0, **Reposição** (`#mp-reposicao`) depois de Lojas, e depois dela Combustíveis, Gráficos e Relatório. Nada de função do app misturada com as configurações.

- **Estado**: `ui.maisTela` (`MAIS_IDS`: `lojas`, `reposicao`, `combustivel`, `config`, `sobre`; `''` é o menu; até a 1.97, `casa`, que agora abre Configurações › Casa) e `ui.maisAba` (`CONFIG_ABAS`;
  `integracoes` de começo), guardados em `ofertas-bairro:ui`. Recarregar volta na mesma tela e aba.
- **`irPara(v, tela)`**: só com `v === 'mais'` e uma tela de `MAIS_IDS` abre a tela; sem ela, Mais abre no menu, e
  qualquer outro caminho (abas de baixo, barra lateral, arrastar, ‹ Mais) sai da tela; o `data-lado="reposicao"` da barra
  lateral (1.134.0, antes do Mais, `data-caminho="/mais/reposicao"`) é o `abrirMais('reposicao')`, marcado com o
  `aria-current` quando aberta (e o Mais, não), e no computador (1000 px ou mais) a linha da Reposição some do Mais. As três telas que estão na barra lateral (`LADO_MAIS`:
  Reposição, Gráficos e Relatório) não têm o ‹ Mais no computador (1.144.0, `na-lateral`). Põe no `<html>` `na-menu` (sem a
  linha da busca e o aviso de exemplo), `na-tela` (mostra o `#maisVolta`, ‹ Mais; no computador, o título desce uma
  linha) e `na-sobre` (também sem a linha e o aviso; sem o rodapé `#maisPe`, porque a versão está em Este app).
  `abaConfig(k)` troca a aba (setas do teclado também) e carrega o Uso da IA, a Shopee e as lojas diretas como antes.
  `abrirMais(tela, aba, alvo)` é o atalho de outras telas: Preencher o perfil e Buscar sem CEP (Casa), Ver lojas (Lojas),
  Importar lista (Configurações › Dados, no quadro Importar) e o "Ajuste no perfil" das ofertas.
- **Histórico**: `marcarTela` dá a cada tela uma entrada (`{tela}`, como no GerencIA; de uma tela para outra,
  `replaceState`). O Voltar do celular (`popstate`) volta para o menu ou, se um atalho abriu a tela (`TELA_DE`: a aba de
  baixo de onde veio), para essa aba. Saindo de outro jeito, a entrada é desfeita com `history.back()`. Arrastar para a
  direita numa tela volta para o menu; para a esquerda, não faz nada.
- **Da 1.2**: Mais era em abas (`maisAba` com `casa` e `lojas`). Sem `ui.menuMais`, quem estava em Mais abre na tela
  nova do mesmo lugar (Casa, Lojas ou Configurações na aba de antes) e `maisAba` vira `integracoes` se não for uma aba de
  Configurações. O endereço antigo `#lojas` abre Mais › Lojas.
- O ícone de Mais (barra de baixo e lateral) são os três pontinhos, como nos outros apps; a linha de Configurações usa
  o ícone dos controles deslizantes, como no GerencIA e no InventarIA.

## Dados, Aparência e Integrações na ordem da família (1.9.0)

- **Dados**: Exportar › Backup na pasta share › Importar › Versões anteriores › Onde ficam os dados › Começar do zero.
  `criar_backup` grava `SHARE/economia-AAAAMMDD-HHMMSS.zip` com `ARQ_BACKUP` (`config.json`, `ofertas.json`,
  `comparacoes.json`; sem `segredos.json` nem `correria.key`) e fica com os `MAX_BACKUPS` = 10 mais recentes
  (`GET /api/backups`, `POST /api/backup`); `restaurar_backup` guarda uma versão antes (`POST /api/backup/restaurar`).
  1.151.0, o **Criar backup sozinho** (`opcoes.backup_auto`; só o desligado fica guardado): o `laco_backup` olha um minuto depois
  de abrir (`OFERTAS_BACKUP_SEG`, para os testes) e de hora em hora, e o `backup_sozinho` cria o mesmo arquivo quando o
  `falta_backup` não acha nenhum dos últimos 7 dias; nada com a casa vazia (`casa_vazia`) nem com os dados que não abriram.
  Com menos de 2 GB livres na pasta share (`sem_espaco`; `OFERTAS_BACKUP_LIVRE`, para os testes), ele espera, e o cartão diz
  (`backups_da_tela` leva o `sem_espaco: true`).
  `zerar` (`POST /api/zerar`) guarda a versão `zerar` e deixa só `FICA_NO_ZERO` (IA, sensores, CorrerIA, opções, a
  sincronização e a cor), apagando também o `ofertas.json` e o `comparacoes.json`; a página volta às ofertas do exemplo, com a lista vazia. O
  Importar aceita a planilha do Exportar: `ler_planilha` (`POST /api/importar/planilha {"xlsx": base64}`) lê a coluna
  Produto e as Datas de compra (texto em linha ou compartilhado) e devolve `{lista}`, que segue pelo mesmo `importa`.
- **Aparência**: o tema (`ui.tema`, no aparelho) começa em `auto`. A cor do app é da casa: `config.json` `cor` e
  `cor_dia` (null até a casa ter uma; `corDaCasa()` adota a do aparelho na primeira vez; a cor vai por `POST /api/cor`, `gravar_cor`, que grava só esses dois campos, sem mexer no resto), e
  o aparelho guarda uma cópia em `ofertas-bairro:ui` só para o script do `<head>`. `CORES` é a paleta da família (12, na
  ordem do CronologIA); `corDaPaleta` troca os nomes de antes (`CORES_VELHAS`: amarelo › ouro, roxo › lilás, magenta ›
  rosa, cinza › grafite); `data-cor` vai sempre no `<html>` (o Verde também).
- **Integrações**: CorrerIA › IA (com o Para falar) › Uso da IA › Mais fontes de preço (1.153.0) e a Lista do Home Assistant ›
  Sensores.
- **Conversa**: no celular, `abreChat` põe uma entrada `{chat: true}` no histórico; o Voltar do celular (`popstate`)
  fecha só a Conversa; fechada de outro jeito, `fechaChat(depois)` desfaz a entrada e roda `depois` (o Abrir de uma
  tela) quando o histórico voltou.

## Nunca mostrar uma palavra (1.11.0)

`perfil.nunca_produtos` (até 100 palavras, como a pessoa escreveu): uma oferta com uma delas no começo de uma palavra do
nome (sem acento, maiúscula ou minúscula) fica escondida, em qualquer loja e tamanho. Na página, `termoNunca(o)` (em
`escondida`, motivo `tipo: 'termo'`, com **Mostrar de novo**), `palavraDe(produto)` (a sugestão: a primeira palavra com
três letras ou mais e sem números), o menu do Não mostrar (**Nunca “palavra”** abre `.termo-form` com o campo `#termoIn`)
e Mais › Casa › Nunca mostrar (`#pNuncaProd`, um toque tira; `#fNuncaProd` acrescenta). No servidor, `nunca_produto(cfg,
produto)`, a mesma regra, tira as ofertas da Conversa e das ferramentas do CorrerIA (`_ofertas_vivas`).

## Comparar só o mesmo produto (1.11.0)

`outro_produto(oferta, nome)`: em `comparar_precos`, o preço cujo `obs` (o nome do produto na loja) é outro produto fica de
fora. É outro quando o "N em 1" não bate (a oferta tem e o produto não, ou é outro número; `palavras_produto` junta o
"4 em 1" numa palavra) ou quando o nome tem 2 palavras ou mais que a oferta não tem e falta nele alguma palavra da
oferta (o "Creme de Barbear Nivea Men Sensitive" para o "Creme Nivea Men 4 em 1"). Palavras a mais sozinhas ("de Oliva",
"Rosto Barba Mãos") não bastam.

## Câmera do código de barras (1.11.0)

**Tirar foto** (`#codFoto`) abre `#codCamUI`, a câmera em tela cheia (`getUserMedia`, a de trás), com uma entrada no
histórico (`{cam: true}`, para o Voltar do celular); o X e o Esc fecham (`fechaCam`). Com o `BarcodeDetector` do navegador,
lê o vídeo a cada 300 ms e, achando um EAN válido, fecha e procura; o botão do meio tira a foto e vai pelo leitor próprio
(`leFotoCodigo`, o mesmo da foto escolhida). Sem `isSecureContext` ou sem câmera, explica (https ou o app do celular) e
abre a escolha da foto (`#codArq`, sem `capture`: no app do Home Assistant, o seletor com `capture` abria a galeria).
`tests/e2e/ec_camera.py` confere com a câmera de teste do Chromium.

## Uma altura só (1.11.0)

Botões (`.btn`, `.ghost.big`), campos (`input.field`, `select.field`), botões de escolha (`.seg`, as abas de
Configurações em `.mais-abas`, o Tema em `.seg.temas`, com o ícone ao lado) e as escolhas em botões (`.pick`) têm a altura
da família, 50 px (`--altura`, no fim do `<style>` do `painel.html`), a mesma dos outros apps. Ficam de fora os botões só
com ícone (com 40 px de área de toque, 1.144.0), os preços das lojas, os interruptores e as cores.
`tests/e2e/ec_alturas.py` confere na Minha lista, em Casa, Lojas e nas abas de Configurações, em 390, 320 e 1280 px.

## Cor do dia (1.4.0)

Como no InventarIA, no GerencIA, no ResolvIA e no CronologIA: em Mais › Configurações › Aparência, a chave `#corDia`
(`ui.corDia`, guardada no aparelho em `ofertas-bairro:ui`; ligada até ser `false`) troca a cor do app a cada dia.
`corDoDia()` pega uma de `CORES_DIA` (as `CORES` sem o Grafite, na ordem; 1.9.0: as 11 da família) pelo número do dia na data local
(`numeroDoDia`: `Date.UTC` do ano, mês e dia ÷ 86400000), a mesma o dia todo; amanhã, a seguinte. `corAtual()` é a do
dia ou, desligada, `ui.cor` (verde de começo), e é a etiqueta marcada em `#cores`. Escolher uma cor grava `ui.cor` e
`ui.corDia = false`. O script do `<head>` faz a mesma conta (com a lista das cores escrita nele) antes de pintar a tela.
Com o app aberto, `confereCorDoDia` (a cada minuto, no `focus` e ao voltar a ficar visível) troca a cor quando o dia muda.

## Mais › Sobre

A mesma página dos outros apps (o `about.js` do CronologIA), em JavaScript puro na fonte da página: `PRODUTOS` (nome,
repositório, ícone e a linha de cada app, na ordem), `IC_SOBRE` (ícones do Lucide escritos à mão), `marcaNome` (o "IA"
do nome num `<span>`, sem espaço) e `linkFora` (`target="_blank" rel="noopener"`) montam `#mp-sobre` uma vez. "Este app"
fica no `economia-ha`, com a versão lida do `#versaoTxt` (a do `config.yaml`, que o `tools/montar_pagina.py` põe no lugar do `'__VERSAO__'`). É a última linha
do menu de Mais e segue as regras das outras telas de Mais (acima).

## Comparar preço (1.5.0)

Uma oferta "−49%" numa loja pode ser mais cara que o preço normal de outra. **Comparar preço** (`data-act="comparar"`
em cada oferta) manda `POST api/comparar` com o `id` da oferta; o servidor acha a oferta no `ofertas.json`
(`acha_oferta`: 400 com `OFERTA_SUMIU` se ela saiu ou não tem preço) e roda `comparar_oferta` numa thread, com o mesmo
`BUSCA` do Buscar (uma busca de cada vez: `ja_rodando`; o botão Buscar gira e o `api/busca` mostra o andamento).

- O que procurar: `termo_da_oferta`, o nome sem o tamanho que vem depois do " · ". Onde: a oferta de uma loja do bairro
  procura nas lojas do mesmo tipo e no online; a do online, em todas as categorias ligadas.
- Como: `busca_scripts` com uma configuração só para a busca (`lista` = o termo, sem folhetos novos) e, se sobrarem
  menos de 2 preços e a IA estiver ligada, `busca_focada`. Nada vai para o `ofertas.json` nem para a lista (não usa o
  `mesclar_resultado`); o vocabulário aprendido é gravado como numa busca.
- `comparar_precos` junta as categorias (`juntar_categorias`) e devolve até 6 preços, um por loja, do mais barato para o
  mais caro. A loja da oferta fica de fora (pelo nome ou pelo id sem o prefixo da categoria). `equivale` é o preço no
  tamanho da oferta (`tamanho_da_oferta`: `unidade` do preço por quilo, `tamanho` ou o tamanho no nome): outro tamanho
  vale pelo preço por quilo, litro ou unidade e leva `quantidade`/`unidade`; medidas diferentes ficam de fora. Online
  conta o frete (`valor_total`); frete no carrinho vira `carrinho`.
- Guarda em `/data/comparacoes.json` (`{id: {em, produto, preco, precos}}`, as `MAX_COMPARACOES` = 60 mais recentes), que
  o `api/estado` devolve em `comparacoes`. `BUSCA.avisos` diz o resultado ("mais barato em Giassi.", "a oferta é o menor
  preço."; sem preço nas outras lojas, nenhum aviso, só o que houve com a IA se ela falhou, 1.108.0). Sem preço, o
  `blocoComparar` não mostra nada.
- Na página: `COMP` (de `api/estado`), `comparando` (o id em andamento: o botão vira "Comparando…") e `blocoComparar`,
  que pinta `.cmp` embaixo da oferta com o veredito pelo preço atual da oferta (`precoDaOferta`, com frete): "Mais barato
  em outra loja" (ou "em N lojas", na cor das ofertas), "Menor preço entre N lojas" ou "Não achei em outras lojas", a data
  quando não é de hoje e as lojas como os chips da Minha lista (`.i-others`, a mais barata `.barato`, o link do produto).
  No fim, `recarrega(comp)` troca o "Ofertas atualizadas" pelo aviso do resultado. No exemplo, o botão só explica.
- As ações da oferta (Comparar preço e Não mostrar, ou Mostrar de novo) ficam em `.d-acts`, uma linha na largura toda.

## Busca velha (1.31.0)

`diasDaBusca()` conta os dias desde `D.gerado_em` (a última busca completa; 0 no exemplo) e `buscaVelha()` passa de 3. `pintaSync` põe `velha` no `#sync` (a cor de `--warn`), troca o texto por "Última busca há N dias (dd/mm)" e mostra o `#syncBuscar` (o mesmo que o Buscar do menu; some com a busca rodando, `botaoBusca` repinta). A barra lateral do computador (`.side-sync.velha`) diz o mesmo.

## A IA de cada uso (1.41.0)

Como nos outros apps da família, **Mais › Configurações › Integrações › IA** tem a IA **Para conversar** (`ia.conversa`,
`ia_conversa()`: só tarefa de IA; vazia, a preferida do Home Assistant. A opção antiga `ai_task_entity`, da aba Configuração
do Home Assistant, saiu na 1.144.0: `opcao_ia_migrar()` passa uma vez o que estava lá para cá), **Para ler fotos e PDFs** (`ia.fotos`) e **Para pesquisar na internet** (`ia.busca`, a busca das ofertas,
que pode ser um assistente de conversa com a Pesquisa Google). `ia_escolhida(uso)`: a de fotos ou de pesquisar vazia é a
de conversar. A Conversa vai pela de conversar; com um arquivo (`uso="conversa-fotos"`), pela de fotos, se for tarefa de IA;
o **Vale a pena?** (`uso="avaliar"`), pela de pesquisar, se for tarefa de IA.

**1.52.0, Memória da IA** (o dono: "e se eu não usar o CorrerIA e só decidir usar o InventarIA e o ResolvIA?"; "memória compartilhada"; "deixa claro na observação das opções que a memória é compartilhada"): a **Memória da IA** é uma só, da casa, de todos os apps, em `share/familia/memoria_ia.json` (`{versao: 1, gravado_em, lista: [{id, texto, em, app, quem?}]}`, até 60 frases de 240 letras, 600; `MEMORIA_IA_ARQ` troca o arquivo nos testes), e não depende mais da opção CorrerIA nem do arquivo do CorrerIA (o `share/correria/lembrancas.json` acabou). `economia/app/memoria_ia.py` (igual nos quatro apps em Python); no server.py, `MEMORIA_ARQ` (a pasta acima do `OFERTAS_SHARE`), `lembrancas_da_casa()` = `memoria_ia.para_a_ia` (no `chamar_ai_task`), `memoria_estado()`, `memoria_mudar(c, quem)` e as rotas `GET`/`POST /api/memoria-ia` (`{acao: nova, texto}` | `{acao: apagar, id}` → `{lista, max}`; 400 `{erro}`); na página, a seção `#memoriaIa` (`so-ia`) logo antes do Falar (`carregaMemoria`, `pintaMemoria`, `mudaMemoria`; o modo exemplo imita). É dado da casa na pasta share do Home Assistant, sem chave nem senha. Testes: `tests/test_memoria_ia.py`, `tests/test_memoria_ia_api.py`, o trecho no `tests/test_ia.py` e `tests/e2e/ec_memoria.py`. O texto do cartão é o mesmo em todos os apps: «Uma memória só, da casa, compartilhada por todos os apps: o que você escreve aqui a IA lembra em toda conversa, em qualquer um deles.» A memória não entra no Exportar nem no Começar do zero de um app.

**1.52.1**: a vez de gravar a Memória da IA entre os apps (`memoria_ia.py: `_vez``: uma pasta `memoria_ia.json.trava` ao lado do arquivo, criada num passo só; espera até 3 s, tira a que ficou de um app que caiu, há mais de 10 s, e sem a vez grava assim mesmo; o arquivo temporário leva um sufixo ao acaso). Antes, dois apps gravando no mesmo instante liam a mesma lista e um apagava a frase do outro (num teste com 40 gravações simultâneas, uma se perdia). Um caminho que não é uma pasta não prende o app (espera só o prazo).

**1.52.2**: o campo da Memória da IA cresce com o texto (`field-sizing: content`, até 40vh), sem rolagem dentro dele.

**1.54.0, Selecionar** (o dono, sobre o Selecionar do OdisseIA: "veja se os outros apps estão assim"): na Minha lista, `#selBtn` na `.lista-barra` (escondido com o Comparar ligado ou sem itens), `SELL = {sel: {norm(produto): true}, alt, lista, vis}`, `linhaSel` (a linha compacta com a marca, `data-selit`), `pintaSel` e a barra `#selBar` (`.cmp-bar.sel-bar`: `#selFim`, `#selN`, `#selTodos`, `#selAlt` com os chips `data-selcampo` setor e lista, `#selAcoes`). `entraSel(k)` põe `{sell: true}` no histórico (o `popstate` sai; `SELL_VOLTA` ignora a entrada desfeita pelo X); segurar o dedo é o `contextmenu` do `#wish`; o `irPara` e a troca de lista pronta acabam com a seleção. `selFaz(msg, fazer)` guarda a lista, o histórico, as listas e a reposição antes e mostra o aviso com `#selDesfazer` (`toastDesfazer`). Comprei hoje: a compra de hoje, `comprados` da lista pronta e o `repComprou`; Alterar: `setor` (`auto` tira) e `listas` (sai da aberta, entra na escolhida); Tirar da lista: `vaiProHistorico`, ou numa lista pronta só tira dela (se o item está em outra). A ferramenta `mudar_item` aceita `setor: automatico` (o `campos.setor = None`, que o `_aplicar_campos` tira) e `lista` (`campos.listas = [id]`). Teste: `tests/e2e/ec_selecionar.py`.

## Agrupar por (Minha lista)

1.56.0: o bloco `#listaAgrupar` (depois da `.lista-barra`) é pintado pelo `pintaAgrupar(itens)` a cada `pintaLista`, só com dois itens ou mais e fora do Selecionar. As escolhas vêm do `opcoesAgrupar()`: Nenhum, **Onde comprar** (só com mais de um setor em `setoresLigados()`) e **Loja**. O `gruposLista(itens, como)` monta os grupos: Onde comprar pelo `setorDe` (na ordem de `SETORES`; sem setor, Qualquer lugar, no fim); Loja pelo `lojaDe(x, p)` (a `escolhaDe`, a dica do `melhorTamanho` ou o mais barato, a mesma regra do `precoResumido`; a loja com mais itens primeiro; sem preço no fim). No `#wish`, cada grupo é um `li.wish-grp` (o `.grp-h` com `data-grupo="<como>:<chave>"`); desde a 1.88.0 ele é um cartão (o fundo, a borda e os cantos do `.panel`; fechado, `.fechado`) com os cartões do grupo (o `cartao(x)` de sempre) dentro do `ul.grp-itens`: sem a borda deles, a linha fina pelo `box-shadow` (em cima e à esquerda) e, no último, o `::after` que leva a linha de cima até o fim (o `overflow: clip` corta). O `contextmenu` acha o item por `#wish li[data-k]`. O que fica no aparelho: `ui.agrupar`, `ui.agruparFechado` e `ui.gruposLista` (os grupos fechados).

1.57.0 (PADROES.md, "O alto das listas"): o `opcoesAgrupar()` põe o Nenhum por último (`nenhum`) e o `agruparLista` começa na primeira (Onde comprar ou Loja) quando o aparelho não tem escolha; o `.agrupar-l` é a linha igual à dos outros apps (40 px, 15 px, peso 500, o ícone de 18 px na cor do app, o escolhido em cinza). Nos testes visuais, o `pagina()` do `base_e2e.py` deixa a lista sem grupos (`agrupar="nenhum"`, um `add_init_script` no `ofertas-bairro:ui`), a menos que o teste passe `agrupar=None` (o `ec_agrupar`).

1.144.0 (PADROES.md, «O alto das listas»): o `altoFechado(k)` diz se o Agrupar por (`agruparFechado`), o Ver como (`verFechado`), o Agrupar por da Reposição (`repAgruparFechado`) e o Filtros das Lojas (`lojasFiltrosFechado`) estão fechados: o que o `ui` guarda ou, na primeira vez, fechados no celular e abertos no computador. Nos testes visuais, o `pagina()` já os abre; `alto=False` é a primeira vez (`primeira_vez`, no `ec_agrupar`).

## Combustível (ANP)

`economia/app/anp.py` (só biblioteca padrão): os arquivos das quatro últimas semanas do levantamento de preços da ANP (`BASE` + `ARQUIVOS`: gasolina e etanol, diesel e GNV; CSV com ponto e vírgula, do país todo, uns 4 MB cada). `baixar(url, cidade, uf)` lê linha a linha (UTF-8 ou latin-1, até `LIMITE`) e o `ler` devolve só as linhas da cidade (as colunas achadas pelo nome no cabeçalho; data DD/MM/AAAA e vírgula decimal; até `MAX_LINHAS`); `resumo(linhas)`: por produto, a coleta mais nova de cada posto nos 10 dias antes da última, a média e os postos do mais barato para o mais caro; `produto(v)` entende «álcool», «aditivada», «s10».

No `server.py`: `combustivel_cidade()` (a cidade e o estado do CEP, do `_cep` dos folhetos ou do `cidade_do_cep`), `combustivel_estado(buscar, esperar)` (`/data/combustivel.json`: `{cidade, uf, buscado_em, linhas}`; com `buscar` e o guardado com mais de `COMB_DIAS` 3 dias ou de outra cidade, a `combustivel_buscar` roda numa thread, uma de cada vez, `COMB`), que antes de abrir cada arquivo confere o robots.txt do site (`agreg_permite`). Rota `GET /api/combustivel[?buscar=1]`. Ferramenta `combustivel` (`_ferr_combustivel`; `produto` opcional): sem nada guardado, começa a busca e pede para perguntar de novo em um minuto. `OFERTAS_ANP` troca o endereço nos testes. Na página: `#combustivel` em Mais › Casa (`carregaComb`, `pintaComb`, `#combBuscar`; buscando, pergunta de novo a cada 3 s; o modo exemplo imita). É um cache: fica fora do backup.

## 1.65.0, o agora

A ferramenta de leitura `agora` do CorrerIA (`_ferr_agora` no server.py) dá ao **Agora** do CorrerIA 1.52.0 o que vale agora, em linhas curtas: `{"linhas": [{"texto", "detalhe"?, "tom"?}], "total"}`. Entram os itens da Reposição cujo `repor_proxima` já chegou e que ainda não estão na lista (pelo `norm` do nome), com o `tom` `hoje` e «desde dd/mm» quando passou, e, depois, cada item da lista de compras (1.97.0; antes, uma linha «Lista de compras» com quantos itens), na ordem dela, pelo `dados_lista`: o `texto` é o produto e o `detalhe` (`_agora_detalhe`) diz quantas unidades (com mais de uma) e o mais barato da última busca («R$ 19,90 · Loja»); o mesmo nome entra uma vez. Desde a 1.133.0, «na lista» é na lista padrão (com as listas ligadas, `_nomes_na_lista`), e entram também, depois da Reposição, os consumíveis do InventarIA que acabaram ou acabam em até `ACABANDO_DIAS` (7) dias e ainda não estão na lista padrão (`consumiveis_acabando`, `tipo: "inventario"`, o `detalhe` «acabou em DD/MM no InventarIA», «acaba hoje no InventarIA»…; o InventarIA é lido no máximo a cada 60 s, `_consumiveis_guardados`). A ferramenta `por_acabando` (`_ferr_por_acabando`, `de`: `tudo`, `reposicao` ou `inventario`; `lista` opcional, senão a padrão) põe numa lista pronta o que está na hora de repor (recomeça o `desde`) e o que acaba no InventarIA, como o `por_na_lista`, e entra no `DIARIO` com os nomes (`_refaz`). São até `AGORA_MAX` (8) linhas; o `total` conta todas. O CorrerIA pede a cada minuto, por isso a rota `/api/integracao/ferramentas` não grava o `CORRERIA_USO` para ela.

**1.66.0, a janela da família e os padrões novos** (o dono: "o restaurar backup deve estar dentro de um botão de backups, igual o ver versões"; "começar do zero é começar do zero mesmo, fora as configurações"; "botões de apagar devem ser sempre assim nesse tom vermelho"; "em vez de escrever desligado… colocar o que o recurso faz"; "o correria serve para whatsapp e qualquer agente com MCP"; "se o usar IA tá desativado não faz sentido esse sensor de IA"): a janela `#janela.jn-fundo > .janela` (`abreJanela(tit, icDe, html, aoClicar)`, `corpoJanela`, `fechaJanela(peloVoltar)`; uma entrada `{janela: true}` no histórico, `histJn`, `JN_VOLTA`; o X `#jnX`, o Esc e o toque no fundo fecham). Em Dados, o `.row-form.dois` (`#bkCriar` e `#bkVer`, uma grade de duas colunas iguais; 250 px cada no computador), as listas `htmlBackups`/`htmlVersoes` na janela (`linhaRest`, a data pelo `dataAs`: «28/11/2026 às 15:37»; restaurar fecha a janela) e o `#zeroConf` com o Cancelar e o Apagar tudo (os dois com ícone). No servidor, o `/api/zerar`, o `/api/versoes/restaurar` e o `/api/backup/restaurar` chamam o `_sincronizar_logo()` com a lista do HA ligada (o `enviados` do `sync_ha.json` que sai da Minha lista sai de lá); o `sincronizar_lista` esquece o uid do que o próprio app tirou de lá (antes, na volta seguinte a uma restauração, esses itens eram tidos como apagados no HA e saíam da Minha lista de novo). O `.btn.perigo`/`.ghost.perigo` com o contorno e o texto vermelhos e o `.link.perigo`; as frases das chaves (`usarIATxt`, `sensoresTxt`, `correriaTxt`, `opRep*St`) sem «Ligado»/«Desligado». O `publica_sensor_uso` tira só o `sensor.economia_ia_hoje` com o Usar IA desligado (na lista, a `.sensor-row.so-ia`). Testes: `test_comecar_do_zero_tira_da_lista_do_ha` no `tests/test_sincronizacao.py`, o `test_ligar_sensores_publica_no_ha` e os `ec_dados`, `ec_aparencia`, `ec_correria` e `ec_reposicao`.

**1.67.0, a revisão dos padrões da família** (o PADROES.md: «Nova coisa no fim da lista», os campos das janelas, o alto das telas, os cabeçalhos, «Apagar sempre em vermelho»): em Mais › Reposição, a lista `#repLista` vem primeiro e o **Nova reposição** (`#repNova`, `.rep-nova`) no fim; o formulário `#repForm` mora no `#repFormCasa` (escondido) e o `abreRep(r)` o leva para a janela da família (`abreJanela`, `#jnCorpo`), com o título **Nova reposição** ou **Editar reposição**; o `JN.aoFechar` devolve o formulário à casa dele (o `fechaJanela` chama antes de limpar, e o `abreJanela` chama o da janela que estava aberta). Os campos da janela são `.jn-campo` com o título `.jn-tit` (14 px, peso 500, o ícone de 18 px na cor do app); o **A cada** fecha pelo título (`pintaCada`, `alternaCada`, `economia.campos` no aparelho), com o escolhido ao lado (`#repCadaVal`). O título da tela (`#screenTitle`) com 34 px e o ícone num quadrado de 44 px (`.tela-ic`, o ícone da aba ou da linha do Mais, no `irPara`); os cabeçalhos (`h2.big`, `.sec-head h2`, `.set-head h2`) com 700 23 px e o `.h-ic` de 38 px. «Remover» virou **Tirar da lista** (o item) e **Tirar** (a loja); o cupom tem o **Apagar** em vermelho (`.rm-apagar`); o **Copiar** ganhou o ícone. Testes: `ec_reposicao` e `ec_lista`.

**1.68.0, a busca rápida e a pergunta de salvar** (o PADROES.md, «Busca rápida» e «Mudanças sem salvar»): o `#cfgBusca` fica antes do `#maisAbas`, à vista só em Configurações (`irPara`); com algo escrito (`CFG_Q`, `aplicaBuscaCfg`), os quatro `mp-*` aparecem e as abas somem, e cada `section.panel` que não casa (`dobraTxt` do texto) ganha a `.busca-fora` (o `hidden` dos cartões fica com as opções do app); o primeiro caractere carrega o que só se carrega numa aba (Uso da IA, backups, Shopee, as diretas e as fontes da Reposição); o X (`#cfgBuscaX`) volta para a aba guardada. Na Memória da IA, o `#memBusca` aparece com duas frases ou mais (`pintaMemoria`, `aplicaBuscaMem`). Na janela da família, o `abreRep` guarda a foto dos campos (`JN.foto`, `fotoJn`) e o `JN.salvar` (o `requestSubmit` do `#repForm`); o X, o fundo, o Esc e o Cancelar passam pelo `pedeFechar`, que com mudança mostra o `#sairJn` (**Descartar**, **Salvar**); no Voltar, o `popstate` volta para a entrada da janela com o `history.forward()` (o `JN_PULA` ignora o popstate dele) e mostra a pergunta, e o Voltar com a pergunta aberta só a fecha.

## 1.70.0, o desconto fixo por loja e o combustível no roteiro

As duas ideias combinadas com o dono ("os descontos fixos por loja (cartão, cashback); o custo do deslocamento no roteiro, pelo preço do combustível que o app já busca vezes os quilômetros").

**Desconto fixo.** `config.descontos`: `{rede: {pct, como}}` (o `pct` de 0,5 a 50, o `como` até 40 letras). No servidor, `desconto_pct(cfg, rede)` e `valor_loja(cfg, rede, v, socio)` (o preço de clube, quando é sócio, e o desconto sobre ele; o frete fica de fora); o `totais_por_loja` (o Roteiro da ferramenta e o `sensor.economia_melhor_loja`) e o `dados_lista` usam o `valor_loja`, e o `mais_barato` leva o `desconto`. A ferramenta `desconto_loja` (`loja`, `pct`, `como`, `tirar`; o diário `refaz`, `_ferr_desconto`) e o `descontos` no `opcoes`. Na página, o `normaliza` limpa o `descontos`; `descDe(rid)`, `comDesc(rid, v)` e `pctTxt(n)`; o `precoDe` aplica o desconto e marca `x.desc` (a `.chip.selo` «−X%» no mais barato, o `<small>` nos outros e nas linhas do roteiro); o `opcoesTamanho` desconta os tamanhos. Em Mais › Lojas, o `botaoDesc(l)` («Desconto» ou «Desconto 5%», `data-desc`) abre a janela da família **Desconto fixo** (`abreDesconto`: o `#descPcts` com 2, 3, 5 e 10% e o Outro, `#descOutro`, `#descComo`, `#descTirar` e `#descSalvar`; `JN.foto`/`JN.salvar`, com a pergunta de salvar) e o `salvaDesconto` confere de 0,5 a 50.

**Combustível no roteiro** (saiu no 1.109.0: a tela, a conta, o `carro_cfg`/`preco_litro` do servidor e os argumentos do `economia_mudar_opcoes`; o guardado fica no `roteiro.carro`, normalizado pela página, para voltar; o código está no 1.108.0). `config.roteiro.carro`: `{ligado (false de início), km_l (3 a 40, 10 de início), combustivel: gasolina|etanol|diesel, litro (1 a 20) ou null}`. Os km: de casa à primeira parada (o `distancia_km` da loja), de uma loja à outra (`kmEntre`, haversine pelo `lat`/`lon` das lojas; sem as coordenadas, a média das duas distâncias de casa) e da última de volta, vezes `RUAS` (1,3, o desvio das ruas), no `kmRota(ids)`. O litro: o escrito, ou a `media` do produto no `COMB` (o `api/combustivel?buscar=1`, `carregaCombRot`; o exemplo usa o `COMB_EX`), no `precoLitro()`. `custoDesloc(ids)` → `{km, v}`; o `avaliaPlano` põe `pl.desloc` e `pl.custo` (os produtos e o combustível), e o `melhorPlano`, a recomendação do `calculaRoteiro` (`out.melhor`) e o Compare usam o `custo`: uma parada a mais só entra quando a economia paga a ida. O `pintaRotCtrl` desenha a chave `#rotCarro` e o quadro recuado `#rotCarroOp` (`#rotComb`, `#rotKml`, `#rotLitro`, `#rotLitroHint`); o `pintaRoteiro` mostra a linha «R$ X nos produtos + R$ Y de combustível (N km, ida e volta)». No servidor, `carro_cfg(cfg)` e `preco_litro(carro)` (o escrito ou o `combustivel_estado()`, sem buscar); no Roteiro da ferramenta, cada loja leva «+ R$ X de combustível (N km ida e volta)» (o de ida e volta de casa, `2 × distancia_km × RUAS`) e a linha do combustível; sem o preço, «falta o preço do combustível». O `mudar_opcoes` aceita `carro`, `consumo_km_l`, `combustivel` e `preco_litro` (0 volta à média da ANP), e o `opcoes` diz o `carro`. Testes: `test_1_70_desconto_e_combustivel` no `tests/test_correria.py` e `tests/e2e/ec_desconto_carro.py`.

## 1.77.0, toda busca igual, o campo obrigatório e o Tab

- **Toda busca igual** (o PADROES.md; o dono: "o buscar deve ser aquele com fundo mais cinza"; "o padrão pode ser sempre procurar"): o `#ofBusca` e o `#lojaBusca` dentro de uma `.busca-lupa` (a lupa à esquerda, 12 px de canto, 50 px, o fundo do `.field`; o X é o do próprio campo, que a `.busca-rapida` esconde porque tem o dela); dentro de toda busca, só «Procurar», e o `aria-label` diz o quê.
- **Campo obrigatório** (o dono: "o foco deve ir para o campo obrigatório quando rodado em desktop, no celular nunca"): o `recusar(campo, win)` (logo depois do `$`) põe o `aria-invalid` (o `input` tira, uma vez) e, no computador (`(hover: hover) and (pointer: fine)`), o foco com o `scrollIntoView`; no celular, só a rolagem, quando o campo está fora da tela. Usado no lugar do `.focus()` das recusas do `#addForm` (`#novoItem`), do `#listaForm` (`#listaNome`), do `#repForm` (`#repNome` e `#repCada`) e do `#codPor` (`#codNome`), todos com o `aria-required`. No CSS, o `.field[aria-required="true"]` com o `color-mix` de 55% do `--accent` com o `--line` e o `[aria-invalid="true"]` com o `--deal` (o vermelho do Apagar).
- **Fora do Tab**: o `tabindex="-1"` no `#jnX`, no `#chatFechar`, no `.mem-del`, no `[data-rep-rm]`, no `[data-hist-rm]` e, pelo `dobrartudo.js` (igual em todos), em todo `.dobrar-tudo`; o `selectsheet.js` (igual em todos) com o `tabindex="-1"` no `.ss-x`. Teste: `tests/test_painel_campos.py`.

## 1.78.0, o foco só com o teclado, o mouse sem pintar e o Abrir tudo do Agora

- O `pagina/teclas.js` (igual em todos os apps) marca o jeito da última mexida no `data-foco` do `<html>` («teclado» com o
  Tab e as setas, «ponteiro» no `pointerdown`). No fim do `<style>` do `painel.html`, o `html:not([data-foco="teclado"])
  :focus-visible` sem o contorno (`!important`), o `:focus-visible` sem o `border-radius` (os cantos são os do elemento)
  e o `outline-offset: -2px` nas linhas (`.menu-row`, a barra lateral, `.row`, `.hist-row`, `.item`, `.deal`). O
  `selectsheet.js` (igual em todos) sem o `:hover`.
- Saíram os `:hover` que pintavam: o `.tab`, o `.btn` (o `filter`), o `.hide-btn`, as `.mais-abas`, o `.sb-app`, o
  `.sug-op` e o `.tsw`; ficam os da barra lateral (`.side-link`, `.side-item`).
- No `#v-lista` (o Agora), a `.dobrar-linha.agora-dobrar` antes dos cartões, com o `.dobrar-tudo`
  (`.panel.dobra > .sec-head`, `data-escopo="#v-lista"`, `data-min="1"`).
- Teste: `tests/test_painel_foco.py`.

## 1.78.1, o consumo do carro sem «,0» e a cobertura desde a importação

- No Roteiro da ferramenta, a linha do combustível escreve o `km_l` sem o «,0» de um número inteiro («10 km por litro»), como o
  `mudar_opcoes` já escrevia. Teste: `test_1_70_desconto_e_combustivel`.
- O `tools/cobertura.py` liga o rastreador antes do `discover` dos testes (como o do CorrerIA): as linhas que rodam na
  importação dos módulos do app (os imports, as constantes, os `def` e as `class`) também contam.

## 1.79.0, o Adicionar do CorrerIA

O contrato é o mesmo nos 8 apps (o pedido do dono, no CorrerIA: o Adicionar ao lado do Tela cheia abre a janela de
cadastro do próprio app num quadro).
- O `correria.json` leva `novos` (`correria_novos(cfg)`: `[{tipo, nome, ic}]`, o `item` «Item» `shopping-cart` e a
  `reposicao` «Reposição» `repeat`; o item só sem as listas prontas ligadas ou com uma lista, porque sem lista aberta nada
  entra) e `tela` (o `X-Ingress-Path` de um pedido da tela: o `_permitido` chama o `anotar_tela`, que confere o formato
  `/api/hassio_ingress/<token>` (`INGRESS_CAMINHO`), guarda em `/data/tela.txt` (600, `TELA_ARQ`; relido no começo pelo
  `tela_lida`, em `TELA`) e chama o `publicar_correria` quando muda; sem saber ainda, sem a chave). O `gravar_config` chama
  o `correria_conferir`, que grava o arquivo de novo só quando o ligado ou os `novos` mudaram (`CORRERIA_VISTO`); o
  `publicar_correria` grava com a `_CORRERIA_TRAVA`.
- A página com `?novo=<tipo>&janela=1` (`NOVO`; o script do `<head>` põe a classe `so-janela` no `<html>` antes de
  desenhar): o CSS do `html.so-janela` esconde a barra lateral, o `.wrap` (menos o `.toast` e o `.cam`), a barra de baixo,
  a Conversa e as barras do Selecionar e do Comparar; o `.jn-fundo` sem a sombra e a `.janela` na página toda, sem os
  cantos. Nesse modo, o `history.pushState` e o `history.replaceState` não fazem nada (nem a janela, nem a câmera, nem o
  Falar põem entrada: o Voltar é do CorrerIA), o `iniciar()` não chama o `sincronizaAgora` nem o `puxaEstado` de 45 s e
  o `home-assistant/subscribe-properties` não vai para a página em volta.
- `abreNovo` (no fim do `iniciar()`): `NOVO_ABRE[tipo]` abre a janela e devolve a função dos nomes que entraram desde
  então: `abreItemJn` (o mesmo Novo item do + do app, 1.108.0: o `#addArea` sai do `#addCasa`, escondido no fim do
  `#v-lista`, para a janela, com o `JN.fotoDe` do Item, do Onde comprar e da Lista e o `JN.salvar` do `#addForm`; o
  `JN.aoFechar` fecha o Histórico, o código e a foto e o devolve ao `#addCasa`; o `ADD_LISTA`/`listaDoAdd()` é a lista
  escolhida, de início a do Agora; o Adicionar fecha a janela antes de gravar, o `addPronto`) e `abreRepJn` (o `abreRep(null)`). Os avisos (`avisaNovo`, só ao `window.parent` e com a origem
  `location.origin`): `pronto` depois de abrir; `salvo` com o `nome` (o `novoGravou`, chamado pelo `salvar` depois de
  gravar: o que entrou desde que a janela abriu; vários, «N itens»), que fecha a janela; `fechou` quando a janela fecha sem
  nada novo (o `JN.aoFechar`). 1.153.9: aqui, limpar ou fechar espera gravar (`aoGravar`); sem gravar, a janela fica com o
  texto e o aviso, e a que a pessoa fechou no meio manda o `fechou` com `erro: "salvar"` (na falha, ou em 3 s sem resposta);
  um tipo que não há: `fechou` com `erro: "tipo"`. A ordem `{novo: "fechar"}` (só do `window.parent` e da mesma origem):
  com a pergunta aberta, fecha sem salvar; senão, o `pedeFechar` (a pergunta, se mudou algo).
- O caminho `/novo/<tipo>` (o `abrirCaminho`, pelo `home-assistant/properties`): `/novo/item` é o `adicionarAgora` (o
  F2: o Agora, com o foco no campo do produto novo); `/novo/reposicao`, Mais › Reposição com o `abreRep(null)`, com as
  entradas no histórico de sempre.
- Testes: `test_1_79_novos_e_tela` e o `X-Ingress-Path` do `test_rota` no `tests/test_correria.py`; `tests/e2e/ec_novo.py`
  (o app num quadro de um Home Assistant de mentira, com o ingress e a página em volta do CorrerIA).

## 1.98.0, a Casa nas Configurações, os Combustíveis e a Reposição no padrão

- **Configurações › Casa**: o `#mp-casa` é a segunda aba (`CONFIG_ABAS`). Quem tinha `ui.maisTela === 'casa'` guardado abre
  em `config`/`casa`. O `#cfgBusca` procura também nela. Os textos do servidor que mandavam para Mais › Casa dizem
  Configurações › Casa («Salve o CEP em Configurações › Casa antes de buscar.»).
- **Onde sem Salvar**: o `salvaOnde(avisa)` grava o CEP só com os 8 números (pela metade, o `ondeAviso` diz «Digite os 8
  números do CEP.» no `change`), a distância e os tipos de loja (`catsMarcadas()`) no toque.
- **Mais › Combustíveis** (`#mp-combustivel`): o `pintaComb` desenha um cartão por combustível do `combSel()` (os
  `estado.combustiveis` escolhidos em Opções; vazio, todos), com a média e os postos mais baratos; o Procurar (`COMB_Q`,
  pelo `dobraTxt`) acha um posto ou um bairro. No servidor, o `combustiveis_cfg(cfg)` (as chaves do `anp.PRODUTOS`) filtra
  o que a ferramenta `combustivel` mostra.
- **Mais › Lojas**: o `#lojasLinha` (`.busca-linha`) com o Procurar e o `.dobrar-tudo` no alto; as Lojas perto de casa na
  largura toda e os Cupons do app embaixo.
- **Mais › Reposição**: o Procurar (`REP_Q`) e o Abrir tudo no alto, o Agrupar por (`REP_AGRUPAR`: Categoria pelo
  `setorDe`, Quando repor pelo `repProxima`, De onde veio pelo `origem`, Nenhum por último; `ui.repAgrupar`) no
  `#repAlto` (`.panel.alto-lista`), cada grupo num cartão que fecha. O toque na linha abre o Editar; o `#repApagar` fica na
  janela, ao lado do Salvar, com o Desfazer. No computador, o Adicionar do alto é a Nova reposição (1.109.0: o botão do fim
  saiu também da lista vazia, o `#repNova` e o `.rep-vazia`).
- **O alto**: o Buscar ofertas (`data-acao="buscar"`) no `.top-acts`, a linha da última busca saiu do `#sync`; o Ler com
  IA é o `.mic-top.so-ia.ia-top` com o `.top-lbl`, que o `@container` esconde quando falta lugar.
- **Barra lateral**: os itens **Para comprar** (`itensParaComprar`), com o `#ladoBuscaIn` e a `#ladoItens`; o toque leva
  ao item na lista.
- **Falar**: o `abreSecao(el)` abre o cartão fechado antes do Falar, do Ler com IA e do Adicionar.
- O `dobrartudo.js` (igual em todos) mostra o botão já com um título que fecha (o `data-min` de início é 1).

## 1.99.0, a Distância dos postos

O dono: "nova sessão de combustiveis, considerar o range para buscar". `config.comb_raio_km` (0, a cidade toda, ou um dos
`COMB_RAIOS` 2, 5, 10, 20; `comb_raio(cfg)`; na página, o `#opCombRaio` de Opções › Combustíveis).

- **O mapa**: `postos_mapa_buscar(raio, cidade)` pede ao Overpass (`OVERPASS`, `OFERTAS_OVERPASS` nos testes) os
  `amenity=fuel` em volta da `casa()` (`osm_postos`: nome, operador, rua, número, cidade e km) e grava
  `/data/postos_mapa.json` (`{em, raio_km, postos, cidades}`; `cidades` são as outras cidades do mapa).
  `postos_mapa_ler(raio)` só devolve o de até `COMB_MAPA_DIAS` 7 dias e da mesma distância. Sem abrir,
  `COMB["erro_mapa"]` (o aviso) e a cidade toda.
- **A ANP**: `combustivel_buscar(cidade, uf, raio)` busca o mapa antes e passa as `cidades` ao `anp.baixar(..., outras=)`;
  o `anp.ler` guarda também as linhas dessas cidades, com a `cidade`. O `combustivel.json` leva as `outras`.
- **A ligação**: `posto_do_mapa(linha, postos)` acha o posto da linha da ANP pela rua (`chave_rua`: sem o tipo, como
  Rua e Avenida, e o número à parte) e o número, pela rua e uma palavra do nome (`chave_posto`: sem as palavras de posto
  e as marcas), pelo único posto da rua ou, sem a rua, por um nome que só um tem. `postos_no_raio` deixa só os ligados
  até o raio, com o `km`.
- **O estado**: `combustivel_estado` com a distância e o mapa, só os postos do raio e o `raio_km`; um mapa com uma
  cidade que o `combustivel.json` não leu pede a ANP de novo; sem o mapa, o `aviso`; o Atualizar (`buscar`) tenta o
  mapa de novo também depois de um erro.
- **CorrerIA**: o `combustivel` diz «a até N km de casa» e o km de cada posto; o `mudar_opcoes` aceita
  `distancia_postos_km` e o `opcoes` mostra.

Testes: `tests/test_comb_raio.py` (uma ANP e um Overpass de mentira, cidades inventadas) e o `ec_combustivel`.

## 1.100.0, os Postos no Onde, o preço a cada e o desconto em qualquer loja

O dono: "adicionar a opção de postos de combustiveis aqui e também o range deve respeitar este daqui"; "o distancia postos
vai sair lá da config dos postos"; "configurar a busca automatica do preço do combustivel a cada X tempo"; "essa opção do %
desconto deve valer para qualquer loja"; "deixar isso numa sessão de filtros, nos padrões de filtros dos apps".

- **Os Postos**: `config.postos` (de início ligado; `postos_on(cfg)`). Na página, o `.pick[data-v="postos"]` no fim do
  `#catsCfg` (o `catsMarcadas` não conta ele); desligado, o `#menu-combustivel` e o `#opCombSec` ficam escondidos e o
  `combustivel_estado` devolve `desligado` com o erro que diz onde ligar.
- **A distância**: o `comb_raio(cfg)` é o `raio_km` do Onde (1 a 30); o `comb_raio_km` e o `COMB_RAIOS` saíram. Mudar o
  raio no Onde zera o `COMB` da página (o mapa é outro).
- **O preço a cada**: `config.comb_cada` (0 a 365, `CADA_MAX`; `comb_cada(cfg)`; os prontos são 7, 15 e 30, e o **Outro** é da 1.144.0), o `#opCombCada` de Opções ›
  Combustíveis. O `combustivel_na_hora()` roda no `laco_sincronizacao`: com um prazo, os postos ligados e o CEP, começa a
  busca (`_comb_comecar`) quando o `combustivel.json` é de outra cidade ou passou do prazo.
- **Só o mapa**: com a ANP em dia e sem o mapa do raio, a busca é `so_mapa` (o `combustivel_buscar(..., so_mapa=True)` lê o
  mapa e só baixa a ANP se ele trouxe uma cidade que ela não tem). A ferramenta `combustivel` pede com `mapa=False`: o mapa
  que não abriu só é tentado de novo pelo Atualizar da tela.
- **CorrerIA**: o `mudar_opcoes` com `postos` e `buscar_preco_a_cada_dias` (o `distancia_postos_km` saiu); o `opcoes` mostra
  os três (`distancia_postos_km` é a do Onde).
- **O desconto em qualquer loja**: o `desc_chave(nome)` (`nome:` + o `norm` do nome) guarda o desconto da loja sem rede: o
  marketplace que a busca não trouxe (`mkt:<id>`) e a loja posta à mão (`lojas.adicionar`). O `desconto_pct(cfg, rede, nome)`
  e o `valor_loja(..., nome)` olham a rede e depois o nome; na página, o `descDe` faz o mesmo (`DESC_NOME`, `descNome`,
  `botaoDescDe`), e o `descTira` tira os dois. O `desconto_loja` aceita uma loja que não está nos preços.
- **Mais › Lojas**: o `#lojasAlto` (`.alto-lista`) com o `#lojasFiltros` (o título `#lojasFiltrosL`, `ui.lojasFiltrosFechado`;
  fechado, o `#lojasFiltrosVal` com «· Só sem fonte de preço» ou «· Todas») e o `#soSemFonte` dentro, embaixo do `#lojasLinha`.
- A barra lateral com o `.side-nav` e a `.side-lista` em grade de uma coluna (o nome quebra a linha); a janela do Desconto fixo
  na `.jn-form`; o `.fd-box` (o quadro recuado) nos Benefícios, no Como foi testado e na entrega.
- O 404 do `POST` e do `PUT` lê o corpo antes (`_corpo_pequeno(1)`): no Windows, a conexão caía antes da resposta.

Testes: `tests/test_comb_raio.py` (`NaHora`), `tests/test_desconto_nome.py`, o `test_1_70_desconto_e_combustivel` e os e2e
`ec_combustivel` (com o mapa dos postos guardado para os 5 km do Onde), `ec_lojas` e `ec_desconto_carro` (a aba Online).

## 1.101.0, as lojas e os benefícios a cada X, com o aviso no celular

O dono: "no economia criar opção para buscar novamente os beneficios a cada X tempo e também configurar aviso da busca e
para quem vai a notificação, igual já fizemos nos outros apps"; "e também a opção enconntrar lojas deve ter opção de a cada
quanto tempo vai rodar e quem vai avisar que tem lojas novas".

- **`economia/app/avisos.py`** (o do GerencIA, com os textos daqui): as pessoas da casa (`person.*`) e os celulares de cada
  uma (`Avisos.pessoas`, pelo aparelho do app Home Assistant entre os rastreadores, guardadas por um minuto) e o envio
  (`Avisos.enviar`: o título com «EconomIA · », o `notification_icon` do app, o `group` e o `channel`, a `url` do painel
  mais o caminho). `texto_lojas(nomes)` e `texto_beneficios(linhas)`: até 5 linhas e «e mais N». O `endereco_app` lê o nome
  do contêiner (`ECONOMIA_HOST` nos testes). No server.py, `AVISOS` com o `ha_api` e o `voz._ws_comando`.
- **Config**: `lojas_cada` (`lojas_cada(cfg)`; os prontos são 7, 15 e 30) e `ben_cada` (`ben_cada(cfg)`; 30, 60 e 90), de 0 a
  365 (1.144.0, `_cada` e `CADA_MAX`), `lojas_aviso`/`ben_aviso` e `lojas_para`/`ben_para` (os `person.*`). O `avisar(cfg, k, texto, grupo,
  canal, caminho)` manda só com a chave ligada e alguém escolhido.
- **Encontrar lojas a cada**: o `lojas_na_hora()` no `laco_sincronizacao`, fora de uma busca, do teste das lojas e de outra
  rodada (`ROTINA`), quando o `lojas_mapa.json` passou do prazo; numa thread, o `lojas_rodar`: o `atualizar_lojas_mapa({})`
  e as lojas com endereço acompanhadas depois menos as de antes (`lojas_acompanhadas_nomes`) vão para o aviso
  (`economia-lojas`). O mapa que falhou espera `LOJAS_ESPERA_H` 6 horas.
- **Procurar os benefícios a cada**: o `ben_na_hora()`, uma vez por dia (`ROTINA.ben_dia`) e só com a IA: o
  `lojas_dos_beneficios(cfg, of, dias)` (o `lojasBeneficios` da tela: as farmácias, os mercados, os pet shops e as online
  acompanhados, das mais perto, e os marketplaces de Online, sem os procurados há menos de `dias`, até `BEN_LOTE` 20) e, numa
  thread, o `ben_rodar`: o `beneficios_clube` de cada uma; três erros seguidos ou a cota acabada param. O `ben_novos(antes,
  r)` diz o clube que apareceu ou o primeiro benefício que não havia; as linhas vão para o aviso (`economia-beneficios`).
- **Rotas**: `GET /api/avisos/pessoas` → `{pessoas: [{id, nome, celular, eu}]}` ou `{pessoas: null, erro}`;
  `POST /api/avisos/testar {tipo: lojas | beneficios | baixou}` → `{enviados}` ou 400 `{erro}` (o `testar_aviso`: o aviso com
  «Exemplo:» nos celulares de quem está usando, pelo `X-Remote-User-Id`).
- **Página**: o cartão `#opLojasSec` (`h-oplojas`) em Opções, antes da Reposição: o `#opLojasCada` e o `#opBenCada` (`so-ia`)
  com o `.sub-op.aviso-op` (a chave `#opLojasAviso`/`#opBenAviso` e o `#opLojasQuem`/`#opBenQuem`: o `quemRecebe(k, tipo)`,
  os `.picks.quem` com `data-quem` e o `[data-testar]`). `pessoasAviso()` pede as pessoas uma vez (no exemplo, Ana e Beto);
  `pintaOpLojas()` no `pintaPerfil`. O `abrirCaminho` abre `/mais/lojas` (e as outras telas do Mais), e o `/novo/item`
  vai antes ao Agora (`irPara('lista')`): em Mais › Reposição, o `adicionarAgora` abre a Nova reposição.
- **CorrerIA**: a `opcoes` com `encontrar_lojas_a_cada_dias`, `beneficios_a_cada_dias`, `avisar_lojas_novas` e
  `avisar_beneficios_novos`; a `mudar_opcoes` muda os quatro (o Quem recebe só na tela).

Testes: `tests/test_avisos.py` e o e2e `ec_avisos`.

Os visuais que caíam no GitHub desde a 1.98.0 (a Casa nas Configurações, o Combustíveis no Mais, o Onde sem o Salvar, a
barra lateral sem as categorias das Ofertas) acompanham as telas: `ec_atalho` (o `#opCombSec` saiu de depois do `#opAtalho`,
que volta a ser o último de Opções), `ec_cob_lojas2` (o `.pick[data-v="postos"]` fora da conta dos tipos), `ec_cob_exemplo` e
`ec_exemplo` (a cidade do exemplo é Exemplópolis; o Buscar dos postos em Mais › Combustíveis), `ec_cob_toques` (o
`data-ir="mais"` abre Configurações), `ec_abanova` (o caminho `/ofertas/mercados`), `ec_regiao` (a captura do `#lojasSec`),
`ec_sem_conexao` (o Combustíveis antes dos postos), `ec_novo` e `ec_teclas` (o F4 no Nunca mostrar da Casa; o Adicionar do alto
no lugar do `#repNova`, que some com a lista cheia).


## 1.102.0, as Configurações em duas colunas

O dono: "amei a ideia de duas colunas nas config. faz em TODOS os apps na config."; depois, com o mosaico desencontrado:
"deixar os cards sempre alinhados igual fizemos no ronda lá e no agora onde os cards nunca ficam desalinhados entre si um
do lado do outro, eles sempre 'encerram' junto seus cards". A partir de 1000 px, os painéis `#mp-integracoes`,
`#mp-dados`, `#mp-aparencia` e `#mp-opcoes` (com a `.cfg-pares`) ficam em linhas de dois, como as Rondas do CorrerIA: a
grade de duas colunas com o `gap` de 18 px e o `align-items: stretch`, então os dois cartões de uma linha têm a altura do
maior; o `.fechada` fica com o `align-self: start`. Os escondidos (a busca, a IA desligada) não ocupam lugar. O
`cfgPares()` só põe a `.mos-um` (menos de dois à vista: o que sobrou na largura toda), chamado pelo `ResizeObserver` de
cada cartão (`cfgParesObservar`, no `iniciar()`; o `cfgParesDepois()` junta os pedidos num `requestAnimationFrame`). A
Casa continua com as duas `.col` dela. No cartão de meia largura, o Criar backup e o Ver backups ficam com
`repeat(2, minmax(0, 280px))` e o Baixar de cada linha do Exportar vai para a direita (`margin-left: auto`). Teste:
`ec_desktop` (Dados, Integrações e Opções em linhas de dois terminando juntas, e nenhum botão fora do cartão).


## 1.103.0, o Agora, as Ofertas e o Roteiro no padrão

O dono, com os prints do Agora: "essa sim deve ficar por primeiro"; "padronizar o Agora do economia com base no que já
padronizamos nos outros apps"; "colocar a lista ao lado direito em card acima das oportunidades para escolher a lista"; "a
linha ali na direita deve ir até o final"; "tira essa info inutil de veio do home assistant, deixa o botão qualquer ali e o
tirar da lista na mesma linha"; "buscar item deve ficar ao lado do comprei e a quantidade acima"; do Quis dizer: "nao
entendi, feio demais assim". Das Ofertas: "deixar as opções ocuparem a largura inteira da tela, cupons e clubes deve ficar
abaixo do destaque para você (ou do lado)"; "nao consigo retrair o destaque para você"; "o botão procurar deve estar lá no
topo com opção de abrir e fechar, nosso padrão". Do Roteiro: "arrumar espaçamentos e padrões de tela aqui"; "separar o
card de roteiro com o card de preparação".

- **Agora**: o `.hero` virou um `div` com o `section.panel.listas-wrap#listasWrap` (o `.sec-head` com o `#h-listas`), o
  `.recibo-wrap` (com o `aria-label` de antes) e o `section.panel.opps#heroChips` (o `pintaHero` põe o `id="h-opps"` no
  título e chama o `aplicaDobras()`: as Oportunidades fecham como os outros cartões; o `.panel.opps` sem o respiro do
  `.panel`). A partir de 1000 px, o `grid-template-areas` `"recibo listas" "recibo opps"` (sem as listas, só `"recibo
  opps"`), com o `align-items: start`. A `.listas-bar` dentro do cartão quebra a linha (sem a rolagem de lado).
- **O cartão do item** (`cartao` no `pintaLista`): o `comprei` (o botão) e o `acoes` sem o chip do Home Assistant. No item
  sem preço, o `.i-best` só com o `.lbl`, o `.i-wait` e o `.i-quis` (a sugestão, `sug`, num `span` dele, com a frase do
  toque); o `.i-actions` com a `.qtd` (`grid-column: 1/-1`), o `.i-busca` e o Comprei hoje (numa linha só, `white-space:
  nowrap`, com 8 px dos lados e 6 entre o ícone e o nome; o `.i-actions > .ic-btn` está nos botões do `semCorte`, que tira
  o ícone dos dois juntos quando falta lugar; em 320 px, os dois com 50 px); depois o `botoes('')`. O
  `.item > .i-actions{margin-top:auto}` deixa os botões embaixo dos cartões da grade (os de uma linha alinhados). Saiu o
  `.i-botoes` de 250 px à direita do computador: os botões na largura do cartão, dois por linha. No grupo, o último
  item com a sombra da direita (`1px 0 0`), a linha em pé até o fim.
- **Ofertas**: o `.cats` sem o `max-width`; o `#ofLinha` (`.busca-linha`, o `#ofBusca` e o `#ofDobrar`, com o
  `data-escopo="#v-ofertas"`) logo depois da `.catbar`; o `.of-filtros` só com o `#filters`. O Procurar vale para os
  cupons (`achaCupom`, pelo `casaBusca` que o `achaOferta` também usa; o `pintaCupons` filtra e diz «Nenhum cupom com
  “…”.»). O `#resumo` é a `section.panel.of-resumo` com o `#h-ofresumo` e a `.summary` dentro (o `pintaResumo` continua a
  esconder o cartão vazio); a seta do Destaque é a de ir (→). A `.of-grade` no lugar da `.cols`: a partir de 1000 px, a
  grade `"ofertas resumo" "ofertas cupons"` (`1.65fr` e `1fr`, o `align-items: stretch`); no celular, Resumo, Ofertas e
  Cupons.
- **Roteiro**: a `.dobrar-linha` do `#v-roteiro`, a `section.panel.campos.rot-prep#rotPrep` (o `#h-rotprep`, a frase e o
  `.rot-ctrl` com os grupos e a `.rot-chaves`, as duas chaves numa linha) e a `section#roteiro` com o `#h-rot` e o
  `#rotRes`. O `.rot-ctrl` com 18 px entre os campos e o `.group` com 7 px do título às escolhas; o `.sub-op` do carro na
  largura toda.

Testes: `ec_ofertas` (o Procurar no alto e nos cupons, o Resumo que fecha), `ec_buscar` (o item sem preço), `ec_listas`
(o cartão Listas antes do cupom), `ec_desktop` (as Ofertas e o Resumo com os Cupons, as categorias na largura toda, o cupom
e as Oportunidades lado a lado), `ec_roteiro` (os dois cartões e os vãos) e o `test_painel_padroes` (o Resumo).

## 1.109.0, o CEP pela BrasilAPI e o Roteiro sem o combustível

- `cep_endereco(cep, rede=True)` (server.py): `GET {BRASILAPI}/cep/v2/{8 números}` (o `OFERTAS_BRASILAPI` aponta para a falsa
  do `tests/apoio.py` nos testes), com o `User-Agent` do app. Devolve `{cep, rua, bairro, cidade, uf[, lat, lon]}`, ou
  `{cep, nada: True}` (404/400), guardado em `/data/cep.json` (180 dias; o que não existe, 1 dia); sem resposta (sem
  internet, 5xx), `None` e nada guardado. As coordenadas da BrasilAPI (open-cep) são as do centro da cidade: guardadas, mas a
  distância continua da `zone.home` e do mapa. `endereco_txt(g)`: «Rua, Bairro, Cidade - UF».
- `GET /api/cep?cep=`: o achado com `ok` e `endereco`; `{ok: false}` sem resposta ou CEP incompleto.
- A busca com IA: «perto do CEP X (rua, bairro, cidade - UF)» só com o guardado (`_cep_casa`, `rede=False`: a busca não
  espera a BrasilAPI) e o `endereco` das lojas de `lojas.adicionar` (`{categoria, nome, site?, cep?, endereco?}`).
- CorrerIA: `economia_cep` (o endereço do CEP mandado). 1.113.0 (privacidade): o CEP e o endereço da casa nunca saem por
  uma ferramenta: sem `cep`, o `_ferr_cep` pede o CEP (antes devolvia o da casa) e o da casa mandado não vem marcado; o
  `economia_opcoes` devolve `tem_cep` (sem o número) e o `cep` do `economia_mudar_opcoes` responde «CEP da casa trocado»,
  com a BrasilAPI só conferindo. A tela continua com o endereço (`/api/cep` e `/api/versoes`, só pelo ingress). Teste:
  `test_cep.CasaNaoSai` (todas as ferramentas de leitura, com e sem argumentos). Os argumentos do carro do Roteiro respondem que ele saiu.
- A página: `enderecoCep(cep, cb)` (o `CEP_END` na memória; no exemplo, um endereço inventado), o `#cepEnd` embaixo do CEP
  de Configurações › Casa (`pintaCepCasa`, também no `input`) e, em Mais › Lojas, o `#novaLojaCep` que preenche o
  `#novaLojaEnd` (`dataset.doCep`: só o vazio ou o que o CEP anterior pôs). Testes: `test_cep`, `ec_cep`.

### A foto do consumível na Reposição (1.109.0)

O dono, em Mais › Reposição: "Se tem a foto você mostra aqui?". O EconomIA não guarda foto de produto (nem da lista, nem do
código de barras, nem das ofertas); os remédios do CronologIA não têm foto. Do InventarIA 1.179.2: o `/api/integracao/consumiveis`
diz `foto: true` no consumível com foto, e `GET /api/integracao/consumiveis/<id>/foto` (com a chave, só leitura) dá a miniatura
da capa (a de `thumbs/`, JPEG). O `consumiveis_inventario` passa o id como `foto` em cada item do `/api/reposicao/fontes`; o
`foto_inventario(id)` pede a miniatura, confere o JPEG (até 600 KB) e guarda em `/data/fotos-rep/<id>.jpg` por um dia (sem
resposta, a guardada, mesmo velha; o 404 apaga a guardada; as sem pedido há 30 dias saem). A página pede
`/api/reposicao/foto?id=` (404 com a chave **Consumíveis do InventarIA** desligada): o navegador nunca fala com o InventarIA.
Na linha (`pintaRepLista`, `repFotos`), o `img.rep-foto` à esquerda, como a `.thumb` do InventarIA (56 px; 48 px até 480 px;
cantos de 6 px; 14 px e 12 px até o nome), com o `data-rep` (o toque abre o Editar); a que não carrega sai da linha e fica em
`REP_FOTO_FALHOU`. Sem foto, a linha fica como era. Testes: `test_rep_foto`, `ec_rep_foto`.

### A busca de cada item, a fila e o parecido (1.109.0)

O dono: "não deixa eu buscar mais de um ao mesmo tempo, e daí enquanto buscava um cliquei no outro e daí os dois pararam de
buscar"; "já tem busca em andamento". A causa: uma busca só para tudo (`BUSCA["rodando"]`), o segundo pedido voltava com
`ja_rodando` e a página guardava um `buscaItem` só. Agora o servidor tem a fila (`pedir_busca`, `_anda_fila`): a busca de tudo
e o Comparar de cada oferta entram em `FILA`; os itens, em `BUSCA_ITENS` (`fila`, `buscando`, `pronto` ou `erro`, com a
mensagem), juntados até `MAX_FOCADA` na vez deles. Uma por vez, a mais antiga primeiro; nada é recusado (o `/api/buscar-itens`
devolve o estado de cada item; o `/api/buscar` e o `/api/comparar`, `fila`). Cada busca guarda a sua vez (`BUSCA["vez"]`) e
só solta a dela (`_solta`); a que passa do tempo (`BUSCA_TEMPO`: 30 min a de tudo, 6 min as outras) solta a vez sozinha
(`busca_ocupada`), e o item que estava buscando vira erro. O `/api/busca` (`estado_busca`) diz a fila, os itens, as ofertas
do Comparar (`comparando`: a que roda e as da fila) e a de tudo (`tudo`: `buscando` ou `fila`). Na página, `BUSCA_IT` (o estado
de cada item, pelo nome) e `COMPARANDO` (de cada oferta): o card diz **Na fila** ou **Buscando…**, o erro fica só nele
(`.i-erro`), o toque de novo só diz o andamento, e o item que termina mostra o preço sem esperar os da fila. O Buscar ofertas
gira só com a busca de tudo. O CorrerIA (`buscar_agora`) usa a mesma fila.

O dono: "clico em buscar e não acha nada, não acha um lava louça em pó? coisa errada né?". O diagnóstico ao vivo (as duas
lojas com busca no site, um lava-louças em pó de marca conhecida): as duas responderam e acharam; 4 de 5 jeitos de escrever
tinham preço nas duas. O que caía era o tipo escrito de outro jeito que a loja ("sabão em pó para lava-louças" contra
"Detergente em Pó para Lava-Louças"): uma loja não devolveu nada, a outra devolveu os produtos certos e o casamento recusou
todos (a primeira palavra não batia). O `busca_direta` do Buscar item (`relaxar`), quando nada casa pelo nome, procura cada vez
mais solto (`termos_relaxados`: sem o tamanho e a embalagem; a marca e o tipo; só o tipo) e casa pelo `casa_solto` (a marca,
as restrições e as palavras menos a primeira); o achado assim fica em `/data/parecidos.json` por loja (`guarda_parecidos`; o
achado pelo nome tira a marca), vem no `/api/estado` (`parecidos`) e o card diz **Parecido**. Não ensina o código de barras nem
a seção. Fora do Buscar item (a busca de tudo, o Comparar) não relaxa: seriam centenas de pedidos a mais. E o «não achei» só
quando alguma loja respondeu: o `http_json`, o `http_post_json` e o `baixar` contam as respostas (`RESPOSTAS`); sem nenhuma, o
item fica com o erro `NAO_RESPONDERAM`. Testes: `test_fila_busca`, `ec_cob_busca_itens`.

### O Novo item, o Mover itens e a Preparação (1.109.0)

O dono: "botão de codigo de barras eu clico ele aparece, clico de novo ele some, porque colar mensagem não é a mesma coisa?" e
"pode tirar o LER COM IA, já que no adicionar já tem a opção que inclusive abre errada, só de abrir novo item já mostra o
digitalizar". O `#textoBtn` marca com o `aria-expanded` (o visual do `.ler-tile[aria-expanded="true"]`, como o Histórico e o
Código de barras); `painelAberto` e `fechaPaineis` fazem um de cada vez; o popstate da janela, com uma caixa aberta, fecha só
ela e volta a entrada da janela (`JN_PULA` e `history.forward`, como no «Salvar as mudanças?»); o `abreItemJn` abre com tudo
fechado (menos na volta do Falar, `ADD_FALA`). Saíram o `#fotoFechar` (a caixa das fotos sai com a última foto) e o
`[data-acao="ler"]` do alto. O Onde comprar e a Lista do Novo item (`#novoSetorEsc`, `#novoListaEsc`, com o valor em
`#novoSetor` e `#novoLista` escondidos) e o Mover para e o Todos do Mover itens são `.seg.escolhas`: 50 px, numa grade até a
borda do campo (`auto-fit`, no mínimo 6,5em), o escolhido cheio na cor do app, sem o ✓; o Todos, sozinho no campo, vai de borda
a borda. O select do Onde comprar no pé do cartão do item continua (não cabe em botões no meio cartão). Na Preparação do Roteiro,
o `.rot-listas` perdia para o `.rot-ctrl > .group` e a Lista ia para a linha do Paradas: agora a linha dela. Testes:
`ec_quadrinhos`, `ec_escolhas`.

### O Escolher a marca (1.110.0)

O dono: "quero comprar leite, mas não sei qual marca ainda, quero clicar e que ele busque os leites para vender, e traga as
marcas disponíveis, daí eu escolho qual eu gostei e ele traz de volta para a lista"; "Na verdade o Buscar item já poderia
entender e abrir para a marca ao invés de ter outro botão"; "E também que essa tela que você vai virar da marca mostre os
odiados e amados"; "como conseguir integrar tipo eu escrevo leite, o sistema sugerir que eu tenho um produto "amo" ou que eu
selecionei um produto "odiado""; e "Sim" (marcar ali mesmo).

**O item sem marca** (`item_generico(nome, cfg)`): de 1 a 3 `palavras_busca`; nenhuma palavra é marca (as `palavras` das linhas
«Marcas ·» da lista pronta que nenhuma linha sem marca usa, ou uma marca do `vocab()["marcas"]` que não é palavra de item comum
nem `eh_tipo`) e nenhuma sequência de 2 ou 3 palavras está no `vocab()["marcas"]` ("campo verde"); o item não tem código de
barras (`eans_da_lista`); e não é a granel: uma linha igual do Hortifrúti, do Açougue ou das Frutas e verduras da lista
pronta, ou o começo de 2 ou mais delas ("Banana"; o "Feijão-verde" sozinho não tira o "Feijão"); da Padaria, só se nenhuma
linha de marca começa por ele ("Pão francês" sai, "Pão de forma" fica). `_lista_pronta_marcas` lê o `itens_comuns.txt` uma
vez (pelo caminho do `ITENS_ARQ`).

**A busca**: a página manda `POST /api/marcas {item, so_generico: true}` no `buscarItem` (o antigo virou `buscaPreco`; os
Similares e a Conversa usam ele); com marca, `{generico: false}` e a busca de sempre; sem resposta (servidor antigo, sem
conexão), também. Sem marca, `pedir_marcas` põe `{"tipo": "marcas"}` na `FILA` (o `_anda_fila` chama `buscar_marcas`, 6 min
no `BUSCA_TEMPO`), a não ser que haja uma busca fresca (`MARCAS_FRESCAS`, 6 h) ou ela já esteja na fila. `marcas_nas_lojas`
usa o mesmo laço das lojas do CEP da busca direta (`_diretas_do_cep`) e o mesmo casamento (`alternativas`, `busca_vtex` com 40
produtos, `casa_lista`, `filtra_secao`; sem nada, `relaxa_vtex` e `parecido`), e guarda todos os produtos que casam, não só o
mais barato: o mesmo produto em várias lojas é uma linha (o EAN ou o `norm` do nome), com o menor preço, a loja, as lojas
(preço, link, categoria, site), `quantidade`, `unidade` e `por_unidade` (o `PACOTE`, "6x1L" e "kit", fica sem) e a foto (o
`busca_vtex` agora devolve `marca` e `foto`, o `imageUrl` do item). Ordem: a unidade da maioria primeiro, do menor preço por
unidade. Fica em `/data/marcas.json` (`guarda_marcas`, as `MARCAS_GUARDADAS` mais recentes). «Não achei» só com alguma loja
respondendo; sem nenhuma, `NAO_RESPONDERAM`; sem loja no CEP, o aviso de Mais › Lojas. O erro fica em `MARCAS_ERRO` (o tempo
do `ITEM_GUARDA`). O `mostraBusca` trata a `marcas` como a `itens` (o erro fica na janela).

**O que a janela lê**: `GET /api/marcas?item=` (`marcas_do_item`): `{item, estado (fila, buscando, erro, pronto ou ""), msg,
gostos (o amar e o odiar ligados: `gostos_ligados`), em, parecido, lojas, linhas}`; cada linha ganha `amado` (`_amado_em`: as
palavras do amado no nome e na marca; o amado que é só o nome do item não conta) ou `odiado` (`odiado_em`), e a ordem é amados,
o resto (até `MARCAS_LINHAS`), odiados. Os odiados aparecem só aqui (a exceção ao `sem_odiados`). A foto vem por
`GET /api/marcas/foto?id=` (`foto_marca`): só o endereço que a loja deu na busca guardada, a VTEX na de 120 px, JPEG, PNG ou
WebP conferidos pelos primeiros bytes, até 400 KB, guardada só na memória (`FOTOS_MARCA`, 80): o EconomIA não guarda foto de
produto no disco, e a CSP (`img-src 'self'`) não deixa o navegador falar com a loja. `POST /api/marcas/escolher {item, chave}`
(`escolher_marca`): os preços da linha, em cada loja, vão para o `ofertas.json` com o nome do produto (`montar_item`,
`normalizar`, `mesclar_resultado`) e o EAN para o `casados.json`; a página troca o nome do item como o Trocar por este do
similar (o nome de antes para o Histórico, `SELL_DESFAZ` e o `toastDesfazer`) e põe o `ean`.

**O Amar e o Odiar**: `POST /api/gostos {nome, tipo, gosto, porque?, at?, by?}` (`marcar_gosto`) manda ao InventarIA
`POST /api/integracao/gostos` com a chave do `share/inventario/integracao.json` (o `url` e o `ip_url`, como o `foto_inventario`),
só o nome, o tipo e o gosto (`porque`, `at` e `by` só no Desfazer, o que o InventarIA devolveu em `antes`). 409 com os
Consumíveis desligados ou o InventarIA sem a rota (404: «Atualize o InventarIA»); 400 e 409 de lá passam a mensagem; o resto,
502. Gravou, `_aplica_gosto` muda os gostos guardados (`GOSTOS`) na hora: a janela (que lê de novo e se reordena), a dica do
Novo item (o `GOSTOS_PG` da página vem na resposta) e o coração dos itens (`recarrega`). A página: `marcaGosto`, `postGosto`,
`toastGosto` (o `#gostoDesfazer`). `_gostos_limpos` lê também os `amados` de fora do inventário (`{tipo, nome, porque?}`).

**A dica do Novo item**: `lerGostosPg` (o `/api/gostos`, que agora diz `ligados`; de novo depois de 1 minuto), `dicaGosto` (250 ms
depois da última tecla; `gostoBate`: as palavras escritas dentro do nome, a última pela metade, ou o nome inteiro dentro do
que se escreveu, sem o plural) no `#addGosto`: até 2 amados (`[data-usar-gosto]` põe o nome no campo) e o primeiro odiado, na
cor `--warn`. Nunca impede o Adicionar.

**O CorrerIA**: `escolher_marca {produto}` (`_ferr_marcas`, só leitura): sem busca fresca, começa uma e diz para perguntar de
novo em 1 minuto; pronta, as 12 primeiras linhas com o preço, a loja, o preço por litro, «Vocês amam» e «Vocês não gostam».
Testes: `test_marcas` (e o `InventarioGostos` de mentira), `ec_marcas`; o `ec_resumida`, o `ec_cob_busca_itens` e o
`ec_cob_lojas2` foram para o `buscaPreco` (o «Arroz 5 kg» é sem marca).

### O que o Buscar item conta como o item (1.110.0)

`casa_lista` e `casa_solto` terminam em `_sem_outros`: o produto em que o tipo do item aparece numa forma composta de
`COMPOSTOS` ("leite de colonia", "doce de leite"), só se a pessoa não escreveu essa forma, sai; a forma geral ("<tipo> de
<x>", "<x> de <tipo>", achada por `_composto` na primeira vez que o tipo aparece) sai quando os achados do tipo sozinho são
2 ou mais e não menos que os compostos; o produto com uma palavra de `COSMETICOS` (no nome ou na seção da VTEX) sai do item
sem nenhuma palavra de `PESSOAL`. A busca solta exige `palavras_tipo(item)`: as do `tipo_nucleo` (o nome até a forma de
`FORMA_TIPO`, ou a primeira palavra) ou, com "para <uso>" depois da forma, a forma e o uso.

Preço à parte: `juntar_item` anota em `dest["a_parte"]` ("tamanho") o preço de uma entrada sem base, ou de outra medida,
quando o item tem base; o `mesclar_resultado` guarda esse "tamanho" na próxima busca e a loja buscada de novo com tamanho
sai dele. `item_ofertas` junta o "kit" de `fora_do_comum` e só manda o `a_parte` quando sobra algum preço comparável. Na
página, `precosDe` deixa de fora o `a_parte` e põe o parecido (`PARECIDOS`) depois; tudo o que o cartão calcula sai dela.

### O que a simulação achou (1.110.2)

A simulação (`tests/simulacao`, ~5 mil cenários sem internet, com o `falhas_conhecidas.json` do que ainda falta) mostrou:
`_sem_outros` confere `COSMETICOS` só no nome (o `casa_lista` e o `casa_solto` recebem `nomes`, os nomes sem a marca e a seção
da VTEX); `_composto` só tira o "<x> de <tipo>"; `_so_negada` recusa a palavra do item que só vem depois de "sem" ou "zero";
`cabeca_bate` aceita o tipo logo depois de outro tipo quando `_familia` diz (a seção da loja fala do item, ou o `antes_de` dos
nomes vistos mostra que o item costuma vir assim) ou, na `busca_direta`, com `segunda=True`, e depois a busca tira esses
produtos quando outra loja tem o item com o tipo na frente (`tipo_na_frente`). A `busca_direta` deixa a busca solta para
depois do laço das lojas: `categoria_do_item` (o setor escolhido; a seção de bicho ou de saúde na metade ou mais dos achados;
as lojas que mais acharam) decide onde ela roda, e `sem_secao_de_fora` (também no `filtra_secao`) tira a seção de bicho do
item que não é de pet shop e a de saúde, numa loja de outra categoria, do item que não é de farmácia. `tipo_nucleo` guarda
o "<tipo> de <x>"; a busca solta tenta ainda a primeira palavra, e o `casa_solto` recusa o "<tipo> de <outro tipo>"
(`_outro_de`) e a outra variedade que os nomes vistos conhecem (`_outro_subtipo`). `tamanho_nome` tira antes o Leve e Pague
(`LEVE_PAGUE`, `PAGUE_TAM`), lê o "Fardo/Pack N <tamanho>" (`CONTA_ANTES`), a palavra da caixa logo antes de quantos
(`CAIXA_ANTES`) e o peso do pacote (`PACOTE_ANTES`). `aprende_nomes` zera `stats` e `assoc` quando entram nomes (o
`associadas` dava KeyError e a loja sumia); `juntar_item` larga a entrada de outra medida; `dados_lista` deixa o `a_parte`
fora do mais barato e da economia; `fora_do_comum` usa `qtd_ok` (o `numero` arredonda 3,5 g para zero).

O `buscar_itens` grava em `/data/procurados.json` (`PROCURADOS`, 60 itens) o que `_procurou` anotou na `busca_direta`,
na `busca_shopee` e na `busca_aliexpress` (achou, nada, falhou) e o estado da IA no online (ok, falhou, desligada,
sem_online e, da 1.153.0, `pela_api`, com todas as marcadas pela API, e `nenhuma`, sem loja marcada). Com a IA a caminho, ele junta antes o que os sites acharam e põe "online" na mensagem do item, que continua
"buscando" (a página recarrega nessa hora e mostra «Buscando online…»).

### O Avaliar (1.111.0)

`pedir_avaliacao(produto, atual, de_novo)` (o `POST /api/avaliar`) devolve a guardada (200) ou põe a busca numa thread
(202, `AVALIANDO[chave] = buscando`); a página lê o `GET /api/avaliar?produto=&atual=` a cada 2,5 s
(`estado_avaliacao`: buscando, pronto, erro ou novo; com a guardada e um erro novo, pronto com o `erro`). A chave é o
produto normalizado e, nos Similares e no Comparar tamanhos, o item de agora (`chave_avaliacao`), porque o veredito
muda. `avaliar_agora` chama a IA com o uso `avaliar` (a de pesquisar, se for uma tarefa de IA) e as
`instrucoes_avaliar`; `{"erro": "sem_busca"}` vira o `sem_busca()`, texto solto vira erro. `limpa_avaliacao` só deixa o
que tem link (`url_ok`): as fontes (a nota de 0 a 5; "de" 10 vira 5; `_qtd_avaliacoes` lê "1.250 avaliações"), a média
pesada pelo número de avaliações, até 3 prós, 3 contras e 3 alertas, e o veredito (o `comparado` só com o item de agora;
sem link próprio, o da primeira fonte). Sem fonte, pró, contra nem alerta: `nada`. Fica em `/data/avaliacoes.json`
(`AVALIACOES`, 30 dias, as 300 mais novas). A ferramenta `avaliar_produto` do CorrerIA espera a IA (sem a thread) e
some sem a IA (`FERR_DA_CHAVE`).

### As armadilhas da simulação (1.112.2)

Os 5 maiores padrões das falhas conhecidas «armadilha» e o «macarrão de sêmola» da rodada ao vivo. `_composto` tira o
"<x> de|para|com|sem|sabor|em <tipo>" sempre (`LIGA_ANTES`), menos o corte e a embalagem (`PORCAO`) e a forma (`FORMA_PALAVRAS`:
"Detergente em Pó para Lava-Louças"; o tipo que é a forma com o resto do item depois: "pó lava louças"); a ordem conta (o "escrito" só quando a pessoa pôs o x antes do tipo). `_sem_outros`
chama `_outra_coisa`: a palavra derivada (o tipo com mais de uma letra a mais que não é plural nem "-dor": "cafeteira"; o
"-ão" sem o o: "pimenta"), o hífen nos nomes brutos (`casa_lista` manda os textos quando não tem `nomes`: a Shopee) que o item
não cita, menos a marca, e `_qualificado`. Esta usa `_formas_do_tipo(w)`: dos nomes vistos que começam por w, quantos são o
tipo sem "de|em <x>" logo depois nem "para" (`plano`) e quantos têm cada forma. "<tipo> para <x>" com x de `PARA_OUTRO` sai
com a forma conhecida (3 ou mais), em minoria (até o `plano` e menos da metade); no item de uma palavra, "<tipo> [forma]
de|em <x>" sai com a forma conhecida abaixo do `plano` e de 40%. Abaixo do dobro do `plano` é "empate": a `busca_direta` tira
(`qualificado_demais`, numa `poda`) quando outra loja tem o item sem isso e guarda `SIMPLES_ACHADOS`, que a `busca_shopee`,
logo depois, confere. Na busca solta, `_outro_especifico` recusa o produto sem nenhuma palavra do item depois do tipo que
traz outra ("de <y>" ou "<tipo> <y>"), quando os nomes vistos conhecem as duas formas (`_visto`, 3 ou mais) e y não tem a raiz
de uma palavra do item ("dental" e "dentes"). No `casa_lista`, o `_outro_subtipo` também vale, com a variedade do item de 4
letras ou mais e `_variedade_outra` (a variedade do produto quase nunca vem com a do item nos nomes vistos: "instantâneo" e
"espaguete", não "UHT" e "integral").

### Os Gráficos e o Relatório (1.112.0)

`graficos.py` é puro (sem o servidor): `dados(pagos, precos_dia, gastos, rep_itens, compras, hoje, comb, lista,
hora_de_repor, para_repor=…)` faz as contas (`comparacoes`, `pago_acima`, `economia`, `gasto`, `reposicao`, `combustivel`), os blocos
(`blocos`: id, título, pergunta, sinal, frase, o `vazio` (o que falta), desenho, legenda) e o `resumo`. `para_tela(d, larg,
cheia)` desenha o SVG (`svg`, com `var(--accent)` e `var(--deal)`, as cores do tema) na largura do cartão da página (1.144.0:
a letra fica com 12 px em qualquer tela), `gerar_pdf` faz o PDF pelo `pdf.py` (A4, o cartão do
app, os números, os blocos, os itens com `itens=True`, a marca da CorrerIA Code no pé) e `indicadores(d, com_graficos)` o
JSON do CorrerIA (com `graficos`, as séries em poucas linhas; menos de 6 KB).

No servidor, `dados_graficos(cfg, of, hoje)` lê `pagos.json`, `precos_dia.json` (o `_anotar_precos` guarda agora a média
das lojas como terceiro valor do dia, só com mais de uma loja e sem as à parte), `gastos.json` (`gastos_ler`; sem o
arquivo, começa dos preços pagos), as compras da lista e do histórico, a Reposição (`itens_reposicao`, a hora de repor
sem os que já estão na lista) e, com `postos_on`, `combustivel_mes.json`. `gasto_registrar(data, loja, total, fonte,
produto)` é chamado pelo `comprei` e pelo Quanto pagou? (`item`, ou `compra` para o total de vários) e pela nota lida pelo CorrerIA (`nota`; a mesma nota não soma duas vezes, o
mesmo item no mesmo dia e loja fica com o último preço); `comb_mes_registrar` pela busca da ANP (a leitura com mais
postos fica; outra cidade começa de novo). As rotas: `GET /api/graficos?larg=&cheia=` (o `para_tela`) e `GET /api/relatorio.pdf?itens=1&cor=%23RRGGBB&tinta=%23RRGGBB`
(`Content-Disposition: attachment`). A ferramenta `indicadores` não marca o uso sem `graficos: true`.

Na página, `carregaGraficos` busca `api/graficos` ao abrir Mais › Gráficos ou Relatório; enquanto carrega, o que está à
vista fica com a classe `lendo` (opacidade, com atraso de 0,15 s, sem animação com o movimento reduzido) e `aria-busy`.

## 1.114.0, a oferta é o item (a IA do EconomIA)

O dono, na rodada de melhorias («pode fazer o 1, 2, 3, 4, 5, 6»; o 2). As ferramentas do CorrerIA casavam a oferta com o
item pelas letras (`all(w in norm(produto))`): «ovo» no «Ovomaltine», «leite» no «Leite condensado», «arroz» na «Farinha de
arroz», e o número ficava de fora («Arroz 5 kg» no de 1 kg).

- `ofertas_do_item(item, ofertas)` → `(mesmas, outras)`: a regra do Buscar item (`casa_lista(..., traduzir=False)`: o tipo
  na frente, `palavra_bate`, os `COMPOSTOS` e o «<x> de <item>» do `_sem_outros`), sobre o `termo_da_oferta` (o nome sem o
  « · tamanho»), com o outro número das palavras curtas (`_outro_numero`: «ovo» ↔ «ovos», «pão» ↔ «pães», como alternativas
  do «ou»). Com tamanho no nome do item (`tamanho_nome`), a oferta de outro tamanho ou de outra medida (`tamanho_da_oferta`,
  `mesmo_tamanho`) vai para `outras`; a sem tamanho e a por quilo (`unidade`) contam. Usam: `ofertas_da_lista` (o sensor e o
  `economia_promocoes`), `_ferr_preco` (sem tamanho na pergunta, o do item da lista: «arroz» → «arroz 5 kg») e
  `_ferr_ofertas` (a `busca`; sem nada, a palavra inteira no nome pelo `_chave_nome`, com o aviso «Nenhuma é … mesmo»,
  menos para uma marca do vocabulário).
- `_ofertas_vivas` tira a oferta com `valido_ate` antes de hoje, como os cupons.
- O tamanho e o preço por medida: `tam_txt` («500 g», «1,6 kg»), `por_medida_txt` («R$ 4,98 por kg»; nada com 1 da medida),
  `_bases_da_lista` (o `base` de cada item do `ofertas.json`). `_linha_oferta` põe o tamanho (ou «por kg», com `unidade`);
  `_linha_precos` (o `economia_preco`) põe, em cada loja, o preço por medida, o dia do `vistos[rede].em` quando não é o da
  busca e o porquê do à parte (`A_PARTE_TXT`); o `_ferr_lista` põe o tamanho de sempre e o preço por medida do mais barato,
  e os outros sem o à parte. O dia: `_quando_busca` («da busca de 12/12/2026», o `gerado_em`).
- `_indice_na_lista`: depois do igual e da palavra inteira, `_parecidos_na_lista` (sem o plural e o acento, `_singular` e
  `_chave_nome`; depois um erro de digitação por palavra, `_palavra_quase`: 4 letras ou mais, a primeira igual, 1 erro, 2 a
  partir de 8 letras, pelo `_distancia`). Mais de um: `ErroAmbiguo` (um `ErroFerramenta` com os `candidatos`), que o
  `_ferr_preco` mostra item por item.
- As perguntas de teste: `tests/ia/perguntas.json` (25, com as ferramentas esperadas, os argumentos-chave, o que é errado e
  o `nao_deve`), conferidas pelo `tests/ia/test_perguntas.py` (as ferramentas existem e os argumentos valem pelo esquema; a
  casa de teste responde). `tests/ia/rodar.py` pergunta à IA do Home Assistant de verdade (`ECONOMIA_HA_URL` e
  `ECONOMIA_HA_TOKEN`, só no ambiente), roda as de leitura numa casa de teste (`montar_casa`) e dá a nota; à mão, nunca no CI.
- A simulação: a categoria `oferta` do `tests/simulacao/test_cenarios.py` (`c_oferta`) passa as armadilhas, os cosméticos,
  o de outro tipo e os outros tamanhos de cada item do `itens.json` pelo `ofertas_do_item`.

## 1.115.0, o gasto por tipo de loja no indicadores

O dono, na rodada de melhorias («pode fazer o 1, 2, 3, 4, 5, 6»; o 4, mais dados para o CorrerIA): o `mensal` do
`indicadores` só tinha o `gasto_mes`, e o «Orçamento × realizado» do CorrerIA lê `mercado` e `farmacia`.

- `graficos.gasto(gastos, hoje, tipo_da_loja=None)`: cada mês ganha `tipos` ({mercado, farmacia, petshop}: o gasto de cada
  tipo, com a mesma regra do total: a nota vale pelo todo do dia na loja). A loja sem tipo e o gasto sem loja ficam só no
  total. `graficos.dados(..., tipo_da_loja=None)` passa adiante; `indicadores` põe no `mensal` os `TIPOS_GASTO` com valor.
- `tipo_da_loja(cfg, of)` (server.py) devolve a função: primeiro as lojas do `redes_acompanhadas` (a categoria pelo
  `TIPO_DA_CAT`; o mercado da região, `regional`, é mercado; a online e o marketplace, nenhum), pelo nome igual ou um dentro
  do outro (o nome só de palavras gerais, «Mercado», não vira o «Mercado Livre»); depois o `mkt_id` (nenhum) e as palavras do
  `PALAVRAS_DA_LOJA`. O `dados_graficos` passa `tipo_da_loja=tipo_da_loja(cfg, of)`.
- Os testes: `test_graficos.GastoPorTipo` e `test_graficos.Servidor.test_o_tipo_da_loja` /
  `test_o_gasto_por_tipo_no_indicadores`.

## 1.116.0, Comparar pelo sentido (embeddings do Gemini)

O dono, na rodada de melhorias, pediu os embeddings do Gemini para casar a oferta com o item, e depois: «o correria seja a
central dessa configuração e que os outros apps possam também ser configurados para o Gemini próprio».

- `sentido.py` (só biblioteca padrão, sem nada do app: pode virar arquivo igual): `pelo_gemini(textos, chave)` (POST
  `…/v1beta/models/<MODELO>:batchEmbedContents`, `x-goog-api-key`, `taskType` SEMANTIC_SIMILARITY, `outputDimensionality`
  768, até `LOTE` = 100 textos; `SENTIDO_GEMINI` no ambiente troca o endereço nos testes), `pelo_correria(textos, central,
  chave, app)` («Embeddings pelo CorrerIA v1»: POST `<url><rota>` e, de reserva, o `ip_url`, com `Authorization: Bearer` a
  chave do `share/economia/correria.json` e `X-App: economia`; `{"textos", "tipo"}` → `{"modelo", "dim", "vetores"}`; 401 e
  403, 429 com `espera`, 503 com `erro`), `ErroSentido` (`codigo`, `espera`), `Cache` (`/data/sentido.json`, 600, o
  sha256 do modelo, da dimensão e do texto normalizado → float16 em base64, as 4.000 mais novas) e `vetores(textos, pedir,
  cache, modelo)`. `MODELO` = gemini-embedding-001 (o estável; o models.list não foi conferido sem uma chave).
- No servidor: `CENTRAL_ARQ` (`share/correria/central.json`), `sentido_modo(cfg)` (o `cfg["sentido"]`: correria, chave
  ou desligado; sem escolha, o CorrerIA quando o central.json tem os embeddings e a integração com o CorrerIA está ligada),
  `sentido_estado` (para a tela), `sentido_vetores` (do cache e da rede; o 429 para os pedidos pelo `espera`; erro → None,
  com o motivo no `_SENTIDO["erro"]` e no registro), `_sentido_pedido` (cada pedido no Uso da IA, o tipo `sentido`),
  `_sentido_de(cfg)` (None com tudo desligado: nada roda), `testar_sentido`, `_gemini_tela` (só o fim da chave).
- A regra (`_pelo_sentido`, no `ofertas_do_item`): os candidatos passam pelo barato (a palavra do tipo inteira no nome, ou
  as letras já batendo; a oferta vencida já saiu e o tamanho continua à parte); `SENTIDO_ACEITA` (0,86) ou mais, com
  `SENTIDO_MARGEM` (0,04) sobre o outro item da lista mais parecido, é o item; abaixo de `SENTIDO_RECUSA` (0,70), não é;
  no meio, as letras. `_melhor_pelo_sentido` desempata no `_indice_na_lista` com a mesma certeza e folga; sem ela, o
  `ErroAmbiguo` de sempre. Os limites são conservadores e ainda não foram medidos na API de verdade:
  `tests/ia/embeddings.py` (à mão, `GEMINI_API_KEY` no ambiente) mostra o cosseno dos pares inventados e sugere os valores.
- Rotas: o `GET /api/integracoes` traz `gemini` (`tem_chave`, `final`) e `sentido`; o `PUT` aceita `{"gemini": {"key"}}`
  (ou null) e `{"sentido": "correria" | "chave" | "desligado"}`; o `POST /api/integracoes/testar` aceita `gemini` e
  `sentido`. Na tela, o cartão fica depois do Google Places (`pintaSentido`, as escolhas no `.seg.temas`; os passos,
  `#geComo`, abertos sem a chave). Testes: `test_sentido.py` (vetores e servidores falsos) e `e2e/ec_sentido.py`.

## 1.117.0, de carro pelo Routes do Google

- A mesma chave do Google Places (`google_chave()`); sem ela, nada roda. `rotas_lojas(cfg, of)`: a ida da casa (`casa()`)
  a cada loja acompanhada com o lugar no mapa (`_lojas_com_lugar`, a última de cada rede, como o `LOJA` da página), num
  `computeRouteMatrix` (`ROTAS_MATRIZ`; `OFERTAS_ROTAS_MATRIZ` nos testes) só com as que faltam ou passaram de
  `ROTAS_DIAS` (30). `rota_roteiro(cfg, of, ids)`: `computeRoutes` (`ROTAS_ROTA`) da casa à casa pelas lojas, com
  `optimizeWaypointOrder` (até 25), guardado por 30 dias pela lista ordenada das lojas (as 40 mais novas).
- `/data/rotas.json` (600): `{"casa": resumo, "lojas": {rede: {m, s, em}}, "roteiros": {...}}`; o resumo é o sha256 da casa
  (16 letras): outra casa apaga tudo. Nem a casa nem as lojas vão para o registro.
- Erros (`_routes_post`): 401 e 403 viram o `ROTAS_RECUSA` (a linha na tela: «ative também a Routes API e inclua na
  restrição da chave») e `ROTAS_PAUSA` (uma hora) sem pedir; o resto fica só no registro. Sempre a linha reta de volta.
  `_testar_rotas`, no `testar_google`, pede uma vez (zera a pausa) e só fala quando respondeu ou recusou.
- Rotas: `GET /api/rotas` (`{ligado, lojas: {rede: {km, min}}, erro}`) e `POST /api/rotas/roteiro {"ids"}`. Página:
  `carregaRotas` (ao abrir, depois de cada busca e do Testar), `ROTAS` no `distLoja` e na linha da parada (`carroTxt`),
  `ordemGoogle` (um pedido por conjunto de lojas), a linha `cmp-km` do `blocoComparar` e o `#gComo` e `#gRotasSt` no
  cartão do Google Places. A ferramenta `roteiro` do CorrerIA ganhou as linhas «De carro…» e «a melhor ordem».
- O custo da viagem ficou de fora: o consumo do carro saiu no 1.109.0 (o dono: «pode tirar por hora») e o app não sabe os
  km por litro; o Roteiro mostra só os km e o tempo. Testes: `test_rotas.py` e `e2e/ec_rotas.py`, com o Routes falso.
- Conserto do 1.116.0: a escolha do Comparar pelo sentido, gravada pelo `PUT /api/integracoes`, entra no diário
  (`{"tipo": "cfg", "chave", "valor"}`, que o `aplicar_diario` põe de volta) e no `normaliza` da página (`sentido`): sem
  isso, o Salvar seguinte da página a tirava ou dava o conflito de outro aparelho.

## 1.118.0, «Esse preço está bom?» (o Gemini com a busca do Google)

- `busca_web.py` (sem nada do app, como o `sentido.py`, de onde vem o `ErroSentido`): `pelo_gemini(pergunta, instrucoes,
  chave)` (`generateContent` do `MODELO` gemini-2.5-flash com `tools: [{"google_search": {}}]`; as fontes do
  `groundingMetadata.groundingChunks`; `BUSCA_GEMINI` troca o endereço nos testes) e `pelo_correria(...)` («Buscar pelo
  CorrerIA v1»: o `buscar` do `central.json`, POST `{"pergunta", "instrucoes", "formato": "json"}` → `{"texto", "dados"?,
  "fontes", "modelo"}`; 401 e 403, 429 com `espera`, 503 com `erro`). `dados_do_texto` tira o JSON do texto (com a busca, o
  Gemini não aceita pedir JSON puro).
- No servidor: `preco_bom_modo` (o `cfg["preco_bom"]`; sem escolha, o CorrerIA quando o `central.json` tem o `buscar`),
  `preco_bom_estado`, `_hist_do_produto` (o `precos_dia.json` dos últimos `PRECO_BOM_HIST_DIAS`, pela regra do
  `ofertas_do_item`, então outro tamanho não entra), `faixa_web` (`/data/preco_bom.json`, 600, `PRECO_BOM_DIAS` = 7, as
  `PRECO_BOM_MAX` mais novas; o 429 espera; cada pedido no Uso da IA, o tipo `preco_bom`) e `preco_bom` (a referência é a
  mediana daqui com `PRECO_BOM_HIST_MIN` dias ou mais; senão, o típico da web; `PRECO_BOM_BARATO` 0,92 e `PRECO_BOM_CARO`
  1,08). A pergunta leva só o produto e o tamanho (`_tam_do_produto`).
- Rotas: `POST /api/preco-bom` (`{"id"}` de uma oferta, com o tamanho dela, ou `{"produto", "preco", "tamanho"?}`); o
  `GET` e o `PUT /api/integracoes` com o `preco_bom` (no diário, como o `sentido`). A ferramenta `preco_bom` só aparece com
  ela ligada (`recursos()["preco_bom"]`, `FERR_DA_CHAVE`). Na página, o cartão `#pbModo` (`pintaPrecoBom`), o botão
  `data-act="precobom"` na oferta e o `blocoPrecoBom`. Testes: `test_preco_bom.py` e `e2e/ec_preco_bom.py`.

## 1.119.0, o Claude e o Gemini pelo CorrerIA nas caixas da IA

O dono: «tem que ter como configurar os dois [Claude e Gemini] e em todos os apps… lá nas caixas de seleção das IAs»; «só no
correria». O contrato é a «Central do CorrerIA (v1)» do `CONTRATO.md` do CorrerIA.

- `economia/app/central_ia.py`: o mesmo arquivo do GerencIA (byte a byte; nada do app nele): `IAS` (os ids
  `correria.claude` e `correria.gemini` e os nomes da família), `ler`, `opcoes`, `anexos` (até 5, 20 MB, fotos e PDFs, em
  base64), `gerar` (POST `<url><gerar.rota>` com `Authorization: Bearer <a chave do correria.json daqui>` e `X-App:
  economia`; o `ip_url` só quando o `url` não atende, nunca depois de um tempo esgotado) e o `Erro` com o `codigo` (`gone`,
  `cota`, `central_negou`, `central_recusou`, `central_fora`, `formato`, `invalid_format`) e os textos dos apps em Node.
- No servidor: `correria_pronta(cfg)` (a opção CorrerIA ligada e o `share/economia/correria.json` gravado) e
  `ia_centrais(cfg)` (`central_ia.opcoes(CENTRAL_ARQ)`; desligada, nada, nem o arquivo é lido). O `GET /api/ias` ganha
  `centrais` (só quando há; também no 502 do Home Assistant fora). `ia_conversa()` e a de fotos aceitam os dois ids; a de
  pesquisar nunca (`ia_escolhida("busca")` e `ia_da_conversa(web=True)`: um id do CorrerIA vira vazio, a padrão do Home
  Assistant), porque por lá a IA não busca na web. `testar_ia("fotos")` com um deles só confere o `central.json`.
- O caminho único: `chamar_ai_task(nome, instrucoes, anexos=None, uso, arquivos=(), prefixo)`. Os arquivos `[(bytes,
  mime)]` vão pela pasta de mídia (`_anexos_media`, o nome começando pelo `prefixo`: `lista-<job>`, `encarte`, `folheto`,
  `nota`; `ErroMidia` com o `MIDIA_FORA`; apagados no fim) para a tarefa de IA, ou em base64 para a central
  (`_pela_central`). `_chamar_ai_task` é o único lugar com o `ai_task/generate_data` e o `central_ia.gerar(`;
  `_resposta_ia` lê a resposta igual nos dois. A escolhida que saiu é um `ErroCentral` («O Claude pelo CorrerIA não está
  mais disponível: …»), nunca outra IA; o 429 é um `ErroCotaCentral` (um `ErroCota`: a busca para como numa cota).
  `ia_com_arquivos`, `ler_lista`, `ler_encarte_fotos`, o encarte do site e `ler_nota_correria` passam os arquivos.
- Uso da IA: `registra_uso(..., gasto)` com `{entrada, saida, custo_usd}` (os tokens de verdade no lugar da estimativa) e o
  `custo_usd` no dia e na chamada; `uso_resumo` soma o `custo_usd` em hoje, semana e mês.
- Na página: `IA_CENTRAL` (os nomes «Claude pelo CorrerIA» e «Gemini pelo CorrerIA», também os do Uso da IA), `ehCentral`,
  `centralSaiu` e `usd`. O `pintaIA` põe as `centrais` em `#iaConversa` e `#iaFotos`; a de pesquisar vazia diz «Padrão do
  Home Assistant» com a de conversar pelo CorrerIA. A escolhida que saiu fica na caixa só com o nome (o «(não encontrada)»
  cortava a 390 px nos apps em Node) e o porquê vai no `#iaMotivo`, o primeiro do quadro das IAs. Ligar ou desligar o
  CorrerIA lê as IAs de novo depois de gravar. No Uso da IA, o custo na linha da chamada e a nota «Claude e Gemini pelo
  CorrerIA: …» (sem a do Claude Console ou do Google AI Studio por eles).
- Testes: `tests/test_central_ia.py` (o CorrerIA de mentira em 127.0.0.1:0; o módulo, as caixas, cada caminho com
  arquivos, a escolhida que saiu, os erros, o Uso da IA, a rota e o caminho único) e `tests/e2e/ec_central.py` (as caixas,
  a escolhida que cabe fechada a 390 px, a Conversa e o Uso da IA, o arquivo que some e a opção desligada).

## 1.120.0, as ofertas e os preços pelo sentido

- O `_pelo_sentido` (a regra do 1.116.0: `SENTIDO_ACEITA` com `SENTIDO_MARGEM` aceita, abaixo de `SENTIDO_RECUSA` recusa, o
  meio fica com as letras) passa a valer em todo lugar que casa uma oferta ou um preço com o item: `_casa_busca(nome, res,
  vet, rivais, segunda)` nos três casamentos do `busca_direta` (o nome da loja, o núcleo e o corrigido), o `_ferr_ofertas`
  e o `_ferr_preco` (com os itens da lista de rivais) e o `_hist_do_produto(produto, vet)` do `preco_bom`. O que o sentido
  não decide fica como as letras disseram (`out = list(bate)`: o «parecido» da busca também).
- Sem nada ligado, `_sentido_de(cfg)` é None: nenhum pedido. O cache (`/data/sentido.json`) e a espera do 429
  (`_SENTIDO["espera_ate"]`) são os do `sentido_vetores`.
- Cenários: `tests/simulacao/test_cenarios.py` roda sem internet, então pelas letras (o caminho de quem não liga nada). As
  51 falhas da categoria `oferta` ficam: 42 armadilhas e cosméticos (a palavra do item inteira no nome, a outra muda o
  produto) e 9 do mesmo produto com outro nome são limite das letras; o porquê vai no `falhas_conhecidas.json` (`LIMITES`,
  `_limite`). O sentido é conferido com vetores falsos no `tests/test_sentido.py` (`Caminhos`).

## 1.121.0, o Uso da IA, o Falar, o F3 e os «Como…» das chaves no padrão do CorrerIA

- `pintaUso`: o `details.uso-ult` é o último do cartão (depois do `#usoProv`, que some sem nota); o resumo tem a seta e o
  relógio do CorrerIA (`.ult-ic`; só a primeira gira com o `[open]`), e o `pintaUso` troca só o texto
  («Últimos pedidos (n)», o número só com pedidos). As IAs em uso são as do `ia_escolhida` do servidor (`conversa`; `fotos`
  e `busca` em branco são a de conversar): todas pelo CorrerIA (`ehCentral`), só a nota do CorrerIA (as do mês e da semana
  não contam); senão, as de cada provedor das IAs em uso e das usadas no mês e na semana. Sem nota, nada (T5). O `USO_RES`,
  os quadros, as barras e a legenda dizem «pedido» e «recusado pelo limite».
- `.uso-ult` e `.ml-como` (o `#gComo`, o `#geComo` e o `#mlComo`): o resumo do `.uso-ult` do CorrerIA (inline-flex, 6 px,
  600, a cor do app), com `margin-top: -6px` para o texto ficar a um vão do cartão (14 px) do que vem em cima e, por último
  no cartão, `margin-bottom: -6px`.
- `abreFala`: a janela ganha o `.falar` (o `abreJanela` tira de novo), e no computador (1000 px ou mais) `.janela.falar`
  tem até 440 px; no celular, como antes.
- F3: um `keydown` depois do do Esc fecha a Conversa pelo `fechaChat` (o mesmo do X) quando ela está aberta e nada está por
  cima (`#janela`, `#sairJn`, o selectsheet); o `teclas.js` (igual em todos os apps) abre e, com o `#chat` aberto (uma das
  `janelas` dele), deixa a tecla passar.
- `#usoCorpo` (`.uso`, um bloco: as distâncias são as do CorrerIA, não o vão de 14 px do `.panel`): `#usoTiles`, `#usoChart`
  e os dias, `#usoCap`, `#usoTiposT` (`.uso-sec`: 16 px acima, 8 abaixo, 600, o ícone de 16 px) e `#usoTipos` (etiquetas em
  flex-wrap), `#usoCusto` (`custoUso`), `#usoProv` (`.uso-nota`: 10 px acima, 4 entre duas) e o `details.uso-ult` (10 px
  acima). O `custoUso` só aparece com custo (`custo_usd` de hoje, da semana ou do mês): o título com a carteira, três
  `.uso-tile.din` (o `.v` de 20 px em `nowrap`; abaixo de US$ 0,01, «US$ 0» e o `.s` «menos de 1 centavo») e a
  `.uso-custo` do `mes.custo_tipos` (grid: o nome e o valor numa linha, os tokens embaixo; `border-top`, 8 px, 14 px).
- `registra_uso`: com custo, `custo_tipos[tipo] = {usd, tokens}` no dia; o `soma` do `uso_resumo` junta os `custo_tipos`
  dos dias (hoje, semana e mês).
- Gemini sem a chave própria: `MODOS_GEMINI = ("correria", "desligado")`; `_motivo_central(cfg, central)` dá o que fazer
  (`LIGAR_CORRERIA_AQUI`, `LIGAR_NO_CORRERIA`) ou ""; o `sentido_estado` e o `preco_bom_estado` dão `escolha`, `modo`,
  `correria: {ok, msg}` e `erro`; o «chave» de antes vale como sem escolha. `erro_gemini_tela(e)` põe o `ErroSentido` na
  tela (429 com a espera, 401, 403 e 503, o resto). `gemini_migrar()` no `main()`: o «chave» vira «correria» ou
  «desligado» (no diário) e a chave sai do `segredos.json`. O PUT `/api/integracoes` aceita só os `MODOS_GEMINI`; o
  GET e o PUT não têm mais `gemini`; o testar só tem `sentido` (`testar_sentido()`, «Pronto para comparar.»).
- Página: `#sentOn` e `#pbOn` (a chave da família), `pintaGemini(sw, txt, s, frase)` (sem a central, `disabled` e a
  frase com o motivo, `.motivo`), `mudaGemini(campo, on)` (PUT e pinta as duas), `recarregaGemini()` depois de ligar ou
  desligar o CorrerIA, e o `testaSentido` ao ligar o sentido.
- O Adicionar: `#adicionarTop` e `#tabAdd` dizem sempre «Adicionar»; a tela do Mais troca só o `aria-label`
  («Adicionar: nova reposição») e o `title` («Nova reposição»).
- `#maisPe b .ia` na cor do `.brand span` (`--accent`).
- Textos: `MIDIA_FORA`, `SEM_SHARE`, `NAO_E_BACKUP`, `NAO_E_EXPORTAR`, `DANIFICADO`, `SEM_ACESSO_HA` no servidor; o
  `VOZ_COMO` troca o motivo do `voz.py` (igual ao do GerencIA) quando o Home Assistant não tem fala para texto; a recusa
  da IA do Home Assistant vai para o registro com o código e o corpo. Na página, a planilha do Importar até 5 MB (o
  pedido em base64 cabe nos 8 MB do `_corpo`) e o porquê do Testar no meu celular numa `.op-porque` embaixo do botão.

## 1.122.0, a Ordem dos cartões nos Gráficos e o mês dos preços no custo

- `graficos.py`: `GRAF_CARTOES` (`pago_acima`, `economia`, `gasto`, `reposicao`, `combustivel`, a ordem do `blocos`),
  `cartoes_graficos(lista)` (só os ids que existem, sem repetir), `ordem_graficos(salva)` (a guardada primeiro e os que
  faltam no fim: um gráfico novo entra no fim, ligado), `cartoes_a_mostrar(cfg)` (sem os `graficos_ocultos`) e
  `ordem_para_guardar(lista)` (a ordem de sempre vira `[]`). Um gráfico novo entra no `GRAF_CARTOES` e no `CARTOES` da página.
- 1.151.0, o Relatório com a ordem dele (o dono: «RELATORIOS DEIXAR TER ORDEM DOS CARTÕES EM TODOS OS APPS»): `REL_CARTOES`
  (`numeros`, os gráficos e `itens`) e `CARTOES` (`{tela: cartões}`); as funções acima recebem a tela ou os cartões dela
  (`cartoes_a_mostrar(cfg, "relatorio")`), e o `gerar_pdf(…, cartoes=)` desenha só esses, nessa ordem. O cabeçalho e a marca
  não são cartões. Um cartão com título logo embaixo do cabeçalho desce o que o quadro do ícone sobe, e a frase de um gráfico
  sem dados sai em até três linhas.
- `server.py`: `POST /api/graficos/ordem` `{graficos_ordem?, graficos_ocultos?, relatorio_ordem?, relatorio_ocultos?}` →
  `{ok, rev, <o que ficou>}` (`gravar_ordem_cartoes`): listas de até 50 (senão 400 «Pedido inválido.»), limpas pelo
  `graficos.py`, só essas chaves no `config.json`, no diário (`tipo: cfg`) e com o `_da_pagina`. O `FICA_NO_ZERO` guarda as
  quatro.
- Página (`painel.html`): `normaliza` com as quatro (`soCartoes(tela, lista)`); `pintaGraficos` e `pintaRelatorio` na
  ordem e sem os escondidos (`cartoesAMostrar(tela, config)`), com o `botaoOrdem` (`#grOrdem`, `#relOrdem`: `.ordem-fim`,
  `data-ordem`) no fim e o `.ordem-vazio` com todos escondidos; `abreOrdem(tela)` (a janela da família, `JN.ordem`),
  `cartoesDaTela(tela)` (os que ela tem agora: no Relatório, também o Resumo e, com o Mostrar itens, os Itens), `ordemCorpo`
  (as `.ord-linha` com o `.h-ic`, o `.ord-nome`, a `.grip[data-arrasta]` e o `.switch[data-mostrar]`; no pé, o `#ordVoltar`),
  `arrastaLinha` (pelo ponteiro; o `ARRASTANDO` segura o redesenho da janela até o soltar), `soltaCartao`, `mostraCartao`,
  `mudaOrdem` (muda na hora, grava em fila no `ORD_FILA`, com erro volta e avisa) e `pintaOrdemJn` (o foco fica na mesma
  chave).
- CSS: `#grCorpo` em coluna com o vão de 18 px; `.ordem-fim`, `.ordem-vazio`, `.ord-nota`, `.ord-lista`, `.ord-linha`
  (`.ord-off`, não o `.off`, que é o selo do desconto; `.arrastando`, `.abrindo`), `.ord-nome`, `.grip`
  (`touch-action: none`) e `.ghost.big.ord-voltar`.
- Uso da IA: o `central_ia.py` do OdisseIA 0.60.2 passa o `precos_de` (`20AA-MM`) do `uso` do CorrerIA 1.141.0; o
  `registra_uso` guarda no dia (`dias[d].precos_de`) e o `uso_resumo` põe em `mes.precos_de` o do último dia deste mês
  que trouxe um. A nota do custo usava o `mesDosPrecos(p)` («com os preços de novembro de 2026»; sem o mês, nada); na
  1.134.1 a nota saiu do `pintaUso` (o `#usoProv` só com as notas de onde ver o consumo) e o `mesDosPrecos` com ela. O
  `mes.precos_de` continua no `uso_resumo`. Também na 1.134.1: no `custoUso`, cada linha da lista do custo começa por
  «EconomIA: ». O task_name de cada pedido à IA é `tarefa_ia(tipo)`: «EconomIA: » e o nome claro do `TAREFAS_IA` (um
  por tipo, sem loja, clube nem categoria: o folheto, as capas e o post do Instagram são «Ler os encartes das lojas»; a
  busca de cada categoria é uma só). O CorrerIA agrupa o custo por esse nome. O `tipo_uso` faz o caminho de volta (outro
  nome conta como `busca`), e o `USO_TIPO` da página é igual ao `TAREFAS_IA` (`test_cada_tipo_tem_nome_na_tela`). O
  `test_toda_chamada_tem_um_nome_claro` lê o server.py: todo `chamar_ai_task`, `ia_com_arquivos` e `registra_uso` usa
  `tarefa_ia` com um tipo do mapa. Nos testes, o `responde_ia` do `ha_falso` aceita uma tupla (trecho do nome, trechos
  das instruções), para separar a categoria, a loja e o clube. A caixa **Para achar parecidos** virou **Para
  reconhecer o mesmo produto nas lojas e ofertas** (o nome do CorrerIA), com o aviso e a frase fora do Home Assistant.
- Testes: `tests/test_ordem_cartoes.py`, `tests/e2e/ec_ordem_cartoes.py` (com `PRINTS_REVISAO=<pasta>`, copia os prints
  da janela a 390 e 1280 px), `test_central_ia` e `ec_central`.

## 1.125.0, a IA de pesquisar pelo CorrerIA, o Achar parecidos no cartão da IA e a Reposição

- O `central_ia.py` do GerencIA 1.174.0 (o `pesquisar` do CorrerIA 1.138.0). `central_pesquisa(ent)` diz se a central
  escolhida pesquisa; o `ia_escolhida("busca")` aceita a central e, em branco, cai na de conversar só quando ela pesquisa;
  o `ia_da_conversa(web=True)` o mesmo. `_pela_central(..., pesquisar=uso in USOS_WEB)` (`USOS_WEB = ("busca", "avaliar")`).
  Sem o `pesquisar` no `central.json`, a escolhida é a que saiu (o `gone` do `central_ia.gerar`). O `como_busca` de uma
  central é «Tente de novo.» (não há o que ligar).
- Esse preço está bom?: o `busca_web.py`, o `central_buscar` e a escolha `cfg["preco_bom"]` saíram. O `faixa_web` pede pelo
  `chamar_ai_task("EconomIA: preço bom", ..., uso="busca")` (o JSON `{min, max, tipico, resumo, fontes}` e o
  `REGRA_SEM_BUSCA`); o `ErroBusca` vira o `_PRECO_BOM["erro"]` (o `ErroCota` espera 600 s); as fontes passam pelo
  `url_ok`, sem repetir, até 4. `preco_bom_modo(cfg)` é «ia» com o Usar IA; `preco_bom_estado` dá `{modo, erro}`. O PUT
  `/api/integracoes` não grava mais o `preco_bom`; o `gemini_migrar` só migra o `sentido`.
- Achar parecidos (na 1.134.1, Reconhecer o mesmo produto nas lojas e ofertas): `sentido_modo` é None também sem o Usar IA. Na página, o `#iaSentido` (Gemini pelo CorrerIA ou Nenhuma)
  e o `#sentSt` no `#iaDet`; `pintaSentido(j)` (sem a central, `disabled` e o motivo), `sentSt(msg, ok)` (sem texto, o
  `SENT_TXT`), o `change` grava `{sentido}` e testa (`testaSentido`); o Verificar de novo também. Saíram o `#iaGemini`, os
  cartões `h-sentido` e `h-precobom`, o `pintaGemini`, o `mudaGemini`, o `#sentOn` e o `#pbOn`. O `pintaPrecoBom` só liga o
  `PB_ON`; o Usar IA chama o `recarregaGemini`. O `pintaIA` lista as centrais com `pesquisar` na `#iaBusca`.
- O Testar no meu celular (`avisos`) é `.row-form.larga`: a regra dos 280 px à direita no computador pula o `.larga`.
- `.g-nums` em `auto-fit` (os quadrinhos do Agora na largura toda).
- Reposição: `repBotoes` põe o `.rep-d.rep-dapaga[data-rep-apaga]` (`IC_L.lixo`, vermelho; fica também abaixo de 380 px);
  `repApaga(x)` (o da janela e o da linha: o `SELL_DESFAZ` e o `toastDesfazer`). No computador, o `.rep-lista` em grid de
  duas colunas (28 px; a segunda linha sem o traço de cima). O item escolhido do InventarIA guarda `foto` (o id do
  consumível); `repFotoDe(r, fotos)` usa ele antes do nome. No `#repFonte`, a opção do consumível com foto tem o
  `data-foto`, e o `selectsheet.js` (igual nos 8) põe a `img.ss-foto` de 40 px na opção (a que não carrega sai).
- Mercado Livre: os passos do DevCenter (`developers.mercadolivre.com.br/devcenter`): o Refresh Token no lugar do
  offline_access, Negócios = Mercado Livre e Usuários = Leitura.
- Testes: `test_preco_bom.py` (o Home Assistant e o CorrerIA falsos), `test_central_ia.py`
  (`test_a_de_pesquisar_pelo_correria_so_quando_ele_pesquisa`, `test_a_pesquisa_vai_com_o_pesquisar`), `test_sentido.py`,
  `test_recursos.py`; `e2e/ec_preco_bom.py`, `ec_sentido.py`, `ec_integracoes.py`, `ec_mais.py`, `ec_avisos.py` e
  `ec_rep_foto.py` (duas colunas, o Apagar e a foto na opção).

## 1.139.0, a cor das pessoas no Quem recebe

- O dono: "igual fizemos nas cores dos comodos, também termos cores para as pessoas e pets e os botões se entenderem nessas
  cores em todos os apps". A cor mora no CronologIA, no `pessoas` (`[{nome, pet, cor}]`) do
  `share/cronologia/integracao.json` (`CRONOLOGIA_ARQ`; `OFERTAS_CRONOLOGIA` nos testes). O `economia/app/pessoas_cor.py`
  (o mesmo arquivo nos apps em Python da família) lê o campo (`ler`, de novo quando o arquivo muda; só os com nome e uma
  das 12 cores) e acha a pessoa pelo nome (`cor_de`: o inteiro sem acento nem maiúsculas; senão, o primeiro nome que só
  uma tem). O `pessoas_aviso` põe a `cor` em cada pessoa achada.
- Na página, o `quemRecebe` troca o `IC_PESSOA` pelo `.pdot` (10 px, `--c` com o `sw` do `CORES`) e põe o `.pcor`: marcada,
  o fundo com 18% da cor e a borda na cor, não na cor do app (o PADROES.md, «O tema prevalece»). Sem cor, como antes.
- Testes: `tests/test_pessoas_cor.py`, `test_pessoas_com_a_cor_da_cronologia` no `tests/test_avisos.py` e
  `tests/e2e/ec_pessoas_cor.py` (o pontinho, o fundo marcado na cor, a sem cor na cor do app, a régua contra a pessoa sem
  cor, a cor do app igual, 390 e 1280 px, escuro e claro).

## 1.144.0, a revisão final

O dono: "Tudo que é [bug] e padrão pode ajustar, somente novos recursos deixa de lado". Nada de recurso novo: o que falhava e o
que estava fora do padrão da família.

### Abrir, gravar e juntar

- **Abrir** (`carrega`, `chegou`, `telaCarga`): até o `/api/estado` chegar, a página só diz «Carregando…»; sem conexão, diz isso
  e tenta de novo sozinha. O exemplo só aparece fora do Home Assistant (`NO_HA`, o `/hassio_ingress/` do endereço). Um toque no
  **+** antes dos dados fica guardado (`TOQUE_CEDO`) e vale quando eles chegam. O `gostos_casa(ja=True)` do servidor não espera o
  InventarIA: devolve o que já leu, e a página pede os amados e os odiados depois (`recarrega(comp, calado)`).
- **Gravar**: a `BASE` é o config como o servidor o tem, e a `FILA` são as mudanças a caminho (`mandaConfig`, `tentaSalvar`). Sem
  conexão, a mudança fica na tela e no aparelho (`KEY_PEND`, `guardaPend`), com a linha «Sem conexão: 1 mudança por salvar.»
  (`pintaPorSalvar`), e vai quando a rede volta, também depois de fechar o app.
- **Juntar**: no 409, o `juntaTres(base, meu, deles)` junta as duas mudanças campo a campo; numa lista, cada coisa pela chave
  dela (`chavesLista`: o id, o produto, o nome). O que os dois mudaram na mesma coisa fica com o de quem gravou por último
  (`JUNTA_INTEIRO`: o que não se divide). O servidor continua respondendo 409.
- **O arquivo que estragou**: `ler_config` passa pelo `_abrir_config`; se o `config.json` existe e não abre, o `_voltar_versao`
  guarda uma cópia dele (`_guardar_ruim`) e põe no lugar a versão mais nova que abre (`/data/versoes`). Sem nenhuma, nada é
  gravado por cima: o `gravar_config` levanta `DadosNaoAbriram` (503), a não ser com `troca=True` (Restaurar, Importar, Começar do
  zero). O `dados` do `/api/estado` (`dados_aviso`) leva o que a tela conta (`pintaDados`, `#dadosAviso`, `#dadosNao`); o
  **Entendi** é o `POST /api/dados/entendi` (`esquecer_volta`, o `voltou.json`).
- **Os nomes**: `corta(t, n)` corta por letra inteira, e o `json_bytes` tira a metade de emoji que já estiver guardada. O `norm`
  (na página, no servidor e nos gráficos) de um nome só com emoji ou noutro alfabeto é o próprio nome em minúsculas: dois assim
  não são mais o mesmo item. O item renomeado na lista do Home Assistant é o mesmo item daqui (`renomear_item`; no diário,
  `{"tipo": "nome", "produto", "para"}`).

### A busca de preços

- **A loja que não responde** (`CONSULTA`, `MUDAS`, `DESISTE`, `zera_consulta` a cada busca): o `_consultou(item, loja,
  respondeu)` anota cada pergunta; com 3 erros seguidos, ou duas esperas estouradas (`_peso_erro`), a loja fica para a próxima
  busca (`_emudeceu`). O preço de antes só sai quando a loja dele respondeu pelo item (`_mudo` no `mesclar_resultado`), e a busca
  com a IA guarda o que não pôde conferir (`_o_que_fica`). Se nenhuma respondeu (`_ninguem_respondeu`), nada muda e o erro diz
  isso; senão, o `_aviso_mudas` diz quais. O `preco_produto` não guarda mais o erro como resposta.
- **O preço errado para baixo**: na VTEX, o `oferta_da_loja` fica com a oferta da própria loja (a que atende o CEP, o vendedor 1
  ou um com o nome dela), e não com a mais barata de quem vende no site. Abaixo de `PRECO_MINIMO` (R$ 0,10) não é preço. O
  `fora_do_comum(ent, ja, costume)` põe à parte também o `baixo` (menos de um terço dos outros e do preço de costume, os
  `precos_de_costume()` do histórico) e o `confira` (só dois preços de rua, muito diferentes, sem histórico). Os textos são o
  `A_PARTE_TXT` do servidor e o `PQ_A_PARTE` da página.
- **A cidade** é a do CEP de agora (`cidade_do_cep`, `cidade_da_casa`, `combustivel_cidade`), e não a da última leitura dos
  encartes.

### A tela

- **A cor do app** são duas: a cheia (`--accent`, os fundos, com `--on-accent` em cima) e a da letra (`--accent-text`, os textos,
  os ícones e os contornos), com o `--accent-soft` do marcado. As 12 cores têm a mesma tabela dos outros apps. O PDF recebe a
  cheia em `cor` e a da letra em `tinta`. O `selectsheet.js` lê a da letra pelo `window.__selectSheet.theme`.
- **Um desenho para cada papel**: os botões de ação (`.btn`, `.ghost.big`) têm uma regra só; as escolhas são `picks` com o ícone;
  as abas das Ofertas, das Lojas e das Configurações são `.mais-abas` (`marcaAbas`, `pontasDasAbas`). As janelas têm o respiro
  num lugar só (`.jn-corpo`).
- **Ações** que abrem embaixo: `botaoAcoes(cls, id, aberta)`, nas Ofertas (`OF_ACOES`) e nas Lojas (`LOJA_ACOES`).
- **Desfazer** (`mudaLista(fazer)`, `SELL_DESFAZ`, `SELL_DEPOIS`, `toastDesfazer`): volta só o que aquele toque mudou; o que outra
  pessoa pôs no meio fica.
- **Fechar e abrir**: só o toque no título conta (`aoAbrir`). O que nasce aberto não fica guardado como escolha da pessoa.
- **O Outro** (`ligaPrazo(id, c)`, `pintaPrazo`, `prazoTxt`, `PRAZOS`): as escolhas de tempo com os prontos e o **Outro**, com o
  número e a unidade. O servidor aceita de 0 a `CADA_MAX` (365) dias (`_cada`, `mudar_opcoes`). O Espaço para estoque guarda o
  id de antes (`ESTOQUE_ID`) ou o número com a unidade (`outroEstoque`).
- **O número do Agora** (`pedemAcao`, `pintaConta`): as linhas do Para repor (`repNoAgoraLista`) e do Acabando no InventarIA
  (`invAcabando`) que não estão em nenhuma lista para comprar (`vaiComprar`). No servidor, o `nomes_para_comprar` e o `_ferr_agora`
  fazem a mesma conta. O comprado nesta rodada de uma lista pronta não conta como «na lista» (`_nomes_na_lista`).
- **A busca que não acha nada**: `NADA_ACHADO` e `nadaAchado(campo)`, com o **Limpar** (`data-limpa-busca`). As listas de resultado
  têm o `data-resultados`, e o `teclas.js` anda nelas com a seta.
- **O desenho do item** é o da palavra que vem primeiro no nome (`iconeItem`, `ICONES_ITEM`).
- **A foto aberta** tem a entrada dela no histórico (`histFoto`, `abreFotoLb`, `fechaFotoLb`): o Voltar do celular fecha só a foto.
- **Ler com IA**: a quantidade lida vai num campo ao lado do nome (`qtdLida`, `qtdLinha`).
- **Exportar e Importar**: o JSON leva também o setor, o código de barras, as listas, o Histórico, a Reposição, os cupons, o perfil
  e a rotina; o `importa(dado)` junta tudo sem repetir, e o perfil só entra numa casa que não tem um.

### Os gráficos

- O `para_tela(d, larg, cheia)` desenha na largura do cartão (`larg`) e na da fileira inteira (`cheia`), que a página mede
  (`largGr`) e pede de novo quando a tela muda. A letra tem 12 px (`LETRA`) em qualquer tela; os meses e os números que não cabem
  saem de forma regular (`_meses_que_cabem`, `_numeros_que_cabem`), e a margem é a do maior número da escala (`_margem`). O
  número da linha é o valor dela (`no_eixo`). No computador, os cartões ficam em fileiras de dois (`blocoGr`).
- O `resumo(d)` conta o Para repor do Agora (`para_repor`). O sensor e o indicador do CorrerIA continuam com a `hora_de_repor`.
- Sem conexão, os Gráficos, o Relatório e os Combustíveis dizem o que houve, com o **Tentar de novo**, e carregam sozinhos quando
  a rede volta (`semResposta`, `tentaGraficos`, `tentaComb`).

### As mensagens de erro

- O texto do programa e o código do erro vão para o Registro; a tela diz o que houve e o que fazer. No servidor, as frases são
  constantes (`HA_MUDO`, `IA_MUDA`, `IA_COTA`…), o `com_motivo(frase, motivo)` manda o motivo ao Registro, o `ErroCota` leva o
  motivo dele, e o `_ha_falhou` escreve a mesma falha do Home Assistant uma vez só.
- Na página, o `lida(r, frase)` lê toda resposta do app. O `window.fetch` da página anota em `FORA` por que o último pedido não
  voltou: sem rede (`rede`), uma página no lugar da resposta (`app`: o app parado ou reiniciando, um 502 do Home Assistant) ou um
  401 (`sessao`). O `semHA()` diz a frase da família para cada um; o `semHA(true)`, só o começo, onde o **Tentar de novo** está ao
  lado. O aviso e a linha «por salvar» seguem o mesmo `FORA`.
- Os dados que não abriram, sem nenhuma versão boa: `/api/graficos` e `/api/relatorio.pdf` respondem 503 com o porquê
  (`respostaJson`), e o Baixar PDF fica apagado.
- A IA fora do ar (500, 503, 529, `UNAVAILABLE`, `overloaded`): o `ia_fora_do_ar` reconhece no texto do Home Assistant, e a frase é
  a `IA_FORA_DO_AR`; o pedido que o Home Assistant recusa é o `HA_RECUSOU`.
- `tests/test_textos.py` confere as frases combinadas para os 8 apps e que nenhum texto de exceção chega à tela.

### A instalação e o CorrerIA

- O `config.yaml` diz o Home Assistant mais velho em que o app funciona inteiro (`homeassistant: "2025.8.0"`), igual nos 8 e na
  Instalação do `README.md`.
- O `Dockerfile` diz a imagem de base (`ARG BUILD_FROM`), o `build.yaml` e o `armv7` saíram, como nos outros apps. A opção de IA da
  aba **Configuração** do Home Assistant saiu: o `opcao_ia_migrar()` passa a escolha para dentro do app, uma vez.
- As ferramentas recusam o argumento que não existe e dizem os que valem (`conferir_argumentos`). A `reposicao` marca o que já
  está no Para repor (`repor_no_agora`) e o que já está na lista, e termina com o que está acabando no InventarIA.

### A conferência

- As lojas abrem por todos os IPs conferidos, um de cada vez (`ips_conferidos`, `_ligar`); antes, só o primeiro do DNS, que numa casa
  sem IPv6 podia nunca responder.
- O valor do cupom cabe na largura dele (`--letras`, `cqi`); a lista das outras lojas (`.i-others`) cabe no cartão a 320 px.
- A resposta que se perde: o servidor gravou, a página não soube e manda de novo com a revisão de antes; o 409 e o `juntaTres` deixam
  cada coisa uma vez (`resposta_perdida`, no `ec_por_salvar`).

Testes novos: `tests/test_textos.py`, `ec_abertura`, `ec_por_salvar`, `ec_dados_estragados`, `ec_notebook` (de 1000 a 1199 px),
`ec_outro`, `ec_casa_escolhas`, `ec_nomes`, `ec_busca_nada` e `ec_janelas` (as 18 janelas em quatro larguras).

## 1.151.0, o Salvar sempre à vista, as distâncias, as Ofertas e as compras do CronologIA

- **O pé das janelas** (`.jn-corpo .jn-acoes`): `position: sticky`, com o fundo da janela, o respiro de cima numa sombra
  (`--pe-alto`) e a linha que só aparece com mais para baixo (`animation-timeline`); numa tela com menos de 420 px de altura, volta
  ao lugar dele. O pé é sempre o último da janela. Com uma janela aberta, o aviso (`.toast`) vai para o alto no celular. Confere
  o `tests/pe.py` (igual nos 8 apps), que o `ec_pe` usa em todas as janelas com botão embaixo.
- **Novidades da versão** (`carregaNovidades`, `versaoNova`, `negrito`): o `GET /api/novidades` ao abrir o Sobre, uma vez. O
  `novidades.py` é igual nos apps em Python, e o `Dockerfile` copia o `CHANGELOG.md` para a imagem.
- **As distâncias** (`#raio`, `#entregaKm`): a `ligaPrazo` com o `km` (uma casa decimal, com vírgula ou ponto; `faixa(un)` diz o
  menor e o maior). A da casa vai de 1 a 30 km (`PRAZO_MAX.km`; o `mudar_opcoes` tem a mesma faixa), e a dos mercados que entregam,
  da distância da casa até 50. No servidor, o `_km_txt` escreve o número com vírgula.
- **Ordenar por** (`ui.ofOrdem`, `ordenaOf`, `pintaOfOrdem`): `voce` (a `nota` de sempre), `desconto` (o empate vai para o mais
  barato) e `preco`; com menos de duas ofertas na tela, a linha sai (o `pintaDeals`). **Só o que está na lista** (`ui.ofSoLista`,
  `soLista`).
- **Está na sua lista** (`naLista`, `pedeDaLista`): quem diz é o servidor, pelo `POST /api/ofertas/da-lista`, com a regra do Buscar
  item (`ofertas_do_item`), a mesma do `binary_sensor.economia_oferta` e do `economia_promocoes`. Antes, a página só via a oferta com
  as mesmas três primeiras palavras do item; essa conta vale até a resposta chegar. O `ofertas_na_lista` guarda a conta de cada
  item (`_NA_LISTA`) enquanto as ofertas forem as mesmas: 60 itens contra 900 ofertas levam uns 2 s, e um item novo, só o dele.
- **Compras pelos outros apps**: `COMPRAS_APPS` diz o nome, a chave do `repor` e a opção de cada um; `compras_quem(headers)` lê o
  `X-App`, e o `compras_de` do `integracao.json` leva os que estão ligados. O `gravar_config` chama o `integracao_conferir`, que
  grava o arquivo de novo quando isso muda (até a 1.150.1, ligar a opção na tela só valia depois de reiniciar o app).

Testes novos: `test_ofertas_da_lista`, `test_backup_sozinho`, `test_novidades`, `ec_pe` e `ec_ofertas_lista`.

## 1.152.0, o Comprar agora, o Quanto pagou?, o Mandar a lista e o item que baixou de preço

- **Comprar agora** (`abreCompra`, `cliqueCompra`, `arrumaCompra`, `terminaCompra`; a janela `.janela.compra`, no celular a tela toda):
  os itens da parada vêm do `ROT` (o plano que o Roteiro mostra), com os sem preço do mesmo tipo de loja no fim. O que está marcado
  fica em `ui.compras['<loja>|<lista>']` por `COMPRA_MS` (12 horas desde o último toque): o botão vira Continuar a compra
  (`botaoCompra`), e a compra de uma loja que saiu das paradas aparece no alto (`comprasSoltas`). A linha marcada só desce 450 ms
  depois do último toque, para um segundo toque no mesmo lugar não marcar a de baixo. O Terminar chama o `compraHoje` (o mesmo do
  Comprei hoje e do Selecionar), e o `SELL_JUNTO` devolve a compra marcada no Desfazer.
- **A tela acesa** (`telaAcesa`): o Wake Lock; sem ele (o app aberto em http) ou recusado, um vídeo mudo de um `canvas`
  (`.tela-acesa`), que o navegador trata como vídeo na tela. O navegador solta a trava quando o app sai da tela: o
  `visibilitychange` pede de novo.
- **O Roteiro sem o que já foi comprado** (`faltaComprar`): numa lista pronta, o que não está marcado nela; sem as listas, o que não
  foi comprado hoje. 1.153.0: a ferramenta `roteiro` do CorrerIA e a Conversa, também (`totais_por_loja(cfg, of, so_falta=True)` e
  `falta_comprar`); o sensor da melhor loja segue com a lista toda.
- **Quanto pagou?** (`abrePago`, `salvaPago`, o `#toastMais` do `mostraDesfazer`): `POST /api/pago {data, loja, itens: [{produto, preco,
  qtd}], total}` → `{ok, id}` (o `pago_guardar`). De um item, o preço de cada um vai para o `pagos.json`, e o preço vezes a quantidade,
  para o gasto do dia; de uma compra, o `total` entra uma vez no gasto (a fonte `compra`), e o preço de cada item, só quando o total
  é o da lista. `{desfazer: id}` tira o que entrou e põe de volta o que foi trocado (`pago_desfazer`; as 30 últimas, em `PAGO_FEITOS`).
  Sem conexão, o pedido fica em `KEY_PAGO` e vai pelo `mandaPagos`.
- **`comprei` do CorrerIA**: `outros` (os outros itens da mesma compra) e `total_pago`. Os nomes são achados antes de anotar o primeiro:
  um que não está na lista recusa o pedido inteiro. 1.153.0, o preço de um item só (`_preco_do_comprei`): `preco_pago` é o total (o
  valor da linha da nota), `preco_cada`, o de uma unidade, e `quantidade`, quantas vieram (ou os quilos; sem ela, a do item na
  lista). O `pagos.json` guarda sempre o preço de uma, e o gasto, o total: o CorrerIA de antes, que só manda o `preco_pago`, segue
  valendo.
- **O comprado das listas prontas** (`marca_comprado`): a compra de hoje anotada pelo `comprei`, marcada na lista do Home Assistant
  (`_sincronizar_lista`) ou juntada pelo diário marca o item em todas as listas prontas dele; na tela, o `compraHoje(its, lo)` marca
  na lista aberta e, sem o `lo` (o Comprei da Conversa), em todas. O contrário é o `reabre_item`: o item reaberto na lista do Home
  Assistant volta a faltar, e a compra de hoje que veio de lá (`de_la`, no arquivo da sincronização) sai; a anotada aqui fica.
- **Mandar a lista** (`textoDaLista`, `mandaLista`, `copiaTexto`): as paradas do Roteiro recomendado para a lista toda, também com ele no
  Acabando. O `navigator.share` só no celular; fechado sem escolher (`AbortError`), nada. Sem o `navigator.clipboard` (em http), copia
  por um campo fora da vista.
- **Item da lista baixou de preço** (`avisar_o_que_baixou`, no fim do `buscar` que deu certo; `baixou_aviso`, `baixou_para`): o
  `abaixo_da_media(cfg, of)` compara o melhor preço da busca com a média do `precos_dia.json` (`BAIXOU_PCT` 5%, `BAIXOU_DIAS` 3 dias).
  O `baixou.json` lembra o preço avisado: o mesmo ou um maior não avisa de novo; o que voltou ao normal e baixou outra vez, só 7 dias
  depois (`BAIXOU_DE_NOVO`), porque uma loja que falha uma busca faz isso. O aviso que o Home Assistant recusa vai na busca seguinte.
- **As cores do limite** (`.api-cota`): o verde é o `--ok`, com a cor de cada tema, e o número, na `--font-display`; o `test_cores_do_tema.py`
  faz a conta do contraste e confere que toda variável usada no CSS existe.
- **O aviso que chega sozinho** (`toastSozinho`: «Ofertas atualizadas», a mudança de outro aparelho) não passa por cima de um aviso com
  botões. Nos testes de tela, a espera de um aviso é o `ouve_avisos` antes do toque e o `avisou` depois (`base_e2e.py`).

Testes novos: `test_quanto_pagou`, `test_cores_do_tema`, `ec_quanto_pagou`, `ec_compra` e `ec_manda_lista`; o `ec_pe` mede as duas
janelas novas.

## 1.153.0, o Mais fontes de preço, o dia de cada preço e o Reclame Aqui

- **Mais fontes de preço** (`#h-fontes`): as sete integrações de preço num cartão só, uma linha para cada (`.agrupar.fonte`, com o
  `data-fonte`), e os mesmos campos de antes dentro (`.fonte-c`). O cartão tem o `data-inicio-fechado`: a chave dele no
  `economia.fechadas` quer dizer que a pessoa abriu. `pintaFontes` escreve o estado ao lado do nome (`FONTE_CHAVE`, `fonteLigada`;
  «Com erro» com a chave recusada; nada enquanto a leitura não vem). `ordenaFontes` põe as ligadas no alto só ao ler as chaves e com
  todas as linhas fechadas, para nada mudar de lugar debaixo do dedo. Na busca das Configurações, `buscaFontes` abre o cartão só com
  as linhas achadas (`FONTE_ACHADA`, e a classe `buscando`), e a única achada já vem aberta. A linha do Mercado Livre
  (`data-fonte="ml"`) só aparece com o `ml.app_id` guardado.
- **Salvar as chaves** do Brave, do Google e do Instagram passa pelo `gravaChave`, que confere a resposta do servidor. O aviso da
  leitura sem conexão, com o Tentar de novo, fica no alto do cartão (`#fontesSt`).
- **Preço pela API**, nas Lojas: `pela_api()` diz os marketplaces com a chave e a opção ligadas (vai no `/api/estado`), e a chave que
  entrou ou saiu agora vale pelo `INTEG`. `comoPreco` lê o teste de preço guardado com o que está ligado agora: o que veio da IA ou da
  API passa a vir de quem está ligada, ou de lugar nenhum.
- **O dia de cada preço** (EC-R44): `vistoEm` (na página) e `vistos_antes` (no servidor) comparam o `vistos` do preço com a última
  busca, a de todos ou a só do item, com 1 hora de folga para a que passa da meia-noite. `anota_mudas`, no fim de cada busca, conta as
  lojas perguntadas que não responderam por nenhum item; com mais de uma loja e nenhuma resposta de lugar nenhum, foi a internet da
  casa, e não conta. `sem_resposta` diz as com duas seguidas ou mais, e `voltou_a_responder` tira a que o teste de preço achou.
- **Reclame Aqui** (EC-R46): `reclame_aqui(nome, link)` procura no SerpApi (`engine=reclameaqui`, `tab=companies`) primeiro pelo
  site da loja, depois pelo nome. `_dominio_da_loja` só confia no link quando é da própria loja (`SITES_DE_OUTROS`), e
  `_empresa_certa` pede o mesmo site ou o nome igual sem outra empresa parecida. Na página, o `comparar_precos` marca as lojas da
  internet (`online`), e o toque chama o `abreReclame`.
- **Ferramentas do CorrerIA**: `reclame_aqui` (só com a chave do SerpApi, no `recursos`); a `lista` diz «visto em 21/12», e a
  `lojas`, «sem resposta desde 20/12».

Testes novos: `test_visto`, `test_reclame`, `test_gs1` (com o `gs1.test.mjs`), `ec_fontes`, `ec_visto`, `ec_ml_serpapi` e `ec_reclame`.
O `abrir_fontes` do `base_e2e.py` abre o cartão e as linhas pedidas.

## 1.156.0, o Site novo

- **De onde vem a data**: o registro público do endereço (RDAP), sem chave: `{RDAP_BR}/domain/<domínio>` no .br e
  `{RDAP_COM}/<com ou net>/v1/domain/<domínio>` nos outros dois; o dia é o do evento `registration`. O 404, a resposta sem esse evento e
  outro final são «não dá para saber» (`desde: null`). `_site_pergunta` faz a chamada; o 403 e o 429 param aquele registro por 6 horas
  (ou o `Retry-After`, até 24), e qualquer outro erro deixa para 10 minutos depois. Só o domínio vai para fora.
- **Qual é o site**: `site_do_link`, o domínio do link da oferta. O de um buscador, de um marketplace (`SITES_DE_OUTROS`) ou de uma
  plataforma de lojas (`PLATAFORMAS`: a data é a dela, e uma loja de ontem pareceria antiga) não serve. `loja_desde(nome, link)`, da
  janela, tenta ainda o do marketplace com esse nome.
- **Quando pergunta**: nunca ao abrir a tela. No fim do Buscar ofertas (até 6 sites, `SITES_LOTE`), do Buscar item (só os dele) e do
  Comparar preço (os achados), e o resto no laço do servidor, 3 por minuto (`sites_na_hora`), fora de uma busca. O guardado do site antigo vale
  um ano; o do novo e o que não se sabe, 30 dias; o vencido continua valendo quando o registro não responde.
- **A marca** é posta na leitura (`marca_sites_novos`, no começo do `sem_odiados`), só nas redes `onli-`: no item, o preço vai para o
  `a_parte` como `novo`, com o dia em `sites_novos`, e o `fora_do_comum` é refeito sem ele, porque perto de um preço falso o certo parecia
  um kit. O histórico do dia (`_anotar_precos`), gravado antes de se saber a data, troca o preço do site novo pelo menor dos outros.
- **Na página**: `chipNovo(desde)`; `aParteDe` (também com os outros tamanhos), `opcoesTamanho` (só entram na escolha que a pessoa já fez),
  `ordenaOf` (sempre por último), `pintaResumo` (nunca o Destaque) e `blocoComparar` (depois dos outros, nunca o mais barato). A janela
  (`abreReclame`) abre com ou sem a chave do SerpApi; quando ela descobre um site novo, o estado é lido de novo.
- **Fora da tela**: o `economia_promocoes` e o `binary_sensor.economia_oferta` não trazem essas ofertas, porque lá não há a etiqueta.

Testes: `test_site_novo`, `ec_site_novo` e `ec_reclame`.

## 1.157.0, De graça na Farmácia Popular

- **A lista** é a do Ministério da Saúde, em PDF, com o produto, a indicação e o código de barras de cada um. A de outubro de 2026
  (atualizada em 16/10/2026) está em `economia/app/farmacia_popular.json`: o mês e, por remédio, o nome, para que serve e os códigos. Dos 657
  códigos do PDF, 656 entraram; o 5000456095373 tem o dígito final errado na própria lista, e a câmera nunca o leria.
- **Trocar a lista**: baixe a mais nova na página do programa (`www.gov.br/saude/pt-br/composicao/sectics/farmacia-popular`, a pasta do ano) e
  rode `python3 -I tools/farmacia_popular.py lista.pdf` (precisa do `pdftotext`). Ele só grava quando entendeu a tabela inteira, e diz quantos
  códigos entraram e saíram. Uma indicação nova para o programa com o nome dela, para conferir e pôr em `INDICACOES`.
- **A conferência** (`farmacia_popular.confere(nome, codigo)`): com o código de barras, ele decide. Sem ele, o nome precisa ter todos os
  princípios ativos e exatamente as mesmas doses (`_doses`: mg, mcg e g na mesma conta, «250/25 mg», a vírgula e o ponto). Não casam: a
  concentração que não dá para comparar («20 mg/2 ml», «0,5%»), outro sal (`_SAL`), outro princípio ativo junto (`_OUTRO`, pelo fim do nome), a
  insulina que não é a humana, o manipulado e o de bicho (`_FORA`).
- **Onde aparece**: `de_graca_da_casa(cfg)` confere os itens da lista e da Reposição (o código da lista ou do Histórico vale para o item da
  Reposição com o mesmo nome; o setor pet shop fica fora), e `de_graca_ofertas(of)`, as ofertas pelo nome. Na página, `FP`, `chipGratis` (as
  linhas curtas: a lista resumida, o Selecionar, a Reposição e a compra no mercado), `linhaGratis` (o cartão, o Para repor e a oferta, com o
  O que levar) e `htmlGratis` (a janela e o Editar reposição). Na Conversa e no CorrerIA, `de_graca_txt`.
- **Sem chave nas Opções**: é uma informação calculada no app, sem rede, sem IA e sem aviso no celular, como o «visto em» e o Site novo.

Testes: `test_farmacia_popular` e `ec_farmacia_popular`.
