"""
augment_data.py — Nạp mẫu bổ sung và sinh biến thể không dấu

Chạy:
    python augment_data.py --seed --deaccent 0.35 --retrain

Hai việc riêng biệt:

--seed
    Ghi FAKE_ARTICLES và REAL_SHORT từ seed_corpus.py vào du_lieu_tin_tuc.csv.
    Chữa lỗi mô hình học văn phong thay vì học nội dung.

--deaccent RATIO
    Với mỗi lớp, lấy ngẫu nhiên RATIO số mẫu và thêm bản sao đã bỏ dấu.
    Chữa lỗi mô hình sập khi gặp "tai khoan" thay vì "tài khoản" — dạng
    scammer dùng rất nhiều trong SMS.

Script chạy lại được nhiều lần: mọi thứ đều lọc trùng theo nội dung.
"""

from __future__ import annotations

import argparse
import unicodedata

import pandas as pd

import ml_model
import seed_corpus

DATA_FILE = ml_model.DATA_FILE
RANDOM_SEED = 42

_EXTRA = {"đ": "d", "Đ": "D"}


def de_accent(text: str) -> str:
    """Bỏ dấu tiếng Việt. Khác hàm trong rules_engine: ở đây không cần giữ độ dài."""
    out = []
    for ch in str(text):
        if ch in _EXTRA:
            out.append(_EXTRA[ch])
            continue
        decomposed = unicodedata.normalize("NFD", ch)
        out.append("".join(c for c in decomposed if not unicodedata.combining(c)))
    return "".join(out)


def _read() -> pd.DataFrame:
    try:
        df = pd.read_csv(DATA_FILE, encoding="utf-8-sig")
    except FileNotFoundError:
        df = pd.DataFrame(columns=["tieu_de", "noi_dung", "nhan"])
    df = df[["tieu_de", "noi_dung", "nhan"]].copy()
    df["tieu_de"] = df["tieu_de"].fillna("")
    return df


def _write(df: pd.DataFrame):
    before = len(df)
    df = df.dropna(subset=["noi_dung", "nhan"])
    df = df.drop_duplicates(subset=["noi_dung"], keep="first").reset_index(drop=True)
    df["nhan"] = df["nhan"].astype(int)
    df.to_csv(DATA_FILE, index=False, encoding="utf-8-sig")
    if before != len(df):
        print(f"  (lọc trùng: bỏ {before - len(df)} dòng)")
    return df


def add_seed() -> pd.DataFrame:
    df = _read()
    start = len(df)
    df = pd.concat([df, pd.DataFrame(seed_corpus.as_rows())], ignore_index=True)
    df = _write(df)
    print(
        f"Nạp seed: {len(seed_corpus.FAKE_ARTICLES)} tin giả văn phong báo chí + "
        f"{len(seed_corpus.REAL_SHORT)} tin thật dạng tin nhắn "
        f"→ dataset {start} thành {len(df)} dòng"
    )
    return df


def add_deaccent(ratio: float) -> pd.DataFrame:
    df = _read()
    start = len(df)

    copies = []
    for label in sorted(df["nhan"].dropna().unique()):
        subset = df[df["nhan"] == label]
        n = int(len(subset) * ratio)
        if n == 0:
            continue
        picked = subset.sample(n=n, random_state=RANDOM_SEED)
        for _, r in picked.iterrows():
            noi_dung = de_accent(r["noi_dung"])
            if noi_dung == r["noi_dung"]:
                continue  # vốn đã không dấu
            copies.append(
                {"tieu_de": de_accent(r["tieu_de"]), "noi_dung": noi_dung, "nhan": int(label)}
            )

    df = pd.concat([df, pd.DataFrame(copies)], ignore_index=True)
    df = _write(df)
    print(f"Sinh biến thể không dấu: +{len(copies)} bản sao → dataset {start} thành {len(df)} dòng")
    return df


def main():
    p = argparse.ArgumentParser(description="Bổ sung dữ liệu huấn luyện")
    p.add_argument("--seed", action="store_true", help="Nạp mẫu từ seed_corpus.py")
    p.add_argument("--deaccent", type=float, default=0.0, metavar="RATIO",
                   help="Tỷ lệ mẫu được nhân bản sang dạng không dấu, ví dụ 0.35")
    p.add_argument("--retrain", action="store_true", help="Huấn luyện lại sau khi nạp")
    args = p.parse_args()

    if not (args.seed or args.deaccent or args.retrain):
        p.print_help()
        return

    if args.seed:
        add_seed()
    if args.deaccent > 0:
        add_deaccent(args.deaccent)

    if args.retrain:
        print("\nĐang huấn luyện lại...")
        _, acc = ml_model.retrain()
        m = ml_model.get_metrics()
        print(
            f"Accuracy {acc * 100:.1f}% | F1 (tin giả) {m['f1'] * 100:.1f}% | "
            f"Recall {m['recall'] * 100:.1f}% | CV F1 {m['cv_f1_mean']:.3f} ± {m['cv_f1_std']:.3f}"
        )
        df = _read()
        print(f"Dataset: {len(df)} mẫu — {int((df['nhan'] == 0).sum())} giả / {int((df['nhan'] == 1).sum())} thật")


if __name__ == "__main__":
    main()
