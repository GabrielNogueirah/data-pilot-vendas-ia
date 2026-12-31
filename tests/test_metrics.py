"""Dados fictícios apenas para testar a lógica, não são vendas reais."""
import pandas as pd
from metrics import limpar, resumo, receita_mensal, top_cidades

def criar_base():
    return limpar(pd.DataFrame([
        {'pedido_id':'1','data':'01/01/2025','status':'Concluído','quantidade':2,'preco_unitario':10,'categoria':'A','cliente_id':'c1','cidade':'Osasco'},
        {'pedido_id':'2','data':'02/01/2025','status':'Cancelado','quantidade':1,'preco_unitario':40,'categoria':'B','cliente_id':'c2','cidade':'São Paulo'},
        {'pedido_id':'3','data':'01/02/2025','status':'Concluído','quantidade':1,'preco_unitario':30,'categoria':'A','cliente_id':'c1','cidade':'Osasco'},
    ]))

def test_resumo():
    m = resumo(criar_base())
    assert m['receita_total'] == 50
    assert m['pedidos_concluidos'] == 2
    assert m['ticket_medio'] == 25
    assert m['clientes_unicos'] == 1
    assert m['taxa_cancelamento_pct'] == 33.33
    assert m['receita_media_por_cliente'] == 50

def test_graficos():
    df = criar_base()
    assert receita_mensal(df)['receita'].tolist() == [20,30]
    assert top_cidades(df).iloc[0]['cidade'] == 'Osasco'
