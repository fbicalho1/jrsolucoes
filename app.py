import streamlit as st
import pandas as pd
import plotly.express as px

# Configuração da página
st.set_page_config(page_title="Fechamento Mensal - Rastreadores", layout="wide")

st.title("📊 Dashboard de Fechamento Mensal")
st.markdown("Gerenciamento de serviços de instalações de equipamento rastreador (Atualização em Tempo Real)")

# ID da sua planilha extraído do link fornecido
SHEET_ID = '1fgE0XXJzluaeTF58vXxSqTHvY0fU3nd8xJj4effhK4k'
# Link direto para baixar o CSV da planilha
CSV_URL = f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/export?format=csv"

# Função para carregar dados direto do Google Sheets (Atualiza a cada 60 segundos)
@st.cache_data(ttl=60)
def load_data():
    # Lê os dados diretamente da URL pública do Google Sheets
    df = pd.read_csv(CSV_URL)
    
    # Padronizar o nome das colunas
    df.columns = df.columns.str.strip().str.upper()
    
    # Tratar a coluna VALOR
    if 'VALOR' in df.columns:
        df['VALOR'] = df['VALOR'].astype(str).str.replace('R\$', '', regex=True)
        df['VALOR'] = df['VALOR'].str.replace('.', '', regex=False)
        df['VALOR'] = df['VALOR'].str.replace(',', '.', regex=False)
        df['VALOR'] = pd.to_numeric(df['VALOR'], errors='coerce').fillna(0)
    
    # Tratar a coluna TIPO DE SERVIÇO
    if 'TIPO DE SERVIÇO' in df.columns:
        df['TIPO DE SERVIÇO'] = df['TIPO DE SERVIÇO'].astype(str).str.upper().str.strip()
        
    return df

try:
    with st.spinner('Carregando dados do Google Sheets...'):
        df = load_data()
    
    # --- Barra Lateral (Filtros) ---
    st.sidebar.header("Filtros")
    
    # Filtro de Empresa
    if 'EMPRESA' in df.columns:
        empresas = sorted(df['EMPRESA'].dropna().unique().tolist())
        empresa_selecionada = st.sidebar.multiselect("Selecione a Empresa", empresas, default=empresas)
    else:
        empresa_selecionada = []

    # Filtro de Tipo de Serviço
    if 'TIPO DE SERVIÇO' in df.columns:
        servicos = sorted(df['TIPO DE SERVIÇO'].dropna().unique().tolist())
        servico_selecionado = st.sidebar.multiselect("Selecione o Tipo de Serviço", servicos, default=servicos)
    else:
        servico_selecionado = []

    # Aplicar filtros
    if 'EMPRESA' in df.columns and 'TIPO DE SERVIÇO' in df.columns:
        df_filtrado = df[
            (df['EMPRESA'].isin(empresa_selecionada)) & 
            (df['TIPO DE SERVIÇO'].isin(servico_selecionado))
        ]
    else:
        df_filtrado = df
    
    # --- KPIs ---
    st.markdown("### 📈 Resumo Geral")
    col1, col2, col3, col4 = st.columns(4)
    
    faturamento_total = df_filtrado['VALOR'].sum() if 'VALOR' in df_filtrado.columns else 0
    total_servicos = len(df_filtrado)
    empresas_atendidas = df_filtrado['EMPRESA'].nunique() if 'EMPRESA' in df_filtrado.columns else 0
    cidades_atendidas = df_filtrado['CIDADE'].nunique() if 'CIDADE' in df_filtrado.columns else 0
    
    col1.metric("Faturamento Total", f"R$ {faturamento_total:,.2f}".replace(',', 'X').replace('.', ',').replace('X', '.'))
    col2.metric("Total de Serviços", total_servicos)
    col3.metric("Empresas Atendidas", empresas_atendidas)
    col4.metric("Cidades Atendidas", cidades_atendidas)
    
    st.divider()
    
    # --- Gráficos ---
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("#### Faturamento por Empresa")
        if 'EMPRESA' in df_filtrado.columns and 'VALOR' in df_filtrado.columns:
            fat_empresa = df_filtrado.groupby('EMPRESA')['VALOR'].sum().reset_index()
            fat_empresa = fat_empresa.sort_values(by='VALOR', ascending=False)
            
            fig_empresa = px.bar(fat_empresa, x='EMPRESA', y='VALOR', text='VALOR', 
                                 labels={'VALOR': 'Faturamento (R$)', 'EMPRESA': 'Empresa'},
                                 color_discrete_sequence=['#1f77b4'])
            fig_empresa.update_traces(texttemplate='R$ %{text:.2f}', textposition='outside')
            st.plotly_chart(fig_empresa, use_container_width=True)
        
    with col2:
        st.markdown("#### Quantidade por Tipo de Serviço")
        if 'TIPO DE SERVIÇO' in df_filtrado.columns:
            qtd_servico = df_filtrado['TIPO DE SERVIÇO'].value_counts().reset_index()
            qtd_servico.columns = ['TIPO DE SERVIÇO', 'QUANTIDADE']
            
            fig_servico = px.pie(qtd_servico, values='QUANTIDADE', names='TIPO DE SERVIÇO', hole=0.4)
            st.plotly_chart(fig_servico, use_container_width=True)
        
    st.divider()
    
    # --- Tabela de Dados ---
    st.markdown("#### 📋 Dados Detalhados")
    df_display = df_filtrado.copy()
    if 'VALOR' in df_display.columns:
        df_display['VALOR'] = df_display['VALOR'].apply(lambda x: f"R$ {x:,.2f}".replace(',', 'X').replace('.', ',').replace('X', '.'))
    
    st.dataframe(df_display, use_container_width=True, hide_index=True)
    
    # Botão para forçar atualização manual, caso não queira esperar os 60 segundos
    if st.button("🔄 Atualizar Dados Agora"):
        load_data.clear()
        st.rerun()

except Exception as e:
    st.error(f"Ocorreu um erro ao ler a planilha: {e}")
    st.warning("Certifique-se de que a planilha possui as colunas EMPRESA, TIPO DE SERVIÇO, VALOR e CIDADE e que o link continua público.")
