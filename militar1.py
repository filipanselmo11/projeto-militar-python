import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import plotly.express as px
import seaborn as sns
import pydeck as pdk

st.set_page_config(
    page_title='Dashboard Militares CITHA',
    layout='wide'
)

st.title('Dashboard de Militares')

@st.cache_data
def carregar_dados(url):
    return pd.read_excel(url)

dados = carregar_dados('militares_dataset_completo.xlsx')

st.sidebar.header('Filtros')
# st.subheader('Tabela de dados')
# st.dataframe(df)

#Filtro por estado
estados = sorted(dados['Estado de Origem'].unique())
estado_sel = st.sidebar.multiselect('Estado de Origem', estados, default=estados)

#Filtro por TIPO DE MILITAR
tipos_militares = sorted(dados['Tipo_Militar'].unique())
tipo_sel = st.sidebar.multiselect('Tipos de Militar', tipos_militares, default=tipos_militares)

#Filtro por Posto de Graduacao
posto_graduacao = sorted(dados['Posto_Graduacao'].unique())
posto_sel = st.sidebar.multiselect('Postos de Graduação', posto_graduacao, default=posto_graduacao)

#Filtro por idade
idade_min = int(dados['Idade'].min())
idade_max = int(dados['Idade'].max())

idade_range = st.sidebar.slider('Faixa Etária', idade_min, idade_max, (idade_min, idade_max))

#Aplicando Filtros
df = dados.copy()
df = df[df['Estado de Origem'].isin(estado_sel)] # Estado Origem
df = df[df['Tipo_Militar'].isin(tipo_sel)] #Tipo Militar
df = df[(df['Idade'] >= idade_range[0]) & (df['Idade'] <= idade_range[1])]
df = df[df['Posto_Graduacao'].isin(posto_sel)]

st.sidebar.markdown(f"**Total de Registros filtrados:** {len(df)}")

#ABAS
tab1, tab2, tab3, tab4 = st.tabs(
    ["Mapas", "Visão Geral", "Gráficos", "Análise Salarial"]
)

with tab1:
    st.subheader("Mapas Interativos")
    
    st.markdown("(#### 1) Mapa por Estado de Origem(lat_estado_origem, lon_estado_origem)")
    if {"lat_estado_origem", "lon_estado_origem"}.issubset(df.columns):
        df_estado_origem = df[["lat_estado_origem", "lon_estado_origem"]].rename(
            columns={"lat_estado_origem": "lat", "lon_estado_origem": "lon"}
        ).dropna()
        st.map(df_estado_origem)
    else:
        st.info("Adicione as colunas 'lat_estado_origem' e 'lon_estado_origem' a este mapa.")
        
    st.markdown("(#### 2) Mapa por Local de Serviço(lat_local_servico, lon_local_servico)")
    if {"lat_local_servico", "lon_local_servico"}.issubset(df.columns):
        df_local_servico = df[["lat_local_servico", "lon_local_servico"]].rename(
            columns={"lat_local_servico": "lat", "lon_local_servico": "lon"}
        ).dropna()
        st.map(df_local_servico)
    else:
        st.info("Adicione as colunas 'lat_estado_servico' e 'lon_estado_servico' a este mapa.")
        
    st.markdown("(### 3) Mapa 3D - Local de Serviço")
    if {"lat_local_servico", "lon_local_servico"}.issubset(df.columns):
        df_local_servico_3d = df[["lat_local_servico", "lon_local_servico", "Local de Serviço"]].rename(
            columns={"lat_local_servico": "lat", "lon_local_servico": "lon", "Local de Serviço": "label"}
        ).dropna()
        
        view_state = pdk.ViewState(
            latitude=df_local_servico_3d["lat"].mean(),
            longitude=df_local_servico_3d["lon"].mean(),
            zoom=4,
            pitch=0
        )
        
        layer = pdk.Layer(
            "ScatterplotLayer",
            data=df_local_servico_3d,
            get_position="[lon, lat]",
            get_radius=20000,
            get_color=[0, 100, 200, 200],
            pickable=True,
        )
        
        deck = pdk.Deck(
            map_style="light",
            initial_view_state=view_state,
            layers=[layer],
            tooltip={"text": "{label}"}
        )
        
        st.pydeck_chart(deck)
        
    else:
        st.info("Adicione as colunas 'lat_estado_servico' e 'lon_estado_servico' a este mapa.")
    
    st.markdown("Mapas das Bases da Cabeça do Cachorro")
    required_base_cols = {
        "Base_Cabeca_Cachorro",
        "lat_base_militar",
        "lon_base_militar"
    }
    
    if required_base_cols.issubset(df.columns):
        bases_group = (
            df[["Base_Cabeca_Cachorro", "lat_base_militar", "lon_base_militar"]]
            .dropna(subset=["lat_base_militar", "lon_base_militar"])
            .groupby(["Base_Cabeca_Cachorro", "lat_base_militar", "lon_base_militar"])
            .size()
            .reset_index(name="count")
        )
        
        max_count = bases_group["count"].max() if not bases_group.empty else 1
        
        def color_from_count(c, maxc):
            g = int(max(0, min(200, (1 - (c / maxc)) * 200)))
            return [255, g, 100, 180]
        
        bases_group['color'] = bases_group['count'].apply(lambda c: color_from_count(c, max_count))
        
        bases_group['elevation'] = bases_group['count']
        
        st.markdown("Mapa de Calor (Heatmap) — densidade de militares por localização")
        heatmap_layer = pdk.Layer(
            "HeatmapLayer",
            data=bases_group.to_dict(orient='records'),
            get_position='[lon_base_militar, lat_base_militar]',
            get_weight="count",
            radiusPixels=60,
        )
        
        view_state = pdk.ViewState(
            latitude=bases_group["lat_base_militar"].mean(),
            longitude=bases_group["lon_base_militar"].mean(),
            zoom=6,
            pitch=0
        )
        
        heatdeck = pdk.Deck(layers=[heatmap_layer], initial_view_state=view_state, map_style="light")
        st.pydeck_chart(heatdeck)
        
        st.markdown("Mapa 3D de Colunas — número de militares por base (altura das colunas)")
        
        column_layer = pdk.Layer(
            "ColumnLayer",
            data=bases_group.to_dict(orient='records'),
            get_position='[lon_base_militar, lat_base_militar]',
            get_elevation="count",
            elevation_scale=400,          
            radius=2000,                  
            get_fill_color="color",
            pickable=True,
            auto_highlight=True,
        )
        
        view_state_3d = pdk.ViewState(
            latitude=bases_group["lat_base_militar"].mean(),
            longitude=bases_group["lon_base_militar"].mean(),
            zoom=6,
            pitch=45,
        )
        
        deck3d = pdk.Deck(
            layers=[column_layer],
            initial_view_state=view_state_3d,
            map_style="light",
            tooltip={"text": "{Base_Cabeca_Cachorro}\nCount: {count}"}
        )
        st.pydeck_chart(deck3d)
        
        st.markdown("Resumo: quantidade de militares por base")
        st.dataframe(bases_group.sort_values("count", ascending=False).reset_index(drop=True))
        
with tab2:
    st.subheader("Visão Geral do Dataset (com filtro aplicado)")

    col1, col2, col3, col4 = st.columns(4)

    # Métricas básicas
    col1.metric("Quantidade de Militares", len(df))
    col2.metric("Idade Média", f"{df['Idade'].mean():.1f} anos")

    # Descobre a primeira coluna salarial existente (se houver)
    col_salarial = None
    for col_sal in ['Salario_Mar', 'Salario_Abr', 'Salario_Ago']:
        if col_sal in df.columns:
            col_salarial = col_sal
            break

    # Exibe a média salarial ou N/D
    if col_salarial is not None:
        media_sal = df[col_salarial].mean()  # skipna=True por padrão
        col3.metric(f"Média ({col_salarial})", f"R$ {media_sal:,.2f}")
    else:
        col3.metric("Média Salarial", "N/D")

    # Posto mais comum
    if "Posto_Graduacao" in df.columns:
        posto_top = df["Posto_Graduacao"].value_counts().idxmax()
        col4.metric("Posto mais comum", posto_top)
    else:
        col4.metric("Posto mais comum", "N/D")

    # Tabela de dados (após filtros)
    st.markdown("### Tabela de dados (após filtro)")
    st.dataframe(df)

        
        
    with tab3:
        st.subheader("Gráficos Explorados")
        
        gcol1, gcol2, gcol3, gcol4 = st.columns(4)
        
        with gcol1:
            st.markdown("Quantidade por Tipo de Militar")
            fig, ax = plt.subplots(figsize=(6, 4))
            sns.countplot(data=df, x="Tipo_Militar", ax=ax, palette="Set2")
            ax.set_xlabel("Tipo Militar")
            ax.set_ylabel("Quantidade")
            plt.xticks(rotation=30)
            st.pyplot(fig)
            
        with gcol2:
            if "Tipo_Sanguineo" in df.columns:
                st.markdown("Distribuição de Tipos Sanguineos")
                fig, ax = plt.subplots(figsize=(5,5))
                df["Tipo_Sanguineo"].value_counts().plot.pie(
                    autopct="%1.1f%%",
                    colors=plt.cm.Set3.colors,
                    ax=ax
                )
                ax.set_ylabel("")
                ax.set_title("Tipos Sanguineos")
                st.pyplot(fig)
                
        with gcol3:
            st.markdown("Distribuição de Idades")
            fig, ax = plt.subplots(figsize=(8,4))
            sns.histplot(
                df['Idade'],
                bins=10,
                kde=True,
                color="skyblue",
                ax=ax
            )
            ax.set_xlabel("Idade")
            ax.set_ylabel("Frequência")
            st.pyplot(fig)
            
            
    with tab4:
        st.subheader("Análise Salarial dos Militares")
        
        col_sal1, col_sal2 = st.columns(2)
        
        coluna_meses = [
            c for c in ['Salario_Mar', 'Salario_Abr', 'Salario_Mai', 'Salario_Jun', 'Salario_Jul', 'Salario_Ago']
        ]
        
        if coluna_meses:
            medias = df[coluna_meses].mean()
            df_medias = pd.DataFrame({
                'Mês': medias.index,
                'Média': medias.values
            })
            
            with col_sal1:
                st.markdown("Média Salarial por Mês")
                st.bar_chart(df_medias.set_index("Mês"))
            with col_sal2:
                st.markdown("Evolução Salarial Média")
                fig, ax = plt.subplots(figsize=(6,4))
                ax.plot(df_medias['Mês'], df_medias['Média'], marker='o')
                ax.set_xlabel("Mês")
                ax.set_ylabel("Salário Médio")
                st.pyplot(fig)
            
            st.markdown("Tabela de Salários (Mês a Mês)")
            st.dataframe(df[coluna_meses].head(20))
            
        
            
            