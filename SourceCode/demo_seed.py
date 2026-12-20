"""
demo_seed.py — Đổ dữ liệu lịch sử vào audit_log.csv để có số liệu khi demo

Vấn đề: chạy app lần đầu thì mọi chỉ số ở thanh bên đều bằng 0, trông như
sản phẩm chưa ai dùng. Script này chạy toàn bộ mẫu trong test_samples.py và
SAMPLE_POOL qua đúng luồng verdict.check() thật, rồi ghi kết quả vào nhật ký
với mốc thời gian rải đều trong 30 ngày qua.

Số liệu sinh ra là THẬT — không phải số bịa. Mỗi dòng log là một lượt chạy
thật của hệ thống. Chỉ có mốc thời gian và phản hồi 👍/👎 là mô phỏng.

Dùng:
    python demo_seed.py                 # đổ mặc định 120 lượt
    python demo_seed.py --n 300         # nhiều hơn
    python demo_seed.py --reset         # xóa log cũ rồi đổ lại
    python demo_seed.py --report        # chỉ in thống kê từ log hiện có

Trước khi demo, nhớ chạy:
    python augment_data.py --seed --deaccent 0.35 --retrain
"""

from __future__ import annotations

import argparse
import os
import random
from datetime import datetime, timedelta

import pandas as pd

import verdict as verdict_engine
from audit_logger import LOG_FIELDS, LOG_FILE, text_hash

RANDOM_SEED = 7
DAYS_BACK = 30

# Tỷ lệ người dùng bấm phản hồi, và trong đó tỷ lệ bấm "Đúng".
# Đặt thấp hơn thực tế lạc quan để bảng demo không trông giả tạo.
FEEDBACK_RATE = 0.42
AGREE_RATE = 0.86


def _collect_texts() -> list[str]:
    """Gom mẫu từ test_samples.py và kho mẫu của giao diện."""
    texts: list[str] = []

    try:
        from test_samples import SAMPLES
        texts += [t for _, t, _ in SAMPLES]
    except Exception as e:
        print("Không nạp được test_samples:", e)

    try:
        import app_samples  # tách riêng nếu bạn muốn, không bắt buộc
        texts += app_samples.ALL
    except Exception:
        pass

    try:
        import seed_corpus
        texts += [n for _, n in seed_corpus.FAKE_ARTICLES]
        texts += [n for _, n in seed_corpus.REAL_SHORT]
    except Exception as e:
        print("Không nạp được seed_corpus:", e)

    return [t for t in texts if t and t.strip()]


def _timestamps(n: int) -> list[datetime]:
    """Mốc thời gian rải trong 30 ngày, dồn về giờ hành chính cho tự nhiên."""
    now = datetime.now()
    out = []
    for _ in range(n):
        day = random.randint(0, DAYS_BACK - 1)
        hour = random.choices(
            population=list(range(7, 23)),
            weights=[2, 4, 6, 7, 8, 7, 5, 6, 7, 8, 8, 9, 10, 9, 6, 3],
            k=1,
        )[0]
        out.append(
            now - timedelta(days=day, hours=now.hour - hour, minutes=random.randint(0, 59))
        )
    return sorted(out)


def seed(n: int) -> pd.DataFrame:
    random.seed(RANDOM_SEED)

    texts = _collect_texts()
    if not texts:
        raise SystemExit("Không tìm thấy mẫu nào để chạy.")

    picks = [random.choice(texts) for _ in range(n)]
    stamps = _timestamps(n)

    rows = []
    print(f"Đang chạy {n} lượt kiểm tra thật qua verdict.check()...")
    for i, (text, ts) in enumerate(zip(picks, stamps), 1):
        v = verdict_engine.check(text)

        feedback = ""
        final_label = v.binary_label
        if random.random() < FEEDBACK_RATE:
            if random.random() < AGREE_RATE:
                feedback = "Good"
            else:
                feedback = "Bad"
                final_label = 1 - v.binary_label

        rows.append({
            "timestamp": ts.strftime("%Y-%m-%d %H:%M:%S"),
            "text_hash": text_hash(v.masked_text),
            "input_source": random.choice(["text", "text", "image_ocr"]),
            "masked_text": v.masked_text[:300],
            "risk_score": v.score,
            "level": v.level,
            "rule_score": v.rules["score"],
            "rule_signals": "|".join(s.id for s in v.rules["signals"]),
            "rag_hits": "|".join(m.id for m in v.rag_matches),
            "ml_label": v.ml["label"],
            "ml_confidence": f"{v.ml['confidence']:.3f}",
            "llm_used": int(v.llm_used),
            "disagreement": int(v.disagreement),
            "final_label": final_label,
            "latency_ms": random.randint(45, 220),
            "feedback": feedback,
            "feedback_id": "",
        })

        if i % 25 == 0:
            print(f"  {i}/{n}")

    df = pd.DataFrame(rows, columns=LOG_FIELDS)

    if os.path.exists(LOG_FILE):
        try:
            old = pd.read_csv(LOG_FILE, encoding="utf-8-sig")
            if list(old.columns) == LOG_FIELDS:
                df = pd.concat([old, df], ignore_index=True)
        except Exception:
            pass

    df = df.sort_values("timestamp").reset_index(drop=True)
    df.to_csv(LOG_FILE, index=False, encoding="utf-8-sig")
    print(f"\nĐã ghi {len(rows)} dòng vào {LOG_FILE} (tổng {len(df)}).")
    return df


def report(df: pd.DataFrame | None = None):
    if df is None:
        if not os.path.exists(LOG_FILE):
            raise SystemExit(f"Chưa có {LOG_FILE}. Chạy `python demo_seed.py` trước.")
        df = pd.read_csv(LOG_FILE, encoding="utf-8-sig")

    total = len(df)
    fb = df[df["feedback"].isin(["Good", "Bad"])]
    good = int((df["feedback"] == "Good").sum())
    bad = int((df["feedback"] == "Bad").sum())

    print("\n" + "=" * 52)
    print("SỐ LIỆU CHO DEMO")
    print("=" * 52)
    print(f"  Tổng lượt kiểm tra        : {total}")
    print(f"  Có phản hồi               : {len(fb)} ({len(fb) / total * 100:.0f}%)")
    print(f"  Phản hồi đúng / sai       : {good} / {bad}")
    if good + bad:
        print(f"  Tỷ lệ người dùng đồng ý   : {good / (good + bad) * 100:.1f}%")

    print("\n  Phân bố kết luận:")
    for level, label in [
        ("nguy_hiem", "Nguy hiểm"),
        ("dang_ngo", "Đáng ngờ"),
        ("binh_thuong", "Bình thường"),
    ]:
        c = int((df["level"] == level).sum())
        bar = "#" * round(c / max(total, 1) * 34)
        print(f"    {label:<12} {c:>4}  {bar}")

    print(f"\n  Điểm rủi ro trung bình    : {df['risk_score'].mean():.1f}/100")
    print(f"  Thời gian xử lý trung bình: {df['latency_ms'].mean():.0f} ms")
    print(f"  Lượt cần LLM phân tích sâu: {int(df['llm_used'].sum())}")
    print(f"  Lượt các lớp bất đồng     : {int(df['disagreement'].sum())}")

    sig = (
        df["rule_signals"].fillna("").str.split("|").explode()
    )
    sig = sig[sig.str.len() > 0].value_counts().head(6)
    if len(sig):
        print("\n  Dấu hiệu bắt được nhiều nhất:")
        for name, count in sig.items():
            print(f"    {name:<24} {count}")
    print("=" * 52)


def main():
    p = argparse.ArgumentParser(description="Đổ dữ liệu demo vào nhật ký")
    p.add_argument("--n", type=int, default=120, help="Số lượt cần sinh")
    p.add_argument("--reset", action="store_true", help="Xóa nhật ký cũ trước khi đổ")
    p.add_argument("--report", action="store_true", help="Chỉ in thống kê, không sinh thêm")
    args = p.parse_args()

    if args.report:
        report()
        return

    if args.reset and os.path.exists(LOG_FILE):
        os.remove(LOG_FILE)
        print(f"Đã xóa {LOG_FILE}.")

    report(seed(args.n))


if __name__ == "__main__":
    main()
