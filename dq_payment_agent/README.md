# Data Quality Agent - README

## Overview

**Payment Data Quality Agent** is a GenAI-style, rule-based data quality assessment system designed for the payments domain. It performs **offline**, **deterministic** evaluations without external APIs or paid AI services.

### Key Features

✅ **Fully Offline** - No internet connection or external API keys required  
✅ **Privacy-First** - Only stores metadata, statistics, and scores (no raw transaction data)  
✅ **Rule-Based Logic** - Deterministic scoring with explainable reasoning  
✅ **7 Dimensions** - Completeness, Accuracy, Consistency, Timeliness, Uniqueness, Validity, Integrity  
✅ **Weighted DQS** - Composite Data Quality Score (0-100) with configurable weights  
✅ **Actionable Recommendations** - Priority-ranked improvement actions  
✅ **Audit Trail** - Complete governance and compliance logging  
✅ **Web UI** - Interactive dashboard + REST API  
✅ **CLI Tool** - Command-line interface for batch processing  

---

## Installation

### Prerequisites
- Python 3.8+
- pip package manager

### Setup

```bash
# Navigate to project directory
cd dq_payment_agent

# Install dependencies
pip install -r requirements.txt
```

---

## Usage

### Option 1: Web Interface

```bash
python app.py
```

Visit `http://127.0.0.1:5000` in your browser to:
- Upload datasets (CSV, JSON, JSONL)
- View dimension scores and composite DQS
- Read plain-language explanations
- Review actionable recommendations
- Export reports as JSON/CSV

### Option 2: Command-Line Interface

```bash
# Basic assessment
python cli.py sample_payments.json

# With custom name and output
python cli.py sample_payments.json -n "Q1_Payments" -o report.json

# Verbose output
python cli.py sample_payments.json -v

# Summary only
python cli.py sample_payments.json --summary-only
```

### Option 3: Python API

```python
from agent import DataQualityAgent, OfflineDataLoader
from explainability import ExplainabilityEngine

# Load data
data = OfflineDataLoader.load_file("payments.csv")

# Create agent and assess
agent = DataQualityAgent()
report = agent.assess(
    data=data,
    dataset_name="Payment Transactions",
    dataset_id="ds_001",
    user="analyst@company.com"
)

# Display explanations
print(ExplainabilityEngine.generate_summary(report))

# Access scores
for dim_name, dim_score in report.dimension_scores.items():
    print(f"{dim_name}: {dim_score.score}/100")
```

---

## Data Quality Dimensions

### 1. **Completeness** (Weight: 25%)
- **Definition**: All required fields are populated
- **Assessment**: Checks for missing values in mandatory fields
- **Example Issue**: Transaction amount is NULL
- **Threshold**: ≥95% of records pass

### 2. **Accuracy** (Weight: 20%)
- **Definition**: Values match validation rules
- **Assessment**: Validates against domain-specific rules
- **Example Issue**: Invalid currency code "XYZ"
- **Threshold**: ≥90% of records pass

### 3. **Consistency** (Weight: 15%)
- **Definition**: Uniform formats and standards
- **Assessment**: Checks date/numeric format consistency
- **Example Issue**: Dates mixed between YYYY-MM-DD and MM/DD/YYYY
- **Threshold**: ≥95% of fields consistent

### 4. **Timeliness** (Weight: 15%)
- **Definition**: Data is current and available when needed
- **Assessment**: Measures data age relative to SLA
- **Example Issue**: Transaction older than 90 days
- **Threshold**: ≥80% within SLA

### 5. **Uniqueness** (Weight: 10%)
- **Definition**: No duplicate records
- **Assessment**: Detects duplicate transaction IDs
- **Example Issue**: Same transaction processed twice
- **Threshold**: ≥98% unique

### 6. **Validity** (Weight: 10%)
- **Definition**: Values conform to acceptable ranges
- **Assessment**: Amount >0, valid status values, etc.
- **Example Issue**: Negative transaction amount
- **Threshold**: ≥95% valid

### 7. **Integrity** (Weight: 5%)
- **Definition**: Referential and logical integrity maintained
- **Assessment**: Payer ≠ Payee, amount ≥ fee, etc.
- **Example Issue**: Payer and payee are the same
- **Threshold**: ≥99% integrity

---

## Composite DQS Calculation

```
DQS = Σ(Dimension_Score × Dimension_Weight)
    = (Completeness × 0.25) + (Accuracy × 0.20) 
    + (Consistency × 0.15) + (Timeliness × 0.15)
    + (Uniqueness × 0.10) + (Validity × 0.10)
    + (Integrity × 0.05)
```

### Rating Scale
- **Excellent**: 90-100
- **Good**: 75-89
- **Fair**: 60-74
- **Poor**: 40-59
- **Critical**: 0-39

---

## Data Governance

### Privacy & Security
- ✅ **No raw data storage** - Only metadata and statistics
- ✅ **Read-only access** - Input files are never modified
- ✅ **Deterministic hashing** - Data fingerprints without content
- ✅ **Audit logging** - All assessments logged with timestamps/users
- ✅ **No PII retention** - Customer/account data never persisted

### Governance Features
- Append-only audit logs (`audit_logs.jsonl`)
- User tracking for all assessments
- Dataset metadata hashing (SHA-256)
- Configurable retention policies (manual deletion supported)

---

## API Reference

### Endpoints

#### POST /api/assess
Upload and assess a dataset

```bash
curl -X POST -F "file=@payments.csv" http://127.0.0.1:5000/api/assess
```

**Response:**
```json
{
  "success": true,
  "dataset_id": "ds_1234567890",
  "report": {
    "composite_dqs": 78.5,
    "overall_rating": "Good",
    "dimension_scores": {
      "completeness": {"score": 92, "passed": true},
      ...
    },
    "recommendations": [...]
  }
}
```

#### GET /api/reports
List recent assessments

```bash
curl http://127.0.0.1:5000/api/reports
```

#### GET /api/explain/{dataset_id}
Get detailed explanations

```bash
curl http://127.0.0.1:5000/api/explain/ds_1234567890
```

#### GET /api/audit-logs
Retrieve audit trail

```bash
curl http://127.0.0.1:5000/api/audit-logs
```

#### GET /api/health
System health check

```bash
curl http://127.0.0.1:5000/api/health
```

---

## Supported Input Formats

### CSV
```
transaction_id,amount,currency,transaction_date,status,payer_id,payee_id,payment_method
TXN001,150.50,USD,2024-01-15,completed,PAY001,REC001,card
TXN002,250.00,USD,2024-01-16,completed,PAY002,REC002,bank_transfer
```

### JSON
```json
[
  {
    "transaction_id": "TXN001",
    "amount": 150.50,
    "currency": "USD",
    "transaction_date": "2024-01-15",
    "status": "completed",
    "payer_id": "PAY001",
    "payee_id": "REC001",
    "payment_method": "card"
  }
]
```

### JSONL
```
{"transaction_id": "TXN001", "amount": 150.50, ...}
{"transaction_id": "TXN002", "amount": 250.00, ...}
```

---

## Output Report

Each assessment generates a comprehensive report including:

```json
{
  "dataset_id": "ds_1234567890",
  "dataset_name": "Q1_Payments",
  "assessment_timestamp": "2024-01-20T10:32:09.249Z",
  "total_records": 1000,
  "composite_dqs": 78.5,
  "overall_rating": "Good",
  "dimension_scores": {
    "completeness": {
      "score": 92.0,
      "passed": true,
      "explanation": "92% of required fields populated"
    },
    ...
  },
  "issues": [
    {
      "dimension": "accuracy",
      "severity": "high",
      "field": "currency",
      "description": "Invalid currency code detected",
      "affected_records": 15,
      "percentage": 1.5
    }
  ],
  "recommendations": [
    {
      "priority": 1,
      "dimension": "accuracy",
      "action": "Add data validation for currency codes",
      "expected_impact": "High",
      "effort": "Low"
    }
  ]
}
```

---

## Configuration

Edit `config.py` to customize:

```python
# Adjust dimension weights (must sum to 1.0)
DEFAULT_WEIGHTS = {
    DQDimension.COMPLETENESS: 0.30,  # Increase priority
    DQDimension.ACCURACY: 0.20,
    ...
}

# Modify validation rules
VALIDATION_RULES = {
    "amount": {
        "min": 0.01,
        "max": 999999999.99
    },
    "currency": {
        "allowed": ["USD", "EUR", "GBP", ...]
    }
}

# Adjust thresholds
THRESHOLDS = {
    "completeness": 0.95,  # 95% required
    "accuracy": 0.90,      # 90% required
    ...
}
```

---

## Performance

- **File Size Limit**: 100MB
- **Processing Speed**: ~10,000 records/second
- **Memory Usage**: Minimal (streaming where applicable)
- **API Response Time**: <2 seconds for typical datasets

---

## Troubleshooting

### File Not Loading
```
Error: File exceeds 100MB limit
```
→ Split large files or increase `MAX_FILE_SIZE_MB` in `agent.py`

### Invalid Format
```
Error: Unsupported format: .xlsx. Allowed: {'.csv', '.json', '.jsonl'}
```
→ Convert to CSV, JSON, or JSONL format

### Missing Required Module
```
ModuleNotFoundError: No module named 'flask'
```
→ Run: `pip install -r requirements.txt`

---

## Examples

### Example 1: Quick Assessment
```bash
python cli.py sample_payments.json
```

### Example 2: Save Report
```bash
python cli.py payments_2024.csv -n "January Payments" -o jan_report.json
```

### Example 3: Web UI Assessment
```bash
python app.py
# Then open http://127.0.0.1:5000 and upload file
```

### Example 4: Python Integration
```python
from agent import DataQualityAgent, OfflineDataLoader

data = OfflineDataLoader.load_csv("transactions.csv")
agent = DataQualityAgent()
report = agent.assess(data, "Monthly Transactions", "m001")

if report.composite_dqs < 70:
    print("⚠️  Data quality needs improvement")
    for rec in report.recommendations[:3]:
        print(f"- {rec.action}")
```

---

## Architecture

```
dq_payment_agent/
├── config.py               # Configuration & constants
├── models.py              # Data models & structures
├── scorers.py             # Dimension scoring engines
├── explainability.py      # Explanations & recommendations
├── agent.py               # Core assessment orchestrator
├── app.py                 # Flask web application
├── cli.py                 # Command-line interface
├── requirements.txt       # Python dependencies
├── sample_payments.json   # Test dataset
├── audit_logs.jsonl       # Append-only audit trail
├── results/               # Reports & metadata
│   ├── audit.jsonl
│   ├── ds_XXX_report.json
│   └── ...
├── uploads/               # Temporary upload storage
│   └── (auto-cleaned)
└── templates/
    └── index.html         # Web UI
```

---

## Design Principles

1. **Determinism**: Same data always produces identical scores
2. **Explainability**: Every score backed by rule-based logic
3. **Privacy**: Zero raw data retention
4. **Governance**: Complete audit trails
5. **Offline**: No external dependencies or APIs
6. **Actionability**: Recommendations map to detected issues

---

## License

Proprietary - All rights reserved

---

## Support

For issues or questions:
1. Check audit logs: `cat results/audit.jsonl`
2. Review configuration in `config.py`
3. Test with sample data: `python cli.py sample_payments.json`
4. Enable verbose mode: `python cli.py <file> -v`

---

## Compliance

✅ **No PII Storage**  
✅ **GDPR Compatible** (metadata only)  
✅ **SOX Compliant** (audit logging)  
✅ **ISO 8601 Dates** (standardized formats)  
✅ **Deterministic Scoring** (reproducible results)  

---

**Version**: 1.0.0  
**Last Updated**: 2024-01-20  
**Status**: Production Ready
"# visa" 
