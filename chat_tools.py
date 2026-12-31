"""Chamada de ferramentas: o modelo escolhe; o Python executa."""
import json
import requests
from metrics import filtrar, resumo, receita_mensal, top_cidades

DEFINICOES = [
    ('consultar_resumo', 'Responde receita total, pedidos concluídos, ticket médio, clientes únicos, taxa de cancelamento e receita média por cliente. Use quando a pergunta pedir indicadores gerais ou de uma categoria.'),
    ('consultar_receita_mensal', 'Responde a receita mês a mês de pedidos concluídos. Use para perguntas sobre evolução mensal, meses e sazonalidade.'),
    ('consultar_top_cidades', 'Responde quais são as cinco cidades com maior receita de pedidos concluídos.'),
]
TOOLS = [{'type':'function','function':{'name':nome,'description':descricao,
          'parameters':{'type':'object','properties':{'categoria':{'type':'string','description':'Nome exato da categoria, se o usuário pedir filtro. Caso contrário, omita.'}},'additionalProperties':False}}}
         for nome, descricao in DEFINICOES]

def executar(nome, args, df):
    if nome not in dict(DEFINICOES): raise ValueError('Ferramenta não autorizada.')
    categoria = args.get('categoria')
    categorias = set(df['categoria'].astype(str).unique())
    if categoria and categoria not in categorias:
        raise ValueError('Categoria desconhecida. Disponíveis: ' + ', '.join(sorted(categorias)))
    dados = filtrar(df, categoria)
    if nome == 'consultar_resumo': return resumo(dados)
    if nome == 'consultar_receita_mensal': return receita_mensal(dados).round(2).to_dict('records')
    return top_cidades(dados).round(2).to_dict('records')

def responder(pergunta, df, chave, modelo='openrouter/free'):
    if not chave: raise ValueError('Configure OPENROUTER_API_KEY no arquivo .env.')
    system = ('Você é o Data Pilot. Responda em português simples. Para qualquer pergunta sobre números, '
              'você DEVE chamar a ferramenta apropriada. Nunca invente números ou calcule valores por conta própria. '
              'Use somente os resultados das ferramentas. Se faltar informação, diga isso. '
              'Não invente outras categorias nem resultados.')
    messages = [{'role':'system','content':system},{'role':'user','content':pergunta}]
    headers = {'Authorization':f'Bearer {chave}', 'Content-Type':'application/json'}
    historico = []
    for _ in range(3):
        r = requests.post('https://openrouter.ai/api/v1/chat/completions',
                          headers=headers,json={'model':modelo,'messages':messages,'tools':TOOLS,'tool_choice':'auto'},timeout=60)
        r.raise_for_status()
        payload = r.json()
        if not payload.get('choices'): raise RuntimeError('O provedor não retornou resposta.')
        msg = payload['choices'][0]['message']
        calls = msg.get('tool_calls') or []
        if not calls:
            if not historico:
                return 'Não consegui obter uma consulta confiável aos dados. Tente reformular sua pergunta.', historico
            return (msg.get('content') or 'Consulta concluída. Veja os valores calculados abaixo.'), historico
        messages.append(msg)
        for call in calls:
            nome = call['function']['name']
            try:
                args = json.loads(call['function'].get('arguments') or '{}')
                if not isinstance(args,dict): raise ValueError('Parâmetros inválidos')
                resultado = executar(nome,args,df)
            except (ValueError,KeyError,TypeError,json.JSONDecodeError) as e:
                resultado = {'erro':str(e)}
            historico.append({'ferramenta':nome,'parametros':args if isinstance(args,dict) else {},'resultado':resultado})
            messages.append({'role':'tool','tool_call_id':call['id'],'content':json.dumps(resultado,ensure_ascii=False)})
    return 'Limite de chamadas atingido. Confira os resultados das ferramentas abaixo.', historico
