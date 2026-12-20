"""
ml_model.py — Lớp học máy (TF-IDF + Logistic Regression)

Thay đổi so với bản cũ:
  - Sửa lỗi _load_model() nhận nhầm tuple (pipeline, accuracy) làm model
  - Sửa nhãn confusion matrix bị đảo trong model_metrics.json
  - Huấn luyện trên "tiêu đề + nội dung" thay vì bỏ phí tiêu đề
  - TF-IDF dùng cả unigram và bigram, LogisticRegression cân bằng lớp
  - Thêm cross-validation để có con số trung thực hơn khi dữ liệu còn ít

API:
    predict(text)  -> dict
    retrain()      -> (pipeline, accuracy)
    get_metrics()  -> dict
"""

from __future__ import annotations

import json
import os
import sys
import time
from datetime import datetime

# Đảm bảo in tiếng Việt trên console Windows không lỗi cp1252
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

import joblib
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, f1_score, precision_score, recall_score
from sklearn.model_selection import cross_val_score, train_test_split
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC

import system_config

# ── Đường dẫn file (neo cố định theo thư mục SourceCode) ─────────────────────
_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(_BASE_DIR, "du_lieu_tin_tuc.csv")
MODEL_FILE = os.path.join(_BASE_DIR, "mo_hinh_ai_tin_gia.pkl")
FEEDBACK_FILE = os.path.join(_BASE_DIR, "feedback_samples.csv")
METRICS_FILE = os.path.join(_BASE_DIR, "model_metrics.json")
COMPARISON_FILE = os.path.join(_BASE_DIR, "model_comparison.json")
ACTIVE_MODEL_FILE = os.path.join(_BASE_DIR, "active_model.txt")

# Dưới ngưỡng này, ML tự nhận là "chưa chắc" và nhường cho LLM phân tích sâu
CONFIDENCE_THRESHOLD = float(os.getenv("CONFIDENCE_THRESHOLD", "0.85"))

LABEL_FAKE = 0
LABEL_REAL = 1

SUPPORTED_MODELS = {
    "logistic_regression": {
        "name": "Logistic Regression",
        "desc": "Hồi quy Logistic cân bằng lớp, tối ưu l2",
    },
    "naive_bayes": {
        "name": "Multinomial Naive Bayes",
        "desc": "Xác suất Bayes cổ điển, cực nhanh, chuẩn mực NLP",
    },
    "linear_svm": {
        "name": "Linear SVM (Calibrated)",
        "desc": "Phân loại siêu phẳng tối ưu cho TF-IDF sparse",
    },
    "gradient_boosting": {
        "name": "Gradient Boosting",
        "desc": "Ensemble boosting học chuỗi cây quyết định",
    },
}


# ── Dữ liệu mẫu khởi tạo ─────────────────────────────────────────────────────
def _tao_du_lieu_mau():
    if os.path.exists(DATA_FILE):
        return
    print(f"Chưa có {DATA_FILE}. Đang tạo dữ liệu mẫu...")
    mau = {
        "tieu_de": [
            "Báo động: Ăn tỏi chữa bách bệnh, ung thư cũng khỏi!",
            "Bộ Y tế khuyến cáo tiêm vắc xin phòng cúm mùa",
            "CẤP BÁCH: Chuyển tiền ngay vào quỹ đầu tư để nhận x3 tiền lãi!!!",
            "Hà Nội: Dự báo thời tiết cuối tuần có mưa dông",
            "Phát hiện thuốc tiên chữa dứt điểm tiểu đường chỉ trong 1 đêm",
            "Cách nhận biết các tin nhắn lừa đảo qua mạng xã hội",
            "Bí mật động trời: Nước chanh nóng tiêu diệt virus 100%!",
            "Khởi tố nhóm đối tượng lừa đảo chiếm đoạt tài sản qua mạng",
            "MIỄN PHÍ: Nhận ngay 500k từ ngân hàng, bấm link để nhận!!!",
            "Hội thảo sức khỏe cộng đồng tại Trung tâm Y tế Quận 1",
        ],
        "noi_dung": [
            "Bài thuốc bí truyền từ tỏi đen giúp chữa mọi loại bệnh tật...",
            "Để phòng ngừa dịch bệnh mùa đông xuân, người dân nên chủ động...",
            "Cơ hội duy nhất trong ngày! Bấm vào link và chuyển khoản ngay để...",
            "Trung tâm Khí tượng Thủy văn cho biết cuối tuần này nhiệt độ giảm...",
            "Không cần đến bệnh viện, chỉ cần uống loại lá này là hết bệnh...",
            "Theo các chuyên gia an ninh mạng, tuyệt đối không bấm vào link lạ...",
            "Chia sẻ ngay kẻo lỡ! Chanh nóng pha mật ong diệt sạch virus...",
            "Công an đã bắt giữ nhóm đối tượng chuyên gọi điện giả danh...",
            "Chương trình ưu đãi đặc biệt chỉ hôm nay, chuyển khoản xác nhận...",
            "Hội thảo miễn phí với sự tham gia của các bác sĩ đầu ngành...",
        ],
        "nhan": [0, 1, 0, 1, 0, 1, 0, 1, 0, 1],  # 1 = thật, 0 = giả/lừa đảo
    }
    pd.DataFrame(mau).to_csv(DATA_FILE, index=False, encoding="utf-8-sig")


# ── Gộp dữ liệu huấn luyện ───────────────────────────────────────────────────
def load_training_data() -> pd.DataFrame:
    """Gộp dataset gốc + feedback người dùng, trả về [tieu_de, noi_dung, nhan]."""
    datasets = []

    if os.path.exists(DATA_FILE):
        try:
            df_main = pd.read_csv(DATA_FILE, encoding="utf-8-sig")
            datasets.append(df_main[["tieu_de", "noi_dung", "nhan"]])
        except Exception as e:
            print("Lỗi đọc DATA_FILE:", e)

    if os.path.exists(FEEDBACK_FILE):
        try:
            df_fb = pd.read_csv(FEEDBACK_FILE, encoding="utf-8-sig")
            if len(df_fb) > 0:
                df_fb = df_fb.rename(columns={"text": "noi_dung", "label": "nhan"})
                df_fb["tieu_de"] = ""
                datasets.append(df_fb[["tieu_de", "noi_dung", "nhan"]])
        except Exception as e:
            print("Lỗi đọc FEEDBACK_FILE:", e)

    if not datasets:
        return pd.DataFrame(columns=["tieu_de", "noi_dung", "nhan"])

    df = pd.concat(datasets, ignore_index=True)
    df = df.dropna(subset=["noi_dung", "nhan"])
    df["nhan"] = pd.to_numeric(df["nhan"], errors="coerce")
    df = df.dropna(subset=["nhan"])
    df["nhan"] = df["nhan"].astype(int)
    df["tieu_de"] = df["tieu_de"].fillna("")
    df = df.drop_duplicates(subset=["noi_dung"], keep="last").reset_index(drop=True)
    return df


def _to_text(df: pd.DataFrame) -> pd.Series:
    """Ghép tiêu đề và nội dung — tiêu đề thường mang tín hiệu giật gân rõ nhất."""
    return (df["tieu_de"].astype(str) + " " + df["noi_dung"].astype(str)).str.strip()


def build_model_pipeline(model_key: str = "logistic_regression") -> Pipeline:
    """Tạo Pipeline gồm TF-IDF + thuật toán được chọn theo model_key."""
    tfidf = TfidfVectorizer(
        ngram_range=(1, 2),
        min_df=1,
        max_features=50_000,
        sublinear_tf=True,
        lowercase=True,
    )

    if model_key == "naive_bayes":
        clf = MultinomialNB(alpha=0.1)
    elif model_key == "linear_svm":
        clf = CalibratedClassifierCV(
            estimator=LinearSVC(
                dual="auto",
                class_weight="balanced",
                C=1.0,
                random_state=42,
            ),
            cv=2,
        )
    elif model_key == "gradient_boosting":
        clf = GradientBoostingClassifier(
            n_estimators=100,
            learning_rate=0.1,
            max_depth=3,
            random_state=42,
        )
    else:  # default logistic_regression
        clf = LogisticRegression(
            max_iter=1000,
            class_weight="balanced",
            C=4.0,
            random_state=42,
        )

    return Pipeline([("tfidf", tfidf), ("clf", clf)])


def _build_pipeline(model_key: str = "logistic_regression") -> Pipeline:
    return build_model_pipeline(model_key)


# ── Quản lý mô hình đang kích hoạt ──────────────────────────────────────────
def get_active_model_key() -> str:
    if os.path.exists(ACTIVE_MODEL_FILE):
        try:
            with open(ACTIVE_MODEL_FILE, "r", encoding="utf-8") as f:
                key = f.read().strip()
                if key in SUPPORTED_MODELS:
                    return key
        except Exception:
            pass
    return "logistic_regression"


def set_active_model_key(key: str) -> tuple[Pipeline | None, float]:
    if key not in SUPPORTED_MODELS:
        raise ValueError(f"Mô hình không hợp lệ: {key}. Phải là một trong {list(SUPPORTED_MODELS.keys())}")
    with open(ACTIVE_MODEL_FILE, "w", encoding="utf-8") as f:
        f.write(key)
    res = retrain(model_key=key)
    reload_model()
    return res


# ── Huấn luyện ───────────────────────────────────────────────────────────────
def retrain(model_key: str | None = None) -> tuple[Pipeline | None, float]:
    if model_key is None:
        model_key = get_active_model_key()
    if model_key not in SUPPORTED_MODELS:
        model_key = "logistic_regression"

    _tao_du_lieu_mau()
    df = load_training_data()

    if len(df) == 0:
        return None, 0.0

    X = _to_text(df)
    y = df["nhan"]

    # Dữ liệu quá ít hoặc chỉ có một lớp: train thẳng, không đo được gì có ý nghĩa
    if len(df) < 10 or y.nunique() < 2:
        pipeline = build_model_pipeline(model_key)
        pipeline.fit(X, y)
        joblib.dump(pipeline, MODEL_FILE)
        _write_metrics(
            {
                "model_key": model_key,
                "model_name": SUPPORTED_MODELS[model_key]["name"],
                "accuracy": 0.0,
                "precision": 0.0,
                "recall": 0.0,
                "f1": 0.0,
                "cv_f1_mean": 0.0,
                "cv_f1_std": 0.0,
                "dataset_size": len(df),
                "test_size": 0,
                "fake_news": int((y == LABEL_FAKE).sum()),
                "real_news": int((y == LABEL_REAL).sum()),
                "note": "Dữ liệu quá ít để đánh giá.",
            }
        )
        return pipeline, 0.0

    try:
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, stratify=y
        )
    except ValueError:
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42
        )

    pipeline = build_model_pipeline(model_key)
    pipeline.fit(X_train, y_train)
    y_pred = pipeline.predict(X_test)

    accuracy = float(pipeline.score(X_test, y_test))
    precision = float(precision_score(y_test, y_pred, pos_label=LABEL_FAKE, zero_division=0))
    recall = float(recall_score(y_test, y_pred, pos_label=LABEL_FAKE, zero_division=0))
    f1 = float(f1_score(y_test, y_pred, pos_label=LABEL_FAKE, zero_division=0))

    # Một lần chia 80/20 trên vài trăm mẫu rất nhiễu — CV cho con số ổn định hơn
    cv_mean, cv_std = 0.0, 0.0
    effective_cv = min(5, max(2, int((y == LABEL_FAKE).sum()), int((y == LABEL_REAL).sum())))
    try:
        scores = cross_val_score(
            build_model_pipeline(model_key), X, y, cv=effective_cv, scoring="f1_macro", n_jobs=1
        )
        cv_mean, cv_std = float(scores.mean()), float(scores.std())
    except Exception:
        pass

    # labels=[0,1] → ravel() trả về (true0_pred0, true0_pred1, true1_pred0, true1_pred1)
    fake_caught, fake_missed, real_flagged, real_ok = confusion_matrix(
        y_test, y_pred, labels=[LABEL_FAKE, LABEL_REAL]
    ).ravel()

    _write_metrics(
        {
            "model_key": model_key,
            "model_name": SUPPORTED_MODELS[model_key]["name"],
            "accuracy": accuracy,
            "precision": precision,
            "recall": recall,
            "f1": f1,
            "cv_f1_mean": cv_mean,
            "cv_f1_std": cv_std,
            "dataset_size": int(len(df)),
            "test_size": int(len(X_test)),
            "fake_news": int((y == LABEL_FAKE).sum()),
            "real_news": int((y == LABEL_REAL).sum()),
            "fake_caught": int(fake_caught),
            "fake_missed": int(fake_missed),
            "real_flagged_wrongly": int(real_flagged),
            "real_ok": int(real_ok),
            "trained_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }
    )

    joblib.dump(pipeline, MODEL_FILE)
    print(f"Đã huấn luyện lại ({SUPPORTED_MODELS[model_key]['name']}). Accuracy (test): {accuracy * 100:.1f}% | CV F1: {cv_mean:.3f}")
    return pipeline, accuracy


# ── Đối sánh tất cả mô hình ──────────────────────────────────────────────────
def compare_all_models(cv: int = 5) -> dict:
    """
    Huấn luyện và so sánh toàn bộ các mô hình trong SUPPORTED_MODELS
    trên cùng một tập dữ liệu (cùng train_test_split và cùng K-Fold).
    """
    _tao_du_lieu_mau()
    df = load_training_data()
    if len(df) == 0:
        return {}

    X = _to_text(df)
    y = df["nhan"]

    try:
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, stratify=y
        )
    except ValueError:
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42
        )

    results = {}
    effective_cv = min(cv, max(2, int((y == LABEL_FAKE).sum()), int((y == LABEL_REAL).sum())))

    for key, info in SUPPORTED_MODELS.items():
        pipe = build_model_pipeline(key)

        t0 = time.perf_counter()
        pipe.fit(X_train, y_train)
        fit_time = time.perf_counter() - t0

        y_pred = pipe.predict(X_test)
        acc = float(pipe.score(X_test, y_test))
        prec = float(precision_score(y_test, y_pred, pos_label=LABEL_FAKE, zero_division=0))
        rec = float(recall_score(y_test, y_pred, pos_label=LABEL_FAKE, zero_division=0))
        f1 = float(f1_score(y_test, y_pred, pos_label=LABEL_FAKE, zero_division=0))

        cv_mean, cv_std = 0.0, 0.0
        try:
            cv_pipe = build_model_pipeline(key)
            scores = cross_val_score(cv_pipe, X, y, cv=effective_cv, scoring="f1_macro", n_jobs=1)
            cv_mean, cv_std = float(scores.mean()), float(scores.std())
        except Exception as e:
            print(f"Lỗi CV mô hình {key}:", e)

        try:
            fake_caught, fake_missed, real_flagged, real_ok = confusion_matrix(
                y_test, y_pred, labels=[LABEL_FAKE, LABEL_REAL]
            ).ravel()
        except Exception:
            fake_caught, fake_missed, real_flagged, real_ok = 0, 0, 0, 0

        results[key] = {
            "key": key,
            "name": info["name"],
            "desc": info["desc"],
            "accuracy": acc,
            "precision": prec,
            "recall": rec,
            "f1": f1,
            "cv_f1_mean": cv_mean,
            "cv_f1_std": cv_std,
            "fit_time": round(fit_time, 4),
            "fake_caught": int(fake_caught),
            "fake_missed": int(fake_missed),
            "real_flagged_wrongly": int(real_flagged),
            "real_ok": int(real_ok),
        }

    comparison_data = {
        "models": results,
        "dataset_size": int(len(df)),
        "test_size": int(len(X_test)),
        "fake_news": int((y == LABEL_FAKE).sum()),
        "real_news": int((y == LABEL_REAL).sum()),
        "compared_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }

    with open(COMPARISON_FILE, "w", encoding="utf-8") as f:
        json.dump(comparison_data, f, ensure_ascii=False, indent=2)

    return results


def get_comparison_metrics() -> dict:
    if not os.path.exists(COMPARISON_FILE):
        return {}
    try:
        with open(COMPARISON_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data.get("models", {})
    except Exception:
        return {}


def get_comparison_data() -> dict:
    if not os.path.exists(COMPARISON_FILE):
        return {}
    try:
        with open(COMPARISON_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def _write_metrics(data: dict):
    with open(METRICS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


# ── Nạp model ────────────────────────────────────────────────────────────────
_cached_model: Pipeline | None = None


def _load_model() -> Pipeline | None:
    global _cached_model
    if _cached_model is not None:
        return _cached_model

    if os.path.exists(MODEL_FILE):
        try:
            _cached_model = joblib.load(MODEL_FILE)
            return _cached_model
        except Exception as e:
            print("Không nạp được model, sẽ train lại:", e)

    # BUG CŨ: gán thẳng retrain() (một tuple) vào _cached_model → predict() nổ
    pipeline, _ = retrain()
    _cached_model = pipeline
    return _cached_model


def reload_model() -> Pipeline | None:
    global _cached_model
    _cached_model = None
    return _load_model()


def get_metrics() -> dict:
    default = {
        "accuracy": 0.0, "precision": 0.0, "recall": 0.0, "f1": 0.0,
        "cv_f1_mean": 0.0, "cv_f1_std": 0.0,
        "dataset_size": 0, "test_size": 0, "fake_news": 0, "real_news": 0,
        "trained_at": None,
    }
    if not os.path.exists(METRICS_FILE):
        return default
    try:
        with open(METRICS_FILE, "r", encoding="utf-8") as f:
            return {**default, **json.load(f)}
    except Exception:
        return default


# ── Dự đoán ──────────────────────────────────────────────────────────────────
def predict(text: str) -> dict:
    """
    Trả về:
      label       : 0 (giả/lừa đảo) | 1 (có vẻ thật) | -1 (model chưa sẵn sàng)
      confidence  : xác suất của lớp được chọn
      is_certain  : confidence >= CONFIDENCE_THRESHOLD
      proba_fake / proba_real
    """
    model = _load_model()
    if model is None:
        return {
            "label": -1, "confidence": 0.0, "is_certain": False,
            "proba_fake": 0.5, "proba_real": 0.5,
            "error": "Model chưa sẵn sàng",
        }

    probas = model.predict_proba([text])[0]
    prob_dict = dict(zip(model.classes_, probas))
    proba_fake = float(prob_dict.get(LABEL_FAKE, 0.0))
    proba_real = float(prob_dict.get(LABEL_REAL, 0.0))
    label = LABEL_FAKE if proba_fake >= proba_real else LABEL_REAL
    confidence = float(max(probas))
    cfg_threshold = float(
        system_config.load_config().get("ml_confidence_threshold", CONFIDENCE_THRESHOLD)
    )

    return {
        "label": label,
        "confidence": confidence,
        "is_certain": confidence >= cfg_threshold,
        "proba_fake": proba_fake,
        "proba_real": proba_real,
    }


# ── Lưu feedback ─────────────────────────────────────────────────────────────
def save_feedback_sample(text: str, corrected_label: int):
    """
    Ghi một mẫu do người dùng sửa nhãn.

    Lưu ý: file này được gộp thẳng vào tập huấn luyện, nên nó cũng là
    bề mặt tấn công (ai cũng có thể bấm sai để đầu độc model).
    Xem README, mục "Kiểm duyệt feedback".
    """
    row = pd.DataFrame(
        [{
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "text": text,
            "label": int(corrected_label),
        }]
    )
    header = not os.path.exists(FEEDBACK_FILE)
    row.to_csv(
        FEEDBACK_FILE, mode="a", header=header, index=False, encoding="utf-8-sig"
    )
