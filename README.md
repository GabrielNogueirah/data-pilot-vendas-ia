# 📊 Data Pilot: painel de vendas com IA

Desenvolvi este projeto como parte de um desafio da **DIO**, para praticar análise de dados com Python e aprender a conectar um painel de vendas a um chat com inteligência artificial.

A ideia é simples: consigo acompanhar os números pelo painel ou fazer perguntas em português. O que achei mais interessante foi separar as tarefas: **o Python calcula os indicadores e a IA escolhe qual ferramenta consultar para explicar os resultados**.

## O que o projeto faz

O Data Pilot tem dois menus:

- **Painel de vendas:** mostra receita total, pedidos concluídos, ticket médio, clientes únicos, taxa de cancelamento e receita média por cliente. Também permite filtrar por categoria e visualizar a receita mensal e as cinco cidades com maior receita.
- **Converse com os dados:** recebe perguntas em português e utiliza funções Python para buscar os indicadores antes de responder.

### 📸 Painel

![Painel de vendas do Data Pilot](prints/painel.png)

## De onde vieram os dados

Usei uma **base fictícia de vendas para fins de estudo**, obtida de um projeto público de outro participante da DIO: [TatiSchein/data-pilot](https://github.com/TatiSchein/data-pilot). Não são dados reais de clientes ou de uma loja.

O arquivo `data/sales.csv` tem informações como pedido, data, produto, categoria, cliente, cidade, quantidade, preço unitário e status.

Na preparação dos dados, usei pandas para:

1. Converter as datas e descartar registros com datas inválidas.
2. Padronizar os status, que apareciam com letras maiúsculas, minúsculas e espaços extras.
3. Remover linhas duplicadas.
4. Criar a coluna `receita`, multiplicando quantidade pelo preço unitário.
5. Salvar o arquivo limpo com `;` como separador e `,` como decimal, lendo depois com os mesmos parâmetros.

Para os indicadores de receita, pedidos, ticket e clientes, considero somente os pedidos **concluídos**. A taxa de cancelamento compara pedidos cancelados com o total de pedidos válidos.

## Resultados do painel

Depois de executar a aplicação com essa base, obtive:

| Indicador | Resultado |
|---|---:|
| Linhas válidas carregadas | 217 |
| Receita total | **R$ 165.409,20** |
| Pedidos concluídos | 175 |
| Ticket médio | R$ 945,20 |
| Clientes únicos | 68 |
| Taxa de cancelamento | 10,60% |
| Receita média por cliente | R$ 2.432,49 |

A receita mensal também foi calculada pelo Python. **Fevereiro de 2025** teve a maior receita, com **R$ 20.381,90**, enquanto **janeiro** teve a menor, com **R$ 6.306,90**. A soma dos 12 meses foi **R$ 165.409,20**, igual ao total mostrado no painel.

## Como funciona o chat

Conectei a aplicação ao **OpenRouter**, usando o modelo configurado em `OPENROUTER_MODEL` (por padrão, `openrouter/free`). Em vez de pedir para a IA calcular os números, descrevi funções Python que ela pode escolher conforme a pergunta.

| Ferramenta | O que consulta |
|---|---|
| `consultar_resumo` | Receita total, pedidos, ticket médio, clientes, cancelamento e receita média por cliente |
| `consultar_receita_mensal` | Receita dos pedidos concluídos, agrupada por mês |
| `consultar_top_cidades` | Cinco cidades com maior receita |

As ferramentas aceitam o parâmetro opcional `categoria`, para consultar uma categoria específica.

### Teste 1: receita total

Perguntei: **“Qual foi a receita total das vendas concluídas?”**

A IA chamou a função `consultar_resumo` e respondeu **R$ 165.409,20**, o mesmo valor exibido no painel.

![Chat consultando a receita total](prints/chat_receita.png)

### Teste 2: receita mensal

Também perguntei: **“Como ficou a receita de vendas mês a mês?”**

Dessa vez, a IA chamou `consultar_receita_mensal`, que retornou os valores dos 12 meses de 2025. Conferi que a soma corresponde à receita total do painel.

![Chat consultando a receita mensal](prints/chat_mensal.png)

Esses testes me ajudaram a entender melhor o conceito de *tool calling*: a IA decide qual função usar, mas os números são calculados pelo código.

## O que acrescentei ao desafio

Escolhi duas melhorias para praticar um pouco mais:

- **Receita média por cliente:** dividi a receita dos pedidos concluídos pelo número de clientes únicos desses pedidos. É diferente do ticket médio, que considera os pedidos.
- **Ranking de cidades:** adicionei um gráfico das cinco cidades com maior receita.

Também incluí uma opção de conferir no chat o resultado bruto da ferramenta chamada, para comparar os números com o painel.

## Tecnologias utilizadas

- Python e pandas
- Streamlit
- Plotly
- OpenRouter
- Requests e python-dotenv
- Pytest para testes das funções de cálculo

## Como executar

1. Baixe este repositório e abra a pasta do projeto no terminal.
2. Instale as dependências:

   ```bash
   py -m pip install -r requirements.txt
   ```

3. Copie `.env.example` para `.env` e coloque **sua própria chave do OpenRouter**:

   ```env
   OPENROUTER_API_KEY=COLE_SUA_CHAVE_AQUI
   OPENROUTER_MODEL=openrouter/free
   ```

4. Coloque o arquivo `sales.csv` na pasta `data/`, caso não esteja incluído, ou envie o CSV pela barra lateral do app.
5. Inicie a aplicação:

   ```bash
   py -m streamlit run app.py
   ```

6. Abra `http://localhost:8501` no navegador.

**Atenção:** o arquivo `.env` contém uma chave privada e **não deve ser publicado no GitHub**. O `.gitignore` já está configurado para ignorá-lo. Apenas `.env.example`, sem credenciais, deve ser versionado.

Se o modelo gratuito estiver indisponível ou não oferecer suporte às ferramentas em uma solicitação, o chat poderá falhar. Nesse caso, é necessário conferir a disponibilidade do modelo no OpenRouter.

## Estrutura do projeto

- `app.py`: interface do painel e do chat.
- `metrics.py`: limpeza dos dados e cálculo dos indicadores.
- `chat_tools.py`: descrição e execução das ferramentas e integração com o OpenRouter.
- `data/sales.csv`: base demonstrativa usada no projeto, quando incluída no repositório.
- `data/sales_clean.csv`: arquivo limpo gerado localmente durante a execução.
- `prints/painel.png`, `prints/chat_receita.png` e `prints/chat_mensal.png`: evidências de execução.
- `requirements.txt`: bibliotecas necessárias.
- `.env.example`: modelo de configuração sem chave.
- `.gitignore`: arquivos que não devem ser enviados.
- `tests/test_metrics.py`: testes das funções de cálculo.

## O que aprendi

Esse projeto me ajudou a perceber que o painel e o chat podem compartilhar as mesmas funções de cálculo. Assim, fica mais fácil comparar os resultados e identificar inconsistências. Também aprendi que é importante testar a ferramenta escolhida pela IA, e não olhar apenas a resposta escrita.

Como próximos passos, gostaria de testar mais perguntas por categoria e melhorar o tratamento de dados para diferentes planilhas.

---

*Projeto desenvolvido para estudo e portfólio no desafio da DIO, utilizando uma base fictícia demonstrativa.*
