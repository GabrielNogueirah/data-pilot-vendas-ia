"""Limpeza e métricas do Data Pilot. Nenhum valor é calculado pelo LLM."""
import io
import unicodedata
import pandas as pd

ALIASES = {
    'pedido_id': ['pedido_id', 'id_pedido', 'order_id', 'id', 'pedido'],
    'data': ['data', 'data_pedido', 'order_date', 'date'],
    'status': ['status', 'situacao', 'order_status'],
    'quantidade': ['quantidade', 'qtd', 'quantity'],
    'preco_unitario': ['preco_unitario', 'preco', 'unit_price', 'valor_unitario'],
    'valor_total': ['valor_total', 'total', 'receita', 'sales', 'total_amount'],
    'categoria': ['categoria', 'category'],
    'cliente_id': ['cliente_id', 'id_cliente', 'customer_id', 'cliente'],
    'cidade': ['cidade', 'city'],
}

def normalizar(s):
    s = unicodedata.normalize('NFKD', str(s)).encode('ascii', 'ignore').decode().lower()
    return '_'.join(s.strip().replace('-', ' ').split())

def numero(s):
    if pd.api.types.is_numeric_dtype(s):
        return pd.to_numeric(s, errors='coerce')
    v = s.astype(str).str.strip().str.replace('R$', '', regex=False).str.replace(' ', '', regex=False)
    # Reconhece tanto 1.234,56 quanto 1234.56
    v = v.map(lambda x: x.replace('.', '').replace(',', '.') if ',' in x else x)
    return pd.to_numeric(v, errors='coerce')

def limpar(df):
    df = df.copy()
    df.columns = [normalizar(c) for c in df.columns]
    ren = {}
    for destino, opcoes in ALIASES.items():
        if destino not in df.columns:
            achou = next((c for c in opcoes if c in df.columns), None)
            if achou: ren[achou] = destino
    df = df.rename(columns=ren)
    obrigatorias = {'pedido_id', 'data', 'status'}
    faltando = obrigatorias - set(df.columns)
    if faltando: raise ValueError('Colunas obrigatórias ausentes: ' + ', '.join(sorted(faltando)))
    if 'valor_total' not in df and not {'quantidade', 'preco_unitario'}.issubset(df.columns):
        raise ValueError('Informe valor_total OU quantidade e preco_unitario.')
    for coluna in ['categoria', 'cliente_id', 'cidade']:
        if coluna not in df: df[coluna] = 'Não informado'
    df['data'] = pd.to_datetime(df['data'], dayfirst=True, errors='coerce')
    df['status'] = df['status'].map(normalizar)
    concluido = {'concluido','concluida','completed','complete','entregue','finalizado','pago','paid'}
    cancelado = {'cancelado','cancelada','cancelled','canceled'}
    df['status'] = df['status'].map(lambda x: 'concluido' if x in concluido else ('cancelado' if x in cancelado else x))
    if 'valor_total' in df:
        df['receita'] = numero(df['valor_total'])
    else:
        df['receita'] = numero(df['quantidade']) * numero(df['preco_unitario'])
    df['pedido_id'] = df['pedido_id'].astype(str).str.strip()
    df = df.drop_duplicates().dropna(subset=['data','receita'])
    df = df[(df['pedido_id'] != '') & (df['receita'] >= 0)]
    # Cada linha pode ser um item do pedido. O número de pedidos é contado por ID único.
    return df.reset_index(drop=True)

def salvar_limpo(df, caminho):
    df.to_csv(caminho, sep=';', decimal=',', index=False, date_format='%Y-%m-%d')

def ler_limpo(caminho):
    return pd.read_csv(caminho, sep=';', decimal=',', parse_dates=['data'], dtype={'pedido_id':str, 'cliente_id':str})

def filtrar(df, categoria=None):
    if categoria and categoria != 'Todas':
        return df[df['categoria'].astype(str) == categoria]
    return df

def concluidos(df):
    return df[df['status'] == 'concluido']

def resumo(df):
    bons = concluidos(df)
    receita = float(bons['receita'].sum())
    pedidos = int(bons['pedido_id'].nunique())
    clientes = int(bons['cliente_id'].dropna().nunique())
    todos = int(df['pedido_id'].nunique())
    cancelados = int(df.loc[df['status'] == 'cancelado','pedido_id'].nunique())
    return {'receita_total':round(receita,2), 'pedidos_concluidos':pedidos,
            'ticket_medio':round(receita/pedidos,2) if pedidos else 0.0,
            'clientes_unicos':clientes, 'taxa_cancelamento_pct':round(100*cancelados/todos,2) if todos else 0.0,
            'receita_media_por_cliente':round(receita/clientes,2) if clientes else 0.0}

def receita_mensal(df):
    bons = concluidos(df).copy()
    if bons.empty: return pd.DataFrame(columns=['mes','receita'])
    bons['mes'] = bons['data'].dt.to_period('M').astype(str)
    return bons.groupby('mes',as_index=False)['receita'].sum().sort_values('mes')

def top_cidades(df):
    bons = concluidos(df)
    return bons.groupby('cidade',as_index=False)['receita'].sum().sort_values('receita',ascending=False).head(5)
