import streamlit as st
import pandas as pd
import numpy as np
import re
from datetime import datetime, timedelta
import os

# ============================================================================
# 1. CONFIGURATION & DESIGN SYSTEM
# ============================================================================
st.set_page_config(page_title="SAMA SAFE SOC", page_icon="🛡️", layout="wide", initial_sidebar_state="expanded")

st.markdown("""
<style>
    .stApp { background-color: #F1F5F9; color: #0F172A; }
    
    /* Sidebar */
    [data-testid="stSidebar"] { background: #0F172A !important; }
    .stRadio label { padding: 10px 15px !important; border-radius: 6px; }
    .stRadio label:hover { background: rgba(255,255,255,0.1); }
    .stRadio input[type="radio"] { display: none; }
    .stRadio [data-testid="stMarkdownContainer"] p { color: #E2E8F0 !important; font-weight: 600; }
    
    /* Bannières de résultat */
    .banner-v { background: #10B981; color: white; padding: 20px; border-radius: 8px; text-align: center; font-weight: bold; font-size: 18px; margin: 10px 0; }
    .banner-r { background: #EF4444; color: white; padding: 20px; border-radius: 8px; text-align: center; font-weight: bold; font-size: 18px; margin: 10px 0; }
    
    /* Titres et textes */
    h1, h2, h3 { color: #0F172A !important; }
    .stMetric { background: white; padding: 15px; border-radius: 10px; box-shadow: 0 1px 3px rgba(0,0,0,0.1); }
</style>
""", unsafe_allow_html=True)

# ============================================================================
# 2. DONNÉES & MOTEUR
# ============================================================================
@st.cache_data
def get_transactions():
    rng = np.random.default_rng(42)
    now = datetime.now()
    motifs = ["SENDER_SPOOFING", "PHISHING_URL", "INVALID_TX_ID", "ALTERED_RECEIPT"]
    tx = []
    for i in range(100):
        fraud = rng.random() < 0.16
        risk = int(rng.integers(78, 99)) if fraud else int(rng.integers(2, 24))
        tx.append({
            "ID": f"SS-{int(rng.integers(100000, 999999))}",
            "Heure": (now - timedelta(minutes=i*15)).strftime("%H:%M:%S"),
            "Opérateur": str(rng.choice(["Wave", "Orange Money", "Mixx by Yas"])),
            "Montant": int(rng.choice([2500, 5000, 10000, 25000, 50000, 100000])),
            "Score": f"{risk}/100",
            "Décision": "BLOCKED" if fraud else "APPROVED",
            "Motif": str(rng.choice(motifs)) if fraud else "CLEAN"
        })
    return pd.DataFrame(tx)

def analyser_sms(exp, msg):
    score = 100
    raisons = []
    if exp.strip().lower() not in ["wave", "orange money", "mixx"]:
        score -= 60
        raisons.append("Expéditeur non certifié")
    if "http" in msg.lower() or "cliquez" in msg.lower():
        score -= 40
        raisons.append("Lien suspect détecté")
    if not re.search(r"(ID|Ref)\s*[:\-]?\s*[A-Z0-9]{6,15}", msg, re.IGNORECASE):
        score -= 25
        raisons.append("Identifiant invalide")
    return score >= 50, max(0, score), raisons

SCENARIOS = {
    "🟢 Valide (Wave)": {"exp": "Wave", "msg": "Vous avez recu 25 000 FCFA. ID: TX12345678."},
    "🔴 Fraude 1 (Numéro perso)": {"exp": "+221770000000", "msg": "Orange Money: Vous avez recu 50 000 FCFA."},
    "🔴 Fraude 2 (Lien piégé)": {"exp": "Wave-SN", "msg": "Cliquez sur http://wave-secure.com"}
}

# ============================================================================
# 3. PAGES
# ============================================================================
def page_accueil():
    st.title("🛡️ SAMA SAFE — Enterprise Fraud Shield")
    st.info("Portail de démonstration **SAMA SAFE** • Bouclier Anti-Fraude Mobile Money pour PME (SIPEN 2026, Dakar).")
    
    c1, c2, c3 = st.columns(3)
    c1.success("**Module 1 • Comptoir**\n\nAnti-Faux SMS & Annonce vocale")
    c2.warning("**Module 2 • E-Commerce**\n\nRadar WhatsApp & Scoring")
    c3.error("**Module 3 • Direction**\n\nCockpit Patron & Audit")

def page_caissier():
    st.title("📱 Terminal Caissier • Risk Scoring")
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Flux Entrant")
        choix = st.selectbox("Scénario :", list(SCENARIOS.keys()))
        exp = st.text_input("Expéditeur :", value=SCENARIOS[choix]["exp"])
        msg = st.text_area("Message :", value=SCENARIOS[choix]["msg"], height=100)
        btn = st.button("⚡ EXÉCUTER L'INSPECTION", type="primary", use_container_width=True)
    
    with col2:
        st.subheader("Verdict")
        if btn:
            valide, risk, raisons = analyser_sms(exp, msg)
            if valide:
                st.markdown(f'<div class="banner-v">✅ APPROVED (Score: {risk}%)</div>', unsafe_allow_html=True)
                st.info("🔊 Annonce vocale : « Paiement validé »")
            else:
                st.markdown(f'<div class="banner-r">🚨 BLOCKED (Score: {risk}%)</div>', unsafe_allow_html=True)
                for r in raisons:
                    st.error(f"⚠️ {r}")
        else:
            st.info("En attente d'inspection...")

def page_whatsapp():
    st.title("🔍 Radar WhatsApp & E-Commerce")
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Base de Réputation")
        tel = st.selectbox("Numéro :", ["77 123 45 67 (Fiable)", "78 444 33 22 (Risque)"])
        if "Risque" in tel: st.error("🚨 Risque élevé de fraude !")
        else: st.success("✅ Acheteur vérifié.")
    with col2:
        st.subheader("Analyse d'Image")
        img = st.file_uploader("Capture WhatsApp :", type=["png", "jpg", "jpeg"])
        faux = st.checkbox("Simuler une capture falsifiée", value=True)
        if img or faux:
            if faux and not img: st.markdown('<div class="banner-r">🚨 CAPTURE RETOUCHÉE</div>', unsafe_allow_html=True)
            else: st.markdown('<div class="banner-v">✅ IMAGE AUTHENTIQUE</div>', unsafe_allow_html=True)

def page_cockpit():
    st.title("📊 Cockpit Direction")
    df = get_transactions()
    
    ca = df[df["Décision"] == "APPROVED"]["Montant"].sum()
    pertes = df[df["Décision"] == "BLOCKED"]["Montant"].sum()
    fraudes = len(df[df["Décision"] == "BLOCKED"])
    
    k1, k2, k3 = st.columns(3)
    k1.metric("💰 Volume Sécurisé", f"{ca:,.0f} FCFA")
    k2.metric("🛡️ Pertes Évitées", f"{pertes:,.0f} FCFA")
    k3.metric("🚨 Attaques Bloquées", fraudes)
    
    st.divider()
    g1, g2 = st.columns(2)
    with g1:
        st.markdown("**Volume par Opérateur**")
        st.bar_chart(df[df["Décision"] == "APPROVED"].groupby("Opérateur")["Montant"].sum(), color="#0F172A")
    with g2:
        st.markdown("**Types d'Attaques**")
        st.bar_chart(df[df["Décision"] == "BLOCKED"]["Motif"].value_counts(), color="#EF4444")
        
    st.divider()
    st.subheader("📋 Journal d'audit")
    filtre = st.selectbox("Filtrer :", ["Tous", "APPROVED", "BLOCKED"])
    df_show = df if filtre == "Tous" else df[df["Décision"] == filtre]
    
    def color_dec(val):
        return "background-color: #DCFCE7; color: #166534; font-weight: bold;" if val == "APPROVED" else "background-color: #FEE2E2; color: #991B1B; font-weight: bold;"
        
    styled = df_show.head(15).style.format({"Montant": "{:,.0f} FCFA"}).map(color_dec, subset=["Décision"])
    st.dataframe(styled, width='stretch', hide_index=True)
    
    csv = df_show.to_csv(index=False).encode("utf-8")
    st.download_button("📥 Exporter (CSV)", data=csv, file_name="audit.csv", mime="text/csv")

def page_mlops():
    st.title("🧠 Moteur IA & MLOps")
    st.info("Architecture B2B : XGBoost / FastAPI / Redis")
    
    k1, k2, k3 = st.columns(3)
    k1.metric("Recall (Détection)", "87.0%")
    k2.metric("Spécificité", "99.4%")
    k3.metric("Latence API", "18 ms")
    
    st.divider()
    st.subheader("🚀 Stress Test de Flux")
    col_ctrl, col_res = st.columns([1, 2])
    with col_ctrl:
        nb = st.slider("Volume de transactions :", 1000, 50000, 10000, step=1000)
        btn_sim = st.button("⚡ LANCER LE BENCHMARK", type="primary")
    with col_res:
        if btn_sim:
            fraudes = int(nb * 0.015)
            sauve = fraudes * 35000
            st.markdown(f'<div class="banner-v">✅ {nb:,} transactions scorées en {round(nb*0.0018, 1)} ms</div>'.replace(",", " "), unsafe_allow_html=True)
            r1, r2 = st.columns(2)
            r1.metric("Fraudes bloquées", fraudes)
            r2.metric("Hémorragie stoppée", f"{sauve:,.0f} FCFA".replace(",", " "))
        else:
            st.info("Cliquez sur le bouton pour simuler la charge serveur.")

# ============================================================================
# 4. NAVIGATION
# ============================================================================
with st.sidebar:
    if os.path.exists("logo.png"):
        st.image("logo.png", width='stretch')
    st.markdown("### 🛡️ SAMA SAFE")
    menu = st.radio("Navigation", ["🏠 Vue d'ensemble", "📱 Terminal Caissier", "🔍 Radar WhatsApp", "📊 Cockpit Direction", "🧠 Moteur IA & MLOps"], label_visibility="collapsed")

if menu == "🏠 Vue d'ensemble": page_accueil()
elif menu == "📱 Terminal Caissier": page_caissier()
elif menu == "🔍 Radar WhatsApp": page_whatsapp()
elif menu == "📊 Cockpit Direction": page_cockpit()
elif menu == "🧠 Moteur IA & MLOps": page_mlops()
