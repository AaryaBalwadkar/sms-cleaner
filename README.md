# SMS Cleaner

A data engineering project to parse, anonymize, and categorize Android SMS backup XML files.

## What it does

- Parses SMS records from an Android XML backup into a pandas DataFrame
- Extracts embedded rich JSON message bodies from SMS payloads
- Masks personally identifiable information (PII):
  - Person names via spaCy NER
  - OTPs, URLs, INR amounts, phone numbers, account numbers via regex
- Classifies messages into categories:
  - OTP, Transaction, Promotional, Order/Delivery, Telecom/Recharge, Reminder
- Outputs a cleaned, structured CSV ready for analysis

## Tech stack

Python · pandas · xml.etree.ElementTree · spaCy · Regex

## Quick start

```bash
# Clone the repository
git clone https://github.com/AaryaBalwadkar/sms-cleaner.git
cd sms-cleaner

# Install dependencies
pip install -r requirements.txt

# Download spaCy English model
python -m spacy download en_core_web_lg

# Place your own Android SMS backup XML at backups/sms_backup.xml
# (Real backup files are gitignored and must not be committed)

# Run the parser
python parse_sms.py
```

## Output

`outputs/sms_combined.csv` — cleaned, categorized, PII-masked SMS dataset with columns:
`date`, `body`, `type`, `is_rich`, `category`

## Privacy

This project processes personal SMS data. Real backup XMLs and generated CSVs contain PII and are **excluded from version control** via `.gitignore`. Never commit real SMS backups to a public repository.
