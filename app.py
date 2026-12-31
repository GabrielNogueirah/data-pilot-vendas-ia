"""Execute com: streamlit run app.py"""
import os
from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st
from dotenv import load_dotenv
from metrics import limpar, salvar_limpo, ler_limpo, filtrar, resumo, receita_mensal, top_cidades
from chat_tools import responder

load_dotenv()
st.set_page_config(page_title='Data Pilot',page_icon='📊',layout='wide')
st.title('📊 Data Pilot')
st.caption('Um painel para acompanhar as vendas e conversar com os dados.')

with st.sidebar:
    pagina = st.radio('Menu',['📈 Painel de vendas','💬 Converse com os dados'])
    arquivo = st.file_uploader('Envie sua planilha sales.csv',type=['csv'])
    st.caption('O app também procura data/sales.csv quando nenhum arquivo é enviado.')

@st.cache_data(show_spinner=False)
def preparar(conteudo):
    import io
    tentativas = [dict(sep=None,engine='python'),dict(sep=';'),dict(sep=',')]
    erros=[]
    for opts in tentativas:
        try:
            raw = pd.read_csv(io.BytesIO(conteudo),**opts)
            if len(raw.columns) < 3: continue
            return limpar(raw)
        except (ValueError,pd.errors.ParserError,UnicodeDecodeError) as e:
            erros.append(str(e))
    raise ValueError('Não consegui reconhecer as colunas do CSV. Verifique o formato e os nomes das colunas.')

conteudo = arquivo.getvalue() if arquivo is not None else (Path('data/sales.csv').read_bytes() if Path('data/sales.csv').exists() else None)
if conteudo is None:
    st.info('Para começar, envie um CSV de vendas na barra lateral ou coloque seu sales.csv na pasta data/.')
    st.markdown('**Colunas necessárias:** `pedido_id`, `data`, `status` e `valor_total` **ou** `quantidade` + `preco_unitario`. Para todos os recursos, inclua também `categoria`, `cliente_id` e `cidade`.')
    st.stop()
try:
    dados = preparar(conteudo)
except ValueError as e:
    st.error(str(e)); st.stop()
if dados.empty:
    st.warning('Nenhum registro válido encontrado.'); st.stop()
Path('data').mkdir(exist_ok=True)
salvar_limpo(dados,'data/sales_clean.csv')
dados = ler_limpo('data/sales_clean.csv')
st.sidebar.success(f'{len(dados):,} linhas válidas carregadas')

if pagina.startswith('📈'):
    st.subheader('Visão geral das vendas')
    categorias = ['Todas'] + sorted(dados['categoria'].dropna().astype(str).unique().tolist())
    categoria = st.selectbox('Filtrar por categoria',categorias)
    filtrados = filtrar(dados,categoria)
    m = resumo(filtrados)
    c1,c2,c3 = st.columns(3)
    c1.metric('Receita total',f"R$ {m['receita_total']:,.2f}")
    c2.metric('Pedidos concluídos',f"{m['pedidos_concluidos']:,}")
    c3.metric('Ticket médio',f"R$ {m['ticket_medio']:,.2f}")
    c4,c5,c6 = st.columns(3)
    c4.metric('Clientes únicos',m['clientes_unicos'])
    c5.metric('Taxa de cancelamento',f"{m['taxa_cancelamento_pct']:.2f}%")
    c6.metric('Receita média por cliente',f"R$ {m['receita_media_por_cliente']:,.2f}")
    mensal = receita_mensal(filtrados)
    st.subheader('Receita por mês')
    if mensal.empty: st.info('Sem pedidos concluídos para esse filtro.')
    else: st.plotly_chart(px.line(mensal,x='mes',y='receita',markers=True,labels={'mes':'Mês','receita':'Receita (R$)'}),use_container_width=True)
    cidades = top_cidades(filtrados)
    st.subheader('Cinco cidades com maior receita')
    if not cidades.empty:
        st.plotly_chart(px.bar(cidades,x='cidade',y='receita',labels={'cidade':'Cidade','receita':'Receita (R$)'}),use_container_width=True)
    st.caption('Receita, pedidos, ticket e clientes consideram somente pedidos concluídos. Cancelamento usa todos os pedidos únicos como denominador.')
else:
    st.subheader('Converse com os dados')
    st.caption('Exemplos: Qual é a receita total? Qual foi a receita por mês? Quais cidades venderam mais? Qual a receita média por cliente?')
    chave = os.getenv('OPENROUTER_API_KEY','')
    modelo = os.getenv('OPENROUTER_MODEL','openrouter/free')
    if not chave: st.warning('Crie seu .env com OPENROUTER_API_KEY para habilitar o chat.')
    if 'conversa' not in st.session_state: st.session_state.conversa=[]
    for item in st.session_state.conversa:
        with st.chat_message(item['role']): st.markdown(item['content'])
    pergunta = st.chat_input('Pergunte sobre suas vendas...',disabled=not bool(chave))
    if pergunta:
        st.session_state.conversa.append({'role':'user','content':pergunta})
        with st.chat_message('user'): st.write(pergunta)
        with st.chat_message('assistant'):
            try:
                resposta, consultas = responder(pergunta,dados,chave,modelo)
                st.write(resposta)
                if consultas:
                    with st.expander('🔎 Conferir os números calculados pelo Python'):
                        for consulta in consultas: st.json(consulta)
            except Exception as e:
                resposta = 'Não consegui consultar o modelo agora. Confira a chave, a disponibilidade do modelo e sua conexão.'
                st.error(resposta)
                st.caption(f'Detalhe técnico: {type(e).__name__}')
        st.session_state.conversa.append({'role':'assistant','content':resposta})
