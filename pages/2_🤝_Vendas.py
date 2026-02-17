import streamlit as st
from datetime import datetime
from utils import conectar_google_sheets, buscar_cliente_por_cnpj, consultar_cnpj_receita, atualizar_master_completo

# --- CONFIGURAÇÃO DA PÁGINA ---
st.set_page_config(page_title="Vendas - Scabora Flow", layout="wide")

# --- CSS ESTILO INVESTIDOR10 (DARK PREMIUM) ---
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap');
    html, body, [class*="css"] { font-family: 'Inter', sans-serif; background-color: #0F172A; }
    .st-emotion-cache-12w0qpk { background-color: #1E293B !important; border-radius: 16px !important; padding: 2rem !important; border: 1px solid #334155 !important; }
    .stTextInput input, .stNumberInput input, .stDateInput input, .stTextArea textarea, .stSelectbox div[data-baseweb="select"] {
        background-color: #0F172A !important; border: 1px solid #334155 !important; color: #F8FAFC !important; border-radius: 8px !important;
    }
    .stButton button { background-color: #10B981 !important; color: white !important; font-weight: 600 !important; border-radius: 8px !important; }
</style>
""", unsafe_allow_html=True)

st.markdown("<h1 style='text-align:center; color:white;'>🤝 Registro de Venda Profissional</h1>", unsafe_allow_html=True)

if "temp_cliente" not in st.session_state: st.session_state.temp_cliente = None

# --- SEÇÃO DE BUSCA ---
with st.container():
    st.markdown("### 🔍 Identificar Empresa")
    col_in, col_bt = st.columns([4, 1])
    cnpj_input = col_in.text_input("CNPJ", label_visibility="collapsed", placeholder="Digite o CNPJ")
    if col_bt.button("Verificar", use_container_width=True):
        if cnpj_input:
            with st.spinner("Consultando..."):
                res = buscar_cliente_por_cnpj(cnpj_input)
                if res:
                    st.session_state.temp_cliente = res
                    st.session_state.temp_cliente['novo'] = False
                    st.success(f"✅ Localizado na Master! Pontos atuais: {res['pontos_acumulados']}")
                else:
                    api_res = consultar_cnpj_receita(cnpj_input)
                    if api_res:
                        st.session_state.temp_cliente = {
                            "cnpj": cnpj_input, "razao_social": api_res['razao_social'],
                            "email": api_res['email'], "telefone": api_res['telefone'],
                            "situacao": api_res['situacao'], "tipo": api_res['tipo'], 
                            "quadro": api_res['quadro'], "capital": api_res['capital'], "novo": True
                        }
                        st.info("🌐 Novos dados da Receita Federal importados.")
                    else: st.error("❌ CNPJ não encontrado.")

# --- FORMULÁRIO DE LANÇAMENTO ---
if st.session_state.temp_cliente:
    cliente = st.session_state.temp_cliente
    st.markdown("---")
    with st.container():
        st.markdown(f"### 📝 Lançamento: <span style='color:#10B981'>{cliente['razao_social']}</span>", unsafe_allow_html=True)
        with st.form("form_venda_final", clear_on_submit=True):
            # Linha 1: Contatos e Tipo de Venda
            c_mail, c_fone, c_tipo = st.columns([1.5, 1.5, 1])
            v_email = c_mail.text_input("E-mail para Contato", value=cliente.get('email', ''))
            v_fone = c_fone.text_input("Telefone para Contato", value=cliente.get('telefone', ''))
            tipo_venda = c_tipo.selectbox("Tipo de Venda", ["Alta", "Renovação"]) # NOVO CAMPO

            # Linha 2: Produto e Quantidade
            ca, cb = st.columns([3, 1])
            prod = ca.text_input("Produto Vendido", placeholder="Ex: Fibra 400MB")
            qtd = cb.number_input("Quantidade", min_value=1, step=1)
            
            # Linha 3: Financeiro e Data
            cc, cd, ce = st.columns(3)
            valor = cc.number_input("Valor Mensal Total (R$)", min_value=0.0, format="%.2f")
            pontos = cd.number_input("Pontuação", min_value=0.0, step=0.1)
            data_v = ce.date_input("Data da Venda", datetime.now())
            
            obs = st.text_area("Observações", height=80)
            
            if st.form_submit_button("🚀 Gravar e Sincronizar Tudo", use_container_width=True):
                sh = conectar_google_sheets()
                if sh:
                    try:
                        data_f = data_v.strftime("%d/%m/%Y")
                        
                        # 1. GRAVAR NA ABA VENDAS (Estrutura de 12 colunas atualizada)
                        # Colunas: Data, CNPJ, Razão, E-mail, Telefone, Tipo, Produto, Qtd, Valor, Pontos, Status, Obs
                        aba_vendas = sh.worksheet("Vendas")
                        aba_vendas.insert_row([
                            data_f, 
                            cliente['cnpj'], 
                            cliente['razao_social'], 
                            v_email, 
                            v_fone, 
                            tipo_venda, 
                            prod, 
                            qtd, 
                            valor, 
                            pontos, 
                            "Em Processamento", # STATUS INICIAL
                            obs
                        ], 2)
                        st.write("✔️ Venda gravada para conferência logística.")

                        # 2. ATUALIZAR OU CRIAR NA ABA MASTER
                        if cliente.get('novo'):
                            master = sh.worksheet("Master")
                            master.append_row([
                                cliente['cnpj'], cliente['razao_social'], v_email, v_fone,
                                cliente.get('capital', 'R$ 0,00'), cliente['quadro'], 
                                cliente['situacao'], cliente['tipo'], "Venda Realizada", 
                                data_f, str(pontos).replace('.', ',')
                            ])
                            st.write("✔️ Novo cadastro realizado na Master.")
                        else:
                            atualizar_master_completo(cliente['cnpj'], pontos, v_email, v_fone)
                            st.write("✔️ Contatos e Pontos atualizados na Master.")

                        st.balloons()
                        st.success("Sincronização concluída! Aguarde a conclusão da logística.")
                        st.session_state.temp_cliente = None
                    except Exception as e:
                        st.error(f"ERRO DE GRAVAÇÃO: {e}")