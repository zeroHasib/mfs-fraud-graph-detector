import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, confusion_matrix
import joblib

# ১. ডেটা লোড করা
df = pd.read_csv('data_generator/mfs_transactions.csv')
df['timestamp'] = pd.to_datetime(df['timestamp'])
df = df.sort_values('timestamp').reset_index(drop=True)

# ২. ফিচার ইঞ্জিনিয়ারিং (সময় ও আচরণগত বৈশিষ্ট্য বের করা)
# সেন্ডার কতবার টাকা পাঠাচ্ছে এবং রিসিভার কতবার পাচ্ছে
df['sender_tx_count'] = df.groupby('sender').cumcount() + 1
df['receiver_tx_count'] = df.groupby('receiver').cumcount() + 1

# আগের লেনদেনের সাথে সময়ের পার্থক্য (সেকেন্ডে) - দ্রুত হাতবদল ধরার জন্য
df['time_since_last_tx'] = df.groupby('sender')['timestamp'].diff().dt.total_seconds().fillna(99999)

# লেনদেনের ধরনকে সংখ্যায় রূপান্তর (One-Hot Encoding)
df = pd.get_dummies(df, columns=['tx_type'], drop_first=False)

# মডেল ট্রেইনিংয়ের জন্য দরকারি কলামগুলো বেছে নেওয়া
feature_cols = [
    'amount', 'sender_tx_count', 'receiver_tx_count', 'time_since_last_tx',
    'tx_type_CASH_IN', 'tx_type_CASH_OUT', 'tx_type_PAYMENT', 'tx_type_SEND_MONEY'
]

# কোনো কলাম মিসিং থাকলে ০ বসানো
for col in feature_cols:
    if col not in df.columns:
        df[col] = 0

X = df[feature_cols]
y = df['is_fraud']

# ৩. ট্রেন এবং টেস্ট ডেটা ভাগ করা (৮০% ট্রেন, ২০% টেস্ট)
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)

# ৪. মডেল ট্রেইন করা (Imbalanced ডেটার জন্য class_weight='balanced' ব্যবহার করা হয়েছে)
print("AI model train..")
model = RandomForestClassifier(n_estimators=100, class_weight='balanced', random_state=42)
model.fit(X_train, y_train)

# ৫. মডেলের পারফরম্যান্স যাচাই করা
y_pred = model.predict(X_test)
print("\n--- model result (Classification Report) ---")
print(classification_report(y_test, y_pred))

# ৬. মডেল এবং ফিচার লিস্ট সেভ করা (FastAPI তে ব্যবহারের জন্য)
joblib.dump(model, 'backend/fraud_model.pkl')
joblib.dump(feature_cols, 'backend/feature_cols.pkl')
print("succesfully model 'backend/fraud_model.pkl' save ")
