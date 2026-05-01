import streamlit as st
from supabase import create_client, Client
import pandas as pd
from datetime import datetime, timedelta

# --- 1. VYAY ENGINE ---
URL = "https://fdyxynytdqwzpugxiwmb.supabase.co"
KEY = "sb_publishable_HjLfTBCWVXWPCQNF50i2Ag_bVzjOckU"
supabase: Client = create_client(URL, KEY)

# --- 2. RE-BALANCED THEME ---
st.set_page_config(page_title="Vyay Tracker", layout="centered")

st.markdown("""
    <style>
    .stApp { background-color: #0A1A10; color: #E0E0E0; }
    
    /* Balanced Header Box */
    .header-box {
        border: 2px solid #CCFF00;
        padding: 25px 5px;
        border-radius: 15px;
        text-align: center;
        margin-bottom: 30px;
        background: rgba(204, 255, 0, 0.03);
    }
    .brand-vyay {
        font-size: 3.8rem; /* Balanced size */
        font-weight: 900;
        color: #CCFF00;
        line-height: 1;
        margin: 0;
        letter-spacing: 4px;
    }
    .brand-sub {
        font-size: 0.85rem;
        color: #2ECC71;
        text-transform: uppercase;
        letter-spacing: 5px;
        margin-top: 8px;
    }

    [data-testid="stMetric"] {
        background: rgba(255, 255, 255, 0.03);
        border: 1px solid rgba(204, 255, 0, 0.1);
        padding: 15px;
        border-radius: 15px;
        margin-bottom: 12px;
    }

    .section-label {
        font-weight: bold;
        color: #CCFF00;
        font-size: 1.2rem;
        margin-top: 20px;
        border-bottom: 1px solid rgba(204, 255, 0, 0.2);
    }

    .stButton>button {
        background: linear-gradient(90deg, #2ECC71 0%, #CCFF00 100%);
        color: #0A1A10;
        border-radius: 12px;
        font-weight: 800;
        height: 3.5rem;
        border: none;
    }
    </style>
    """, unsafe_allow_html=True)

# --- 3. DATA LOGIC ---
try:
    response = supabase.table("expenses").select("*").execute()
    df = pd.DataFrame(response.data)
    curr_dt = datetime.now()
    month_list = [curr_dt.strftime('%B %Y'), (curr_dt.replace(day=28) + timedelta(days=4)).strftime('%B %Y')]

    if not df.empty:
        df['created_at'] = pd.to_datetime(df['created_at'], format='ISO8601', utc=True)
        df['month_year'] = df['created_at'].dt.strftime('%B %Y')
        db_months = df['month_year'].unique().tolist()
        month_list = sorted(list(set(month_list + db_months)), key=lambda x: datetime.strptime(x, '%B %Y'), reverse=True)
    else:
        df = pd.DataFrame(columns=['amount', 'category', 'note', 'created_at', 'month_year'])

    # --- 4. UI OUTPUT ---
    st.markdown('<div class="header-box"><p class="brand-vyay">VYAY</p><p class="brand-sub">Expense Tracker</p></div>', unsafe_allow_html=True)

    with st.sidebar:
        selected_month = st.selectbox("Select Month", month_list)
        budget = st.number_input("Monthly Goal (INR)", value=10000)

    filtered_df = df[df['month_year'] == selected_month] if not df.empty else df
    total_spent = filtered_df['amount'].sum() if not filtered_df.empty else 0
    remaining = budget - total_spent

    st.metric("Balance in Wallet", f"INR {remaining:,.2f}")
    st.metric("Total Expenses", f"INR {total_spent:,.2f}")
    st.metric("Monthly Goal", f"INR {budget:,.2f}")

    st.markdown('<p class="section-label">Quick Log</p>', unsafe_allow_html=True)
    amt = st.number_input("Amount", min_value=0.0, step=100.0)
    cat = st.selectbox("Category", ["Food", "Transport", "Gaming", "Shopping", "Education", "Other"])
    note = st.text_input("Description", placeholder="E.g. Dinner")
    date = st.date_input("Date", value=datetime.now())

    if st.button("Add Transaction"):
        if amt > 0:
            supabase.table("expenses").insert({"amount": amt, "category": cat, "note": note, "created_at": date.isoformat()}).execute()
            st.rerun()

    st.markdown('<p class="section-label">History</p>', unsafe_allow_html=True)
    if not filtered_df.empty:
        st.dataframe(filtered_df[['created_at', 'category', 'amount', 'note']].sort_values('created_at', ascending=False), use_container_width=True)

except Exception as e:
    st.error(f"Error: {e}")
