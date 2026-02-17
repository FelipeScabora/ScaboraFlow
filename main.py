import streamlit as st
from utils import aplicar_estilo_investidor_10

# 1. Configuração da Página (DEVE ser a primeira coisa)
st.set_page_config(
    page_title="Scabora Flow 2.0",
    page_icon="🚀",
    layout="wide"
)

# 2. Aplicação do Estilo Visual Investidor 10
aplicar_estilo_investidor_10()

# 3. Conteúdo da Página
st.title("🚀 Scabora Flow 2.0")
st.subheader("Sistema Inteligente de Automação e Gestão de Vendas")

# Colunas para organizar o Layout
col1, col2 = st.columns([2, 1])

with col1:
    st.markdown(f"""
    Bem-vindo, **Felipe**! Este é o centro de comando da sua operação. 
    Aqui você gerencia sua base de leads com foco em performance e pontos.

    ### 📍 Status do Ecossistema:
    - **Base Master:** Conectada via Google Sheets ✅
    - **Disparador:** Configurado para Microsoft 365 ✉️
    - **Métricas:** Ativas (Diário, Semanal, Mensal) 📈
    """)

with col2:
    st.info("💡 **Dica do Neurônio:** Use o menu lateral para navegar entre o Dashboard de BI e as ferramentas de Marketing.")

# Sidebar informativa
st.sidebar.success("Selecione uma funcionalidade acima.")
st.sidebar.markdown("---")
st.sidebar.info(f"Usuário: Felipe Scabora\n\nVersão: 2.0.1")