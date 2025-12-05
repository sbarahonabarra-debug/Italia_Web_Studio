import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px

# =====================================================================
# CONFIGURACIÓN GENERAL
# =====================================================================
st.set_page_config(
    page_title="Restaurantes Barrio Italia — Dashboard PRO V3",
    layout="wide",
    initial_sidebar_state="expanded",
)


# =====================================================================
# LOAD DATA — Totalmente compatible con el SCRAPER PRO V3 FINAL
# =====================================================================
@st.cache_data
def load_data():
    df = pd.read_csv("restaurantes_barrio_italia_PRO_v3.csv")

    # Normalizar columnas que vienen como strings vacíos
    cols = [
        "website_google",
        "origen_web",
        "motivo_descartado",
        "instagram",
        "facebook",
        "categoria"
    ]

    for c in cols:
        if c in df.columns:
            df[c] = df[c].replace(["", " ", "nan", "None"], np.nan)

    # Tipos numéricos
    df["rating"] = pd.to_numeric(df["rating"], errors="coerce")
    df["reviews"] = pd.to_numeric(df["reviews"], errors="coerce")

    # Categoría limpia
    df["categoria"] = df["categoria"].fillna("Sin categoría")

    # Estado web ya viene desde el SCRAPER V3
    df["estado_web"] = df["estado_web"].fillna("NO TIENE WEB")

    return df


df = load_data()

st.title("🍽️ Dashboard PRO V3 — Restaurantes Barrio Italia")


# =====================================================================
# TABS
# =====================================================================
tabs = st.tabs([
    "📊 Vista General",
    "🔎 Filtros y Exploración",
    "🔥 Oportunidades (Ranking Comercial)",
    "📈 Análisis por Categoría",
])


# =====================================================================
# TAB 1 — VISTA GENERAL
# =====================================================================
with tabs[0]:

    st.header("📊 Resumen General")

    total = len(df)
    con_web = sum(df["estado_web"] == "TIENE WEB OFICIAL")
    solo_redes = sum(df["estado_web"] == "SOLO REDES")
    sin_web = sum(df["estado_web"] == "NO TIENE WEB")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Locales Totales", total)
    c2.metric("Con Web Oficial", con_web)
    c3.metric("Solo Redes Sociales", solo_redes)
    c4.metric("Sin Página Web", sin_web)

    st.divider()

    # --- Histograma de Ratings ---
    st.subheader("Distribución de Ratings")

    fig_hist = px.histogram(
        df,
        x="rating",
        nbins=20,
        title="Histograma de Ratings",
        labels={"rating": "Rating"},
        color_discrete_sequence=["#4a90e2"],
    )
    fig_hist.update_layout(height=400, bargap=0.05)
    st.plotly_chart(fig_hist, use_container_width=True)

    st.subheader("Categorías más frecuentes")
    
    cat_counts = (
        df["categoria"]
        .value_counts()
        .reset_index()
        .rename(columns={"index": "categoria", "categoria": "cantidad"})
        )

# Asegurar consistencia de columnas
    cat_counts.columns = ["categoria", "cantidad"]

    fig_cat = px.bar(
        cat_counts.head(20),
        x="categoria",
        y="cantidad",
        color="cantidad",
        color_continuous_scale="Blues",
        title="Top 20 categorías más presentes",
        )

    fig_cat.update_layout(xaxis_tickangle=45, height=450)
    st.plotly_chart(fig_cat, use_container_width=True)



# =====================================================================
# TAB 2 — FILTROS Y EXPLORACIÓN
# =====================================================================
with tabs[1]:

    st.header("🔎 Exploración Interactiva")

    col1, col2 = st.columns(2)

    categorias = ["Todas"] + sorted(df["categoria"].unique())
    categoria_filtro = col1.selectbox("Filtrar por categoría", categorias)

    estado_filtro = col2.selectbox(
        "Estado Web",
        ["Todos", "TIENE WEB OFICIAL", "SOLO REDES", "NO TIENE WEB"]
    )

    rating_min = st.slider("Rating mínimo", 0.0, 5.0, 0.0, 0.1)

    df_f = df.copy()

    if categoria_filtro != "Todas":
        df_f = df_f[df_f["categoria"] == categoria_filtro]

    if estado_filtro != "Todos":
        df_f = df_f[df_f["estado_web"] == estado_filtro]

    df_f = df_f[df_f["rating"] >= rating_min]

    st.write(f"Coincidencias encontradas: {len(df_f)}")

    st.dataframe(df_f, use_container_width=True, height=620)



# =====================================================================
# TAB 3 — OPORTUNIDADES COMERCIALES
# =====================================================================
with tabs[2]:

    st.header("🔥 Oportunidades Comerciales (Ranking para Contactar)")

    st.write("""
    ### ¿Cómo se define una oportunidad?
    - **NO TIENE WEB** → prioridad máxima  
    - **SOLO REDES** → oportunidad clara para upsell  
    - Ordenado por:
        - ⭐ **Rating**
        - 💬 **Cantidad de reseñas**
    """)

    oportunidades = df[df["estado_web"].isin(["NO TIENE WEB", "SOLO REDES"])]

    oportunidades = oportunidades.sort_values(
        by=["estado_web", "rating", "reviews"],
        ascending=[True, False, False]  # primero no web, mejor rating, más reviews
    )

    st.dataframe(oportunidades, use_container_width=True, height=650)



# =====================================================================
# TAB 4 — ANÁLISIS POR CATEGORÍA
# =====================================================================
with tabs[3]:

    st.header("📈 Análisis por Categoría")

    df_cat = (
        df.groupby("categoria")
        .agg(
            cantidad=("nombre", "count"),
            rating_prom=("rating", "mean"),
        )
        .reset_index()
    )

    fig1 = px.bar(
        df_cat,
        x="categoria",
        y="cantidad",
        title="Cantidad de locales por categoría",
        color="cantidad",
        color_continuous_scale="Blues",
    )
    fig1.update_layout(xaxis_tickangle=45, height=500)
    st.plotly_chart(fig1, use_container_width=True)

    fig2 = px.bar(
        df_cat,
        x="categoria",
        y="rating_prom",
        title="Rating promedio por categoría",
        color="rating_prom",
        color_continuous_scale="Viridis",
    )
    fig2.update_layout(xaxis_tickangle=45, height=500)
    st.plotly_chart(fig2, use_container_width=True)
