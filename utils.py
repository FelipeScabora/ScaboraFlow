import gspread
from oauth2client.service_account import ServiceAccountCredentials
import streamlit as st
import requests
import re
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import dns.resolver
from datetime import datetime, timedelta
import pandas as pd

# Configurações de Acesso
SCOPE = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]

def aplicar_estilo_investidor_10():
    """Injeta o CSS para o padrão Investidor 10 refinado."""
    st.markdown(f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap');
        
        html, body, [class*="css"] {{ 
            font-family: 'Inter', sans-serif; 
            background-color: #0F172A; 
            color: #F8FAFC; 
        }}
        
        /* Grid de KPIs - Universal */
        .kpi-container {{
            display: grid;
            grid-template-columns: repeat(4, 1fr);
            gap: 20px;
            margin-bottom: 30px;
        }}
        
        .kpi-card {{
            background-color: #1E293B !important;
            border: 1px solid #334155 !important;
            border-bottom: 4px solid #10B981 !important;
            border-radius: 16px !important;
            padding: 25px !important;
            text-align: center;
            box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.1);
        }}
        
        .kpi-label {{
            color: #94A3B8;
            font-size: 13px;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            margin-bottom: 10px;
        }}
        
        .kpi-value {{
            font-size: 28px;
            font-weight: 700;
            color: #FFFFFF;
        }}

        /* Ajuste de containers e cards de gráficos */
        [data-testid="stVerticalBlockBorderWrapper"] > div:nth-child(1) {{
            background-color: #1E293B !important;
            border: 1px solid #334155 !important;
            border-radius: 16px !important;
            padding: 22px !important;
        }}

        /* Ajuste de inputs e áreas de texto */
        .stTextInput input, .stTextArea textarea {{
            background-color: #1E293B !important;
            border: 1px solid #334155 !important;
            border-radius: 8px !important;
            color: white !important;
        }}

        /* Customização de Botões */
        div.stButton > button {{
            width: 100%;
            height: 50px;
            border-radius: 12px !important;
            font-weight: 700 !important;
            text-transform: uppercase;
            background-color: #10B981 !important;
            color: white !important;
            border: none !important;
            transition: 0.3s;
        }}
        
        div.stButton > button:hover {{
            background-color: #059669 !important;
            transform: scale(1.02);
        }}

        /* Sidebar */
        [data-testid="stSidebar"] {{
            background-color: #1E293B !important;
            border-right: 1px solid #334155;
        }}
        </style>
    """, unsafe_allow_html=True)

def conectar_google_sheets():
    """Conecta ao Google Sheets usando Secrets no Cloud ou arquivo local."""
    try:
        # Tenta ler do st.secrets (Ambiente de Produção/Cloud)
        if "gcp_service_account" in st.secrets:
            # Converte AttrDict para dicionário puro para o ServiceAccountCredentials
            creds_info = dict(st.secrets["gcp_service_account"])
            creds = ServiceAccountCredentials.from_json_keyfile_dict(creds_info, SCOPE)
        else:
            # Caso contrário, usa o arquivo local (Ambiente de Desenvolvimento)
            creds = ServiceAccountCredentials.from_json_keyfile_name('credenciais.json', SCOPE)
            
        client = gspread.authorize(creds)
        return client.open("DATABASE_CLIENTES") 
    except Exception as e:
        st.error(f"❌ Erro de Conexão: {e}")
        return None

def carregar_dados_seguros(nome_aba):
    """Lê a aba e remove colunas vazias que causam erro de 'duplicates'."""
    sh = conectar_google_sheets()
    if sh:
        try:
            aba = sh.worksheet(nome_aba)
            dados = aba.get_all_values()
            if not dados: return pd.DataFrame()
            
            df = pd.DataFrame(dados[1:], columns=dados[0])
            df = df.loc[:, df.columns != ''] 
            return df
        except Exception as e:
            st.error(f"Erro ao carregar aba {nome_aba}: {e}")
            return pd.DataFrame()
    return pd.DataFrame()

def validar_mx_dominio(email):
    """Verifica se o domínio do e-mail é válido via DNS."""
    if not email or "@" not in email: return False
    try:
        dominio = email.split('@')[1]
        dns.resolver.resolve(dominio, 'MX')
        return True
    except:
        return False

# --- FUNÇÕES DE E-MAIL ---

def enviar_email_marketing(destinatario, assunto, corpo, login, senha_app):
    """Função legada para manter compatibilidade com o Dashboard (Usa Outlook como padrão)."""
    return enviar_email_hibrido(destinatario, assunto, corpo, login, senha_app, "Outlook")

def enviar_email_hibrido(destinatario, assunto, corpo, login, senha_app, provedor):
    """Estratégia Híbrida: Suporta Outlook/Office365 e Gmail."""
    config = {
        "Outlook": {"smtp": "smtp.office365.com", "port": 587},
        "Gmail": {"smtp": "smtp.gmail.com", "port": 587}
    }
    try:
        msg = MIMEMultipart()
        msg['From'] = login
        msg['To'] = destinatario
        msg['Subject'] = assunto
        msg.attach(MIMEText(corpo, 'html'))

        server = smtplib.SMTP(config[provedor]["smtp"], config[provedor]["port"])
        server.starttls()
        server.login(login, senha_app)
        server.sendmail(login, destinatario, msg.as_string())
        server.quit()
        return True
    except Exception as e:
        st.error(f"Erro no envio ({provedor}) para {destinatario}: {e}")
        return False

# --- FUNÇÕES DE CNPJ E CLIENTES ---

def consultar_cnpj_receita(cnpj):
    """Consulta dados básicos do CNPJ via BrasilAPI."""
    cnpj_limpo = re.sub(r'\D', '', str(cnpj))
    url = f"https://brasilapi.com.br/api/cnpj/v1/{cnpj_limpo}"
    try:
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            dados = response.json()
            natureza = dados.get('natureza_juridica', '')
            tipo = "MEI" if "213-5" in natureza or "Individual" in natureza else "LTDA/Outros"
            return {
                "razao_social": dados.get('razao_social'),
                "situacao": dados.get('descricao_situacao_cadastral'),
                "tipo": tipo,
                "email": dados.get('email', ''),
                "telefone": f"({dados.get('ddd_telefone_1', '')[:2]}) {dados.get('ddd_telefone_1', '')[2:]}" if dados.get('ddd_telefone_1') else "",
                "capital": f"R$ {dados.get('capital_social', 0):,.2f}",
                "quadro": f"{len(dados.get('qsa', []))} Sócios"
            }
    except: return None
    return None

def buscar_cliente_por_cnpj(cnpj):
    """Localiza um cliente na aba Master pelo CNPJ."""
    sh = conectar_google_sheets()
    if sh:
        try:
            master = sh.worksheet("Master")
            cnpj_limpo = re.sub(r'\D', '', str(cnpj))
            cell = master.find(cnpj_limpo)
            row = master.row_values(cell.row)
            return {
                "row_index": cell.row,
                "cnpj": row[0], "razao_social": row[1], "email": row[2],
                "telefone": row[3] if len(row) > 3 else "",
                "faturamento": row[4] if len(row) > 4 else "N/A",
                "quadro": row[5] if len(row) > 5 else "N/A",
                "situacao": row[6] if len(row) > 6 else "ATIVA",
                "tipo": row[7] if len(row) > 7 else "N/A",
                "pontos_acumulados": float(row[10].replace(',', '.')) if len(row) > 10 and row[10] else 0.0
            }
        except: return None
    return None

# --- FUNÇÕES DE ATUALIZAÇÃO ---

def atualizar_master_completo(row_idx, col_idx, valor):
    """Atualiza qualquer célula na planilha Master (Exigido pela aba Vendas)."""
    sh = conectar_google_sheets()
    if sh:
        try:
            master = sh.worksheet("Master")
            master.update_cell(row_idx, col_idx, str(valor).replace('.', ','))
            return True
        except Exception as e:
            st.error(f"Erro ao atualizar planilha: {e}")
            return False
    return False

def atualizar_pontos_master(cnpj, novos_pontos):
    """Atualiza a pontuação de um cliente na planilha Master (Otimizado)."""
    cliente = buscar_cliente_por_cnpj(cnpj)
    if cliente:
        novo_total = cliente["pontos_acumulados"] + novos_pontos
        return atualizar_master_completo(cliente["row_index"], 11, novo_total)
    return False