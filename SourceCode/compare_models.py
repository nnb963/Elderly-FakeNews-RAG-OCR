"""
compare_models.py — Script dòng lệnh đối sánh các mô hình học máy trên dataset

Chạy:
    python compare_models.py
    python compare_models.py --cv 5
    python compare_models.py --set-best  # tự động kích hoạt mô hình có F1 cao nhất
"""

from __future__ import annotations

import argparse
import os
import sys

# Đảm bảo in tiếng Việt có dấu trên Windows console mà không lỗi cp1252
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

import ml_model


def print_comparison_table(results: dict, dataset_info: dict | None = None):
    if not results:
        print("Không có kết quả đối sánh.")
        return

    print("\n" + "=" * 95)
    print("                KẾT QUẢ ĐỐI SÁNH CÁC MÔ HÌNH HỌC MÁY (FAKE NEWS DETECTION)")
    print("=" * 95)

    if dataset_info:
        ds_size = dataset_info.get("dataset_size", "N/A")
        test_size = dataset_info.get("test_size", "N/A")
        fake_n = dataset_info.get("fake_news", "N/A")
        real_n = dataset_info.get("real_news", "N/A")
        t = dataset_info.get("compared_at", "N/A")
        print(f"Tổng mẫu: {ds_size} (Test: {test_size}) | Giả/Lừa đảo: {fake_n} | Thật: {real_n} | Thời gian: {t}")
        print("-" * 95)

    headers = [
        ("Mô hình", 26),
        ("Accuracy", 10),
        ("Precision", 11),
        ("Recall", 10),
        ("F1 (Fake)", 11),
        ("CV F1 (Macro)", 16),
        ("Train Time", 12),
    ]

    header_line = " | ".join(f"{title:<{width}}" for title, width in headers)
    print(header_line)
    print("-" * 95)

    best_key = None
    best_f1 = -1.0

    active_key = ml_model.get_active_model_key()

    for key, m in results.items():
        name = m.get("name", key)
        if key == active_key:
            name += " *"
        acc = f"{m.get('accuracy', 0.0) * 100:.2f}%"
        prec = f"{m.get('precision', 0.0) * 100:.2f}%"
        rec = f"{m.get('recall', 0.0) * 100:.2f}%"
        f1_val = m.get("f1", 0.0)
        f1_str = f"{f1_val * 100:.2f}%"
        cv_mean = m.get("cv_f1_mean", 0.0)
        cv_std = m.get("cv_f1_std", 0.0)
        cv_str = f"{cv_mean:.3f} ± {cv_std:.3f}"
        fit_time = f"{m.get('fit_time', 0.0):.3f}s"

        if f1_val > best_f1:
            best_f1 = f1_val
            best_key = key

        row = [
            f"{name:<26}",
            f"{acc:<10}",
            f"{prec:<11}",
            f"{rec:<10}",
            f"{f1_str:<11}",
            f"{cv_str:<16}",
            f"{fit_time:<12}",
        ]
        print(" | ".join(row))

    print("=" * 95)
    print("(*) Mô hình đang được kích hoạt cho ứng dụng web.")
    if best_key:
        best_name = results[best_key].get("name", best_key)
        print(f"\n🏆 Mô hình đạt F1-Score cao nhất trên tập test: **{best_name}** (F1 = {best_f1 * 100:.2f}%)")
    print("=" * 95 + "\n")
    return best_key


def main():
    parser = argparse.ArgumentParser(description="Đối sánh các mô hình học máy trên dataset tin tức/tin nhắn")
    parser.add_argument("--cv", type=int, default=5, help="Số fold trong K-Fold Cross Validation (mặc định: 5)")
    parser.add_argument("--show-cached", action="store_true", help="Hiển thị kết quả đã lưu thay vì chạy lại benchmark")
    parser.add_argument("--set-best", action="store_true", help="Tự động áp dụng mô hình có F1 cao nhất làm active model")
    args = parser.parse_args()

    if args.show_cached:
        data = ml_model.get_comparison_data()
        if data and "models" in data:
            print_comparison_table(data["models"], data)
            return
        print("Chưa có kết quả benchmark lưu sẵn. Đang tiến hành huấn luyện đối sánh...")

    print(f"\nĐang chạy đối sánh {len(ml_model.SUPPORTED_MODELS)} mô hình với {args.cv}-fold Cross-Validation...")
    results = ml_model.compare_all_models(cv=args.cv)
    data = ml_model.get_comparison_data()
    best_key = print_comparison_table(results, data)

    if args.set_best and best_key:
        print(f"Đang kích hoạt mô hình tốt nhất: {results[best_key]['name']}...")
        ml_model.set_active_model_key(best_key)
        print("Đã kích hoạt thành công!")


if __name__ == "__main__":
    main()
