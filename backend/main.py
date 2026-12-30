from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import joblib
import pandas as pd
from datetime import datetime

# ১. অ্যাপ এবং সেভ করা AI মডেল লোড করা
app = FastAPI(title="MFS Real-Time Fraud Detection API")

# ফ্রন্টএন্ড থেকে কানেক্ট করার অনুমতি (CORS)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

model = joblib.load("backend/fraud_model.pkl")
feature_cols = joblib.load("backend/feature_cols.pkl")

# রিয়েল-টাইম হিস্ট্রি ট্র্যাক করার জন্য সিম্পল মেমোরি স্টোর
user_history = {}
recent_transactions = []

# ২. ইনপুট লেনদেনের ফরম্যাট নির্ধারণ
class Transaction(BaseModel):
    tx_id: str
    sender: str
    receiver: str
    tx_type: str  # SEND_MONEY, CASH_OUT, PAYMENT, CASH_IN
    amount: float
    timestamp: str = None

@app.get("/")
def home():
    return {"status": "MFS Fraud Detection API is Running!"}

# ৩. রিয়েল-টাইম ফ্রড স্কোরিং এন্ডপয়েন্ট
@app.post("/predict")
def predict_fraud(tx: Transaction):
    now = datetime.fromisoformat(tx.timestamp) if tx.timestamp else datetime.now()
    
    # সেন্ডার ও রিসিভারের হিস্ট্রি আপডেট এবং সময়ের ব্যবধান হিসাব করা
    sender_data = user_history.get(tx.sender, {"count": 0, "last_time": None})
    receiver_data = user_history.get(tx.receiver, {"count": 0, "last_time": None})
    
    sender_tx_count = sender_data["count"] + 1
    receiver_tx_count = receiver_data["count"] + 1
    
    if sender_data["last_time"]:
        time_since_last_tx = (now - sender_data["last_time"]).total_seconds()
    else:
        time_since_last_tx = 99999.0
        
    # মেমোরি আপডেট
    user_history[tx.sender] = {"count": sender_tx_count, "last_time": now}
    user_history[tx.receiver] = {"count": receiver_tx_count, "last_time": receiver_data["last_time"]}
    
    # মডেলের জন্য ইনপুট ডেটা সাজানো
    input_data = {
        'amount': tx.amount,
        'sender_tx_count': sender_tx_count,
        'receiver_tx_count': receiver_tx_count,
        'time_since_last_tx': time_since_last_tx,
        'tx_type_CASH_IN': 1 if tx.tx_type == 'CASH_IN' else 0,
        'tx_type_CASH_OUT': 1 if tx.tx_type == 'CASH_OUT' else 0,
        'tx_type_PAYMENT': 1 if tx.tx_type == 'PAYMENT' else 0,
        'tx_type_SEND_MONEY': 1 if tx.tx_type == 'SEND_MONEY' else 0,
    }
    
    df_input = pd.DataFrame([input_data])[feature_cols]
    
    # AI মডেল দিয়ে প্রেডিকশন ও রিস্ক প্রোবাবিলিটি বের করা
    fraud_prob = float(model.predict_proba(df_input)[0][1])
    is_fraud = bool(fraud_prob >= 0.5)
    
    result = {
        "tx_id": tx.tx_id,
        "sender": tx.sender,
        "receiver": tx.receiver,
        "tx_type": tx.tx_type,
        "amount": tx.amount,
        "timestamp": now.strftime("%Y-%m-%d %H:%M:%S"),
        "risk_score": round(fraud_prob * 100, 2),
        "is_fraud": is_fraud,
        "status": "HIGH RISK - BLOCK" if is_fraud else "SAFE"
    }
    
    # ড্যাশবোর্ডে দেখানোর জন্য সর্বশেষ ১০০টি লেনদেন সেভ রাখা
    recent_transactions.insert(0, result)
    if len(recent_transactions) > 100:
        recent_transactions.pop()
        
    return result

# ৪. ড্যাশবোর্ডের জন্য সাম্প্রতিক লেনদেন ও গ্রাফ ডেটা পাঠানোর এন্ডপয়েন্ট
@app.get("/transactions")
def get_transactions():
    return {"transactions": recent_transactions}
