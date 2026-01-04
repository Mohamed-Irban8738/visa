# GenAI-style recommendation generation
from typing import List, Dict
from models import Recommendation, QualityIssue, DimensionScore

class RecommendationEngine:
    """Generates actionable recommendations based on detected issues"""
    
    RECOMMENDATION_TEMPLATES = {
        "completeness": {
            "high": [
                {
                    "action": "Implement mandatory field validation at data entry points",
                    "expected_impact": "High",
                    "effort": "Medium",
                    "description": "Enforce required field population before record submission"
                },
                {
                    "action": "Add data imputation rules for {field}",
                    "expected_impact": "Medium",
                    "effort": "Medium",
                    "description": "Use business logic to populate missing values (e.g., default statuses)"
                },
                {
                    "action": "Create ETL validation step to reject incomplete records",
                    "expected_impact": "High",
                    "effort": "Low",
                    "description": "Add pre-import quality check to catch missing data upstream"
                },
            ],
            "medium": [
                {
                    "action": "Review source data collection process for {field}",
                    "expected_impact": "Medium",
                    "effort": "Low",
                    "description": "Audit upstream systems for gaps in data capture"
                },
            ]
        },
        "accuracy": {
            "high": [
                {
                    "action": "Implement cross-reference validation against authoritative sources",
                    "expected_impact": "High",
                    "effort": "High",
                    "description": "Validate {field} against master data or external systems"
                },
                {
                    "action": "Add data cleansing rules for {field}",
                    "expected_impact": "High",
                    "effort": "Medium",
                    "description": "Implement standardization and normalization logic"
                },
                {
                    "action": "Review and update validation rules for {field}",
                    "expected_impact": "Medium",
                    "effort": "Low",
                    "description": "Assess if current rules are too strict or outdated"
                },
            ],
            "medium": [
                {
                    "action": "Add data quality monitoring alerts for {field}",
                    "expected_impact": "Medium",
                    "effort": "Low",
                    "description": "Implement threshold-based alerts for validation failures"
                },
            ]
        },
        "consistency": {
            "high": [
                {
                    "action": "Standardize date formats to ISO 8601 (YYYY-MM-DD)",
                    "expected_impact": "High",
                    "effort": "Medium",
                    "description": "Enforce consistent datetime formatting across all sources"
                },
                {
                    "action": "Apply data normalization for numeric fields",
                    "expected_impact": "High",
                    "effort": "Medium",
                    "description": "Convert all numeric values to consistent decimal precision"
                },
                {
                    "action": "Create formatting transformation layer in ETL",
                    "expected_impact": "High",
                    "effort": "Medium",
                    "description": "Normalize all input formats before data warehouse ingestion"
                },
            ],
            "medium": [
                {
                    "action": "Document expected data formats and share with source teams",
                    "expected_impact": "Medium",
                    "effort": "Low",
                    "description": "Create data dictionary and formatting guidelines"
                },
            ]
        },
        "timeliness": {
            "high": [
                {
                    "action": "Reduce data latency from source systems",
                    "expected_impact": "High",
                    "effort": "High",
                    "description": "Implement real-time or more frequent data pipelines"
                },
                {
                    "action": "Set up SLA monitoring for transaction processing",
                    "expected_impact": "High",
                    "effort": "Medium",
                    "description": "Track end-to-end processing time and escalate delays"
                },
            ],
            "medium": [
                {
                    "action": "Archive old records separately to focus on current data",
                    "expected_impact": "Medium",
                    "effort": "Low",
                    "description": "Move historical data to appropriate time-partitioned storage"
                },
            ]
        },
        "uniqueness": {
            "high": [
                {
                    "action": "Implement duplicate detection and deduplication process",
                    "expected_impact": "High",
                    "effort": "Medium",
                    "description": "Add unique constraints and merge duplicate records"
                },
                {
                    "action": "Review source systems for duplicate generation",
                    "expected_impact": "High",
                    "effort": "Medium",
                    "description": "Identify if duplicates originate upstream or in ETL"
                },
                {
                    "action": "Create idempotent ETL logic to prevent re-ingestion duplicates",
                    "expected_impact": "High",
                    "effort": "Low",
                    "description": "Add transaction ID checks and skip already-processed records"
                },
            ],
            "medium": [
                {
                    "action": "Add duplicate monitoring dashboard",
                    "expected_impact": "Medium",
                    "effort": "Low",
                    "description": "Track duplicate metrics over time"
                },
            ]
        },
        "validity": {
            "high": [
                {
                    "action": "Review and update validation rules for {field}",
                    "expected_impact": "High",
                    "effort": "Low",
                    "description": "Ensure rules match current business requirements"
                },
                {
                    "action": "Implement domain-specific validators for {field}",
                    "expected_impact": "High",
                    "effort": "Medium",
                    "description": "Add business logic validation (e.g., amount limits, valid status transitions)"
                },
                {
                    "action": "Add value range constraints in database schema",
                    "expected_impact": "High",
                    "effort": "Medium",
                    "description": "Use CHECK constraints to enforce validity at persistence layer"
                },
            ],
            "medium": [
                {
                    "action": "Create data quality rules documentation",
                    "expected_impact": "Medium",
                    "effort": "Low",
                    "description": "Document why certain ranges are valid"
                },
            ]
        },
        "integrity": {
            "high": [
                {
                    "action": "Add foreign key constraints to enforce referential integrity",
                    "expected_impact": "High",
                    "effort": "Medium",
                    "description": "Prevent orphaned records and ensure valid references"
                },
                {
                    "action": "Implement business rule validation for logical relationships",
                    "expected_impact": "High",
                    "effort": "Medium",
                    "description": "Validate complex relationships (e.g., payer != payee, amount >= fee)"
                },
                {
                    "action": "Review data relationships with business stakeholders",
                    "expected_impact": "Medium",
                    "effort": "Low",
                    "description": "Clarify which field combinations must be unique or related"
                },
            ],
            "medium": [
                {
                    "action": "Add integrity violation alerting",
                    "expected_impact": "Medium",
                    "effort": "Low",
                    "description": "Notify when logical rules are violated"
                },
            ]
        }
    }
    
    @staticmethod
    def generate(dimension_scores: Dict[str, DimensionScore]) -> List[Recommendation]:
        """Generate prioritized recommendations from dimension scores"""
        recommendations = []
        priority = 1
        
        # Sort by score (lowest first = highest priority)
        sorted_dimensions = sorted(
            dimension_scores.items(),
            key=lambda x: x[1].score
        )
        
        for dim_name, dim_score in sorted_dimensions:
            if not dim_score.passed:  # Only recommend for failing dimensions
                severity_map = {
                    "critical": "high",
                    "high": "high",
                    "medium": "medium",
                    "low": "low"
                }
                
                # Get issues for this dimension
                critical_issues = [i for i in dim_score.issues if i.severity in ["critical", "high"]]
                severity = severity_map.get(
                    critical_issues[0].severity if critical_issues else "medium",
                    "medium"
                )
                
                # Get applicable templates
                templates = RecommendationEngine.RECOMMENDATION_TEMPLATES.get(
                    dim_name, {}
                ).get(severity, [])
                
                for template in templates[:2]:  # Limit to top 2 per dimension
                    # Customize action with affected field if available
                    action = template["action"]
                    if dim_score.issues and "{field}" in action:
                        affected_field = dim_score.issues[0].field
                        action = action.format(field=affected_field)
                    
                    recommendations.append(Recommendation(
                        priority=priority,
                        dimension=dim_name,
                        action=action,
                        expected_impact=template["expected_impact"],
                        effort=template["effort"]
                    ))
                    priority += 1
        
        return recommendations[:10]  # Limit to top 10 actionable recommendations

class ExplainabilityEngine:
    """Generates plain-language explanations for scores"""
    
    @staticmethod
    def explain_dimension_score(dim_score: DimensionScore) -> str:
        """Generate human-readable explanation for a dimension score"""
        score = dim_score.score
        
        if score >= 90:
            rating = "Excellent"
        elif score >= 75:
            rating = "Good"
        elif score >= 60:
            rating = "Fair"
        elif score >= 40:
            rating = "Poor"
        else:
            rating = "Critical"
        
        explanation = f"{dim_score.dimension.upper()}: {rating} ({score:.1f}/100)\n"
        explanation += f"  Base metric: {dim_score.explanation}\n"
        
        if dim_score.issues:
            explanation += f"  Issues found: {len(dim_score.issues)}\n"
            for issue in dim_score.issues[:3]:  # Top 3 issues
                explanation += f"    • {issue.description} in {issue.field} ({issue.percentage:.1f}% of records)\n"
        
        return explanation
    
    @staticmethod
    def explain_composite_dqs(composite_dqs: float) -> str:
        """Generate explanation for overall composite DQS"""
        if composite_dqs >= 90:
            rating = "Excellent"
            assessment = "Data is of high quality with minimal issues."
        elif composite_dqs >= 75:
            rating = "Good"
            assessment = "Data quality is generally good but has some improvement areas."
        elif composite_dqs >= 60:
            rating = "Fair"
            assessment = "Data quality is acceptable but needs notable improvements."
        elif composite_dqs >= 40:
            rating = "Poor"
            assessment = "Data quality issues are significant and require attention."
        else:
            rating = "Critical"
            assessment = "Data quality is critically poor and requires immediate remediation."
        
        return f"Overall Data Quality Score (DQS): {composite_dqs:.1f}/100 - {rating}\n{assessment}"
    
    @staticmethod
    def generate_summary(report) -> str:
        """Generate executive summary of data quality assessment"""
        summary = f"""
DATA QUALITY ASSESSMENT SUMMARY
==============================
Dataset: {report.dataset_name}
Assessment Date: {report.assessment_timestamp}
Total Records Analyzed: {report.total_records}

COMPOSITE DATA QUALITY SCORE: {report.composite_dqs:.1f}/100 ({report.overall_rating})

DIMENSION BREAKDOWN:
"""
        for dim_name, dim_score in sorted(report.dimension_scores.items()):
            status = "✓ PASS" if dim_score.passed else "✗ FAIL"
            summary += f"  • {dim_name.upper():20} {dim_score.score:6.1f}/100 {status}\n"
        
        summary += f"\nCRITICAL ISSUES: {len([i for i in report.issues if i.severity == 'critical'])}\n"
        summary += f"HIGH ISSUES: {len([i for i in report.issues if i.severity == 'high'])}\n"
        summary += f"TOTAL ISSUES: {len(report.issues)}\n"
        summary += f"RECOMMENDATIONS: {len(report.recommendations)}\n"
        
        return summary
