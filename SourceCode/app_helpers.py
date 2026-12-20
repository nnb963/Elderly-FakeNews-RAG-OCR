"""
app_helpers.py — Tiện ích dựng HTML/JS an toàn cho giao diện Streamlit
"""

from __future__ import annotations

import json


def build_tts_html(speech_text: str) -> str:
    """
    Dựng đoạn HTML/JS phát giọng nói tiếng Việt qua Web Speech API.
    Escape triệt để `</` -> `<\\/` và ký tự ngắt dòng Unicode để ngăn chặn XSS script breakout.
    """
    safe_json = (
        json.dumps(speech_text or "", ensure_ascii=False)
        .replace("</", r"<\/")
        .replace("\u2028", r"\u2028")
        .replace("\u2029", r"\u2029")
    )
    return f"""
    <div style="display:flex; gap:10px; align-items:center; font-family:'Be Vietnam Pro',sans-serif; margin: 4px 0;">
      <button id="btnSpeak" style="
        background:#1F3685; color:#fff; border:none; border-radius:10px;
        padding:11px 18px; font-size:17px; font-weight:700; cursor:pointer;">
        🔊 Nghe đọc kết luận bằng giọng nói
      </button>
      <button id="btnStop" style="
        background:#FFFFFF; color:#121A26; border:1.5px solid #CBD3DF; border-radius:10px;
        padding:11px 15px; font-size:16px; font-weight:600; cursor:pointer;">
        ⏹️ Dừng đọc
      </button>
      <span id="ttsHint" style="font-size:14px; color:#445063;"></span>
    </div>
    <script>
      const textToRead = {safe_json};
      const btnSpeak = document.getElementById("btnSpeak");
      const btnStop = document.getElementById("btnStop");
      const hint = document.getElementById("ttsHint");
      let cachedVoices = [];
      if ('speechSynthesis' in window) {{
        cachedVoices = window.speechSynthesis.getVoices();
        window.speechSynthesis.onvoiceschanged = () => {{
          cachedVoices = window.speechSynthesis.getVoices();
        }};
      }}
      btnSpeak.onclick = () => {{
        if (!('speechSynthesis' in window)) {{
          hint.innerText = "Trình duyệt chưa hỗ trợ đọc giọng nói.";
          return;
        }}
        window.speechSynthesis.cancel();
        const utter = new SpeechSynthesisUtterance(textToRead);
        utter.lang = "vi-VN";
        utter.rate = 0.92;
        const voices = cachedVoices.length ? cachedVoices : window.speechSynthesis.getVoices();
        const viVoice = voices.find(v => v.lang && v.lang.toLowerCase().startsWith("vi"));
        if (viVoice) utter.voice = viVoice;
        utter.onstart = () => {{ hint.innerText = "Đang đọc cho Bác nghe..."; }};
        utter.onend = () => {{ hint.innerText = "Đã đọc xong."; }};
        window.speechSynthesis.speak(utter);
      }};
      btnStop.onclick = () => {{
        if ('speechSynthesis' in window) window.speechSynthesis.cancel();
        hint.innerText = "";
      }};
    </script>
    """
