# Deployment Guide - Payment Data Quality Agent

## Quick Start (5 minutes)

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Test CLI
```bash
python cli.py sample_payments.json -o test_report.json
```

### 3. Launch Web UI
```bash
python app.py
```

Visit: `http://127.0.0.1:5000`

---

## Production Deployment

### Option A: Docker (Recommended)

Create `Dockerfile`:
```dockerfile
FROM python:3.10-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV FLASK_APP=app.py
EXPOSE 5000

CMD ["python", "app.py"]
```

Build & Run:
```bash
docker build -t dq-agent .
docker run -p 5000:5000 -v $(pwd)/results:/app/results dq-agent
```

### Option B: Systemd Service (Linux)

Create `/etc/systemd/system/dq-agent.service`:
```ini
[Unit]
Description=Payment Data Quality Agent
After=network.target

[Service]
Type=simple
User=dq-agent
WorkingDirectory=/opt/dq-agent
ExecStart=/usr/bin/python3 /opt/dq-agent/app.py
Restart=on-failure
Environment="PYTHONUNBUFFERED=1"

[Install]
WantedBy=multi-user.target
```

Enable:
```bash
sudo systemctl daemon-reload
sudo systemctl enable dq-agent
sudo systemctl start dq-agent
```

### Option C: Windows Service

Use NSSM (Non-Sucking Service Manager):
```batch
nssm install DQAgent "C:\Python\python.exe" "C:\dq_payment_agent\app.py"
nssm start DQAgent
```

---

## Configuration for Production

### 1. Security Hardening

Update `app.py`:
```python
app.run(
    debug=False,
    host="0.0.0.0",
    port=5000,
    ssl_context='adhoc'  # or ('cert.pem', 'key.pem')
)
```

### 2. Storage Paths

Create persistent volume:
```bash
mkdir -p /var/dq-agent/{results,uploads,logs}
chmod 750 /var/dq-agent
```

Update `agent.py`:
```python
audit_log_path = "/var/dq-agent/audit.jsonl"
UPLOAD_FOLDER = "/var/dq-agent/uploads"
RESULTS_FOLDER = "/var/dq-agent/results"
```

### 3. Rate Limiting

Add to `app.py`:
```python
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

limiter = Limiter(
    app=app,
    key_func=get_remote_address,
    default_limits=["200 per day", "50 per hour"]
)

@app.route("/api/assess", methods=["POST"])
@limiter.limit("10 per hour")
def assess_data():
    ...
```

### 4. Logging Configuration

Create `logging.yaml`:
```yaml
version: 1
disable_existing_loggers: false
formatters:
  standard:
    format: '[%(asctime)s] %(name)s - %(levelname)s - %(message)s'
handlers:
  file:
    class: logging.handlers.RotatingFileHandler
    filename: /var/dq-agent/logs/app.log
    maxBytes: 10485760  # 10MB
    backupCount: 10
    formatter: standard
root:
  level: INFO
  handlers: [file]
```

---

## Monitoring & Maintenance

### 1. Health Checks
```bash
curl http://localhost:5000/api/health
```

### 2. Log Monitoring
```bash
tail -f /var/dq-agent/logs/app.log
```

### 3. Audit Trail Review
```bash
# Last 10 assessments
tail -10 /var/dq-agent/audit.jsonl | jq .

# By user
grep '"user": "analyst@company.com"' /var/dq-agent/audit.jsonl | jq .

# By timestamp range
cat /var/dq-agent/audit.jsonl | jq 'select(.timestamp >= "2024-01-20")'
```

### 4. Backup & Retention

Create backup script:
```bash
#!/bin/bash
BACKUP_DIR="/backups/dq-agent"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)

# Backup reports
tar -czf "$BACKUP_DIR/reports_$TIMESTAMP.tar.gz" \
  /var/dq-agent/results/

# Backup audit logs
cp /var/dq-agent/audit.jsonl \
  "$BACKUP_DIR/audit_$TIMESTAMP.jsonl"

# Cleanup old files (>90 days)
find "$BACKUP_DIR" -name "*.tar.gz" -mtime +90 -delete
find "$BACKUP_DIR" -name "audit_*.jsonl" -mtime +90 -delete
```

Schedule with cron:
```bash
0 2 * * * /opt/dq-agent/backup.sh
```

---

## Performance Tuning

### 1. Worker Processes

Update `app.py` to use Gunicorn:
```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

### 2. Database-Backed Storage

Migrate from JSON to database:
```python
# Install
pip install sqlalchemy

# Update agent.py
from sqlalchemy import create_engine
engine = create_engine('postgresql://user:pass@localhost/dq_agent')

# Save reports to DB instead of JSON
session.add(ReportRecord(dataset_id, composite_dqs, ...))
```

### 3. Caching

Add caching for recent assessments:
```python
from flask_caching import Cache

cache = Cache(app, config={'CACHE_TYPE': 'simple'})

@app.route("/api/reports")
@cache.cached(timeout=300)  # 5 min cache
def list_reports():
    ...
```

---

## Integrations

### 1. Database Tables

Load directly from database:
```python
import pandas as pd
import sqlalchemy

# In agent.py
def load_from_database(connection_string, table_name):
    engine = sqlalchemy.create_engine(connection_string)
    df = pd.read_sql_table(table_name, engine)
    return df.to_dict(orient='records')

data = load_from_database(
    'postgresql://user:pass@localhost/payments',
    'transactions'
)
```

### 2. Slack Notifications

```python
from slack_sdk import WebClient

def notify_quality_alert(report, slack_token):
    client = WebClient(token=slack_token)
    
    if report.composite_dqs < 70:
        client.chat_postMessage(
            channel="#data-quality",
            text=f"⚠️ Data Quality Alert: {report.dataset_name} scored {report.composite_dqs:.1f}/100"
        )
```

### 3. Data Warehouse Integration

```python
# Persist reports to data warehouse
def save_to_warehouse(report, bq_client):
    rows = [{
        'assessment_id': report.dataset_id,
        'dataset_name': report.dataset_name,
        'timestamp': report.assessment_timestamp,
        'composite_dqs': report.composite_dqs,
        'dimension': dim,
        'score': score.score
    } for dim, score in report.dimension_scores.items()]
    
    bq_client.insert_rows_json('data_quality.assessments', rows)
```

---

## Security Checklist

- [ ] TLS/SSL enabled for HTTPS
- [ ] API authentication (OAuth2/API Keys)
- [ ] Input validation on all endpoints
- [ ] Rate limiting configured
- [ ] Audit logs encrypted at rest
- [ ] File uploads scanned for malware
- [ ] Database credentials in environment vars
- [ ] Sensitive config removed from source
- [ ] CORS properly configured
- [ ] Regular security patching schedule

---

## Troubleshooting

### Issue: High Memory Usage
```python
# Implement streaming for large files
def assess_large_file(file_path, chunk_size=10000):
    chunks = []
    with open(file_path) as f:
        for chunk in read_json_chunks(f, chunk_size):
            result = agent.assess(chunk)
            # Aggregate results
    return aggregate_results(chunks)
```

### Issue: Slow Assessment
```python
# Add caching layer
from functools import lru_cache

@lru_cache(maxsize=100)
def get_dimension_score(dataset_hash, dimension):
    # Cache results
```

### Issue: Audit Log Too Large
```bash
# Compress old logs
gzip /var/dq-agent/audit.jsonl.2024-01-*

# Archive to cold storage
tar -czf audit_backup_2024-01.tar.gz \
  /var/dq-agent/audit.jsonl.2024-01*
```

---

## Testing

### Unit Tests
```bash
pytest tests/test_scorers.py -v
pytest tests/test_agent.py -v
```

### Integration Tests
```bash
pytest tests/test_integration.py -v --cov=agent,scorers,explainability
```

### Load Testing
```bash
# Using Apache Bench
ab -n 1000 -c 10 http://localhost:5000/api/health

# Using Locust
pip install locust
locust -f tests/load_test.py --headless -u 100 -r 10
```

---

## Compliance & Auditing

### Data Retention Policy

```python
def cleanup_old_assessments(days=90):
    import os
    from datetime import datetime, timedelta
    
    cutoff = datetime.now() - timedelta(days=days)
    
    for filename in os.listdir(RESULTS_FOLDER):
        if not filename.endswith('_report.json'):
            continue
        
        filepath = os.path.join(RESULTS_FOLDER, filename)
        file_time = datetime.fromtimestamp(os.path.getctime(filepath))
        
        if file_time < cutoff:
            os.remove(filepath)  # or archive
```

### Compliance Report Generation

```python
def generate_compliance_report(start_date, end_date):
    """Generate SOX/HIPAA compliance report"""
    audit_records = load_audit_logs(start_date, end_date)
    
    report = {
        'period': f'{start_date} to {end_date}',
        'total_assessments': len(audit_records),
        'assessments_by_user': count_by_field(audit_records, 'user'),
        'assessments_by_dataset': count_by_field(audit_records, 'dataset_id'),
        'access_attempts': len([r for r in audit_records if r['action'] == 'ACCESS']),
        'modifications': len([r for r in audit_records if r['action'] == 'MODIFY']),
    }
    
    return report
```

---

## Version Control

Keep in git (but exclude):
```gitignore
results/
uploads/
__pycache__/
*.pyc
.env
instance/
audit_logs.jsonl
```

---

## Next Steps

1. **Test with your data** - Use sample CSV/JSON
2. **Deploy to dev environment** - Follow Option A/B/C
3. **Configure monitoring** - Set up health checks & alerts
4. **Integrate with systems** - Connect to databases/data warehouse
5. **Train users** - Document API & web UI for team
6. **Monitor & iterate** - Collect feedback, refine rules

---

**Support**: Review logs, check config.py, test with sample_payments.json
