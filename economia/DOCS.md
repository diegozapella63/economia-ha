# EconomIA

Cupons, ofertas e a sua lista de compras nas farmácias, mercados e pet shops perto de casa, numa página só dentro do Home Assistant.

## Antes de começar

O EconomIA usa a IA do próprio Home Assistant (Anthropic Claude, OpenAI, Google Gemini...). Escolha a IA de cada uso em **Mais › Configurações › Integrações › IA** e toque em **Verificar de novo** para testar: **Para conversar** (a Conversa; "Padrão do Home Assistant" usa a tarefa de IA preferida de lá), **Para ler fotos e PDFs** e **Para pesquisar na internet** (a busca das ofertas). A de fotos e a de pesquisar começam **Igual à de conversar**. Assim uma IA mais barata conversa e uma mais caprichada lê as fotos e pesquisa. A chave **Usar IA**, no mesmo lugar, desliga tudo o que usa IA (leitura de fotos e mensagens, cupons e encartes por print, Falar e Conversa), para todos os aparelhos. O **Buscar** continua, só com o que não gasta IA.

- **Para pesquisar na internet** (a busca das ofertas), a IA precisa de busca na web:
  - **Anthropic**: marque **Enable web search** na engrenagem da tarefa de IA escolhida (a do assistente de conversa não vale para ela). O **Maximum web searches** é o limite de buscas por resposta: quando acaba no meio, a IA traz o que já achou, e o resto vem na próxima busca. Se a IA responder que não buscou, o EconomIA faz o teste rápido do **Verificar de novo**: com a busca na web funcionando, pergunta de novo uma vez e, sem resposta outra vez, segue com as outras lojas (aquele grupo fica com o resultado anterior); sem ela, para com o aviso.
  - **Google Gemini**: a Pesquisa Google só funciona num **assistente de conversa**. Nas opções do Google Generative AI, crie ou ajuste um assistente com "Controlar o Home Assistant" em nenhum e **Enable Google Search tool** ligado, e escolha esse assistente.
- **Para ler fotos e PDFs**, escolha uma tarefa de IA que aceite imagens (Google AI Task e Anthropic aceitam).
- **Para reconhecer o mesmo produto nas lojas e ofertas**: **Gemini pelo CorrerIA** ou **Nenhuma** (veja **Reconhecer o mesmo produto nas lojas e ofertas**, abaixo).
- **Claude e Gemini pelo CorrerIA**: com **Usar com o CorrerIA** ligado (no mesmo lugar, logo acima) e o [CorrerIA](https://github.com/diegozapella63/CorrerIA-ha) com a chave do Claude ou do Gemini (e **Dividir com os outros apps** ligado lá, em **Configurações › Integrações › Chaves para os apps**), **Para conversar** e **Para ler fotos e PDFs** mostram **Claude pelo CorrerIA** e **Gemini pelo CorrerIA**. A chave fica só no CorrerIA. Com o CorrerIA 1.138.0 ou mais novo, os dois aparecem também em **Para pesquisar na internet**: o Claude busca na web e o Gemini usa a Busca do Google, sem nada para ligar (a nota do assistente de conversa vale só para o Gemini do Home Assistant). Com um CorrerIA mais antigo, os dois não aparecem ali e, com a de conversar pelo CorrerIA, a de pesquisar em branco usa a padrão do Home Assistant. Se a escolhida deixar de estar disponível (a chave saiu do CorrerIA ou a opção foi desligada), a caixa continua com o nome dela, o alto do cartão diz o porquê e nada vai para outra IA até você escolher. O consumo, o custo e o limite de cada app ficam no CorrerIA (**Uso da IA** e **Chaves para os apps**); o **Uso da IA** daqui mostra cada pedido com os tokens e o custo.

## Como usar

1. Abra **EconomIA** no menu lateral do Home Assistant. Na casa nova, o **Agora** mostra **Vamos começar**, com o primeiro passo em destaque.
2. Em **Mais › Configurações › Casa**, preencha o CEP e a distância (1, 2 ou 5 km, ou o **Outro**, de 1 a 30 km; eles se salvam sozinhos; embaixo do CEP aparecem a rua, o bairro e a cidade, pela BrasilAPI, para conferir) e toque em **Encontrar lojas**: o app registra as lojas perto de casa pelo mapa e testa, sem IA, se dá para tirar preço de cada uma (em Mais › Lojas, cada loja mostra o resultado e o passo a passo em "Como foi testado", com **Testar agora** para testar de novo só aquela, inclusive as online; **Só sem fonte de preço**, no Filtros, mostra só as que faltam). Preencha também quem mora na casa (incluindo quantos pets), restrições, interesses e os dias em que você costuma comprar.
3. Em **Agora** (os cartões fecham num toque no título; **Fechar tudo** e **Abrir tudo**, à direita, fecham ou abrem todos de uma vez), adicione o que você compra sempre: o **+** do meio da barra (no computador, o **Adicionar** do alto, ou o **F2**) abre a janela **Novo item**, na lista que o Agora mostra. Escreva o **Item** e toque em **Adicionar** (ou em **Adicionar e abrir outro**, que deixa a janela aberta para o próximo); embaixo dele, os botões do **Trazer de foto, mensagem ou histórico** trazem o item por **Escolher fotos**, **Colar mensagem**, **Falar**, **Histórico** ou **Código de barras**. O X, o toque fora e o Voltar do celular fecham. Toque em **Comprei hoje** quando comprar (o aviso tem o **Desfazer**): o painel aprende de quanto em quanto tempo cada coisa acaba. Em cada item, o ✓ ao lado de uma loja ou de um tamanho fixa **Sua escolha** (mesmo que não seja a mais barata), que vale também no Roteiro. A "economia de" de cada item é em relação à segunda loja mais barata. Toque num preço para abrir o produto na loja (sem link, o botão **Procurar** abre a busca da loja). **Limpar lista**, no fim dos **Itens da lista**, tira tudo da lista, e o aviso tem o **Desfazer**. O que sai da lista (por **Tirar da lista** ou **Limpar lista**) fica no **Histórico**, o botão da janela Novo item (só aparece com itens): do que você mais compra para o que menos compra, e um toque põe de volta com as compras de antes. Escrever no campo filtra o histórico.
4. Toque em **Buscar ofertas**, no Agora, embaixo do cupom de economia (no computador, no alto da tela). A busca leva alguns minutos e você pode continuar usando o painel. Item que ficou sem preço tem **Buscar item**, que procura só ele (quando a loja escreve o produto de outro jeito, ele tenta de novo sem o tamanho e a embalagem, depois só com a marca e o tipo, e o que vier assim aparece como **Parecido**, para conferir; se as lojas não responderem, o card diz para tentar de novo); com preço, **Buscar de novo** fica nos botões do cartão. Dá para tocar em vários: o que não começa na hora espera na fila, e cada card diz se está **Na fila** ou **Buscando…**; o preço (ou o erro) de cada um aparece no card dele. O **Buscar ofertas** e o **Comparar preço** das ofertas também esperam a vez em vez de recusar. Se uma loja não responder, os preços de antes dela continuam, e um aviso no Agora diz qual foi. Os dois procuram primeiro nos sites das lojas e, com a IA, no que faltar; com a aba **Online** ligada, a IA procura também o item no online (Mercado Livre, Amazon, iFood…), que só ela alcança. O item que entra na lista (novo ou de volta do Histórico) não mostra o preço de antes: fica **Sem preço** até uma busca nova. O dia dos preços fica em cada item, embaixo dos similares.
5. Em **Ofertas**, cada oferta tem **Abrir na loja** e **Ações**, que mostra o resto embaixo: **Comparar preço**, **Vale a pena?**, **Esse preço está bom?** e **Não mostrar**. Use o **Não mostrar** em qualquer oferta que não faça sentido para você: **Só esta oferta** (aquele produto naquela loja), **Nunca “palavra”** (qualquer oferta com essa palavra, em qualquer loja e tamanho, como "energético"; dá para trocar a palavra antes de esconder) ou **Nada de** uma categoria (medicamentos, bebidas alcoólicas…). As palavras e as categorias ficam em **Mais › Configurações › Casa › Nunca mostrar**, onde dá para escrever outra palavra ou tirar uma com um toque. No alto da tela, o **Procurar** filtra as ofertas e os cupons pelo nome do produto, da loja ou do cupom, com o **Abrir tudo** ao lado. No cartão das Ofertas, o **Filtros** escolhe a loja e tem o **Só o que está na lista**, que deixa só as ofertas dos itens da sua lista; o **Ordenar por** põe na frente as ofertas **Para você** (as da sua lista e do seu perfil, como vem), as de **Maior desconto** ou as de **Menor preço**. O aparelho lembra os dois. O Melhor cupom agora e o Destaque para você ficam no cartão **Resumo**, que fecha pelo título e sai da tela enquanto você procura. O **Abrir na loja** abre a página do produto. Num marketplace (Americanas, Amazon, Magalu, Casas Bahia, iFood…), quando o preço veio da busca com IA, ele procura o produto na busca do próprio marketplace, porque o link que a IA dá muitas vezes não existe; só o anúncio do Mercado Livre e o da Shopee abrem direto. O mesmo vale para o Abrir do Agora. Quando o app só sabe a página onde a oferta foi vista (o início do site, uma seção, o encarte) ou, no Mercado Livre, não tem o link de um anúncio, ele procura o produto na busca do próprio site da loja (quando ela funcionou no **Testar agora** da loja) e, sem ela, no Google, só no site da loja. O **Comparar preço** procura o mesmo produto nas outras lojas (outro produto parecido, como um creme de barbear no lugar de um creme 4 em 1, fica de fora) e mostra embaixo da oferta se tem mais barato (**Mais barato em outra loja** ou **Menor preço entre 3 lojas**), recolhido como o Comparar tamanhos: um toque mostra as lojas. Sem outra loja com ele, não aparece nada. Nas lojas da internet, o toque abre a janela da loja, com a nota dela no Reclame Aqui (veja **A loja no Reclame Aqui**, abaixo). Outro tamanho conta pelo preço por quilo, litro ou unidade. Primeiro procura nos sites das lojas; a IA só entra se faltar preço, e só se estiver ligada. A comparação não põe nada no Agora. O **Vale a pena?** pede à IA uma avaliação do produto. Tocar no **Destaque para você** leva até a oferta. O **Filtros** mostra só as lojas com oferta, e as lojas que você desligou (em Mais › Lojas ou nas opções de Online) não aparecem. As ofertas escondidas (pelo perfil ou pelo **Não mostrar**) ficam no fim da lista, em **Escondidas (N)**, recolhidas: um toque mostra cada uma com o motivo e o **Mostrar de novo**. Nos cupons, os que só existem no app da loja ficam num cartão só, com o **Mandar print**, e os vencidos ficam no fim, em **Vencidos (N)**, também recolhidos.
6. Em **Mais › Lojas**, desmarque as que não quer acompanhar ou adicione uma que não apareceu (veja **Lojas**, abaixo).

## Mais, um menu

Como nos outros apps (InventarIA, GerencIA, ResolvIA e CronologIA), **Mais** é um menu: cada linha abre a sua tela.

- **Lojas**: o **Procurar** no alto, as lojas perto de casa, com o clube de cada uma, Encontrar lojas e Testar agora; embaixo, os cupons do app e como o EconomIA busca os preços.
- **Reposição**: o que você compra de tempos em tempos, cada item com o seu **A cada** (veja **Reposição**, abaixo).
- **Combustíveis**: o preço dos postos da cidade, um cartão por combustível (veja **Combustível**, abaixo).
- **Gráficos**: os gráficos das compras, cada um com a frase do que está bom ou ruim (veja **Gráficos**, abaixo).
- **Relatório**: o resumo para guardar ou mandar, com o **Baixar PDF** (veja **Relatório**, abaixo).
- **Configurações**, em abas: **Integrações** (na ordem dos outros apps: CorrerIA; IA, com Usar IA e a IA de cada uso; Memória da IA; Falar; Uso da IA; **Mais fontes de preço**, com a Shopee, o AliExpress, o SerpApi, o Google Places, o Brave Search e o Instagram; Lista do Home Assistant; e Sensores no Home Assistant), **Casa** (o **Onde**, com o CEP, a distância e os tipos de loja, que se salvam sozinhos; quem mora; a rotina de compras; restrições; interesses e o que nunca mostrar), **Dados** (Exportar, Backup na pasta share, Importar, Versões anteriores, Onde ficam os dados e Começar do zero), **Aparência** (tema, cor do app e Cor do dia) e **Opções** (as **Listas**, as etapas da busca que dá para desligar e os **Combustíveis** que aparecem). A aba escolhida fica guardada.
- **Sobre**, a última linha: CorrerIA Code, quem faz os apps, os apps da família, cada um com o link para o GitHub dele (o EconomIA marcado como **Este app**, com a versão), e **Meu GitHub**. No alto, as **Novidades da versão**: o que mudou na que está rodando e, em **Versões anteriores**, nas cinco de antes.

No alto de **Configurações**, o campo **Procurar** procura nos cartões de todas as abas enquanto você escreve; o X limpa e as abas voltam. Na **Memória da IA**, com duas frases ou mais, o campo procura nas frases.

**Abrir tudo e Fechar tudo**: na linha do campo de busca das Configurações, à direita, um toque fecha todos os cartões abertos, de todas as abas (**Fechar tudo**), ou abre todos (**Abrir tudo**); o aparelho lembra, como no toque em cada um. Nas janelas com dois campos que fecham ou mais, o mesmo fica logo abaixo do título, à direita.

Numa tela de Mais, o **‹ Mais** no alto, o Voltar do celular e arrastar para a direita voltam para o menu. Aberta por um atalho de outra tela (como **Preencher o perfil**, no Agora), o Voltar do celular volta para onde você estava.

## Reposição

Em **Mais › Reposição** fica o que você compra de tempos em tempos: o filtro de água, a ração, o remédio de todo mês.

- O **+** do meio da barra (no computador, o **Adicionar** do alto) abre a janela da Nova reposição (mesmo com a lista vazia): escreva o item, escolha **A cada** quantos dias, semanas ou meses (de 1 a 365) e toque em **Adicionar**. O tempo começa a contar do dia em que o item entrou. **Adicionar e abrir outro** adiciona e deixa a janela aberta, sem o nome, com o mesmo **A cada**.
- **Perto da hora**, o item aparece no cartão **Para repor**, no alto do **Agora**: o que já venceu, o que vence hoje e o que vence nos próximos 7 dias, o mais atrasado primeiro. Cada linha diz quando: **Venceu em**, **Hora de repor**, **Repor amanhã** ou **Repor em**. Um item que volta a cada semana ou menos só aparece depois de um dia da contagem. **Pôr na lista** leva para a lista aberta e **Já tenho** só recomeça a contagem. Os dois contam de novo a partir de hoje. O item que já está na lista aberta mostra **Tirar da lista**, com o **Desfazer** no aviso. Com dois ou mais faltando, **Pôr todos na lista** põe todos de uma vez.
- **Acabando no InventarIA** (1.133.0): com **Consumíveis do InventarIA** ligado, o cartão logo abaixo mostra os consumíveis que já acabaram ou acabam nos próximos 7 dias, pela data do InventarIA, o mais perto primeiro. Cada um tem a foto, quando o InventarIA tem, e **Pôr na lista** (ou **Tirar da lista**, se já está na lista aberta); **Pôr todos na lista** põe só os que faltam e diz quantos entraram. O que já está no **Para repor** aparece só lá. Dentro do Home Assistant, o toque na linha (fora do botão) abre a ficha do consumível no InventarIA (1.186.0 ou mais novo), onde dá para mudar o que precisar.
- No computador, a **Reposição**, os **Gráficos** e o **Relatório** ficam na barra lateral, antes do **Mais**, e não aparecem no Mais. No celular, continuam no Mais.
- **Menu do lado**: no computador, o botão ao lado do nome do app recolhe o menu, e a tela ganha a largura. Ficam os ícones, com o número vermelho no canto; passe o mouse para ver o nome da tela. O mesmo botão abre de novo, e o aparelho lembra.
- A tela mostra os itens do que volta antes para o que volta depois. Toque num item para mudar o nome ou o **A cada**, na mesma janela (o tempo não recomeça); o **X** apaga.
- **Um dia a menos, um a mais**: cada linha tem o **−** e o **+**, que mudam o **A cada** de um em um dia (um de semanas ou de meses passa a contar em dias); a linha muda na hora e o app grava sozinho logo depois do último toque, com o **Desfazer**. Nunca fica abaixo de 1 dia. Na tela estreita (menos de 380 pixels), os dois viram o **⋯**, que abre uma janela com **Um dia a menos** e **Um dia a mais**. Vale também para o item que veio de outro app.
- **Apagar** (1.125.0): a lixeira vermelha no fim de cada linha tira o item na hora, com o **Desfazer** no aviso.
- **No computador**, as linhas de cada cartão ficam em duas colunas.
- **Selecionar** (1.123.0), na linha da contagem, ou segurar o dedo num item: marque vários (ou **Todos**) e toque em **Apagar**. O aviso tem o **Desfazer**. Sair da tela acaba a seleção.
- **Pelo CorrerIA** (WhatsApp, Claude e Gemini): ver a Reposição e o que está na hora, pôr um item com o intervalo, mudar o intervalo, pôr ou tirar dias e dizer que já foi reposto.
- **Itens de outros apps**: em **Mais › Configurações › Opções › Reposição**, **Remédios do CronologIA** e **Consumíveis do InventarIA** (desligadas de início) põem em **Escolher de outro app** os remédios cadastrados no CronologIA (1.106.0 ou mais novo) e os consumíveis do InventarIA (1.81.0 ou mais novo, com **Usar consumíveis** ligado lá). O EconomIA guarda só o nome escolhido, de qual app veio e, no consumível com foto, qual é ele lá; nada muda nos outros apps. Do CronologIA vêm o nome e a dose do remédio, nunca quem toma.
- **Vários de uma vez**: na **Nova reposição**, cada item escolhido em **Escolher de outro app** vira uma linha em cima do campo, com o X para tirar. O **Adicionar** grava todos, e o que estiver escrito no campo, com o mesmo **A cada**. O A cada vem do primeiro escolhido.
- **A foto**: o consumível do InventarIA (1.179.2 ou mais novo) que tem foto lá aparece com ela à esquerda da linha e, no **Escolher de outro app**, ao lado do nome. O EconomIA pega a foto e guarda por um dia; os remédios e os itens que você escreveu ficam sem foto.
- **Comprei hoje**: comprar um item que está na Reposição (ou que é um consumível do InventarIA) recomeça a contagem de hoje e abre **Dura quanto tempo?**, com os prazos de costume e o **Outro**, para escrever o seu; a resposta vira o **A cada**. Com o InventarIA 1.87.0 ou mais novo, o consumível de lá passa a mostrar até quando dura a partir da compra; com o 1.225.0 ou mais novo, o **Desfazer** daqui também desfaz lá. Com o InventarIA fechado, a tela diz «O InventarIA não respondeu: a compra fica guardada e vai para lá depois»: ela espera até 7 dias e, com o InventarIA 1.226.1 ou mais novo, conta do dia da compra.
- **Comprado no InventarIA**: o **Comprei hoje** de lá também recomeça a contagem do item que veio dele. O EconomIA lê de novo ao abrir, ao voltar para o app e a cada 10 minutos.
- **Quanto pagou?** (1.152.0): o aviso do **Comprei hoje** tem este botão, ao lado do **Desfazer**. A janela vem com o preço da loja escolhida (ou da mais barata) e as lojas em botões, com o **Outra** para escrever o nome. Trocar a loja troca o preço, até você escrever o seu. Com 2 ou mais unidades, o preço é o de cada uma. O preço vai para o **Histórico de preços** do item, e o total, para o **Gasto por mês e por loja** dos Gráficos. A loja pode ficar em branco. Sem conexão, o preço fica no aparelho e vai quando a conexão voltar. O **Desfazer** tira a compra e o preço.
- **A nota fiscal marca a lista** (1.158.0, com o InventarIA 1.228.0 ou mais novo): com **Consumíveis do InventarIA** ligado, a **Nota fiscal** de lá mostra, depois do **Adicionar**, os itens da lista daqui que estão na nota. O nome vem abreviado na nota: o que casa com certeza vem marcado, e o que deixa dúvida a pessoa escolhe. O **Marcar como comprados** faz o mesmo que o **Comprei hoje**, com o dia da nota: o preço de cada item entra no **Quanto pagou** e no **Histórico de preços**, com a loja, o total da nota entra nos gastos e a **Reposição** recomeça. O item já marcado naquele dia, com o preço, não aparece. Uma nota mais antiga do que a última compra do item só guarda o dia e o preço. O **Desfazer** de lá volta tudo.
- **No InventarIA** (1.85.0 ou mais novo): com **Consumíveis do InventarIA** ligado, a ficha de cada consumível de lá mostra **Compras no EconomIA**: se o item está na lista daqui, as últimas compras e a Reposição dele, com **Pôr na lista** e **Repor**. Vale o nome igual ou parecido com o do item daqui (o mesmo tipo de produto e as mesmas palavras: "Creme de Mãos" acha "Creme de mãos Nivea 50 g", não "Creme de leite"). Um nome igual ao de outro consumível de lá é sempre esse outro. Com o InventarIA 1.226.1 ou mais novo, vale também o nome que o consumível tinha antes e o de quem foi juntado com ele. O que já foi comprado nesta rodada das listas não conta como na lista.
- **No CronologIA**: com **Remédios do CronologIA** ligado, o EconomIA aceita os remédios que o CronologIA pedir para pôr na lista ou na Reposição, com a mesma regra dos nomes. Desligado, recusa e diz qual opção ligar.
- **No MemorIA** (1.154.0): com **Receitas do MemorIA** ligado, em **Mais › Configurações › Opções › Lista de compras** (desligado de início), o MemorIA 1.130.0 ou mais novo põe na lista os ingredientes de uma folha. Antes, ele pergunta daqui o que já está na lista e quando cada item foi comprado. Os itens entram na lista padrão.
- **O número vermelho do Agora**, na barra, conta o que precisa de você: o que está no **Para repor** e no **Acabando no InventarIA** e não está em nenhuma lista para comprar. Tocou em **Pôr na lista** ou em **Já tenho**, ele baixa.

Mudou algo na janela de um item da Reposição e fechou sem salvar (o X, o Cancelar, fora da janela, o Esc ou o Voltar do celular)? O app pergunta **Salvar as mudanças?**: **Descartar** fecha sem salvar e **Salvar** salva. Tocar fora da pergunta continua editando; o Voltar de novo fecha sem salvar.

## De graça na Farmácia Popular

A Farmácia Popular é o programa do Ministério da Saúde que dá remédios de graça em farmácias credenciadas. O remédio da sua casa que está na lista do programa ganha a etiqueta **De graça**: no item do **Agora**, no **Para repor**, na **Reposição** e na oferta. Não precisa ligar nada.

- **O que levar**: toque em **O que levar** ou, na Reposição, no item. A janela mostra o remédio como está na lista, para que ele serve, o mês da lista e o que apresentar na farmácia: documento com foto e CPF, e a receita médica na validade, do SUS ou particular.
- **Ver farmácias do programa**: abre a busca do Ministério da Saúde.
- **Pelo código de barras**: o item que você pôs pelo código de barras é conferido por ele. Se aquele código não está na lista, não há etiqueta, mesmo que outra marca saia de graça.
- **Pelo nome com a dose**: sem o código, o nome precisa ter o remédio e a dose, como «Losartana 50 mg» ou «Metformina 850 mg». «Losartana» sozinha fica sem etiqueta: há doses fora do programa. A combinação de dois remédios também, a não ser que esteja na lista. A farmácia diz quais marcas saem de graça.
- **O setor pet shop** fica de fora.

A lista vem dentro do app e muda com as atualizações dele: a janela mostra o mês. O programa também tem fraldas geriátricas e absorventes, com outras regras, que o app não confere. Nada da sua lista sai da casa para essa conferência.

## Falar

O microfone fica no alto da tela, à direita (e no botão **Falar** da janela Novo item), e abre a janela **Falar** (no computador, pequena, até 440 px de largura, no meio). Fale os itens, por exemplo "leite integral, 2 pacotes de café 500 g e detergente"; o Home Assistant transcreve com a fala para texto escolhida em **Mais › Configurações › Integrações › Falar › Fala para texto** (um assistente de voz do Home Assistant ou uma entidade de fala para texto; no padrão, a do assistente de voz preferido, em **Configurações › Assistentes de voz**; com o Home Assistant Cloud já vem pronta) e a IA de "Para ler fotos" separa os itens para você conferir e adicionar, com o que foi ouvido no alto. Toque em **Pronto** (ou no círculo) quando terminar: a janela fecha e os itens aparecem na janela Novo item para conferir. Gravando, o Voltar do celular só para de gravar; o X fecha sem enviar. Até 2 minutos de cada vez.

Em **Mais › Configurações › Integrações**, o cartão **Falar** (igual ao dos outros apps) mostra se está pronto (**Pronto para ouvir**) e com qual fala para texto; em **Fala para texto**, o **Automático** usa a do assistente de voz preferido do Home Assistant. Com o **CorrerIA** ligado e a chave do Gemini lá, a **Fala para texto** tem também o **Gemini pelo CorrerIA**. O áudio vai para o Google; no nível grátis, o Google usa o áudio para melhorar os produtos dele. **Verificar de novo** lê os motores na hora; sem nenhum, **Como configurar** mostra os passos. O microfone some com **Usar IA** desligado. No app do celular, permita o microfone para o app Home Assistant; no navegador, o Home Assistant precisa estar num endereço com https.

## Conversa com a IA

O balão ao lado do microfone abre a **Conversa**: pergunte sobre a tela aberta ("onde a compra fica mais barata?", "tem cupom bom agora?") ou sobre qualquer assunto. A IA recebe a data, a tela, quem mora na casa, a sua lista com os preços da última busca, o que você mais compra, as ofertas e os cupons das lojas que você acompanha. Ela responde em texto.

A IA não muda nada sozinha. Quando ajuda, ela sugere ações em botões: **Pôr na lista**, **Tirar da lista**, **Comprei hoje**, **Buscar o preço** e **Abrir** uma tela. Só acontece quando você toca, e o botão fica marcado. O microfone da conversa põe o que você falou na caixa, para conferir antes de enviar. Ouvindo, o clipe dá lugar ao **Cancelar**, que para o microfone sem pôr nada na caixa.

A conversa usa a tarefa de IA de **Para conversar** (com uma foto ou um PDF, a de **Para ler fotos e PDFs**), nunca um assistente de conversa, que poderia mexer na casa. Em cada oferta, **Vale a pena?** abre a conversa e pede uma avaliação do produto: a IA de buscar ofertas procura na web a nota, as avaliações de quem comprou, as reclamações e o preço de costume, e começa pelo veredito (Vale a pena, Depende ou Não vale).

O **clipe**, à esquerda da caixa, manda junto fotos e PDFs: **Tirar foto** (a câmera fica aberta para a próxima; **Pronto** fecha), **Escolher fotos** ou **Escolher arquivo** (fotos ou PDFs, como um encarte ou uma nota fiscal), até 6 de uma vez, fotos e PDFs juntos. **Adicionar mais**, embaixo dos arquivos, abre o mesmo de novo. No app do Home Assistant no Android, a galeria entrega um arquivo por vez: escolha um e toque em **Adicionar mais**. A IA olha os arquivos para responder e, se ajudar, sugere ações; na conversa fica só o nome de cada um. O botão redondo da direita é o microfone com a caixa vazia e vira o Enviar quando você escreve. Com arquivo e a caixa vazia, o microfone fica ao lado do Enviar: o que você fala vai para a caixa e segue junto com os arquivos. No computador, o **Ctrl+V** com uma foto ou um PDF copiado também anexa, como o clipe; um texto copiado vai para a caixa.

**Perguntas prontas**: na conversa vazia aparecem algumas perguntas da tela aberta; depois, o botão ✨ ao lado da caixa abre as mesmas a qualquer momento. Em **Editar perguntas**, toque numa pergunta para mudar o texto, o ✕ tira uma pergunta e **Adicionar** põe outra (aí valem em todas as telas); **Padrão** volta às de cada tela. Embaixo, **Mais perguntas (20)**: um toque põe a pergunta na lista. **Perguntas prontas** e **Mais perguntas** fecham e abrem num toque no título. Fica tudo guardado neste aparelho.

A conversa fica guardada neste aparelho até você tocar em **Nova conversa**. No celular ela sobe de baixo; no computador, abre numa janela no canto. Com **Usar IA** desligado, o balão some.

## No celular

Arraste para o lado para trocar de aba: Agora ⇄ Roteiro ⇄ Ofertas ⇄ Mais. Começando na borda da tela vale o Voltar do celular.

As caixas de seleção (como a IA de cada uso) têm a mesma altura e os mesmos cantos dos outros campos, com a seta do app, e abrem uma janela de baixo para cima com as opções; a atual vem marcada. O Voltar do celular, o **X** ou tocar fora fecham sem mudar nada. No computador, a janela abre no meio da tela, e dá para escolher com as setas e Enter.

**Atalhos no computador**: o **F2** abre o Novo item; o **F4** toca no botão verde (o **Salvar**, o **Adicionar**) da janela aberta ou, sem janela, no do cartão onde você está. Passando o mouse no botão, ele mostra a tecla. O **F1** põe o cursor no **Procurar** da janela aberta ou da tela; a tecla **/** faz o mesmo na tela e, sem o campo ali, abre as **Ofertas**; o **F3** abre a Conversa e, com ela aberta, fecha; o **Ctrl+>** é o **Abrir tudo**, o **Ctrl+<** é o **Fechar tudo** e o **F6** faz o que o botão diz. No computador, o clique numa aba já põe o cursor no **Procurar** dela. O Tab passa pelos campos e botões, mas não pelo **Abrir tudo**, pelo **Fechar tudo**, pelo X das janelas e da Conversa (o **Esc** fecha) nem pelo botão que apaga uma linha. Com o **Procurar** na tela, a seta para baixo vai dele ao primeiro item da lista e passa por todos; para cima, no primeiro, volta ao campo, e o **Enter** abre. O Tab pula a lista.

**Campo obrigatório**: o produto do Agora, o nome de uma lista, o item e o **A cada** da Reposição e o nome do item pelo código de barras têm a borda na cor do app. Adicionar ou salvar com ele vazio deixa a borda vermelha até você escrever; no computador, o cursor vai para ele; no celular, o teclado não abre sozinho.

**No celular**: o teclado só abre quando você toca num campo. Gravando, o Voltar do celular só para de gravar; com o menu do clipe aberto na Conversa, ele fecha só o menu.

**Atalho no celular** (Mais › Configurações › Opções, por último): para abrir o EconomIA direto da tela inicial do celular (Android), toque em **Copiar** embaixo do **Caminho** (algo como `/app/a1b2c3d4_ofertas_do_bairro`). No app do Home Assistant, abra **Configurações › Aplicativo complementar › Gerenciar atalhos** e, em **Atalho fixado**, escolha o tipo **Painel**, cole o caminho e dê um nome. Fora do Home Assistant o cartão não aparece.

## No computador

Com a tela de 1000 pixels ou mais, as abas de baixo viram uma **barra lateral** com Agora (com o número vermelho do que precisa de você), Roteiro, Ofertas, Reposição, Gráficos, Relatório, Mais, o botão **Buscar ofertas** e as ofertas por tipo de loja. No alto à direita ficam **Falar**, **Buscar ofertas** e **Adicionar**. As seções ficam direto na página, com título grande e ícone; o cupom de economia fica ao lado das **Listas**, com as oportunidades embaixo, em duas colunas (sem as listas prontas, ao lado delas). Nas **Ofertas**, o **Resumo** e os **Cupons e clubes** ficam lado a lado, no alto, e as ofertas embaixo, na largura toda. No celular e no tablet nada muda.

## Itens por foto ou mensagem

No **+** (a janela Novo item) **→ Escolher fotos**, tire ou escolha quantas fotos precisar, até 8 (print de conversa, lista escrita à mão, embalagem que acabou). Dá para tirar uma foto da lista. Quando terminar, toque em **Digitalizar com IA**: a IA do Home Assistant devolve os itens, você confere, ajusta o nome e a quantidade se quiser e adiciona. Se a lista veio em texto, use **Colar mensagem**. O **Colar mensagem**, o **Histórico** e o **Código de barras** abrem e fecham no mesmo botão (abrir um fecha os outros), e o **Voltar** do celular fecha só a caixa aberta; a janela abre sempre com tudo fechado.

Para ler fotos, a IA escolhida precisa aceitar imagens (a Anthropic aceita). A foto fica um instante na pasta de mídia do Home Assistant, só para a IA ler, e é apagada em seguida; pelo CorrerIA, vai direto para ele.

## Listas prontas

Ligue em **Mais › Configurações › Opções › Listas** (vem desligado). No alto do Agora aparece uma barra com cada lista (com quantos itens tem) e **+ Nova**: crie, por exemplo, **Compra semanal** e **Compra mensal**, e troque de uma para outra com um toque. A lista aberta fica guardada no aparelho.

- Continua uma lista só de produtos, com os preços e o histórico de cada um; as listas dizem o que entra em cada compra. Um item pode estar em mais de uma.
- A tela toda segue a lista aberta: os itens, o Cupom de economia e as oportunidades.
- A lista é fixa, para usar em toda compra: numa lista, **Comprei hoje** marca o item como comprado (a data entra no histórico, como sempre) e ele vai para **Comprados (n)**, no fim, recolhido. A compra de hoje anotada pelo CorrerIA ou pela Conversa, ou marcada na lista do Home Assistant, faz o mesmo em todas as listas do item. O Cupom, as oportunidades e o Roteiro olham só para o que falta. **Desmarcar** devolve um item; **Começar de novo**, embaixo da barra, desmarca todos para a próxima compra, sem tirar item nenhum da lista.
- Todo item fica numa lista: sem uma lista aberta, nada entra (o app pede **Crie uma lista** ou **Abra uma lista**), nem pela leitura com IA, pela Conversa ou pelo CorrerIA (que pergunta em qual lista pôr).
- **Nenhuma** só aparece enquanto tem item sem lista (os que já estavam na lista quando você ligou a opção, ou os de uma lista apagada): abra e passe para uma lista com **Mover itens**. Vazia, ela some.
- O que você adiciona com uma lista aberta entra nela. Um item que já existe também: é só escrever o nome (ele aparece nas sugestões).
- Numa lista, **tirar desta lista** tira o item só dela; se ele não está em outra, sai da lista e fica no Histórico, com as compras. **Limpar lista** fica só em Nenhuma e tira só os itens dela.
- **Mandar a lista**, embaixo da barra (sem as listas prontas, ao lado do **Limpar lista**): um texto simples com o que falta comprar, separado por loja como no Roteiro, com os preços e o total. Sem preço nenhum, vai a lista corrida. No celular, abre o compartilhar do aparelho; no computador, ou se o aparelho não tiver o compartilhar, o texto é copiado.
- **Mover itens**, embaixo da barra, abre a janela: em **Mover para**, escolha a lista; em **Itens**, marque os itens (ou **Todos**) e toque em **Mover**. Eles saem da lista aberta e entram na outra. A **Nova lista**, o **Editar** e o **Apagar lista** também abrem numa janela; o X, o toque fora e o Voltar do celular fecham sem mudar nada.
- **Editar** e **Apagar lista** ficam embaixo da barra, com a lista aberta. Em Editar (e ao criar) dá para trocar o nome e escolher um ícone para a lista (um toque no ícone escolhido tira). Em **Opções**, no fim da janela, a **Lista padrão** é a que recebe os itens quando ninguém diz a lista (pelo CorrerIA, por exemplo). Apagar uma lista não apaga os itens: os que só estavam nela vão para Nenhuma.
- No **Roteiro**, em **Lista**, escolha qual entra: uma lista (ou **Nenhuma**, enquanto ela tiver item). Uma escolha só, como Paradas e O que comprar; de começo, a lista aberta no Agora.
- Desligar a opção esconde as listas, sem apagar: ligue de novo e elas voltam.

## Quantidade

No começo dos botões de cada item, **−** e **+** escolhem quantas unidades você leva (de 1 a 99). O preço mostra o total e quanto sai cada uma ("R$ 163,80 · 2 × R$ 81,90"), e a economia, o Cupom de economia do Agora e o Roteiro contam a quantidade. O melhor tamanho também: levando 2 de 1 kg, o pacote de 2 kg dura o mesmo que a sua compra de sempre. Quando a sua escolha é uma embalagem (um fardo, um galão), ela vale como está. A quantidade vai junto no Exportar e volta no Importar.

## Amados e odiados

Com o InventarIA (1.178.0 ou mais novo) e **Consumíveis do InventarIA** ligado em **Mais › Configurações › Opções › Reposição**, o EconomIA lê o que vocês marcaram lá com **Amei** e **Odiei**. Com o InventarIA fechado, vale a última leitura, por até 7 dias.

- **Amados**: o item da lista parecido com um amado ganha o coração, o nome do amado e o porquê. Com preço numa loja, a conta contra o mais barato do item: «O que vocês amam sai R$ 5,49 (Giassi), 17% a mais que o mais barato: R$ 4,69.». Na lista resumida, o coração fica ao lado do nome.
- **Odiados** (um produto ou uma marca): nunca são sugeridos. O preço, o tamanho, o similar e a oferta com o nome deles saem da tela, e a busca de preços pede para não trazer. Se o item da lista já diz a marca odiada, ele continua: foi você que pediu.
- A Conversa com a IA e o CorrerIA sabem dos dois.
- No **Escolher a marca** (veja abaixo), os amados ficam no alto e os odiados no fim, em cinza: só ali os odiados aparecem, para você ver e poder escolher. Com o InventarIA 1.179.3 ou mais novo, o coração e o polegar para baixo de cada linha marcam o produto lá (o mesmo toque tira, com o **Desfazer**); no InventarIA, eles ficam em **Amados** e **Odiados**, com «pelo EconomIA».
- No **Novo item**, escrevendo o item, aparece embaixo do campo o que vocês amam que bate com ele (**Vocês amam: …**; toque para usar o nome) e, em laranja, o aviso de um odiado («Vocês marcaram a marca … como odiada.»). Só avisa: dá para pôr do mesmo jeito.

## Escolher a marca

Para o item sem marca, como «Leite» ou «Sabão em pó», o **Buscar item** (e o **Buscar de novo**) abre a janela **Escolher a marca**, em vez de procurar só o preço. O app procura o produto nas lojas com busca no site que atendem o seu CEP (como Giassi e Angeloni; a **Busca direta nas lojas** ligada em Mais › Configurações › Opções) e mostra cada produto numa linha: a foto da loja, o nome, onde está mais barato (e em quantas lojas), o preço e o preço por litro, quilo ou unidade. Do mais em conta por litro ou quilo para o mais caro; o pacote (como «6 × 1 L») vem sem o preço por litro. A busca entra na mesma fila do Buscar item e leva cerca de 1 minuto; a janela acompanha sozinha. Toque no produto: ele entra na lista no lugar do item, com o **Desfazer**, e o preço já aparece. **Buscar de novo** procura outra vez. Se as lojas não têm nada com esse nome, a janela diz; o que veio pela busca mais solta aparece como **Parecido**. A busca fica guardada por algumas horas: abrir de novo mostra na hora.

O item é **sem marca** quando tem de 1 a 3 palavras (sem contar o tamanho), nenhuma delas é uma marca que as lojas já mostraram ou uma das marcas da lista de sugestões, não foi posto pelo código de barras e não é do que se compra a granel (frutas, verduras, legumes e o açougue, como «Banana» ou «Carne moída»; da padaria, só o que tem marca, como «Pão de forma»). O item com marca («Leite Vaca Feliz») continua com a busca de sempre.

Cada opção diz o tamanho, a loja e quanto sai a mais por litro (ou quilo) que a mais em conta («+12% por litro»).

## Avaliar

Com a IA ligada, o botão **Avaliar** (a estrela) fica no cartão do item e em cada linha dos **Similares** e do **Comparar tamanhos**. A janela **Avaliação** procura na internet, pela IA com a busca na web, as avaliações de quem comprou aquele produto exato (o nome, a marca e o tamanho):

- a nota e quantas avaliações em cada lugar (as páginas das lojas, o Mercado Livre, a Amazon e o Reclame Aqui da marca) e a média de todas;
- até 3 prós e 3 contras, e os problemas que se repetem em várias avaliações (vazamento, embalagem, validade);
- uma linha de veredito: no cartão, se vale a pena; nos Similares e no Comparar tamanhos, se ele é melhor, igual ou pior que o item de agora da lista.

Cada afirmação vem com o link da página de onde saiu (o que vem sem link não aparece). Sem avaliações achadas, a janela diz «Não achei avaliações desse produto». A avaliação fica guardada por 30 dias; o **Avaliar de novo** procura outra vez (e conta de novo no **Uso da IA**, como Avaliação). Com os **Consumíveis do InventarIA** ligados, o **Amar** e o **Odiar** da janela marcam o produto no InventarIA. A IA usada é a de **Para buscar ofertas** (a que tem a busca na web), se for uma tarefa de IA; senão, a de conversar.

## O que o Buscar item conta como o item

- O nome do item dentro do nome de outro produto não é o item: «Leite» não casa com leite de colônia, leite condensado, leite de coco, doce de leite nem creme de leite. Escreva «Leite condensado» para buscar o condensado. Com outros itens vale a mesma regra quando o item vem depois de outra palavra («Pão» não é o pão de queijo, «Arroz» não é o sabonete de arroz, «Bolo» não é a forma para bolo, «Álcool» não é a cerveja sem álcool), mesmo quando é o único da loja; o corte e a embalagem ainda são o item («Peito de frango», «Lata de atum»). O item com o que vem depois continua sendo o item («Macarrão de sêmola» é macarrão, «Vinagre de álcool» é vinagre).
- Também não é o item: a palavra derivada («Cafeteira» no «Café», «Pimenta» no «Pimentão»); o nome com hífen que o item não cita («Alho-poró» no «Alho»; «Lava-louças» no «Lava louças» vale); o produto para outro uso («Shampoo para cães», «Talco para pés»), a não ser que seja o jeito comum de vender o item, pelos nomes que o app já viu nas lojas («Coleira para cães»); no item de uma palavra, o «de» ou «em» que é o jeito menos comum («Sal de banho»; «Farinha de trigo» vale), e, quando os nomes vistos não decidem, ele sai se outra loja tem o item sem isso («Abacaxi em calda» quando outra loja tem o «Abacaxi Pérola»); e a outra variedade logo depois do tipo («Macarrão Instantâneo Espaguete» no «Macarrão espaguete»).
- Produto de perfumaria ou cosmético (pelo nome do produto) fica de fora de um item que não é de higiene nem beleza. A seção «Higiene e Beleza» da loja não tira o enxaguante, o batom nem as hastes.
- «Sem açúcar» e «Zero açúcar» no nome dizem que o produto não tem açúcar: não casam com o item «Açúcar». «Leite sem lactose» casa com «Zero Lactose».
- A loja que escreve a palavra da família na frente do item («Pão Bisnaguinha», «Limpador Desengordurante») vale, a não ser que outra loja tenha o item com o tipo na frente: aí o «Lenço desinfetante» é outro produto.
- Produto de uma seção de bicho (ração, petisco, aquário) só vale para o item de pet shop; de uma seção de saúde numa farmácia, só para o item de farmácia. A categoria do item é a que você escolheu em **Onde comprar** ou, sem ela, a das lojas que mais acharam o item pelo nome.
- Produto em outra medida (em quilo num item de litro) é outro produto e fica de fora.
- O **Parecido** (a loja não tem com o nome do item) pode trocar a marca, as variantes («3 em 1», «com secante») e o tamanho, nunca o tipo do produto («Lava-louças em pó», «Sabão líquido», «Amaciante», «Extrato de tomate»: nunca outro extrato; «Macarrão espaguete»: nunca o instantâneo; «Escova de cabelo»: nunca a escova dental; «Caldo de galinha»: nunca o de carne). Ele só é procurado nas lojas da categoria do item e nunca é o **Mais barato**: com só ele, o título diz **Parecido**, e a IA continua procurando.
- O tamanho vem do nome do produto: «1 kg Leve 3 Pague 2» são 3 kg; com «Unidades» depois do Pague, o peso já é o do pacote («510 g Leve 6 Pague 5 Unidades»), a não ser com «cada»; «Fardo 27 Unidades 200 ml», «Pack 6 Unidades 1,5 L», «30 m Pack 12 Unidades» e «3x50 Unidades» contam todas.
- A **economia** compara só preços do mesmo tamanho. Fica numa linha à parte, com o porquê, o preço que veio **sem tamanho** (o anúncio que não diz o tamanho) o **preço fora do comum** (o preço por litro mais de 3 vezes o dos outros do item: deve ser um kit) e o **preço baixo demais** (menos de um terço dos outros e do que o item costuma custar: deve ser erro da loja). A economia que o CorrerIA, os sensores e o exportar leem também deixa esses preços de fora.
- Com a aba **Online** e a IA ligadas, a IA procura sempre nos marketplaces de **Mais › Lojas › Online** (Mercado Livre e Amazon, de início; Carrefour, Sam's Club, Magalu e outros, se você ligar), mesmo quando a Shopee ou o AliExpress já trouxeram preço. Com todas desmarcadas, o app não procura em nenhuma. Os preços das lojas aparecem antes; o botão diz **Buscando online…** até a IA responder.
- Em limpeza, higiene, pet, bebidas e mercearia, quando as lojas só têm embalagens pequenas, a busca procura também a grande (5 L ou 5 kg) para o **Comparar tamanhos**.
- **Procurado em**, embaixo do item, diz onde o app procurou: as lojas que acharam, as que não acharam nada («(nada)»), as que não responderam e o online pela IA («Mercado Livre e Amazon pela IA», «a IA não respondeu» ou «desligado»).

## Lista completa ou resumida

Acima dos itens, em **Ver como**, escolha **Completa** (cada item com o cartão inteiro: os preços das lojas, os tamanhos, os similares) ou **Resumida** (uma linha por item: o nome, o preço escolhido e onde comprar). O preço da resumida é a sua escolha, a melhor compra (quando compensa outro tamanho) ou o mais barato; o ponto colorido marca o que está acabando. Toque numa linha para abrir o cartão ali mesmo e no nome dele para fechar. A escolha fica guardada no aparelho.

## Melhor tamanho

Pode escrever só o produto, como **Lysoform**. Na busca, o EconomIA traz também as outras embalagens (galão de 5 L, kits, fardos, leve 3 pague 2) e compara o **preço por litro, quilo ou unidade**:

- **Compensa o maior**: diz qual embalagem levar, onde, quanto sai por quilo ou litro contra o próximo mais barato e quanto tempo dura no seu ritmo.
- **Tamanho de sempre**: o maior não compensa. Quando é o caso, mostra que, por exemplo, 5 de 1 L saem mais baratos que 1 de 5 L.
- **Compensa o menor**: uma embalagem menor sai mais barata por quilo ou litro (por exemplo, pote de 700 g contra o pacote de 1 kg).
- **Compensa, mas dura muito**: o maior é mais barato, mas duraria mais do que você costuma guardar. Ajuste em **Mais › Configurações › Casa › Rotina de compras › Espaço para estoque** (**1 mês**, **2 meses**, **6 meses**, **1 ano** ou **Outro**, com o prazo que você escrever).

Quanto cada tamanho dura vem do seu ritmo de compra do item, quando o app já aprendeu (pelo **Comprei hoje**). Antes disso, vem de **Quem mora**: por semana, o tamanho de sempre por pessoa (bebê conta meia; num item de pet shop, por pet). Assim uma caixa de 18 kg de frango não é sugerida a 2 pessoas que compram para o mês (*Para 2 pessoas, dura uns 18 dias*). O que duraria mais que o estoque sai da lista do Comparar tamanhos e fica logo abaixo, em **Desconsiderados (n)**, recolhido: dá para ver e até escolher (o ✓), se um dia quiser levar a caixa mesmo assim.

A **Melhor compra** e a economia aparecem sempre por quilo, litro, metro ou unidade (*R$ 9,60 por quilo*), nunca pelo tamanho do pacote de sempre. A comparação é com o **próximo mais barato** por quilo ou litro (*O próximo mais barato: R$ 15,90 por quilo · Coxa 1 kg por R$ 15,90*), e não com o pacote de sempre: comparar 18 kg com 400 g em reais não diz nada.

Sem tamanho no nome do item ("Peito de frango"), o tamanho de sempre é um palpite da busca. Quando ele sai bem acima do comum (um pacote de 400 g a R$ 46/kg, com o quilo em geral a R$ 17), a melhor compra passa a ser a mais barata por quilo, mesmo sem chegar ao pacote de sempre.

### Onde comprar (setor)

Nada se compara entre setores: o álcool de 30 ml da farmácia e o galão de 5 L do atacado são compras diferentes. Cada item fica num setor:

- **Automático** (de começo): o setor das lojas em que o item mais aparece na busca.
- **Mercado**, **Farmácia** ou **Pet shop**: escolha em **Onde comprar**, na janela Novo item (cada item pode ser de um lugar; depois de adicionar, volta para Automático) ou nos botões do cartão. Só as lojas desse setor contam para o item, e a próxima busca já traz o item só delas.

As lojas online valem com qualquer setor. O campo aparece quando mais de um setor está ligado em **Mais › Lojas**.

### Agrupar por

No alto dos itens, junto com o **Ver como** (Completa ou Resumida): **Onde comprar** (Mercado, Farmácia, Pet shop; aparece com mais de um setor ligado; de início), **Loja** (a loja do preço escolhido; o que ainda não tem preço fica no fim) ou **Nenhum** (a ordem de sempre, num cartão só, **Itens**). Cada grupo é um cartão, com o nome e os itens dentro, separados por uma linha fina; mostra quantos itens e fecha num toque no nome; o **Abrir tudo** e o **Fechar tudo**, na linha da contagem, ao lado do **Selecionar**, abrem e fecham todos (no celular, só o ícone); o título **Agrupar por** fecha o bloco e mostra ao lado o escolhido. Na primeira vez, o **Agrupar por** e o **Ver como** ficam fechados no celular, para a lista aparecer logo, e abertos no computador. Depois, o aparelho lembra.

### Selecionar

**Selecionar** (na linha da contagem dos itens), ou segurar o dedo num item, deixa marcar vários itens e mudar de uma vez. No alto da lista ficam o **X**, quantos estão marcados e o **Todos**; embaixo, dois botões:

- **Comprei hoje**: anota a compra de hoje em todos (numa lista pronta, eles vão para Comprados);
- **Alterar**: abre uma janela com **Onde comprar** (Manter, Automático, Mercado, Farmácia ou Pet shop) e, com as listas prontas, para qual lista mover. Embaixo dela, **Salvar** e **Tirar da lista**: os itens saem da lista e ficam no histórico; numa lista pronta, **Tirar desta lista**.

O aviso que aparece depois tem o **Desfazer**. O **X** e o Voltar do celular saem da seleção.

### Comparar com IA

Com a IA ligada, **Comparar** (na linha da contagem dos itens) deixa marcar as opções dos cartões: a melhor compra, as outras lojas, os tamanhos (em Comparar tamanhos) e os similares, de um item ou de vários. Toque em cada uma (de 2 a 6); tocar de novo desmarca. **Comparar** abre a Conversa com as escolhidas, e a IA, com a busca na web, diz:

- qual levar;
- se cada marca é boa e confiável (avaliações, reclamações, recall);
- quanto custa o que se aproveita de verdade (o osso e a pele do frango, a água do congelado, o concentrado que rende mais), por quilo, litro ou uso;
- se o mais barato compensa ou se a diferença de qualidade justifica pagar mais.

Dá para continuar perguntando na Conversa. **Cancelar** ou o Voltar do celular saem sem comparar.

## Roteiro de compras

Na aba **Roteiro**, ao lado do Agora, o cartão **Preparação** vem primeiro: diga em até quantas lojas você topa parar (1 a 4) e se é a lista toda ou só o que está acabando. O EconomIA testa as combinações de lojas e mostra, no cartão **Roteiro de compras**:

- o total e a economia sobre o preço médio, sem o que já foi comprado hoje;
- o que comprar em cada parada, da loja mais perto para a mais longe (com o Routes do Google, na melhor ordem de carro, com os km e o tempo de cada uma e o total de ida e volta), com link para a rota no Maps; sem uma escolha sua, cada item vai no tamanho que compensa mais (a Melhor compra do Agora), com o preço do pacote;
- o que compensa pedir online, quando **Online** está marcado em **Onde**;
- quanto uma parada a mais economizaria. Se for pouco, ele recomenda menos paradas, e dá para comparar as opções com um toque.

O total do Roteiro é o dos produtos, sem o combustível da ida e volta. Com o Routes, o Roteiro mostra os km e o tempo, não o custo da viagem: o consumo do carro não está no app.

**Comprar agora** (1.152.0): em cada parada, abre a lista daquela loja numa tela só, para marcar com uma mão. O toque vale na linha inteira; a linha marcada desce para o fim, e o pé mostra quanto já está no carrinho e quantos itens faltam. Os itens sem preço naquela loja ficam embaixo, em **Sem preço nesta loja**. Enquanto a lista está aberta, a tela não apaga. O **Terminar** faz o **Comprei hoje** dos marcados, com o **Desfazer** e o **Quanto pagou?** (o total da compra); o resto continua na lista.

O que você marcou fica guardado no aparelho por 12 horas desde o último toque, também se o app fechar ou a internet cair: o botão da parada vira **Continuar a compra**. Se a loja sair das paradas, a compra aparece no alto do Roteiro.

**Simular carrinho**: numa parada no Giassi, no Angeloni ou em outra loja com o mesmo site, o botão embaixo dos itens põe esses itens no carrinho do site da loja, pelo CEP da casa, sem comprar nada. A janela mostra o preço de agora de cada um, o total, o frete para entregar e para retirar na loja, o frete grátis e as promoções do carrinho, e o que está fora do estoque. Usa o produto que a última busca achou em cada item. O CEP precisa ser o da sua rua: com o CEP geral da cidade (o que termina em 000), as lojas não atendem.

## Como o item da lista acha o produto

O EconomIA lê o nome dos produtos como o varejo escreve: tipo, marca, variante e tamanho ("Álcool Araras Bactericida Eucalipto 1L"). O tipo (a primeira palavra do item, como "álcool" ou "leite") e a marca precisam estar no nome. Uma palavra que a loja não usa em nenhum produto daquele tipo, como "perfumado" entre os álcoois, vale pelas palavras que andam junto dela nos produtos que as lojas já mostraram (lavanda, eucalipto…); o app aprende isso sozinho, dos catálogos e das buscas. Uma palavra que a loja usa, como "integral" entre os leites, tem de estar no nome. Quando acha o produto com certeza, o app guarda o código de barras e reconhece o mesmo produto em outra loja, mesmo com outro nome. Se um item continuar sem preço, escreva como na embalagem: tipo, marca e tamanho.

Antes de valer, cada produto é conferido. Nas lojas com busca no site, pela seção onde a loja o cadastrou: a carne moída fica no Açougue, e a almôndega em Congelados não entra. Com o Mercado Livre ligado (veja abaixo), também pela categoria que ele daria ao produto: hambúrguer não é carne moída.

Aceita mais de um produto? Escreva com "ou": "Coxinha da asa ou asinha" busca os dois e fica com o mais em conta.

### Código de barras

Toque no botão **Código de barras**, na janela Novo item (o **+**), e em **Tirar foto**: a câmera abre aqui dentro, em tela cheia, e lê o código sozinha quando ele entra no quadro (ou toque no botão do meio para tirar a foto). Também dá para digitar os números que ficam embaixo dele. A câmera só abre com o Home Assistant num endereço com https (como o do Home Assistant Cloud) ou no app do celular; sem isso, o app explica e abre a escolha da foto. No celular Android, o app lê também o código novo das embalagens, o QR Code e o quadradinho (DataMatrix) da GS1; no iPhone, use o código de barras ou digite os números. O QR Code de propaganda, ao lado do código, não atrapalha. O EconomIA procura o produto nas lojas com busca no site e, se não achar, no Open Food Facts. Confira o nome e toque em **Pôr na lista**. O item fica com o código, o que ajuda a achar exatamente o mesmo produto nas lojas, mesmo com outro nome. Código de balança ou da própria loja (os que começam com 2) só vale naquela loja.

### Sugestões ao digitar

A partir de 2 letras, o nome do item mostra sugestões logo abaixo: primeiro o que já esteve na sua lista (do que você mais compra para o que menos compra), depois os nomes que as lojas usam, sem marca e sem tamanho, do mais comum para o menos comum. "arroz" sugere *Arroz branco*, *Arroz integral*, *Arroz parboilizado*…; "sab" sugere *Sabonete*, *Sabão*, *Sabão em pó*… Toque numa para pôr no campo e, se quiser, complete com a marca ou o tamanho. A palavra também vale no meio do nome: só a marca ("vanish" sugere *Tira manchas Vanish*) ou "leite", que sugere também *Doce de leite*. Com mais de uma palavra, pode haver outras no meio: "leite sem lac" sugere *Leite sem lactose* mesmo que a loja escreva "Leite UHT Integral Zero Lactose" ("sem" e "zero" valem o mesmo). Os nomes vêm dos produtos que as lojas já mostraram nas buscas e das listas de produtos das lojas (quanto mais você busca, mais sugestões aparecem) e, depois deles, de uma lista pronta com quase 6.000 itens: os comuns de supermercado, hortifrúti, açougue, padaria, farmácia, pet e bazar, as linhas de produtos das marcas mais vendidas e os remédios com a dosagem ("vanish" sugere *Tira manchas Vanish*). As palavras valem na ordem, mesmo com outras no meio: "sabão omo" sugere *Sabão em pó Omo*.

### Quis dizer…?

Se uma palavra do item não aparece em nenhum produto que as lojas já mostraram, o EconomIA sugere a mais parecida ("Álcool de lompeza" → "Álcool de limpeza"): no cartão, «Quis dizer Álcool de limpeza?». Toque no nome para trocar. Se você não trocar, a busca tenta o nome corrigido sozinha quando o escrito não acha nada.

### Similares

Nos botões do cartão do item, ao lado de **Buscar de novo**, **Similares** (marque a caixinha) procura produtos parecidos da mesma seção da loja: para "coxinha da asa", sobrecoxa, asa ou frango inteiro. Eles aparecem em **Similares (n)**, recolhido como o Comparar tamanhos, do mais barato pelo preço do quilo ou do litro para o mais caro; os que saem mais em conta que o item ficam marcados. O preço do item continua o mesmo. Se preferir um similar, toque no ✓ dele: vira a sua escolha, também no Roteiro. Embaixo de cada um, **Pôr na lista** põe o similar na lista como um item novo, e **Trocar por este** troca o item por ele, os dois só com o item, sem a marca, o tamanho e a embalagem ("Frango a Passarinho Congelado IQF Pratinho Pacote 1kg" entra como *Frango a passarinho congelado*), para a busca ainda comparar as lojas (as compras e as listas do item ficam; o nome de antes vai para o Histórico). O preço do item novo vem na próxima busca, ou em **Buscar item**. Desmarcar **Similares** tira o grupo. Os similares vêm das lojas com busca no próprio site (como Giassi e Angeloni), com a **Busca direta nas lojas** ligada em Mais › Configurações › Opções. O que a busca acha fica guardado: quando você pede os similares de novo (até 7 dias depois), eles aparecem na hora, sem outra busca, com a data da busca. O item que volta do Histórico (com os similares ligados, como saiu) só mostra similares de uma busca nova, como os preços.

## Clubes e cupons

Em **Mais › Lojas**:

- Cada loja com clube tem o botão **Sou do clube**, com a caixinha de marcar (o nome do clube, como Amigo Giassi, aparece nos benefícios). Marque nas lojas em que você é cadastrado (quase sempre é só o CPF no caixa). A loja sem clube de vantagens não tem o botão. O preço de clube dessas lojas passa a valer na lista, no roteiro e nas ofertas, e a busca com IA procura o preço de membro delas. Nas outras, o preço de clube aparece marcado e o EconomIA avisa quando valeria a pena entrar no clube. Clube só de pontos ou cartão (como o Clube Angeloni) não muda o preço da prateleira: ele só ganha o botão depois que a IA acha os benefícios dele. Nas lojas online, o **Sou do clube** marca a assinatura com frete grátis: o Prime na Amazon, o Meli+ no Mercado Livre e o Clube iFood no iFood. O preço de clube chega pela IA (busca, encarte ou print dos cupons): com a IA desligada, a tela avisa.
- **Benefícios do clube** (com a IA ligada): a IA procura na página oficial o que o clube dá (preço de clube, descontos, cashback, pontos, cupons, frete grátis, aniversário), quanto custa e como entrar, com a fonte. O **Encontrar lojas** já procura os de cada rede que você acompanha (uma pergunta por rede ainda não conferida ou conferida há mais de 60 dias, até 12 por vez); o **Benefícios**, nas **Ações** da loja, procura na hora, também nas lojas online (o Meli+ do Mercado Livre, o Prime da Amazon, o Clube iFood), e procura de novo quando já tem (os benefícios mudam: para atualizar daqui a meses, ou ver se uma loja sem clube criou um). **Benefícios de todas**, no alto de Mais › Lojas, procura os de todas as lojas que você acompanha de uma vez (uma por rede, também as online), menos as procuradas nos últimos 60 dias, mostrando qual está procurando; **Parar** termina a loja da vez e para. Fica guardado na loja: **Benefícios do …** abre a lista (recolhida). Entra no Uso da IA como **Benefícios do clube**.
- **Desconto** (nas **Ações** de cada loja; com um desconto guardado, fica à vista): o desconto que vale sempre nela, como o do cartão da loja ou um cashback (2%, 3%, 5%, 10% ou outro, de 0,5% a 50%, e como você ganha). O preço com o desconto vale no mais barato de cada item, no total de cada loja e no roteiro, e aparece com a marca «−5%». Nas lojas online, o desconto vale no preço do produto, não no frete. **Tirar** volta ao preço da prateleira. Vale para qualquer loja: também a online que a busca ainda não trouxe e a que você adicionou, que passam a ter o desconto quando aparecem nos preços.
- Em **Cupons do app**, toque em **Tirar foto** (a câmera do app fica aberta para o próximo print, até o **Pronto**) ou em **Escolher prints** da carteira de cupons do app da loja (Bem Panvel, Raia, Meu Atacadão...) e toque em **Digitalizar com IA**. Confira a loja de cada cupom e guarde: eles aparecem em Ofertas como **Seu cupom** e na abertura quando estiverem perto de vencer. Os guardados ficam embaixo, cada um com a lixeira, que apaga (com o **Desfazer** no aviso), e os que passaram do prazo, em **Vencidos (N)**, recolhidos.

O EconomIA não entra na sua conta das lojas: esses apps não têm acesso aberto e pedem código por SMS.

## Mercadinhos e encartes no site

A busca na web lê texto; muitos mercados do bairro publicam as ofertas como **imagem de encarte** no site. Por isso:

- A busca procura também mercadinhos e lojas independentes perto de casa. Se achar o site de uma loja sem nenhum preço, o EconomIA abre o site, baixa o encarte e a IA de fotos lê os preços (até 2 lojas por busca).
- Loja que continua sem preço aparece com o selo **Sem preços** em Mais › Lojas e um aviso nas Ofertas. Toque em **Adicionar site** e cole o endereço da página do encarte (por exemplo `mercadosalles.com.br/ofertas`): a partir da próxima busca, o encarte é lido sempre.
- Também dá para informar o site ao adicionar uma loja que não apareceu, no fim de Mais › Lojas.
- Mercado sem site de ofertas (Koch, Komprão, Atacadão): nas Ofertas, toque em **Encarte ou print de preços**, escolha as fotos ou prints do encarte (até 8: do WhatsApp, do Tiendeo, do app da loja ou da gôndola), diga de qual loja é (as lojas do tipo da aba aparecem logo abaixo do campo: toque numa para preencher) e toque em **Ler com IA**. Os preços valem até a próxima busca.

As ofertas de encarte aparecem com o rótulo "Encarte" e a validade, e os preços entram na comparação da lista e no roteiro.

## Primeiro o que não gasta IA

A busca começa pelo que não gasta IA e só chama a IA para o que faltar (o passo a passo também está no fim de Mais › Lojas):

1. **Lojas perto de casa, pelo mapa.** A localização da zona Casa do Home Assistant e o OpenStreetMap dizem quais farmácias, mercados e pet shops existem perto, com endereço e distância certos (de rede, a filial mais perto). Com uma chave do Google Places em Mais › Configurações › Integrações › Mais fontes de preço, entra também o Google Maps, que tem as lojas pequenas e o site de cada uma. Atualiza uma vez por semana e quando você toca em Encontrar lojas.
2. **Site das lojas sem site.** Pelo Brave Search (com chave, em Mais › Configurações › Integrações › Mais fontes de preço) e, com a IA ligada, pela busca na web da IA. Uma vez por mês.
3. **Site da loja.** O site de cada loja cadastrada ou achada na busca é testado uma vez por semana. Se a loja usa VTEX e o robots.txt permite, o preço vem direto da loja que atende o seu CEP (Giassi, Angeloni e outros).
4. **Busca do site.** A página de resultados da busca da própria loja, como a da Cobasi.
5. **Páginas de produto.** Se o site não deixa programas usarem a busca, mas libera as páginas de produto (como o Bistek), o EconomIA baixa uma vez por dia a lista de produtos que a loja publica, acha os itens da sua lista pelo nome e lê o preço na página de cada produto. Esse é o preço padrão do site, que pode variar de loja para loja.
6. **Página de ofertas do site.** Loja pequena que mostra os produtos com preço na própria página (como a Drogaria Floresta) tem o preço lido dali, no máximo a cada 12 horas.
7. **Amazon, Google Shopping e Mercado Livre**, pelo SerpApi, e **Shopee** e **AliExpress**, pelas APIs de afiliados deles, com as chaves em Mais › Configurações › Integrações › Mais fontes de preço.
8. **Folheto da semana** e **Instagram** das lojas que você acompanha e que não têm preço pelo site (veja abaixo). A IA lê cada um uma vez.
9. **IA**: busca na web com a lista de lojas do mapa, para ofertas, cupons, marketplaces e os preços que faltam, avisada das lojas que já têm preço. Depois, o encarte do site das lojas que você cadastrou e uma última pergunta só sobre os itens sem preço.

Com a IA desligada, o Buscar faz só o que não usa IA e aproveita os folhetos já lidos. O EconomIA respeita o robots.txt de cada site e não dribla bloqueio. O site de uma loja, o encarte e as páginas de produto só abrem na internet: um endereço (ou um redirecionamento) que leva à rede da casa, como o roteador ou o Home Assistant, não abre.

## Folhetos de encarte

Toda loja que você acompanha e que não tem preço pelo site, como Komprão e Atacadão, tem o folheto da semana procurado sozinho no Kimbino, no Portafolhetos, no Seus Folhetos e no Catálogos Ofertas (que tem o da Droga Raia e de outras redes), logo depois do site. Não precisa configurar nada (dá para desligar em Mais › Configurações › Opções). Até 3 lojas com folheto novo por busca. A IA de fotos lê cada folheto uma vez, e as ofertas ficam guardadas até ele vencer. Os itens da sua lista que aparecem no folheto ganham preço, inclusive os que você adicionar depois, sem IA. Quando a loja tem vários folhetos regionais (o Atacadão tem um por região), a IA olha só a capa de cada um e escolhe os que valem para a sua cidade.

## Mais fontes de preço (opcional)

O EconomIA já procura os preços sem nada disto. Quem quer mais preços e mais lojas liga um destes serviços em **Mais › Configurações › Integrações › Mais fontes de preço**, cada um com uma chave sua: **Shopee**, **AliExpress**, **SerpApi**, **Google Places**, **Brave Search** e **Instagram**.

O cartão começa fechado. Aberto, cada serviço é uma linha, com **Ligado**, **Desligado** ou **Com erro** ao lado do nome. **Com erro** quer dizer que a chave guardada foi recusada ou, no Mercado Livre, que falta autorizar. Toque na linha para ver onde fica a chave e colar aqui. Os serviços ligados ficam no alto, e o **Procurar** das Configurações acha cada um pelo nome.

## Instagram (opcional)

Muito mercado do bairro posta o encarte da semana só no Instagram. Com a integração ligada, o EconomIA olha os posts das lojas que você acompanha pela API oficial do Instagram (Business Discovery). Post de oferta dos últimos 8 dias (pela legenda: "ofertas", "promoção", "válidas", "fim de semana", "R$"…) é lido uma vez pela IA de fotos, e os preços ficam guardados até a validade do encarte. Raspar o Instagram sem a API não é permitido pelas regras dele, por isso precisa da chave.

O que precisa, uma vez:

1. **Conta profissional no Instagram.** No app do Instagram: perfil › ☰ › Tipo de conta e ferramentas › Mudar para conta profissional › Criador (ou Empresa). Pode ser a sua conta ou uma conta nova só para isso.
2. **Página no Facebook ligada a ela.** No Facebook, crie uma página (pode ser vazia, por exemplo "EconomIA da Ana"). Nas configurações da página, em Contas vinculadas › Instagram, conecte a conta do passo 1.
3. **App da Meta.** Em developers.facebook.com › Meus apps › Criar app, escolha o uso "Outro" e o tipo "Empresa". O app fica em modo de desenvolvimento, só para você; não precisa de análise da Meta.
4. **Chave de acesso.** No Explorador da Graph API (developers.facebook.com/tools/explorer), escolha o app, peça um token de usuário com as permissões `pages_show_list`, `pages_read_engagement`, `instagram_basic`, `instagram_manage_insights` e `business_management`, toque em Gerar e marque a página e a conta do Instagram.
5. **Chave que dura.** A chave do Explorador vale umas horas. No Depurador de token (developers.facebook.com/tools/debug/accesstoken), cole a chave e toque em "Estender token de acesso": ela passa a valer 60 dias. Para uma chave que não vence, crie um usuário do sistema em business.facebook.com › Configurações do negócio › Usuários do sistema, dê a ele a página e a conta do Instagram, e gere a chave com validade "Nunca" e as mesmas permissões, mais `ads_read` (a Meta pede essa a mais quando a página foi dada pelo Gerenciador de Negócios).
6. Em **Mais › Configurações › Integrações › Mais fontes de preço**, abra o **Instagram**, cole a chave e toque em **Salvar e testar**. O teste acha a sua conta do Instagram sozinho e diz até quando a chave vale.

O Instagram de cada loja vem do mapa ou de você: em Mais › Lojas, toque em Adicionar site de ofertas (ou Trocar site) e escreva o @ da loja. Só contas comerciais ou de criador podem ser lidas pela API; se a loja tiver perfil pessoal, o "Como foi testado" avisa. A chave fica em `segredos.json` e nunca volta para a página. Ler o encarte precisa da IA e dos **Folhetos** ligados (Mais › Configurações › Opções).

## Google Places (opcional)

O OpenStreetMap é gratuito, mas pode não ter as lojas pequenas do bairro. Em **Mais › Configurações › Integrações › Mais fontes de preço**, abra o **Google Places** e cole uma chave da Places API (New), criada em console.cloud.google.com › APIs e serviços. O Google pede cartão cadastrado e dá uma cota gratuita por mês; o EconomIA consulta uma vez por semana e quando você toca em Encontrar lojas: as lojas mais perto de cada tipo, a busca por "farmácia", "supermercado"… e o site das lojas que vieram sem site (guardado por 30 dias). São algumas dezenas de pedidos por vez, o que cabe na cota gratuita no uso normal. A chave fica em `segredos.json`.

**De carro, pelo Routes** (1.117.0): ative também a **Routes API** no mesmo projeto e inclua na restrição da chave (os passos estão ali mesmo, em **Como conseguir a chave do Google**). Com ela, o Roteiro mostra os km e o tempo de carro de cada parada e a melhor ordem das lojas (o total de ida e volta), a oferta comparada diz quantos km a mais a loja mais barata pede, e o CorrerIA recebe os km e a ordem. Cada loja é pedida uma vez a cada 30 dias; a casa vai só como o ponto de partida das rotas e não fica guardada. Se o Google recusar o Routes, o Google Places e o Roteiro avisam, e as distâncias ficam em linha reta. O **Salvar e testar** testa as duas.

**Hora de sair do CronologIA** (1.155.0): com a chave guardada, ligue esta opção no **Google Places** (desligada de início) para o CronologIA 1.238.0 ou mais novo avisar a hora de sair para um compromisso. O EconomIA recebe o **Local** do compromisso, acha o lugar no Google (guardado por 30 dias) e pergunta o tempo de carro da casa até lá, com o trânsito. A chave continua só aqui. Precisa da **Routes API** ativa. O Google dá 5.000 consultas grátis por mês de cada tipo; o app conta as dele e para nas 4.500, até o dia 1º. A conta vale para este app: se outro programa usa a mesma chave, as consultas dele não aparecem aqui.

## Reconhecer o mesmo produto nas lojas e ofertas (opcional)

Em **Mais › Configurações › Integrações › IA**, a caixa **Para reconhecer o mesmo produto nas lojas e ofertas** (até a 1.134.0, Para achar parecidos; até a 1.124.0, o cartão Achar as ofertas certas; até a 1.123.0, Comparar pelo sentido) com **Gemini pelo CorrerIA** faz o EconomIA a conferir se uma oferta é mesmo o item da lista pelo sentido do nome (os vetores do Gemini, do Google), além das letras: «Leite integral 1 L» acha o «Leite UHT Integral … 1 litro», e a «Batata palha» não conta como «batata». Vale para os preços das lojas na busca, o preço e as ofertas que o CorrerIA e a Conversa mostram, as **Promoções**, o sensor **oferta da lista** e os preços que o **Esse preço está bom?** já viu. Desligado, é só pelas letras e nenhum nome sai daqui.

O **Gemini pelo CorrerIA** usa a chave do Gemini que fica no CorrerIA e serve a todos os apps. Ele vem escolhido sozinho quando o CorrerIA divide a chave e **Usar com o CorrerIA** está ligado; ao escolher, um pedido de teste diz se deu certo. Só ele faz isso: o Claude não tem os vetores. Sem o CorrerIA, a caixa fica em **Nenhuma**, sem toque, e a frase embaixo dela diz o que fazer: ligar **Usar com o CorrerIA**, aqui, ou, no CorrerIA, ligar **Dividir com os outros apps** em **Configurações › Integrações › Chaves para os apps**. Desde a versão 1.121.0, a chave própria do Gemini não é mais usada: quem a usava passou ao CorrerIA (ou ficou desligado, sem ele), e a chave guardada foi apagada.

Vão só nomes de produtos e de ofertas, nada da casa; cada nome é pedido uma vez e fica guardado. Se o Gemini pedir para esperar ou der erro, a comparação pelas letras continua sozinha. Os pedidos contam no **Uso da IA**, em «Reconhecer o mesmo produto nas lojas e ofertas», o mesmo nome do Uso da IA do CorrerIA.

## Esse preço está bom? (opcional)

Com **Usar IA** ligado, cada oferta tem, nas **Ações**, o **Esse preço está bom?**. A resposta vem embaixo da oferta: **Bom**, **Normal** ou **Caro**, uma linha com o porquê e os links das fontes.

- Primeiro conta o que o EconomIA já viu: com o preço do produto em 3 dias ou mais nos últimos 6 meses (o menor do dia, do mesmo tamanho), a referência é a mediana desses preços.
- Depois, a faixa de preço no Brasil, que a IA **Para pesquisar na internet** procura na web; cada produto e tamanho fica guardado por 7 dias.
- Até 92% da referência é **bom**; de 108% para cima, **caro**; no meio, **normal**.

Desde a 1.125.0 ele usa a mesma IA da busca das ofertas, do Home Assistant ou do CorrerIA (o cartão próprio, preso ao Gemini, saiu). Com **Usar IA** desligado, o botão não aparece e nada sai daqui. Vão só o nome do produto e o tamanho: nada da casa, do CEP nem da cidade. As buscas contam no **Uso da IA**, em «Esse preço está bom?». O CorrerIA e a Conversa respondem o mesmo pela ferramenta `preco_bom`.

## Brave Search (opcional)

Acha o site das lojas que o mapa trouxe sem site, sem IA: o EconomIA busca "nome da loja + cidade" e fica com o primeiro resultado que é o site da própria loja (pula redes sociais, guias, marketplaces e sites de encartes). O site achado é testado na hora. Em **Mais › Configurações › Integrações › Mais fontes de preço**, abra o **Brave Search**, cole uma chave grátis (2.000 buscas por mês), criada em api-dashboard.search.brave.com, e toque em **Salvar e testar**. O app faz uma busca por segundo, só para as lojas sem site, e guarda a resposta por 30 dias. Com a IA ligada, ela procura só as lojas que o Brave não achou. A chave fica em `segredos.json`.

## Lojas

Em **Mais › Lojas**, as lojas ficam em abas: **Farmácias**, **Mercados**, **Pet shops** e **Online**. Cada loja mostra, em ordem: o horário e o endereço, os links (Mapa, site, Instagram), o clube, os recolhidos (Benefícios do clube e **Como foi testado**, com de onde vem o preço e o exemplo achado no teste) e os botões, dois por linha: à vista, o que ela guarda ou pede (**Sou do clube**, o desconto que já tem, **Entrega aqui** e o site de uma loja sem preços) e as **Ações**, que mostram o resto embaixo (**Desconto**, **Benefícios**, **Testar agora** e, na que você adicionou, **Tirar**). Só o que falta (**Sem fonte de preço**, **Sem preços**) fica à vista. **Procurar**, no alto da tela, acha uma loja pelo nome em todas as abas, também nas Inativas; **Abrir tudo** e **Fechar tudo** ficam ao lado dele.

- **De onde vem o preço:** o **Encontrar lojas** testa, sem IA, cada loja que você acompanha, e ela mostra o resultado: **Preço pelo site**, **Preço pela busca do site**, **Preço pelas páginas do site**, **Preço pela página do site**, **Folheto da semana**, **Encarte do Instagram**, **Preço pela busca da IA** ou **Sem fonte de preço**, com um exemplo, dentro de **Como foi testado**. Quando o site da loja barra programas (como a Droga Raia, com erro 403), o EconomIA não força a entrada: o preço vem da busca na web da IA, que pesquisa em seu nome, como o Google e o Claude fazem. **Como foi testado** mostra também o passo a passo, com ✓ e ✗. Uma loja testada depois da última busca diz que os preços dela vêm na próxima. **Testar agora** testa de novo só aquela loja, sem o que ficou guardado. **Só sem fonte de preço** mostra só as que faltam.
- **Sem resposta desde 20/12:** a loja não respondeu em duas buscas seguidas ou mais. Os preços de antes dela continuam na lista, com o dia em que foram vistos. O aviso sai quando ela responde de novo, na busca ou no **Testar agora**.
- **Inativas:** desmarque a loja que não quer acompanhar (também uma que você cadastrou: o folheto e o encarte dela deixam de ser procurados). Ela vai para **Inativas (n)**, recolhida no fim da aba (junto com as lojas de outros grupos da aba, como os mercados sem localização), e sai das ofertas, do roteiro e da procura de folhetos. Dá para testar e marcar de novo.
- **Sem localização:** loja sem endereço no mapa (adicionada à mão ou que veio só de um site, como a Cobasi) fica em Online e conta como loja online. Com a chave do Google, o Encontrar lojas procura onde ela fica (a filial mais perto, até 20 km).
- **Loja que não apareceu:** no fim da lista, escreva o nome, escolha o tipo e, se quiser, o CEP (ele preenche a rua, o bairro e a cidade no **Endereço**; complete o número), o endereço e o site de ofertas, e toque em **Adicionar**. O endereço aparece na linha da loja e vai junto na busca com IA.

## Mercado Livre: categorias (opcional)

Só para quem já tem a chave de desenvolvedor guardada: o Mercado Livre passou a recusar os cadastros novos. Sem a chave, a linha **Mercado Livre** não aparece no **Mais fontes de preço**. Os preços do Mercado Livre vêm pelo **SerpApi** (veja abaixo), sem esse cadastro.

Confere se o produto achado é mesmo o item da lista, pela categoria que o Mercado Livre daria a ele. É grátis e não lê nada da sua conta: o EconomIA só pergunta a categoria de nomes de produto. O **Apagar** tira a chave e a linha.

1. Abra o DevCenter do Mercado Livre, `https://developers.mercadolivre.com.br/devcenter`, entre com sua conta e abra a sua aplicação.
2. Em **URIs de redirect**, ponha `https://www.google.com`. Em **Fluxos OAuth**, deixe o **Authorization Code** e marque o **Refresh Token**: é ele que deixa o EconomIA renovar o acesso sozinho. O PKCE fica desmarcado.
3. Em **Negócios**, marque **Mercado Livre**. Nas **Permissões**, escolha **Leitura** em Usuários e **Sem acesso** nas outras. Os avisos (Catalog, Shipments, Promotions…) ficam desmarcados.
4. Em **Mais › Configurações › Integrações › Mais fontes de preço**, abra o **Mercado Livre**, cole o App ID e a Chave secreta, com a mesma URL de retorno, e toque em **Salvar**.
5. Toque em **Autorizar no Mercado Livre** e aceite. A página que abrir tem `code=TG-…` no endereço: copie o endereço inteiro, cole no EconomIA e toque em **Conectar**. O código vale só alguns minutos.

O App ID, a chave e o acesso ficam só no Home Assistant, em `segredos.json`.

## Shopee

Em **Mais › Configurações › Integrações › Mais fontes de preço**, abra a **Shopee** e informe o App ID e a senha (Secret) da Open API, que você pega em affiliate.shopee.com.br › Open API. Toque em **Salvar e testar**. A partir daí, os preços da Shopee vêm direto da Shopee, sem IA, com o link do produto. A Shopee não informa o frete antes do carrinho, então o preço aparece com "+ frete". As chaves ficam só no Home Assistant, em `segredos.json`, e a senha não aparece de novo no painel.

## AliExpress

Em **Mais › Configurações › Integrações › Mais fontes de preço**, abra o **AliExpress**, informe o **App Key** e o **App Secret** da API de afiliados do AliExpress e toque em **Salvar e testar**. Para ter as chaves: crie a conta de afiliado em portals.aliexpress.com, entre em openservice.aliexpress.com com a mesma conta, cadastre-se como desenvolvedor afiliado e crie um app (App Management): o App Key e o App Secret ficam na página do app. O cadastro é grátis; a aprovação do app pode levar alguns dias.

Ligada, a busca pega os preços do AliExpress direto de lá, sem IA, em reais e com o envio para o Brasil, com o link do produto. Entram só os produtos com avaliação positiva de 90% ou mais e com as palavras do item no nome. O AliExpress marcado na aba Online de **Mais › Lojas** é o que liga a busca: salvar as chaves já marca, e desmarcar para de procurar. O frete só aparece no carrinho, então o preço vem com "+ frete". As chaves ficam só no Home Assistant, em `segredos.json`, e o App Secret não aparece de novo no painel.

## SerpApi (Amazon, Google Shopping, Mercado Livre e Reclame Aqui)

Em **Mais › Configurações › Integrações › Mais fontes de preço**, abra o **SerpApi**, cole a chave do [SerpApi](https://serpapi.com/users/sign_up?plan=free) (o plano grátis dá 250 buscas por mês) e toque em **Salvar e testar**. Embaixo aparece quantas buscas do mês já foram usadas e quantas restam. Cada item da lista gasta uma busca em cada um dos três ligados: a Amazon, o Google Shopping e o Mercado Livre.

- **Amazon Brasil na busca de preços**: pega os preços da Amazon Brasil para o CEP da casa, sem IA, com o link direto do produto. Se você marcou **Amazon Prime** em *Sou do clube*, os itens elegíveis ao Prime entram com frete grátis; os outros ficam com "+ frete". A Amazon marcada na aba Online de **Mais › Lojas** liga a busca; desmarcar lá para de procurar.
- **Google Shopping na busca de preços**: busca no Google Shopping Brasil os preços dos marketplaces ativos e das lojas físicas acompanhadas que não responderam direto pelo site, sem IA.
- **Mercado Livre na busca de preços**: pega os preços do Mercado Livre, sem IA, com o link do anúncio. Só entram produtos novos, e a propaganda fica de fora. O frete aparece quando é grátis; nos outros, o preço vem com "+ frete". O Mercado Livre marcado na aba Online de **Mais › Lojas** liga a busca. Quem já tinha a chave com a Amazon e o Google Shopping ligados começa com ele ligado também.
- **Reclame Aqui**: a nota das lojas da internet, no **Comparar preço** (veja abaixo). Cada loja nova conta uma ou duas buscas, e a nota fica guardada por 30 dias.
- Para economizar buscas do mês, cada item pesquisado fica guardado por 12 horas no Home Assistant. A chave fica só em `segredos.json` e nunca volta para a página.

### A loja no Reclame Aqui

Com a chave do SerpApi, a janela da loja (veja **Site novo**, abaixo) mostra também, do Reclame Aqui, a nota de 0 a 10, a reputação (RA1000, Ótima, Boa, Regular, Ruim…), quantas reclamações a loja tem e quanto ela resolve. **Ver reclamações** abre a página da loja no Reclame Aqui, e **Abrir na loja**, o produto.

O app reconhece a loja pelo site dela e, sem o site, pelo nome igual. Na dúvida, diz que não achou, para não mostrar a nota de outra empresa. Ao SerpApi vai só o nome ou o site da loja.

## Site novo

Loja falsa costuma ter site novo. Por isso o app vê desde quando existe o site de cada loja da internet que aparece nos preços, no registro público dos endereços: o Registro.br, nos sites .br, e a Verisign, nos .com e .net. Não precisa de chave nem de IA, e só o endereço da loja vai para lá.

- **Menos de 6 meses**: a oferta ganha a etiqueta **Site novo**, em vermelho. O preço continua na lista, mas não conta como o menor, não vira o Destaque e fica por último nas Ofertas. Se você já tinha escolhido essa loja para um item, a escolha vale, com a etiqueta.
- **A janela da loja**: no **Comparar preço** de uma oferta, toque numa loja da internet. A janela mostra o preço, desde quando o site existe e o **Abrir na loja**.
- **Quando não dá para saber**: o preço que veio do Google Shopping sem o site da loja, a loja dentro de uma plataforma (como o Mercado Livre ou a Shopify), os sites com outro final e o registro que não respondeu. A janela diz, e nada muda na oferta.

A data fica guardada no Home Assistant por um ano. A de um site novo é vista de novo todo mês. O app pergunta por poucos sites de cada vez, depois das buscas: uma loja que acabou de aparecer pode levar alguns minutos para ganhar a etiqueta. Um site antigo não é garantia: confira também a nota da loja.

## Compras online

A aba **Online** compara iFood, Rappi, Mercado Livre, Amazon e os outros marcados na aba **Online** de **Mais › Lojas**: desmarcar um leva para **Inativas**, no fim, e marcar de novo traz de volta. As assinaturas que dão frete grátis (Amazon Prime, Meli+, Clube iFood) ficam no **Sou do clube** de cada uma, na mesma lista; valem só para os produtos elegíveis, e o frete de cada item já conta isso. A aba aparece com **Online** marcado em Mais › Configurações › Casa.

- **iFood e Rappi**: trazem os preços dos mercados, farmácias e pet shops do bairro no app, com a taxa de entrega somada. O preço no app pode ser maior que no balcão. Com Clube iFood, a taxa fica zerada nas lojas participantes; os cupons pessoais do Clube entram pelo print, em Cupons do app.

- O preço considerado é o **preço mais o frete** para o seu CEP. Kits aparecem com o preço por unidade.
- Prime e Meli+ dão frete grátis só nos produtos elegíveis (na Amazon, os com selo Prime). O frete de cada item já vem com a assinatura considerada.
- No Agora, cada item mostra se **compensa pedir** ou se é melhor **comprar na loja**. Se o pedido chegaria depois de o item acabar, o EconomIA sugere comprar na loja agora e diz até quando pedir da próxima vez.
- Só entram lojas oficiais ou vendedores bem avaliados. Importados ficam marcados, e remédios de receita ficam só nas farmácias.
- **Mercados da região que entregam** (ligado no alto da aba Online de Mais › Lojas, com a distância): mercados fora do raio que vendem pelo site ou app e entregam no seu CEP, como o Bistek, aparecem em Online, separados dos marketplaces. Quando a taxa só aparece no carrinho, o preço vem com "+ frete".
  - **Distância dos mercados que entregam** (logo abaixo, só com o interruptor ligado): até 10, 15, 20, 30 ou 50 km, ou o **Outro**, com o número que você quiser até 50, sempre mais que a distância da casa (de começo, 15 km). O app procura no mapa os mercados entre a distância da casa e essa, e pergunta ao site de cada um se entrega no seu CEP (a consulta de entrega dos sites de mercado; vale por uma semana, e de novo ao mudar a distância ou no **Encontrar lojas**).
  - Em **Mais › Lojas › Online**, cada um aparece em **Mercados da região que entregam**, com a distância: **Entrega no seu CEP** (o site confirmou: os preços vêm direto do site na busca), **Sem preços · Não sei se entrega no seu CEP** (o site não diz; **Como foi testado** mostra o porquê) ou, em **Inativas**, **Não entrega no seu CEP**. **Entrega aqui**, com a caixinha como o Sou do clube, confirma à mão (a busca com IA passa a procurar os preços dele); desmarcar desfaz.
  - Um mercado com loja no raio da casa fica só na aba dele (do bairro); com a loja mais longe, aparece também em Online.
  - As redes de mercado com loja online (Bistek, Fort, Atacadão, Giassi, Angeloni) são procuradas também pelo nome (no OpenStreetMap e, com a chave, no Google), porque o mapa perto de casa traz só as lojas mais perto. O **Encontrar lojas** diz quantos achou.
- **De quando é o preço**: o cartão mostra a hora dos preços. O preço que não veio na última busca diz o dia em que foi visto, como «visto em 21/12». Preço da busca na web aparece marcado para você conferir no link: a Amazon, por exemplo, muda o preço várias vezes por dia, e o Google Shopping costuma estar atrasado.

## Lista por voz

Em **Mais › Configurações › Integrações › Lista do Home Assistant**, escolha a lista de tarefas que o EconomIA deve acompanhar (por exemplo, a **Lista de compras**). A partir daí:

- O que você pedir ao Assist, como "adicione café na lista de compras", aparece no Agora em até um minuto.
- Marcar um item como concluído na lista do Home Assistant conta como **Comprei hoje** no EconomIA: a compra do dia entra, a **Reposição** dele recomeça e o consumível do InventarIA passa a contar de hoje. O **Comprei hoje** do EconomIA conclui o item lá. Marcou por engano? Reabra o item lá no mesmo dia: a compra sai do EconomIA também, e a Reposição volta a contar de onde estava. Com o InventarIA 1.225.0 ou mais novo, o consumível também.
- Apagar um item na lista do Home Assistant tira do Agora (fica no **Histórico**), e **Tirar da lista** no EconomIA tira de lá.
- Trocar o nome de um item na lista do Home Assistant troca aqui também, com as compras de antes.
- **Com a Alexa** (1.158.0): a integração **Alexa Devices** do Home Assistant (2026.7 ou mais novo) traz as listas da Alexa, e a de compras aparece no **Sincronizar com**. O **Como usar a lista da Alexa**, no mesmo cartão, tem os passos: a verificação em duas etapas da conta da Amazon com um aplicativo autenticador, a integração e a escolha da lista. Depois, o que alguém pedir à Alexa entra na lista da casa, e o que for marcado ou tirado de um lado muda no outro. O EconomIA acompanha uma lista por vez: ao escolher a da Alexa, a de antes para de sincronizar.
- O que o CorrerIA (WhatsApp, Claude e Gemini) põe na lista vai para a lista do Home Assistant na hora.
- O que você adicionar no EconomIA vai para a lista do Home Assistant, e os itens que estão acabando entram sozinhos (dá para desligar as duas coisas).

Também dá para usar uma lista do **Google Tasks** conectada ao Home Assistant pela integração Google Tasks. Ela é atualizada pelo Home Assistant a cada 30 minutos.

## Uso da IA e sensores

Em **Mais › Configurações › Integrações › Uso da IA**: os pedidos à IA de hoje, dos últimos 7 dias e do mês, o gráfico por dia, o tipo de uso, com o nome do que é (Pesquisar preços da lista na internet, Pesquisar de novo os itens sem preço, Ler os encartes das lojas, Ler a lista de uma foto ou mensagem, Ler a lista de compras falada, Ler os cupons de desconto de um print, Ler a nota ou o cupom fiscal da compra, Achar o site de cada loja, Avaliar um produto pelas avaliações, Reconhecer o mesmo produto nas lojas e ofertas, Conferir se o preço está bom, Achar os benefícios do clube de uma loja, Conversa por chat e Testar a IA; 1.134.1: os mesmos nomes vão para o Uso da IA do CorrerIA, como «EconomIA: Ler os encartes das lojas»), os erros e os recusados pelo limite, as notas de onde ver o consumo e, no fim do cartão, os **Últimos pedidos**. A ordem é a do CorrerIA: os números, as barras com os dias, o **Custo pelo CorrerIA**, a dobra **Onde ver o consumo e o saldo** (fechada de início) e os **Últimos pedidos**. O tipo de cada pedido aparece nos Últimos pedidos e na lista do custo; o **Em 7 dias** saiu (1.134.1). O **Custo pelo CorrerIA** aparece quando há pedidos pelo Claude ou pelo Gemini do CorrerIA: o custo de hoje, dos 7 dias e do mês (abaixo de 1 centavo, «US$ 0») e a lista do mês por tipo, com o valor e os tokens, cada linha com o nome do app («EconomIA: Conversa», 1.134.1). O CorrerIA estima o custo; embaixo dele não há nota (1.134.1). Com as IAs em uso todas pelo CorrerIA, a nota diz que o consumo e o custo ficam no Uso da IA do CorrerIA; as notas de cada provedor (o Gemini no Google AI Studio, o Claude no Claude Console, a OpenAI no painel dela) são só para a IA que o app chama pelo Home Assistant. Para gastar menos do limite, desligue em **Mais › Configurações › Opções** a busca extra dos itens sem preço e a leitura automática de encartes. No computador, o cartão ocupa a largura toda: o histórico à esquerda e os **Últimos pedidos** à direita, já abertos (1.141.0).

**Sensores › Criar sensores** vem desligado e não depende da IA. Ligado, o app cria no Home Assistant os sensores abaixo, que aparecem listados embaixo da chave (desligado, apaga todos):

- `sensor.economia_ia_hoje` (com o **Usar IA** ligado): as chamadas de IA de hoje, com os detalhes nos atributos;
- `sensor.economia_melhor_loja`: a loja onde a lista toda sai mais barata (entre as lojas acompanhadas, a que tem preço de mais itens e, entre elas, a de menor total, com a quantidade de cada item e o clube das lojas de que você é sócio), com `total`, `itens` (com preço lá), `faltam` (sem preço lá), `economia` (contra a média das lojas), `distancia_km`, `segunda` (a outra loja mais barata) e `atualizado` (a última busca); as lojas online ficam de fora;
- `binary_sensor.economia_oferta`: ligado quando uma oferta das lojas acompanhadas bate com um item da lista (as escondidas ficam de fora), com `itens`, `maior_desconto` e `ofertas` (o item, a oferta, a loja, o preço, o preço normal, o desconto e a validade);
- `sensor.economia_hora_de_repor` (1.124.0): quantos itens da **Reposição** estão na hora de repor e ainda não estão na lista (o **Para repor** do Agora e do Relatório conta também os dos próximos 7 dias). Os atributos: `itens` (o nome e `desde`, o dia em que ficou na hora, o mais antigo primeiro) e `proximos_7_dias` (o nome e `quando` volta, os que voltam na semana);
- `sensor.economia_gasolina` (1.124.0, com os **Postos de combustível** ligados): o preço médio da gasolina do mês na sua cidade, em R$/L, o mesmo do gráfico **Combustível**; sem preço, fica desconhecido. Os atributos: `etanol` (o preço médio), `abasteca_com` (`etanol` quando ele custa até 70% da gasolina; senão `gasolina`) e `variacao_mes` (em %, contra o mês de antes; vazio sem ele). Desligar os Postos tira o sensor do Home Assistant.

Eles mudam em até um minuto depois de uma busca ou de uma mudança na lista, e o app manda de novo a cada 15 minutos. Quando o Home Assistant reinicia, ele esquece os sensores: o app confere a cada 5 minutos e, se sumiram, manda todos de novo na hora. Exemplos de automação:

```yaml
triggers:
  - trigger: state
    entity_id: binary_sensor.economia_oferta
    to: "on"
actions:
  - action: notify.mobile_app_celular_da_ana
    data:
      title: "Oferta da lista"
      message: >-
        {% set o = state_attr('binary_sensor.economia_oferta', 'ofertas')[0] %}
        {{ o.produto }} por R$ {{ o.preco }} no {{ o.loja }}.
```

```yaml
triggers:
  - trigger: zone
    entity_id: person.ana
    zone: zone.mercado
    event: enter
conditions:
  - condition: numeric_state
    entity_id: sensor.economia_hora_de_repor
    above: 0
actions:
  - action: notify.mobile_app_celular_da_ana
    data:
      title: "Hora de repor"
      message: >-
        {{ state_attr('sensor.economia_hora_de_repor', 'itens') | map(attribute='nome') | join(', ') }}
```

## Memória da IA

Em **Mais › Configurações › Integrações › Memória da IA** (com o Usar IA ligado) você escreve o que a IA deve lembrar em toda conversa: "o café é sempre o da marca azul", "a feira é no sábado". É **uma memória só, da casa, compartilhada por todos os apps** da família: o que você escreve aqui vale na Conversa e na leitura por IA dos outros apps, e o que foi escrito neles aparece aqui, com o nome do app. Cada frase tem o **Apagar**. São até 60 frases de 240 letras.

A memória fica na pasta share do Home Assistant (`share/familia/memoria_ia.json`), fora dos apps: funciona com um app só instalado, e não precisa do CorrerIA. Ela não entra no Exportar nem no Começar do zero de um app (é de todos); apague as frases pelo cartão.

## Histórico de preços

A cada busca, o app guarda o menor preço de cada item da lista, um por dia (desde a versão 1.58.0). No **Agora**, o item com dois dias ou mais ganha o bloco **Histórico de preços**: fechado, diz o preço de hoje contra a média; aberto, mostra o gráfico, o menor, o maior e a média. Com menos de uma semana de preços, o app avisa que ainda é cedo para dizer se é promoção de verdade. O histórico entra no Backup; no Exportar, não. O preço que você pagou entra pelo **Quanto pagou?**, no aviso do **Comprei hoje**, ou pelo CorrerIA, ao anotar uma compra (diga quanto pagou, no total ou em cada unidade, e onde, ou mande a foto da nota): o app guarda e o histórico passa a dizer o que você pagou. A foto da nota ou do cupom de compra, mandada na conversa do CorrerIA, é lida pela IA (a loja, o dia, o total e o preço de cada item; o CPF e o nome ficam de fora) e nada é anotado antes do seu Sim.

## Gráficos

Em **Mais › Gráficos** (1.112.0), cada gráfico responde uma pergunta e tem uma frase embaixo: em verde o que está bom, em vermelho o que pede atenção, e o que fazer.

- **Pago acima do menor preço** (você está pagando o menor preço que o app acha?): as compras dos últimos 12 meses com o preço pago, as que saíram no menor preço do dia (até 2% acima) e as outras, mês a mês. A frase diz quantas saíram no menor preço nos últimos 3 meses, quanto você pagou a mais e em quais itens.
- **Economia de verdade** (quanto você economizou comprando onde é mais barato?): o que você pagou contra a média das lojas no mesmo dia, mês a mês. Só vale o preço da mesma unidade: um preço pago muito longe do das lojas (outro tamanho, duas unidades) fica de fora.
- **Gasto por mês e por loja** (você está gastando mais ou menos que antes?): o total de cada mês, nas 3 lojas onde você mais gasta e o resto em **Outras**; a frase compara o último mês fechado com a média dos 3 meses antes.
- **Reposição: real × planejada** (os itens duram o que a Reposição diz?): para cada item da Reposição com 2 compras ou mais, de quanto em quanto tempo ele volta de verdade contra o **A cada**. O que acaba antes fica em vermelho: diminua o intervalo; o que dura mais: aumente.
- **Combustível** (está subindo? etanol ou gasolina?): a média da gasolina e do etanol de cada mês na sua cidade, pela ANP. Só com os **Postos de combustível** ligados; a frase diz se compensa o etanol (até 70% da gasolina).

No computador, os gráficos ficam dois por linha. Cada cartão abre e fecha pela seta, e o aparelho lembra os fechados; no alto, **Abrir tudo** e **Fechar tudo** (1.123.0).

Sem histórico, o gráfico não aparece: o cartão diz o que falta (por exemplo, «O gráfico aparece com 2 compras com o preço pago.»). O preço pago entra pelo **Quanto pagou?** do **Comprei hoje** ou pelo CorrerIA.

**Ordem dos cartões** (1.122.0), o botão no fim da tela, como no ResolvIA: uma linha por gráfico, com o ícone, o nome, a alça e a chave **Mostrar**. Para mudar a ordem, segure a alça (os seis pontinhos) e arraste. Desligado, o gráfico sai da tela e fica apagado na janela, no lugar dele. **Voltar à ordem de sempre** volta só a ordem (os desligados continuam desligados) e fica apagado quando a ordem já é a de sempre. A ordem e os desligados valem para todos da casa, no celular e no computador, e continuam depois do **Começar do zero**; um gráfico que chegar numa versão nova entra no fim, ligado. O **Combustível**, sem os Postos, não aparece nem na janela. O Relatório tem a ordem dele (veja abaixo).

**De onde vêm os números**: o preço pago (o **Quanto pagou?** e o **Comprei** do CorrerIA), o menor preço e a média das lojas de cada busca (o histórico de preços), as compras da lista e do histórico, a Reposição, o total de cada compra e o preço da ANP de cada mês. O total de cada compra fica em `gastos.json`: a nota lida pelo CorrerIA vale pelo dia na loja; sem nota, o total da compra e os preços pagos; 400 dias. O preço da ANP de cada mês fica em `combustivel_mes.json`, 36 meses. Os dois ficam no Home Assistant, entram no backup e saem no **Começar do zero**.

## Relatório

Em **Mais › Relatório** (1.112.0; o endereço `#/relatorio` abre direto): o cartão do EconomIA, os números do mês (o gasto, o pago a mais e a economia dos últimos 3 meses, quantos itens estão no **Para repor** e, com os Postos, a gasolina), os mesmos gráficos com a frase de cada um e, no fim, a marca da CorrerIA Code.

- No alto, o **Filtros**, com o **Mostrar itens**: fecha pelo título, com o escolhido ao lado, e o aparelho lembra. Embaixo dele, sempre à vista, o **Baixar PDF**. Os cartões do Relatório não fecham.
- **Baixar PDF**: o servidor faz o PDF, igual à tela, na cor do app (`economia-relatorio-AAAA-MM-DD.pdf`). Com todos os cartões escondidos, fica desligado.
- **Mostrar itens**: desligado de início. Ligado, o relatório e o PDF levam a lista, cada item com a loja e o preço mais barato. O aparelho lembra.
- Trocar o **Mostrar itens** não pisca: o relatório fica à vista e é trocado quando o novo chega.
- **Ordem dos cartões** (1.151.0), no fim: a mesma janela dos Gráficos, com o **Resumo** (os números do mês), cada gráfico e, com o **Mostrar itens** ligado, os **Itens**. O PDF sai na mesma ordem e sem os escondidos. Vale para todos da casa e não muda a ordem dos Gráficos.

## CorrerIA (opcional)

O **CorrerIA** é o app da família que põe os apps da casa no WhatsApp e em qualquer IA com MCP (o Claude, o Gemini, o ChatGPT…). Em **Mais › Configurações › Integrações › CorrerIA**, ligue **Usar com o CorrerIA**: o EconomIA aparece sozinho no CorrerIA (o app CorrerIA precisa estar instalado no Home Assistant). Vem desligado e não depende da IA daqui. Embaixo da chave, o cartão diz «Veja e mude a lista de compras pela Conversa do CorrerIA, pelo WhatsApp ou por outra IA.»; ligado, mostra o último uso ou, sem nenhum, «Nenhum pedido. Faça um pedido na Conversa do CorrerIA.».

Pelo CorrerIA dá para ver a lista com o preço mais barato de cada item, perguntar onde um produto está mais barato, saber se o preço de hoje é bom de verdade (o **histórico de preços**: o app guarda o menor preço de cada item da lista a cada busca, desde a versão 1.58.0), ver as ofertas (por tipo de loja, loja ou produto, só as da lista, pelo maior desconto ou pelo menor preço) e os cupons, ver os **itens da lista em oferta** agora (com a loja, o preço, o de antes e até quando), pôr e tirar itens da lista, anotar compras, mudar a quantidade e onde comprar (mercado, farmácia ou pet shop) de um item, criar uma lista pronta, guardar um cupom que você recebeu, ver as lojas e deixar de acompanhar uma (ou voltar) e começar a busca de preços sem abrir o app. Uma compra de vários itens vai num pedido só, com o total («comprei o café, o leite e o arroz no Mercado Solaris, deu 70 reais»). As mudanças seguem as mesmas regras da tela: o item tirado fica no histórico e volta com as compras. Os preços são os da última busca do app. A tela avisa "Sua lista foi atualizada pelo CorrerIA", e o quadro mostra o último uso. Desligar fecha o acesso na hora.

O **Adicionar** do CorrerIA (o botão ao lado do Tela cheia) mostra o que dá para criar aqui: um **item** da lista de compras e uma **reposição**. O toque abre a janela de cadastro do próprio EconomIA por cima do CorrerIA, a mesma do app, com os atalhos do Agora (o Histórico, o Código de barras e as fotos). O item entra na lista aberta. Salvou, a janela fecha; o **Adicionar e abrir outro** adiciona e deixa a janela aberta para o próximo, e o CorrerIA mostra o que entrou. O X, o Cancelar, o Esc e o Voltar fecham sem salvar (com a pergunta, se você mudou algo). Com as listas prontas ligadas e nenhuma lista criada, o item não aparece. O CorrerIA só abre a janela depois de você abrir o EconomIA uma vez; antes disso, ele leva você ao app, já no lugar de adicionar.

Também dá para ver e mudar as **opções** (o CEP, que pelo CorrerIA só se troca: o número e o endereço da casa nunca saem do app; o raio, os tipos de loja, os mercados que entregam e a distância deles, a casa, as listas prontas, os encartes, a Reposição pelos outros apps, o Criar backup sozinho, os avisos no celular e os sensores), **esconder uma oferta** ou mostrar de novo, pôr ou tirar uma palavra do **Nunca mostrar**, ligar o **preço de clube** de uma loja, pôr ou tirar o **desconto fixo** de uma loja, **escolher a loja** de um item (ou voltar ao mais barato), apagar um cupom guardado, tirar um item da Reposição, renomear, recomeçar ou apagar uma **lista pronta** e **fazer um backup**.

**O que está ligado** (1.110.1): o `correria.json` leva `recursos`, o que está ligado aqui, para o CorrerIA, e a lista de ferramentas segue as mesmas chaves:

| Recurso | A chave no EconomIA |
|---|---|
| `online` | **Online** em Configurações › Casa (os tipos de loja) |
| `shopee` | a Shopee marcada em Mais › Lojas › Online, com as chaves em Integrações (e o Online ligado) |
| `postos` | **Postos de combustível** em Configurações › Casa; desligado, sai o `economia_combustivel`, e o `economia_indicadores` deixa de fora a `gasolina` e o gráfico do combustível |
| `repor` | **Remédios do CronologIA** ou **Consumíveis do InventarIA** em Opções › Reposição |
| `folhetos` | **Folhetos** em Mais › Configurações › Opções |
| `reclame_aqui` | a chave do SerpApi em Integrações › Mais fontes de preço; sem ela, sai o `economia_reclame_aqui` |
| `ia` | **Usar IA**; desligado, saem o `economia_ler_arquivo` e o `economia_avaliar_produto` (e o sensor da IA) |

**Preços e ofertas pela IA** (1.114.0): o `economia_preco`, o `economia_lista` e o `economia_ofertas` dizem o tamanho, o preço por quilo, litro ou unidade e o dia da busca de cada preço. Uma oferta só conta quando é o produto mesmo, pela regra do Buscar item («leite» não é o leite condensado, «ovo» não é o achocolatado com «ovo» no nome); com o tamanho no item («Arroz 5 kg»), a de outro tamanho vem à parte, para comparar pelo preço por medida. A oferta vencida sai. O item da lista é achado também pelo plural, sem acento ou com um erro de digitação; com mais de um parecido, a IA traz cada um e pergunta qual. As 25 perguntas de teste ficam em `tests/ia/perguntas.json`.

**De quando é o preço e a loja no Reclame Aqui** (1.153.0): o `economia_lista` diz o dia do preço que não veio na última busca, e o `economia_lojas`, desde quando uma loja não responde. O `economia_reclame_aqui` traz a nota, a reputação e as reclamações de uma loja, pelo nome ou pelo site, com a chave do SerpApi.

**Site novo** (1.156.0): o `economia_site_da_loja` diz desde quando o site de uma loja existe, pelo nome ou pelo endereço, sem chave nenhuma. No `economia_lista`, no `economia_preco` e no `economia_ofertas`, o preço de um site com menos de 6 meses vem marcado e fora do mais barato; o `economia_promocoes` e o `binary_sensor.economia_oferta` não trazem essas ofertas.

**De graça na Farmácia Popular** (1.157.0): o `economia_lista`, o `economia_preco`, o `economia_reposicao` e o `economia_ofertas` dizem quando um remédio está na lista do programa, para que ele serve e o que levar.

**Avaliar** (1.111.0): o `economia_avaliar_produto` faz o Avaliar da tela pela conversa (com `comparar_com`, contra o item de agora); some com o **Usar IA** desligado.

**Indicadores** (1.112.0): o `economia_indicadores` é a fonte para «análise», «como estamos», «o que piorou» e «estou gastando mais?». Devolve `{app, em, itens, mensal}`: cada item com `id`, `titulo`, `valor`, `unidade`, o `sinal` (`bom`, `ruim` ou `neutro`) e o `detalhe` (a frase da tela), e os 12 meses em `mensal`. Com `graficos: true`, também `graficos`: os números de cada gráfico, em poucas linhas. Só ler os números não conta como uso no CorrerIA; com os gráficos, conta.

| `id` | O que é |
|---|---|
| `gasto_mes` | o gasto do mês até agora (o sinal compara o último mês fechado com a média dos 3 antes) |
| `pago_acima` | quanto você pagou acima do menor preço achado, nos últimos 3 meses |
| `economia` | a economia contra a média das lojas, nos últimos 3 meses |
| `repor_antes` | os itens da Reposição que acabam antes do previsto |
| `hora_de_repor` | os itens da Reposição na hora de repor que não estão na lista |
| `gasolina` | a média da gasolina no mês, pela ANP (só com os Postos ligados) |
| `mercado` | só no `mensal` (1.115.0): o gasto do mês em mercados (supermercado, atacarejo, padaria, o mercado da região que entrega) |
| `farmacia` | só no `mensal` (1.115.0): o gasto do mês em farmácias e drogarias |
| `petshop` | só no `mensal` (1.115.0): o gasto do mês em pet shops |

O tipo da loja de cada gasto vem da loja no **Onde** (pelo nome, também dentro de um nome maior, como o da nota) ou, de uma loja que o app não conhece, das palavras do nome (farmácia, drogaria; pet; mercado, supermercado, atacadão…). A loja online, o marketplace e a de outro tipo (o posto) ficam só no `gasto_mes`. O mês sem gasto de um tipo não traz o id, como os outros.

**Ler a foto da lista** (1.50.0, com o CorrerIA 1.24.0): mande no CorrerIA a foto de uma lista de compras, de um bilhete ou um print e peça para pôr na lista. A IA do EconomIA lê e o CorrerIA mostra os itens que achou para você escolher. Várias fotos na mesma mensagem (até 6) são lidas juntas, também as partes de uma nota comprida.

## Dados

Em **Mais › Configurações › Dados**, na ordem dos outros apps:

- **Exportar**: a **Planilha (Excel)**, com a lista e o preço em cada loja; a **Lista e perfil (JSON)**, que leva também as listas prontas, a Reposição, os cupons e o Histórico; e as **Ofertas da última busca (JSON)**. As chaves das Integrações não vão junto.
- **Backup na pasta share**: **Criar backup** grava um `.zip` com a lista, o perfil, os ajustes e a última busca em `share/economia` (os 10 mais recentes), que você acessa pela rede (por exemplo com o app Samba). **Ver backups**, ao lado, abre a lista deles, cada um com **Restaurar**. As chaves das integrações ficam de fora. Embaixo, o **Criar backup sozinho**, ligado de início: quando não há nenhum backup dos últimos 7 dias, o app cria um, o mesmo do **Criar backup**. Ficam os 10 últimos, contando os seus. Uma casa sem nada preenchido não ganha backup. Com menos de 2 GB livres no Home Assistant, ele espera, e o cartão avisa.
- **Importar**, **Versões anteriores**, **Ver backups** e **Começar do zero** são só de quem administra o Home Assistant. Para as outras pessoas da casa, eles não aparecem.
- **Importar**: o `.json` ou a planilha (Excel) do Exportar. O `.json` traz tudo de volta: itens repetidos não duplicam, as datas de compra novas entram, e o perfil só entra numa casa que ainda não tem um. Para levar também os ajustes e os preços, use o **Backup**.
- **Versões anteriores**: uma cópia da lista, do perfil e dos ajustes a cada 10 minutos de uso e antes de importar, restaurar, limpar a lista ou começar do zero; ficam as 3 automáticas e as 3 de antes mais recentes (uma automática nunca tira a de antes). **Ver versões** abre a lista, cada uma com **Restaurar**.
- **Se o arquivo dos dados estragar** (a luz que caiu no meio de uma gravação, o cartão com defeito): o app guarda uma cópia dele ao lado (`config.json.ruim-20261222-221000`, que ele nunca apaga), volta sozinho à versão anterior mais nova que abre e avisa no alto do **Agora**: **Os dados não abriram**, com o **Ver versões** e o **Entendi**, que tira o aviso para a casa toda. Sem nenhuma versão que abra, nada é gravado por cima até você restaurar um backup, importar um arquivo ou começar do zero; até lá, o Exportar e o Criar backup ficam desligados.
- **Onde ficam os dados**: em arquivos JSON dentro do app, no backup do Home Assistant.
- **Começar do zero**: **Apagar tudo** apaga tudo, menos as configurações: a lista, a reposição, o histórico, o perfil, as lojas, os cupons e as ofertas da última busca. Com a **Lista do Home Assistant** ligada, o que o app pôs nela sai de lá também. Antes, uma confirmação; depois, uma cópia fica em **Versões anteriores**, e restaurar essa cópia põe a lista de volta, também na do Home Assistant. A IA, as integrações, as opções, a cor e a **Ordem dos cartões** dos Gráficos e do Relatório continuam.

Em **Mais › Configurações › Aparência**: o **tema** (Sistema, Claro ou Escuro) vale só para o aparelho e começa em **Sistema**, que segue o do Home Assistant; o fundo e os cartões são os do tema do Home Assistant, os mesmos dos outros apps. A **cor do app** vale para a casa toda, em todos os aparelhos: são as 12 cores da família (Vermelho, Coral, Laranja, Ouro, Verde, Menta, Turquesa, Azul, Índigo, Lilás, Rosa e Grafite). Com a **Cor do dia** ligada (vem assim), a cor muda sozinha todo dia, a mesma em todos os apps da família; escolher uma cor desliga. Quem tinha uma cor escolhida só no aparelho passa a ter essa cor na casa toda (Amarelo agora é Ouro, Roxo é Lilás, Magenta é Rosa e Cinza é Grafite).

Tudo o que você preenche fica guardado só no Home Assistant e entra nos backups dele.

## Combustível

Em **Mais › Combustíveis**, cada combustível tem o seu cartão, com a média e os postos mais baratos da cidade do CEP da casa. O **Mapa** de cada posto abre o endereço dele no Google Maps. **Procurar**, no alto, acha um posto ou um bairro, e **Abrir tudo** e **Fechar tudo** ficam ao lado. Em **Mais › Configurações › Opções › Combustíveis**, escolha quais aparecem (só a gasolina, por exemplo); a escolha vale também para o CorrerIA. Os preços vêm da pesquisa semanal de preços da ANP (dados abertos do governo): os fiscais visitam uma amostra de postos por semana, então nem todo posto aparece e o preço pode ter mudado desde a coleta, que o cartão diz de quando é. O app só busca quando você toca em **Ver preços dos postos** (ou **Atualizar**) ou pergunta pelo CorrerIA, e guarda só os postos da sua cidade.

**Postos de combustível** (em **Configurações › Casa › Onde**, junto dos tipos de loja): ligados de início. Desligados, somem o Combustíveis do Mais e as opções dele. Os postos seguem a distância do Onde, a mesma das lojas: cada posto aparece com os quilômetros, e entram também os das cidades vizinhas que ficam no raio. Os postos vêm do mapa do OpenStreetMap, pela localização da casa no Home Assistant; o app guarda o mapa por 7 dias. Um posto que o mapa não tem, ou que não deu para ligar à pesquisa pela rua ou pelo nome, fica de fora. Sem o mapa (a distância acabou de mudar, ou o mapa não abriu), aparecem os postos da cidade toda, com o aviso, e o **Atualizar** tenta o mapa de novo.

**Buscar o preço a cada** (em **Opções › Combustíveis**): Nunca (o de início: só quando você pede), 7, 15 ou 30 dias, ou **Outro**, com quantos dias você escrever (de 1 a 365). Com um prazo, o app busca os preços da ANP sozinho quando os guardados passam dele.

**Lojas sozinho** (em **Configurações › Opções › Lojas**): o **Encontrar lojas a cada** (Nunca, o de início, 7, 15, 30 dias ou **Outro**, de 1 a 365) lê o mapa de novo quando o guardado passa do prazo, como o **Encontrar lojas** de Mais › Lojas. Com a IA ligada, o **Procurar os benefícios a cada** (Nunca, 30, 60, 90 dias ou **Outro**) procura uma vez por dia os benefícios das lojas que passaram do prazo, até 20 por dia, das mais perto para as mais longe, também nas lojas online. Embaixo de cada prazo, **Avisar no celular**: escolha em **Quem recebe** as pessoas da casa (as do Home Assistant, com o app do Home Assistant no celular; com o CronologIA instalado, cada uma na cor que tem lá) e toque em **Testar no meu celular** para ver como chega. O aviso diz as lojas novas perto de casa ou, por loja, o clube novo e o benefício novo; o toque abre Mais › Lojas.

**Item da lista baixou de preço** (1.152.0; em **Configurações › Opções › Lojas**, desligado de início): depois de cada busca de preços, uma mensagem só no celular de quem você escolher em **Quem recebe**, com até 3 itens da lista, os de maior diferença, cada um com a loja e o preço. Entra o item 5% ou mais abaixo da média do histórico de preços, com pelo menos 3 dias de preços guardados. O mesmo item com o mesmo preço não avisa de novo. O que já foi comprado hoje fica de fora. O toque abre a lista.

**Aba nova pela barra lateral**: no computador, o botão do meio do mouse (ou Ctrl + clique) numa linha da barra lateral abre aquela tela numa aba nova do navegador, dentro do Home Assistant.

## Segurança

O Home Assistant só deixa o EconomIA abrir as pastas dele (`/data`, `share/economia` e `media/economia`), a Memória da IA (`share/familia`) e os avisos que os outros apps deixam em `share`. Nenhum outro programa roda dentro do app.
