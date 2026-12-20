"""
test_models.py — Unit test cho tính năng so sánh và bổ sung các mô hình ML
"""
import os
import unittest
import ml_model

class TestModelComparison(unittest.TestCase):
    def test_supported_models_exist(self):
        """Kiểm tra có đủ 4 mô hình: Logistic Regression, Naive Bayes, Linear SVM, Gradient Boosting"""
        expected_keys = {"logistic_regression", "naive_bayes", "linear_svm", "gradient_boosting"}
        self.assertTrue(hasattr(ml_model, "SUPPORTED_MODELS"), "ml_model thiếu biến SUPPORTED_MODELS")
        self.assertTrue(expected_keys.issubset(set(ml_model.SUPPORTED_MODELS.keys())))

    def test_pipeline_creation_and_proba(self):
        """Kiểm tra mỗi mô hình đều tạo được Pipeline có predict_proba"""
        sample_texts = [
            "Khuyến mãi đặc biệt chuyển khoản ngay để nhận 500k",
            "Cảnh báo lừa đảo trúng thưởng xe máy chuyển tiền gấp",
            "Bộ y tế thông báo tình hình dịch bệnh mới nhất",
            "Thời tiết Hà Nội hôm nay trời nắng ráo mát mẻ"
        ]
        sample_labels = [0, 0, 1, 1]
        for key in ml_model.SUPPORTED_MODELS:
            pipe = ml_model.build_model_pipeline(key)
            self.assertIsNotNone(pipe)
            pipe.fit(sample_texts, sample_labels)
            self.assertTrue(hasattr(pipe, "predict_proba"), f"Mô hình {key} không hỗ trợ predict_proba")
            probas = pipe.predict_proba(["Kiểm tra tin"])
            self.assertEqual(probas.shape, (1, 2))

    def test_compare_all_models(self):
        """Kiểm tra hàm so sánh tất cả các mô hình"""
        results = ml_model.compare_all_models(cv=2)  # cv=2 cho test nhanh
        self.assertIsInstance(results, dict)
        for key in ml_model.SUPPORTED_MODELS:
            self.assertIn(key, results)
            metrics = results[key]
            for m in ["accuracy", "precision", "recall", "f1", "cv_f1_mean", "fit_time"]:
                self.assertIn(m, metrics, f"Thiếu metric {m} ở model {key}")

        # Kiểm tra file json đã được tạo
        self.assertTrue(os.path.exists(ml_model.COMPARISON_FILE))
        saved_metrics = ml_model.get_comparison_metrics()
        self.assertIn("logistic_regression", saved_metrics)

if __name__ == "__main__":
    unittest.main()
