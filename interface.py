import streamlit as st
import json
import pandas as pd
from google import genai
from google.genai import types

# Configuração da página
st.set_page_config(page_title="Triagem Inteligente de Chamados", page_icon="🤖", layout="wide")

# BUSCA A CHAVE DE FORMA SEGURA:
# Tenta pegar dos segredos do Streamlit Cloud, senão tenta das variáveis de ambiente do sistema
API_KEY = None
if "GEMINI_API_KEY" in st.secrets:
    API_KEY = st.secrets["GEMINI_API_KEY"]
else:
    API_KEY = os.environ.get("GEMINI_API_KEY", "SUA_CHAVE_AQUI")
    
def triar_chamado(cliente, mensagem):
    client = genai.Client(api_key=API_KEY)
    
    prompt = f"Cliente: {cliente}\nMensagem: {mensagem}"
    
    config = types.GenerateContentConfig(
        system_instruction=(
            "Você é um sistema de triagem de suporte. Analise a mensagem e responda "
            "EXATAMENTE em formato JSON com as chaves: "
            "'prioridade' ('ALTA', 'MÉDIA' ou 'BAIXA'), "
            "'categoria' e 'sugestao_resposta'."
        ),
        response_mime_type="application/json"
    )

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
        config=config
    )
    
    return json.loads(response.text)

# --- CABEÇALHO ---
st.title("🤖 Painel de Triagem com Inteligência Artificial")
st.write("Processe chamados individuais ou envie uma planilha inteira para triagem automática.")

# Criando abas para organizar o aplicativo
aba_individual, aba_lote = st.tabs(["📝 Análise Individual", "📁 Processamento em Lote (CSV)"])

# --- ABA 1: ANÁLISE INDIVIDUAL ---
with aba_individual:
    col1, col2 = st.columns([1, 1])

    with col1:
        nome_cliente = st.text_input("Nome do Cliente:", placeholder="Ex: Maria Silva")
        mensagem_cliente = st.text_area("Mensagem / Reclamação:", placeholder="Digite a mensagem...", height=150)
        botao_processar = st.button("Analisar Chamado", type="primary", use_container_width=True)

    with col2:
        st.subheader("Resultado")
        if botao_processar:
            if not nome_cliente or not mensagem_cliente:
                st.warning("Preencha o nome e a mensagem.")
            else:
                with st.spinner("Processando com IA..."):
                    resultado = triar_chamado(nome_cliente, mensagem_cliente)
                    
                    if resultado['prioridade'] == "ALTA":
                        st.error(f"🚨 **PRIORIDADE ALTA**")
                    elif resultado['prioridade'] == "MÉDIA":
                        st.warning(f"⚠️ **PRIORIDADE MÉDIA**")
                    else:
                        st.success(f"✅ **PRIORIDADE BAIXA**")
                    
                    st.markdown(f"**Categoria:** `{resultado['categoria']}`")
                    st.markdown("**Sugestão de Resposta:**")
                    st.info(resultado['sugestao_resposta'])

# --- ABA 2: PROCESSAMENTO EM LOTE ---
with aba_lote:
    st.subheader("Envie seu arquivo CSV")
    st.write("O arquivo precisa conter as colunas: `cliente` e `mensagem`.")

    arquivo_enviado = st.file_uploader("Escolha um arquivo CSV", type=["csv"])

    if arquivo_enviado is not None:
        # Lê o CSV enviado direto para uma tabela Pandas (DataFrame)
        df = pd.read_csv(arquivo_enviado)
        
        st.write("---")
        st.write("### Prévia do Arquivo Enviado:")
        st.dataframe(df.head(), use_container_width=True)

        if st.button("🚀 Processar Todos os Chamados com IA", type="primary"):
            prioridades = []
            categorias = []
            respostas = []
            status_acoes = []

            # Barra de progresso visual
            barra_progresso = st.progress(0)
            total_linhas = len(df)

            for index, row in df.iterrows():
                # Chamada da IA para cada linha
                res = triar_chamado(row['cliente'], row['mensagem'])
                
                prioridades.append(res['prioridade'])
                categorias.append(res['categoria'])
                respostas.append(res['sugestao_resposta'])
                status_acoes.append("ALERTAR SUPORTE" if res['prioridade'] == "ALTA" else "FILA PADRÃO")

                # Atualiza a barra de progresso
                barra_progresso.progress((index + 1) / total_linhas)

            # Adiciona as novas colunas geradas pela IA na tabela
            df['prioridade'] = prioridades
            df['categoria'] = categorias
            df['sugestao_resposta'] = respostas
            df['status_acao'] = status_acoes

            st.success("✅ Processamento concluído com sucesso!")
            st.write("### Relatório Final Processado:")
            st.dataframe(df, use_container_width=True)

            # Botão para baixar o arquivo CSV final tratado
            csv_convertido = df.to_csv(index=False).encode('utf-8')
            st.download_button(
                label="📥 Baixar Relatório Processado (CSV)",
                data=csv_convertido,
                file_name="relatorio_triado_ia.csv",
                mime="text/csv",
                type="secondary"
            )