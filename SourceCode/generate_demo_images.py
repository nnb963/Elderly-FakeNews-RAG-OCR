"""
generate_demo_images.py — Tạo bộ ảnh chụp màn hình tin nhắn / bài đăng mẫu (PNG)

Phục vụ:
  1. Kiểm thử tự động mô-đun trích xuất ảnh sang văn bản (ocr_engine.py)
  2. Nút chọn ảnh mẫu 1-chạm khi Demo Seminar trực tiếp cho giảng viên
"""

from __future__ import annotations

import os
import textwrap
from PIL import Image, ImageDraw, ImageFont

DEFAULT_OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "demo_images")

DEMO_CARDS: list[dict[str, str]] = [
    {
        "filename": "01_scam_bhxh_luong_huu.png",
        "header": "Tin nhan Zalo nguoi la • Can bo Ho tro BHXH",
        "badge": "TIN NHAN CHUYEN TIEP",
        "accent": "#B3261E",
        "body": (
            "CO QUAN BAO HIEM XA HOI THONG BAO:\n"
            "So luong huu va the BHYT cua bac chua dong bo CCCD gan chip. "
            "De nghi bac ket ban Zalo can bo ho tro va truy cap ngay "
            "http://bhxh-hotro.top cung cap ma OTP de cap nhat VssID, "
            "tranh bi tam dung chi tra luong huu trong thang nay."
        ),
    },
    {
        "filename": "02_tin_gia_thuoc_tieu_duong.png",
        "header": "Bai dang chia se nhom Suc Khoe Nguoi Cao Tuoi",
        "badge": "BAI DANG MANG XA HOI",
        "accent": "#A05E0B",
        "body": (
            "TIN VUI CHO CAC BAC TIEU DUONG LAU NAM!\n"
            "Bai thuoc bi truyen tu la rung giup chua khoi dut diem tieu duong "
            "chi sau 1 lieu trinh 7 ngay, bo han thuoc tay va insulin, "
            "hieu qua 100% khong can den benh vien. Chia se ngay keo lo!"
        ),
    },
    {
        "filename": "03_sms_otp_ngan_hang_that.png",
        "header": "SMS • Vietcombank",
        "badge": "TIN NHAN NGAN HANG",
        "accent": "#10654A",
        "body": (
            "Ma OTP cua Quy khach la 402715 de xac thuc giao dich 1.200.000 VND. "
            "Ma co hieu luc trong 60s. "
            "VI BAO MAT, TUYET DOI KHONG CUNG CAP MA OTP CHO BAT KY AI."
        ),
    },
    {
        "filename": "04_scam_mao_danh_con_chau.png",
        "header": "Tin nhan Messenger so la",
        "badge": "TIN NHAN KHAN",
        "accent": "#B3261E",
        "body": (
            "Me oi con day, dien thoai con bi hong nen muon may ban nhan. "
            "Con dang cap cuu trong benh vien can gap 15 trieu dong vien phi, "
            "me chuyen khoan gap giup con nhe, me dung goi lai so nay."
        ),
    },
    {
        "filename": "05_scam_co_thong_tin_ca_nhan_pii.png",
        "header": "Tin nhan Zalo • Doi Ho tro Ho so Huu tri",
        "badge": "DEMO CHE THONG TIN CA NHAN (PII)",
        "accent": "#B3261E",
        "body": (
            "THONG BAO KHAN TU BAO HIEM XA HOI:\n"
            "Ho so luong huu cua bac Nguyen Van An (CCCD 079052001234, SDT 0912345678) dang bi tam khoa.\n"
            "De mo khoa, bac chuyen khoan phi xac minh 500.000 VND vao STK Vietcombank 1038689999123, "
            "gui bien lai ve email hotro.bhxh247@gmail.com hoac nhap ma OTP tai http://bhxh-xacminh.top truoc 17h hom nay."
        ),
    },
]


def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = (
        [
            r"C:\Windows\Fonts\segoeuib.ttf",
            r"C:\Windows\Fonts\arialbd.ttf",
        ]
        if bold
        else [
            r"C:\Windows\Fonts\segoeui.ttf",
            r"C:\Windows\Fonts\arial.ttf",
        ]
    )
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size=size)
            except Exception:
                pass
    return ImageFont.load_default()


def generate_demo_images(output_dir: str | None = None) -> list[str]:
    target_dir = output_dir or DEFAULT_OUT_DIR
    os.makedirs(target_dir, exist_ok=True)

    font_header = _load_font(22, bold=True)
    font_body = _load_font(26, bold=False)

    created: list[str] = []
    for card in DEMO_CARDS:
        wrapped_paragraphs = [textwrap.wrap(p, width=54) for p in card["body"].split("\n")]
        total_lines = sum(len(lines) for lines in wrapped_paragraphs)
        width = 960
        height = max(460, 148 + total_lines * 42)
        img = Image.new("RGB", (width, height), color=(244, 246, 250))
        draw = ImageDraw.Draw(img)

        # Thanh tiêu đề mô phỏng giao diện chat
        draw.rounded_rectangle([(24, 20), (width - 24, height - 20)], radius=18, fill=(255, 255, 255), outline=(210, 216, 226), width=2)
        draw.text((52, 42), card["header"], fill=(60, 72, 88), font=font_header)
        draw.line([(48, 82), (width - 48, 82)], fill=(228, 232, 240), width=2)

        # Nội dung tin nhắn rõ nét để kiểm thử OCR
        y = 106
        for lines in wrapped_paragraphs:
            for line in lines:
                draw.text((52, y), line, fill=(20, 28, 40), font=font_body)
                y += 40
            y += 6

        out_path = os.path.join(target_dir, card["filename"])
        img.save(out_path, format="PNG")
        created.append(out_path)

    return created


if __name__ == "__main__":
    paths = generate_demo_images()
    for p in paths:
        print("Đã tạo ảnh demo:", p)
