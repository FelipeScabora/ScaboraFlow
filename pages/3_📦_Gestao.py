import streamlit as st
import pandas as pd
from datetime import datetime
import time
from utils import conectar_google_sheets

# --- CONFIGURAÇÃO DA PÁGINA ---
st.set_page_config(page_title="Gestão de Ativos - Scabora Flow", layout="wide", page_icon="📦")

# --- CSS ULTRA MODERN (ESTILO INVESTIDOR10 PREMIUM) ---
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
    
    /* Configuração Global */
    html, body, [class*="css"] { 
        font-family: 'Inter', sans-serif; 
        background-color: #0F172A; 
        color: #F8FAFC; 
    }
    
    /* Container Principal Estilo Card */
    .gestao-container {
        background-color: #1E293B;
        border: 1px solid #334155;
        border-radius: 16px;
        padding: 30px;
        margin-bottom: 20px;
        box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.1);
    }
    
    /* Título e Subtítulo */
    .main-title { font-size: 28px; font-weight: 700; color: #FFFFFF; margin-bottom: 5px; }
    .sub-title { font-size: 14px; color: #94A3B8; margin-bottom: 25px; }

    /* Estilização do Data Editor para casar com o Tema Dark */
    .stDataEditor {
        border-radius: 12px !important;
        border: 1px solid #334155 !important;
        background-color: #1E293B !important;
    }

    /* Botão de Salvar Estilo Investidor10 */
    .stButton button {
        background-color: #10B981 !important;
        color: #FFFFFF !important;
        font-weight: 700 !important;
        border: none !important;
        border-radius: 8px !important;
        height: 48px;
        width: 100%;
        transition: all 0.3s ease;
        text-transform: uppercase;
        letter-spacing: 1px;
    }
    .stButton button:hover {
        background-color: #059669 !important;
        transform: translateY(-2px);
        box-shadow: 0 4px 12px rgba(16, 185, 129, 0.3);
    }
</style>
""", unsafe_allow_html=True)

# --- CABEÇALHO ---
st.markdown("<div class='main-title'>📦 Gestão de Carteira de Leads</div>", unsafe_allow_html=True)
st.markdown("<div class='sub-title'>Monitore, edite e finalize suas operações comerciais em tempo real.</div>", unsafe_allow_html=True)

# --- MOTOR DE DADOS ---
sh = conectar_google_sheets()
if sh:
    aba = sh.worksheet("Vendas")
    data_raw = aba.get_all_values()
    
    if len(data_raw) > 1:
        # Cria o DataFrame
        df = pd.DataFrame(data_raw[1:], columns=data_raw[0])
        df = df.loc[:, df.columns != '']
        
        # Filtro Rigoroso: Só mostra o que tem CNPJ (Evita linhas fantasmas no editor)
        df = df[df['CNPJ'].str.strip() != '']

        # --- CONTAINER DA TABELA ---
        with st.container():
            st.markdown("<div class='gestao-container'>", unsafe_allow_html=True)
            
            # EDITOR 100% LIBERADO (Estilo Investidor10)
            edited_df = st.data_editor(
                df,
                column_config={
                    "Status": st.column_config.SelectboxColumn(
                        "Status Atual", 
                        options=["Em Processamento", "Logística Concluída", "Cancelada"],
                        width="medium"
                    ),
                    "Data Conclusão": st.column_config.TextColumn("Finalizado em", help="Preenchido automaticamente ao concluir."),
                    "Pontos": st.column_config.NumberColumn("Pts", format="%.2f"),
                    "Valor": st.column_config.NumberColumn("Valor R$", format="R$ %.2f"),
                    "Razão Social": st.column_config.TextColumn("Cliente", width="large"),
                    "Data": st.column_config.TextColumn("Data Venda"),
                },
                disabled=[], # LIBERDADE TOTAL PARA EDITAR QUALQUER CAMPO
                use_container_width=True,
                num_rows="dynamic"
            )
            
            st.write("")
            
            if st.button("💾 SINCRONIZAR ALTERAÇÕES COM A DATABASE"):
                with st.spinner("Atualizando registros..."):
                    # Automação inteligente de Data de Conclusão
                    hoje = datetime.now().strftime("%d/%m/%Y")
                    for i, row in edited_df.iterrows():
                        if row['Status'] == 'Logística Concluída' and (not row['Data Conclusão'] or row['Data Conclusão'] == ""):
                            edited_df.at[i, 'Data Conclusão'] = hoje
                    
                    # Prepara a lista para o Google Sheets (Cabeçalho + Dados)
                    lista_final = [edited_df.columns.values.tolist()] + edited_df.values.tolist()
                    
                    # Salva e limpa a aba
                    aba.clear()
                    aba.update(lista_final)
                    
                    st.balloons()
                    st.success("✅ Operações atualizadas com sucesso!")
                    time.sleep(1)
                    st.rerun()
            
            st.markdown("</div>", unsafe_allow_html=True)
    else:
        st.info("Sua carteira de vendas está vazia no momento.")
else:
    st.error("Erro de conexão. Verifique suas credenciais do Google Cloud.")