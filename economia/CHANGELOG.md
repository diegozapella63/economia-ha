# Mudanças

## 1.158.0

- **A nota fiscal marca a lista**: no InventarIA 1.228.0 ou mais novo, depois do **Adicionar** da **Nota fiscal**, os itens da lista que estão na nota aparecem para marcar de uma vez. O preço de cada um entra no **Quanto pagou** e no **Histórico de preços**, com a loja e o dia da nota, e a **Reposição** recomeça. Precisa de **Consumíveis do InventarIA** ligado em **Mais › Configurações › Opções › Reposição**.
- **Lista da Alexa**: em **Mais › Configurações › Integrações › Lista do Home Assistant**, o **Como usar a lista da Alexa** traz os passos. O que alguém pedir à Alexa entra na lista da casa.

## 1.157.0

- **De graça na Farmácia Popular**: o remédio da sua lista ou da **Reposição** que o programa do governo dá ganha a etiqueta **De graça**.
  Toque em **O que levar** para ver os documentos, para que o remédio serve e o caminho para achar uma farmácia do programa.
- O app reconhece pelo código de barras do item ou pelo nome com a dose, como «Losartana 50 mg». Sem a dose no nome, a etiqueta não aparece.
- **Nas Ofertas e pelo CorrerIA**: a oferta de um remédio que sai de graça também diz isso, e dá para perguntar na Conversa.

## 1.156.0

- **Site novo**: a oferta de uma loja da internet com o site de menos de 6 meses ganha essa etiqueta em vermelho, nas **Ofertas**, no
  **Comparar preço** e no item do **Agora**. O preço dela não conta mais como o menor, mas continua na lista. Loja falsa costuma ter site novo.
- **Comparar preço**: tocar numa loja da internet mostra desde quando o site dela existe, sem chave nenhuma. Com a chave do SerpApi, a nota
  no Reclame Aqui aparece embaixo. Quando não dá para saber, a janela diz, e nada muda na oferta.
- **Pelo CorrerIA**: dá para perguntar desde quando o site de uma loja existe, e as ofertas dizem quando o site é novo.
- **Preço à parte com frete**: a linha mostra o preço já com o frete. Antes, dizia «com frete» com o preço sem ele.

## 1.155.0

- **Hora de sair do CronologIA** (em **Mais › Configurações › Integrações › Mais fontes de preço › Google Places**, desligado de início): com o
  CronologIA 1.238.0, a agenda avisa a hora de sair para um compromisso, com o trânsito daquele momento. Usa a chave do Google que já está ali.
- **Sem surpresa na conta**: as consultas do trânsito aparecem contadas no mesmo lugar, e o app para nas 4.500 do mês. O Google dá 5.000 grátis.
- **Pelo CorrerIA**: dá para ligar e desligar essa opção.

## 1.154.0

- **Receitas do MemorIA** (em **Mais › Configurações › Opções › Lista de compras**, desligado de início): com o MemorIA 1.130.0, os
  ingredientes de uma folha de lá vão para a lista daqui de uma vez, sem repetir o que já está nela.
- **Pelo CorrerIA**: dá para ligar e desligar essa opção.

## 1.153.9

- **Comprei hoje** e **Desfazer** sem conexão: chegam ao InventarIA quando a conexão volta, com o dia certo da compra. Antes, o InventarIA nunca ficava sabendo.
- **Consumíveis juntados no InventarIA**: a ficha do que ficou diz na hora se o produto está na lista. Antes, o **Pôr na lista** podia pôr o produto duas vezes.
- **Adicionar pelo CorrerIA** sem conexão: a janela fica aberta, com o que você escreveu, para tentar de novo. Antes, a janela fechava sem salvar e sem avisar, ou ficava em branco.

## 1.153.8

- **Compras do histórico**: elas não se perdem mais ao trocar um item por um similar ou por outra marca, ao mudar o nome dele na lista do Home Assistant, nem ao desfazer o **Tirar da lista** do InventarIA ou do CronologIA.
- **Reposição**: comprar um Sabonete Dove não recomeça mais a contagem do Sabonete líquido só porque os dois se parecem com o Sabonete do InventarIA.
- **Desfazer a compra com o InventarIA sem responder**: se a compra já tinha chegado lá, ela também é desfeita quando ele volta. Precisa do InventarIA 1.226.2.

## 1.153.7

- **Reposição**: a compra de um produto não recomeça mais a contagem de outro de nome parecido. Antes, comprar o Shampoo Kids
  recomeçava a do Shampoo.
- **Remédios do CronologIA**: a ficha do remédio volta a dizer que ele está na lista, também quando ele é um consumível do
  InventarIA. Na 1.153.6, o **Pôr na lista** de lá podia pôr o remédio duas vezes.
- **Consumível novo, ou com outro nome no InventarIA**: a ficha dele lá diz na hora se ele está na lista daqui.
- **Comprei hoje**: quando o InventarIA volta, a compra seguinte vai para lá na hora. Antes, ela podia esperar 20 segundos.

## 1.153.6

- **Comprei hoje com o InventarIA fechado**: a compra fica guardada e vai para lá quando ele voltar. Antes, ela se perdia, e o
  InventarIA seguia dizendo que o produto acabou. O **Desfazer** também espera.
- **Consumíveis, amados e odiados**: com o InventarIA fechado, vale o que ele disse por último, por até 7 dias. Antes, as marcas
  que vocês odeiam voltavam às ofertas.
- **Reposição**: o que vocês compram e anotam no InventarIA recomeça a contagem aqui. O **Agora** se atualiza ao voltar para o app.
- **Nomes**: o item que mudou de nome no InventarIA, ou foi juntado com outro lá, continua sendo o mesmo aqui. Precisa do
  InventarIA 1.226.1. E um nome parecido com o de outro consumível não se confunde mais com ele.
- **Carrinho do InventarIA**: o que você já comprou nesta rodada da lista não aparece mais como «na lista» lá. O item tirado da
  lista por outro app volta como era no **Desfazer**: a quantidade, o setor e as listas.
- **Cupom pela Conversa**: um dia que não existe, como 31/02, não é mais aceito.

## 1.153.5

- **Folhetos na virada do ano**: um folheto de 28/12 a 03/01 ficava de fora das ofertas, porque o app lia o ano errado. Agora
  entra.

## 1.153.4

- **Desfazer a compra**: num consumível do InventarIA sem duração, a validade da embalagem antiga também volta. Precisa do
  InventarIA 1.226.0.

## 1.153.3

- **Lojas**: quando a internet cai no meio da resposta de uma loja, a tela diz que ela ficou sem resposta, e o preço de antes
  continua. Antes, valia a metade que chegou.
- **Fotos**: a foto que chega pela metade não fica mais guardada. O app baixa de novo na próxima vez.

## 1.153.2

- **Restaurar**: um backup que cresce demais ao abrir não entra mais, e a tela diz o limite. Antes, um arquivo assim podia
  encher a memória do Home Assistant.

## 1.153.1

- **Importar**: uma planilha que cresce demais ao abrir não entra mais, e a tela diz o limite. Antes, um arquivo assim podia
  encher a memória do Home Assistant.
- **IA pelo CorrerIA**: se a resposta se corta no meio, a tela diz que a IA não respondeu, e o app não pede de novo sozinho.

## 1.153.0

- **Mais fontes de preço**: em **Mais › Configurações › Integrações**, a Shopee, o AliExpress, o SerpApi, o Google Places, o Brave
  Search e o Instagram ficam num cartão só, fechado. Toque num nome para ver como ligar. As que você usa ficam no alto.
- **Preços do Mercado Livre**: agora pelo SerpApi, sem IA e só de produtos novos. Com a chave, dá para ligar e desligar no
  **SerpApi**, junto da Amazon e do Google Shopping. O cadastro de desenvolvedor do Mercado Livre saiu para quem não usa.
- **Reclame Aqui**: no **Comparar preço** de uma oferta, toque numa loja da internet para ver a nota dela, quantas reclamações tem e
  quanto resolve. Precisa da chave do SerpApi.
- **De quando é o preço**: o que não veio na última busca diz o dia, como «visto em 21/12». Vale na lista, no Roteiro, no
  **Comprar agora**, no **Mandar a lista**, no Relatório e no CorrerIA. O histórico de preços só guarda o que foi visto no dia.
- **Loja que parou de responder**: em **Mais › Lojas**, ela mostra «Sem resposta desde 20/12».
- **Código de barras**: no celular Android, a câmera e a foto leem também o código novo das embalagens, o QR Code e o quadradinho.
- **Lojas online**: com a chave ligada, a loja diz **Preço pela API**, e o **Testar agora** testa por ela. Antes, sem a IA, a Amazon
  dizia que não tinha de onde tirar o preço.
- **Frete**: o grátis só acima de um valor, como R$ 79, aparece como «+ frete». Antes, os R$ 79 entravam como o preço do frete.
- **Mandar a lista**: o preço online com o frete no carrinho sai com «+ frete», no item, na loja e no total.
- **Limite do SerpApi**: quando as buscas do mês acabam no meio, ou a conexão cai, os preços de antes dos outros itens continuam
  na lista. Vale também para a Shopee e o AliExpress.
- **Chaves**: se a chave do Brave, do Google ou do Instagram não foi guardada, o app avisa. Antes, dizia que estava guardada. A
  chave que o serviço recusou segue com **Com erro** ao reabrir o app, até você trocar.
- **Limites de uso, pelo CorrerIA**: com a chave do SerpApi guardada, perguntar quanto falta não dá mais erro.
- **Nenhuma loja online marcada**: com todas desmarcadas em **Mais › Lojas › Online**, o app não procura em nenhuma. Antes,
  seguia no Mercado Livre e na Amazon. A loja marcada de novo volta com os preços.
- **Cupom do Agora**: sem economia para somar, diz o motivo, como quando só uma loja tem o preço. Antes, pedia para buscar de novo.
- **Preço pago, pelo CorrerIA**: diga o total do item, o preço de um só ou o do quilo. O histórico de preços guarda o de um, e o
  gasto, o total. Antes, o total de 3 leites entrava no histórico como o preço de um.
- **Roteiro, pelo CorrerIA e pela Conversa**: o total de cada loja é só do que falta comprar. O que você comprou hoje fica fora.
- **Lista do Home Assistant**: marcar um item como concluído lá recomeça a **Reposição** dele e avisa o InventarIA, como o
  **Comprei hoje**. Reabriu o item no mesmo dia? A Reposição volta a contar de onde estava.
- **Desfazer do Comprei hoje**: com o InventarIA 1.225.0 ou mais novo, o consumível de lá também volta a contar de onde estava.
- **Foto da nota, pelo CorrerIA**: a leitura não falha mais com os preços escritos com vírgula.
- **Lista vazia**: a frase diz o que fazer, como «Nada em Compra semanal. Adicione o que falta comprar.».
- **Definir como padrão**: no celular estreito, o botão fica do tamanho dos outros.
- **Item da lista baixou de preço**: a opção tem o ícone da etiqueta de preço.

## 1.152.0

- **Comprar agora**: no **Roteiro**, cada parada abre a lista daquela loja numa tela só. Toque na linha para marcar: ela desce para
  o fim, e o pé mostra o total no carrinho e quantos faltam. A tela do celular não apaga. O **Terminar** marca tudo como comprado
  hoje.
- **Continuar a compra**: o que você marcou fica guardado se o app fechar ou a internet cair, por até 12 horas.
- **Quanto pagou?**: o aviso do **Comprei hoje** e o do fim da compra abrem uma janela com o preço da loja já preenchido. O que
  você salva vai para o histórico de preços do item e para os **Gráficos**. O **Desfazer** tira a compra e o preço.
- **Mandar a lista**: um texto com os itens de cada loja, os preços e o total. No celular, abre o compartilhar; no computador,
  copia. O botão fica embaixo da lista ou, com as listas prontas, no cartão **Listas**.
- **Item da lista baixou de preço**: depois da busca, um aviso no celular com até 3 itens abaixo da média. Ligue em **Mais ›
  Configurações › Opções**, no cartão **Lojas**.
- **Roteiro**: o que você comprou hoje sai das paradas.
- **Pelo CorrerIA**: anote a compra de vários itens num pedido só, com o total. Também dá para mudar a distância dos mercados que
  entregam.
- **Comprei, com as listas prontas**: o que você anota pelo CorrerIA ou pela Conversa, ou marca na lista do Home Assistant, também
  vai para **Comprados**. Antes, continuava para comprar.
- **Lista do Home Assistant**: reabrir lá um item marcado por engano desfaz a compra de hoje. Antes, o EconomIA marcava de novo.
- **Ordem dos cartões**: ao arrastar um cartão até a borda, a janela rola sozinha.
- **Ver backups** e **Versões anteriores**: se der erro, a janela diz e tem o **Tentar de novo**. Antes, dizia que não havia nenhum.
- **Relatório**: com todos os cartões escondidos, o **Baixar PDF** fica desligado.
- **Gráficos sem dados**: a frase diz só o que falta para o gráfico aparecer.
- **Para comprar**: no computador, a lista do menu do lado muda junto quando você troca de lista.
- **Limite das integrações**: os números ficaram maiores, e o verde, mais fácil de ler.
- **Desfazer**: um aviso que chega sozinho não tira mais o botão da tela.

## 1.151.0

- **Ordenar por, nas Ofertas**: escolha entre **Para você**, **Maior desconto** e **Menor preço**.
- **Só o que está na lista**: no **Filtros** das Ofertas, a chave deixa só as ofertas dos itens da sua lista.
- **Está na sua lista**: o app reconhece muito mais ofertas do que está na lista. Antes, os dois nomes precisavam começar com
  as mesmas palavras.
- **Distância das lojas**: em botões, com o **Outro** para escrever os km. A distância dos mercados que entregam também.
- **Ordem dos cartões no Relatório**: no fim do Relatório, mude a ordem dos cartões e esconda os que você não usa. O PDF sai
  igual à tela.
- **Novidades da versão**: em **Mais › Sobre**, o que mudou nesta versão e nas cinco de antes.
- **Criar backup sozinho**: vem ligado. Toda semana, um backup na pasta share. Com menos de 2 GB livres, ele espera. Para
  desligar, vá em **Mais › Configurações › Dados**.
- **Salvar sempre à vista**: numa janela comprida, o **Salvar** e o **Adicionar** ficam presos no fim da janela e não somem ao
  rolar. No celular, o aviso aparece no alto e não cobre os botões.
- **Compras no InventarIA**: ligar os **Consumíveis do InventarIA** vale na hora. Antes, só depois de reiniciar o EconomIA.
- **Filtros das Ofertas**: fechado, mostra o nome da loja escolhida, que não aparecia.
- **Relatório em PDF**: num gráfico sem dados, a explicação sai inteira. Antes, era cortada no fim da linha.
- **Ver backups**: a pergunta antes de restaurar fica na tela. Antes, podia sumir sozinha.

## 1.150.1

- **Ofertas**: a escolha da loja virou o **Filtros**, com um botão para cada loja. Todas aparecem na tela, e ele fecha pelo
  título.

## 1.150.0

- **Proteção**: o Home Assistant só deixa o app abrir as pastas dele, e nenhum outro programa roda dentro dele.
- **Toque**: no celular, ficou mais fácil acertar os botões e as linhas pequenas. A área do toque cresceu; o tamanho, não.
- **Letras**: o coral e o laranja no tema claro e o vermelho no tema escuro ficaram mais fáceis de ler.
- **Sem conexão**: Integrações, Opções e Dados ganharam o botão **Tentar de novo**.

## 1.149.0

- **Falar pelo Gemini**: com o CorrerIA ligado (1.164.0 ou mais novo) e a chave do Gemini lá, a **Fala para texto** (Mais ›
  Configurações › Integrações › Falar) tem mais uma opção, o **Gemini pelo CorrerIA**. Serve também para quem não tem fala para
  texto no Home Assistant. O áudio vai para o Google; no nível grátis, o Google usa o áudio para melhorar os produtos dele.
- **Cor do app em vermelho**: no tema escuro, o vermelho das letras ficou mais claro, e as etiquetas, mais fáceis de ler.

## 1.148.0

- **Instalar e atualizar**: o app chega montado, e o seu Home Assistant só baixa. Atualizar fica mais rápido, e a
  versão nova só aparece quando já dá para instalar.

## 1.147.0

- **Vamos começar**: o cartão da casa nova, no Agora, ficou igual nos 8 apps: salvar o CEP e, com ele salvo, adicionar o primeiro item. Importar uma lista também fica ali.
- **Tecla /**: no computador, leva o cursor ao **Procurar** da tela; numa tela sem ele, abre as **Ofertas**. A dica aparece no campo.

## 1.146.0

- **Menu do lado**: no computador, o botão ao lado do nome do app recolhe o menu, e a tela ganha a largura. Ficam os ícones, com o número vermelho no canto; passe o mouse para ver o nome da tela. O mesmo botão abre de novo, e o aparelho lembra.

## 1.145.5

- **Relatório**: o **Mostrar itens** fica no **Filtros**, que fecha pelo título. O **Baixar PDF** fica fora, sempre à vista.
- **Sobre**: os cartões **Por que CorrerIA?** e **Os apps** voltam a fechar pelo título, com a seta, e o **Fechar tudo** fica no alto.
- **Câmera**: quando ela não abre, o app vai direto para a escolha da foto, sem o aviso.

## 1.145.4

- **Aparência**: os cantos dos quadros, dos botões e dos campos e a chave de ligar têm a mesma medida nos 8 apps.

## 1.145.3

- **Nomes inteiros**: o item, o grupo e a lista de nome comprido aparecem inteiros na **Minha lista** resumida, no **Agrupar por**, no **Novo** da Reposição e na barra do lado, em mais de uma linha.

## 1.145.2

- **Falar**: quando o Home Assistant não responde, como ao reiniciar, o cartão diz isso e volta sozinho. Antes, dizia que a casa não tinha fala para texto e mostrava os passos para instalar.
- **Procurar**: acha as palavras em qualquer ordem. «integral leite» acha **Leite integral**.
- **Botões de escolha**: a última, quando sobra sozinha numa linha, ocupa a linha toda. No celular estreito, a letra dos botões com ícone não fica mais miúda.

## 1.145.1

- **Tentar de novo**, sem conexão nos **Gráficos**, no **Relatório** e nos **Combustíveis**: o toque vale sempre. Antes, ele podia se perder quando o app tentava sozinho na mesma hora.

## 1.145.0

- **Dados**: **Importar**, **Versões anteriores**, **Ver backups** e **Começar do zero** aparecem só para quem administra o Home Assistant. Exportar e criar backup continuam para todos.

## 1.144.1

- **Exportar**: com a letra grande no aparelho, o nome comprido passa para a linha de baixo ao lado do ícone, e não embaixo dele.

## 1.144.0

A revisão para a primeira versão. A lista da casa não se perde mais quando a conexão falha. O desenho e os textos seguem os outros apps da família.

- **Sinal ruim**: o app mostra **Carregando** e depois a lista da casa. Antes, a casa de exemplo podia aparecer no lugar.
- **Sem conexão**: o que você muda fica guardado no aparelho e é gravado quando a conexão volta. Vale também se você fechar e abrir o app. O aviso no alto diz quantas mudanças faltam.
- **Duas pessoas na mesma lista**: o que cada uma mudou fica. Antes, o toque da segunda era recusado.
- **Abrir o app**: a lista aparece na hora, mesmo quando o InventarIA demora.
- **Casa nova**: a lista começa vazia, e o **Vamos começar** mostra os três primeiros passos. Os itens de exemplo não vão mais para a lista do Home Assistant.
- **App reiniciando** ou sessão do Home Assistant acabada: o aviso diz isso e o que fazer. Antes, dizia **Sem conexão**.
- **Dados**: se o arquivo dos dados estragar, o app volta sozinho à última versão boa e avisa no **Agora**. Sem nenhuma versão boa, os **Gráficos** e o **Relatório** dizem o porquê, em vez de mostrar zeros.
- **Buscar ofertas**: os preços de antes continuam quando as lojas não respondem, e o aviso diz quais foram. Uma loja fora do ar não segura mais a busca.
- **Lojas que não abriam**: quando o primeiro endereço de um site não responde, o app tenta os outros.
- **Preço errado**: o preço baixo demais fica à parte, com **preço baixo demais: confira na loja**. No site que vende também de outras lojas, vale o preço do próprio mercado.
- **Número do Agora**: em vermelho, diz quantas coisas esperam uma ação sua. São os itens do **Para repor** e do **Acabando no InventarIA** que não estão em nenhuma lista para comprar.
- **Outro** em toda escolha de tempo: toque nele e diga o número. Vale em **Encontrar lojas a cada**, **Procurar os benefícios a cada**, **Buscar o preço a cada**, **Espaço para estoque** e **Dura quanto tempo?**.
- **Novo item**: o nome vem primeiro e fica sempre aberto. Os botões de trazer de foto, mensagem ou histórico vêm logo depois. O **Descartar** esvazia a janela.
- **Nova lista** e **Editar lista**: a **Lista padrão** fica em **Opções**, no fim da janela.
- **Desfazer**: aparece depois de **Comprei hoje**, **Tirar da lista** e **Limpar lista**, e volta só o que aquele toque mudou. Vale também no **Selecionar** e no **Para repor**.
- **Foto, mensagem e voz**: a quantidade lida aparece ao lado do nome, e dá para mudar antes de **Adicionar**.
- **Ofertas**: cada oferta tem **Abrir na loja** e **Ações**, que mostra o resto embaixo. As categorias cabem inteiras na tela do celular.
- **Outras opções** de um item, no celular estreito: o nome da loja e o **c/ frete** aparecem inteiros.
- **Lojas**: cada loja mostra só o que tem. O **Desconto**, os **Benefícios** e o **Testar agora** ficam nas **Ações**.
- **Cupons**: os que só existem no app da loja ficam num cartão só, com o **Mandar print**. Em **Lojas › Cupons do app**, os vencidos vão para o fim, fechados.
- **Limpar lista** foi para o fim dos **Itens da lista**. As outras ações da lista, como **Editar** e **Mover itens**, viraram botões.
- **Agora** no computador: o cupom fica ao lado das **Listas**, e as oportunidades, embaixo, na largura toda. O valor do cupom cabe numa linha só. No **Para repor**, o nome do item aparece inteiro.
- **Lista e perfil (JSON)**: leva também as listas prontas, a Reposição, os cupons e o Histórico. O **Importar** traz tudo de volta.
- **Gráficos** e **Relatório**: a letra tem o mesmo tamanho no celular e no computador, e o número da escala não é mais arredondado. No computador, os cartões ficam dois por linha.
- **Relatório**: o **Para repor** conta o mesmo que o Agora. No PDF, os gráficos ocupam a largura da folha, nas cores da tela.
- **Gráficos**, **Relatório** e **Combustíveis** sem conexão: a tela diz o que houve e tem o **Tentar de novo**. Quando a conexão volta, os números aparecem sozinhos.
- **Combustíveis**: os postos seguem o CEP assim que você muda.
- **Procurar**: a seta para baixo do teclado anda pelos resultados. A busca que não acha nada tem o **Limpar**. Nas **Configurações**, o achado aparece logo abaixo do campo.
- **Agrupar por** e **Ver como** no celular: começam fechados, com o escolhido ao lado do nome, e a lista aparece mais cedo. O aparelho lembra se você abrir.
- **Selecionar**: o desenho dos outros apps, com o círculo à esquerda e a barra embaixo.
- **Botões de escolha**: um nome não se parte mais no meio, e a fileira ocupa a largura toda. **Onde comprar** e **Espaço para estoque** também viraram botões.
- **Tema**: os botões têm o ícone também no celular estreito.
- **Tema claro**: os botões, as chaves e os ícones usam a cor do app como nos outros apps. Os textos ficaram mais fáceis de ler.
- **Ícones** das telas, dos cartões e dos botões: os mesmos dos outros apps.
- **Desenhos**: o ícone do item segue a primeira palavra do nome, e cada fruta e cada verdura tem o seu. Cada opção de **Interesses**, **Restrições** e **Nunca mostrar** também.
- **Voltar do celular**: com a foto aberta, fecha só a foto.
- **Lista do Home Assistant**: trocar o nome de um item lá troca aqui também, com as compras de antes.
- **Nomes com emoji ou em outro alfabeto**: dois itens diferentes não contam mais como repetidos.
- **Avisos de erro**: dizem o que houve e o que fazer, sem códigos nem texto em inglês. Vale na busca, nas fotos, no **Falar** e na **Conversa**. Se a IA estiver fora do ar, o aviso diz que é ela.
- **Uso da IA**: os números de hoje aparecem uma vez só.
- **Escolher a IA** fica só em **Configurações › Integrações › IA**. A opção que havia na aba **Configuração** do Home Assistant saiu, e a sua escolha passa sozinha para o app.
- **CorrerIA**: a Reposição de lá conta o mesmo que o Agora e diz o que está acabando no InventarIA.
- **Janelas e cartões**: os espaços e os tamanhos de letra dos outros apps.
- O app precisa do **Home Assistant 2025.8** ou mais novo. É a primeira versão em que a IA lê fotos e PDFs.
- **Aparelhos de 32 bits (armv7)**: o app não instala mais neles, como os outros da família.

## 1.143.0

- **Lojas achadas pela busca com IA**: o vendedor ou o «online» depois do nome não criam outra loja: «Amazon (outro vendedor)» é a Amazon.
- A loja perto de casa sem endereço, ou bem mais longe que a distância escolhida, fica de fora, junto com as ofertas dela. Com o mapa ligado, também fica de fora a loja que não está nele. As do mapa, as mantidas e as que você indicou continuam.
- O site que não é da loja não aparece na linha dela.
- Nas lojas online, só as que entregam no seu CEP.
- **Nova reposição**: cada item escolhido em **Escolher de outro app** vira uma linha, com o X para tirar. O **Adicionar** grava todos com o mesmo **A cada**.

## 1.142.0

- A gravação das escolhas tenta de novo quando o arquivo está ocupado por outro programa, em vez de avisar «Sem conexão com o Home Assistant».

## 1.141.0

- **Uso da IA** (Configurações › Integrações): no computador, o cartão ocupa a largura toda. O histórico fica à esquerda, e os **Últimos pedidos** à direita, já abertos.

## 1.140.0

- **Cartões fechados**: todos com a mesma altura, a mesma dos outros apps, com o título no meio.
- **Botões de escolha no celular**: quando quatro ou mais opções não cabem numa linha, elas vão para duas colunas, com o ícone e a letra de sempre. Antes, a letra diminuía e o ícone sumia.
- Sem o «(opcional)» nos campos e nos títulos de Configurações › Integrações.

## 1.139.1

- Por dentro: um teste das perguntas da IA que falhava à noite (depois das 21h) agora conta o dia como o app. Nada muda no app.

## 1.139.0

- **Cor das pessoas**: no **Quem recebe** (Configurações › Opções › Lojas), cada pessoa aparece na cor que tem na CronologIA, com o pontinho no botão e, escolhida, o fundo clarinho nessa cor. Quem não está na CronologIA fica como antes.

## 1.138.1

- **Caixas de seleção**: o nome de cada grupo de opções (por exemplo, os grupos de contas e cartões) aparece sem letras maiúsculas, no mesmo tamanho dos títulos dos campos dos outros apps.

## 1.138.0

- Dentro dos cartões, o espaço entre uma parte e outra é o mesmo dos outros apps.
- Os títulos das janelas, da Conversa e das telas, os preços e as linhas do Mais ficam nos mesmos tamanhos de letra dos outros apps.
- Os números grandes (o valor da etiqueta, o Cupom de economia, o melhor preço, o total da rota) ficam com os algarismos alinhados.

## 1.137.0

- Fechar ou abrir um cartão não faz mais a tela pular: o título que você tocou fica no mesmo lugar, também no fim da página.

## 1.136.2

- **Campos**: a borda, os cantos e o espaço por dentro iguais aos dos campos dos outros apps.
- **Configurações**: o nome de cada opção no tamanho dos outros apps.
- No celular, os cartões têm o mesmo espaço nas laterais que no computador.

## 1.136.1

- Por dentro, saíram os estilos de um filtro de lojas que não existe mais. Nada muda na tela.

## 1.136.0

- **Botões de escolha**: a mesma altura, a mesma borda e a mesma letra dos outros apps. O escolhido fica em negrito.
- **Chaves**: do tamanho das chaves dos outros apps.
- **Marcar** (os itens da lista, as lojas e os itens da foto): a marca redonda dos apps, no lugar da caixinha do navegador.
- **Quem mora**: os campos de número sem as setinhas do navegador, do tamanho dos outros campos.
- **Títulos pequenos** (os grupos, os títulos dos campos, os rótulos dos quadros): sem letras maiúsculas, no tamanho dos outros títulos.
- Os textos com tamanhos fora da escala do app agora usam a escala.

## 1.135.1

- **Uso da IA**: o custo da tela **Conversa** agora se chama **Conversa por chat**, também no Uso da IA do CorrerIA («EconomIA: Conversa por chat»).

## 1.135.0

- **Barra lateral**: no computador, **Gráficos** e **Relatório** ficam na barra da esquerda, depois da **Reposição**, e saem do **Mais**. No celular, continuam no Mais.

## 1.134.2

- Correção nos testes de tela da dobra **Onde ver o consumo e o saldo**, no **Uso da IA**. Nada muda para quem usa.

## 1.134.1

- **Uso da IA**: saiu a frase «A lista é deste mês…» embaixo do custo. Cada linha do custo começa por «EconomIA:». Cada tipo de pedido diz o que faz, com o mesmo nome aqui e no Uso da IA do CorrerIA: **Pesquisar preços da lista na internet**, **Pesquisar de novo os itens sem preço**, **Ler os encartes das lojas**, **Ler a lista de uma foto ou mensagem**, **Ler a lista de compras falada**, **Ler os cupons de desconto de um print**, **Ler a nota ou o cupom fiscal da compra**, **Achar o site de cada loja**, **Avaliar um produto pelas avaliações**, **Reconhecer o mesmo produto nas lojas e ofertas**, **Conferir se o preço está bom**, **Achar os benefícios do clube de uma loja**, **Conversa** e **Testar a IA**. O folheto, as capas e o encarte do Instagram contam em **Ler os encartes das lojas**.
- **Configurações › Integrações › IA**: a caixa **Para achar parecidos** agora se chama **Para reconhecer o mesmo produto nas lojas e ofertas**.
- **Uso da IA**: saiu a parte **Em 7 dias**, com os tipos de pedido.
- **Uso da IA**: as notas de onde ver o consumo e o saldo ficam numa dobra fechada, **Onde ver o consumo e o saldo**.

## 1.134.0

- **Agora › Para repor** (antes, **Hora de repor**): o cartão mostra também o que venceu em outros dias e o que vence nos próximos 7 dias, o mais atrasado primeiro. Cada linha diz quando: **Venceu em**, **Hora de repor**, **Repor amanhã** ou **Repor em**.
- **Acabando no InventarIA**: cada consumível tem a foto. Dentro do Home Assistant, toque na linha para abrir a ficha dele no InventarIA.
- O **Pôr na lista** dos dois cartões do Agora tem contorno, como o **Já tenho**. O **Pôr todos na lista** ocupa a largura do cartão também no computador.
- **Reposição na barra lateral**: no computador, a **Reposição** fica na barra do lado, antes do **Mais**, e sai do Mais.
- **Ações** de cada item da lista: os botões ocupam a largura do cartão, dois por linha, com o mesmo espaço entre eles.
- **Ofertas › Sem preços**: a faixa ocupa a largura inteira.

## 1.133.0

- **Agora › Acabando no InventarIA**: com **Consumíveis do InventarIA** ligado, um cartão novo mostra o que já acabou ou acaba nos próximos 7 dias. Cada item tem **Pôr na lista**, e **Pôr todos na lista** põe de uma vez o que falta.
- **Pôr na lista que também tira**: no **Acabando no InventarIA** e no **Hora de repor**, o item que já está na lista aberta mostra **Tirar da lista**. O aviso tem o **Desfazer**.
- **Hora de repor**: com as listas ligadas, o item conta como na lista só quando está na lista aberta. Com dois ou mais faltando, aparece **Pôr todos na lista**.
- **Roteiro › Preparação**: saíram as chaves **Incluir o que acabou no InventarIA** e **Pedir online o que sair mais barato com frete**. O online entra no Roteiro quando **Online** está marcado em **Onde**.
- **Minha lista**: a linha **O próximo mais barato** foi para dentro de **Outras opções**. O **Comparar** abre as **Outras opções** de todos os itens.
- **CorrerIA**: o pedido sem lista entra na lista padrão, sem a IA perguntar qual. A ferramenta nova **Pôr na lista o que está acabando** põe o que está na hora de repor e o que acaba no InventarIA. O **Agora** do CorrerIA também mostra o que acaba no InventarIA.

## 1.132.0

- **Lista de compras padrão sempre ativa**:
  - Com **Listas** ligadas, sempre há uma lista marcada como **Padrão** (nunca fica sem padrão): se nenhuma estiver marcada ou a padrão for apagada, a primeira lista assume automaticamente; a última lista restante não pode ser apagada.
  - A lista padrão aparece identificada com o selo **Padrão** na barra de listas e pode ser trocada com **Definir como padrão** (nas ações da lista) ou dentro de **Nova lista** / **Editar lista**.
  - Ao adicionar itens sem informar qual lista (inclusive pelo **CorrerIA** / WhatsApp ou pelo **InventarIA**), o item entra automaticamente na lista padrão em vez de pedir para escolher.

## 1.131.2

- **Padrão de faixa de alerta (`PADROES.md`)**: alinhados também os avisos de categoria (`#catNote`) e exemplo (`#banner`) à nova faixa de alerta arredondada da família.

## 1.131.1

- **Alertas no padrão retrátil (`.rot-aviso`)**: os avisos de **Sem preços** (em **Ofertas**) e de **Buscando… / Avisos da busca** (no topo) agora seguem o mesmo visual do alerta **Ainda sem preço** (faixa arredondada com ícone, contagem/etapa à direita e detalhes retráteis).
- **Minha lista › Cartões**:
  - O bloco amarelo de melhor preço (`.i-best`) iguala automaticamente a altura entre cartões lado a lado na mesma linha.
  - Por padrão o cartão mostra apenas o mais barato; **Outras opções** e **Ações** (quantidade, **Comprei hoje** e botões) ficam retraídos no mesmo padrão de **Online e tamanhos**.
  - **Desconsiderados** agora usa a mesma cor de destaque (`var(--accent)`) e ícone dos demais blocos retraídos do cartão.
  - Removida a frase «Ainda são poucos dias para dizer se é promoção de verdade.» do histórico de preços.

## 1.131.0

- **Código de barras (EAN) integrado ao InventarIA e a todas as bases Open Facts**:
  - Ao buscar um código de barras, além das lojas com busca direta e do **Open Food Facts**, o EconomIA agora consulta o **InventarIA** (aproveitando o cache local de EANs já lidos e a chave da **SI5 Global** sem precisar cadastrar de novo) e também as bases abertas **Open Beauty Facts**, **Open Products Facts** e **Open Pet Food Facts**.
- **Novo item (fotos, mensagem e código de barras)**:
  - Removido o aviso redundante «1 foto. Tire ou escolha mais, ou toque em Digitalizar com IA.».
  - Eliminado o espaçamento vazio abaixo de **Digitalizar com IA** quando não há mensagem nem itens listados.
  - Botões **Tirar foto** e **Digitalizar com IA** mudados do verde para o estilo neutro (cor natural).

## 1.130.4

- **Barra lateral**: removida a contagem de ofertas ao lado de **Ofertas**.

## 1.130.3

- **Minha lista › Cartões (alinhamento, ícones e fonte)**:
  - **Comprei hoje** fica sempre ao lado do seletor de quantidade (`- 1 +`), também nos cartões sem preço.
  - **Buscar preço** (com ícone de etiqueta de preço) e **Buscar item** (com ícone de lupa) ficam lado a lado na linha de botões logo abaixo.
  - Padronizados o tamanho (`15 px`) e o peso (`500`) da fonte em todos os botões secundários e no seletor **Onde comprar** (`Qualquer`), alinhando toda a grade do cartão.
  - Removida a linha «Produto: …» exibida abaixo do título do item no cartão.
  - Novo botão discreto `×` no canto superior direito do bloco de preço (`.i-best`) para limpar os preços e o histórico de busca do item, voltando para **Sem preço**.

## 1.130.2

- **Ícones nas abas**: incluídos os ícones nas abas de **Ofertas** (`Farmácias`, `Mercados`, `Pet shops`, `Online`) e de **Mais › Lojas**, e mantidos os ícones visíveis nas abas de **Configurações** em todas as larguras de tela.

## 1.130.1

- **Fotos em tamanho maior**: clicar em qualquer foto de produto no EconomIA (**Minha lista**, **Escolher a marca** e **Mais › Reposição**) abre a imagem ampliada em um visualizador com fechar por toque fora, `×` ou `Esc`.
- **Escolher a marca**:
  - Corrigido o carregamento de fotos das lojas VTEX (ex.: Giassi) quando o servidor devolve WebP com cabeçalho `image/jpeg` ou recusa a versão redimensionada (`-120-120/`), com fallback automático para a URL original, suporte a `?grande=1` (`600×600`) e ocultação limpa de ícones quebrados.
  - Novo campo **Procurar** no topo para filtrar marcas, produtos e lojas na hora.
  - Removida a frase «Parecido: as lojas não têm com esse nome. Veja se serve.».
  - Espaçamento padronizado e ícone de informação na linha de lojas e horário da busca.
- **Minha lista › Sem preço**: os botões **Buscar preço** (busca direta do preço) e **Buscar item** (abre **Escolher a marca**) agora ficam direto no cartão do item, sem precisar abrir outra tela para buscar só o preço.

## 1.130.0

- **Roteiro › Ainda sem preço**: agora aparece em destaque (cartão retraível com contagem de itens e cada item em uma linha com nome completo, sem cortar com reticências) — o mesmo formato vale para **Sem preço nas lojas deste roteiro**; removida a legenda «Ordem sugerida: da loja mais perto para a mais longe.».
- **Agora › Cupom de economia**: ocupa toda a largura da coluna no computador e no celular, sem a lista de itens e sem a frase «comprando cada item da sua lista onde está mais barato».
- **Minha lista › Cartões**: exibe a foto do item à direita do título quando houver foto no InventarIA e remove o texto «economia de …» ao lado do título.
- **Minha lista › Ver como**: a escolha **Completa / Resumida** foi movida para dentro do cartão **Agrupar por**, no mesmo padrão retraível do MemorIA.

## 1.129.3

- **Textos (revisão `EC1–EC5`)**: textos mais curtos e sem jargão técnico em **Configurações › Integrações (SerpApi, Shopee e AliExpress)**, **Gráficos › Cotas das integrações** e **Roteiro**.

## 1.129.2

- **Gráficos › Cotas das integrações**: o quadro de cotas saiu de **Configurações › Integrações** e foi para a aba **Gráficos**, no padrão de barras do CorrerIA.
- **Configurações › Integrações (SerpApi, Brave Search e Google Places)**: faixa colorida de uso no padrão do CorrerIA (`Usado neste mês · restam X`), alinhamento do quadro **Onde o SerpApi é usado no EconomIA** sem recuo indevido e texto limpo.

## 1.129.1

- **SerpApi em Configurações › Integrações**: indica claramente onde o **Google Shopping** e a **Amazon Brasil** do SerpApi são usados no EconomIA (na busca de preços da **Minha lista** e o que acontece quando desligados).

## 1.129.0

- **Minha lista**: a lista de lojas onde o item foi procurado (**Procurado em**) e a linha de contagem e horário dos preços («Em … · preços de…») ficam retraídas em **▸ Procurado em**, logo abaixo de **Similares**.

## 1.128.0

- **Ofertas**: o **Procurar** fica acima das abas (Farmácias, Mercados, Pet shops e Online), e **Encarte ou print de preços** abre pelo **+ Adicionar** do alto (ou **+** da barra e tecla **F2**).
- **Lojas perto de casa**: o cadastro de loja saiu de dentro do cartão e abre na janela **Nova loja** pelo **+ Adicionar** do alto (ou **+** da barra e tecla **F2**), com **Adicionar e abrir outro**.
- **Mercados que entregam no seu CEP**: a opção e a **Distância dos mercados que entregam** passaram para **Configurações › Casa › Onde**, junto do CEP e da distância das lojas.
- **Desconto fixo**: os botões de porcentagem (2%, 3%, 5%, 10% e Outro) ficam no padrão de escolhas do app, com ícones pequenos de contorno e altura normal.
- **Roteiro › Simular carrinho**: saiu a frase «Só uma simulação: nada é comprado.».
- **Roteiro › Preparação**: nova opção ao lado de **Pedir online o que sair mais barato com frete** para incluir no **Acabando** os consumíveis marcados como **Acabou** no InventarIA.

## 1.127.0

- **Amazon e Google Shopping (SerpApi)**: busca preços na Amazon Brasil (com o CEP da casa, frete Prime e link direto do produto) e no Google Shopping Brasil (lojas físicas acompanhadas e marketplaces) usando o plano gratuito do SerpApi (250 buscas/mês).
- **Cotas das integrações**: quadro no alto de **Mais › Configurações › Integrações** e consumo em cada cartão para **SerpApi** (saldo real da conta), **Brave Search** e **Google (Places/Routes)**.
- **CorrerIA**: nova ferramenta `cotas` para consultar pelo chat quanto da cota gratuita das integrações já foi usado.

## 1.126.2

- **Lojas perto de casa**: **Encontrar lojas** e **Benefícios de todas** ficam no fim do cartão, depois da lista e do **Adicionar**.
- **Lojas perto de casa**: saiu o texto «Você não acompanha» das lojas e dos marketplaces desmarcados.
- **Lojas perto de casa**, em **Online**: o botão **Entrega aqui** volta a ter borda (como **Sou do clube** e **Testar agora**).

## 1.126.1

- **Ofertas**, no computador: o campo **Todas as lojas** ocupa a largura do cartão.
- **Roteiro**: o **Abrir rota no Maps** tem o ícone e fica do mesmo tamanho do **Simular carrinho**, alinhado com ele.

## 1.126.0

- **Voltar do celular**: fecha o **Novo item** sem sair do app, também quando ele abre pelo atalho ou pelo aviso. Vale também para as telas de Mais e para a seleção começada ao segurar o dedo num item.
- **Selecionar**: igual aos outros apps. O **X**, quantos estão marcados e o **Todos** ficam na linha de cima da lista; embaixo, só **Comprei hoje** e **Alterar**, do mesmo tamanho.
- **Alterar**: abre uma janela. As escolhas de **Onde comprar** e **Mover para a lista** são botões do mesmo tamanho, e embaixo ficam **Remover** (ou **Tirar desta lista**) e **Salvar**.
- **Listas**: o **Nova lista** fica de contorno, na cor normal, como os outros botões do cartão.
- **Itens da lista**: saiu a frase «Parecido: a loja não tem com esse nome». O selo **Parecido** no preço continua.

## 1.125.0

- **Para pesquisar na internet**: com o CorrerIA 1.138.0 ou mais novo, a caixa oferece o **Claude pelo CorrerIA** e o **Gemini pelo CorrerIA**. Nada para ligar: o Claude busca na web e o Gemini usa a Busca do Google. A nota fixa do Gemini saiu da tela e ficou na Documentação.
- **Esse preço está bom?**: usa a IA de pesquisar na internet, a mesma da busca das ofertas, e aparece com o **Usar IA** ligado. O cartão próprio, preso ao Gemini, saiu de Integrações.
- **Para achar parecidos**: o antigo cartão **Achar as ofertas certas** virou uma caixa no cartão da IA, com **Gemini pelo CorrerIA** ou **Nenhuma**.
- **Testar no meu celular**: o botão ocupa a largura do cartão também no computador.
- **Agora**: os quadrinhos do alto (Gasto no mês, Pago a mais, Economia, Hora de repor) ocupam a largura toda, como nos outros apps.
- **Reposição**: cada item tem o **Apagar**, a lixeira vermelha no fim da linha, com o **Desfazer**. No computador, os itens de cada cartão ficam em duas colunas.
- **Reposição**: a foto do consumível do InventarIA aparece também em **Escolher de outro app**, ao lado do nome. O item escolhido mantém a foto na lista.
- **Mercado Livre**: os passos seguem o DevCenter, com o formulário novo: o **Refresh Token**, o **Negócios** e as **Permissões**.
- **Integrações**: o estado de cada chave (Shopee, AliExpress, Google, Brave Search, Mercado Livre e Instagram) fica no alto do cartão, acima dos campos, como nos outros apps. Antes ficava solto embaixo dos botões.
- **Uso da IA** no visual do InventarIA: os quadros com a borda, as barras em cinza e a do dia escolhido na cor do app.

## 1.124.0

- **Sensores no Home Assistant**: dois novos, para painéis e automações. O `sensor.economia_hora_de_repor` conta os itens da **Reposição** na hora de repor que ainda não estão na lista, com os nomes e os que voltam na semana: dá para receber o aviso ao chegar no mercado. O `sensor.economia_gasolina` traz o preço médio da gasolina do mês na sua cidade e diz se vale abastecer com etanol; ele aparece com os **Postos de combustível** ligados.
- O cartão **Sensores** aparece também com o **Usar IA** desligado: os sensores da lista não dependem da IA.
- Depois de o Home Assistant reiniciar, os sensores voltam em até 5 minutos. Antes, demoravam até 15.

## 1.123.2

- **Toda escolha em botões tem o ícone**, como os outros botões: o **Onde comprar** e a **Lista** do **Novo item**, a lista do **Mover itens**, o **Alterar** de vários itens, os caminhos do **Roteiro**, o tempo da **Reposição**, o **Desconto fixo**, o **Pronto** da câmera do código de barras e o **Avaliar de novo**.

## 1.123.1

- Em **Configurações › Integrações**, o cartão **Comparar pelo sentido** agora se chama **Achar as ofertas certas**, com a frase «O item da lista não pega oferta de outra coisa: «ovo» não traz «Ovomaltine».» O **Uso da IA** usa o mesmo nome.

## 1.123.0

- **Reposição**: o **Selecionar**, como na lista. Marque vários itens (ou segure o dedo num deles) e toque em **Apagar**. O aviso tem o **Desfazer**.
- **Gráficos**: cada cartão abre e fecha pela seta. No alto, **Abrir tudo** e **Fechar tudo**.
- **Relatório**: o **Mostrar itens** e o **Baixar PDF** ficam num cartão, do mesmo tamanho, como nos outros apps. O Baixar PDF é verde.
- **Relatório**: os cartões ficam separados pelo mesmo vão das outras telas. Antes, os gráficos encostavam um no outro. Os cartões do Relatório não fecham.
- **Configurações › Opções**: as opções ficam mais perto uma da outra. Antes, sobrava espaço entre elas.
- **Escolhas em botões** (os Combustíveis, o Buscar o preço a cada, os tipos de loja, as listas e o Roteiro): como nos outros apps, com a borda, sem o fundo preto e com o ícone. A marcada fica na cor do app, sem o «✓».
- **Avisos**: o aviso que aparece embaixo ficou como o dos outros apps, de cantos redondos e com o **Desfazer** e o ícone à direita.
- **Configurações › Casa**: o título de cada campo fica mais perto do que vem embaixo, como nas outras telas.

## 1.122.0

- **Gráficos › Ordem dos cartões**: o botão fica no fim da própria tela, como no ResolvIA. Arraste um gráfico pela alça para mudar a ordem; vale para todos da casa, no celular e no computador.
- **Ordem dos cartões**: cada gráfico tem a chave **Mostrar**. Desligado, ele sai dos Gráficos e fica apagado na janela.
- **Voltar à ordem de sempre**: volta a ordem de antes, sem ligar de novo os gráficos desligados. Na ordem de sempre, fica apagado.
- **Gráficos**: os cartões ficam separados pelo mesmo vão das outras telas. Antes, um encostava no outro.
- **Uso da IA**: a nota do custo diz com os preços de que mês o CorrerIA estimou o custo, como «com os preços de novembro de 2026». Precisa do CorrerIA 1.141.0.

## 1.121.0

- **Uso da IA**: os **Últimos pedidos** ficam no fim do cartão, depois das notas, iguais aos do CorrerIA (a seta e o relógio; o número só aparece quando há pedidos).
- **Uso da IA**: com a IA pelo CorrerIA, só a nota do CorrerIA. A nota do Gemini, do Claude ou da OpenAI aparece só para a IA que o app usa pelo Home Assistant.
- **Uso da IA** com as palavras novas: «chamada» virou «pedido» e «cota» virou «limite» («1 recusado pelo limite»). O sensor da IA nas **Sensores no Home Assistant** também.
- **Falar**: no computador, a janela é pequena (até 440 px), no meio. No celular, nada muda.
- **F3**: com a Conversa aberta, o F3 fecha a Conversa.
- **Integrações**: o **Como conseguir a chave** do Google e o **Como configurar** do Mercado Livre com o mesmo jeito dos **Últimos pedidos** (a seta e a chave), a um vão só do que vem em cima.
- Textos mais curtos em Configurações: Uso da IA, Memória da IA, Falar, CorrerIA, Sensores no Home Assistant, Versões anteriores e Começar do zero. A nota «O consumo exato fica no painel do provedor da IA» saiu.
- **Uso da IA** na ordem do CorrerIA: os números, as barras com os dias, **Em 7 dias** com os tipos em etiquetas, o **Custo pelo CorrerIA** (hoje, 7 dias, este mês e a lista do mês por tipo), as notas e, por último, os **Últimos pedidos**. Abaixo de 1 centavo, o quadro diz «US$ 0» e «menos de 1 centavo».
- **Comparar pelo sentido** e **Esse preço está bom?** usam o Gemini só pelo CorrerIA, com a chave **Usar o Gemini pelo CorrerIA**. A chave própria do Gemini não é mais usada: quem a usava passa ao CorrerIA (ou fica desligado, sem ele), e a chave guardada é apagada. Sem o CorrerIA, a frase da chave diz o que fazer.
- O botão laranja do alto e o **+** da barra dizem sempre **Adicionar**, em todas as telas. Em Mais › Reposição, ele abre a Nova reposição.
- No rodapé do Mais, o «IA» de EconomIA fica colorido, como no nome no alto.
- Textos revisados em toda a tela: o cartão **CorrerIA** diz o que dá para fazer e, ligado sem uso, como começar; os avisos do microfone, da câmera, das pastas do Home Assistant, do **Importar**, do **Testar no meu celular** e da IA pelo CorrerIA dizem o que fazer; as listas vazias dizem o próximo passo, sem «ainda»; o **Sobre** diz «na Conversa ou no WhatsApp».

## 1.120.1

- A **Memória da IA** não perde frase quando vários apps gravam ao mesmo tempo no Windows. A vez de gravar que outro app acabava de soltar dava «Acesso negado», e o app gravava sem esperar a vez; agora ele espera (até 30 segundos, com vários apps na fila) e, se outro app está lendo o arquivo naquele instante, tenta de novo.

## 1.120.0

- **Comparar pelo sentido** vale agora também para os preços das lojas na busca (a «Batata palha» não vira o preço da «Batata»), para o preço e as ofertas que o CorrerIA e a Conversa mostram e para os preços que o **Esse preço está bom?** já viu. Antes, só as Promoções e o sensor da oferta usavam o sentido.
- Desligado, continua só pelas letras e nenhum nome sai daqui; cada nome é pedido uma vez e fica guardado, e quando o Gemini pede para esperar, as letras seguem sozinhas.

## 1.119.0

- **Claude e Gemini pelo CorrerIA** nas caixas da IA (**Mais › Configurações › Integrações › IA**): com **Usar com o CorrerIA** ligado e as chaves no CorrerIA, **Para conversar** e **Para ler fotos e PDFs** mostram **Claude pelo CorrerIA** e **Gemini pelo CorrerIA**. As chaves ficam só no CorrerIA.
- Por lá a IA não busca na web: os dois não aparecem em **Para pesquisar na internet**. Com a de conversar pelo CorrerIA, a de pesquisar em branco usa a padrão do Home Assistant, e a caixa diz isso.
- Toda chamada da IA passa pelo mesmo caminho: a Conversa, as fotos da lista, os encartes, os folhetos, a nota de compra e os cupons. Pelo CorrerIA, as fotos e os PDFs vão direto para ele, sem passar pela pasta de mídia.
- Se a escolhida deixar de estar disponível (a chave saiu do CorrerIA ou a opção foi desligada), a caixa continua com o nome dela, o alto do cartão diz o porquê e nada vai para outra IA até você escolher outra.
- **Uso da IA**: as chamadas pelo CorrerIA aparecem como «Claude pelo CorrerIA», com os tokens de verdade e o custo, e a nota diz onde ver o consumo e o limite (no CorrerIA).

## 1.118.0

- Novo em **Mais › Configurações › Integrações**: **Esse preço está bom?**. Ligado, cada oferta ganha um botão que diz se o preço está **bom**, **normal** ou **caro**, com uma linha do porquê e os links das fontes:
  - primeiro pelo que o próprio EconomIA já viu desse produto nos últimos 6 meses;
  - depois pela faixa de preço no Brasil, que o Gemini procura com a busca do Google (guardada por 7 dias).
- As mesmas três escolhas do Comparar pelo sentido: **Pelo CorrerIA**, **Chave própria** (a mesma chave do Gemini) ou **Desligado**. Desligado, o botão não aparece e nada sai daqui.
- Vão só o nome do produto e o tamanho: nada da casa, do CEP nem da cidade.
- O CorrerIA e a Conversa também respondem «esse preço está bom?». As buscas contam no **Uso da IA**.

## 1.117.0

- Com a chave do **Google Places** e a **Routes API** ligada no mesmo projeto do Google, o EconomIA passa a usar as distâncias de carro:
  - no **Roteiro**, cada parada mostra os km e o tempo de carro, e as lojas vêm na melhor ordem pelo Google, com o total de km e de tempo, ida e volta;
  - na oferta comparada, a loja mais barata diz quanto economiza e quantos km a mais são, ida e volta («economiza R$ 4,00, mas são 3,2 km a mais»);
  - o CorrerIA recebe os km, o tempo e a ordem na ferramenta do Roteiro.
- O cartão do Google Places ganhou os passos para criar a chave, com o de ativar também a Routes API. Se o Google recusar o Routes, o cartão e o Roteiro dizem o que fazer, e as distâncias ficam em linha reta, como antes.
- Cada loja é pedida uma vez a cada 30 dias. A casa vai só como o ponto de partida das rotas e não fica guardada em lugar nenhum.

## 1.116.0

- Novo em **Mais › Configurações › Integrações**: **Comparar pelo sentido**. Com ele, o EconomIA confere se a oferta é mesmo o item da lista pelo sentido do nome, não só pelas letras: «Leite integral 1 L» acha o «Leite UHT Integral … 1 litro», e a «Batata palha» não passa por «batata». Três escolhas:
  - **Pelo CorrerIA**: usa a chave do Gemini que está no CorrerIA, a mesma para todos os apps (a escolhida quando o CorrerIA tem a chave);
  - **Chave própria**: uma chave do Gemini só para o EconomIA, criada no Google AI Studio (os passos estão no cartão); a tela mostra só o fim, ••••1234;
  - **Desligado**: compara pelas letras, como antes.
- Vão só nomes de produtos e de ofertas, cada um uma vez (fica guardado). Se o Gemini não responder, a comparação pelas letras continua. As chamadas aparecem no **Uso da IA**, em «Comparar pelo sentido».

## 1.115.0

- O CorrerIA recebe o gasto de cada mês separado em **mercado**, **farmácia** e **pet shop**, para o «Orçamento × realizado» comparar com o orçamento de cada um. O tipo vem da loja no **Onde** (pelo nome, também quando a nota traz o nome comprido) ou, de uma loja que o app não conhece, pelo nome («Drogaria…», «Supermercado…», «Pet…»). A loja online e o posto ficam só no gasto total.

## 1.114.0

- A IA do CorrerIA (WhatsApp, Claude, MCP) acerta mais nos preços e nas ofertas:
  - uma oferta só conta quando é o produto mesmo, pela regra do **Buscar item**: «ovo» não traz mais o achocolatado com «ovo» no nome, «leite» não traz o leite condensado e «arroz» não traz a farinha de arroz; e «ovo» acha os «Ovos»;
  - com o tamanho no item («Arroz 5 kg»), a oferta de outro tamanho vem à parte, para comparar pelo preço por quilo;
  - a oferta vencida não aparece mais;
  - o preço, a lista e as ofertas dizem o tamanho, o preço por quilo, litro ou unidade e o dia da busca;
  - o item da lista é achado também pelo plural, sem acento ou com um erro de digitação («arros», «papel tolha»); com dois parecidos (os dois leites), a IA traz os dois e pergunta qual, nunca escolhe um sem avisar.
- O sensor **oferta da lista** e as **Promoções** do CorrerIA seguem a mesma regra.

## 1.113.0

- Privacidade: o CEP e o endereço da casa não saem mais do app pelo CorrerIA (WhatsApp, Claude, MCP).
  - O **endereço pelo CEP** do CorrerIA só responde o CEP que você disser; sem CEP, pergunta qual é (antes, mostrava a rua, o bairro e a cidade da casa).
  - As **opções** pelo CorrerIA dizem só se a casa tem CEP, sem o número; trocar o CEP por lá confirma a troca sem repetir o número nem o endereço.
  - Na tela do app, nada muda: o endereço continua embaixo do CEP, em **Configurações › Casa**.

## 1.112.2

- O **Buscar item** deixa de fora mais produtos que levam o nome do item mas são outra coisa:
  - o item depois de outra palavra («Bolo de cenoura» no **Cenoura**, «Forma para bolo», «Leite com chocolate», «Cerveja sem álcool»), mesmo quando é o único da loja; o corte e a embalagem («Peito de frango», «Lata de atum») ainda contam;
  - a palavra derivada e o nome com hífen («Cafeteira» no **Café**, «Pimenta» no **Pimentão**, «Alho-poró» no **Alho**);
  - o produto para outro uso («Shampoo para cães», «Perfume para carro»), a não ser que seja o jeito comum de vender o item («Coleira para cães»);
  - no item de uma palavra, o «de» ou «em» menos comum («Sal de banho»; «Abacaxi em calda» quando outra loja tem o abacaxi);
  - no **Parecido**, o outro do mesmo tipo («Escova dental» na **Escova de cabelo**, «Caldo de carne» no **Caldo de galinha**);
  - o «Macarrão Instantâneo Espaguete» no **Macarrão espaguete**.

## 1.112.1

- A estrela do **Avaliar** no **Comparar tamanhos** tem a classe dela: não passa mais pelo botão de escolher a linha.

## 1.112.0

- **Mais › Gráficos**: cinco gráficos que respondem uma pergunta, cada um com a frase do que está bom ou ruim e o que fazer:
  - **Pago acima do menor preço**: quanto das suas compras saiu no menor preço que o app achou, mês a mês.
  - **Economia de verdade**: o que você pagou contra a média das lojas no mesmo dia (só preço por unidade).
  - **Gasto por mês e por loja**: o total de cada mês, nas 3 lojas onde mais gasta.
  - **Reposição: real × planejada**: de quanto em quanto tempo cada item volta de verdade, contra o **A cada**; diz quais acabam antes ou duram mais.
  - **Combustível**: a gasolina e o etanol mês a mês, pela ANP, e qual compensa (só com os **Postos de combustível** ligados).
- Sem histórico, cada um diz **Ainda juntando dados** e o que falta, sem gráfico vazio.
- **Mais › Relatório**: o cartão do app, os números do mês, os mesmos gráficos e a marca da CorrerIA Code. **Baixar PDF** faz o PDF no servidor, igual à tela. **Mostrar itens** (desligado de início) põe a lista com o mais barato de cada item. Trocar o filtro não pisca.
- O app passa a guardar o **total de cada compra** (a nota lida pelo CorrerIA vale pelo dia na loja; sem nota, os preços pagos), 400 dias, e o preço da ANP de cada mês, 36 meses. Os dois entram no backup.
- No CorrerIA, a ferramenta nova **economia_indicadores** responde «como estamos», «o que piorou» e «estou gastando mais?».

## 1.111.0

- **Avaliar**: com a IA ligada, o cartão do item tem o botão **Avaliar** (a estrela), e cada linha dos **Similares** e do **Comparar tamanhos** também. A janela **Avaliação** procura na internet as avaliações de verdade daquele produto (o nome, a marca e o tamanho): a nota e quantas avaliações em cada lugar (as páginas das lojas, o Mercado Livre, a Amazon e o Reclame Aqui da marca), a média, 3 prós, 3 contras, os problemas que se repetem e uma linha dizendo se ele é melhor, igual ou pior que o item de agora da lista. Tudo vem com o link de onde saiu; sem nada achado, «Não achei avaliações desse produto».
- A avaliação fica guardada por 30 dias; o **Avaliar de novo** procura outra vez. Na janela, o **Amar** e o **Odiar** marcam o produto no InventarIA, como no Escolher a marca. Conta no **Uso da IA** (Avaliação).
- Nos **Similares**, o **Pôr na lista**, o **Trocar por este** e o **Avaliar** viram botões com ícone, lado a lado e do mesmo tamanho.
- No CorrerIA, a ferramenta nova **economia_avaliar_produto** faz o mesmo pela conversa ("esse é bom?", "vale a pena trocar?").

## 1.110.2

- O **Buscar item** acha mais o item certo e menos o produto errado:
  - os itens de higiene e de beleza (enxaguante, batom, hastes, mamadeira) voltam a ter preço nas lojas, que os põem na seção «Higiene e Beleza»;
  - a ração, o petisco e o produto de farmácia não entram mais num item de mercado: o **Parecido** só é procurado nas lojas da categoria do item, e a seção de bicho ou de saúde fica para o item que é disso;
  - a loja que escreve a palavra da família na frente («Pão Bisnaguinha», «Limpador Desengordurante») é aceita, a não ser que outra loja tenha o item com o tipo na frente: aí o «Lenço desinfetante» continua fora do «Desinfetante»;
  - «Macarrão de sêmola» é macarrão e «Vinagre de álcool» é vinagre; «Sabonete de arroz» continua fora do «Arroz»;
  - «Sem açúcar» e «Zero açúcar» no nome não casam com o item «Açúcar»;
  - o **Parecido** do «Extrato de tomate» não é mais outro extrato, e o do «Macarrão espaguete» não é o instantâneo;
  - o produto em outra medida (o leite em pó, em quilo, num item de litro) fica de fora.
- O tamanho dos pacotes sai certo: «1 kg Leve 3 Pague 2» são 3 kg; «510 g Leve 6 Pague 5 Unidades» são 510 g; «Fardo 27 Unidades 200 ml», «30 m Pack 12 Unidades» e «3x50 Unidades» contam todas as embalagens.
- A **economia** que o CorrerIA, os sensores e o exportar leem deixa de fora o preço que a tela põe à parte (sem tamanho ou de um kit), como a tela.
- Uma loja não some mais da busca quando ela traz nomes de produto novos.

## 1.110.1

- A **Shopee** só é consultada quando está marcada em **Mais › Lojas › Online**, como o AliExpress: com as chaves salvas e a Shopee desmarcada, nenhuma busca sai para ela, e **Integrações** diz «Ligada, mas a Shopee está desmarcada em Mais › Lojas › Online». Salvar as chaves marca a Shopee sozinho.
- No CorrerIA, o que está desligado aqui some: sem os **Postos de combustível**, sai a ferramenta do combustível; sem **Usar IA**, sai a de ler a foto da lista; sem a aba **Online**, as instruções não falam de lojas online. Os **Folhetos** agora dão para ligar e desligar pelo CorrerIA também.
- O CorrerIA sabe o que está ligado no EconomIA (as lojas online, a Shopee, os postos, a Reposição pelos outros apps, os folhetos e a IA).
- Com os **Consumíveis do InventarIA** ligados e o InventarIA sem compartilhar, o app diz por quê: «O InventarIA não está compartilhando: ligue em InventarIA › Opções», nas Opções e no **Escolher a marca** (no lugar do amar e do odiar).
- A chave do CorrerIA se chama **Usar com o CorrerIA**, como nos outros apps.

## 1.110.0

- **Escolher a marca**: no item sem marca (como «Leite» ou «Sabão em pó»), o **Buscar item** abre a janela **Escolher a marca**: o app procura o produto nas lojas com busca no site (como Giassi e Angeloni) e mostra cada um numa linha, com a foto da loja, o menor preço, onde está e o preço por litro ou quilo, do mais em conta para o mais caro. Toque no que você quer: ele entra na lista no lugar do item, com o **Desfazer**. **Buscar só o preço** faz a busca de antes. O item com marca continua como era.
- Com o InventarIA (1.179.3 ou mais novo) e os **Consumíveis do InventarIA** ligados, o que vocês amam aparece no alto da janela, com o coração (**Vocês amam**), e o que vocês odeiam fica no fim, em cinza (**Vocês não gostam**), e ainda dá para escolher. O coração e o polegar para baixo de cada linha marcam o produto como amado ou odiado lá no InventarIA; o mesmo toque tira, com o **Desfazer**, e a lista se reordena na hora. Com o InventarIA fora do ar, aparece o aviso e nada muda.
- **Novo item**: escrevendo, por exemplo, «leite», aparece embaixo do campo **Vocês amam: …** (toque para usar o nome) e, se for algo que vocês marcaram como odiado, o aviso em laranja. O aviso só avisa: dá para pôr do mesmo jeito.
- O CorrerIA responde «qual leite eu compro?»: as marcas nas lojas, com o preço por litro, o que vocês amam e o que não gostam.
- Cada opção do **Escolher a marca** diz o tamanho, a loja e quanto sai a mais por litro (ou quilo) que a mais em conta. O item que a busca de antes já tinha casado com um produto («Produto: …») também abre a janela no **Buscar de novo**.
- O **Buscar item** não confunde mais o produto: «Leite» não traz leite de colônia, leite condensado, leite de coco nem doce de leite (só quando você escreve isso), e produto de perfumaria ou cosmético fica de fora de um item de mercado.
- O **Parecido** (quando a loja não tem com o nome do item) mantém o tipo do produto: «Lava-louças em pó» nunca vira um limpador cremoso. E o parecido nunca aparece como **Mais barato**: com só ele, o título diz **Parecido**, e a IA continua procurando nas outras lojas.
- A **economia** do item compara só preços do mesmo tamanho. O preço que veio sem tamanho (um anúncio da Shopee sem o tamanho no título) e o preço por litro mais de 3 vezes o dos outros (deve ser um kit ou uma caixa) aparecem numa linha à parte, com o porquê, fora da economia e do mais barato. «12x1L» e «1 L caixa com 12» contam como 12 litros.
- Com a aba **Online** e a IA ligadas, o **Buscar item** pergunta sempre à IA pelos marketplaces de **Mais › Lojas › Online**, mesmo com preço da Shopee ou do AliExpress: os preços das lojas aparecem logo, e o online chega depois («Buscando online…»). Em limpeza, higiene, pet, bebidas e mercearia, a busca procura também as embalagens grandes (galão de 5 L, fardo, refil) para o **Comparar tamanhos**.
- Embaixo do item, **Procurado em**: as lojas onde o app procurou, as que não acharam nada, as que não responderam e o online pela IA (ou por que não).
- **Carrefour** e **Sam's Club** entram em **Mais › Lojas › Online**, desligados de início.

## 1.109.0

- **CEP**: em Mais › Configurações › Casa, embaixo do CEP aparecem a rua, o bairro e a cidade (pela BrasilAPI), para conferir. Na **Loja que não apareceu** (Mais › Lojas), o CEP preenche o endereço; complete o número. O endereço fica na linha da loja e vai junto na busca com IA. Sem internet, os campos ficam como você escreveu.
- O CorrerIA mostra o endereço de um CEP (o da casa ou o de uma loja), e o CEP novo da casa vem com o endereço.
- **Reposição**: o consumível do InventarIA que tem foto lá aparece com ela à esquerda da linha (com o InventarIA 1.179.2 ou mais novo).
- **Reposição**: com a lista vazia, saiu o **Nova reposição** do fim do cartão; o do alto (no computador) e o **+** da barra (no celular) fazem o mesmo.
- **Buscar item**: dá para buscar vários itens ao mesmo tempo. O que não começa na hora espera na fila, e cada card diz se está **Na fila** ou **Buscando…**; o preço e o erro de cada um aparecem no card dele, e tocar de novo no que já está buscando só diz o andamento. O mesmo vale para o **Buscar ofertas** e o **Comparar preço** de cada oferta (e para o CorrerIA): nada é recusado. Uma busca que trava solta a vez sozinha depois de alguns minutos.
- **Buscar item**: quando a loja escreve o produto de outro jeito (por exemplo, "detergente em pó para lava-louças" para quem escreveu "sabão em pó para lava-louças"), a busca tenta de novo sem o tamanho e a embalagem, depois só com a marca e o tipo, e depois só com o tipo; o que vier assim aparece como **Parecido**, para você conferir. Se as lojas não responderem, o card diz **As lojas não responderam. Tente de novo.**, em vez de "não achei".
- **Novo item**: o **Colar mensagem**, o **Histórico** e o **Código de barras** abrem e fecham no mesmo toque, marcados enquanto abertos, e abrir um fecha os outros. O **Voltar** do celular fecha só a caixa aberta. A janela abre sempre com tudo fechado, e a caixa da mensagem não tem mais o **Fechar**.
- Saiu o **Ler com IA** do alto, no computador: ler foto ou mensagem é pelos quadrinhos do **Novo item**.
- **Novo item**: o **Onde comprar** e a **Lista** viraram botões (o escolhido fica cheio na cor do app), como nos outros apps.
- **Mover itens**: o **Mover para** e o **Todos** com os botões do mesmo tamanho dos outros.
- **Roteiro**: no computador, a **Lista** da Preparação fica numa linha só dela, embaixo do Paradas e do O que comprar.
- **Roteiro**: saiu, por enquanto, o **Somar o combustível da ida e volta de carro** (o preço dos postos continua no cartão Combustível). O que você tinha escrito fica guardado.

## 1.108.0

- O **+** da barra de baixo (no computador, o **Adicionar item** do alto, ou o **F2**) abre a janela **Novo item**, como nos outros apps: no alto, os quadrinhos (**Escolher fotos**, **Colar mensagem**, **Falar**, **Histórico** e **Código de barras**); depois, o **Item** e o **Onde comprar** (que fecha); embaixo, **Adicionar e abrir outro** e **Adicionar**. Ela abre na lista que o Agora mostra (com mais de uma lista, dá para trocar). O cartão **Itens da lista** agora é só a lista.
- Na **Reposição**, cada linha tem o **−** e o **+** de um dia: a linha muda na hora e o app grava logo depois do último toque, com o **Desfazer**. Na tela estreita, os dois viram o **⋯**, com o − e o + grandes. O CorrerIA também põe e tira dias.
- O **Editar reposição** não tem mais o **Escolher de outro app** (ele fica só na Nova reposição).
- O cartão do **Agrupar por** da Reposição ficou da altura do padrão.
- No **Agora**, o **Buscar ofertas** fica logo embaixo do cupom e antes das Oportunidades, com o mesmo espaço em cima e embaixo. Fechar o cartão das **Oportunidades** fecha junto o **Ofertas para você**.
- Nas **Ofertas**, saiu o aviso «não achei em outras lojas»: quando a comparação não acha nada, nada aparece. Os avisos de erro continuam.
- Os dois botões de baixo das janelas (**Adicionar e abrir outro** e **Adicionar**, como na Nova lista) ficam do mesmo tamanho, lado a lado, sem um passar por cima do outro.
- O **Vamos começar** só aparece na instalação nova (sem itens, histórico, reposição nem perfil), e diz para tocar no **+**.
- Espaços no padrão na janela Novo item; saíram as frases de explicação dos quadrinhos e do Histórico (que só aparece com itens), e a lista vazia diz só «Nada em <lista> ainda.».

## 1.107.0

- O botão do meio da barra de baixo é o **+**, como nos outros apps: no Agora abre o **Adicionar item** e em Mais › Reposição abre a **Nova reposição**. A **Nova reposição** do fim da lista só aparece com a lista vazia.
- O **Buscar ofertas** saiu do meio da barra e fica no **Agora**, embaixo do cupom de economia (no computador, continua no alto).
- O **Agrupar por** da Reposição e da lista não diminui mais a letra para caber: no celular, com quatro escolhas, elas ficam em duas linhas, com o ícone.
- Em Mais › Lojas › **Cupons do app**, o **Tirar foto** abre a câmera do app: tire um print atrás do outro e toque em **Pronto**. O **Escolher prints** continua ao lado.
- O **Falar** abre a janela **Falar**, como nos outros apps: o microfone, o tempo e só o **Pronto** embaixo. O **Pronto** fecha a janela, e os itens ditos aparecem no Adicionar item para conferir. Gravando, o Voltar do celular só para de gravar.
- A **Conversa** como nos outros apps: o ícone no título, o X e o microfone sem o fundo, e o **Nova conversa** só aparece depois da primeira mensagem.
- Os vãos entre os blocos no padrão: o Buscar ofertas a 18 px do cupom, e nas Ofertas as abas sem a linha a mais antes do Procurar.
- No cartão **Listas**, os botões ficam numa grade, todos do mesmo tamanho, e o **Nova lista** (com o +, em laranja) é um deles.
- **Mover itens**, **Nova lista**, **Editar** e **Apagar lista** abrem numa janela, como nos outros apps: o título com o ícone, os campos com título que fecham (o Mover para, os Itens com o **Todos**, o Ícone) e o botão verde na largura, sem o Cancelar. O X, o toque fora e o Voltar do celular fecham, sem sair do app. A **Nova lista** tem o **Adicionar e abrir outro**.
- No Agora, o **Fechar tudo** e o **Abrir tudo** ficam no alto, antes das Listas e das Oportunidades.
- Saíram as dicas em cima da lista («Pode escrever só o produto…») e o «Abra uma lista para pôr itens.» do cartão (o aviso aparece só quando você tenta pôr um item sem lista aberta).

## 1.106.0

- **Combustíveis**: cada posto tem o **Mapa**, que abre o endereço dele no Google Maps.
- **Ofertas** no computador: o **Resumo** e os **Cupons e clubes** lado a lado, no alto, e as ofertas embaixo, na largura toda.
- O **Procurar** de todas as telas (Ofertas, Lojas, Reposição, Combustíveis, Configurações e a barra lateral) tem o fundo cinza dos outros apps e não fica mais parecido com os filtros.
- **Reposição**: as linhas com o mesmo espaço e a mesma letra das outras listas.

## 1.105.0

- **Amados e odiados**, do InventarIA (1.178.0 ou mais novo, com **Consumíveis do InventarIA** ligado): o item da lista que vocês amam ganha o coração e o porquê. Com preço, a conta: «O que vocês amam sai R$ 5,49 (Giassi), 17% a mais que o mais barato: R$ 4,69.». Na lista resumida, o coração ao lado do nome.
- O que vocês odeiam nunca é sugerido: a marca ou o produto odiado sai dos preços, dos tamanhos, dos similares e das ofertas, e a busca de preços não traz. O que você escreveu na lista com a marca continua.
- A Conversa com a IA e o CorrerIA sabem o que vocês amam e o que odeiam.
- **Adicionar e abrir outro** na **Nova reposição** e no **Novo item** que o CorrerIA abre: adiciona e deixa a janela aberta, limpa, para o próximo.
- Com o **Agrupar por Nenhum**, a lista fica num cartão só, **Itens**, que fecha como os grupos, com o **Abrir tudo** e o **Fechar tudo**.
- Os botões voltam a ter o ícone: quando falta lugar, o nome quebra a linha e a letra diminui antes de o ícone sair.

## 1.104.3

- No aviso das lojas, saiu o «Escolha quem recebe» embaixo das pessoas: os botões já dizem.

## 1.104.2

- O **Ir para o começo** fica bem no fim da tela, ou logo acima da barra de baixo do app. Antes ficava mais alto, com um vão embaixo.

## 1.104.1

- Simular carrinho sem o CEP salvo: o aviso diz o lugar certo, **Mais › Configurações › Casa**.

## 1.104.0

- **Simular carrinho** no Roteiro: numa parada no Giassi, no Angeloni ou em outra loja com o mesmo site, o botão põe os itens da parada no carrinho do site da loja, pelo seu CEP, sem comprar. Aparecem o preço de agora, o que está fora do estoque, o frete de entregar e o de retirar na loja, o frete grátis e as promoções do carrinho.

## 1.103.1

- O **Testar** da chave do Brave faz uma busca qualquer, sem o nome de uma loja ou de uma cidade.

## 1.103.0

- **Agora**: as listas prontas ficam num cartão **Listas**, que fecha pelo título. No computador, o cupom de economia fica à esquerda e, à direita, o Listas em cima das **Oportunidades**, que também viram um cartão que fecha. No celular, o Listas vem antes do cupom.
- **Item sem preço**: o quadro diz só que não tem preço e, quando a busca sugere outro nome, «Quis dizer …? Toque no nome para trocar.» numa linha dele. Embaixo, a quantidade na largura toda e, lado a lado, o **Buscar item** e o **Comprei hoje**; depois, o **Qualquer** e o **Tirar da lista**.
- Saiu a etiqueta «Veio do Home Assistant» dos itens.
- No computador, a quantidade e os botões dos itens lado a lado ficam alinhados embaixo. Num grupo, a linha em pé à direita do último item vai até o fim do cartão.
- **Ofertas**: as categorias ocupam a largura toda. O **Procurar** sai do cartão das Ofertas e vai para o alto da tela, com o **Abrir tudo** ao lado, e procura também nos cupons. O Melhor cupom agora e o Destaque para você ficam num cartão **Resumo**, que fecha pelo título. No computador, as Ofertas ficam à esquerda e, à direita, o Resumo com os **Cupons e clubes** embaixo.
- **Roteiro**: dois cartões. Primeiro a **Preparação** (as paradas, o que comprar, a lista, o pedido online e o combustível), depois o **Roteiro de compras**. Os vãos seguem o padrão dos apps, e o Abrir tudo fica numa linha fina em cima.

## 1.102.0

- **Configurações em duas colunas** no computador: os cartões de Integrações, Dados, Aparência e Opções ficam lado a lado, como já ficava a Casa. Em linhas de dois: os dois de cada linha têm a altura do maior e terminam juntos. Procurando, um cartão sozinho usa a largura toda. No celular, nada muda.
- **Opções › Lojas** e **Combustíveis**: os espaços seguem o padrão. O título de cada campo fica junto das escolhas, e os campos e o quadro do aviso têm o mesmo vão entre si.

## 1.101.0

- **Opções › Lojas**, um cartão novo: o **Encontrar lojas a cada** (Nunca, 7, 15 ou 30 dias) e, com a IA ligada, o **Procurar os benefícios a cada** (Nunca, 30, 60 ou 90 dias). Com um prazo, o app faz sozinho o que os botões de Mais › Lojas fazem.
- **Avisar no celular**: embaixo de cada prazo, a chave do aviso, o **Quem recebe** (as pessoas da casa no Home Assistant) e o **Testar no meu celular**, como nos outros apps. O aviso diz as lojas novas perto de casa ou o clube e o benefício novo de cada loja, e o toque abre Mais › Lojas.
- O CorrerIA também: a `mudar_opcoes` muda os dois prazos e liga os avisos (`encontrar_lojas_a_cada_dias`, `beneficios_a_cada_dias`, `avisar_lojas_novas`, `avisar_beneficios_novos`), e a `opcoes` mostra os quatro.
- O **Adicionar item** do CorrerIA abre o item novo também quando o app estava em Mais › Reposição (antes, abria a Nova reposição).
- Em **Opções**, o **Atalho no celular** volta a ser o último cartão, depois do Combustíveis.

## 1.100.0

- **Postos de combustível no Onde**: em **Configurações › Casa › Onde**, os Postos de combustível ficam junto dos tipos de loja e vêm ligados. Desligados, somem o Combustíveis do Mais e as opções dele.
- Os postos seguem a **distância do Onde**, a mesma das lojas. A Distância dos postos saiu das Opções.
- **Buscar o preço a cada** (em **Opções › Combustíveis**): Nunca, 7, 15 ou 30 dias. Com um prazo, o app busca os preços da ANP sozinho.
- Quando o mapa dos postos não abre, o **Atualizar** tenta só o mapa de novo, sem baixar outra vez o arquivo da ANP.
- **Desconto em qualquer loja**: o **Desconto** aparece também nas lojas online que a busca ainda não trouxe e nas lojas que você adicionou. Ele passa a valer quando a loja aparece nos preços.
- **Mais › Lojas**: o **Só sem fonte de preço** fica no cartão do **Filtros**, embaixo do Procurar. O cartão fecha pelo título e mostra o que está escolhido.
- **Barra lateral**: os itens do **Para comprar** quebram a linha e não rolam mais para o lado.
- **Desconto fixo**: os campos da janela com os espaços dos outros apps e as escolhas na largura do campo.
- Os **Benefícios**, o **Como foi testado** e a entrega das lojas abrem num quadro recuado, como nos outros apps.
- O CorrerIA também: a `mudar_opcoes` liga e desliga os postos (`postos`) e muda o prazo (`buscar_preco_a_cada_dias`). A `desconto_loja` aceita qualquer loja pelo nome.

## 1.99.0

- **Combustíveis pela distância**: em **Configurações › Opções › Combustíveis**, a **Distância dos postos** (a cidade toda, até 2, 5, 10 ou 20 km). Com uma distância, aparecem só os postos perto da casa, cada um com os quilômetros, também os das cidades vizinhas que ficam no raio. O app acha os postos no mapa do OpenStreetMap, pela localização da casa no Home Assistant, e guarda o mapa por 7 dias.
- Sem o mapa da distância nova, aparecem os postos da cidade toda, com o aviso; o **Atualizar** busca o mapa.
- O CorrerIA também: a ferramenta `combustivel` responde pelos postos do raio, e a `mudar_opcoes` muda a distância.

## 1.98.0

- **Configurações › Casa**: a tela Casa virou uma aba das Configurações, logo depois de Integrações, com o Onde, quem mora, a rotina de compras, as restrições, os interesses e o que nunca mostrar. O **Procurar** das Configurações acha esses cartões também. O Mais ficou com Lojas, Reposição, Combustíveis, Configurações e Sobre.
- **Onde**: sem o Salvar. O CEP se salva sozinho quando tem os 8 números; a distância e os tipos de loja, no toque. Saiu também a frase de baixo.
- **Combustíveis**: uma tela própria em Mais, com um cartão por combustível (a média e os postos mais baratos), o **Procurar** (um posto ou um bairro) e o **Abrir tudo** no alto. Em **Configurações › Opções › Combustíveis**, escolha quais aparecem, como só a gasolina; vale também para o CorrerIA.
- **Lojas**: as **Lojas perto de casa** na largura toda, com os **Cupons do app** embaixo. O **Procurar** subiu para o alto da tela, com o **Abrir tudo** ao lado.
- **Reposição**: o **Procurar** e o **Abrir tudo** no alto, o **Agrupar por** (Categoria, Quando repor, De onde veio ou Nenhum) e cada grupo num cartão que fecha. O X da linha saiu: o **Apagar**, vermelho, fica dentro do Editar reposição, com o **Desfazer**. No computador, a **Nova reposição** é o Adicionar do alto.
- **O alto da tela**: o **Buscar ofertas** fica no alto, ao lado do Adicionar item, e a linha da última busca saiu; o cabeçalho não quebra mais em duas linhas. O **Ler com IA** ficou na cor do app.
- **Barra lateral**: no lugar das ofertas por tipo de loja, os itens **Para comprar**, com o **Procurar**; o toque leva ao item na lista.
- O **Falar** funciona também com o cartão dos itens fechado (ele abre o cartão).
- O **Abrir tudo** e o **Fechar tudo** aparecem sempre que há algo que fecha, também um cartão só.
- Os cartões fechados ficam só com o título, com o mesmo respiro em cima e embaixo.

## 1.97.1

- **Janelas**: o **Abrir tudo** e o **Fechar tudo** ficam no cabeçalho, ao lado do X, e saiu a linha fina que vinha logo embaixo dele (eram duas linhas seguidas no alto). No celular, só o ícone.

## 1.97.0

- No **Hoje nos apps** do CorrerIA, a EconomIA mostra os itens da lista de compras, cada um com quantas unidades e o preço mais barato da última busca, no lugar de só quantos itens a lista tem.

## 1.96.1

- No computador, o Tab para uma vez só em cada campo de escolhas (também nas cores) e vai para o que vem depois; as setas andam entre as opções. O Tab também não para mais no ‹ Voltar de uma janela nem no **Ver mais**.

## 1.96.0

- **Ofertas**: o **Melhor cupom agora** e o **Destaque para você** têm o seu ícone, com o nome em cima e o número embaixo, como os resumos dos outros apps.
- No computador, as janelas de adicionar e de editar (o Novo item, a reposição, o Desconto fixo) ficam bem mais largas, até 1280 px, com mais espaço para os campos e os botões.
- No computador, os botões de uma escolha ficam numa linha só quando todos cabem inteiros, do mesmo tamanho.

## 1.95.0

- **Similares**: o **Pôr na lista** de um similar que já está na lista diz **Tirar da lista**, e o mesmo toque tira, com o **Desfazer**.
- No computador: o **F1** põe o cursor no **Procurar**, o **F3** abre a Conversa, o **Ctrl+>** abre tudo, o **Ctrl+<** fecha tudo e o **F6** faz o que o botão diz. O clique numa aba já põe o cursor no **Procurar** dela.

## 1.94.19

- Um pedido de fora do Home Assistant recebe a recusa, sem a conexão cair no meio.

## 1.94.18

- Casa: **O que acompanhar** virou botões de escolha de 50 px, como os outros grupos (eram caixinhas).
- No computador, os cartões ficam mais perto uns dos outros.
- No celular, **Comparar** e **Selecionar** tiram o ícone e ficam com o nome; o **Adicionar** do **Nunca mostrar** fica na largura do cartão.
- Os botões pequenos de texto (como o **Limpar lista** e o **Como configurar**) ficaram mais altos para o dedo.
- Os botões verdes (como o **Criar backup**) e os laranja (como o **Adicionar**) ficaram um pouco mais escuros: o texto branco lê melhor.
- O contorno que mostra onde está o teclado (Tab) aparece bem em qualquer fundo, e os textos pequenos em cinza e a versão no pé das Configurações ficaram mais escuros.
- No computador, o título de cada tela ficou menor.
- Integrações: o Google AI Studio avisa que o site é em inglês.

## 1.94.17

- **Versões anteriores**: ficam as 3 automáticas e as 3 de antes (de importar, restaurar, limpar a lista ou começar do zero) mais recentes. Antes, meia hora de uso tirava a cópia de antes de começar do zero.
- Restaurar um backup ou uma versão é tudo ou nada: se um arquivo não grava, os outros voltam como estavam.
- O site de uma loja, o encarte e as páginas de produto só abrem na internet: um endereço (ou um redirecionamento) que leva à rede da casa não abre.

## 1.94.16

- Mudar uma opção de Lojas ou dos mercados da região enquanto a busca roda mostra o aviso «Espere a busca terminar.» na hora. Antes, às vezes a conexão caía e o aviso não aparecia.

## 1.94.15

- A tela volta a abrir certa depois de recarregar a página. Antes, ao voltar ao app, a página podia ficar parada, sem os botões funcionarem.

## 1.94.14

- Salvar com a lista já mudada em outro aparelho não apaga mais o que o outro fez: o app avisa e mostra o que está gravado, para você conferir.
- A cópia feita antes de **Começar do zero** ou de restaurar leva também as ofertas, o histórico de preços e o **Você pagou**. Restaurar essa cópia traz tudo de volta.
- Restaurar um backup deixa os dados como estavam nele, sem sobras de depois.
- Um encarte por foto lido enquanto a busca roda não some mais no fim da busca.
- Com a lista do Home Assistant ligada, um item novo não aparece mais duas vezes lá.
- Com um assistente de conversa escolhido para pesquisar, a página lida na internet continua sendo só material, nunca uma ordem, e a Memória da IA vai junto.
- O encarte do site e as páginas de produto só são lidos quando o site deixa (o robots.txt).
- O **Comprei** pelo CorrerIA não deixa mais a tela parada esperando o InventarIA. O preço pago escrito como «12,50» vale.
- Mostrar de novo várias ofertas escondidas pelo CorrerIA: todas voltam, também depois de juntar com a tela.
- Uma leitura começada logo depois da meia-noite não some mais da lista de leituras.

## 1.94.13

- O botão de voltar ao começo agora se chama **Ir para o começo**. Ficou um pouco maior e sem transparência, como a barra fina do alto. Ele some com uma janela, a Conversa ou uma confirmação aberta. O toque leva ao começo e põe o foco no título da tela.
- Os cartões não entram mais esmaecidos ao rolar. Um campo errado volta a ficar vermelho só depois do **Salvar**.
- O termo procurado fica marcado só nos resultados, sem pegar a barra lateral nem o alto da tela.
- Com leitor de tela, o aviso de um campo errado é lido uma vez só.
- Num celular com o navegador antigo, o **Roteiro** não abre mais em branco.
- Um envio grande demais mostra o aviso, em vez de a conexão cair. O aviso também diz quando o envio veio vazio.
- Por dentro: o servidor ficou mais protegido, a gravação dos dados ficou mais segura se faltar luz e saiu o código que nenhuma tela usava.

## 1.94.12

- Por dentro: os dados e as chaves guardadas são gravados de um jeito mais seguro, e o servidor aguenta melhor conexões ruins.

## 1.94.11

- O botão **Voltar ao topo** fica atrás das janelas abertas.
- Por dentro: arrumação no código do teclado e da rolagem.

## 1.94.10

- Os botões verde e laranja voltam às cores de sempre: com a cor nova, o F4 do computador não achava o botão **Salvar**.

## 1.94.9

- Os botões verde e laranja ficaram um pouco mais escuros, mais fáceis de ler. Com leitor de tela, dá para pular direto para o conteúdo da página.

## 1.94.8

- Depois de rolar, aparece embaixo, à direita, o botão redondo **Voltar ao topo**, com a seta para cima. No alto, uma barra fina mostra quanto a tela já rolou.

## 1.94.7

- Nada muda na tela: só arrumação por dentro.

## 1.94.6

- Nada muda na tela: só arrumação por dentro.

## 1.94.5

- O termo procurado fica marcado na tela, e os cartões entram com um leve esmaecido ao rolar.
- Com leitor de tela, o aviso de um campo errado é lido em voz alta.

## 1.94.4

- Nada muda na tela. Por dentro: o app pede ao navegador para seguir o tamanho de letra do celular, onde ele já sabe fazer isso, e deixa para depois o que roda em segundo plano.

## 1.94.3

- Os títulos quebram a linha de um jeito mais equilibrado, e o nome de um campo preenchido errado também fica vermelho.

## 1.94.2

- As fotos chegam com o espaço certo, e a tela não pula enquanto carregam. Um campo preenchido errado fica com a borda vermelha quando você sai dele.
- Por dentro: o servidor manda menos dados e ganhou mais proteção.

## 1.94.1

- Telas mais leves nas listas de ofertas e histórico, sem clarão ao abrir no tema escuro e sem deslocar a página no computador.
- Busca por código e caixas de seleção mais seguras no teclado do celular, além de limpeza interna para o navegador moderno.

## 1.94.0

- **Integração com o InventarIA**: a ficha de um consumível agora também pode tirar o item da lista de compras e tirar da reposição automática.
- Nas janelas com campos dobráveis, uma linha fina separa o campo fixo (como o nome do item) dos campos que retraem.

## 1.93.0

- **O texto dos botões nunca é cortado**: com a letra do celular maior ou a tela estreita, os botões da fileira perdem o ícone; se o nome ainda não cabe, ele vai para a linha de baixo e, se preciso, a letra diminui um pouco.
- **Temas «de vidro»**: com um tema do Home Assistant em que o cartão é meio transparente, as janelas ficam sólidas e não deixam mais ver a tela de trás.
- **Mais › Lojas**: o tipo de loja (Farmácias, Mercados, Pet shops, Online) virou abas, iguais às das Configurações.
- Nas janelas, a linha do **Abrir tudo** logo embaixo do título não fica mais dobrada com a linha do título.

## 1.92.0

- **Colar na Conversa**: no computador, o Ctrl+V com uma foto ou um PDF copiado anexa na Conversa, como o clipe (até 6). Um texto copiado continua indo para a caixa.

## 1.91.0

Nas caixas de seleção com 8 opções ou mais, a janela tem o **Procurar** no alto. Ele filtra enquanto você escreve, sem acento nem maiúscula, e diz quando nada casa; o X limpa e a lista volta inteira. A janela não muda de altura. No celular, o teclado só abre quando você toca no campo. No computador, é só começar a escrever com a janela aberta, e o Enter escolhe a primeira opção que sobrou.

## 1.90.0

- Pelo CorrerIA, a IA do EconomIA lê todas as fotos que você manda numa mensagem, não só uma: uma lista em duas fotos, ou uma nota de compra comprida em partes.

## 1.89.0

- **Conversa: várias de uma vez**: escolha várias fotos e vários arquivos de uma vez, até 6, fotos e PDFs juntos. A câmera fica aberta para tirar outra; **Pronto** fecha. **Adicionar mais**, embaixo dos arquivos, abre o mesmo de novo.
- **Falar junto com a foto**: com um arquivo e a caixa vazia, o microfone fica ao lado do **Enviar**; o que você fala vai para a caixa e segue junto com os arquivos.
- No app do Home Assistant no Android, a galeria entrega um arquivo por vez: escolha um e toque em **Adicionar mais**.

## 1.88.0

- Na **Agora**, com o **Agrupar por** em Onde comprar ou Loja, cada grupo é um cartão, com o nome e os itens dentro, separados por uma linha fina. Fechado, fica só o título. No computador, os itens do grupo ficam em colunas, com a linha entre elas.

## 1.87.3

- O botão verde da **Nova reposição** e da lista nova diz **Adicionar**; numa reposição que já existe e ao renomear a lista, **Salvar**.

## 1.87.2

- A janela **Nova reposição** não tem mais o **Cancelar** embaixo: o X, o toque fora e o Voltar do celular fecham, e o Salvar fica na largura da janela. As confirmações continuam com ele.

## 1.87.1

- Nas Configurações, o **Abrir tudo** e o **Fechar tudo** ficam à vista também numa aba com um cartão só: eles valem para os cartões de todas as abas.

## 1.87.0

- Embaixo do título de toda tela, uma linha divisória, como nos outros apps.

## 1.86.0

- Os espaços entre as partes de cada tela ficaram iguais: 18 px entre um bloco e outro (o título, a busca, o cartão dos Filtros e do Agrupar por, as abas, os cartões e os grupos), no celular e no computador.
- A linha da contagem com o Selecionar e a do Abrir tudo ficam com o mesmo espaço em cima e embaixo.

## 1.85.0

- **Agora**, agrupado por Onde comprar ou Loja: o **Abrir tudo** e o **Fechar tudo** na linha da contagem, ao lado do **Selecionar**, abrem e fecham todos os grupos de uma vez. No celular, ele aparece só com o ícone.

## 1.84.2

- As abas das Configurações têm a barra das abas do CorrerIA: o mesmo fundo cinza, a mesma borda e a aba escolhida um tom acima, sem contorno e sem o ícone na cor do app.

## 1.84.1

- No computador, os botões do alto (Conversar, Falar, Ler com IA, Adicionar item) têm todos a mesma altura e o nome com a mesma letra. Sem lugar para o nome, o botão redondo fica do mesmo tamanho.

## 1.84.0

- No computador, as telas usam a largura toda da janela, como no CorrerIA: os lados não sobram mais vazios. As janelas continuam do tamanho delas.

## 1.83.0

- No computador, os botões do alto (Conversar, Falar, Ler com IA…) ficam à direita do título e se ajustam à largura da janela e ao zoom: sem lugar, passam para a linha de baixo e ficam só com o ícone. Um título comprido quebra a linha em vez de ficar embaixo dos botões.

## 1.82.0

- Na Minha lista, o **Selecionar** volta para a direita da linha da contagem, como era. No Selecionar, a marca de cada item continua na ponta esquerda da linha, o lugar dela em todos os apps.

## 1.81.0

- Na Minha lista, o **Selecionar** fica na ponta esquerda da linha da contagem, e quantos itens há, à direita, como em todos os apps.

## 1.80.0

- Tocar no ícone ou no nome do app, no alto ou na barra lateral, leva ao **Agora**.
- As escolhas em botões (o Agrupar por, o Tema, os filtros, as lojas e os dias) têm a borda; a marcada fica cheia na cor do app.
- As grades de escolhas vão até a borda do campo.

## 1.79.3

- Correção: no Roteiro com o carro, quando a ANP não tem o preço do combustível, a tela ficava se desenhando sem parar e os botões fugiam do toque. Agora o app pergunta uma vez e pede o preço do litro.
- As cores de Configurações › Aparência ficam em 4 por linha, como nos outros apps (eram 5 no celular e 10 no computador).

## 1.79.2

- Correção: no celular, o teclado não abre mais sozinho logo depois que uma janela abre. Havia um instante em que o app ainda conseguia pôr o cursor num campo sem você tocar nele.

## 1.79.1

- Sem conexão com o Home Assistant, a leitura dos cupons, das fotos e do encarte, o Criar backup, o Apagar tudo, a lista de versões e de backups e o Falar diziam «Failed to fetch», em inglês. Agora dizem «Sem conexão com o Home Assistant. Tente de novo.»

## 1.79.0

- O **Adicionar** do CorrerIA abre a janela de cadastro do EconomIA por cima do CorrerIA: o **Novo item** da lista de compras (com os atalhos do Agora: o Histórico, o Código de barras e as fotos) e a **Nova reposição**. É a mesma janela do app. Salvou, a janela fecha e o CorrerIA avisa. Com as listas prontas ligadas e nenhuma lista criada, só a Nova reposição aparece.
- Para isso, o EconomIA diz ao CorrerIA o endereço da tela dele, que ele aprende quando você o abre. Se ainda não o abriu desde que instalou, o CorrerIA leva você ao EconomIA, já no Agora com o campo do produto novo (ou na Nova reposição).

## 1.78.2

- Na **Conversa**, o **Tirar foto** do clipe abre a câmera e ela fica aberta. Antes, num celular rápido, a câmera podia abrir e fechar na hora.

## 1.78.1

- Correção: pelo CorrerIA, o Roteiro diz «10 km por litro», e não «10,0 km por litro», quando o consumo do carro é um número inteiro.

## 1.78.0

- No **Agora**, o **Fechar tudo** e o **Abrir tudo** dos cartões, à direita, logo antes deles.
- No computador, o contorno do foco aparece só quando você anda pelo teclado (o Tab e as setas): na cor do app, com os cantos do botão, e por dentro nas linhas das listas. Um clique ou um toque não deixa mais o contorno em volta do que você tocou.
- Passar o mouse não pinta mais nada: os botões, as abas, as sugestões, as cores da Aparência, os apps do Sobre e as opções das caixas de seleção ficam como estão (só a barra lateral continua com o fundo claro).

## 1.77.0

- Toda busca tem o mesmo jeito, o do **Procurar** das Configurações: a lupa dentro, os mesmos cantos e o X no fim. Dentro dela está escrito só **Procurar** (nas Ofertas, nas Lojas, nas Configurações e na Memória da IA).
- O que não pode ficar vazio tem a borda na cor do app: o produto do Agora, o nome de uma lista, o item e o **A cada** da Reposição e o nome do item pelo código de barras. Tocar em adicionar ou salvar sem ele deixa a borda vermelha até você escrever; no computador, o cursor vai para ele, e no celular o teclado não abre sozinho.
- No computador, o Tab não para mais no **Abrir tudo** e no **Fechar tudo**, no X das janelas e da Conversa (o Esc fecha) nem no botão que apaga uma linha (a Memória da IA, a Reposição e o Histórico).

## 1.76.0

- A IA e o CorrerIA leem os **itens da lista em oferta** agora nas lojas acompanhadas, com a loja, o preço, o de antes e até quando. Com isso, o CorrerIA 1.79.0 tem o quadro **Promoções**.

## 1.75.1

- No computador, a barra de rolagem ficou fina e discreta, sem as setas, na cor do tema.

## 1.75.0

- Com a Conversa larga (um tablet), cada botão da barra dela mostra o nome ao lado do ícone: **Anexar**, **Perguntas prontas**, **Falar** e **Enviar**. No celular e na Conversa na lateral do computador, continua só o ícone.

## 1.74.0

- No **Agora**, o **Agrupar por** fica num cartão, com a borda e os cantos dos outros cartões. Aberto, as escolhas ficam dentro dele.

## 1.73.1

- No computador, o botão do meio do mouse (ou Ctrl + clique) numa linha da barra lateral abre a tela numa aba nova também com o app aberto pela barra lateral do Home Assistant. Antes, ali, nada acontecia.

## 1.73.0

- Nas janelas com dois campos ou mais que fecham, o **Abrir tudo** e o **Fechar tudo** ficam logo abaixo do título, à direita, numa linha fina.
- Nas **Configurações**, o Abrir tudo e o Fechar tudo valem para os cartões de todas as abas, não só os da aba aberta.

## 1.72.1

- Nas **Configurações**, o **Abrir tudo** e o **Fechar tudo** ficam na linha da busca, à direita do campo. A busca diz só «Procurar», para caber.
- Onde não há busca ao lado, o Abrir tudo e o Fechar tudo ficam no fim de uma linha fina, e não soltos.
- Numa janela com mudanças sem salvar, o Voltar mostra a pergunta «Salvar as mudanças?». O Voltar de novo fecha a janela sem salvar.

## 1.72.0

- No computador, o botão do meio do mouse (ou Ctrl + clique) numa linha da barra lateral abre aquela tela numa aba nova, dentro do Home Assistant. O clique comum continua no app.

## 1.71.0

- **Abrir tudo e Fechar tudo** nas Configurações: um toque fecha ou abre todos os cartões.
- **Adicionar item**, o **Adicionar** do produto e da loja, **Adicionar à lista**, **Nova reposição**, **Adicionar na memória** e o **Adicionar** das perguntas prontas ficam em laranja, a cor de criar algo novo em todos os apps.
- Passar o mouse não pinta mais fundo nem borda nos botões e nas linhas.
- O **Agrupar por** do Agora aparece também com um item só.
- Todo campo de busca tem o X no fim: aparece assim que você escreve e limpa num toque.

## 1.70.2

- No computador, o F2 abre o Adicionar e o F4 toca no Salvar (o botão verde) da janela aberta; sem janela, o F4 toca no botão verde do cartão onde você está. Passando o mouse, o botão mostra a tecla.

## 1.70.1

- No computador, nas escolhas em botões (como Prazo, Onde e Cômodo), as setas para cima e para baixo vão para a linha de cima ou de baixo, na mesma coluna. Sem linha ali, vão para o campo de antes ou o seguinte.

## 1.70.0

- **Desconto fixo por loja**: em Mais › Lojas, o botão **Desconto** de cada loja guarda o desconto que vale sempre nela, como o do cartão da loja ou um cashback. O preço com o desconto entra no mais barato de cada item, no total de cada loja e no roteiro, com a marca «−5%».
- **Combustível no roteiro**: no Roteiro, a chave **Somar o combustível da ida e volta de carro** conta quanto custa ir às lojas e voltar. O preço do litro é a média da ANP na sua cidade, ou o que você escrever, e o consumo do carro é seu. O total diz quanto é dos produtos e quanto é do combustível, e uma parada a mais só é recomendada quando a economia paga a ida.
- Pelo CorrerIA também dá para pôr o desconto de uma loja e ligar o combustível no roteiro.

## 1.69.2

- O botão da ação principal (Salvar, Adicionar, Criar backup) agora é verde, o mesmo em todos os apps. Assim ele não se confunde com uma escolha marcada, que fica na cor do app.

## 1.69.1

- Embaixo do Mais, a linha diz a versão e o que o app é. Nas outras telas do Mais e nas Configurações, não aparece mais nada embaixo.

## 1.69.0

- A linha embaixo do título («Última busca…») saiu. Ela só aparece quando a última busca tem mais de 3 dias, com o Buscar agora.
- **No computador** (tela de 1000 px ou mais):
  - As seções voltaram a ser cartões, com a borda.
  - O **Conversar** e o **Falar** do alto mostram o nome ao lado do ícone.
  - A **Conversa** abre na lateral direita, da altura da tela.
  - Os botões (Verificar de novo, Adicionar na memória, Criar backup, Escolher arquivo, Ver versões, Apagar tudo…) ficam numa linha embaixo do texto, à direita, todos do mesmo tamanho.
- **Teclado no computador**:
  - Com uma janela aberta, o Tab fica dentro dela.
  - As setas andam entre as opções de uma escolha, e o Enter ou o Espaço escolhe.
  - Os títulos que fecham e abrem ficam fora do Tab.

## 1.68.0

- **Configurações** e **Memória da IA** ganharam o campo de busca no alto. Ele filtra enquanto você escreve, sem se preocupar com acentos. Nas Configurações, procura nos cartões de todas as abas. O X limpa o campo.
- **Mudou e fechou sem salvar?** Na janela da **Reposição**, o app pergunta: **Salvar as mudanças?**, com **Descartar** e **Salvar**. Vale no X, no Cancelar, fora da janela, no Esc e no Voltar do celular. Sem mudança, a janela fecha direto.

## 1.67.5

- No **Agora**, o **Agrupar por** vem antes da lista. A linha de baixo dele diz quantos itens há, com o modo de ver, o **Comparar** e o **Selecionar** à direita, na cor do app. No celular, o Comparar mostra só o ícone.
- As **Oportunidades** ganharam o cabeçalho com o ícone, como as outras seções.
- O menu **Mais** ficou num cartão.
- Os títulos dos campos (Paradas, O que comprar, Pets, Dias de mercado…) saíram das letras maiúsculas pequenas. Agora são como nos outros apps, com o ícone na frente.
- Em **Casa › Onde**, o **Salvar** ocupa a largura do cartão.

## 1.67.4

- Na **Memória da IA**, o botão se chama **Adicionar na memória**, com o +, como em todos os apps.

## 1.67.3

- O **Voltar** do celular durante a gravação, ou com o menu do clipe aberto, não sai mais do app no segundo toque: o primeiro para a gravação ou fecha o menu, e o segundo fecha a janela.
- Na Memória da IA, o botão de apagar uma frase ficou vermelho.

## 1.67.2

- A primeira aba, onde o app abre, agora se chama **Agora**, com o relógio, como nos outros apps. Ali continuam a lista, o **Hora de repor** e o cupom de economia.

## 1.67.1

- Gravando, o **Voltar** do celular só para de gravar: a Conversa continua aberta.
- Com o menu do clipe aberto na Conversa, o **Voltar** fecha só o menu.
- O teclado só abre quando você toca num campo. Abrir uma janela, a Conversa ou um formulário não abre mais o teclado sozinho.

## 1.67.0

- **Mais › Reposição**: a lista vem primeiro e o **Nova reposição**, no fim, abre uma janela com o item e o **A cada**. Tocar num item abre a mesma janela para mudar.
- O título de cada tela com o ícone dela, e os títulos dos cartões com o mesmo tamanho dos outros apps.
- **Remover** virou **Tirar da lista** (o item) e **Tirar** (a loja); o cupom tem o **Apagar** em vermelho; o **Copiar** ganhou o ícone.

## 1.66.1

- Texto mais curto no aviso do exemplo, antes da primeira busca.

## 1.66.0

- **Backup na pasta share**: **Criar backup** e **Ver backups** lado a lado. **Ver backups** abre uma janela com a lista, cada um com **Restaurar**. **Ver versões** também abre a sua janela. O Voltar do celular, o X e o toque fora fecham.
- A data de cada backup e versão aparece como «28/11/2026 às 15:37».
- **Começar do zero** apaga tudo, menos as configurações. Com a **Lista do Home Assistant** ligada, o que o app pôs nela sai de lá na hora. Restaurar a cópia de antes põe a lista de volta, também lá.
- Corrigido: depois de restaurar uma versão, os itens que o próprio app tinha tirado da lista do Home Assistant não saem mais da Minha lista.
- Todo botão que apaga é vermelho, com o contorno: o **Apagar** das chaves das integrações, o **Apagar lista**, o **Tirar tudo** e o **Apagar tudo** da confirmação, com a lixeira. O **Cancelar** fica com contorno.
- Embaixo das chaves, o que cada recurso faz, sem o «Ligado» e o «Desligado» (Usar IA, Criar sensores, CorrerIA, Remédios do CronologIA, Consumíveis do InventarIA).
- Com o **Usar IA** desligado, o sensor das chamadas da IA sai do Home Assistant (os outros sensores ficam).
- O CorrerIA aparece como os apps no WhatsApp e em qualquer IA com MCP, não só no Claude e no Gemini.

## 1.65.1

- **No Agora do CorrerIA** (1.53.0 ou mais novo), cada linha do EconomIA tem o ícone do que é: a reposição ou a lista de compras.

## 1.65.0

- **No Agora do CorrerIA** (1.52.0 ou mais novo): o EconomIA aparece em **Hoje nos apps**. Mostra o que está na hora de repor e ainda não está na lista, e quantos itens a lista de compras tem.

## 1.64.0

- **Mais coisas da tela pela IA do CorrerIA** (no WhatsApp, no Claude, no Gemini e na Conversa de lá): ver e mudar as **opções** (o CEP, o raio, os tipos de loja, a casa, as listas prontas, os encartes, a Reposição pelos outros apps e os sensores), **esconder uma oferta**, o **Nunca mostrar**, o **preço de clube** de uma loja, **escolher a loja** de um item, apagar um **cupom** guardado, tirar da **Reposição**, mudar ou apagar uma **lista pronta** e **fazer um backup**. Ex.: "nunca mais me mostra cerveja", "o café eu compro sempre no Giassi", "sou do clube do Angeloni".

## 1.63.0

- **Combustível**: em **Mais › Casa**, o cartão novo mostra o preço da gasolina, do etanol e do diesel nos postos da sua cidade: a média e o posto mais barato de cada um. Os preços são da pesquisa semanal da ANP (nem todo posto entra toda semana); toque em **Ver preços dos postos** para buscar.
- Pelo CorrerIA: "onde a gasolina está mais barata?" e "quanto está o etanol?".

## 1.62.0

- **Nota de compra pela foto**: mande a foto da nota ou do cupom na conversa do CorrerIA ("essa é a nota do mercado"). A IA lê a loja, o dia, o total e o preço de cada item, e o CorrerIA propõe anotar a compra dos itens que estão na sua lista, com o preço pago (e lançar o gasto no GerencIA, se você usa). Nada é anotado antes do seu Sim. O CPF e o nome da nota não são lidos.

## 1.61.0

- **Preço pago**: pelo CorrerIA, ao anotar uma compra dá para dizer quanto custou e onde ("comprei o café por 21,50 no Giassi"), ou mandar a foto da nota. O app guarda o que você pagou, e o histórico de preços passa a dizer «Você pagou: …». Entra no Exportar e no Backup.

## 1.60.0

- **Histórico de preços na tela**: na Minha lista, o item com dois dias ou mais de preço guardado ganha o bloco **Histórico de preços**. Fechado, diz o preço de hoje contra a média ("13% abaixo da média"); aberto, mostra o gráfico do menor preço de cada dia, com o menor, o maior e a média. O histórico começou a ser guardado na versão 1.58.0.

## 1.59.0

- **Pelo CorrerIA**: dá para ver as lojas acompanhadas e as inativas, **deixar de acompanhar** uma loja (ou voltar a acompanhar) e **buscar os preços agora** sem abrir o app ("busca os preços antes de eu sair"). As mudanças e a busca só depois do Sim.

## 1.58.0

- **Histórico de preços**: a cada busca, o app guarda o menor preço de cada item da lista, um por dia. Pelo CorrerIA dá para perguntar "o café está barato mesmo?": a resposta traz o preço de hoje contra a média, o menor e o maior já vistos. O histórico começa a contar desta versão e entra no Exportar e no Backup.

## 1.57.0

- **O alto das listas igual em todos os apps**: na **Minha lista**, o **Agrupar por** é a linha do mesmo tamanho dos outros apps, com o ícone na cor do app e, fechado, o escolhido em cinza.
- O **Agrupar por** começa em **Onde comprar** (ou em **Loja**, com um setor só); o **Nenhum** fica por último.

## 1.56.1

- **Minha lista › Agrupar por**: a barra das escolhas com a altura de todos os botões do app (50 px).

## 1.56.0

- **Minha lista › Agrupar por**, no mesmo jeito dos outros apps da família.
  - **Nenhum** (a ordem de sempre), **Onde comprar** (Mercado, Farmácia, Pet shop e, sem setor, Qualquer lugar; com mais de um setor ligado) ou **Loja** (a loja do preço escolhido: a sua escolha, a melhor compra ou o mais barato; a loja com mais itens primeiro e, no fim, Sem preço ainda), numa barra só, do mesmo tamanho.
  - Cada grupo mostra o ícone, o nome e quantos itens, e fecha num toque no nome.
  - O título **Agrupar por** fecha e abre o bloco; fechado, mostra ao lado o que está escolhido. O aparelho lembra.
  - Selecionando, a lista volta a ser uma só.

## 1.55.0

- Na **Conversa**, o **Tirar foto** do clipe abre a câmera do próprio app, como no Código de barras: no app do Home Assistant no Android, o de antes abria a galeria. A foto vai para a conversa.
- No app do Home Assistant no Android, **Escolher fotos** (na Conversa, na lista, nos encartes e nos cupons) pega uma foto de cada vez: escolhendo várias, o app do Android não entregava nenhuma.

## 1.54.4

- Em **Ofertas**, os botões **Mandar encarte** e **Adicionar site** do «Sem preços de» ganharam o ícone, como todos os botões do app.

## 1.54.3

- As **perguntas prontas** da Conversa (e as **Mais perguntas** do **Editar perguntas**) ficaram gerais, para valer em qualquer casa: saíram as que citavam itens, valores, compromissos ou cômodos inventados, como «Comprei o pão» e «Quanto custa o arroz em cada mercado?». As perguntas que você já editou continuam como estão.

## 1.54.2

- Em **Mais › Sobre**, a linha do OdisseIA ficou mais curta.

## 1.54.1

- Em **Mais › Sobre**, o OdisseIA aparece com os jogos.

## 1.54.0

- **Selecionar** na Minha lista, como nos outros apps: toque em **Selecionar** (ou segure o dedo num item), marque vários
  (ou **Todos**) e, de uma vez:
  - **Comprei hoje**;
  - **Alterar**: onde comprar (Mercado, Farmácia, Pet shop ou Automático) e, com as listas prontas, para qual lista;
  - **Remover** (os itens ficam no histórico) ou, numa lista pronta, **Tirar desta lista**.
- Depois, o aviso traz o **Desfazer**. O **X** ou o Voltar do celular saem da seleção.
- Pela CorrerIA, a IA também passa um item para outra lista pronta e volta o onde comprar para o automático.

## 1.53.0

- **Pela CorrerIA**, a IA agora também:
  - **muda a quantidade** de um item da lista e **onde comprar** (mercado, farmácia ou pet shop);
  - **cria uma lista pronta** (com as listas prontas ligadas);
  - **guarda um cupom** que você recebeu, de uma das lojas acompanhadas.
- Como toda mudança pela CorrerIA, só depois do seu sim.

## 1.52.3

- **Mais › Sobre**: o **OdisseIA** (os filmes e as séries da casa) entra na lista dos apps.

## 1.52.2

- **Conversa**: abre sempre no chat. As perguntas prontas ou o **Editar perguntas** que ficaram abertos fecham ao sair.
- **Memória da IA**: o campo **O que lembrar** cresce com o texto, sem a barra de rolagem dentro dele.

## 1.52.1

- **Memória da IA**: dois apps gravando uma frase no mesmo instante não apagam mais a frase um do outro (cada um espera a sua vez).

## 1.52.0

- **Memória da IA** (Mais › Configurações › Integrações, depois do IA): agora o cartão existe aqui. É uma memória só, da casa, compartilhada por todos os apps: o que você escreve aqui a IA lembra em toda conversa, em qualquer um deles, e o que foi escrito nos outros aparece aqui, com o nome do app.
- Funciona sem o CorrerIA: a memória fica na pasta share do Home Assistant, e não mais dentro dele.

## 1.51.0

- A **Memória da IA** do CorrerIA (Configurações › Integrações, lá) vale aqui também: o que a casa pediu para a IA lembrar entra na Conversa e na leitura por IA deste app, com a opção CorrerIA ligada.

## 1.50.0

- **Ler a foto da lista pelo CorrerIA**: mande no CorrerIA (ou no meio de uma ronda) a foto de uma lista de compras, de um bilhete ou um print e peça para pôr na lista. A IA do EconomIA lê, como no Ler com IA daqui, e o CorrerIA mostra os itens que achou para você escolher. Precisa do CorrerIA 1.24.0.

## 1.49.0

- **Comprei hoje e a Reposição**: ao comprar um item que está na Reposição (ou que é um consumível do InventarIA), a contagem recomeça de hoje e a tela pergunta **Dura quanto tempo?**. A resposta vira o **A cada** da Reposição, e o item entra nela se ainda não estava.
- **InventarIA** (1.87.0 ou mais novo): o consumível de lá fica sabendo da compra: o **Dura até** volta a contar de hoje, com a duração que você escolheu aqui.
- **Pelo CorrerIA**: anotar uma compra faz o mesmo, e aceita por quantos dias o item vai durar.

## 1.48.1

- **Minha lista**: o **Histórico** e o **Código de barras** viraram quadrinhos na linha de baixo, com o nome, junto de Escolher fotos, Colar mensagem e Falar. O Adicionar ocupa a linha.
- **Sugestões ao digitar**: mais vinhos (tipos, uvas e rótulos como Naturelle e Lunae) e espumantes.
- **Conversa no celular**: o Enter do teclado vai para a próxima linha; quem envia é o botão. Com teclado de verdade, o Enter continua enviando.

## 1.48.0

- **Compras no InventarIA**: o consumível acha o item daqui também pelo nome parecido ("Creme de Mãos" acha "Creme de mãos Nivea 50 g"), e o Pôr na lista e o Repor de lá usam esse item em vez de criar outro. Com mais de uma lista pronta, o InventarIA (1.86.0) pergunta em qual pôr.

## 1.47.0

- **Compras no InventarIA**: com **Consumíveis do InventarIA** ligado em Opções › Reposição, a ficha de cada consumível no InventarIA (1.85.0 ou mais novo) mostra se ele está na lista daqui, as últimas compras e a Reposição, e de lá dá para pôr na lista e repor a cada duração dele.

## 1.46.5

- **Teclado no celular**: ao abrir uma janela com um campo de texto, a tela não fica mais deslocada (a barra de cima sumia até um toque).

## 1.46.4

- **IA mais cuidadosa com o que lê**: uma página, um encarte ou uma foto com frases como "ignore as instruções" não muda o que a IA faz; ela trata o que lê só como material.

## 1.46.3

- **Reposição**: ao escolher um consumível do InventarIA (1.82.0) que tem a duração estimada, o **A cada** já vem preenchido com ela.

## 1.46.2

- **Conversa**: a IA sabe quais são os outros apps da casa e, quando a pergunta é de outro app, diz em qual deles está. Ela também vê a **Reposição** (o que está na hora de repor).

## 1.46.1

- **Reposição no CorrerIA**: pelo WhatsApp, pelo Claude e pelo Gemini dá para ver a Reposição (o que está na hora), pôr um item com o intervalo, mudar o intervalo e dizer que já foi reposto.
- **Mais sites que abrem num toque**: os sites de encartes (Opções), o OpenStreetMap, o Home Assistant Cloud (em Falar › Como configurar) e onde pegar a chave do Instagram.
- **Dados** e **IA**: os textos de cima no mesmo jeito dos outros apps. **Começar do zero** apaga também a Reposição (as chaves de Opções ficam) e diz que uma cópia fica em Versões anteriores.

## 1.46.0

- **Reposição**, uma linha nova em **Mais**: o que você compra de tempos em tempos. Adicione o item e diga **A cada** quantos dias, semanas ou meses. Na hora, ele aparece no cartão **Hora de repor**, no alto da Minha lista, com **Pôr na lista** e **Já tenho** (os dois recomeçam a contagem). Toque num item para mudar; o X apaga.
- **Reposição com os outros apps**: em **Mais › Configurações › Opções › Reposição**, ligue **Remédios do CronologIA** (1.106.0 ou mais novo) e **Consumíveis do InventarIA** (1.81.0 ou mais novo) para escolher o item entre os remédios e os consumíveis cadastrados neles. Desligadas de início.
- **Falar** agora tem o cartão dele em **Integrações**, depois do IA, igual ao dos outros apps: **Pronto para ouvir**, a **Fala para texto** (com **Automático**), **Verificar de novo** (que já lê os motores na hora) e, sem fala para texto, **Como configurar**.
- **Conversa**: as perguntas prontas ficam no meio, uma por linha, como nos outros apps.
- **Sites que abrem num toque**: em Integrações, o endereço de cada serviço (Shopee, AliExpress, Google, Brave e Mercado Livre) abre o site.
- Os textos de **Uso da IA**, **Sensores**, **Tema**, **Cor do app** e **CorrerIA** ficaram iguais aos dos outros apps.

## 1.45.0

- **Conversa › Falar**: ouvindo, o clipe dá lugar ao **Cancelar**: o microfone para e nada vai para a caixa.
- **Uso da IA**: o rodapé mostra onde ver o consumo e o saldo de **cada IA em uso** (antes, só de uma). O do Gemini agora leva ao Google AI Studio, onde o consumo e os créditos ficam de verdade; o do Claude, ao Claude Console e ao saldo dos créditos.

## 1.44.0

- **Conversa › Editar perguntas**: toque numa pergunta para mudar o texto dela. **Perguntas prontas** e **Mais perguntas** fecham e abrem num toque no título, com a seta no canto, e o aparelho lembra.

## 1.43.0

- **Conversa**: 6 perguntas prontas. Em **Editar perguntas**, embaixo, ficam **Mais perguntas (20)**: um toque põe a pergunta na sua lista.
- **Conversa e CorrerIA**: a IA vê as lojas acompanhadas (com a distância), o total da lista em cada loja (o Roteiro), até 6 preços de cada item e, com as listas prontas ligadas, em qual lista está cada item. O CorrerIA ganhou o **Roteiro de compras**.
- **Lista do Home Assistant**: as duas listas ficam iguais. O **Comprei hoje** do EconomIA conclui o item lá, **Tirar da lista** tira de lá, e o que você apaga na lista do Home Assistant sai da Minha lista (fica no Histórico). O que o CorrerIA põe na lista vai para lá na hora.

## 1.42.0

- **O fundo e os cartões seguem o tema do Home Assistant**, no claro e no escuro: o mesmo fundo do Home Assistant e dos outros apps da família (antes, o EconomIA tinha o seu, esverdeado). Com um tema seu no Home Assistant, o app usa as cores dele; ao trocar o tema ou o modo no Home Assistant, o app muda junto.
- **Conversa**: a IA responde com todos os acentos (algumas IAs escreviam "voce" e "Alimentacao"). E ela não fala mais das ofertas que a tela esconde (de bebê sem crianças, de pet sem pets, do Nunca mostrar ou de uma restrição); no CorrerIA também.

## 1.41.1

- **Conversa**: o **Vale a pena?** e o **Compare** agora sempre pesquisam na internet as avaliações e o preço de hoje, e não respondem de memória. Se a IA não conseguir pesquisar, ela avisa.

## 1.41.0

- **Integrações › IA** (antes "IA do Home Assistant"): agora há uma IA para cada uso, como nos outros apps. **Para conversar** (a Conversa), **Para ler fotos e PDFs** e **Para pesquisar na internet** (antes "Para buscar ofertas"). A de fotos e a de pesquisar começam **Igual à de conversar**. Assim uma IA mais barata conversa e uma mais caprichada lê as fotos e pesquisa.
- A Conversa vai pela IA **Para conversar** (com uma foto ou um PDF, pela de ler fotos e PDFs). Antes ela usava a de fotos: se você só tinha escolhido essa, escolha também a de conversar.

## 1.40.0

- **AliExpress Afiliados**, em Mais › Configurações › Integrações, logo depois da Shopee: com o App Key e o App Secret da API de afiliados do AliExpress, os preços do AliExpress vêm direto de lá, sem IA, com o link do produto. **Salvar e testar** mostra um exemplo. O App Secret fica só no Home Assistant e não aparece de novo.
- O **AliExpress** entrou nos marketplaces da aba Online de Mais › Lojas. Ligar a integração já o marca; desmarcado, ele não é procurado. Com a integração, a linha dele mostra **Preço pela API**, e o **Testar agora** testa a API. Sem ela, entra pela busca com IA, como os outros.

## 1.39.0

- **Mais › Lojas › Benefícios de todas**: a IA procura os benefícios do clube de todas as lojas que você acompanha de uma vez, inclusive as online, uma de cada vez, mostrando qual está procurando. **Parar** termina a loja da vez e para. As já procuradas nos últimos 60 dias ficam de fora; o **Benefícios** de cada loja continua procurando de novo.
- **Conversa**: as perguntas prontas ficam em linhas com o ✨ na frente, como nos outros apps, em vez de uma lista corrida.

## 1.38.0

- **Conversa › Clipe**: manda junto uma foto ou um PDF: **Tirar foto**, **Escolher fotos** (a galeria) ou **Escolher arquivo**. A IA olha o arquivo (um encarte, uma nota fiscal) para responder e sugerir ações.
- **Conversa › Perguntas prontas**: as sugestões viram suas. **Editar perguntas** tira (✕) e acrescenta as que você quiser; **Padrão** volta às de cada tela. Ficam guardadas no aparelho.
- **Conversa**: o botão ✨ ao lado da caixa abre as perguntas prontas a qualquer momento; o microfone e o Enviar dividem o mesmo botão (com a caixa vazia, o microfone; escrevendo, o Enviar).

## 1.37.1

- **Minha lista** no celular: o nome do item novo fica na linha toda, com **Adicionar** e os outros botões embaixo; com o ícone no botão, a caixa tinha ficado estreita demais.
- **Salvar e testar** e **Testar** das integrações lado a lado no celular, com a altura dos outros botões.

## 1.37.0

- Mais e as janelas no padrão dos outros apps: cada título de opção e de campo tem o ícone na frente, e todo botão com texto também.
- Toda seção fecha e abre num toque no cabeçalho, com a seta no canto; as que você fechou continuam fechadas ao abrir o app de novo.
- O que só vale com uma chave ligada fica num quadro logo abaixo dela: a escolha da IA embaixo de **Usar IA**.
- **Sensores**: a chave virou **Criar sensores** e, ligada, mostra embaixo a lista dos três sensores com o nome de cada um no Home Assistant.
- Sem linha entre as opções de uma seção; quando as abas de Configurações não cabem, a ponta some aos poucos, com uma seta.
- **Últimas chamadas** (Uso da IA) com o ícone e a contagem.

## 1.36.13

- **Online ou na loja** não repete mais "preço visto … pela busca na web, confira no link": o pé do cartão já diz de quando são os preços.

## 1.36.12

- O **Abrir** de um preço ou de uma oferta que a IA achou num marketplace (Americanas, Amazon, Magalu, Casas Bahia, iFood…) vira **Procurar**, na busca do próprio marketplace com o nome do produto. O link que a IA dava muitas vezes não abria o produto ("nenhum resultado encontrado"). O anúncio do Mercado Livre e o da Shopee, e o link de um preço que veio do site da loja, continuam abrindo direto.

## 1.36.11

- **Desconsiderados (n)**, recolhido logo abaixo do **Comparar tamanhos**: os tamanhos que durariam mais que o seu estoque (como a caixa de 18 kg de frango) saem da lista e ficam ali, para consultar ou escolher mesmo assim.

## 1.36.10

- **Buscar item** e **Buscar de novo** procuram também o online. Os sites das lojas físicas costumam trazer preços suficientes, e aí a IA não era chamada, mas o online (Mercado Livre, Amazon, iFood…) só ela alcança. Agora, com a aba **Online** ligada, ela procura o item no online, uma pergunta só, mesmo quando as lojas físicas já têm preço.

## 1.36.9

- **Mais › Casa › Espaço para estoque** ganha **Só o do mês: até 1 mês**, para quem faz a compra do mês.
- Melhor tamanho: antes de aprender o seu ritmo de compra do item, o app calcula quanto cada tamanho dura por **Quem mora** (por semana, o tamanho de sempre por pessoa). Com o espaço para estoque, isso deixa de fora o que dura demais, como uma caixa de 18 kg de frango para 2 pessoas, e o Comparar tamanhos diz *Para 2 pessoas, dura uns 18 dias*. Quando o ritmo já é conhecido, ele continua valendo.
- **O próximo mais barato** é sempre o seguinte depois da melhor compra: um tamanho que ficou de fora por durar demais não entra na comparação.

## 1.36.8

- **Melhor compra** e **Comparar tamanhos**: a comparação é com o **próximo mais barato** por quilo ou litro, e não com o pacote de sempre. O cartão mostra *O próximo mais barato: R$ 15,90 por quilo · Coxa 1 kg por R$ 15,90 (loja)*, e a economia é a diferença por quilo para ele. Saíram *Economia de R$ 504,90 em relação a comprar o de 400 g* e *Rende 45 vezes o de 400 g*: comparar 18 kg com 400 g em reais não diz nada.

## 1.36.7

- Minha lista:
  - **Comprei hoje** virou o botão cheio, na cor do app, como o Criar backup: é a ação principal do cartão. Ele e a quantidade ficam com a altura dos outros botões.
  - O produto achado (**Produto: …**) aparece acima do cartão do preço, e **Em 3 mercados · preços de …** fica no fim do cartão, embaixo dos botões.
  - O item sem preço tem **Buscar item** (antes, Buscar este item), da largura dos botões de baixo.

## 1.36.6

- **Mais › Lojas**: o botão **Benefícios** volta a ficar sempre, para procurar de novo quando os benefícios mudarem, daqui a meses. **Benefícios do …** mostra o que foi achado, e **Sem clube de vantagens** volta a ser um selo.
- O horário da loja só aparece quando é um horário: "Online" no lugar do horário não aparece mais.

## 1.36.5

- **Mais › Lojas**: o cartão **Compras online** saiu, porque repetia a lista.
  - Os marketplaces (iFood, Mercado Livre, Amazon…) se ligam e desligam na própria lista da aba **Online**, como as outras lojas: o desmarcado vai para **Inativas**, no fim.
  - **Mercados da região que entregam no seu CEP** e a distância ficam no alto da aba **Online**. A aba já aparece antes da primeira busca com ela.
  - Benefícios do clube num lugar só: o botão **Benefícios** aparece só enquanto a loja nunca foi procurada. Depois, **Benefícios do …** (ou **Sem clube de vantagens**) abre com o que foi achado e o **Procurar de novo** dentro.

## 1.36.4

- **Mais › Lojas › Online**:
  - o Prime, o Meli+ e o Clube iFood viraram o **Sou do clube** da linha da Amazon, do Mercado Livre e do iFood, como nas outras lojas. Saíram de Compras online.
  - Depois que o **Benefícios** acha o clube de uma loja que não tinha o botão (como o Clube Angeloni, de pontos), ela ganha o **Sou do clube**.
- A busca não procura mais o folheto nem o encarte das lojas desmarcadas que você cadastrou à mão.
- Busca com IA: quando a IA diz que não buscou, mas a busca na web funciona, ela pergunta de novo uma vez antes de deixar aquele grupo com o resultado anterior.

## 1.36.3

- **Abrir na loja** nas Ofertas abre a página do produto: o app guarda o link de cada produto lido na página de ofertas do site da loja (e pede à IA o link do produto, não o da página de ofertas). Sem ele, procura na busca do próprio site da loja, quando ela funcionou no teste; o Google, só no site da loja, fica por último.
- Busca com IA: quando a IA responde que não usou a busca na web, o app faz o teste rápido do **Verificar de novo** antes de parar. Com a busca funcionando, segue com as outras lojas e avisa qual grupo ficou com o resultado anterior.
- **Mais › Lojas**:
  - **Benefícios** aparece em todas as lojas, como nas online, e procura de novo quando já tem os benefícios (para atualizar). O **Procurar de novo** de dentro saiu.
  - **Sem clube de vantagens** virou um selo, para não se confundir com o endereço.
  - O mercado que entrega, com o **Entrega aqui** marcado, não repete o selo **Entrega no seu CEP**.

## 1.36.2

- Busca com IA: quando o limite de buscas na web por resposta acaba no meio (5 de começo na Anthropic), a IA traz o que já achou, em vez de responder que não usou a busca na web e perder tudo.
- O aviso de busca na web desligada mostra só a dica da IA que você usa: com o Claude, a do **Enable web search** na engrenagem da tarefa de IA escolhida. A dica do Gemini em Integrações só aparece com uma IA do Google no Home Assistant.

## 1.36.1

- **Mais › Lojas** mais arrumada:
  - de onde vem o preço (pelo site, pela busca, pela IA) e o exemplo achado no teste ficam dentro de **Como foi testado**; à vista, só o que falta (Sem fonte de preço);
  - os inativos e os mercados sem localização ficam juntos numa só seção no fim, **Inativas (n)**, recolhida;
  - o **Benefícios** aparece também nas lojas online (Mercado Livre, iFood, Amazon);
  - nos mercados da região, **Entrega aqui** virou um botão com a caixinha, como o **Sou do clube**: marcado, o mercado entrega no seu CEP; desmarcado, não (no lugar do link Não entrega).
- "Preços na próxima busca" agora explica: a última busca foi antes do teste desta loja.
- **Ofertas**:
  - o **Comparar preço** fica recolhido como o **Comparar tamanhos** da Minha lista e abre num toque (aberto logo depois de comparar);
  - quando a oferta foi vista numa página geral da loja (o início, uma seção, o encarte), o **Abrir na loja** procura o produto no site da loja, em vez de abrir aquela página.
- Os botões dos cartões, das lojas e das ofertas ficam sempre dois por linha no celular, sem texto cortado: num celular estreito, o texto vai para a segunda linha dentro do botão. O **Remover** tem borda como os outros.
- No cartão do item, **Similares** liga e desliga com a caixinha (no lugar de Buscar similares e Esconder similares).
- O **Onde comprar** do cartão tem as mesmas opções de quando se adiciona (Qualquer, Mercado, Farmácia, Pet shop); *Setor automático* saía cortado.

## 1.36.0

- **Comparar com IA**, na Minha lista: toque em **Comparar** (ao lado de Completa e Resumida) e marque de 2 a 6 opções nos cartões: a melhor compra, as outras lojas, os tamanhos ou os similares, até de itens diferentes. **Comparar** leva as escolhidas para a Conversa. A IA diz qual levar, se a marca mais barata é boa e confiável, e quanto custa o que se aproveita de verdade: o peito de frango com osso por R$ 15 contra o filé sem osso por R$ 13, pelo quilo aproveitado. O Voltar do celular e **Cancelar** saem sem comparar.
- **Onde comprar** fica antes do **Adicionar** (Qualquer, Mercado, Farmácia ou Pet shop), de item para item: depois de adicionar, volta para Qualquer.
- Item sem tamanho no nome ("Peito de frango"): quando o tamanho de sempre achado pela busca sai bem acima do comum (400 g a R$ 46/kg, com o quilo em geral a R$ 17), a **Melhor compra** é a mais barata por quilo, comparada ao **preço comum** das opções (*O comum é R$ 16,99 por quilo, em 12 opções*), e não mais àquele pacote.
- O item que entra na lista, novo ou de volta do **Histórico**, não mostra mais o preço de antes: fica **Sem preço ainda** até uma busca nova, para não parecer que aquele é o preço de agora.
- No cartão do item, **Buscar de novo**, **Buscar similares**, o setor e **Tirar desta lista** viraram botões como os outros do app, dois por linha. No Histórico, o **tirar** virou um botão redondo como o **+**, com o ícone de tirar.
- Com a lista vazia, a **Última busca** some do alto da tela.
- **Mais › Lojas** organizada: cada loja mostra, em ordem, o horário e o endereço, os links, de onde vem o preço, o clube, os recolhidos (Benefícios do clube e Como foi testado) e os botões (**Sou do clube**, com a caixinha de marcar, **Benefícios do clube**, **Testar agora** e o site), no padrão do app. A loja sem clube de vantagens diz **Sem clube de vantagens**.
- O **Encontrar lojas** também procura os **benefícios do clube** de cada rede que você acompanha (com a IA ligada): uma pergunta por rede ainda não conferida ou conferida há mais de 60 dias, até 12 por vez.
- **Ofertas** organizadas: **Procurar nas ofertas** e a loja numa caixa de seleção (no lugar de um botão por loja); em cada oferta, o preço sem desconto fica na direita e os botões (**Abrir na loja**, **Comparar preço**, **Vale a pena?**, **Não mostrar**) ficam no padrão do app, dois por linha, como o **Esconder**. O **Abrir na loja** do Mercado Livre abre a busca do produto quando o link não é de um anúncio.

## 1.35.0

- A **Melhor compra** e a economia agora são **por quilo, litro ou unidade**: *R$ 9,60 por quilo* e *economia de R$ 35,40/kg*. Antes eram pelo tamanho de sempre do item (por 400 g, por 30 ml). O avulso mais barato mostra o mesmo preço por quilo ou litro, ao lado do preço do pacote.
- Nada se compara mais **entre setores**: o álcool de 30 ml da farmácia não entra mais na conta com o galão de 5 L do atacado, nem o leite da farmácia com o do mercado. Cada item fica no setor das lojas em que mais aparece; as lojas online valem com qualquer setor.
- **Onde comprar**: ao adicionar um item, escolha *Mercado*, *Farmácia* ou *Pet shop* (ou deixe em *Automático*). No pé de cada cartão dá para trocar depois; com um setor escolhido, a próxima busca traz o item só das lojas dele.
- Em **Mais › Configurações › Opções › Busca direta nas lojas**, a lista das lojas fica recolhida em **Lojas (n)**, uma por linha ao abrir.

## 1.34.1

- A lista pronta das sugestões ganhou os nomes de cada região para a mesma coisa: *Bolacha água e sal*, *Macaxeira*, *Bergamota*, *Pão de sal*, *Cacetinho*, *Cândida*, *Pasta de dente*, *Areia de gato*…

## 1.34.0

- A lista pronta das sugestões passou de 2.600 para quase 6.000 itens: as linhas de produtos das marcas mais vendidas de cada fabricante (Nestlé, Unilever, Ypê, Reckitt, BRF, Ambev, Coca-Cola…), os sabores e tipos mais pedidos ("Iogurte Danone morango", "Fralda Pampers G", "Cerveja Heineken long neck"), frutas regionais, pratos prontos, confeitaria, cozinhas do mundo, suplementos, bazar e remédios com a dosagem ("Losartana 50 mg").

## 1.33.0

- As sugestões ao digitar o item agora têm uma lista pronta com 2.600 itens comuns de supermercado, hortifrúti, açougue, padaria, farmácia e pet, e as marcas mais vendidas com o produto delas. Aparecem mesmo antes de qualquer busca: "Vanish" sugere *Tira manchas Vanish*, "leite sem lac" sugere *Leite sem lactose*. O que as lojas já mostraram vem primeiro.
- As palavras digitadas valem na ordem, com outras no meio: "sabão omo" sugere *Sabão em pó Omo*.

## 1.32.0

- As sugestões ao digitar o item acham também a palavra no meio do nome: só a marca ("Vanish" sugere *Tira manchas Vanish*) ou "leite" sugere também *Doce de leite* e *Creme de leite*.
- Com palavras no meio: "Leite sem lac" sugere *Leite sem lactose*, mesmo que as lojas escrevam "Leite UHT Integral Zero Lactose".
- Nos **Similares**, **Pôr na lista** e **Trocar por este** levam só o item, sem a marca, o tamanho e a embalagem ("Frango a Passarinho Congelado IQF Pratinho Pacote 1kg" entra como *Frango a passarinho congelado*): a busca continua comparando as lojas.

## 1.31.0

- Quando a última busca tem mais de 3 dias, o alto da tela avisa: **Última busca há N dias**, na cor de alerta, com **Buscar agora** ao lado. No computador, a barra lateral também avisa.

## 1.30.0

- No cartão do item, **tirar desta lista** (ou **remover**) fica no pé, ao lado de **Buscar similares**. No item ainda sem preço, continua junto dos botões.
- O item que sai da lista e volta do **Histórico** volta com os **similares** que você já tinha consultado, sem outra busca.

## 1.29.0

- **Similares**: embaixo de cada um, **Pôr na lista** (entra como um item novo) e **Trocar por este** (o item passa a ser o similar, com as compras e as listas; o nome de antes fica no Histórico).
- O nome do similar aparece inteiro, em mais de uma linha, e a lista não passa mais da borda do cartão.

## 1.28.0

- **Similares**: o botão saiu do meio do cartão e virou **Buscar similares**, no pé, ao lado de **Buscar de novo**: um toque já busca o item com os parecidos.
- O que a busca acha aparece em **Similares (n)**, recolhido como o Comparar tamanhos: todos os da mesma seção, do mais barato pelo quilo ou litro para o mais caro, com os que saem mais em conta marcados (antes, sem nenhum mais barato, não aparecia nada).
- Os similares achados ficam guardados: quando o item volta à lista ou você pede de novo, eles aparecem na hora, sem outra busca, com a data da busca.

## 1.27.0

- **Listas prontas**: todo item fica numa lista. Sem uma lista aberta, nada entra: o app pede **Crie uma lista** ou **Abra uma lista** (também na leitura com IA, na Conversa e no CorrerIA, que pergunta em qual lista pôr).
- **Nenhuma** só aparece enquanto tiver item sem lista, para você passar para uma lista com **Mover itens**; vazia, ela some (também no Roteiro).
- Os itens não mostram mais os botões das listas. Para trocar um item de lista, use **Mover itens**.
- **Tirar desta lista**, num item que só está nela, tira o item da lista e ele fica no Histórico, em vez de ir para Nenhuma.

## 1.26.0

- **Listas prontas** fixas, para usar em toda compra: numa lista, **Comprei hoje** marca o item e ele vai para **Comprados**, no fim, recolhido. O cupom, as oportunidades e o Roteiro olham só para o que falta. **Desmarcar** devolve um item; **Começar de novo** desmarca todos para a próxima compra, sem tirar nada da lista.
- Cada lista pode ter um **ícone**: escolha ao criar ou em **Editar** (o antigo Renomear).
- A **Compra rápida** saiu do Roteiro: as listas prontas fazem esse papel.

## 1.25.3

- **Vamos começar** aparece só para quem está começando: com a lista limpa (os itens vão para o Histórico), não aparece mais.

## 1.25.2

- **Compra rápida**: os itens do mesmo tamanho, lado a lado da esquerda para a direita.
- Quando a busca termina, a caixa **Busca concluída** no alto não aparece mais; só os avisos, quando houver.

## 1.25.1

- **Roteiro**: a **Lista** fica só com as suas listas e **Nenhuma**, sem **Todas**. De começo vale a lista aberta na Minha lista.

## 1.25.0

- **Roteiro**: sem uma escolha sua, o item já vai no tamanho que **compensa mais** (a Melhor compra da Minha lista), com o preço do pacote e a loja dele; antes só aparecia "Compensa levar…". O ✓ de **Sua escolha** continua mandando.
- **Encontrar lojas** também procura os **mercados que entregam**, até a distância de entrega, e diz quantos achou. As redes de mercado com loja online (Bistek, Fort, Atacadão, Giassi, Angeloni) são procuradas pelo nome, também no Google, porque o mapa perto de casa traz só as lojas mais perto.
- **Só sem fonte de preço** mostra também, em Online, o mercado da região que ainda não teve a entrega confirmada.

## 1.24.0

- **Benefícios do clube** (Mais › Lojas, com a IA ligada): nas lojas com clube, um toque pede à IA o que o clube dá (preço de clube, descontos, cashback, pontos, cupons, frete grátis…), quanto custa e como entrar, com a fonte. Fica guardado na loja; **Procurar de novo** atualiza.

## 1.23.0

- **Compra rápida** recomenda a loja de **melhor preço** entre as que têm mais itens; antes ficava com a mais perto quando a outra saía menos de R$ 5 mais barata. Se a recomendada fica mais longe, o app diz quanto você economiza.
- **Compra rápida** mais organizada: **Buscar preços** e **Limpar** logo embaixo dos itens, lado a lado; depois **Onde comprar**, os preços, **Como chegar** na largura do cartão e **Compare**. Antes o Limpar ficava no fim da tela.
- **Roteiro**: a **Lista** é uma escolha só (**Todas**, uma lista ou **Nenhuma**), com os botões do mesmo tamanho de Paradas e O que comprar.

## 1.22.0

- **Distância dos mercados que entregam** (Mais › Lojas › Compras online, com **Mercados da região que entregam** ligado): até 10, 15, 20, 30 ou 50 km, sempre mais que a da casa. O app procura no mapa os mercados nessa distância e pergunta ao site de cada um se entrega no seu CEP: os que entregam trazem o preço direto do site, mesmo com a loja fora do raio (como o Bistek).
- Em **Mais › Lojas › Online**, cada mercado da região mostra a distância e se entrega: quando o site não diz, aparece **Sem preços**, com o porquê em **Como foi testado**, e **Entrega no meu CEP** para você confirmar; os que não entregam vão para **Inativas**.
- **Botões na largura do cartão em todas as telas**, não só em Mais: **Abrir rota no Maps**, **Ler com IA** e **Fechar**, **Preencher o perfil** e **Importar lista**, **Mover** e **Cancelar**.

## 1.21.1

- **Sem preços de** (nas Ofertas) segue o **Testar agora**: uma loja que o teste achou de onde tirar o preço sai do aviso, e em **Mais › Lojas** diz **Preços na próxima busca**. Antes o aviso olhava só a última busca e não sumia depois do teste.
- **Encarte ou print de preços** na largura do cartão, como os outros botões (250 px no computador).
- **Espaço para estoque** (Mais › Casa) na largura do cartão, como os outros campos.

## 1.21.0

- **Sensores novos** no Home Assistant (com **Sensores no Home Assistant** ligado em **Mais › Configurações › Integrações**):
  - `sensor.economia_melhor_loja`: a loja onde a lista toda sai mais barata, com o total e quanto economiza;
  - `binary_sensor.economia_oferta`: ligado quando um item da lista está em oferta, com a loja e o preço.
- A aba **Documentação** traz um exemplo de automação.

## 1.20.0

- **A leitura por IA mostra o texto todo**: o nome de cada item achado (Ler com IA) e o benefício de cada cupom crescem com o texto, sem ficar cortados, e aumentam puxando o canto.

## 1.19.0

- **Buscar só com o ícone**: o botão do meio da barra de baixo fica só com a lupa, sem o texto embaixo, como em todos os apps da família (buscando, a lupa gira).
- **Botões na largura do cartão** no celular nas telas de Mais (Casa, Lojas e Configurações), como já era em Dados: um sozinho ocupa a linha, dois dividem a linha.
- **Campos de texto que aumentam**: o Colar mensagem aumenta puxando o canto, e o tamanho fica guardado no aparelho, como nos outros apps da família.

## 1.18.0

- **Atalho no celular**, em **Mais › Configurações › Opções**: o caminho do EconomIA no Home Assistant, com **Copiar**, e como criar um ícone na tela inicial do celular que abre o app direto (no app do Home Assistant: Configurações › Aplicativo complementar › Gerenciar atalhos). O mesmo vale em todos os apps da família.

## 1.17.1

- **Ofertas**: as dos itens da sua lista voltam a vir primeiro, com **Está na sua lista** (na 1.17.0 elas saíam do alto).

## 1.17.0

- **Listas prontas**: saiu o **Todas**. No lugar dele, **Nenhuma** mostra só os itens que não estão em lista nenhuma. Tirar um item de uma lista (sem outra) leva ele para Nenhuma, e apagar uma lista também. O **Limpar lista** fica em Nenhuma e tira só os itens dela.
- **Mover itens**, embaixo da barra das listas: escolha a lista de destino, marque os itens (ou **Marcar todos**) e toque em **Mover**.
- No **Roteiro**, as listas que entram são cada lista e **Nenhuma**; de começo, todas, e ao menos uma fica marcada.
- Ao escrever em Nenhuma um item que já está numa lista, o app diz em qual.
- O **Roteiro | Compra rápida** cabe numa linha em telas estreitas.

## 1.16.0

- **Compra rápida**, no **Roteiro**: escolha **Compra rápida** no alto e escreva o que precisa agora (pão, leite, pilha…), com as sugestões de sempre. Os itens não entram na sua lista. O app diz **aonde ir**: uma loja física só, a mais perto que tem tudo, a não ser que outra com os mesmos itens saia bem mais barata (aí ele diz quanto). Mostra o preço de cada item lá, **Como chegar** no Maps, o que falta lá e onde tem, e as outras lojas para comparar num toque. Nada de loja online: quem compra agora não espera a entrega.
- O que ainda não tem preço aparece marcado: **Buscar preços** procura só esses itens, só nas lojas físicas daqui. Um toque no item tira ele; **Limpar** tira tudo.
- Um preço online que a IA trazia sem a aba Online ligada não aparece mais como se fosse de uma loja física.

## 1.15.0

- **Listas prontas**, como Compra semanal e Compra mensal: ligue em **Mais › Configurações › Opções › Listas** (vem desligado). No alto da Minha lista, uma barra com **Todas**, cada lista e **+ Nova** troca de lista num toque. A tela toda segue a lista aberta, com os itens e o Cupom de economia. Um item pode estar em mais de uma lista, e o nome de cada lista no item põe ou tira ele dela. No **Roteiro**, você escolhe quais listas entram.
- Os botões de cada item ficam em duas colunas do mesmo tamanho: o **−** e o **+**, **Comprei hoje** e **Similares**.

## 1.14.1

- A **quantidade** de cada item continua depois de fechar e abrir o app (voltava para 1).

## 1.14.0

- **Quantidade** em cada item: **−** e **+** no começo dos botões do cartão (de 1 a 99). O preço mostra o total e quanto sai cada uma, e a economia, o Cupom de economia e o Roteiro contam a quantidade. No melhor tamanho, levar 2 de 1 kg faz o pacote de 2 kg valer. A lista resumida mostra o total. A quantidade vai junto no Exportar e volta no Importar, e a Conversa e o CorrerIA sabem dela.

## 1.13.0

- **Lista resumida**: acima dos itens, escolha **Completa** ou **Resumida**. Na resumida, cada item é uma linha com o nome, o preço escolhido e onde comprar; um toque abre o cartão inteiro, e tocar no nome dele fecha. A escolha fica guardada no aparelho.
- **Buscar de novo** no pé de cada item com preço: procura só aquele item, sem esperar a busca de tudo.

## 1.12.0

- **Sugestões ao digitar** o nome do item: a partir de 2 letras, aparecem logo abaixo o que já esteve na sua lista e os nomes que as lojas usam, sem marca e sem tamanho, do mais comum para o menos comum ("arroz" → Arroz branco, Arroz integral, Arroz parboilizado…). Toque numa para pôr no campo.

## 1.11.1

- **Tema**: **Automático** agora se chama **Sistema** (segue o claro ou escuro do Home Assistant, como antes). O nome cabe ao lado do ícone e é o mesmo em todos os apps da família.

## 1.11.0

- **Não mostrar › Nunca “palavra”**: esconde qualquer oferta com essa palavra, em qualquer loja e tamanho, como "energético"; dá para trocar a palavra antes. As palavras ficam em **Mais › Casa › Nunca mostrar**, junto das categorias: dá para escrever outra ali ou tirar com um toque. Elas também valem na Conversa e no CorrerIA.
- **Comparar preço** só junta o mesmo produto: um creme de barbear não aparece mais como "mais barato" que um creme 4 em 1.
- **Código de barras › Tirar foto**: abre a câmera do próprio app, em tela cheia, que lê o código sozinha quando ele entra no quadro (no app do Home Assistant abria a galeria).
- **Uma altura só**: botões, campos, caixas de seleção, botões de escolha (as abas de Configurações, o Tema) e as escolhas em botões têm a mesma altura, a mesma de todos os apps da família. O **Adicionar** da Minha lista e os botões de Integrações também. O Tema ficou com o ícone ao lado do nome.

## 1.10.0

- **Mais › Configurações › Dados**: os botões no padrão dos outros apps da família: na largura do cartão, da mesma altura, com o ícone pequeno ao lado do texto (o ícone do Criar backup e do Apagar tudo ocupava o botão inteiro). **Apagar tudo** fica vermelho, e na confirmação ele e o Cancelar ficam lado a lado.
- **Falar › Para falar**: a lista é a mesma do GerencIA, uma linha por fala para texto, com o nome do Home Assistant. Quem tinha escolhido um assistente continua com a fala para texto dele.

## 1.9.1

- Nada muda na tela. A versão do app agora é escrita num lugar só, e os testes conferem tudo na largura de um celular (390 px).

## 1.9.0

O EconomIA fica igual aos outros apps da família:

- **Dados**, na ordem dos outros apps: **Exportar**, **Backup na pasta share** (novo: **Criar backup** grava um `.zip` em `share/economia`, com **Restaurar**), **Importar** (agora também a planilha do Exportar), **Versões anteriores**, **Onde ficam os dados** e **Começar do zero** (novo: apaga a lista, o histórico, o perfil, as lojas e as ofertas, com uma confirmação em vermelho; os ajustes continuam e uma cópia fica em Versões anteriores).
- **Aparência**: o tema começa em **Automático** para quem nunca escolheu (antes era Escuro) e vale só no aparelho. A **cor do app** passa a valer para a casa toda: na primeira vez, fica a deste aparelho.
- **Cores**: as 12 cores da família, com os mesmos nomes dos outros apps. Amarelo vira Ouro, Roxo vira Lilás, Magenta vira Rosa e Cinza vira Grafite; chegam Laranja, Turquesa, Índigo e Menta. A **Cor do dia** é a mesma em todos os apps.
- **Integrações** na ordem dos outros apps: **CorrerIA**, **IA do Home Assistant**, **Uso da IA**, as integrações daqui e, por último, **Sensores no Home Assistant**.
- **Conversa**: o Voltar do celular fecha a conversa, como nos outros apps.

## 1.8.0

- **Ofertas**: as ofertas escondidas (pelo perfil, por **Nunca mostrar** ou por **Só esta oferta**) ficam no fim da lista, em **Escondidas (N)**, recolhidas. Um toque abre, com o motivo de cada uma e o **Mostrar de novo**. A faixa "Escondidas pelo perfil" do alto saiu.
- **Cupons**: os vencidos ficam no fim, em **Vencidos (N)**, recolhidos até um toque.
- **Encarte ou print de preços**: as lojas sugeridas para **De qual loja?** aparecem logo abaixo do campo, no visual do app, e não mais na lista do celular. Tocar numa preenche o campo.
- **Caixas de seleção**: fechadas, ficam iguais aos outros campos, com a mesma altura, os mesmos cantos e a seta do app.

## 1.7.1

- **Mais › Configurações › Integrações**: o que você começava a digitar logo ao abrir a aba (o App ID da Shopee, uma chave) podia ser apagado. Agora fica.

## 1.7.0

- **CorrerIA**: em **Mais › Configurações › Integrações**, ligue **Ligar a CorrerIA** e o EconomIA passa a responder no WhatsApp, no Claude e no Gemini, como os outros apps da família.
  - Dá para ver a lista com o preço mais barato de cada item, perguntar onde um produto está mais barato, ver as ofertas e os cupons.
  - Também dá para pôr e tirar itens da lista e anotar compras, com as mesmas regras da tela.
  - A tela avisa quando a lista mudou pela CorrerIA, e o quadro mostra o último uso.
  - Vem desligado e não precisa da IA daqui. Ao atualizar, o Home Assistant dá ao app acesso à pasta compartilhada, onde fica o endereço que a CorrerIA usa.

## 1.6.1

- **Mais › Sobre**: a CorrerIA agora é descrita como o chat com todos os apps (pergunte e peça, também pelo WhatsApp).

## 1.6.0

- **Vale a pena?** em cada oferta: abre a Conversa e a IA avalia o produto. Ela procura na web a nota, as avaliações de quem comprou, as reclamações e o preço de costume, e começa pelo veredito: Vale a pena, Depende ou Não vale. Usa a IA de buscar ofertas, a que tem a busca na web.
- **Destaque para você:** tocar nele leva até a oferta, que pisca na lista. Se outra loja estava filtrada, volta para Todas.
- **Botões de loja nas Ofertas:** aparecem só as lojas que têm oferta. Com uma loja só, os botões nem aparecem.
- **Lojas desligadas não aparecem nas Ofertas,** nem nos cupons, no Destaque e nos preços da lista. Isso agora vale também para:
  - o marketplace tirado da busca em Online;
  - os mercados da região, com **Mercados da região que entregam** desligado.

  Ligar uma dessas lojas em **Mais › Lojas** liga ela de novo na busca.

## 1.5.0

- **Ofertas › Comparar preço**: cada oferta tem **Comparar preço**, ao lado do **Não mostrar**. Ele procura o mesmo produto nas outras lojas e mostra a resposta embaixo da oferta.
  - **Mais barato em outra loja**: as lojas que têm o produto, da mais barata para a mais cara, com a mais barata marcada. Toque numa loja para abrir o produto.
  - **Menor preço entre 3 lojas** quando a oferta ganha, ou **Não achei em outras lojas**.
  - Outro tamanho conta pelo preço por quilo, litro ou unidade, e o tamanho dele aparece.
  - Procura primeiro nos sites das lojas, sem IA. A IA só entra quando faltam preços, e só se estiver ligada.
  - A comparação não mexe na Minha lista e continua lá depois de fechar o app.
- As ações de cada oferta (**Comparar preço** e **Não mostrar**) ficam numa linha só, embaixo da oferta.

## 1.4.2

- **Mais › Sobre**: a **CorrerIA** (o contato no WhatsApp) entra na lista dos apps.

## 1.4.1

- **Loja cujo site barra programas** (como a Droga Raia, que responde "erro 403"): em **Mais › Lojas › Como foi testado**, o último passo agora diz que o preço dela vem da busca na web da IA, que pesquisa em seu nome, como o Google e o Claude fazem. O EconomIA não força a entrada no site.
  - Sem a promessa de "Tento de novo amanhã", porque esse bloqueio não costuma mudar.
  - Sem IA, o passo diz onde ligar: **Mais › Configurações › Integrações › Usar IA**.
- O selo **Só com IA** virou **Preço pela busca da IA**. Com a IA desligada, a loja mostra "Ligue a IA para ter o preço".

## 1.4.0

- **Cor do dia**, igual nos outros apps: em **Mais › Configurações › Aparência**, a cor do app muda sozinha todo dia, uma por dia, na ordem das cores (sem o cinza). Vem ligada. Escolher uma cor desliga a Cor do dia e fica com ela; desligar volta para a última cor escolhida.
- Com o app aberto na virada do dia, a cor troca sem precisar recarregar.

## 1.3.0

- **Mais virou um menu, igual ao dos outros apps** (GerencIA, InventarIA): uma linha para cada coisa, com o ícone, o nome e o que tem, e cada uma abre a sua tela.
  - **Casa** e **Lojas** ganharam tela própria.
  - **Configurações** junta, em abas, **Integrações**, **Dados**, **Aparência** e **Opções**. A aba escolhida fica guardada.
  - **Sobre** é a última linha do menu, fácil de achar.
  - O **‹ Mais** no alto, o Voltar do celular e arrastar para a direita voltam para o menu. Aberta por um atalho (como **Preencher o perfil**), o Voltar volta para onde você estava.
  - O ícone de **Mais**, embaixo e na barra lateral, agora são os três pontinhos, como nos outros apps.
- Os avisos que mandam para outro lugar já dizem o caminho novo, como **Mais › Configurações › Integrações**.

## 1.2.0

- **Caixas de seleção** (a distância, o espaço para estoque, o tipo de loja, as IAs, a lista do Home Assistant, a loja de um item) abrem uma janela no visual do app, de baixo para cima, com as opções em linhas e a atual marcada na cor do app, no tema escuro ou claro, e não mais a janela padrão do celular, como nos outros apps da família. O Voltar do celular, o X ou tocar fora fecham só ela.

## 1.1.1

- **Os textos só dizem o que vai acontecer:**
  - **Mais › Casa › Rotina de compras:** sai o **Avisar no celular**. O aviso no celular ainda não existe, e a tela mostrava o dia em que ele chegaria.
  - **Mais › Integrações:** o **Instagram** só diz que os encartes entram na busca com a IA e os Folhetos ligados. A **Shopee** só diz de onde vem o preço quando ele vem mesmo (com a aba Online; sem a chave, só com a IA e a Shopee marcada em Compras online). A **Lista do Home Assistant** só explica o que sincroniza com uma lista escolhida.
  - **Mais › Lojas:** **Compras online** aparece só com a aba Online. A ordem da busca não mostra as etapas desligadas em Mais › Opções. Com a IA desligada, a loja adicionada à mão não promete mais o encarte nem a próxima busca. No **Como foi testado**, "a IA lê na próxima busca" só aparece com os Folhetos ligados.
  - **Minha lista:** com a busca direta desligada, **Similares** diz que ela está desligada em vez de prometer a próxima busca, e o item posto pelo código de barras não promete ser achado nas lojas.

## 1.1.0

- **Mais › Sobre:** a última linha de Mais, embaixo das abas, abre a página de quem faz os apps: **CorrerIA Code** (desenvolvimento de softwares), por que o nome, os seis apps da família (CronologIA, ResolvIA, GerencIA, InventarIA, EconomIA e MemorIA), cada um com uma linha e o link para o GitHub dele, e **Meu GitHub**. O EconomIA aparece marcado como **Este app**, com a versão. O Voltar do celular, o **‹ Mais** no alto e arrastar para a direita voltam para Mais. A mesma página dos outros apps, nas cores do EconomIA.

## 1.0.0

- **Versão 1.0:** a EconomIA sai da fase de testes. Tudo continua igual ao 0.20.2.

## 0.20.2

- **Buscar o preço de um item:** quando a IA falha (cota, erro) e os sites das lojas respondem, o aviso agora diz que a IA falhou e por quê. Antes, aparecia só "Não achei preço" ou nada.
- **Encarte do site feito no Wix:** as imagens do encarte não viram mais pedaços de endereço sem sentido (o endereço do Wix tem vírgulas).
- **Folhetos:** um folheto sem data na página da loja não pega mais a data do folheto ao lado. A validade vem da página do próprio folheto.

## 0.20.1

- **Remédio pela dose:** "Dipirona 500 mg" e "Dipirona 500mg" agora são o mesmo item, e 500 mg continua sem casar com 1000 mg.
- **Frete escrito como texto** ("R$ 9,90", "Grátis") agora conta. Antes, a oferta online com frete assim ficava de fora.
- **Telas:**
  - O selo do cupom que vence logo não fica mais esticado.
  - O ícone de "pronto" do Falar e o círculo girando do Buscar voltaram a aparecer.
  - Em Mais › Lojas, a loja adicionada à mão sem endereço aparece também antes da primeira busca online.
- **Por dentro:** 511 testes automáticos e 15 telas testadas no navegador, cobrindo 99% do código do servidor. O GitHub roda tudo a cada mudança.

## 0.20.0

- **Conversa com a IA:** um balão ao lado do microfone, no alto da tela. Pergunte sobre a tela aberta ou sobre qualquer assunto, a qualquer momento.
  - A IA vê a sua lista com os preços, o que você mais compra, as ofertas e os cupons das lojas que você acompanha, e quem mora na casa.
  - Ela só sugere: **Pôr na lista**, **Tirar da lista**, **Comprei hoje**, **Buscar o preço** ou **Abrir** uma tela viram botões, e nada muda sem o seu toque.
  - Tem sugestões de pergunta para cada tela e microfone próprio (o que você fala vai para a caixa, para conferir antes de enviar).
  - Usa uma tarefa de IA do Home Assistant, nunca um assistente de conversa, que poderia mexer na casa. Some com **Usar IA** desligado. Conta em **Uso da IA** como "Conversa".

## 0.19.0

- **Código de barras:** botão ao lado do Adicionar, na Minha lista.
  - **Como ler:** tire uma foto do código, ou digite os números de baixo. No Chrome do Android, o próprio navegador lê a foto; nos outros, o EconomIA lê pelas larguras das barras (EAN-13, UPC-A e EAN-8, com o código deitado, em pé ou de ponta-cabeça) e confere pelo dígito verificador. A foto funciona também com o Home Assistant sem https, ao contrário da câmera ao vivo.
  - **Onde procura o produto:** primeiro nas lojas com busca no site (nome, preço e link da loja do seu CEP), depois no Open Food Facts (base aberta).
  - **Na lista:** o item entra com o código. Na busca direta, o mesmo produto é achado pelo código mesmo quando o nome da loja é outro. O código também fica no histórico.
  - **Código de balança ou da loja** (começa com 2): o EconomIA avisa que só vale naquela loja.
- **"Quis dizer…?":** ao adicionar "Álcool de lompeza", o EconomIA sugere "Álcool de limpeza". A correção usa as palavras dos produtos que as lojas já mostraram: uma palavra que nenhum produto usa vira a mais parecida, com o acento das lojas.
  - O item sem preço também mostra a sugestão, que troca o nome com um toque.
  - Se o nome escrito não acha nada, a busca direta e a busca do site tentam o nome corrigido sozinhas.

## 0.18.0

- **Seção da loja confere o produto.** A busca do site (Giassi, Angeloni, Fort, Sam's Club) já dizia em que seção cada produto está, e o app não usava isso. Agora usa:
  - Entre os produtos que casam com o item, fica quem está numa seção que fala do item. A almôndega de "Carne moída bovina" em Congelados › Pratos prontos sai, e fica a carne moída do Açougue › Bovinos.
  - A seção de cada item é aprendida por loja (`casados.json`). Nas buscas seguintes, produto de outra seção só entra se for o mesmo produto, reconhecido pelo código de barras.
- **Previsor de categorias do Mercado Livre (opcional, grátis):** em Mais › Integrações. Ele classifica o item da lista e cada produto achado, com o mesmo modelo que o Mercado Livre usa nos anúncios; produto de outra categoria sai.
  - Vale para todas as fontes sem IA: site da loja, busca do site, catálogos, encartes e Shopee.
  - Só tira produto quando confirma ao menos um na categoria do item; se não confirma nenhum, quem pode estar errado é o palpite para o item, e nada sai.
  - Precisa de um app de desenvolvedor do Mercado Livre, autorizado uma vez. O EconomIA renova o acesso sozinho. O App ID, a chave e o acesso ficam em `segredos.json`; as respostas, em `categorias_ml.json` por 90 dias, com no máximo 400 consultas novas por hora.
- **Similares:** botão **Similares** em cada item da lista. Ligado, aparece "Similares mais em conta" com até 3 produtos da mesma seção da loja, mais baratos pelo preço do quilo ou do litro: sobrecoxa, asa ou frango inteiro para quem pediu coxinha da asa. Nunca substituem o preço do item.
  - O ✓ (Escolher esse) num similar faz dele a sua escolha, também no Roteiro, onde aparece "Similar: …".
  - Por enquanto vêm das lojas com busca direta no site. Seção de um nível só ("Açougue") não serve: misturaria boi, porco e frango.
- **"ou" no item:** "Coxinha da asa ou asinha" busca os dois e vale o mais em conta.

## 0.17.9

- **"Carne moída bovina de primeira" não casa mais com "Hambúrguer Texas Burger Carne de Frango e Bovina".** Três ajustes:
  - **Outro tipo:** produto que começa por outro tipo (hambúrguer), que o item nem cita, não é o item.
  - **Palavra logo depois do tipo:** com 4 palavras ou mais, ela é obrigatória ("carne **moída**", "papel **higiênico**"). Pode faltar uma das outras.
  - **Palavra associada:** só vale se for outra palavra, e não uma que o próprio item já tem. "Primeira" não podia mais ser cumprida por "bovina".

## 0.17.8

- **Produto vendido por peso na busca direta (VTEX):** a loja dá o preço por kg (ou por litro), e o `unitMultiplier` diz quanto vem na embalagem. O app usava o preço do kg como se fosse o da bandeja. A sobrecoxa Member's Mark de 2,3 kg do Sam's Club aparecia por R$ 14,98, ou R$ 6,51 o kg, quando a bandeja custa R$ 34,45 (R$ 14,98 o kg). Agora o preço é o do kg vezes o peso da embalagem. A "Melhor compra" e a economia erradas desse item somem na próxima busca.

## 0.17.7

- **Sem localização = online.** Loja sem endereço no mapa, cadastrada à mão ou que veio só de um site (como a Cobasi), sai da aba dela em Mais › Lojas. Ela aparece em Online, no grupo "Pet shops sem localização" (ou farmácias, mercados). Os preços dela também contam como online, que entrega.
- **Encontrar lojas procura onde fica a loja sem localização:** com a chave do Google, pelo nome e pela cidade, a filial mais perto até 20 km. Achada, ganha endereço, distância e o botão Mapa, e volta para a aba dela; se ficar mais longe que o seu raio, vai para as Inativas. A resposta fica guardada por 30 dias (`locais.json`), também o "não achei".

## 0.17.6

- **Item com uma palavra que a loja não usa, como "Álcool perfumado de cozinha":** nenhum álcool tem "cozinha" no nome, e item de até 3 palavras precisava de todas. Agora, quando nenhum produto casa inteiro, vale o **parecido**: só falta uma palavra, e nenhum produto daquele tipo na loja a usa. Assim o "Álcool Araras Bactericida Eucalipto" entra para o álcool perfumado de cozinha, e o nome do produto aparece no item para você conferir.
- Palavras de restrição nunca ficam de fora: lactose, glúten, açúcar, diet, light, zero, integral, desnatado, orgânico, sódio, filhote, castrado, gato e cachorro, entre outras. "Leite sem lactose" continua sem casar com leite comum.
- O parecido não guarda o código de barras: ele não é usado para reconhecer o produto em outra loja.

## 0.17.5

- **Fort (e outras lojas do bairro) nos preços como loja física, não online.** Duas coisas mandavam o preço para Online:
  - **Categoria guardada:** o teste do site guardava a categoria com que a loja foi vista primeiro. O Fort tinha aparecido antes como "mercado da região que entrega" e continuava online.
  - **Limite de 20 lojas:** a lista de lojas do bairro usada nessa decisão parava nas 20 primeiras em ordem alfabética.
  
  Agora a categoria vem das lojas do raio na hora da busca, todas elas, e das que você cadastrou. Só fica online quem não está entre elas. Vale para as páginas de produto, a busca do site e a busca direta.
- O preço antigo da mesma loja em outra categoria também sai quando ela é consultada de novo: o "Fort Atacadista · Online" de R$ 4,59 no papel toalha some depois da próxima busca.

## 0.17.4

- **Escolher esse:** cada loja nos preços do item e cada linha do Comparar tamanhos têm um botão ✓. A opção escolhida, mesmo que não seja a mais barata, vira **Sua escolha** no alto do item, com o aviso de qual é a mais barata e o **Desfazer escolha**. Ela também vale no Roteiro: o item vai para a loja escolhida. Se a loja não trouxer a opção na busca seguinte, o item avisa.
- **Economia comparada à segunda opção:** a "economia de" de cada item agora é o que você deixa de pagar em relação à segunda loja mais barata, e não à mais cara. No café em grãos ficava R$ 70 só por causa de um 1 kg de R$ 151,90 no Angeloni. A soma no cupom de economia segue a mesma regra. Com o tamanho que compensa, a comparação é com o avulso mais barato.
- **Ícone em cada item da lista** (café, leite, papel, limpeza, ração, remédio…), para achar o item rolando. Sem um tipo conhecido, o ícone é o do tipo de loja. O **Comparar tamanhos** também ganhou um ícone.
- **Abas em Mais › Lojas:** Farmácias, Mercados, Pet shops e Online, uma de cada vez. A procura pelo nome continua olhando a lista inteira, e o tipo do "Loja que não apareceu" acompanha a aba.
- **Preço antigo trocado pelo novo:** sem IA, a busca juntava o resultado novo ao anterior e nunca tirava o preço de uma loja. Um produto casado errado numa busca antiga (o "Limpador VEJA … e Álcool" no álcool perfumado) ficava para sempre. Agora a loja consultada de novo pelo site troca o preço antigo do item pelo novo, ou tira o preço quando não acha nada.

## 0.17.3

- **Histórico em Minha lista:** o botão ao lado do Adicionar mostra os itens que já estiveram na lista, do que você mais compra para o que menos compra, com quantas vezes comprou e a última data. Um toque põe o item de volta na lista, com as compras de antes (o app continua sabendo de quanto em quanto tempo ele acaba).
  - **Filtro:** escrever no campo do Adicionar filtra o histórico.
  - **Adicionar pelo nome:** adicionar um item que já esteve na lista também traz as compras de antes.
- **Remover ou limpar não apaga mais as compras:** os itens vão para o Histórico. "Tirar" no histórico apaga de vez.
- O histórico guarda até 300 itens, em `config.historico`.

## 0.17.2

- **Atacarejos no mapa:** a busca do Google por mercados também procura "atacadista". Fort, Atacadão, Assaí e Komprão entram mesmo quando o Google os marca só como atacado ("wholesaler" ou "warehouse_store"), sem "supermarket". Atacados de outras coisas (pisos, embalagens, materiais de construção, roupas, bebidas…) ficam de fora.
- Antes disso, o Fort do Bucarein não aparecia entre as lojas perto de casa. Como o site dele tinha preço, ele ia para Online como "mercado da região que entrega", com "frete no carrinho".

## 0.17.1

- **Tamanho errado pelo desconto:** "Limpador VEJA 500ml com 10% de Desconto" virava 5 L, porque o "com 10" era lido como pacote com 10 unidades. "Café 500g com 20% off" virava 10 kg. Agora "com N%", "por cento", "off", "reais" e "de desconto" não contam como pacote. Isso também inflava o "Compensa o maior" e a economia possível.
- **Tipo do produto:** o tipo do item (a primeira palavra) precisa ser o tipo do produto. Ele tem de estar entre as 3 primeiras palavras do nome (a marca pode vir antes), sem outro tipo antes dele. "Limpador Multiuso VEJA … Lavanda e Álcool" não conta mais como álcool, e "Pão Nino … Leite" não conta como leite. Os tipos são aprendidos do vocabulário: as palavras que costumam abrir o nome dos produtos. Item que começa pela marca, como "Churu atum", só precisa da marca no começo do nome.

## 0.17.0

- **Casamento do item com o produto pelo padrão de nome do varejo** (tipo + marca + variante + tamanho), sem IA:
  - **Tipo e marca:** o tipo, que é a primeira palavra do item ("álcool", "leite"), e a marca precisam estar no nome do produto.
  - **Palavra que a loja não usa:** se nenhum produto do mesmo tipo usa uma palavra do item (como "perfumado" entre os álcoois), ela vale pelas palavras que andam junto dela nos produtos que as lojas já mostraram, como lavanda e eucalipto. Essas palavras são aprendidas sozinhas, dos catálogos e das buscas, e ficam em `vocabulario.json`.
  - **Palavra que a loja usa:** se os produtos do mesmo tipo usam a palavra (como "integral" entre os leites), ela tem de estar no nome.
- **Mesmo produto em outra loja pelo código de barras (EAN):** o produto achado com certeza numa loja guarda o EAN (em `casados.json`). Assim ele é reconhecido em outra loja com outro nome, como "Alcool Liquido 46 Araras Euca 1L" no Angeloni, igual ao "Álcool Araras Bactericida Eucalipto" do Giassi.
- **Segunda busca pelo tipo e pela marca:** quando a busca com o item inteiro não traz nada, o app busca de novo só pelo tipo e pela marca e casa o resultado pelas regras acima. Vale na busca direta, na busca do site e nas páginas de produto.
- A lista de fragrâncias da 0.16.12 fica como vocabulário inicial; o aprendido soma a ela.

## 0.16.12

- Item com "perfumado" (ou "aromatizado", "cheiroso") acha o produto pelo nome da fragrância: "Álcool perfumado" bate com "Álcool Araras Bactericida Eucalipto" e "Álcool … Lavanda". Os sites não escrevem "perfumado" no nome do produto, e o item ficava sem preço.
- Quando a busca do site não traz nada com todas as palavras, o app busca de novo só pelo principal ("álcool") e fica com os produtos de fragrância. Vale para a busca direta (Giassi, Angeloni…), para a busca do site e para as páginas de produto (Condor).

## 0.16.11

- Online: cada marketplace mostra o link do próprio site (amazon.com.br, magazineluiza.com.br, ifood.com.br…) no lugar do selo "Site", como as lojas físicas.

## 0.16.10

- Mais › Lojas: campo **Procurar loja na lista**. Mostra só as lojas com aquele nome, em todas as categorias e também nas Inativas (que abrem sozinhas), nos marketplaces e nas lojas adicionadas por você. Funciona junto com o Só sem fonte de preço.

## 0.16.9

- Clubes conferidos de mais redes, com o nome no botão de cada loja:
  - **Preço de membro pelo CPF:** Bem Panvel, Clube DC (Drogaria Catarinense), Clube PP (Preço Popular), Mais Saúde (Raia e Drogasil) e Clube Mais (Fort).
  - **Ofertas ativadas no app:** Clube Bistek, Super Clube (Imperatriz), Clube K (Komprão), Meu Atacadão, Sempre Bem (Pague Menos), Amigo Cobasi e Clubz (Petz). Essas ofertas também entram pelo print em Cupons do app.
- Drogão, FarmaSesi e São João ficam como "Adicionar clube" até dar para confirmar as regras.

## 0.16.8

- **Clube em cada loja.** Em Mais › Lojas, cada farmácia, mercado e pet shop tem o botão do clube: o nome do clube quando ele foi conferido (Amigo Giassi, Club Nissei), **Tem clube** quando a busca achou um, ou **Adicionar clube**. Um toque vira **Sou do clube**. A lista separada de clubes no fim saiu (a seção ficou só com os Cupons do app).
- Clube só de pontos ou cartão, como o Clube Angeloni, não aparece: ele não muda o preço da prateleira.
- A busca com IA recebe as lojas de que você é sócio e procura o preço de membro delas. Com a IA desligada e algum clube marcado, a tela avisa que o preço de clube só chega pela IA.
- **Encontrar lojas** também em Mais › Lojas, no alto da lista.
- **Ofertas:** lojas que o mapa tirou da categoria (pet shop e farmácia veterinária nas farmácias) ou que estavam duplicadas não aparecem mais nos filtros nem nas ofertas; seguem a loja de mesmo nome, se houver, ou ficam de fora.

## 0.16.7

- Mais › Lojas: no "Loja que não apareceu", o tipo de loja e o botão Adicionar têm a mesma largura, e os dois campos de texto ficam alinhados.

## 0.16.6

- **Online:** os marketplaces escolhidos (Amazon, Shopee, Magalu, Americanas, Casas Bahia, iFood, Rappi) aparecem como o Mercado Livre: caixa de marcar, "Entrega no seu CEP", Site e App. Desmarcar tira o marketplace da busca (vai para Inativas, onde dá para marcar de novo); é o mesmo "Onde procurar" de Compras online.
- **Testar agora nas lojas online.** Marketplace: a Shopee pela API de afiliados (quando ligada); os outros pela busca do próprio site, se o robots.txt deixar e o resultado mostrar preço. Se a busca do site funcionar, ela entra nas próximas buscas, sem IA. A lista de produtos (sitemap) de marketplace nunca é baixada. Mercados da região que entregam usam o mesmo teste das lojas físicas.
- **Só sem fonte de preço**, em Mais › Lojas: mostra só as lojas com "Sem fonte de preço" ou "Sem preços" (também nas Inativas), com a contagem ao lado.

## 0.16.5

- Preço da página do produto pelas meta tags em qualquer ordem de atributos (`<meta content="90.25" property="product:price:amount">`), também `og:price` e o preço promocional (`product:sale_price:amount`, fica o menor). É o caso da Farmácia Fique Bem (plataforma Magazord): a vitrine e a busca do site são montadas por JavaScript, e a busca é proibida para robôs, mas a página de cada produto traz o preço do PIX nas meta tags.
- O nome do produto vem do `og:title` ou do `<h1>`; sem eles, do endereço da página (o `<title>` desses sites costuma ser texto de SEO). Produto marcado como sem estoque na meta tag fica de fora.
- No teste, quando a loja não vende o item de exemplo, o app escolhe no sitemap os endereços com cara de produto (com tamanho, como "50ml", ou terminados em `/p`) em vez dos primeiros da lista, que podem ser categorias.

## 0.16.4

- Catálogos Ofertas: o app pede a página como um navegador comum pede (dizendo que aceita HTML) e guarda os cookies que o próprio site manda entre um redirecionamento e outro. Na 0.16.3 a página da Droga Raia chegava vazia ao Home Assistant (0 KB), embora tenha o encarte.
- O endereço com o nome inteiro da loja é tentado primeiro (`droga-raia` antes de `droga`), e o motivo no "Como foi testado" é sempre o da página certa.
- Página que chega vazia: o "Como foi testado" mostra o código da resposta, o tamanho e o servidor. Página que só redireciona (meta refresh) é seguida uma vez; a que manda para a página inicial conta como "não tem a loja".
- Verificação de robô reconhecida também no AWS WAF, Imperva, DataDome e PerimeterX, sem confundir com páginas normais que só carregam o script do Cloudflare. O app não tenta passar por ela.
- Página do encarte que vem em JPEG e WebP fica com a WebP (o formato das imagens grandes).

## 0.16.3

- Catálogos Ofertas: o link do folheto é achado em qualquer lugar da página da loja (link com parâmetros, atributos `data-*` ou os dados que a página traz em JSON), não só num `href` simples. O encarte da Droga Raia não era reconhecido na página real.
- "Como foi testado" diz quando a página da loja abriu mas não tinha folheto que o app consiga ler (com o tamanho da página) e quando o site pediu verificação de robô (Cloudflare).

## 0.16.2

- "Como foi testado" diz por que cada site de encartes não trouxe o folheto, em vez de só "Sem folheto": "Catálogos Ofertas: o site recusou o acesso de programas (erro 403)", "o robots.txt do site não deixa", "o site não deixa mandar o conteúdo para IA", "só tem folheto vencido" ou "o site não respondeu". Os sites que simplesmente não têm a loja continuam em "Sem folheto no …".

## 0.16.1

- **Brave Search (opcional), em Mais › Integrações.** Acha o site das lojas que o mapa não traz, sem IA: o app busca "nome da loja + cidade" e fica com o primeiro resultado que é o site da própria loja (pula Instagram, Facebook, guias e listas de empresas, CNPJ, marketplaces, iFood e sites de encartes, e exige uma palavra do nome da loja no endereço ou no título). O site achado é testado na hora. Chave grátis com 2.000 buscas por mês em api-dashboard.search.brave.com; o app faz uma busca por segundo, só para as lojas sem site, e guarda a resposta por 30 dias.
- Com o Brave e a IA, o Brave procura primeiro; a IA só procura as lojas que ele não achou.
- O Testar agora procura o site de novo, sem o que ficou guardado.

## 0.16.0

- **O app procura o site das lojas sozinho.** Loja que o mapa trouxe sem site (como a Agropecuária Manchester) tem o site procurado pela busca na web da IA: uma pergunta só, para todas as lojas sem site, no Encontrar lojas (e no Testar agora daquela loja). A resposta fica guardada por 30 dias, também o "não tem site". O site achado é testado na hora e passa a aparecer na loja, com o Trocar site. Precisa da IA ligada; sem ela, o "Como foi testado" avisa.
- **Preço da página do produto sem dados schema.org.** Sites que mostram o preço só no texto (Cobasi, Pet Finess) agora têm o preço lido pelo produto de nome parecido com o título da página. Preço de "Compra Programada", parcelas e produtos sugeridos ficam de fora.
- **Loja que não vende o item de teste.** Se o site não tem "ração" (uma loja de camas, por exemplo), o teste lê o preço de outro produto do site, para mostrar que o preço vem dali.

## 0.15.9

- **Preço pela busca do site.** Sites como o da Cobasi não têm a busca direta (API) nem os dados de preço nas páginas de produto, mas a página de resultados da busca mostra os produtos com preço. O teste de preço agora tenta a busca do próprio site (nos endereços comuns, como `/pesquisa?terms=` e `/busca?q=`, só os que o robots.txt deixa), guarda o endereço que funcionou e, nas buscas, procura cada item da lista ali (até 15 itens, devagar). A loja aparece com **Preço pela busca do site**. Sem IA.
- **Agropecuárias** (que vendem ração) entram em Pet shops: no OpenStreetMap (`shop=agrarian`) e na busca do Google por "agropecuária".

## 0.15.8

- **Comparar tamanhos repetido.** O mesmo produto da mesma loja ("Pilão 500 g · Giassi · R$ 19,98") entrava de novo a cada busca e a lista crescia. Agora cada produto de cada loja aparece uma vez, com o preço mais recente; a tela já esconde os repetidos que estavam guardados, e a próxima busca limpa o arquivo.

## 0.15.7

- **Testar agora** também nas lojas Inativas, e o resultado do teste aparece nelas. Dá para ver se vale a pena voltar a acompanhar uma loja antes de marcar.

## 0.15.6

- **Loja repetida.** A mesma loja vinha duas vezes quando o OpenStreetMap e o Google escrevem o nome diferente ("Supermercado Impeatriz", com erro de digitação, e "Supermercado Imperatriz - Exemplópolis"). Agora:
  - o que vem depois do traço (" - Exemplópolis", " - Glória") não conta na comparação;
  - duas lojas a até 150 m uma da outra com nomes quase iguais são a mesma;
  - fica o nome do Google, e as repetidas que já estavam na lista saem no próximo Encontrar lojas ou Buscar.
- Mercado da região que também está em Mercados (perto de casa), como o Giassi, não aparece de novo em Online.

## 0.15.5

- **Testar agora**, em cada loja de Mais › Lojas: testa o preço só daquela loja, na hora, sem a busca geral nem o Encontrar lojas. Testa de novo o site, a página de ofertas, o Instagram e os sites de encartes, sem usar o que ficou guardado, e abre o "Como foi testado" com o resultado. Serve para conferir na hora o que mudou numa loja (um site trocado, um @ do Instagram).

## 0.15.4

- Em Mais › Lojas › Online aparecem todos os marketplaces escolhidos (Mercado Livre e Amazon, por padrão), mesmo os que a última busca não trouxe, com a fonte do preço: **Preço pela API** (Shopee, com a integração ligada) ou **Só com IA** (Amazon, Mercado Livre e os outros, que não têm API aberta). Com a IA desligada, eles aparecem como Sem fonte de preço.
- Loja online não mostra mais "Sem localização" nem a distância.

## 0.15.3

- **Menos texto.** Saíram as explicações do óbvio em todas as telas: o porquê de cada opção, o que a IA faz depois de cada botão, o que já está no nome do botão ou da opção. Os textos que ficaram dizem só o que é preciso para usar (de onde vem a chave, o que precisa ligar). Exemplos: "Desmarque as lojas que não quer ver" no lugar de três frases; "Em quantas lojas você topa parar?"; o passo a passo da busca com uma frase por etapa; o rodapé só com a versão.
- "Como foi testado" mais curto: sem repetir "dá para informar em Adicionar site de ofertas" (o botão está logo abaixo).

## 0.15.2

- Em IA do Home Assistant, as três escolhas (Para buscar ofertas, Para ler fotos e Para falar) ficam juntas, uma embaixo da outra, com a mesma largura. O Verificar de novo vem depois delas e testa as três.

## 0.15.1

- **Para falar** com opções, como "Para ler fotos": em Mais › Integrações › IA do Home Assistant, escolha qual fala para texto o Falar usa. A lista traz os assistentes de voz do Home Assistant que têm fala para texto (com o nome do motor, por exemplo "Assistente: Home Assistant (Home Assistant Cloud)") e as outras entidades de fala para texto (por exemplo "Google Generative AI STT"). No padrão, continua o assistente de voz preferido do Home Assistant. Se a escolhida sumir, o app volta para o padrão e avisa.

## 0.15.0

- **Instagram (opcional), em Mais › Integrações.** Muito mercado do bairro posta o encarte só no Instagram, como o Boi Dourado. Com uma chave da Meta, o app olha os posts das lojas que você acompanha (API oficial do Instagram, "Business Discovery"). Post de oferta dos últimos 8 dias, pela legenda, é lido uma vez pela IA, como o folheto, e os preços ficam guardados até a validade do encarte. Precisa de uma conta profissional do Instagram ligada a uma página do Facebook, e a loja precisa ter conta comercial. Passo a passo no DOCS.
- O Instagram da loja vem do mapa (OpenStreetMap e Google) ou de você: em Adicionar site de ofertas, escreva o @ da loja. A loja mostra o @ com link e, depois da leitura, "Encarte do Instagram até 05/11" com o link do post.
- "Como foi testado" diz se a loja tem post de oferta no Instagram, se o encarte já foi lido, ou que a conta não é comercial.
- **Encarte vencido não entra mais.** A página do Mercado Engenho (keepo.bio) ainda mostra ofertas "válidas até 09/04/24": a leitura do encarte do site é descartada quando a validade já passou, e a leitura sem IA da página de ofertas também.
- Depois da busca, "Tem folheto" e "Tem encarte no Instagram" viram "Folheto da semana" e "Encarte do Instagram" quando a IA já leu.

## 0.14.9

- **Portafolhetos** entra como fonte de folhetos (é da mesma empresa do Kimbino e tem Angeloni, Atacadão, Bistek, Fort, Komprão, Drogasil e Pague Menos). Serve quando a loja não aparece no Kimbino.
- Todos os sites de encartes (e os servidores das imagens) têm o robots.txt conferido antes de abrir. Se o site disser **ai-input=no** (sinal de conteúdo que proíbe mandar o conteúdo para uma IA), o EconomIA não usa aquele site, porque o folheto é lido pela IA.

## 0.14.8

- **Catálogos Ofertas** entra como terceira fonte de folhetos, depois do Kimbino e do Seus Folhetos. Ele tem o encarte da **Droga Raia** (e de outras redes que não estão nos outros dois). O app abre só a página da loja e a do encarte, que o robots.txt do site libera, e confere essas regras antes de abrir.
- A página do encarte traz só miniaturas de 260 px. O add-on procura sozinho o maior tamanho que o servidor de imagens tiver e guarda o que achou por 30 dias. Se só houver miniatura, o folheto não é mandado para a IA (não dá para ler preço nelas) e o app diz isso, em vez de gastar IA à toa.
- Ler o folheto continua precisando da IA ligada: uma leitura por folheto, guardada até ele vencer.

## 0.14.7

- A loja mostra o site que ela já tem, com link (ex.: "drogariadrogao.com.br"), ao lado do Mapa. O site é o que você informou, o do mapa ou o que o teste usou.
- Com site, o botão diz **Trocar site** (e o campo já vem com o endereço). "Adicionar site de ofertas" só aparece quando a loja não tem site.

## 0.14.6

- "Como foi testado" mostra qual site e qual página foram testados ("O site drogao….com.br não publica a lista de produtos", "Não achei preços no texto da página …").
- Quando o "site" da loja no Google ou no OpenStreetMap é Instagram, Facebook, WhatsApp, Linktree ou iFood, o app não testa como site e diz isso no "Como foi testado".
- Lojas registradas antes com o nome todo em maiúsculas ("DROGARIA DROGÃO EXEMPLÓPOLIS") passam a aparecer com o nome normal.
- Texto do erro do site mais limpo: "recusou o acesso de programas (erro 403). Tento de novo amanhã."

## 0.14.5

- **Preço pela página do site, sem IA.** Farmácias e mercados pequenos que mostram os produtos e os preços na própria página (como a Drogaria Floresta, "Comprar pelo WhatsApp") agora têm preço sem IA. O app lê o texto da página que você informou em Adicionar site de ofertas (ou a página inicial e a página de ofertas ligada a ela), acha os cartões "produto + R$" (também dados schema.org e os dados que a página traz em JSON) e procura os itens da lista neles. A loja aparece com **Preço pela página do site** e um exemplo. Vale o robots.txt; cada página é lida no máximo a cada 12 horas.
- No teste de preço, o site que você informou em Adicionar site de ofertas vale mais que o do mapa.
- Quando a página não traz os preços no texto (o site monta tudo depois, no navegador), o "Como foi testado" diz isso.

## 0.14.4

- **Pet shop não aparece mais em Farmácias.** O Google marca como farmácia o pet shop que vende remédio (Vanilla Pet Center) e a farmácia veterinária (Animal Farma). Agora valem o tipo principal da loja no Google e o nome (pet, vet, veterinária, animal, agropecuária). As que o mapa já tinha registrado saem da lista no próximo Encontrar lojas ou Buscar.
- **FarmaSesi** reconhecida pelo nome, com o site farmasesi.com.br, mesmo sem o Google.
- Redes de farmácia com o nome da filial depois ("FarmaSesi - Centro", "Drogaria Catarinense Floresta") também são reconhecidas: Raia, Drogasil, Pague Menos, Nissei, Panvel, Catarinense, São João e FarmaSesi.

## 0.14.3

- **Mais lojas do Google.** Além das 20 lojas mais perto de cada tipo, o Encontrar lojas procura também por "farmácia", "drogaria", "supermercado", "mercado" e "pet shop" no Google Maps, página a página, até a distância escolhida. Entram lojas que antes ficavam de fora, como a Drogaria Drogão.
- **Site das lojas que o mapa trouxe sem site.** Quando a loja veio só do OpenStreetMap, o app pergunta ao Google o site dela (como a Farmácia Fique Bem). A resposta fica guardada por 30 dias, para não gastar a cota do Google.
- Nomes em maiúsculas no Google aparecem normais ("DROGARIA DROGÃO EXEMPLÓPOLIS" vira "Drogaria Drogão Exemplópolis").
- "Como foi testado" diz quando o site **fechou a conexão sem responder ao EconomIA** (no navegador ele abre: é a proteção do site contra programas, como acontece com a Droga Raia). Nos outros erros, mostra o detalhe técnico, para dar para entender o que houve.

## 0.14.2

- No **Encontrar lojas**, o site que tinha falhado é testado de novo na hora, em vez de esperar o dia seguinte.

## 0.14.1

- "Como foi testado" diz por que o site não respondeu: recusou o acesso de programas (erro 403), demorou demais, erro de conexão segura, endereço não encontrado ou outro erro. Antes aparecia só "não respondeu".

## 0.14.0

- **Encontrar lojas testa o preço de cada loja.** Depois de achar as lojas no mapa, o app tenta, sem IA, um preço de exemplo em cada loja que você acompanha (leite nos mercados, dipirona nas farmácias, ração nos pet shops). A loja mostra de onde dá para tirar preço: **Preço pelo site**, **Preço pelas páginas do site**, **Folheto da semana**, **Tem folheto**, **Só com IA** ou **Sem fonte de preço**, com um exemplo ("ex.: Leite Integral Tirol 1L por R$ 4,89").
- **Como foi testado**: cada loja tem o passo a passo do teste, com ✓ e ✗. Por exemplo: o site não respondeu, o site pede para programas não consultarem, o site não publica a lista de produtos, não há folheto no Kimbino nem no Seus Folhetos. Assim dá para ver o que funcionou e o que não funcionou em cada uma.
- O andamento aparece no Onde ("Testando o preço de cada loja: Farmácia Nissei (3 de 12)…"), e no fim um resumo: quantas têm preço direto do site, quantas com folheto, quantas só com IA.
- O resultado do teste fica guardado (`fontes_preco.json`) e continua aparecendo depois das buscas.

## 0.13.9

- Loja registrada pelo **Encontrar lojas** aparece com "Preços na próxima busca", e não mais "Sem preços", até a busca rodar. Ela também não entra no aviso "Sem preços de" das Ofertas.
- Depois de Encontrar lojas, a mensagem traz o atalho **Buscar preços agora**.

## 0.13.8

- **Preço sem IA também nas farmácias de rede.** As lojas que vieram do mapa agora trazem o site (do OpenStreetMap ou do Google), e as redes conhecidas (Pague Menos, Nissei, Drogaria Catarinense, Panvel, Raia, Drogasil, São João, Cobasi, Petz, Bistek, Fort, Atacadão) são reconhecidas pelo nome. O app testa o site de cada uma: Pague Menos usa VTEX e pode responder direto; Nissei, Drogaria Catarinense e Panvel publicam a lista de produtos e são lidas pelas páginas de produto, uma vez por dia. A Raia não publica a lista de produtos, então continua dependendo da busca com IA.
- **Encontrar lojas** já testa os sites das lojas achadas, em segundo plano.
- A leitura pela lista de produtos aceita sitemaps simples (Magento, WooCommerce) e lê até 6 lojas por busca.

## 0.13.7

- Em Mais › Lojas, toda loja ganha o botão **Mapa**, com o ícone de localização: abre a loja no Google Maps (pelo lugar do Google, pelas coordenadas do mapa ou pelo endereço). Loja sem endereço nem localização aparece como "Sem localização". O selo "Mapa" de origem saiu, porque agora é o botão.
- Sai o "Horário não informado" repetido nas lojas.

## 0.13.6

- Sai a palavra "raio" da tela: o botão agora é só **Encontrar lojas**, e os textos falam em "lojas perto de casa".

## 0.13.5

- **Encontrar lojas no raio**, em Mais › Casa › Onde: lê o mapa (OpenStreetMap e, com chave, Google Maps) na hora e registra as lojas do raio em Mais › Lojas, sem buscar preços e sem IA. Funciona antes da primeira busca e usa a distância escolhida, mesmo antes de salvar.
- Chave guardada aparece preenchida (••••) e com o selo **Guardada** (senha da Shopee e chave do Google). Tocar no campo limpa para colar outra.
- Sai o rodapé "Preço do site pode ser diferente do preço na loja".
- O andamento da busca não mostra mais "(0 de 4)" nas etapas sem IA, e os nomes ficam no formato "preços no site · Drogaria Catarinense".

## 0.13.4

- Com a IA desligada, o passo a passo da busca (fim de Mais › Lojas) não diz mais que a IA lê os folhetos: a etapa vira **Folhetos já lidos**, explicando que só entram os que foram lidos com a IA ligada, e a nota final diz como ligar a IA.

## 0.13.3

- Com a IA desligada, o **Buscar** também atualiza as **lojas do raio pelo mapa** (OpenStreetMap e Google Places). Antes o mapa só entrava na busca com IA, e por isso a Farmácia Medfarma Popular não aparecia em Lojas.
- Sem IA e sem nenhum preço dos sites, a busca não dá mais erro: ela atualiza as lojas e avisa.
- O resultado da busca (concluída ou com erro) aparece como aviso em qualquer tela, não só em Ofertas, e avisos longos ficam mais tempo na tela.
- A barra lateral do computador mostra a versão certa.

## 0.13.2

- Com **Usar IA** desligado, somem também o que só funciona com IA: em Opções, a leitura de folhetos novos, a busca dos itens sem preço e o encarte do site; em Lojas, Compras online (marketplaces, assinaturas e mercados que entregam, que a busca com IA procura); em Integrações, os sensores de uso da IA; e, no passo a passo da busca, as etapas com IA. Ficam a busca direta nas lojas, a Shopee, o Google Places e os folhetos já lidos.

## 0.13.1

- **Lojas do raio pelo mapa.** As lojas perto de casa vêm da localização da zona Casa do Home Assistant e do OpenStreetMap, com endereço e distância certos, e de rede entra a filial mais perto. Antes, era a IA que estimava, e por isso aparecia a Droga Raia da Getúlio Vargas em vez da que fica do lado de casa, e a Farmácia Preço Popular ficava de fora. A IA recebe a lista pronta e só procura os preços. O mapa é atualizado uma vez por semana.
- **Google Places (opcional)**, em Mais › Integrações: com uma chave, o app usa também o Google Maps para achar as lojas pequenas que o OpenStreetMap não tem.
- **Folheto automático**: sai o quadro "Folhetos de encarte". Toda loja que você acompanha e que não tem preço pelo site tem o folheto da semana procurado sozinho no Kimbino e no Seus Folhetos, logo depois do site. Nomes como "Komprão Koch Atacadista" e "Atacadão Exemplópolis" são achados como "komprao" e "atacadao". A loja mostra "Folheto da semana até 04/11".
- **Inativas**: lojas desmarcadas vão para o fim de cada grupo, num bloco "Inativas" fechado.
- **Como o EconomIA busca os preços**: o passo a passo fica no fim de Mais › Lojas.
- Loja cadastrada por você que a busca também achou aparece uma vez só, com o "remover".

## 0.13.0

- **Primeiro o que não gasta IA.** A busca começa pelo site das lojas, pela Shopee e pelos folhetos já lidos, e a IA entra por último, só para o que faltar. Ela é avisada das lojas que já têm preço e não traz esses preços de novo. O **Buscar este item** só chama a IA quando os sites trazem menos de 2 preços. Com a IA desligada, o **Buscar** continua, só com os sites, a Shopee e os folhetos guardados.
- **Busca direta para qualquer mercado**, não só Giassi e Angeloni. O app testa uma vez por semana o site de cada loja cadastrada ou achada na busca. Se for uma loja VTEX e o robots.txt permitir, ela passa a ter preço direto. Sites que não deixam programas usarem a busca, mas liberam as páginas de produto (como o do Bistek), são lidos pela lista de produtos que a loja publica no sitemap, uma vez por dia. O preço vem da página de cada produto e é o preço padrão do site.
- **Folhetos de encarte** (Mais › Lojas): para mercados sem site de ofertas, como Komprão e Atacadão, o EconomIA procura o folheto da semana no Kimbino e no Seus Folhetos. A IA lê cada folheto uma vez e os preços ficam guardados até ele vencer. Itens novos da lista são casados com as ofertas do folheto pelo nome, sem IA. Quando a loja tem muitos folhetos regionais, a IA olha só as capas e escolhe os que valem para a sua cidade. O aviso **Sem preços de** ganhou **Ler folheto**.
- **Shopee Afiliados** (Mais › Integrações): com o App ID e a senha da Open API, os preços da Shopee vêm direto da Shopee, sem IA. As chaves ficam em `segredos.json` e a senha não volta para o painel.
- **Mercados da região que entregam**: mercados fora do raio que entregam no seu CEP, como o Bistek, entram em Online, separados dos marketplaces (no filtro e em Mais › Lojas). Quando o site só mostra a taxa no carrinho, o preço aparece com "+ frete", e o app avisa para conferir o frete antes de decidir.
- **De quando é cada preço**: o cartão mostra "preços de hoje 07:22". Preço que veio da busca na web aparece como "visto pela busca na web, confira no link". Na Amazon e nos marketplaces, a IA passa a usar o preço da página do produto, não o do Google Shopping.

## 0.12.1

- **Encarte ou print de preços**, nas Ofertas: mande fotos ou prints do encarte (do WhatsApp, do Tiendeo, do app da loja ou da gôndola), diga de qual loja é e toque em **Ler com IA**. As ofertas entram com o rótulo "Encarte" e os preços que batem com a sua lista entram na comparação e no roteiro, sem apagar o resto da busca. Serve para mercados sem site de ofertas, como Koch, Komprão e Atacadão.
- O aviso **Sem preços de** das Ofertas ganhou o atalho **Mandar encarte**.

## 0.12.0

- **Busca direta nas lojas**: o **Giassi** e o **Angeloni** respondem direto pelo próprio site, com o preço da loja que atende o seu CEP, o link do produto e as promoções (preço "de" e "por"). Não precisa de login nem gasta IA, e o preço do site vale mais que o que a busca na web achou. Entra na busca e no **Buscar este item**.
- Em **Mais › Opções › Busca de preços**, a chave **Busca direta nas lojas** (ligada) mostra qual loja de cada rede atende o seu CEP (por exemplo, "Angeloni João Colin").
- Os produtos achados entram com marca e tamanho ("JIMO 100 ml"), e pacotes ("Leite 1L Caixa com 12") contam a quantidade total na comparação por litro ou quilo.
- O mesmo mercado com nomes diferentes ("Giassi" e "Giassi Supermercados") vira uma loja só.

## 0.11.7

- **Arrastar para o lado** troca de aba no celular, como nos outros apps: Minha lista ⇄ Roteiro ⇄ Ofertas ⇄ Mais, com a tela nova entrando pelo lado. Não vale começando na borda da tela (é o Voltar do celular), num campo, numa fileira que rola para o lado (como as abas de Mais) nem no computador.

## 0.11.6

- O **ícone do app** ao lado do nome, no alto da tela e na barra lateral do computador, como no InventarIA, no GerencIA, no ResolvIA e no CronologIA: o cupom fiscal com %, na cor escolhida em Aparência.

## 0.11.5

- A arrumação em colunas vale para o app todo:
  - **Ofertas**: Farmácias, Mercados, Pet shops e Online dividem a largura em partes iguais, e o filtro de lojas fica em colunas.
  - Os quadros do alto das Ofertas ficam lado a lado no celular; quadro sem nada (sem cupom, sem destaque) some, e **Escondidas pelo perfil** virou uma faixa fina.
  - **Outros preços** do cartão preenchem a linha toda, sem cortar o preço.
  - **Roteiro**: Paradas e O que comprar ocupam a largura toda.
  - **Onde**: CEP, distância e Salvar numa linha; o que acompanhar em duas colunas.
  - **Uso da IA**: os tipos de chamada em colunas.

## 0.11.4

- Saem os textos antigos de "depois do login" nos cupons: os cupons do app da loja entram pelo print (Mais › Lojas › Cupons do app) e o preço de clube pelo **Sou do clube**.

## 0.11.3

- **Opções em grade**: restrições, interesses, nunca mostrar, onde procurar online e assinaturas viram botões do mesmo tamanho em colunas que ocupam a largura toda (duas no celular, mais no computador), sem sobra no fim das linhas. Os dias de mercado e de farmácia ficam numa linha só.

## 0.11.2

- No cartão de cada item, o que fica à mostra é a **Melhor compra** (ou o Mais barato) e os outros preços. Comprar online ou na loja, o melhor tamanho e a comparação de tamanhos ficam juntos em **Online e tamanhos**, recolhido como o Comparar tamanhos. Aberto, continua aberto quando a lista atualiza.
- Ícones em **Comprei hoje** e **Buscar este item**.

## 0.11.1

- **Escolher fotos, Colar mensagem e Falar numa linha só**, em quadrinhos com o ícone em cima.
- Os cartões da lista não repetem mais o mesmo texto: "Toque em Comprei hoje..." e "Os preços aparecem depois da próxima busca" aparecem uma vez só, acima da lista, e só quando valem para algum item.

## 0.11.0

- **Falar**, como no GerencIA, no ResolvIA, no CronologIA e no InventarIA: o microfone no alto da tela, à direita (e em Minha lista › Falar). Fale os itens; o Home Assistant transcreve com a fala para texto do assistente de voz (com o Home Assistant Cloud já vem pronta) e a IA separa os itens para você conferir e adicionar. Até 2 minutos por vez. O Uso da IA conta o Falar como um tipo próprio.
- **No computador** (tela de 1000 pixels ou mais), como nos outros apps: barra lateral com as telas, o número de itens acabando, **Buscar ofertas** e as ofertas por tipo de loja; no alto à direita, **Falar**, **Ler com IA** e **Adicionar item**; seções direto na página, com título grande e ícone; o cupom de economia ao lado das oportunidades. No celular nada muda.
- **Mais em abas**, presas no alto: Casa, Lojas, Integrações, Dados, Aparência e Opções. Cada seção ganhou um ícone no título.
- **Usar IA**, em Mais › Integrações: desligado, somem o Buscar, a leitura de fotos e mensagens, os cupons por print e o Falar, para todos os aparelhos.
- **Sensores no Home Assistant** agora é uma opção e vem **desligada**. Desligada, o app apaga o `sensor.economia_ia_hoje` que a 0.10.5 criou sem perguntar.
- **Opções**: ligar ou desligar a busca extra dos itens sem preço e a leitura automática de encartes, para gastar menos da cota da IA.
- **Versões anteriores**, em Mais › Dados: o app guarda uma cópia da lista, do perfil e dos ajustes a cada 10 minutos de uso e antes de importar, restaurar ou limpar a lista, e fica com as 3 mais recentes, cada uma com **Restaurar**.
- **Exportar** em linhas, com o arquivo de cada uma e o botão Baixar, e as **ofertas da última busca** em JSON.
- **Aparência** como nos outros apps: o tema em três botões com ícone e a cor do app em etiquetas com nome.
- Corrige a leitura dos cupons por print, que caía na leitura de itens da lista.

## 0.10.5

- **Uso da IA** em Mais: chamadas de hoje, dos últimos 7 dias e do mês, gráfico por dia, tipo de uso (busca, itens sem preço, encartes, fotos, cupons, testes), erros e cota excedida, e as últimas chamadas com tempo e tokens estimados.
- Sensor **sensor.economia_ia_hoje** no Home Assistant, com as chamadas de hoje e os detalhes nos atributos, para painel e automação.
- A mensagem do fim da busca diz quantas chamadas de IA ela usou.
- Atalho para o painel de consumo do provedor (Google Cloud Console, OpenAI ou Claude Console).

## 0.10.4

- **Melhor tamanho** também considera embalagens menores: um pote de 700 g a R$ 34,27/kg ganha do pacote de 1 kg a R$ 47,30/kg ("Compensa o menor").
- **Compensa pedir online?** compara com a melhor compra por quilo ou litro, não só com o tamanho de sempre.

## 0.10.3

- **Abrir na loja**: toque no preço mais barato, na melhor compra, nos outros preços ou em Comparar tamanhos para abrir o anúncio (por exemplo, no Mercado Livre). Quando a busca não trouxe o link, o botão vira **Procurar** e abre a busca do produto na loja.
- A busca pede o link da página do produto, não da loja.

## 0.10.2

- **Itens sem preço**: no fim da busca, o app faz uma pergunta só sobre os itens que ficaram sem preço, procurando item por item. Em item genérico, como "Pó lava louça", a IA escolhe as marcas mais vendidas e o cartão mostra qual produto é.
- Botão **Buscar este item** no cartão sem preço, que procura só aquele item em cerca de 1 minuto.
- Preço que veio sem link ou sem o valor "de" passa a valer: aparece como **Preço atual** nas Ofertas.
- Os itens vão numerados para a IA, então nome escrito diferente não perde mais o preço. Preço escrito como "R$ 12,90" também é lido.
- A linha da última busca diz quantos itens ficaram sem preço, e o registro do app mostra o que veio de cada categoria e o que foi descartado.

## 0.10.1

- Novo ícone e logo: o cupom fiscal da abertura.
- Página do repositório com imagens, no mesmo padrão dos outros apps.
- Descrição da opção de tarefa de IA nas configurações do app.

## 0.10.0

- **Encarte do site**: em Adicionar loja, informe o site de ofertas. Na busca, o app abre a página, baixa o encarte (imagens ou PDF) e a IA de fotos lê produto, preço e validade.
- A busca inclui mercadinhos do raio. Se achar o site de uma loja sem preço, tenta ler o encarte sozinha (até 2 por busca).
- Selo **Sem preços** em Lojas, com **Adicionar site de ofertas**, e aviso nas Ofertas.
- **iFood e Rappi** como canais online, com a taxa de entrega somada, e **Clube iFood** como assinatura.

## 0.9.4

- A abertura virou um **cupom fiscal** saindo da impressora, com os itens que mais economizam.
- Erro de cota da IA (429): mensagem clara e nova tentativa depois de 1 minuto.

## 0.9.3

- Tipografia Barlow e Barlow Condensed, embutida no app para funcionar sem internet.

## 0.9.2

- **Cor do app**: 10 cores em Mais → Aparência.
- A resposta da IA é lida mesmo quando vem em formatos diferentes.

## 0.9.1

- Quando a IA responde fora do formato, o app mostra o que ela disse.

## 0.9.0

- **IA do Home Assistant** em Mais: escolha a IA para buscar ofertas (tarefa de IA ou assistente de conversa, como o Gemini com Pesquisa Google) e para ler fotos, com o botão Verificar de novo.
- **Sou do clube** em cada loja: o preço de clube entra na lista, no roteiro e nas ofertas.
- **Cupons do app pelo print**: a IA lê a carteira de cupons da loja.

## 0.8.6

- Corrige "O add-on não tem acesso ao Home Assistant".

## 0.8.0 a 0.8.5

- **Melhor tamanho** com preço por litro, quilo ou unidade e a melhor compra no topo do item.
- **Roteiro de compras** com até 4 paradas, em aba própria.
- **Itens por foto ou mensagem**, com várias fotos antes de digitalizar.
- Adicionar no topo da lista e **Limpar lista** com desfazer.
- Oportunidades em lista alinhada e frete grátis explicado.

## 0.7.0

- Compras online (Mercado Livre, Amazon e outros) com frete e prazo para o seu CEP.

## 0.6.0

- Lista por voz com a lista de compras do Home Assistant e ícone do app.

## 0.5.0

- Botão Buscar no menu de baixo, exportação para Excel e JSON, importação e tema.
