import streamlit as st
import pandas as pd
from datetime import datetime
import time
from utils import conectar_google_sheets, aplicar_estilo_investidor_10

# --- CONFIGURAÇÃO DA PÁGINA ---
st.set_page_config(page_title="Métricas - Scabora Flow", layout="wide", page_icon="📈")

# --- APLICA O ESTILO GLOBAL (Remove a necessidade de 25 linhas de CSS manual) ---
aplicar_estilo_investidor_10()

st.markdown("<h1 style='text-align:center;'>📈 Gestão de Métricas e Funil</h1>", unsafe_allow_html=True)

sh = conectar_google_sheets()

if sh:
    try:
        aba = sh.worksheet("Funil_Manual")
        
        # --- 1. FORMULÁRIO DE REGISTRO (GRAVAÇÃO FORÇADA) ---
        with st.container(border=True):
            st.markdown("### 📥 Registrar Novo Período")
            with st.form("form_metrica", clear_on_submit=True):
                # NOVO CAMPO: Quantidade de E-mails Enviados (Obrigatório para o Funil)
                f_enviados = st.number_input("Quantidade de disparos/e-mails enviados", min_value=0, step=1)
                
                st.write("---")
                c1, c2 = st.columns(2)
                f_email = c1.number_input("Respostas por e-mail", min_value=0, step=1)
                f_whats = c2.number_input("WhatsApp (Chamadas/Interações)", min_value=0, step=1)
                
                c3, c4, c5 = st.columns(3)
                f_negoc = c3.number_input("Entrou em Negociação", min_value=0, step=1)
                f_perda = c4.number_input("Sem Crédito ou Viabilidade", min_value=0, step=1)
                f_venda = c5.number_input("Comprou (Venda)", min_value=0, step=1)
                
                f_data = st.date_input("Data do Registro", datetime.now())
                f_obs = st.text_input("Observações (Ex: Campanha X, Fonte dos Leads)")
                
                if st.form_submit_button("🚀 SALVAR E SINCRONIZAR"):
                    try:
                        todas_linhas = aba.get_all_values()
                        # Filtra apenas linhas que possuem data para achar a próxima posição real
                        linhas_reais = [l for l in todas_linhas if len(l) > 0 and l[0].strip() != ""]
                        proxima_linha = len(linhas_reais) + 1
                        
                        # Ordem da Planilha: Data | Enviados | E-mail | WhatsApp | Negociação | Sem Crédito | Venda | Obs
                        dados_novos = [
                            f_data.strftime("%d/%m/%Y"), 
                            f_enviados, f_email, f_whats, f_negoc, f_perda, f_venda, f_obs
                        ]
                        
                        aba.update(range_name=f"A{proxima_linha}", values=[dados_novos], value_input_option="USER_ENTERED")
                        
                        st.toast("✅ Enviado com sucesso para a Database!")
                        time.sleep(1)
                        st.rerun()
                    except Exception as e:
                        st.error(f"Erro técnico ao salvar: {e}")

        st.write("---")

        # --- 2. HISTÓRICO EDITÁVEL (COM CONFIGURAÇÃO DE COLUNAS COMPLETA) ---
        st.markdown("### 📋 Histórico e Ajustes Manuais")
        
        raw_data = aba.get_all_values()
        if len(raw_data) > 1:
            # Criamos o DataFrame com os dados atuais
            df_hist = pd.DataFrame(raw_data[1:], columns=raw_data[0])
            # Removemos linhas vazias acidentais
            df_hist = df_hist[df_hist['Data'].str.strip() != ""]
            
            # Recuperando sua configuração de colunas detalhada
            edited_df = st.data_editor(
                df_hist,
                use_container_width=True,
                num_rows="dynamic",
                hide_index=True,
                column_config={
                    "Data": st.column_config.TextColumn("Data", help="Formato DD/MM/AAAA"),
                    "Enviados": st.column_config.NumberColumn("Enviados", min_value=0),
                    "E-mail": st.column_config.NumberColumn("E-mail", min_value=0),
                    "WhatsApp": st.column_config.NumberColumn("WhatsApp", min_value=0),
                    "Negociação": st.column_config.NumberColumn("Negociação", min_value=0),
                    "Sem Crédito": st.column_config.NumberColumn("Sem Crédito", min_value=0),
                    "Venda": st.column_config.NumberColumn("Venda", min_value=0),
                    "Obs": st.column_config.TextColumn("Obs", width="large")
                }
            )
            
            # Botão de Sincronização com o feedback visual que você gosta (Spinner + Balloons)
            if st.button("💾 SINCRONIZAR EDIÇÕES COM A DATABASE"):
                with st.spinner("Sincronizando com a Planilha..."):
                    try:
                        aba.clear()
                        header = [edited_df.columns.values.tolist()]
                        valores = edited_df.values.tolist()
                        # Atualiza tudo de uma vez
                        aba.update(values=header + valores, range_name="A1", value_input_option="USER_ENTERED")
                        st.balloons()
                        st.success("✅ Database atualizada com sucesso!")
                        time.sleep(1)
                        st.rerun()
                    except Exception as e:
                        st.error(f"Erro ao sincronizar: {e}")
        else:
            st.warning("Aba 'Funil_Manual' está vazia ou sem cabeçalhos.")
            
    except Exception as e:
        st.error(f"Erro ao carregar aba Funil_Manual: {e}")