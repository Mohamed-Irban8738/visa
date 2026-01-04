# Data models for DQ scoring
from dataclasses import dataclass, field, asdict
from typing import Dict, List, Tuple, Optional
from datetime import datetime
from config import DQDimension

@dataclass
class QualityIssue:
    """Represents a specific data quality issue"""
    dimension: str
    severity: str  # "critical", "high", "medium", "low"
    field: str
    description: str
    affected_records: int
    percentage: float
    
    def to_dict(self):
        return asdict(self)

@dataclass
class DimensionScore:
    """Score for a single DQ dimension"""
    dimension: str
    score: float  # 0-100
    raw_metric: float  # 0-1
    threshold: float
    passed: bool
    issues: List[QualityIssue] = field(default_factory=list)
    explanation: str = ""
    
    def to_dict(self):
        return {
            "dimension": self.dimension,
            "score": round(self.score, 2),
            "raw_metric": round(self.raw_metric, 4),
            "threshold": self.threshold,
            "passed": self.passed,
            "issues_count": len(self.issues),
            "explanation": self.explanation
        }

@dataclass
class Recommendation:
    """Action to improve data quality"""
    priority: int  # 1-5 (1 highest)
    dimension: str
    action: str
    expected_impact: str  # "High", "Medium", "Low"
    effort: str  # "Low", "Medium", "High"
    
    def to_dict(self):
        return asdict(self)

@dataclass
class DataQualityReport:
    """Complete data quality assessment"""
    dataset_id: str
    dataset_name: str
    assessment_timestamp: str
    total_records: int
    total_fields: int
    fields_analyzed: List[str]
    
    dimension_scores: Dict[str, DimensionScore] = field(default_factory=dict)
    composite_dqs: float = 0.0
    overall_rating: str = ""
    
    issues: List[QualityIssue] = field(default_factory=list)
    recommendations: List[Recommendation] = field(default_factory=list)
    
    metadata: Dict = field(default_factory=dict)
    
    def to_dict(self):
        return {
            "dataset_id": self.dataset_id,
            "dataset_name": self.dataset_name,
            "assessment_timestamp": self.assessment_timestamp,
            "total_records": self.total_records,
            "total_fields": self.total_fields,
            "fields_analyzed": self.fields_analyzed,
            "dimension_scores": {k: v.to_dict() for k, v in self.dimension_scores.items()},
            "composite_dqs": round(self.composite_dqs, 2),
            "overall_rating": self.overall_rating,
            "issues_count": len(self.issues),
            "recommendations_count": len(self.recommendations),
            "metadata": self.metadata
        }

@dataclass
class AuditLog:
    """Audit trail for assessments"""
    timestamp: str
    action: str
    user: str
    dataset_id: str
    details: Dict
    
    def to_dict(self):
        return asdict(self)
