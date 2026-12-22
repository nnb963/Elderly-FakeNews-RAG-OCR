"""
app_helpers.py — Tiện ích dựng HTML/JS an toàn cho giao diện Streamlit
"""

from __future__ import annotations

import json


def build_tts_html(speech_text: str, variant: str = "default") -> str:
    """
    Dựng đoạn HTML/JS phát giọng nói tiếng Việt qua Web Speech API.
    Escape triệt để `</` -> `<\\/` và ký tự ngắt dòng Unicode để ngăn chặn XSS script breakout.
    Hỗ trợ `variant="elderly"` với nút bấm cỡ đại, tốc độ đọc chậm rãi rõ chữ cho Ông Bà.
    """
    safe_json = (
        json.dumps(speech_text or "", ensure_ascii=False)
        .replace("</", r"<\/")
        .replace("\u2028", r"\u2028")
        .replace("\u2029", r"\u2029")
    )

    is_elderly = variant == "elderly"
    rate = "0.86" if is_elderly else "0.92"
    speak_label = (
        "🔊 BẤM VÀO ĐÂY ĐỂ NGHE ĐỌC KẾT QUẢ"
        if is_elderly
        else "🔊 Nghe đọc kết luận bằng giọng nói"
    )
    speak_style = (
        "background:#0F5132; color:#FFFFFF; border:3px solid #0A3622; border-radius:16px; "
        "padding:16px 26px; font-size:22px; font-weight:800; cursor:pointer; flex:1; min-height:68px; "
        "box-shadow:0 4px 10px rgba(15,81,50,0.18);"
        if is_elderly
        else "background:#1F3685; color:#fff; border:none; border-radius:10px; "
        "padding:11px 18px; font-size:17px; font-weight:700; cursor:pointer;"
    )
    stop_style = (
        "background:#FFFFFF; color:#111827; border:2.5px solid #9CA3AF; border-radius:16px; "
        "padding:16px 20px; font-size:20px; font-weight:700; cursor:pointer; min-height:68px;"
        if is_elderly
        else "background:#FFFFFF; color:#121A26; border:1.5px solid #CBD3DF; border-radius:10px; "
        "padding:11px 15px; font-size:16px; font-weight:600; cursor:pointer;"
    )
    hint_style = (
        "font-size:19px; font-weight:600; color:#0F5132; display:block; margin-top:6px;"
        if is_elderly
        else "font-size:14px; color:#445063;"
    )

    return f"""
    <div style="font-family:'Be Vietnam Pro',system-ui,sans-serif; margin: 4px 0;">
      <div style="display:flex; gap:12px; align-items:center; flex-wrap:wrap;">
        <button id="btnSpeak" style="{speak_style}">
          {speak_label}
        </button>
        <button id="btnStop" style="{stop_style}">
          ⏹️ Dừng đọc
        </button>
      </div>
      <span id="ttsHint" style="{hint_style}"></span>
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
          hint.innerText = "Thiết bị này chưa hỗ trợ đọc giọng nói.";
          return;
        }}
        window.speechSynthesis.cancel();
        const utter = new SpeechSynthesisUtterance(textToRead);
        utter.lang = "vi-VN";
        utter.rate = {rate};
        const voices = cachedVoices.length ? cachedVoices : window.speechSynthesis.getVoices();
        const viVoice = voices.find(v => v.lang && v.lang.toLowerCase().startsWith("vi"));
        if (viVoice) utter.voice = viVoice;
        utter.onstart = () => {{ hint.innerText = "🔊 Đang đọc to cho Bác nghe..."; }};
        utter.onend = () => {{ hint.innerText = "✅ Đã đọc xong. Bác có thể bấm nghe lại bất cứ lúc nào."; }};
        window.speechSynthesis.speak(utter);
      }};
      btnStop.onclick = () => {{
        if ('speechSynthesis' in window) window.speechSynthesis.cancel();
        hint.innerText = "";
      }};
    </script>
    """
