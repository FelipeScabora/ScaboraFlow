import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
from utils import conectar_google_sheets, aplicar_estilo_investidor_10, enviar_email_marketing

# --- CONFIGURAÇÃO E ESTILO ---
st.set_page_config(page_title="Analytics - Scabora Flow", layout="wide", page_icon="📊")
aplicar_estilo_investidor_10()

# CSS Extra para Grid de KPIs personalizado
st.markdown("""
<style>
    .kpi-container { display: grid; grid-template-columns: repeat(5, 1fr); gap: 15px; margin-bottom: 25px; }
    .kpi-card { background: #1E293B; border-radius: 12px; padding: 20px; border: 1px solid #334155; border-bottom: 4px solid #10B981; text-align: center;}
    .kpi-label { color: #94A3B8; font-size: 11px; font-weight: 600; text-transform: uppercase; }
    .kpi-value { font-size: 22px; font-weight: 700; color: #FFFFFF; margin-top: 5px; }
</style>
""", unsafe_allow_html=True)

st.title("📊 Inteligência de Mercado")

sh = conectar_google_sheets()
if sh:
    try:
        # 1. CARREGAMENTO
        df_vendas = pd.DataFrame(sh.worksheet("Vendas").get_all_records())
        df_master = pd.DataFrame(sh.worksheet("Master").get_all_records())
        df_funil = pd.DataFrame(sh.worksheet("Funil_Manual").get_all_records())
        
        # 2. TRATAMENTO
        df_vendas = df_vendas[df_vendas['CNPJ'].astype(str).str.strip() != '']
        df_final = pd.merge(df_vendas, df_master[['CNPJ', 'Tipo de Empresa']], on='CNPJ', how='left')
        df_final['Pontos'] = pd.to_numeric(df_final['Pontos'].astype(str).str.replace(',', '.'), errors='coerce').fillna(0)
        df_final['Data'] = pd.to_datetime(df_final['Data'], format='%d/%m/%Y', errors='coerce')
        
        # 3. FILTROS
        hoje = datetime.now()
        mes_sel = st.sidebar.selectbox("Mês", range(1, 13), index=hoje.month-1, format_func=lambda x: datetime(2024, x, 1).strftime('%B'))
        ano_sel = st.sidebar.selectbox("Ano", [2025, 2026], index=1)

        df_mes = df_final[(df_final['Data'].dt.month == mes_sel) & (df_final['Data'].dt.year == ano_sel)]
        df_f_mes = df_funil[pd.to_datetime(df_funil['Data'], format='%d/%m/%Y', errors='coerce').dt.month == mes_sel]

        # 4. CÁLCULO DE KPIs
        vendas_concluidas = df_mes[df_mes['Status'] == 'Logística Concluída']
        vendas_processamento = df_mes[df_mes['Status'] != 'Logística Concluída']
        
        total_vendas = len(df_mes)
        qtd_concluidas = len(vendas_concluidas)
        qtd_proc = len(vendas_processamento)
        
        taxa_conversao = (qtd_concluidas / total_vendas * 100) if total_vendas > 0 else 0
        pts_concluidos = vendas_concluidas['Pontos'].sum()
        pts_total = df_mes['Pontos'].sum()

        # EXIBIÇÃO KPIs
        st.markdown(f"""
        <div class='kpi-container'>
            <div class='kpi-card'><div class='kpi-label'>Vendas (Mês)</div><div class='kpi-value'>{total_vendas}</div></div>
            <div class='kpi-card'><div class='kpi-label'>Em Processamento</div><div class='kpi-value'>{qtd_proc}</div></div>
            <div class='kpi-card'><div class='kpi-label'>Taxa Conclusão</div><div class='kpi-value'>{taxa_conversao:.1f}%</div></div>
            <div class='kpi-card'><div class='kpi-label'>Pontos Concluídos</div><div class='kpi-value' style='color:#10B981'>{pts_concluidos:.2f}</div></div>
            <div class='kpi-card'><div class='kpi-label'>Total Pontos (Geral)</div><div class='kpi-value'>{pts_total:.2f}</div></div>
        </div>
        """, unsafe_allow_html=True)

        # --- GRÁFICOS ---
        c1, c2 = st.columns([1.5, 1])
        
        with c1:
            with st.container(border=True):
                st.subheader("🌪️ Funil de Conversão")
                disparos = pd.to_numeric(df_f_mes['Enviados'], errors='coerce').sum()
                interacoes = pd.to_numeric(df_f_mes['E-mail'], errors='coerce').sum() + pd.to_numeric(df_f_mes['WhatsApp'], errors='coerce').sum()
                negocios = pd.to_numeric(df_f_mes['Negociação'], errors='coerce').sum()
                
                fig_f = go.Figure(go.Funnel(
                    y = ["Disparos", "Interações", "Negociações", "Vendas"],
                    x = [disparos, interacoes, negocios, total_vendas],
                    textinfo = "value+percent initial",
                    marker = {"color": ["#334155", "#475569", "#10B981", "#059669"]}
                ))
                fig_f.update_layout(template="plotly_dark", paper_bgcolor='rgba(0,0,0,0)', height=400)
                st.plotly_chart(fig_f, use_container_width=True)

        with c2:
            with st.container(border=True):
                st.subheader("🏆 Top 3 Produtos")
                top3 = df_mes['Produto'].value_counts().nlargest(3).reset_index()
                fig_p = px.bar(top3, x='count', y='Produto', orientation='h', color_discrete_sequence=['#10B981'])
                fig_p.update_layout(template="plotly_dark", paper_bgcolor='rgba(0,0,0,0)', height=400)
                st.plotly_chart(fig_p, use_container_width=True)

        # --- SEÇÃO INFERIOR ---
        col_inf1, col_inf2 = st.columns(2)
        with col_inf1:
            with st.container(border=True):
                st.subheader("📈 Evolução Diária (Pontos)")
                df_evol = df_mes.groupby(df_mes['Data'].dt.date)['Pontos'].sum().reset_index()
                fig_e = px.area(df_evol, x='Data', y='Pontos', color_discrete_sequence=['#10B981'])
                fig_e.update_layout(template="plotly_dark", paper_bgcolor='rgba(0,0,0,0)')
                st.plotly_chart(fig_e, use_container_width=True)
        
        with col_inf2:
            with st.container(border=True):
                st.subheader("🏢 Perfil da Carteira (MEI vs Outros)")
                fig_n = px.pie(df_mes, names='Tipo de Empresa', hole=.6, color_discrete_sequence=['#10B981', '#334155'])
                fig_n.update_layout(template="plotly_dark", paper_bgcolor='rgba(0,0,0,0)')
                st.plotly_chart(fig_n, use_container_width=True)

        # --- BOTÃO DE RELATÓRIO ---
        st.markdown("---")
        if st.button("📧 ENVIAR RELATÓRIO ANALÍTICO POR E-MAIL"):
            corpo_html = f"""
            <div style="font-family: Arial; color: #1E293B;">
                <h2 style="color: #10B981;">🚀 Scabora Flow - Relatório Mensal ({mes_sel}/{ano_sel})</h2>
                <p>Olá Felipe, aqui estão seus números consolidados:</p>
                <ul>
                    <li><b>Total de Vendas:</b> {total_vendas}</li>
                    <li><b>Vendas Concluídas:</b> {qtd_concluidas}</li>
                    <li><b>Taxa de Eficiência:</b> {taxa_conversao:.1f}%</li>
                    <li><b>Pontos Concluídos:</b> {pts_concluidos:.2f}</li>
                    <li><b>Total de Pontos no Funil:</b> {pts_total:.2f}</li>
                </ul>
                <p><i>Continue prospectando! O Neurônio Felipe está de olho nos seus leads.</i></p>
            </div>
            """
            # Substitua pelas suas credenciais reais (usando st.secrets depois)
            sucesso = enviar_email_marketing(
                "felipescaborahnd@gmail.com", 
                f"Relatório Scabora Flow - {mes_sel}/{ano_sel}", 
                corpo_html,
                st.secrets["EMAIL_LOGIN"], # Recomendo configurar no secrets
                st.secrets["EMAIL_PASSWORD"]
            )
            if sucesso: st.success("Relatório enviado com sucesso!")

    except Exception as e:
        st.error(f"Erro ao processar dados: {e}")