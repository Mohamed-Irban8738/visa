# Web UI for Data Quality Assessment
from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
import json
import os
from agent import DataQualityAgent, OfflineDataLoader
from explainability import ExplainabilityEngine

app = Flask(__name__)
CORS(app)

# Configuration
UPLOAD_FOLDER = "uploads"
RESULTS_FOLDER = "results"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(RESULTS_FOLDER, exist_ok=True)

agent = DataQualityAgent(audit_log_path=os.path.join(RESULTS_FOLDER, "audit.jsonl"))

@app.route("/")
def index():
    """Serve the main UI page"""
    return render_template("index.html")

@app.route("/api/assess", methods=["POST"])
def assess_data():
    """Assess uploaded dataset"""
    try:
        # Check if file is in request
        if "file" not in request.files:
            return jsonify({"error": "No file provided"}), 400
        
        file = request.files["file"]
        if file.filename == "":
            return jsonify({"error": "No file selected"}), 400
        
        # Save temporarily
        temp_path = os.path.join(UPLOAD_FOLDER, file.filename)
        file.save(temp_path)
        
        try:
            # Load data
            data = OfflineDataLoader.load_file(temp_path)
            
            if not data:
                return jsonify({"error": "File is empty"}), 400
            
            # Perform assessment
            dataset_name = os.path.splitext(file.filename)[0]
            dataset_id = f"ds_{int(__import__('time').time())}"
            
            report = agent.assess(
                data=data,
                dataset_name=dataset_name,
                dataset_id=dataset_id,
                user=request.form.get("user", "web_ui")
            )
            
            # Save report
            report_path = os.path.join(RESULTS_FOLDER, f"{dataset_id}_report.json")
            report_dict = report.to_dict()
            with open(report_path, "w") as f:
                json.dump(report_dict, f, indent=2, default=str)
            
            return jsonify({
                "success": True,
                "report": report_dict,
                "dataset_id": dataset_id
            })
        
        finally:
            # Clean up temp file
            if os.path.exists(temp_path):
                os.remove(temp_path)
    
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/explain/<dataset_id>", methods=["GET"])
def explain_assessment(dataset_id):
    """Get detailed explanations for an assessment"""
    try:
        report_path = os.path.join(RESULTS_FOLDER, f"{dataset_id}_report.json")
        
        if not os.path.exists(report_path):
            return jsonify({"error": "Report not found"}), 404
        
        with open(report_path, "r") as f:
            report_dict = json.load(f)
        
        # Generate explanations
        explanation = {}
        
        # Overall summary
        composite_score = report_dict["composite_dqs"]
        explanation["overall_summary"] = ExplainabilityEngine.explain_composite_dqs(composite_score)
        
        # Dimension details
        explanation["dimensions"] = {}
        for dim_name, dim_data in report_dict["dimension_scores"].items():
            explanation["dimensions"][dim_name] = {
                "score": dim_data["score"],
                "passed": dim_data["passed"],
                "explanation": dim_data["explanation"],
                "issues": [
                    {
                        "field": issue.get("field", "unknown"),
                        "severity": issue.get("severity", "unknown"),
                        "description": issue.get("description", ""),
                        "affected_records": issue.get("affected_records", 0),
                        "percentage": issue.get("percentage", 0)
                    }
                    for issue in report_dict.get("dimension_scores", {}).get(dim_name, {}).get("issues", [])
                ]
            }
        
        # Top recommendations
        explanation["top_recommendations"] = []
        for rec in report_dict.get("recommendations", [])[:5]:
            explanation["top_recommendations"].append({
                "priority": rec.get("priority"),
                "dimension": rec.get("dimension"),
                "action": rec.get("action"),
                "expected_impact": rec.get("expected_impact"),
                "effort": rec.get("effort")
            })
        
        return jsonify(explanation)
    
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/reports", methods=["GET"])
def list_reports():
    """List all available reports"""
    try:
        reports = []
        if not os.path.exists(RESULTS_FOLDER):
            return jsonify({"reports": []})
        
        for filename in os.listdir(RESULTS_FOLDER):
            if filename.endswith("_report.json"):
                try:
                    with open(os.path.join(RESULTS_FOLDER, filename), "r") as f:
                        report_data = json.load(f)
                        reports.append({
                            "dataset_id": report_data.get("dataset_id", ""),
                            "dataset_name": report_data.get("dataset_name", ""),
                            "timestamp": report_data.get("assessment_timestamp", ""),
                            "composite_dqs": report_data.get("composite_dqs", 0),
                            "overall_rating": report_data.get("overall_rating", ""),
                            "total_records": report_data.get("total_records", 0)
                        })
                except Exception as e:
                    print(f"Error reading report {filename}: {e}")
        
        return jsonify({"reports": sorted(reports, key=lambda x: x["timestamp"], reverse=True)})
    
    except Exception as e:
        return jsonify({"error": str(e), "reports": []}), 500

@app.route("/api/audit-logs", methods=["GET"])
def get_audit_logs():
    """Retrieve audit logs (restricted access)"""
    try:
        logs = []
        audit_path = os.path.join(RESULTS_FOLDER, "audit.jsonl")
        
        if os.path.exists(audit_path):
            with open(audit_path, "r") as f:
                for line in f:
                    if line.strip():
                        logs.append(json.loads(line))
        
        return jsonify({"audit_logs": logs[-50:]})  # Return last 50 entries
    
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/health", methods=["GET"])
def health_check():
    """Health check endpoint"""
    return jsonify({
        "status": "healthy",
        "timestamp": __import__('datetime').datetime.now().isoformat(),
        "mode": "offline",
        "version": "1.0.0"
    })

if __name__ == "__main__":
    app.run(debug=False, host="127.0.0.1", port=5000)
