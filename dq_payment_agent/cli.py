# Data Quality Agent - CLI Tool
"""
Offline GenAI-style data quality scoring agent for payments domain.
Performs deterministic, rule-based assessments without external APIs.
"""

import sys
import json
import argparse
from pathlib import Path
from datetime import datetime
from agent import DataQualityAgent, OfflineDataLoader
from explainability import ExplainabilityEngine

def main():
    parser = argparse.ArgumentParser(
        description="Payment Data Quality Agent - Rule-based offline assessment"
    )
    parser.add_argument(
        "file",
        help="Path to data file (CSV, JSON, or JSONL)"
    )
    parser.add_argument(
        "-n", "--name",
        help="Dataset name (default: filename)",
        default=None
    )
    parser.add_argument(
        "-o", "--output",
        help="Output report file (JSON)",
        default=None
    )
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Verbose output"
    )
    parser.add_argument(
        "--summary-only",
        action="store_true",
        help="Show only summary (no detailed breakdowns)"
    )
    
    args = parser.parse_args()
    
    # Load file
    try:
        print(f"📂 Loading file: {args.file}")
        data = OfflineDataLoader.load_file(args.file)
        print(f"✓ Loaded {len(data)} records")
    except Exception as e:
        print(f"❌ Error loading file: {e}")
        sys.exit(1)
    
    # Prepare assessment
    dataset_name = args.name or Path(args.file).stem
    dataset_id = f"cli_{int(datetime.now().timestamp())}"
    
    # Run assessment
    print(f"\n🔍 Assessing data quality for: {dataset_name}")
    print("=" * 60)
    
    agent = DataQualityAgent()
    report = agent.assess(
        data=data,
        dataset_name=dataset_name,
        dataset_id=dataset_id,
        user="cli_tool"
    )
    
    # Display summary
    print(ExplainabilityEngine.generate_summary(report))
    
    if not args.summary_only:
        # Display dimension details
        print("\n📊 DIMENSION DETAILS:")
        print("=" * 60)
        for dim_name, dim_score in sorted(report.dimension_scores.items()):
            print(f"\n{ExplainabilityEngine.explain_dimension_score(dim_score)}")
        
        # Display recommendations
        if report.recommendations:
            print("\n🎯 RECOMMENDATIONS:")
            print("=" * 60)
            for i, rec in enumerate(report.recommendations[:5], 1):
                print(f"\n{i}. [{rec.dimension.upper()}] Priority {rec.priority}")
                print(f"   Action: {rec.action}")
                print(f"   Impact: {rec.expected_impact} | Effort: {rec.effort}")
    
    # Save report if requested
    if args.output:
        try:
            with open(args.output, "w") as f:
                json.dump(report.to_dict(), f, indent=2, default=str)
            print(f"\n✓ Report saved to: {args.output}")
        except Exception as e:
            print(f"❌ Error saving report: {e}")
            sys.exit(1)
    
    print("\n" + "=" * 60)
    print("✓ Assessment complete")

if __name__ == "__main__":
    main()
