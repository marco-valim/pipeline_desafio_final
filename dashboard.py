import streamlit as st
import pandas as pd
from sqlalchemy import create_engine, text
import os
from dotenv import load_dotenv
import plotly.express as px

# Carrega as variáveis de ambiente do arquivo .env
load_dotenv()

# --- Configuração da Página ---
st.set_page_config(
    page_title="Dashboard Auxílio Emergencial",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- Configuração do Banco de Dados ---
DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")
DB_HOST = "localhost" # Para rodar o Streamlit localmente, conectamos em localhost
DB_PORT = os.getenv("DB_PORT")
DB_NAME = os.getenv("DB_NAME")
DB_SCHEMA = os.getenv("DB_SCHEMA", "public_dbt_user") # Adiciona schema, com um padrão seguro

# --- Conexão e Carga de Dados ---
@st.cache_data(ttl=600)
def carregar_dados():
    if not DB_SCHEMA:
        st.error("A variável de ambiente DB_SCHEMA não está configurada no arquivo .env. O dashboard não pode carregar os dados.")
        return None

    try:
        conn_str = f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
        engine = create_engine(conn_str)

        with engine.connect() as connection:
            query = text(f'SELECT * FROM "{DB_SCHEMA}"."mart_pagamentos_por_municipio"')
            result = connection.execute(query)
            rows = result.fetchall()
            df = pd.DataFrame(rows, columns=result.keys())

        if not df.empty:
            # MUDANÇA AQUI: Converte para datetime e depois formata como string 'YYYY-MM-DD'
            df['mes_ano_dt'] = pd.to_datetime(df['mes_ano'], format='%Y%m').dt.strftime('%Y-%m-%d')
            
            # Converte colunas que podem vir como 'Decimal' do banco para numérico
            numeric_cols = ['valor_total_pago', 'total_beneficiarios', 'ticket_medio_pago']
            for col in numeric_cols:
                if col in df.columns:
                    df[col] = pd.to_numeric(df[col])
        return df
    except Exception as e:
        if "does not exist" in str(e).lower() or ("relation" in str(e) and "does not exist" in str(e)):
            st.error(f"Erro: A tabela 'mart_pagamentos_por_municipio' não foi encontrada no schema '{DB_SCHEMA}'. Verifique se o pipeline do Airflow/dbt foi executado com sucesso e se o schema no arquivo .env está correto.")
        else:
            st.error(f"Erro ao carregar os dados: {e}")
        return None

# --- Carregando os dados ---
df_original = carregar_dados()

# --- BARRA LATERAL DE FILTROS ---
st.sidebar.header("Filtros Dinâmicos")

# --- PÁGINA PRINCIPAL ---
st.title("📊 Dashboard de Análise - Auxílio Emergencial")
st.markdown("Este painel apresenta os dados processados pelo pipeline de dados com governança automatizada.")

if df_original is None or df_original.empty:
    st.warning("Não foi possível carregar os dados para exibir o dashboard.")
else:
    ufs_disponiveis = sorted(df_original['uf_sigla'].unique())
    uf_selecionada = st.sidebar.multiselect(
        "Selecione o Estado (UF):",
        options=ufs_disponiveis,
        default=ufs_disponiveis
    )

    if uf_selecionada:
        municipios_disponiveis = sorted(df_original[df_original['uf_sigla'].isin(uf_selecionada)]['municipio_nome'].unique())
        municipio_selecionado = st.sidebar.multiselect(
            "Selecione o Município:",
            options=municipios_disponiveis,
            default=[]
        )
    else:
        municipio_selecionado = []

    # --- Filtrando o DataFrame ---
    if not uf_selecionada:
        df_filtrado = df_original.copy()
    else:
        df_filtrado = df_original[df_original['uf_sigla'].isin(uf_selecionada)]
        if municipio_selecionado:
            df_filtrado = df_filtrado[df_filtrado['municipio_nome'].isin(municipio_selecionado)]

    if df_filtrado.empty:
        st.warning("Nenhum dado encontrado para os filtros selecionados.")
        st.stop()

    # --- KPIs ---
    total_pago = df_filtrado['valor_total_pago'].sum()
    total_beneficiarios = df_filtrado['total_beneficiarios'].sum()
    ticket_medio = total_pago / total_beneficiarios if total_beneficiarios > 0 else 0

    st.markdown("### Métricas Gerais")
    col1, col2, col3 = st.columns(3)
    col1.metric("Valor Total Pago", f"R$ {total_pago:,.2f}".replace(",", "."))
    col2.metric("Total de Beneficiários", f"{total_beneficiarios:,}".replace(",", "."))
    col3.metric("Ticket Médio", f"R$ {ticket_medio:,.2f}".replace(",", "."))
    
    st.markdown("---")

    # --- Gráficos em Colunas com PLOTLY ---
    col_graf1, col2 = st.columns(2)

    with col_graf1:
        st.subheader("Top 10 Municípios por Valor Pago")
        top_10_municipios = df_filtrado.groupby("municipio_nome")['valor_total_pago'].sum().nlargest(10).sort_values()
        fig_bar = px.bar(
            top_10_municipios,
            x=top_10_municipios.values,
            y=top_10_municipios.index,
            orientation='h',
            title='Top 10 Municípios',
            labels={'x': 'Valor Total Pago (R$)', 'y': 'Município'},
            text=top_10_municipios.values,
            template='plotly_white'
        )
        fig_bar.update_traces(texttemplate='R$ %{text:,.2s}', textposition='outside')
        fig_bar.update_layout(margin=dict(r=20)) 
        st.plotly_chart(fig_bar, use_container_width=True)

    with col2:
        st.subheader("Evolução Mensal do Valor Pago")
        # Para o gráfico de linha, precisamos converter a string de data de volta para datetime
        # para que o Plotly possa ordenar o eixo x corretamente.
        evolucao_mensal = df_filtrado.copy()
        evolucao_mensal['mes_ano_dt'] = pd.to_datetime(evolucao_mensal['mes_ano_dt'])
        evolucao_mensal = evolucao_mensal.groupby('mes_ano_dt')['valor_total_pago'].sum().reset_index()
        
        fig_line = px.line(
            evolucao_mensal,
            x='mes_ano_dt',
            y='valor_total_pago',
            title='Evolução do Valor Total Pago',
            labels={'mes_ano_dt': 'Mês', 'valor_total_pago': 'Valor Pago (R$)'},
            markers=True,
            template='plotly_white'
        )
        st.plotly_chart(fig_line, use_container_width=True)
        
    st.markdown("---")
    
    # O mapa já usava Plotly e continua ótimo
    st.subheader("Distribuição Geográfica do Valor Pago por Estado")
    dados_mapa = df_original.groupby('uf_sigla')['valor_total_pago'].sum().reset_index()
    fig_map = px.choropleth(
        dados_mapa,
        geojson="https://raw.githubusercontent.com/fititnt/gis-dataset-brasil/master/uf/geojson/uf.json",
        locations='uf_sigla',
        featureidkey="properties.sigla",
        color='valor_total_pago',
        color_continuous_scale="Viridis",
        scope="south america",
        hover_name='uf_sigla',
        labels={'valor_total_pago': 'Valor Total (R$)'}
    )
    fig_map.update_geos(fitbounds="locations", visible=False)
    st.plotly_chart(fig_map, use_container_width=True)
    
    st.subheader("Dados Detalhados")
    # Para exibição na tabela, podemos reformatar a data para o padrão brasileiro
    df_exibicao = df_filtrado.copy()
    df_exibicao['mes_ano_dt'] = pd.to_datetime(df_exibicao['mes_ano_dt']).dt.strftime('%d/%m/%Y')
    st.dataframe(df_exibicao)