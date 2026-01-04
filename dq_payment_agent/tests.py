# Integration Test Suite for Data Quality Agent
import json
import unittest
from pathlib import Path
from agent import DataQualityAgent, OfflineDataLoader
from models import DataQualityReport

class TestDataQualityAgent(unittest.TestCase):
    
    def setUp(self):
        self.agent = DataQualityAgent()
        self.sample_data = [
            {
                "transaction_id": "TXN001",
                "amount": 150.50,
                "currency": "USD",
                "transaction_date": "2024-01-15",
                "status": "completed",
                "payer_id": "PAY001",
                "payee_id": "REC001",
                "payment_method": "card",
                "fee": 2.50
            },
            {
                "transaction_id": "TXN002",
                "amount": 250.00,
                "currency": "EUR",
                "transaction_date": "2024-01-16",
                "status": "completed",
                "payer_id": "PAY002",
                "payee_id": "REC002",
                "payment_method": "bank_transfer",
                "fee": 0.00
            },
        ]
    
    def test_agent_initialization(self):
        """Test agent can be initialized"""
        self.assertIsNotNone(self.agent)
        self.assertIsNotNone(self.agent.audit_logs)
    
    def test_assessment_returns_report(self):
        """Test assessment returns valid report"""
        report = self.agent.assess(
            data=self.sample_data,
            dataset_name="Test Dataset",
            dataset_id="test_001"
        )
        
        self.assertIsInstance(report, DataQualityReport)
        self.assertEqual(report.dataset_id, "test_001")
        self.assertEqual(report.total_records, 2)
    
    def test_composite_dqs_in_valid_range(self):
        """Test composite DQS is 0-100"""
        report = self.agent.assess(
            data=self.sample_data,
            dataset_name="Test",
            dataset_id="test_002"
        )
        
        self.assertGreaterEqual(report.composite_dqs, 0)
        self.assertLessEqual(report.composite_dqs, 100)
    
    def test_all_dimensions_scored(self):
        """Test all dimensions are evaluated"""
        report = self.agent.assess(
            data=self.sample_data,
            dataset_name="Test",
            dataset_id="test_003"
        )
        
        expected_dimensions = {
            "completeness", "accuracy", "consistency",
            "timeliness", "uniqueness", "validity", "integrity"
        }
        
        actual_dimensions = set(report.dimension_scores.keys())
        self.assertEqual(actual_dimensions, expected_dimensions)
    
    def test_dimension_scores_valid(self):
        """Test dimension scores are 0-100"""
        report = self.agent.assess(
            data=self.sample_data,
            dataset_name="Test",
            dataset_id="test_004"
        )
        
        for dim_name, dim_score in report.dimension_scores.items():
            self.assertGreaterEqual(dim_score.score, 0)
            self.assertLessEqual(dim_score.score, 100)
    
    def test_issues_detected(self):
        """Test quality issues are detected"""
        data_with_issues = [
            {
                "transaction_id": "TXN001",
                "amount": None,  # Missing amount
                "currency": "INVALID",  # Invalid currency
                "transaction_date": "2023-01-01",  # Old date
                "status": "unknown_status",  # Invalid status
                "payer_id": "PAY001",
                "payee_id": "PAY001",  # Same as payer
                "payment_method": "card",
            }
        ]
        
        report = self.agent.assess(
            data=data_with_issues,
            dataset_name="Test Issues",
            dataset_id="test_005"
        )
        
        self.assertGreater(len(report.issues), 0)
    
    def test_recommendations_generated(self):
        """Test recommendations are provided for issues"""
        data_with_issues = [
            {
                "transaction_id": "TXN001",
                "amount": None,
                "currency": "USD",
                "transaction_date": "2024-01-15",
                "status": "completed",
                "payer_id": "PAY001",
                "payee_id": "REC001",
                "payment_method": "card",
            }
        ]
        
        report = self.agent.assess(
            data=data_with_issues,
            dataset_name="Test Recs",
            dataset_id="test_006"
        )
        
        # Should have recommendations for failing dimensions
        if any(not score.passed for score in report.dimension_scores.values()):
            self.assertGreater(len(report.recommendations), 0)
    
    def test_audit_logging(self):
        """Test assessments are logged"""
        initial_log_count = len(self.agent.audit_logs)
        
        self.agent.assess(
            data=self.sample_data,
            dataset_name="Test Audit",
            dataset_id="test_007",
            user="test_user"
        )
        
        self.assertEqual(len(self.agent.audit_logs), initial_log_count + 1)
        self.assertEqual(self.agent.audit_logs[-1].user, "test_user")
    
    def test_empty_dataset_handling(self):
        """Test handling of empty datasets"""
        with self.assertRaises(Exception):
            self.agent.assess(
                data=[],
                dataset_name="Empty",
                dataset_id="test_008"
            )
    
    def test_duplicates_detected(self):
        """Test duplicate detection"""
        data_with_dupes = [
            {
                "transaction_id": "TXN001",
                "amount": 100.00,
                "currency": "USD",
                "transaction_date": "2024-01-15",
                "status": "completed",
                "payer_id": "PAY001",
                "payee_id": "REC001",
                "payment_method": "card",
            },
            {
                "transaction_id": "TXN001",  # Duplicate
                "amount": 100.00,
                "currency": "USD",
                "transaction_date": "2024-01-15",
                "status": "completed",
                "payer_id": "PAY001",
                "payee_id": "REC001",
                "payment_method": "card",
            }
        ]
        
        report = self.agent.assess(
            data=data_with_dupes,
            dataset_name="Duplicates",
            dataset_id="test_009"
        )
        
        # Uniqueness should fail
        self.assertFalse(report.dimension_scores["uniqueness"].passed)
    
    def test_report_serialization(self):
        """Test report can be serialized to JSON"""
        report = self.agent.assess(
            data=self.sample_data,
            dataset_name="Test Serialization",
            dataset_id="test_010"
        )
        
        report_dict = report.to_dict()
        
        # Should be JSON-serializable
        json_str = json.dumps(report_dict, default=str)
        self.assertIsInstance(json_str, str)
        
        # Should contain key fields
        self.assertIn("composite_dqs", report_dict)
        self.assertIn("dimension_scores", report_dict)
        self.assertIn("recommendations", report_dict)


class TestOfflineDataLoader(unittest.TestCase):
    
    def setUp(self):
        self.loader = OfflineDataLoader
    
    def test_json_loading(self):
        """Test JSON file loading"""
        # Create temp JSON file
        test_data = [
            {"id": "1", "value": "test1"},
            {"id": "2", "value": "test2"}
        ]
        
        import tempfile
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(test_data, f)
            temp_path = f.name
        
        try:
            loaded_data = self.loader.load_json(temp_path)
            self.assertEqual(len(loaded_data), 2)
            self.assertEqual(loaded_data[0]["id"], "1")
        finally:
            Path(temp_path).unlink()
    
    def test_csv_loading(self):
        """Test CSV file loading"""
        import tempfile
        import csv
        
        test_data = [
            {"id": "1", "value": "test1"},
            {"id": "2", "value": "test2"}
        ]
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, newline='') as f:
            writer = csv.DictWriter(f, fieldnames=["id", "value"])
            writer.writeheader()
            writer.writerows(test_data)
            temp_path = f.name
        
        try:
            loaded_data = self.loader.load_csv(temp_path)
            self.assertEqual(len(loaded_data), 2)
        finally:
            Path(temp_path).unlink()
    
    def test_jsonl_loading(self):
        """Test JSONL file loading"""
        import tempfile
        
        test_data = [
            {"id": "1", "value": "test1"},
            {"id": "2", "value": "test2"}
        ]
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.jsonl', delete=False) as f:
            for record in test_data:
                f.write(json.dumps(record) + '\n')
            temp_path = f.name
        
        try:
            loaded_data = self.loader.load_jsonl(temp_path)
            self.assertEqual(len(loaded_data), 2)
        finally:
            Path(temp_path).unlink()
    
    def test_auto_format_detection(self):
        """Test automatic format detection"""
        import tempfile
        
        test_data = [{"test": "data"}]
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(test_data, f)
            temp_path = f.name
        
        try:
            loaded_data = self.loader.load_file(temp_path)
            self.assertEqual(len(loaded_data), 1)
        finally:
            Path(temp_path).unlink()


if __name__ == '__main__':
    unittest.main(verbosity=2)
