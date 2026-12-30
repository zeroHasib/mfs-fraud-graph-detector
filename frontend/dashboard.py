import streamlit as st
import requests
import pandas as pd
import networkx as nx
import plotly.graph_objects as go
import time

st.set_page_config(page_title="MFS Fraud & Graph Detector", layout="wide")
st.title("🛡️ MFS Real-Time Fraud & Graph Anomaly Dashboard")

API_URL = "http://127.0.0.1:8000"

# সাইডবারে অটো-রিফ্রেশ কন্ট্রোল
auto_refresh = st.sidebar.checkbox("Auto-Refresh Live Feed (Every 2s)", value=True)
st.sidebar.markdown("---")
st.sidebar.info("সিস্টেমটি লাইভ লেনদেন স্ক্যান করছে এবং মিউল অ্যাকাউন্ট নেটওয়ার্ক ম্যাপ তৈরি করছে।")

# API থেকে ডেটা আনা
try:
    response = requests.get(f"{API_URL}/transactions")
    transactions = response.json().get("transactions", [])
except Exception as e:
    st.error("FastAPI সার্ভারটি চালু নেই! দয়া করে ব্যাকএন্ড সার্ভার চালু করো।")
    st.stop()

if not transactions:
    st.warning("এখনো কোনো লাইভ লেনদেন আসেনি। সিমুলেটর স্ক্রিপ্টটি চালু করো!")
else:
    df = pd.DataFrame(transactions)

    # ১. উপরের KPI মেট্রিক কার্ডসমূহ
    col1, col2, col3, col4 = st.columns(4)
    total_tx = len(df)
    fraud_tx = len(df[df["is_fraud"] == True])
    safe_tx = total_tx - fraud_tx
    fraud_amount = df[df["is_fraud"] == True]["amount"].sum()

    col1.metric("মোট স্ক্যান করা লেনদেন", total_tx)
    col2.metric("নিরাপদ লেনদেন (Safe)", safe_tx)
    col3.metric("শনাক্তকৃত জালিয়াতি (Fraud)", fraud_tx, delta_color="inverse")
    col4.metric("আটকানো টাকার পরিমাণ (BDT)", f"৳ {fraud_amount:,.2f}")

    st.markdown("---")

    # ২. বাম পাশে লাইভ টেবিল এবং ডান পাশে নেটওয়ার্ক গ্রাফ
    left_col, right_col = st.columns([1.1, 1.2])

    with left_col:
        st.subheader("📋 লাইভ ট্রানজেকশন ফিড")
        display_df = df[["timestamp", "tx_id", "sender", "receiver", "tx_type", "amount", "risk_score", "status"]]
        
        def highlight_fraud(row):
            return ['background-color: #ffcccc; color: #900000' if row.status == 'HIGH RISK - BLOCK' else '' for _ in row]

        st.dataframe(display_df.style.apply(highlight_fraud, axis=1), height=450, use_container_width=True)

    with right_col:
        st.subheader("🕸️ লেনদেন নেটওয়ার্ক গ্রাফ (Mule Ring Detector)")
        
        # NetworkX দিয়ে গ্রাফ তৈরি
        G = nx.DiGraph()
        for _, row in df.iterrows():
            G.add_edge(row["sender"], row["receiver"], weight=row["amount"], is_fraud=row["is_fraud"])

        pos = nx.spring_layout(G, seed=42, k=0.6)

        edge_x_safe, edge_y_safe = [], []
        edge_x_fraud, edge_y_fraud = [], []

        for u, v, data in G.edges(data=True):
            x0, y0 = pos[u]
            x1, y1 = pos[v]
            if data["is_fraud"]:
                edge_x_fraud.extend([x0, x1, None])
                edge_y_fraud.extend([y0, y1, None])
            else:
                edge_x_safe.extend([x0, x1, None])
                edge_y_safe.extend([y0, y1, None])

        # সাধারণ লেনদেনের লাইন (সবুজ/ধূসর)
        safe_trace = go.Scatter(
            x=edge_x_safe, y=edge_y_safe,
            line=dict(width=1, color='#888'),
            hoverinfo='none', mode='lines', name='Normal Transfer'
        )
        # জালিয়াতি লেনদেনের লাইন (লাল)
        fraud_trace = go.Scatter(
            x=edge_x_fraud, y=edge_y_fraud,
            line=dict(width=2.5, color='#ff2b2b'),
            hoverinfo='none', mode='lines', name='Fraud Ring Path'
        )

        # অ্যাকাউন্ট নোডসমূহ
        node_x, node_y, node_text, node_color = [], [], [], []
        fraud_nodes = set()
        for u, v, data in G.edges(data=True):
            if data["is_fraud"]:
                fraud_nodes.add(u)
                fraud_nodes.add(v)

        for node in G.nodes():
            x, y = pos[node]
            node_x.append(x)
            node_y.append(y)
            node_text.append(f"Account: {node}")
            node_color.append('#ff2b2b' if node in fraud_nodes else '#00cc96')

        node_trace = go.Scatter(
            x=node_x, y=node_y, mode='markers', hoverinfo='text',
            text=node_text, name='Accounts',
            marker=dict(size=10, color=node_color, line_width=1.5)
        )

        fig = go.Figure(data=[safe_trace, fraud_trace, node_trace],
                        layout=go.Layout(
                            showlegend=True, hovermode='closest',
                            margin=dict(b=10, l=10, r=10, t=10),
                            xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
                            yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
                            height=450
                        ))
        st.plotly_chart(fig, use_container_width=True)

if auto_refresh:
    time.sleep(2)
    st.rerun()
