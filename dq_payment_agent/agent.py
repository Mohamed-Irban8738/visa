# Core data quality assessment engine
import json
import hashlib
from datetime import datetime
from typing import Dict, List, Optional
from config import DEFAULT_WEIGHTS, DQDimension, PAYMENT_FIELDS
from models import DataQualityReport, AuditLog
from scorers import (
    CompletenessScorer, AccuracyScorer, ConsistencyScorer,
    TimelinessScorer, UniquenessScorer, ValidityScorer, IntegrityScorer
)
from explainability import RecommendationEngine, ExplainabilityEngine

class DataQualityAgent:
    """Main orchestrator for data quality assessment"""
    
    def __init__(self, audit_log_path: str = None):
        self.audit_log_path = audit_log_path or "audit_logs.jsonl"
        self.audit_logs: List[AuditLog] = []
    
    def assess(
        self,
        data: List[Dict],
        dataset_name: str,
        dataset_id: str,
        custom_weights: Optional[Dict] = None,
        user: str = "system"
    ) -> DataQualityReport:
        """
        Perform complete data quality assessment on dataset
        
        Args:
            data: List of dictionaries (records)
            dataset_name: Human-readable dataset name
            dataset_id: Unique identifier
            custom_weights: Custom dimension weights (optional)
            user: User performing assessment for audit
        
        Returns:
            DataQualityReport with all scores, issues, and recommendations
        """
        
        # Detect applicable fields
        applicable_fields = self._detect_applicable_fields(data)
        
        # Score each dimension
        dimension_scores = {}
        all_issues = []
        
        # Completeness: check required fields
        completeness = CompletenessScorer.assess(data, PAYMENT_FIELDS["required"])
        dimension_scores["completeness"] = completeness
        all_issues.extend(completeness.issues)
        
        # Accuracy: validate against rules
        validation_map = {field: {} for field in applicable_fields}
        for field in applicable_fields:
            if field == "amount":
                validation_map[field] = {"min": 0.01, "max": 999999999.99}
            elif field == "currency":
                validation_map[field] = {"allowed": ["USD", "EUR", "GBP", "JPY", "CAD", "AUD", "CHF", "CNY", "INR"]}
            elif field == "status":
                validation_map[field] = {"allowed": ["pending", "completed", "failed", "reversed", "cancelled", "processing"]}
        
        accuracy = AccuracyScorer.assess(data, validation_map)
        dimension_scores["accuracy"] = accuracy
        all_issues.extend(accuracy.issues)
        
        # Consistency: format consistency
        consistency = ConsistencyScorer.assess(data)
        dimension_scores["consistency"] = consistency
        all_issues.extend(consistency.issues)
        
        # Timeliness: data freshness
        timeliness = TimelinessScorer.assess(data, datetime.now())
        dimension_scores["timeliness"] = timeliness
        all_issues.extend(timeliness.issues)
        
        # Uniqueness: duplicate detection
        key_fields = ["transaction_id"] if "transaction_id" in applicable_fields else list(applicable_fields)[:3]
        uniqueness = UniquenessScorer.assess(data, key_fields)
        dimension_scores["uniqueness"] = uniqueness
        all_issues.extend(uniqueness.issues)
        
        # Validity: value range validation
        validity = ValidityScorer.assess(data)
        dimension_scores["validity"] = validity
        all_issues.extend(validity.issues)
        
        # Integrity: referential and logical integrity
        integrity = IntegrityScorer.assess(data)
        dimension_scores["integrity"] = integrity
        all_issues.extend(integrity.issues)
        
        # Calculate composite DQS (weighted average)
        weights = custom_weights or self._get_default_weights()
        composite_dqs = self._calculate_composite_dqs(dimension_scores, weights)
        
        # Determine overall rating
        overall_rating = self._get_rating(composite_dqs)
        
        # Generate recommendations
        recommendations = RecommendationEngine.generate(dimension_scores)
        
        # Build report
        report = DataQualityReport(
            dataset_id=dataset_id,
            dataset_name=dataset_name,
            assessment_timestamp=datetime.now().isoformat(),
            total_records=len(data),
            total_fields=len(applicable_fields),
            fields_analyzed=applicable_fields,
            dimension_scores=dimension_scores,
            composite_dqs=composite_dqs,
            overall_rating=overall_rating,
            issues=all_issues,
            recommendations=recommendations,
            metadata={
                "weights_used": {(k.value if hasattr(k, 'value') else k): v.weight for k, v in weights.items()},
                "data_hash": self._hash_data_metadata(data),
                "assessment_duration_ms": 0,
            }
        )
        
        # Log audit trail
        self._log_audit(
            action="ASSESSMENT_COMPLETED",
            user=user,
            dataset_id=dataset_id,
            details={
                "composite_dqs": composite_dqs,
                "total_issues": len(all_issues),
                "records_analyzed": len(data)
            }
        )
        
        return report
    
    def _detect_applicable_fields(self, data: List[Dict]) -> List[str]:
        """Detect applicable dimensions based on available fields"""
        if not data:
            return []
        
        return list(data[0].keys())
    
    def _get_default_weights(self) -> Dict:
        """Get default weights for payment domain"""
        return DEFAULT_WEIGHTS
    
    def _calculate_composite_dqs(
        self,
        dimension_scores: Dict,
        weights: Dict
    ) -> float:
        """Calculate weighted composite DQS (0-100)"""
        weighted_sum = 0.0
        weight_sum = 0.0
        
        for dimension_enum, weight_obj in weights.items():
            dim_name = dimension_enum.value
            if dim_name in dimension_scores:
                weighted_sum += dimension_scores[dim_name].score * weight_obj.weight
                weight_sum += weight_obj.weight
        
        return weighted_sum / weight_sum if weight_sum > 0 else 0.0
    
    def _get_rating(self, score: float) -> str:
        """Get rating category for composite score"""
        if score >= 90:
            return "Excellent"
        elif score >= 75:
            return "Good"
        elif score >= 60:
            return "Fair"
        elif score >= 40:
            return "Poor"
        else:
            return "Critical"
    
    def _hash_data_metadata(self, data: List[Dict]) -> str:
        """Create hash of data metadata (not raw data for privacy)"""
        # Only hash structure, not content
        metadata = {
            "record_count": len(data),
            "field_names": sorted(list(data[0].keys())) if data else [],
            "first_record_fields": len(data[0]) if data else 0
        }
        metadata_str = json.dumps(metadata, sort_keys=True)
        return hashlib.sha256(metadata_str.encode()).hexdigest()[:16]
    
    def _log_audit(self, action: str, user: str, dataset_id: str, details: Dict):
        """Log assessment action for audit trail"""
        log_entry = AuditLog(
            timestamp=datetime.now().isoformat(),
            action=action,
            user=user,
            dataset_id=dataset_id,
            details=details
        )
        self.audit_logs.append(log_entry)
        self._write_audit_log(log_entry)
    
    def _write_audit_log(self, log_entry: AuditLog):
        """Persist audit log (append-only)"""
        try:
            with open(self.audit_log_path, "a") as f:
                f.write(json.dumps(log_entry.to_dict()) + "\n")
        except Exception as e:
            print(f"Warning: Failed to write audit log: {e}")

class OfflineDataLoader:
    """Load data from files with strict governance"""
    
    ALLOWED_FORMATS = {".csv", ".json", ".jsonl"}
    MAX_FILE_SIZE_MB = 100
    
    @staticmethod
    def load_csv(file_path: str) -> List[Dict]:
        """Load CSV file (read-only)"""
        import csv
        
        # Check file size
        import os
        if os.path.getsize(file_path) > OfflineDataLoader.MAX_FILE_SIZE_MB * 1024 * 1024:
            raise ValueError(f"File exceeds {OfflineDataLoader.MAX_FILE_SIZE_MB}MB limit")
        
        data = []
        with open(file_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                data.append(row)
        
        return data
    
    @staticmethod
    def load_json(file_path: str) -> List[Dict]:
        """Load JSON array file (read-only)"""
        import os
        
        # Check file size
        if os.path.getsize(file_path) > OfflineDataLoader.MAX_FILE_SIZE_MB * 1024 * 1024:
            raise ValueError(f"File exceeds {OfflineDataLoader.MAX_FILE_SIZE_MB}MB limit")
        
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read().strip()
            data = json.loads(content)
        
        if not isinstance(data, list):
            raise ValueError(f"JSON must be an array of objects, got {type(data).__name__}")
        
        return data
    
    @staticmethod
    def load_jsonl(file_path: str) -> List[Dict]:
        """Load JSONL file (read-only)"""
        import os
        
        # Check file size
        if os.path.getsize(file_path) > OfflineDataLoader.MAX_FILE_SIZE_MB * 1024 * 1024:
            raise ValueError(f"File exceeds {OfflineDataLoader.MAX_FILE_SIZE_MB}MB limit")
        
        data = []
        with open(file_path, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    data.append(json.loads(line))
        
        return data
    
    @staticmethod
    def load_file(file_path: str) -> List[Dict]:
        """Auto-detect format and load file"""
        import os
        
        _, ext = os.path.splitext(file_path)
        
        if ext.lower() == ".csv":
            return OfflineDataLoader.load_csv(file_path)
        elif ext.lower() == ".json":
            return OfflineDataLoader.load_json(file_path)
        elif ext.lower() == ".jsonl":
            return OfflineDataLoader.load_jsonl(file_path)
        else:
            raise ValueError(f"Unsupported format: {ext}. Allowed: {OfflineDataLoader.ALLOWED_FORMATS}")
