import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go

# --- 1. PAGE CONFIGURATION ---
st.set_page_config(
    page_title="Project DataFlow | Executive Board View",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- 2. EXECUTIVE THEME ---
st.markdown("""
    <style>
    /* Global Styles */
    .stApp { background-color: #050505; color: #E0E0E0; font-family: 'Helvetica Neue', sans-serif; }
    
    /* Sidebar */
    [data-testid="stSidebar"] { background-color: #0B0F19; border-right: 1px solid #222; }
    
    /* Metrics */
    div[data-testid="stMetric"] {
        background-color: #111418;
        border: 1px solid #2D333B;
        padding: 20px;
        border-radius: 8px;
        box-shadow: 0 4px 10px rgba(0,0,0,0.5);
    }
    div[data-testid="stMetricValue"] { color: #D4AF37; font-size: 32px; font-weight: 700; }
    div[data-testid="stMetricLabel"] { color: #8B949E; font-size: 14px; text-transform: uppercase; letter-spacing: 1px; }
    
    /* Headers */
    h1, h2, h3 { color: #F0F6FC !important; font-family: 'Georgia', serif; letter-spacing: 0.5px; }
    
    /* Remove Plotly Controls */
    .js-plotly-plot .plotly .modebar { display: none !important; }
    </style>
    """, unsafe_allow_html=True)

# --- 3. SESSION STATE ---
if 'params' not in st.session_state:
    st.session_state['params'] = {
        'premium': 35,
        'beta': 1.79,
        'tgr': 4.0,
        'stock_mix': 36.0 
    }

def set_scenario(mode):
    if mode == 'Base':
        st.session_state['params'] = {'premium': 35, 'beta': 1.79, 'tgr': 4.0, 'stock_mix': 36.0}
    elif mode == 'Optimistic':
        st.session_state['params'] = {'premium': 15, 'beta': 1.20, 'tgr': 6.0, 'stock_mix': 50.0}
    elif mode == 'Pessimistic':
        st.session_state['params'] = {'premium': 55, 'beta': 2.00, 'tgr': -1.0, 'stock_mix': 20.0}

# --- 4. SIDEBAR CONTROLS ---
st.sidebar.markdown("### STRATEGIC SCENARIOS")
c1, c2, c3 = st.sidebar.columns(3)
if c1.button("BASE"): set_scenario('Base')
if c2.button("BULL"): set_scenario('Optimistic')
if c3.button("BEAR"): set_scenario('Pessimistic')

st.sidebar.markdown("---")
st.sidebar.markdown("### VALUATION DRIVERS")

premium_in = st.sidebar.slider("Acquisition Premium (%)", 0, 100, st.session_state['params']['premium'])
beta_in = st.sidebar.slider("Beta (Risk Profile)", 0.5, 2.5, st.session_state['params']['beta'], 0.01)
tgr_in = st.sidebar.slider("Terminal Growth Rate (%)", -2.0, 8.0, st.session_state['params']['tgr'], 0.1)
stock_mix_in = st.sidebar.slider("Stock Consideration (%)", 0, 100, int(st.session_state['params']['stock_mix']))

# --- 5. FINANCIAL CALCULATIONS ---
# Market Data
RF = 0.025
RM = 0.050
KD_PRE = 0.068
TAX = 0.20
DEBT_RATIO = 0.50

# DataFlow Financials
SHARES_D = 97.59
NET_DEBT_D = 2759 - 291  # 2468
NORMALIZED_FCF_TV = 1434.4
FCF_STREAM = [185.5, 244.2, 395.7, 631.8, 959.1] # 2019-2023

# QuantumEdge Financials
SHARES_Q = 100.0
PRICE_Q = 358.60

# A. WACC Calculation
ke = RF + beta_in * (RM - RF)
kd = KD_PRE * (1 - TAX)
wacc = (ke * (1 - DEBT_RATIO)) + (kd * DEBT_RATIO)
if wacc < 0.03: wacc = 0.03

# B. DCF Logic (Targeting ~$507.7 in Base Case)
# 1. PV of Explicit Period
pv_cfs = sum([cf / ((1 + wacc) ** i) for i, cf in enumerate(FCF_STREAM, 1)])

# 2. Terminal Value
g = tgr_in / 100.0
if wacc <= g: denom = 0.001 
else: denom = wacc - g

terminal_val = (NORMALIZED_FCF_TV * (1 + g)) / denom
pv_tv = terminal_val / ((1 + wacc) ** 5)

# 3. Enterprise to Equity to Share Price
enterprise_val_dcf = pv_cfs + pv_tv
equity_val_dcf = enterprise_val_dcf - NET_DEBT_D
implied_share_price = equity_val_dcf / SHARES_D

# C. Deal Mechanics
una_price = 21.74
offer_price = una_price * (1 + premium_in / 100.0)
deal_value = offer_price * SHARES_D

# D. Ownership
stock_portion_value = deal_value * (stock_mix_in / 100.0)
new_shares_issued = stock_portion_value / PRICE_Q
total_shares_post = SHARES_Q + new_shares_issued
ownership_pct = (new_shares_issued / total_shares_post) * 100

# --- 6. DASHBOARD LAYOUT ---
st.title("Project DataFlow: Board Valuation")
st.markdown(f"""
<div style='display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px;'>
    <span style='color: #888;'>Independent Fairness Opinion (FY2018)</span>
    <span style='color: #D4AF37; font-weight: bold; font-size: 20px;'>WACC: {wacc:.2%} | Target Price: ${implied_share_price:.2f}</span>
</div>
""", unsafe_allow_html=True)

# ROW 1: CORE METRICS
c1, c2, c3, c4 = st.columns(4)
c1.metric("Implied DCF Value", f"${implied_share_price:.1f}", 
          delta=f"{((implied_share_price/offer_price)-1)*100:.1f}% vs Offer")
c2.metric("Offer Price (35% Prem)", f"${offer_price:.2f}")
c3.metric("DataFlow Ownership", f"{ownership_pct:.2f}%", f"{stock_mix_in}% Stock Deal")
c4.metric("Intrinsic Enterprise Val", f"${enterprise_val_dcf/1000:.1f}B")

st.markdown("---")

# ROW 2: FAIRNESS GAUGE (CENTER STAGE)
c_gauge, c_empty = st.columns([3, 1]) # Asymmetric layout to emphasize gauge

with c_gauge:
    st.subheader("Fairness Opinion Gauge")
    
    # Calculate max range for gauge dynamically
    max_range = max(800, implied_share_price * 1.2)
    
    fig_gauge = go.Figure(go.Indicator(
        mode = "gauge+number+delta",
        value = implied_share_price,
        domain = {'x': [0, 1], 'y': [0, 1]},
        title = {'text': "Intrinsic Value vs Offer Price", 'font': {'size': 24, 'color': '#E0E0E0'}},
        delta = {'reference': offer_price, 'increasing': {'color': "#238636"}, 'decreasing': {'color': "#DA3633"}},
        gauge = {
            'axis': {'range': [0, max_range], 'tickwidth': 1, 'tickcolor': "white"},
            'bar': {'color': "#D4AF37"}, # Gold bar
            'bgcolor': "#050505",
            'borderwidth': 2,
            'bordercolor': "#333",
            'steps': [
                {'range': [0, offer_price], 'color': '#1E2631'}, # Dark Blue-Grey (Undervalued)
                {'range': [offer_price, max_range], 'color': '#0D1117'} # Black (Upside)
            ],
            'threshold': {
                'line': {'color': "white", 'width': 5},
                'thickness': 0.8,
                'value': offer_price
            }
        }
    ))
    fig_gauge.update_layout(
        height=450, 
        margin=dict(l=40, r=40, t=50, b=20), 
        paper_bgcolor='rgba(0,0,0,0)',
        font={'color': "#E0E0E0", 'family': "Helvetica Neue"}
    )
    st.plotly_chart(fig_gauge, use_container_width=True)

with c_empty:
    # Adding a summary card instead of empty space
    st.markdown("### 📝 Analyst Note")
    st.info(f"""
    At a **{beta_in} Beta** and **{tgr_in}% Growth**, the model suggests the target is currently **{'UNDERVALUED' if implied_share_price > offer_price else 'OVERVALUED'}** by the offer.
    
    **rec:** {'Accept Offer' if implied_share_price < offer_price else 'Negotiate Higher'}
    """)

# ROW 3: OWNERSHIP & SENSITIVITY MATRIX
st.markdown("---")
c_pie, c_table = st.columns([1, 2])

with c_pie:
    st.subheader("Post-Merger Ownership")
    fig_pie = go.Figure(data=[go.Pie(
        labels=['QuantumEdge (Legacy)', 'DataFlow (New)'],
        values=[100 - ownership_pct, ownership_pct],
        hole=.7,
        marker_colors=['#1E2631', '#D4AF37'],
        textinfo='label+percent',
        hoverinfo='label+value+percent'
    )])
    fig_pie.update_layout(
        showlegend=True, 
        legend=dict(orientation="h", y=-0.1),
        height=350, 
        margin=dict(l=20,r=20,t=0,b=0), 
        paper_bgcolor='rgba(0,0,0,0)',
        font={'color': "#E0E0E0"}
    )
    st.plotly_chart(fig_pie, use_container_width=True)

with c_table:
    st.subheader("Sensitivity Matrix: Implied Share Price ($)")
    
    # 2D Heatmap
    betas_2d = np.linspace(beta_in - 0.2, beta_in + 0.2, 5)
    tgrs_2d = np.linspace(tgr_in - 0.5, tgr_in + 0.5, 5)
    
    matrix_data = []
    for g_val in tgrs_2d:
        row = []
        for b_val in betas_2d:
            _k = RF + b_val*(RM-RF)
            _w = (_k * (1 - DEBT_RATIO)) + (kd * DEBT_RATIO)
            _g = g_val / 100.0
            if _w <= _g: val = 0
            else:
                _tv = (NORMALIZED_FCF_TV * (1+_g)) / (_w-_g)
                _ev = pv_cfs + (_tv / ((1+_w)**5))
                val = (_ev - NET_DEBT_D) / SHARES_D
            row.append(val)
        matrix_data.append(row)
        
    fig_hm = go.Figure(data=go.Heatmap(
        z=matrix_data,
        x=[f"Beta {b:.2f}" for b in betas_2d],
        y=[f"Gr {g:.2f}%" for g in tgrs_2d],
        colorscale='Cividis',
        text=[[f"${v:.0f}" for v in r] for r in matrix_data],
        texttemplate="%{text}",
        showscale=False
    ))
    fig_hm.update_layout(
        height=350, 
        margin=dict(l=0,r=0,t=30,b=0), 
        paper_bgcolor='rgba(0,0,0,0)',
        font={'color': "#E0E0E0"},
        xaxis_title="Beta Sensitivity",
        yaxis_title="Growth Sensitivity"
    )
    st.plotly_chart(fig_hm, use_container_width=True)

st.markdown("<div style='text-align: center; margin-top: 50px; color: #444; font-size: 11px; letter-spacing: 1px;'>CONFIDENTIAL | GOLDMAN PARTNERS FY18 | BOARD PRESENTATION DECK</div>", unsafe_allow_html=True)