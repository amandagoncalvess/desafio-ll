import streamlit as st
import pandas as pd
import json
import re
from datetime import datetime

st.set_page_config(page_title="LeadFlow AI", page_icon="🎯", layout="wide")

CREATIVES = pd.DataFrame([
    {"Criativo":"C1", "Mensagem":"Fale inglês em 30 dias", "CPL":4.00, "Leads":2400, "Vendas":24},
    {"Criativo":"C2", "Mensagem":"Travou na reunião em inglês? Isso tem solução", "CPL":11.00, "Leads":900, "Vendas":81},
    {"Criativo":"C3", "Mensagem":"Depoimento de aluna aprovada numa entrevista em inglês", "CPL":8.00, "Leads":1200, "Vendas":72},
    {"Criativo":"C4", "Mensagem":"Aula grátis de inglês", "CPL":3.00, "Leads":1500, "Vendas":12},
])
CREATIVES["Conversão (%)"] = (CREATIVES["Vendas"] / CREATIVES["Leads"] * 100).round(2)
CREATIVES["Investimento (R$)"] = CREATIVES["CPL"] * CREATIVES["Leads"]
CREATIVES["CAC (R$)"] = (CREATIVES["Investimento (R$)"] / CREATIVES["Vendas"]).round(2)
CREATIVES["Receita estimada (R$)"] = CREATIVES["Vendas"] * 1497
CREATIVES["Receita / mídia"] = (CREATIVES["Receita estimada (R$)"] / CREATIVES["Investimento (R$)"]).round(2)

def only_digits(value):
    return re.sub(r"\D", "", str(value or ""))

def normalize_ad_webhook(payload):
    """Converte o exemplo do formulário de anúncio (field_data) para o padrão interno."""
    fields = {}
    for item in payload.get("field_data", []):
        vals = item.get("values", [])
        fields[item.get("name", "")] = vals[0] if vals else ""
    return {
        "nome": fields.get("full_name", ""),
        "whatsapp": fields.get("phone_number", fields.get("whatsapp", "")),
        "email": fields.get("email", ""),
        "objetivo": fields.get("objective", fields.get("para_que_quer_o_ingles", "")),
        "investimento": fields.get("monthly_budget", fields.get("quanto_pode_investir_por_mes", "")),
        "criativo": payload.get("ad", {}).get("creative_id", ""),
        "origem": "anúncio",
        "data_entrada": payload.get("created_time", ""),
    }

def normalize_landing_webhook(payload):
    """Converte o exemplo da página de inscrição para o padrão interno."""
    return {
        "nome": payload.get("nome", ""),
        "whatsapp": payload.get("whatsapp", ""),
        "email": payload.get("email", ""),
        "objetivo": payload.get("objetivo", ""),
        "investimento": payload.get("investimento", ""),
        "criativo": payload.get("utm_content", ""),
        "origem": payload.get("origem", "página"),
        "data_entrada": payload.get("data", ""),
    }

def classify_lead(lead):
    objetivo = str(lead.get("objetivo", "")).lower()
    investimento = str(lead.get("investimento", "")).lower()
    score = 0
    reasons = []
    if any(term in objetivo for term in ["reuni", "entrevista", "promo", "trabalho", "profissional", "empresa"]):
        score += 2
        reasons.append("objetivo profissional")
    elif any(term in objetivo for term in ["filho", "filhos", "criança", "certificado"]):
        reasons.append("objetivo possivelmente fora do programa")
    if any(term in investimento for term in ["acima de r$ 300", "r$ 150 a r$ 300", "300", "500", "1000"]):
        score += 2
        reasons.append("orçamento mais próximo do valor do programa")
    elif "até r$ 100" in investimento or "até 100" in investimento:
        reasons.append("orçamento abaixo do preço do programa")
    creative = str(lead.get("criativo", "")).upper()
    if creative == "C2":
        score += 2
        reasons.append("criativo com melhor conversão histórica")
    elif creative == "C3":
        score += 1
        reasons.append("criativo com boa conversão histórica")
    if score >= 4:
        return "Alta", score, ", ".join(reasons)
    if score >= 2:
        return "Média", score, ", ".join(reasons)
    return "Baixa", score, ", ".join(reasons) or "precisa de mais informações"

def make_message(lead):
    name = str(lead.get("nome", "")).strip().split(" ")[0] or "tudo bem"
    objective = str(lead.get("objetivo", "")).strip()
    if objective:
        return f"Olá, {name}! Vi que você procura inglês para: {objective}. Nosso programa online de 12 meses trabalha a comunicação e a confiança para situações reais. Posso explicar como funcionam as aulas e verificar se o programa combina com seu objetivo?"
    return f"Olá, {name}! Obrigado pelo interesse no nosso programa de inglês. Para eu te orientar melhor, você poderia me contar em qual situação gostaria de usar o inglês?"

if "leads" not in st.session_state:
    st.session_state.leads = [
        {"id":"L001","nome":"Paula Martins","whatsapp":"+5541999990101","email":"paula@email.com","objetivo":"Reuniões com a matriz nos EUA","investimento":"R$ 150 a R$ 300","criativo":"C2","origem":"anúncio","status":"Novo","entrada":"2026-11-24 08:12"},
        {"id":"L002","nome":"Marcos Souza","whatsapp":"+5511999990102","email":"marcos@email.com","objetivo":"Para o meu filho de 10 anos","investimento":"até R$ 100","criativo":"C1","origem":"anúncio","status":"Novo","entrada":"2026-11-24 09:40"},
        {"id":"L003","nome":"Renato Alves","whatsapp":"41999990105","email":"renato.alves@exemplo.com","objetivo":"Promoção que exige inglês","investimento":"acima de R$ 300","criativo":"C3","origem":"página","status":"Novo","entrada":"2026-11-24 10:05"},
        {"id":"L004","nome":"Carla Lima","whatsapp":"+5521999990104","email":"carla@email.com","objetivo":"Curiosidade","investimento":"até R$ 100","criativo":"C4","origem":"anúncio","status":"Novo","entrada":"2026-11-24 12:45"},
    ]

st.title("🎯 LeadFlow AI")
st.caption("Protótipo demonstrativo | Central inteligente de captação, qualificação e atendimento")

tab1, tab2, tab3, tab4 = st.tabs(["📊 Dashboard", "👥 Fila de leads", "➕ Receber lead", "🔌 Testar webhooks"])

with tab1:
    st.subheader("Visão geral do mês")
    total_leads = int(CREATIVES["Leads"].sum())
    total_sales = int(CREATIVES["Vendas"].sum())
    spend = float(CREATIVES["Investimento (R$)"].sum())
    revenue = total_sales * 1497
    a,b,c,d = st.columns(4)
    a.metric("Leads", f"{total_leads:,}".replace(",", "."))
    b.metric("Vendas", f"{total_sales}")
    c.metric("Conversão", f"{total_sales/total_leads*100:.2f}%")
    d.metric("Tempo médio até contato", "14 horas", delta="Oportunidade de redução", delta_color="inverse")
    e,f,g,h = st.columns(4)
    e.metric("Investimento em mídia", f"R$ {spend:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."))
    f.metric("CAC médio de mídia", f"R$ {spend/total_sales:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."))
    g.metric("Receita bruta estimada", f"R$ {revenue:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."))
    h.metric("Leads fora do horário", "2.700", "45% do total")
    st.info("A receita é uma estimativa bruta (vendas × R$ 1.497). A relação receita/mídia não representa lucro, pois não inclui custos operacionais.")
    st.subheader("Desempenho por criativo")
    st.dataframe(CREATIVES[["Criativo","Mensagem","Leads","Vendas","Conversão (%)","CPL","CAC (R$)","Receita / mídia"]], use_container_width=True, hide_index=True)
    st.bar_chart(CREATIVES.set_index("Criativo")["Conversão (%)"])
    best = CREATIVES.sort_values("Conversão (%)", ascending=False).iloc[0]
    st.success(f"Melhor conversão: {best['Criativo']} — {best['Conversão (%)']}%. Não otimizar campanhas apenas pelo CPL.")

with tab2:
    st.subheader("Fila priorizada de atendimento")
    rows = []
    for lead in st.session_state.leads:
        priority, score, reason = classify_lead(lead)
        rows.append({**lead, "Prioridade":priority, "Pontuação":score, "Critérios":reason})
    df = pd.DataFrame(rows)
    order = {"Alta":0,"Média":1,"Baixa":2}
    df["_ord"] = df["Prioridade"].map(order)
    df = df.sort_values(["_ord","entrada"]).drop(columns="_ord")
    st.dataframe(df[["id","nome","whatsapp","objetivo","investimento","criativo","Prioridade","status"]], use_container_width=True, hide_index=True)
    csv = df.to_csv(index=False).encode("utf-8-sig")

    st.download_button(
    label="Exportar leads para CSV",
    data=csv,
    file_name="leads_leadflow.csv",
    mime="text/csv"
)
    st.caption("A classificação é baseada em regras demonstrativas, não em um modelo de IA treinado.")
    st.markdown("#### Preparar primeira abordagem")
    ids = [x["id"] for x in st.session_state.leads]
    selected = st.selectbox("Selecione um lead", ids, key="selected_lead")
    lead = next(x for x in st.session_state.leads if x["id"] == selected)
    st.text_area("Mensagem sugerida (revise antes de enviar)", make_message(lead), height=110)
    new_status = st.selectbox("Atualizar situação", ["Novo","Em atendimento","Aguardando resposta","Qualificado","Não qualificado","Venda realizada"], key="status_update")
    if st.button("Salvar situação do lead"):
        for item in st.session_state.leads:
            if item["id"] == selected:
                item["status"] = new_status
        st.success("Situação atualizada no protótipo.")

with tab3:
    st.subheader("Cadastrar / simular novo lead")
    with st.form("new_lead"):
        name = st.text_input("Nome")
        phone = st.text_input("WhatsApp (com DDD)")
        email = st.text_input("E-mail")
        objective = st.text_input("Para que quer aprender inglês?")
        budget = st.selectbox("Quanto pode investir por mês?", ["até R$ 100","R$ 150 a R$ 300","acima de R$ 300","Não informou"])
        creative = st.selectbox("Criativo", ["C1","C2","C3","C4","Não informado"])
        origin = st.selectbox("Origem", ["anúncio","página"])
        submitted = st.form_submit_button("Receber lead")
    if submitted:
        digits = only_digits(phone)
        duplicate = next((x for x in st.session_state.leads if digits and only_digits(x["whatsapp"]) == digits), None)
        if not name or not digits:
            st.error("Informe pelo menos nome e WhatsApp.")
        elif duplicate:
            st.warning(f"Possível duplicidade: este WhatsApp já está cadastrado como {duplicate['id']} ({duplicate['nome']}). Nenhum novo cadastro foi criado.")
        else:
            new_id = f"L{len(st.session_state.leads)+1:03d}"
            st.session_state.leads.append({
                "id":new_id,"nome":name,"whatsapp":phone,"email":email,"objetivo":objective,
                "investimento":budget,"criativo":creative,"origem":origin,"status":"Novo",
                "entrada":datetime.now().strftime("%Y-%m-%d %H:%M")
            })
            st.success(f"Lead {new_id} recebido e adicionado à fila.")

with tab4:
    st.subheader("Simulador de integração de origens")
    st.write("Cole um exemplo JSON. O protótipo converte os campos para um padrão único.")
    sample_ad = {
        "event":"lead_created","created_time":"2026-11-24T19:55:41-03:00",
        "ad":{"creative_id":"C3"},
        "field_data":[
            {"name":"full_name","values":["Paula Martins"]},
            {"name":"phone_number","values":["+5541999990101"]},
            {"name":"email","values":["paula@email.com"]},
            {"name":"objective","values":["Entrevista de emprego em empresa de fora"]},
            {"name":"monthly_budget","values":["R$ 150 a R$ 300"]}
        ]
    }
    sample_page = {
        "origem":"pagina","data":"24/11/2026 21:30","utm_content":"C2",
        "nome":"Renato Alves","whatsapp":"41999990105",
        "email":"renato.alves@exemplo.com","objetivo":"Promoção que exige inglês",
        "investimento":"acima de R$ 300"
    }
    origin_type = st.radio("Formato recebido", ["Formulário do anúncio","Página de inscrição"], horizontal=True)
    example = sample_ad if origin_type == "Formulário do anúncio" else sample_page
    raw = st.text_area("Payload JSON", json.dumps(example, ensure_ascii=False, indent=2), height=260)
    if st.button("Normalizar e simular recebimento"):
        try:
            payload = json.loads(raw)
            normalized = normalize_ad_webhook(payload) if origin_type == "Formulário do anúncio" else normalize_landing_webhook(payload)
            st.json(normalized)
            digits = only_digits(normalized["whatsapp"])
            duplicate = next((x for x in st.session_state.leads if digits and only_digits(x["whatsapp"]) == digits), None)
            if duplicate:
                st.warning(f"Duplicidade detectada: corresponde ao cadastro {duplicate['id']} — {duplicate['nome']}.")
            else:
                st.success("Payload válido e normalizado. No ambiente real, o próximo passo seria persistir no CRM.")
        except Exception as exc:
            st.error(f"JSON inválido ou formato inesperado: {exc}")

st.divider()
st.caption("Demonstração com dados fictícios e regras explicáveis. Não envia mensagens, não acessa o CRM real e não altera campanhas.")
