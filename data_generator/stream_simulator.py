import pandas as pd
import requests
import time

API_URL = "http://localhost:8000/predict"
df = pd.read_csv("data_generator/mfs_transactions.csv")

# দ্রুত স্ক্যাম চক্র দেখার জন্য কিছু সাধারণ লেনদেন ও স্ক্যাম লেনদেন মিলিয়ে নিচ্ছি
normal_sample = df[df['is_fraud'] == 0].head(30)
fraud_sample = df[df['is_fraud'] == 1].head(21) # ৩টি সম্পূর্ণ স্ক্যাম রিং
stream_df = pd.concat([normal_sample, fraud_sample]).sort_values(by='timestamp')

print("🚀 লাইভ MFS ট্রানজেকশন স্টিমিং শুরু হচ্ছে...")

for _, row in stream_df.iterrows():
    payload = {
        "tx_id": row["tx_id"],
        "sender": str(row["sender"]),
        "receiver": str(row["receiver"]),
        "tx_type": row["tx_type"],
        "amount": float(row["amount"]),
        "timestamp": row["timestamp"]
    }
    try:
        res = requests.post(API_URL, json=payload).json()
        status_icon = "🚨" if res["is_fraud"] else "✅"
        print(f"{status_icon} {res['tx_id']} | {res['sender']} -> {res['receiver']} | ৳{res['amount']} | Risk: {res['risk_score']}%")
    except Exception as e:
        print("API কানেকশন এরর:", e)
        break
    
    time.sleep(0.8) # প্রতি ০.৮ সেকেন্ডে ১টি লেনদেন পাঠাবে

print("✅ The streaming has been completed")
