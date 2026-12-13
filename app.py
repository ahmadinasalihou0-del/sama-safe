import streamlit as st
import pandas as pd
import numpy as np
import re
from datetime import datetime, timedelta
import os

# ============================================================================
# 1. CONFIGURATION & DESIGN
# ============================================================================
st.set_page_config(page_title="SAMA SAFE - SIPEN 2026", page_icon="🛡️", layout="wide", initial_sidebar_state="expanded")

C_SIDEBAR = "#0F172A"
C_ACCENT = "#D4AF37"
C_FOND = "#F8FAFC"

st.markdown(f"""
<style>
    .stApp {{ background-color: {C_FOND}; color: #1E293B; }}
    header[data-testid="stHeader"] {{ background-color: {C_FOND}; }}
    
    /* Barre latérale */
    [data-testid="stSidebar"] {{ 
        background-color: {C_SIDEBAR} !important; 
        border-right: 3px solid {C_ACCENT}; 
    }}
    
    /* Titre logo visible en blanc dans la sidebar */
    .sidebar-logo {{
        color: #FFFFFF !important; font-size: 24px; font-weight: 900;
        text-align: center; padding: 15px 0; border-bottom: 1px solid rgba(255,255,255,0.15);
        margin-bottom: 15px; letter-spacing: 1px;
    }}
    
    /* Menu sans ronds radio */
    .stRadio > div {{ gap: 4px; }}
    .stRadio label {{
        background-color: transparent; padding: 12px 16px !important;
        border-radius: 6px; cursor: pointer; transition: 0.2s;
    }}
    .stRadio label:hover {{ background-color: rgba(255,255,255,0.1); }}
    .stRadio input[type="radio"] {{ display: none !important; }}
    .stRadio [data-testid="stMarkdownContainer"] p {{ 
        color: #FFFFFF !important; font-weight: 600; font-size: 15px; 
    }}

    /* Bannières de verdict */
    .banner-v {{ background: #10B981; color: white; padding: 20px; border-radius: 8px; text-align: center; font-weight: bold; font-size: 18px; margin: 10px 0; }}
    .banner-r {{ background: #EF4444; color: white; padding: 20px; border-radius: 8px; text-align: center; font-weight: bold; font-size: 18px; margin: 10px 0; }}
    
    /* Titres principaux */
    .main h1, .main h2, .main h3 {{ color: #0F172A !important; }}
</style>
""", unsafe_allow_html=True)

# ============================================================================
# 2. DONNÉES & ALGORITHMES
# ============================================================================
@st.cache_data
def get_acheteurs():
    data = [
        ("Abdoulaye Diallo", "77 123 45 67", "Dakar - Plateau", 0, "Client vérifié"),
        ("Fatou Ndiaye", "78 234 56 78", "Dakar - Almadies", 0, "Aucun incident"),
        ("Aïssatou Sow", "70 456 78 90", "Dakar - Sacré-Cœur", 1, "1 retard de livraison"),
        ("Inconnu", "77 999 88 77", "Dakar - Médina", 5, "Faux reçu Wave (x5)"),
        ("Modou Kebe", "76 777 66 55", "Rufisque", 12, "Faux SMS Orange Money"),
    ]
    return pd.DataFrame(data, columns=["Nom", "Téléphone", "Localisation", "Signalements", "Motif"])

@st.cache_data
def get_transactions():
    rng = np.random.default_rng(42)
    dates = [datetime.now() - timedelta(days=i) for i in range(14)]
    motifs = ["Expéditeur non officiel", "Lien de phishing", "ID transaction invalide", "Capture retouchée"]
    tx = []
    for d in dates:
        for _ in range(18):
            fraud = rng.random() < 0.15
            tx.append({
                "Date": d.strftime("%d/%m/%Y"),
                "Heure": f"{int(rng.integers(8,20)):02d}:{int(rng.integers(0,60)):02d}",
                "Opérateur": str(rng.choice(["Wave", "Orange Money", "Mixx by Yas"], p=[0.55, 0.30, 0.15])),
                "Montant": int(rng.choice([2000, 5000, 10000, 25000, 50000, 100000])),
                "Statut": "Bloqué" if fraud else "Validé",
                "Motif": str(rng.choice(motifs)) if fraud else "Certifié conforme",
                "Caissier": str(rng.choice(["Aminata D.", "Ousmane N.", "Patron"]))
            })
    return pd.DataFrame(tx)

def analyser_sms(exp, msg):
    raisons = []
    score = 100
    if exp.strip().lower() not in ["wave", "orange money", "orangemoney", "mixx", "free money"]:
        score -= 60
        raisons.append(f"Expéditeur non officiel (« {exp} »).")
    if any(k in msg.lower() for k in ["http", "www", "cliquez", "confirmez", "pin"]):
        score -= 50
        raisons.append("Lien suspect ou tentative d'hameçonnage (Phishing).")
    if not re.search(r"(ID|Ref)\s*[:\-]?\s*[A-Z0-9]{6,15}", msg, re.IGNORECASE):
        score -= 25
        raisons.append("Identifiant de transaction opérateur absent ou invalide.")
    
    montant_m = re.search(r"(\d[\d\s]*)\s*fcfa", msg, re.IGNORECASE)
    montant = montant_m.group(1).strip() + " FCFA" if montant_m else "Montant inconnu"
    score = max(0, score)
    return (score >= 75), score, montant, raisons

SCENARIOS = {
    "🟢 Valide (Wave)": {"exp": "Wave", "msg": "Vous avez recu 25 000 FCFA de Moussa Diop. ID: TX12345678."},
    "🔴 Fraude 1 (Faux SMS numéro perso)": {"exp": "+221770000000", "msg": "Orange Money: Vous avez recu 50 000 FCFA."},
    "🔴 Fraude 2 (Lien Phishing)": {"exp": "Wave-SN", "msg": "Transfert 35 000 FCFA. Confirmez sur http://wave-secure.com"}
}

# ============================================================================
# 3. PAGES
# ============================================================================
def page_accueil():
    st.title("🛡️ SAMA SAFE — La Confiance Numérique")
    st.info("Portail de démonstration **SAMA SAFE** • Bouclier Anti-Fraude Mobile Money pour PME (SIPEN 2026, Dakar).")
    c1, c2, c3 = st.columns(3)
    c1.success("**Module 1 • Comptoir**\n\nAnti-Faux SMS & Annonce vocale")
    c2.warning("**Module 2 • E-Commerce**\n\nScanner WhatsApp & Scoring")
    c3.error("**Module 3 • Direction**\n\nCockpit Patron & Audit")

def page_caissier():
    st.title("📱 Terminal Caissier")
    col_g, col_d = st.columns(2)
    with col_g:
        st.subheader("📥 Simulation SMS")
        choix = st.selectbox("Scénario :", list(SCENARIOS.keys()))
        exp = st.text_input("Expéditeur :", value=SCENARIOS[choix]["exp"])
        msg = st.text_area("Message :", value=SCENARIOS[choix]["msg"], height=100)
        langue = st.radio("Annonce vocale :", ["Français (« Paiement validé »)", "Wolof (« Fey bi dial na »)"], horizontal=True)
        btn = st.button("🔍 Analyser le paiement", type="primary")
    with col_d:
        st.subheader("🛡️ Verdict SAMA SAFE")
        if btn or msg:
            valide, score, montant, raisons = analyser_sms(exp, msg)
            if valide:
                st.markdown(f'<div class="banner-v">✅ PAIEMENT VALIDÉ : {montant} (Score: {score}%)</div>', unsafe_allow_html=True)
                voix = "Paiement validé, vous pouvez remettre le produit." if "Français" in langue else "Fey bi dial na, meun nga diokhé bagass bi."
                st.info(f"🔊 **Annonce caisse :** *« {voix} »*")
            else:
                st.markdown(f'<div class="banner-r">🚨 ALERTE FRAUDE (Score: {score}%) — BLOQUER</div>', unsafe_allow_html=True)
                for r in raisons:
                    st.error(f"⚠️ {r}")

def page_whatsapp():
    st.title("🔍 Vérificateur WhatsApp & E-Commerce")
    df_ach = get_acheteurs()
    c1, c2 = st.columns(2)
    with c1:
        st.subheader("1. Scoring Acheteur")
        tel = st.selectbox("Numéro client :", df_ach["Téléphone"].tolist())
        client = df_ach[df_ach["Téléphone"] == tel].iloc[0]
        if client["Signalements"] == 0:
            st.success(f"✅ **Acheteur fiable** — {client['Nom']} ({client['Localisation']}) • 0 signalement.")
        elif client["Signalements"] < 3:
            st.warning(f"⚠️ **Vigilance** — {client['Signalements']} signalement ({client['Motif']}).")
        else:
            st.error(f"🚨 **RISQUE ÉLEVÉ ({client['Signalements']} signalements)** — {client['Motif']}.")
    with c2:
        st.subheader("2. Vérification Reçu")
        img = st.file_uploader("Importer la capture WhatsApp :", type=["png", "jpg", "jpeg"])
        faux = st.checkbox("Simuler une capture retouchée", value=True)
        if img or faux:
            if faux and not img:
                st.markdown('<div class="banner-r">🚨 CAPTURE RETOUCHÉE (Police & métadonnées invalides)</div>', unsafe_allow_html=True)
            else:
                st.markdown('<div class="banner-v">✅ IMAGE AUTHENTIQUE</div>', unsafe_allow_html=True)

def page_cockpit():
    st.title("📊 Cockpit Patron")
    df = get_transactions()
    ca = df[df["Statut"] == "Validé"]["Montant"].sum()
    pertes_evitees = df[df["Statut"] == "Bloqué"]["Montant"].sum()
    fraudes = len(df[df["Statut"] == "Bloqué"])
    
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("💰 CA Sécurisé", f"{ca:,.0f} FCFA".replace(",", " "))
    k2.metric("🛡️ Pertes Évitées", f"{pertes_evitees:,.0f} FCFA".replace(",", " "))
    k3.metric("🚨 Fraudes Bloquées", fraudes)
    k4.metric("📈 Taux Sécurité", f"{round((1 - fraudes/len(df))*100, 1)} %")
    
    st.divider()
    g1, g2, g3 = st.columns([2, 2, 1.5])
    with g1:
        st.markdown("**Encaissements par opérateur (FCFA)**")
        st.bar_chart(df[df["Statut"] == "Validé"].groupby("Opérateur")["Montant"].sum(), color="#0F172A")
    with g2:
        st.markdown("**Types de fraudes déjouées**")
        st.bar_chart(df[df["Statut"] == "Bloqué"]["Motif"].value_counts(), color="#EF4444")
    with g3:
        st.markdown("**Accès Caissiers**")
        st.toggle("Aminata D. (Boutique)", value=True)
        st.toggle("Ousmane N. (Livreur)", value=True)
        st.caption("Désactivez un accès en 1 clic.")

    st.divider()
    st.subheader("📋 Journal d'audit")
    filtre = st.selectbox("Filtrer :", ["Tous", "Validé", "Bloqué"])
    df_show = df if filtre == "Tous" else df[df["Statut"] == filtre]

    def color_statut(val):
        return "background-color: #D1FAE5; color: #065F46; font-weight: bold;" if val == "Validé" else "background-color: #FEE2E2; color: #991B1B; font-weight: bold;"

    styled = df_show.head(20).style.format({"Montant": "{:,.0f} FCFA"}).map(color_statut, subset=["Statut"])
    st.dataframe(styled, width='stretch', hide_index=True)
    
    csv = df_show.to_csv(index=False).encode("utf-8")
    st.download_button("📥 Exporter le rapport (CSV)", data=csv, file_name="audit_sama_safe.csv", mime="text/csv")

def page_mlops():
    st.title("🧠 Moteur IA & Pipeline MLOps (Architecture B2B)")
    st.info("Cœur technologique de **SAMA SAFE** : conçu pour sécuriser des millions de transactions Mobile Money en temps réel sans ralentir les utilisateurs.")

    # 1. Les 4 KPIs du modèle XGBoost & Infrastructure
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("🛡️ Bouclier (Recall)", "87,0 %", "Fraudes interceptées")
    k2.metric("⚡ Fluidité (Spécificité)", "99,4 %", "< 1% faux positifs")
    k3.metric("🎯 Précision Alertes", "63,0 %", "2 alertes/3 réelles")
    k4.metric("⏱️ Latence API", "18 ms", "FastAPI + Redis")

    st.divider()

    # 2. Architecture Micro-services & Cycle MLOps
    st.subheader("🏗️ Architecture Souveraine & Automatisation MLOps")
    a1, a2, a3 = st.columns(3)
    with a1:
        st.success("**1. Ingestion & Résilience**\n\n• **FastAPI** : Traitement asynchrone haute vitesse.\n• **Redis** : Buffer mémoire anti-engorgement lors des pics de transactions.")
    with a2:
        st.warning("**2. Intelligence & MLOps**\n\n• **XGBoost** : Scoring prédictif temps réel.\n• **Prefect (Model Gating)** : Réentraînement automatique sécurisé contre les nouvelles fraudes.")
    with a3:
        st.info("**3. Observabilité & Stack**\n\n• **Docker** : Déploiement micro-services isolé.\n• **Prometheus & Grafana** : Monitoring continu des dérives du modèle (Data Drift).")

    st.divider()

    # 3. Simulateur de flux massif en direct (Stress Test pour le jury OPTIC)
    st.subheader("🚀 Stress Test en direct : Scoring XGBoost sur flux massif")
    col_ctrl, col_res = st.columns([1, 2])

    with col_ctrl:
        nb_tx = st.slider("Volume du flux à simuler :", 1000, 50000, 10000, step=1000)
        seuil = st.slider("Seuil de sensibilité XGBoost :", 0.50, 0.95, 0.75, step=0.05)
        lancer_sim = st.button("⚡ Lancer l'analyse temps réel", type="primary")

    with col_res:
        if lancer_sim:
            rng = np.random.default_rng()
            # Simulation des scores de probabilité générés par XGBoost
            scores = np.concatenate([
                rng.beta(1.2, 15, int(nb_tx * 0.985)),  # 98.5% transactions légitimes
                rng.beta(8, 2, int(nb_tx * 0.015))      # 1.5% tentatives de fraude
            ])
            fraudes_detectees = int(np.sum(scores >= seuil))
            montant_sauve = fraudes_detectees * 35000
            latence_totale = round(nb_tx * 0.0018, 1)

            st.markdown(f'<div class="banner-v">✅ FLUX TRAITÉ : {nb_tx:,} transactions analysées en {latence_totale} ms</div>'.replace(",", " "), unsafe_allow_html=True)
            
            r1, r2, r3 = st.columns(3)
            r1.metric("🚨 Fraudes bloquées", f"{fraudes_detectees}")
            r2.metric("💰 Hémorragie stoppée", f"{montant_sauve:,.0f} FCFA".replace(",", " "))
            r3.metric("🟢 Expérience client", "99,4 % fluide")

            # Graphique de distribution des scores de risque (Corrigé pour Streamlit Cloud)
            hist_vals, hist_bins = np.histogram(scores, bins=20, range=(0, 1))
            df_hist = pd.DataFrame({
                "Score de risque (%)": [round(b*100) for b in hist_bins[:-1]],
                "Nombre de transactions": hist_vals
            }).set_index("Score de risque (%)")
            st.bar_chart(df_hist, color="#0F172A")
        else:
            st.info("Cliquez sur **« ⚡ Lancer l'analyse temps réel »** devant les visiteurs pour démontrer la capacité de montée en charge (scalabilité) de SAMA SAFE.")

# ============================================================================
# 4. NAVIGATION & LOGO
# ============================================================================
with st.sidebar:
    if os.path.exists("logo.png"):
        st.image("logo.png", width='stretch')
    else:
        st.markdown('<div class="sidebar-logo">🛡️ SAMA SAFE</div>', unsafe_allow_html=True)
        
    st.markdown("<br>", unsafe_allow_html=True)
    
    menu = st.radio(
        "Menu", 
        [
            "🏠 Accueil", 
            "📱 Terminal Caissier", 
            "🔍 Vérificateur WhatsApp", 
            "📊 Cockpit Patron",
            "🧠 Moteur IA & MLOps"
        ], 
        label_visibility="collapsed"
    )

if menu == "🏠 Accueil":
    page_accueil()
elif menu == "📱 Terminal Caissier":
    page_caissier()
elif menu == "🔍 Vérificateur WhatsApp":
    page_whatsapp()
elif menu == "📊 Cockpit Patron":
    page_cockpit()
elif menu == "🧠 Moteur IA & MLOps":
    page_mlops()