# Dimension scoring engines
import re
from typing import List, Dict, Tuple, Optional
from datetime import datetime, timedelta
from config import VALIDATION_RULES, SCORE_BOUNDARIES, PAYMENT_FIELDS
from models import QualityIssue, DimensionScore

class DimensionScorer:
    """Base class for dimension scoring"""
    
    @staticmethod
    def normalize_score(raw_metric: float, threshold: float = 0.0) -> Tuple[float, bool]:
        """Convert 0-1 metric to 0-100 score. Passed if >= threshold."""
        score = raw_metric * 100
        passed = raw_metric >= threshold
        return score, passed

class CompletenessScorer(DimensionScorer):
    """Score data completeness (missing fields/values)"""
    
    @staticmethod
    def assess(data: List[Dict], required_fields: List[str]) -> DimensionScore:
        total_cells = len(data) * len(required_fields)
        missing_cells = 0
        missing_by_field = {}
        
        for field in required_fields:
            missing = sum(1 for row in data if not row.get(field))
            missing_by_field[field] = missing
            missing_cells += missing
        
        raw_metric = (total_cells - missing_cells) / total_cells if total_cells > 0 else 1.0
        score, passed = DimensionScorer.normalize_score(raw_metric, threshold=0.95)
        
        issues = []
        for field, count in missing_by_field.items():
            if count > 0:
                pct = (count / len(data)) * 100
                if pct > 5:
                    issues.append(QualityIssue(
                        dimension="completeness",
                        severity="high" if pct > 20 else "medium",
                        field=field,
                        description=f"Missing values in required field",
                        affected_records=count,
                        percentage=round(pct, 2)
                    ))
        
        explanation = f"Dataset has {100-round((missing_cells/total_cells)*100)}% of required fields populated."
        
        return DimensionScore(
            dimension="completeness",
            score=score,
            raw_metric=raw_metric,
            threshold=0.95,
            passed=passed,
            issues=issues,
            explanation=explanation
        )

class AccuracyScorer(DimensionScorer):
    """Score data accuracy (validation against rules)"""
    
    @staticmethod
    def assess(data: List[Dict], validation_map: Dict) -> DimensionScore:
        valid_count = 0
        validation_issues = {}
        
        for idx, row in enumerate(data):
            row_valid = True
            for field, value in row.items():
                if field not in validation_map:
                    continue
                
                if not AccuracyScorer._validate_field(field, value, validation_map[field]):
                    row_valid = False
                    if field not in validation_issues:
                        validation_issues[field] = []
                    validation_issues[field].append(idx)
            
            if row_valid:
                valid_count += 1
        
        raw_metric = valid_count / len(data) if data else 1.0
        score, passed = DimensionScorer.normalize_score(raw_metric, threshold=0.90)
        
        issues = []
        for field, row_indices in validation_issues.items():
            pct = (len(row_indices) / len(data)) * 100
            if pct > 2:  # Only report issues affecting >2% of data
                issues.append(QualityIssue(
                    dimension="accuracy",
                    severity="high" if pct > 10 else "medium",
                    field=field,
                    description=f"Values fail validation rules",
                    affected_records=len(row_indices),
                    percentage=round(pct, 2)
                ))
        
        explanation = f"{round(raw_metric*100, 1)}% of records pass validation rules."
        
        return DimensionScore(
            dimension="accuracy",
            score=score,
            raw_metric=raw_metric,
            threshold=0.90,
            passed=passed,
            issues=issues,
            explanation=explanation
        )
    
    @staticmethod
    def _validate_field(field: str, value, rules: Dict) -> bool:
        """Validate a single field against rules"""
        if value is None or value == "":
            return False
        
        value_str = str(value).strip()
        
        if "allowed" in rules:
            return value_str.upper() in [v.upper() for v in rules["allowed"]]
        
        if field in ["amount", "fee", "tax"]:
            try:
                val = float(value)
                if "min" in rules and val < rules["min"]:
                    return False
                if "max" in rules and val > rules["max"]:
                    return False
                return True
            except (ValueError, TypeError):
                return False
        
        return True

class ConsistencyScorer(DimensionScorer):
    """Score data consistency (uniform formats)"""
    
    @staticmethod
    def assess(data: List[Dict]) -> DimensionScore:
        format_issues = {}
        total_checks = 0
        passed_checks = 0
        
        # Check date formats
        date_fields = [k for k in data[0].keys() if "date" in k.lower()]
        for field in date_fields:
            consistent, issues = ConsistencyScorer._check_date_consistency(data, field)
            total_checks += 1
            if consistent:
                passed_checks += 1
            else:
                format_issues[field] = issues
        
        # Check numeric formats
        numeric_fields = [k for k in data[0].keys() if any(
            x in k.lower() for x in ["amount", "fee", "tax", "price"]
        )]
        for field in numeric_fields:
            consistent, issues = ConsistencyScorer._check_numeric_consistency(data, field)
            total_checks += 1
            if consistent:
                passed_checks += 1
            else:
                format_issues[field] = issues
        
        raw_metric = passed_checks / total_checks if total_checks > 0 else 1.0
        score, passed = DimensionScorer.normalize_score(raw_metric, threshold=0.95)
        
        issues = []
        for field, issue_count in format_issues.items():
            pct = (issue_count / len(data)) * 100
            if pct > 3:
                issues.append(QualityIssue(
                    dimension="consistency",
                    severity="medium" if pct > 10 else "low",
                    field=field,
                    description="Inconsistent formatting",
                    affected_records=issue_count,
                    percentage=round(pct, 2)
                ))
        
        explanation = f"{round(raw_metric*100, 1)}% of fields maintain consistent formats."
        
        return DimensionScore(
            dimension="consistency",
            score=score,
            raw_metric=raw_metric,
            threshold=0.95,
            passed=passed,
            issues=issues,
            explanation=explanation
        )
    
    @staticmethod
    def _check_date_consistency(data: List[Dict], field: str) -> Tuple[bool, int]:
        """Check if date field has consistent format"""
        inconsistent = 0
        date_patterns = [
            r'^\d{4}-\d{2}-\d{2}',  # YYYY-MM-DD
            r'^\d{2}/\d{2}/\d{4}',  # MM/DD/YYYY
            r'^\d{1,2}-\w+-\d{4}',  # D-Mon-YYYY
        ]
        
        detected_pattern = None
        for row in data:
            value = str(row.get(field, ""))
            if not value:
                inconsistent += 1
                continue
            
            matched = any(re.match(pattern, value) for pattern in date_patterns)
            if not matched:
                inconsistent += 1
        
        is_consistent = inconsistent / len(data) < 0.05
        return is_consistent, inconsistent
    
    @staticmethod
    def _check_numeric_consistency(data: List[Dict], field: str) -> Tuple[bool, int]:
        """Check if numeric field has consistent format"""
        inconsistent = 0
        for row in data:
            value = str(row.get(field, ""))
            if not value:
                inconsistent += 1
                continue
            
            try:
                float(value)
            except ValueError:
                inconsistent += 1
        
        is_consistent = inconsistent / len(data) < 0.05
        return is_consistent, inconsistent

class TimelinessScorer(DimensionScorer):
    """Score data timeliness (currency and freshness)"""
    
    @staticmethod
    def assess(data: List[Dict], reference_date: datetime) -> DimensionScore:
        # Analyze data age
        age_issues = 0
        
        date_fields = ["transaction_date", "created_at", "settlement_date"]
        
        for row in data:
            for field in date_fields:
                if field not in row:
                    continue
                
                try:
                    record_date = datetime.fromisoformat(str(row[field]).split('T')[0])
                    age_days = (reference_date - record_date).days
                    
                    # Flag if older than 90 days (for older records, more lenient)
                    if age_days > 90:
                        age_issues += 1
                except (ValueError, AttributeError):
                    pass
        
        raw_metric = 1.0 - (age_issues / len(data)) if data else 1.0
        raw_metric = max(0, min(1, raw_metric))
        score, passed = DimensionScorer.normalize_score(raw_metric, threshold=0.80)
        
        issues = []
        if age_issues > 0:
            pct = (age_issues / len(data)) * 100
            issues.append(QualityIssue(
                dimension="timeliness",
                severity="medium" if pct > 10 else "low",
                field="transaction_date",
                description="Records older than 90 days SLA",
                affected_records=age_issues,
                percentage=round(pct, 2)
            ))
        
        explanation = f"{round(raw_metric*100, 1)}% of data is within acceptable timeliness SLA."
        
        return DimensionScore(
            dimension="timeliness",
            score=score,
            raw_metric=raw_metric,
            threshold=0.80,
            passed=passed,
            issues=issues,
            explanation=explanation
        )

class UniquenessScorer(DimensionScorer):
    """Score uniqueness (duplicate detection)"""
    
    @staticmethod
    def assess(data: List[Dict], key_fields: List[str]) -> DimensionScore:
        seen = set()
        duplicates = 0
        
        for row in data:
            key_tuple = tuple(row.get(field, "") for field in key_fields)
            if key_tuple in seen:
                duplicates += 1
            seen.add(key_tuple)
        
        raw_metric = (len(data) - duplicates) / len(data) if data else 1.0
        score, passed = DimensionScorer.normalize_score(raw_metric, threshold=0.98)
        
        issues = []
        if duplicates > 0:
            pct = (duplicates / len(data)) * 100
            issues.append(QualityIssue(
                dimension="uniqueness",
                severity="high" if pct > 5 else "medium",
                field=",".join(key_fields),
                description="Duplicate records detected",
                affected_records=duplicates,
                percentage=round(pct, 2)
            ))
        
        explanation = f"{round(raw_metric*100, 2)}% of records are unique."
        
        return DimensionScore(
            dimension="uniqueness",
            score=score,
            raw_metric=raw_metric,
            threshold=0.98,
            passed=passed,
            issues=issues,
            explanation=explanation
        )

class ValidityScorer(DimensionScorer):
    """Score validity (value conformance to ranges)"""
    
    @staticmethod
    def assess(data: List[Dict]) -> DimensionScore:
        valid_count = 0
        validity_issues = {}
        
        for row in data:
            row_valid = True
            
            # Check amounts are positive
            if "amount" in row:
                try:
                    amt = float(row["amount"])
                    if amt <= 0:
                        row_valid = False
                        if "amount" not in validity_issues:
                            validity_issues["amount"] = 0
                        validity_issues["amount"] += 1
                except (ValueError, TypeError):
                    row_valid = False
            
            # Check currency codes
            if "currency" in row:
                valid_currencies = ["USD", "EUR", "GBP", "JPY", "CAD", "AUD", "CHF", "CNY", "INR"]
                if str(row["currency"]).upper() not in valid_currencies:
                    row_valid = False
                    if "currency" not in validity_issues:
                        validity_issues["currency"] = 0
                    validity_issues["currency"] += 1
            
            # Check status values
            if "status" in row:
                valid_statuses = ["pending", "completed", "failed", "reversed", "cancelled", "processing"]
                if str(row["status"]).lower() not in valid_statuses:
                    row_valid = False
                    if "status" not in validity_issues:
                        validity_issues["status"] = 0
                    validity_issues["status"] += 1
            
            if row_valid:
                valid_count += 1
        
        raw_metric = valid_count / len(data) if data else 1.0
        score, passed = DimensionScorer.normalize_score(raw_metric, threshold=0.95)
        
        issues = []
        for field, count in validity_issues.items():
            pct = (count / len(data)) * 100
            if pct > 2:
                issues.append(QualityIssue(
                    dimension="validity",
                    severity="high" if pct > 10 else "medium",
                    field=field,
                    description=f"Values outside acceptable range",
                    affected_records=count,
                    percentage=round(pct, 2)
                ))
        
        explanation = f"{round(raw_metric*100, 1)}% of records have valid values."
        
        return DimensionScore(
            dimension="validity",
            score=score,
            raw_metric=raw_metric,
            threshold=0.95,
            passed=passed,
            issues=issues,
            explanation=explanation
        )

class IntegrityScorer(DimensionScorer):
    """Score referential and data integrity"""
    
    @staticmethod
    def assess(data: List[Dict]) -> DimensionScore:
        integrity_issues = 0
        
        for row in data:
            # Check if payer_id and payee_id are different
            if row.get("payer_id") == row.get("payee_id"):
                integrity_issues += 1
            
            # Check if amount matches split if present
            if "amount" in row and "fee" in row:
                try:
                    amount = float(row["amount"])
                    fee = float(row.get("fee", 0))
                    if amount < fee:
                        integrity_issues += 1
                except (ValueError, TypeError):
                    integrity_issues += 1
        
        raw_metric = (len(data) - integrity_issues) / len(data) if data else 1.0
        score, passed = DimensionScorer.normalize_score(raw_metric, threshold=0.99)
        
        issues = []
        if integrity_issues > 0:
            pct = (integrity_issues / len(data)) * 100
            issues.append(QualityIssue(
                dimension="integrity",
                severity="high",
                field="referential_integrity",
                description="Referential or logical integrity violations",
                affected_records=integrity_issues,
                percentage=round(pct, 2)
            ))
        
        explanation = f"{round(raw_metric*100, 2)}% of records maintain data integrity."
        
        return DimensionScore(
            dimension="integrity",
            score=score,
            raw_metric=raw_metric,
            threshold=0.99,
            passed=passed,
            issues=issues,
            explanation=explanation
        )
