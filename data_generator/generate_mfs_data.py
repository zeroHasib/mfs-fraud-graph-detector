import pandas as pd
import numpy as np
from faker import Faker
import random
from datetime import datetime, timedelta

fake = Faker()
np.random.seed(42)
random.seed(42)

# ১. ইউজার অ্যাকাউন্ট তৈরি (বাংলাদেশি মোবাইল নাম্বার ফরম্যাটে)
num_users = 1000
operators = ['017', '018', '019', '016', '015', '013']
users = [f"{random.choice(operators)}{random.randint(10000000, 99999999)}" for _ in range(num_users)]

transactions = []
start_time = datetime(2026, 1, 1, 8, 0, 0)

# ২. সাধারণ লেনদেন তৈরি (Normal Transactions - 9,500টি)
for i in range(9500):
    sender, receiver = random.sample(users, 2)
    tx_type = random.choices(['SEND_MONEY', 'CASH_OUT', 'PAYMENT', 'CASH_IN'], weights=[0.4, 0.3, 0.2, 0.1])[0]
    amount = round(random.uniform(100, 15000), 2)
    timestamp = start_time + timedelta(minutes=random.randint(1, 10000))
    
    transactions.append({
        'tx_id': f"TXN{100000 + i}",
        'timestamp': timestamp,
        'sender': sender,
        'receiver': receiver,
        'tx_type': tx_type,
        'amount': amount,
        'is_fraud': 0,
        'fraud_pattern': 'NONE'
    })

# ৩. প্রতারণা চক্র তৈরি (Fraud Rings / Mule Chains - প্রায় ৫০০ লেনদেন)
# প্যাটার্ন: ভিক্টিম থেকে স্ক্যামারের কাছে টাকা যাবে -> সাথে সাথে ৩-৪টি মিউল অ্যাকাউন্টে ভাগ হয়ে -> দ্রুত ক্যাশ-আউট হবে
fraud_id_counter = 9500
for ring in range(100):
    victim = random.choice(users)
    scammer_master = random.choice([u for u in users if u != victim])
    mules = random.sample([u for u in users if u not in [victim, scammer_master]], 3)
    agent = random.choice([u for u in users if u not in [victim, scammer_master] + mules])
    
    base_time = start_time + timedelta(minutes=random.randint(1, 9900))
    stolen_amount = round(random.uniform(20000, 50000), 2)
    
    # ধাপ ক: ভিক্টিম থেকে স্ক্যামারের মূল অ্যাকাউন্টে টাকা যাওয়া (Social Engineering)
    transactions.append({
        'tx_id': f"TXN{100000 + fraud_id_counter}",
        'timestamp': base_time,
        'sender': victim,
        'receiver': scammer_master,
        'tx_type': 'SEND_MONEY',
        'amount': stolen_amount,
        'is_fraud': 1,
        'fraud_pattern': 'SCAM_ENTRY'
    })
    fraud_id_counter += 1
    
    # ধাপ খ: ২-৫ মিনিটের মধ্যে ৩টি মিউল অ্যাকাউন্টে টাকা ভাগ করে পাঠানো (Layering/Smurfing)
    split_amount = round(stolen_amount / 3, 2)
    for idx, mule in enumerate(mules):
        mule_time = base_time + timedelta(minutes=random.randint(1, 4))
        transactions.append({
            'tx_id': f"TXN{100000 + fraud_id_counter}",
            'timestamp': mule_time,
            'sender': scammer_master,
            'receiver': mule,
            'tx_type': 'SEND_MONEY',
            'amount': split_amount,
            'is_fraud': 1,
            'fraud_pattern': 'MULE_SPLIT'
        })
        fraud_id_counter += 1
        
        # ধাপ গ: মিউল অ্যাকাউন্ট থেকে সাথে সাথে এজেন্টের কাছে ক্যাশ-আউট
        cashout_time = mule_time + timedelta(minutes=random.randint(1, 3))
        transactions.append({
            'tx_id': f"TXN{100000 + fraud_id_counter}",
            'timestamp': cashout_time,
            'sender': mule,
            'receiver': agent,
            'tx_type': 'CASH_OUT',
            'amount': split_amount - 50,
            'is_fraud': 1,
            'fraud_pattern': 'RAPID_CASHOUT'
        })
        fraud_id_counter += 1

# ৪. সময় অনুযায়ী সাজিয়ে CSV ফাইলে সেভ করা
df = pd.DataFrame(transactions)
df = df.sort_values(by='timestamp').reset_index(drop=True)
df.to_csv('data_generator/mfs_transactions.csv', index=False)

print("data make succefully done")
print(f"Total transactions: {len(df)}")
print(f"General transaction: {len(df[df['is_fraud'] == 0])}")
print(f"Fraudulent transaction: {len(df[df['is_fraud'] == 1])}")
