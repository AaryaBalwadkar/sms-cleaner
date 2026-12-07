import xml.etree.ElementTree as ET
import pandas as pd
import re
import json
import spacy
from pathlib import Path

# Load spaCy model
nlp = spacy.load("en_core_web_lg")

# Load and parse XML
base_dir = Path(__file__).parent.resolve()
file_name = base_dir / "backups/sms_backup_877.xml"
tree = ET.parse(file_name)
root = tree.getroot()

sms_data = []
for sms in root.findall('sms'):
    sms_data.append({
        "date": sms.attrib.get("readable_date"),
        "body": sms.attrib.get("body"),
        "type": sms.attrib.get("type"),
    })

df = pd.DataFrame(sms_data)

# Identify rich JSON messages
def is_rich_json(text):
    try:
        json.loads(text)
        return True
    except (json.JSONDecodeError, TypeError):
        return False
    
def extract_message_from_json(raw_json):
    try:
        obj = json.loads(raw_json)

        skip_keys = {
            'orgMsgId', 'orgMsgSendTime', 'postback', 'campaignId',
            'mediaType', 'mediaUrl', 'url', 'image', 'file', 'buttonUrl'
        }

        def is_valid_value(value):
            if not isinstance(value, str):
                return False
            if len(value) < 10:
                return False
            if re.match(r'^[a-f0-9\-]{8,}$', value):  # UUID-like
                return False
            if re.search(r'https?://|\.png|\.jpg|\.pdf', value, re.IGNORECASE):
                return False
            if re.match(r'^\d{4,}$', value):  # pure number
                return False
            if not re.search(r'[a-zA-Z]', value):  # no letters
                return False
            return True

        def collect_strings(d):
            if isinstance(d, str) and is_valid_value(d):
                return [d]
            elif isinstance(d, dict):
                return sum(
                    [collect_strings(v) for k, v in d.items() if k not in skip_keys],
                    []
                )
            elif isinstance(d, list):
                return sum([collect_strings(item) for item in d], [])
            return []

        message_parts = collect_strings(obj)
        message = " ".join(message_parts)
        message = re.sub(r'\s+', ' ', message).strip()

        return message if message else None

    except Exception:
        return None

df['is_rich'] = df['body'].apply(is_rich_json)
df['body'] = df.apply(lambda row: extract_message_from_json(row['body']) if row['is_rich'] else row['body'], axis=1)

# Mask names using spaCy
def mask_names_with_spacy(text):
    doc = nlp(text)
    new_text = text
    offset = 0
    for ent in doc.ents:
        if ent.label_ == "PERSON":
            start = ent.start_char + offset
            end = ent.end_char + offset
            replacement = "[NAME]"
            new_text = new_text[:start] + replacement + new_text[end:]
            offset += len(replacement) - (end - start)
    return new_text

df['body'] = df['body'].apply(mask_names_with_spacy)

# Anonymize other entities
def anonymize_text(text):
    # OTP detection fallback
    if re.search(r"\b\d{4,8}\b", text) and re.search(r"(otp|code|verification|pin|login|auth)", text, re.IGNORECASE):
        text = re.sub(r"\b\d{4,8}\b", "[OTP]", text)
    # URLs
    text = re.sub(r"https?://\S+", "[URL]", text)
    # Amounts
    text = re.sub(r"(?i)(rs\.?|inr|₹)\s*\d+[.,]?\d*", "[AMOUNT]", text)
    # Phone numbers
    text = re.sub(r"\b\d{10,}\b", "[PHONE]", text)
    # Account numbers
    text = re.sub(r"(?i)(Card\s*No\.?|Acct\s*No\.?|A/c\s*No\.?|xx\s*)(\d{3,6})", r"\1[ACCOUNT]", text)
    return text

df['body'] = df['body'].apply(anonymize_text)

# Drop null/empty messages
df = df[df['body'].apply(lambda x: isinstance(x, str) and len(x.strip()) > 0 and x.strip().lower() != "null")]

# Categorize messages
def classify_sms(text):
    lower = text.lower()
    if "[OTP]" in text:
        return "OTP"
    elif any(w in lower for w in ["debited", "credited", "transaction"]):
        return "Transaction"
    elif any(w in lower for w in ["offer", "discount", "promo", "deal", "limited time"]):
        return "Promotional"
    elif any(w in lower for w in ["order", "package", "shipment", "shipped", "tracking"]):
        return "Order/Delivery"
    elif any(w in lower for w in ["recharge", "balance", "data", "validity"]):
        return "Telecom/Recharge"
    elif any(w in lower for w in ["appointment", "booking", "reservation", "meeting"]):
        return "Reminder/Scheduling"
    else:
        return "Unknown"

df['category'] = df['body'].apply(classify_sms)

# Fix type labels
df['type'] = df['type'].map({'1': 'Received', '2': 'Sent'}).fillna('Other')

# Save to one final CSV
output_dir = base_dir / "outputs"
output_dir.mkdir(exist_ok=True)
df.to_csv(output_dir / "sms_combined.csv", index=False, encoding='utf-8')
print("Final dataset saved at:", output_dir / "sms_combined.csv")