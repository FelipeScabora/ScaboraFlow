import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
import pandas as pd
from datetime import datetime
from utils import conectar_google_sheets

def gerar_html_relatorio(dados_funil, dados_vendas):
    # Lógica de cores e estilos Investidor 10
    html = f"""
    <html>
    <body style="background-color: #0F172A; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; color: #F8FAFC; padding: 20px;">
        <div style="max-width: 600px; margin: auto; background-color: #1E293B; border-radius: 16px; padding: 30px; border: 1px solid #334155;">
            <h2 style="color: #FFFFFF; text-align: center;">📊 Relatório Scabora Flow</h2>
            <p style="color: #94A3B8; text-align: center;">Resumo de Performance Semanal</p>
            
            <hr style="border: 0; border-top: 1px solid #334155; margin: 20px 0;">
            
            <div style="display: grid; gap: 10px;">
                <div style="background: #0F172A; padding: 15px; border-radius: 12px; border-left: 4px solid #10B981;">
                    <span style="color: #94A3B8; font-size: 12px; font-weight: bold; text-transform: uppercase;">E-mails Enviados</span><br>
                    <span style="font-size: 24px; font-weight: bold; color: #FFFFFF;">{dados_funil['Enviados']}</span>
                </div>
                <div style="background: #0F172A; padding: 15px; border-radius: 12px; border-left: 4px solid #10B981; margin-top: 10px;">
                    <span style="color: #94A3B8; font-size: 12px; font-weight: bold; text-transform: uppercase;">Vendas Realizadas</span><br>
                    <span style="font-size: 24px; font-weight: bold; color: #FFFFFF;">{dados_vendas['Total']}</span>
                </div>
            </div>

            <h3 style="color: #FFFFFF; margin-top: 30px;">🌪️ Funil de Conversão</h3>
            <table style="width: 100%; border-collapse: collapse; color: #F8FAFC;">
                <tr style="border-bottom: 1px solid #334155;">
                    <td style="padding: 10px 0;">Interações (Whats/Email)</td>
                    <td style="text-align: right; font-weight: bold;">{dados_funil['Interacoes']}</td>
                </tr>
                <tr style="border-bottom: 1px solid #334155;">
                    <td style="padding: 10px 0;">Negociações Ativas</td>
                    <td style="text-align: right; font-weight: bold;">{dados_funil['Negoc']}</td>
                </tr>
                <tr style="border-bottom: 1px solid #334155;">
                    <td style="padding: 10px 0; color: #EF4444;">Sem Crédito (Perda)</td>
                    <td style="text-align: right; font-weight: bold; color: #EF4444;">{dados_funil['Perdas']}</td>
                </tr>
            </table>

            <div style="text-align: center; margin-top: 40px;">
                <a href="https://scaboraflow.streamlit.app" style="background-color: #10B981; color: white; padding: 15px 25px; text-decoration: none; border-radius: 8px; font-weight: bold;">VER DASHBOARD COMPLETO</a>
            </div>
        </div>
    </body>
    </html>
    """
    return html

def disparar_relatorio():
    sh = conectar_google_sheets()
    # Puxa os dados reais para o e-mail
    df_funil = pd.DataFrame(sh.worksheet("Funil_Manual").get_all_records())
    df_vendas = pd.DataFrame(sh.worksheet("Vendas").get_all_records())
    
    # Exemplo de consolidação simples (últimos 7 dias ou mês atual)
    resumo_f = {
        'Enviados': df_funil['Enviados'].sum(),
        'Interacoes': df_funil['E-mail'].sum() + df_funil['WhatsApp'].sum(),
        'Negoc': df_funil['Negociação'].sum(),
        'Perdas': df_funil['Sem Crédito'].sum()
    }
    
    resumo_v = {'Total': len(df_vendas)}

    corpo_html = gerar_html_relatorio(resumo_f, resumo_v)
    
    # Configuração de envio (Ajuste com seu App Password do Gmail)
    msg = MIMEMultipart()
    msg['Subject'] = f"📊 Scabora Flow - Relatório {datetime.now().strftime('%d/%m/%Y')}"
    msg['From'] = "seu_email@gmail.com"
    msg['To'] = "seu_email@gmail.com"
    msg.attach(MIMEText(corpo_html, 'html'))

    try:
        with smtplib.SMTP_SSL('smtp.gmail.com', 465) as server:
            server.login("seu_email@gmail.com", "sua_senha_app")
            server.send_message(msg)
        return True
    except:
        return False