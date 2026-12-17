import streamlit as st
from supabase import create_client, Client
import pandas as pd
from datetime import datetime, timedelta

# --- 1. VYAY ENGINE (Database Config) ---
# Note: In production, use st.secrets for keys
# hello
URL = "https://fdyxynytdqwzpugxiwmb.supabase.co"
KEY = "sb_publishable_HjLfTBCWVXWPCQNF50i2Ag_bVzjOckU"
supabase: Client = create_client(URL, KEY)

# --- 2. UI THEME & STYLING ---
st.set_page_config(page_title="Vyay Tracker", layout="centered")

st.markdown("""
    <style>
    .stApp { background-color: #0A1A10; color: #E0E0E0; }
    
    /* Compact Centered Header Box based on user sketch */
    .header-container {
        display: flex;
        justify-content: center;
        margin-bottom: 30px;
        margin-top: 10px;
    }
    .header-box {
        border: 2px solid #CCFF00;
        padding: 15px 45px;
        border-radius: 12px;
        text-align: center;
        background: rgba(204, 255, 0, 0.03);
        display: inline-block;
    }
    .brand-vyay {
        font-size: 3.5rem;
        font-weight: 800;
        color: #CCFF00;
        line-height: 1;
        margin: 0;
        letter-spacing: 3px;
    }
    .brand-sub {
        font-size: 1rem;
        color: #2ECC71;
        margin-top: 5px;
        letter-spacing: 1px;
        font-weight: 500;
    }

    /* Metric & UI Styling */
    [data-testid="stMetric"] {
        background: rgba(255, 255, 255, 0.03);
        border: 1px solid rgba(204, 255, 0, 0.1);
        padding: 15px;
        border-radius: 12px;
    }
    .section-label {
        font-weight: bold;
        color: #CCFF00;
        font-size: 1.2rem;
        margin-top: 25px;
        border-bottom: 1px solid rgba(204, 255, 0, 0.2);
        padding-bottom: 5px;
    }
    .stButton>button {
        background: linear-gradient(90deg, #2ECC71 0%, #CCFF00 100%);
        color: #0A1A10;
        border-radius: 8px;
        font-weight: 700;
        width: 100%;
        border: none;
        margin-top: 10px;
    }
    </style>
    """, unsafe_allow_html=True)

# --- 3. DATA LOGIC & FETCHING ---
try:
    # Fetch data from Supabase
    response = supabase.table("expenses").select("*").execute()
    df = pd.DataFrame(response.data)
    
    curr_dt = datetime.now()
    # Default months for dropdown
    month_list = [curr_dt.strftime('%B %Y')]

    if not df.empty:
        # FIX: ISO8601 format to handle May 1st and Timezones
        df['created_at'] = pd.to_datetime(df['created_at'], format='ISO8601', utc=True)
        df['month_year'] = df['created_at'].dt.strftime('%B %Y')
        
        # Update dropdown with months present in DB
        db_months = df['month_year'].unique().tolist()
        month_list = sorted(list(set(month_list + db_months)), 
                            key=lambda x: datetime.strptime(x, '%B %Y'), 
                            reverse=True)
    else:
        # Create empty structure if no data
        df = pd.DataFrame(columns=['amount', 'category', 'note', 'created_at', 'month_year'])

    # --- 4. DISPLAY HEADER ---
    st.markdown('''
        <div class="header-container">
            <div class="header-box">
                <p class="brand-vyay">VYAY</p>
                <p class="brand-sub">Expense Tracker</p>
            </div>
        </div>
    ''', unsafe_allow_html=True)

    # --- 5. SIDEBAR & ANALYTICS ---
    with st.sidebar:
        st.header("Settings")
        selected_month = st.selectbox("View Records For:", month_list)
        # Default budget set to 10,000 as requested
        budget = st.number_input("Monthly Budget (INR)", value=10000)

    # Filter data for selected month
    filtered_df = df[df['month_year'] == selected_month] if not df.empty else df
    total_spent = filtered_df['amount'].sum() if not filtered_df.empty else 0
    remaining = budget - total_spent

    col1, col2 = st.columns(2)
    with col1:
        st.metric("Wallet Balance", f"₹{remaining:,.2f}")
    with col2:
        st.metric("Total Spends", f"₹{total_spent:,.2f}")

    # --- 6. QUICK LOG FORM ---
    st.markdown('<p class="section-label">Quick Log</p>', unsafe_allow_html=True)
    
    with st.form("entry_form", clear_on_submit=True):
        amt = st.number_input("Amount", min_value=0.0, step=10.0)
        cat = st.selectbox("Category", ["Food", "Transport", "Shopping", "Gaming", "Bills", "Other"])
        note = st.text_input("Description (e.g. Dahi, Petrol)")
        date_val = st.date_input("Transaction Date", value=datetime.now())
        submit = st.form_submit_id="Add Transaction"
        
        if st.form_submit_button("Add Transaction"):
            if amt > 0:
                # Insert into Supabase
                supabase.table("expenses").insert({
                    "amount": amt, 
                    "category": cat, 
                    "note": note, 
                    "created_at": date_val.isoformat()
                }).execute()
                st.success("Logged!")
                st.rerun()
            else:
                st.warning("Please enter an amount.")

    # --- 7. HISTORY TABLE ---
    st.markdown('<p class="section-label">History</p>', unsafe_allow_html=True)
    if not filtered_df.empty:
        # Clean display for history
        display_df = filtered_df[['created_at', 'category', 'amount', 'note']].copy()
        display_df['created_at'] = display_df['created_at'].dt.date
        st.dataframe(display_df.sort_values('created_at', ascending=False), use_container_width=True)
    else:
        st.info("No records found for this month.")

except Exception as e:
    st.error(f"Something went wrong: {e}")
