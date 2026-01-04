# Data Quality Agent Configuration
import json
from enum import Enum
from dataclasses import dataclass
from typing import Dict, List

class DQDimension(Enum):
    COMPLETENESS = "completeness"
    ACCURACY = "accuracy"
    CONSISTENCY = "consistency"
    TIMELINESS = "timeliness"
    UNIQUENESS = "uniqueness"
    VALIDITY = "validity"
    INTEGRITY = "integrity"

@dataclass
class DimensionWeight:
    dimension: DQDimension
    weight: float
    description: str

# Default weights for payment domain (sum = 1.0)
DEFAULT_WEIGHTS = {
    DQDimension.COMPLETENESS: DimensionWeight(
        DQDimension.COMPLETENESS, 0.25, "All required fields present"
    ),
    DQDimension.ACCURACY: DimensionWeight(
        DQDimension.ACCURACY, 0.20, "Values match authoritative sources"
    ),
    DQDimension.CONSISTENCY: DimensionWeight(
        DQDimension.CONSISTENCY, 0.15, "Uniform formats and standards"
    ),
    DQDimension.TIMELINESS: DimensionWeight(
        DQDimension.TIMELINESS, 0.15, "Data is current and available when needed"
    ),
    DQDimension.UNIQUENESS: DimensionWeight(
        DQDimension.UNIQUENESS, 0.10, "No duplicate records"
    ),
    DQDimension.VALIDITY: DimensionWeight(
        DQDimension.VALIDITY, 0.10, "Values conform to acceptable ranges"
    ),
    DQDimension.INTEGRITY: DimensionWeight(
        DQDimension.INTEGRITY, 0.05, "Referential and data integrity maintained"
    ),
}

# Payment domain field patterns
PAYMENT_FIELDS = {
    "required": [
        "transaction_id", "amount", "currency", "transaction_date",
        "status", "payer_id", "payee_id", "payment_method"
    ],
    "numeric": ["amount", "fee", "tax"],
    "categorical": ["currency", "status", "payment_method", "transaction_type"],
    "datetime": ["transaction_date", "settlement_date", "created_at"],
    "identifier": ["transaction_id", "payer_id", "payee_id", "reference_id"],
}

# Validation rules
VALIDATION_RULES = {
    "amount": {
        "min": 0.01,
        "max": 999999999.99,
        "pattern": r"^\d+(\.\d{2})?$"
    },
    "currency": {
        "allowed": ["USD", "EUR", "GBP", "JPY", "CAD", "AUD", "CHF", "CNY", "INR"]
    },
    "status": {
        "allowed": ["pending", "completed", "failed", "reversed", "cancelled", "processing"]
    },
    "payment_method": {
        "allowed": ["card", "bank_transfer", "wallet", "check", "ach", "wire"]
    },
}

# Threshold configurations
THRESHOLDS = {
    "completeness": 0.95,  # 95% of fields required
    "accuracy": 0.90,      # 90% of validations pass
    "consistency": 0.95,   # 95% consistent format
    "timeliness": 0.80,    # 80% within SLA
    "uniqueness": 0.98,    # 98% unique records
    "validity": 0.95,      # 95% valid values
    "integrity": 0.99,     # 99% referential integrity
}

# Score boundaries for interpretation
SCORE_BOUNDARIES = {
    "excellent": (90, 100),
    "good": (75, 89),
    "fair": (60, 74),
    "poor": (40, 59),
    "critical": (0, 39),
}
