import streamlit as st
import pandas as pd
from datetime import datetime, time as dtime
import time
import random
from utils import conectar_google_sheets, enviar_email_hibrido, validar_mx_dominio, aplicar_estilo_investidor_10

# --- CONFIGURAÇÃO DA PÁGINA ---
st.set_page_config(page_title="Marketing - Scabora Flow", layout="wide", page_icon="📧")
aplicar_estilo_investidor_10()

st.markdown("<h1 style='text-align:center;'>📧 Automação de Prospecção Pro</h1>", unsafe_allow_html=True)

sh = conectar_google_sheets()

# --- FUNÇÕES DE PERSISTÊNCIA DE TEMPLATES ---
def gerenciar_templates_sheets(acao="carregar", dados_para_salvar=None):
    """Carrega ou Salva os templates em uma aba específica do Google Sheets."""
    if not sh: return []
    try:
        # Tenta abrir a aba, se não existir, cria
        try:
            aba_t = sh.worksheet("Templates_Marketing")
        except:
            aba_t = sh.add_worksheet(title="Templates_Marketing", rows="20", cols="4")
            aba_t.append_row(["ID", "Assunto", "Link_Dub", "Corpo_HTML"])

        if acao == "carregar":
            lista = aba_t.get_all_records()
            return lista if lista else []
        elif acao == "salvar" and dados_para_salvar:
            aba_t.clear()
            aba_t.append_row(["ID", "Assunto", "Link_Dub", "Corpo_HTML"])
            aba_t.append_rows(dados_para_salvar)
            return True
    except Exception as e:
        st.error(f"Erro ao gerenciar templates: {e}")
        return []

# Inicializa o estado dos templates carregando da planilha
if "templates_cache" not in st.session_state:
    st.session_state.templates_cache = gerenciar_templates_sheets("carregar")

# --- KPIs SUPERIORES ---
col1, col2, col3, col4 = st.columns(4)
with col1: st.markdown("<div class='kpi-card'><div class='kpi-label'>Meta Diária</div><div class='kpi-value'>200</div></div>", unsafe_allow_html=True)
with col2: st.markdown("<div class='kpi-card'><div class='kpi-label'>Enviados (Hoje)</div><div class='kpi-value'>0</div></div>", unsafe_allow_html=True)
with col3: st.markdown("<div class='kpi-card'><div class='kpi-label'>Templates Ativos</div><div class='kpi-value'>5</div></div>", unsafe_allow_html=True)
with col4: st.markdown("<div class='kpi-card'><div class='kpi-label'>Status Robô</div><div class='kpi-value' style='color:#10B981'>Ativo</div></div>", unsafe_allow_html=True)

st.write("---")

# --- GERENCIADOR DE TEMPLATES A/B ---
with st.expander("📂 Configurar e Salvar Templates de Teste A/B", expanded=False):
    st.info("💡 Edite os templates abaixo e clique em '💾 SALVAR CONFIGURAÇÕES' para não perder as alterações ao recarregar.")
    
    templates_ui = []
    c_t1, c_t2 = st.columns(2)
    
    for i in range(1, 6):
        # Busca dados salvos para este ID ou usa padrões
        dados_salvos = next((t for t in st.session_state.templates_cache if t["ID"] == i), {})
        
        with c_t1 if i % 2 != 0 else c_t2:
            st.markdown(f"#### 📄 Template {i}")
            t_as = st.text_input(f"Assunto T{i}", value=dados_salvos.get("Assunto", f"Oportunidade para a [Empresa] - Ref {i}"), key=f"as_{i}")
            t_lk = st.text_input(f"Link Dub.co T{i}", value=dados_salvos.get("Link_Dub", ""), placeholder="https://scaboraflow.com/Oferta-01", key=f"lk_{i}")
            t_cp = st.text_area(f"Corpo HTML T{i}", height=200, value=dados_salvos.get("Corpo_HTML", "Olá [Empresa], vimos uma oportunidade..."), key=f"cp_{i}")
            
            # Adiciona à lista para salvar se o botão for clicado
            templates_ui.append([i, t_as, t_lk, t_cp])

    if st.button("💾 SALVAR CONFIGURAÇÕES DE TEMPLATES"):
        with st.spinner("Salvando na planilha..."):
            if gerenciar_templates_sheets("salvar", templates_ui):
                st.session_state.templates_cache = gerenciar_templates_sheets("carregar")
                st.success("✅ Templates salvos com sucesso!")
                time.sleep(1)
                st.rerun()

# --- CONTROLES DO DISPARADOR ---
tab_auto, tab_manual = st.tabs(["🚀 Disparador Automático (08:30 - 17:00)", "🎯 Disparo Direcionado"])

with tab_auto:
    c1, c2 = st.columns([2, 1])
    with c1:
        with st.container(border=True):
            st.subheader("⚙️ Configurações de Rede")
            provedor = st.selectbox("Provedor SMTP", ["Outlook", "Gmail"])
            email_login = st.text_input("E-mail de Login", value="felipe@scaboraflow.com.br")
            senha_app = st.text_input("Senha de App", type="password")
            
    with c2:
        with st.container(border=True):
            st.subheader("🕹️ Painel de Controle")
            agora = datetime.now().time()
            dia_semana = datetime.now().weekday()
            
            # Trava de Horário: 08:30 às 17:00
            em_horario = dtime(8, 30) <= agora <= dtime(17, 0)
            dia_util = dia_semana <= 4 # Seg a Sex
            
            if not dia_util: st.warning("🏮 Fim de semana: O robô voltará na segunda às 08:30.")
            elif not em_horario: st.info("🌙 Fora do horário comercial (08:30 - 17:00).")
            
            if st.button("▶️ ATIVAR MOTOR DE PROSPECÇÃO"):
                st.session_state.automacao_ativa = True
            if st.button("⏹️ DESATIVAR"):
                st.session_state.automacao_ativa = False

    # --- MOTOR DE EXECUÇÃO ---
    if st.session_state.get("automacao_ativa"):
        monitor = st.container(border=True)
        if sh:
            master = sh.worksheet("Master")
            logs = sh.worksheet("Logs_Marketing")
            df = pd.DataFrame(master.get_all_records())
            
            # Filtra quem ainda não recebeu e limita ao lote atual
            leads = df[df['Status Envio'] != 'Enviado'].head(50) 

            for idx, lead in leads.iterrows():
                if not st.session_state.automacao_ativa: break
                
                # Re-valida horário a cada loop
                if dtime(8, 30) <= datetime.now().time() <= dtime(17, 0):
                    with monitor:
                        # Sorteio A/B entre os templates carregados (Cache)
                        if st.session_state.templates_cache:
                            temp_escolhido = random.choice(st.session_state.templates_cache)
                            
                            # Substituições dinâmicas: [Empresa] e [LINK]
                            # Se você usar [LINK] no seu HTML, ele troca pelo link do Dub.co salvo
                            corpo_final = temp_escolhido['Corpo_HTML'].replace("[Empresa]", lead['Razão Social'])
                            corpo_final = corpo_final.replace("[LINK]", temp_escolhido['Link_Dub'])
                            
                            assunto_final = temp_escolhido['Assunto'].replace("[Empresa]", lead['Razão Social'])
                            
                            st.write(f"📤 Enviando para: **{lead['Razão Social']}** | Template {temp_escolhido['ID']}")
                            
                            if validar_mx_dominio(lead['E-mail']):
                                sucesso = enviar_email_hibrido(lead['E-mail'], assunto_final, corpo_final, email_login, senha_app, provedor)
                                
                                if sucesso:
                                    master.update_cell(idx + 2, 9, "Enviado")
                                    master.update_cell(idx + 2, 10, datetime.now().strftime("%d/%m/%Y"))
                                    # Log detalhado
                                    logs.append_row([datetime.now().strftime("%d/%m/%Y %H:%M"), temp_escolhido['ID'], 1, 0])
                                    st.success(f"✅ Sucesso com Template {temp_escolhido['ID']}")
                                else:
                                    logs.append_row([datetime.now().strftime("%d/%m/%Y %H:%M"), temp_escolhido['ID'], 0, 1])
                            
                            time.sleep(15) 
                        else:
                            st.error("Nenhum template salvo encontrado. Configure e salve na seção acima.")
                            break
                else:
                    st.warning("Pausa Automática: Fora do horário comercial.")
                    break