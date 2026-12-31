import os
import re
import json
import uuid
import time
import shutil
import secrets
import threading
import subprocess
import urllib.request
import urllib.error

from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse


# ==================================================
# TURKISH AI NAME BY BURAK
# ==================================================

APP_NAME = "Turkish AI Name by Burak"

HOST = "127.0.0.1"
PORT = 8766

MODEL = os.getenv("BURAK_MODEL", "qwen3:4b")

OLLAMA = "http://127.0.0.1:11434"

ROOT = Path(__file__).resolve().parent
GAMES = ROOT / "games"

GAMES.mkdir(exist_ok=True)

TOKEN = os.getenv("BURAK_TOKEN", "")

LOCK = threading.Lock()

MAX_INPUT = 12000


# ==================================================
# DILLER
# ==================================================

LANGUAGES = {
    "tr": "Türkçe",
    "en": "English",
    "de": "Deutsch",
    "fr": "Français",
    "es": "Español",
    "it": "Italiano",
    "pt": "Português",
    "nl": "Nederlands",
    "ru": "Русский",
    "uk": "Українська",
    "ar": "العربية",
    "fa": "فارسی",
    "hi": "हिन्दी",
    "bn": "বাংলা",
    "zh": "中文",
    "ja": "日本語",
    "ko": "한국어",
    "el": "Ελληνικά",
    "he": "עברית",
    "th": "ไทย",
    "vi": "Tiếng Việt",
    "id": "Bahasa Indonesia",
    "pl": "Polski",
    "sv": "Svenska",
    "da": "Dansk",
    "fi": "Suomi",
    "no": "Norsk",
    "cs": "Čeština",
    "ro": "Română",
    "hu": "Magyar",
    "az": "Azərbaycanca"
}


LANGUAGE_WORDS = {
    "tr": [
        "merhaba", "bana", "oyun", "yap",
        "yapar", "istiyorum", "nasıl",
        "neden", "güzel", "olsun",
        "kod", "düzelt", "bir"
    ],
    "en": [
        "hello", "please", "create",
        "make", "game", "how", "what",
        "build", "with", "the"
    ],
    "es": [
        "hola", "quiero", "juego",
        "gracias", "hacer", "favor"
    ],
    "fr": [
        "bonjour", "merci", "jeu",
        "avec", "pour", "faire"
    ],
    "de": [
        "hallo", "bitte", "spiel",
        "machen", "ich", "möchte"
    ],
    "it": [
        "ciao", "grazie", "gioco",
        "voglio", "crea"
    ],
    "pt": [
        "olá", "obrigado", "jogo",
        "quero", "criar"
    ]
}


def normalize_language(code):
    if not isinstance(code, str):
        return "tr"

    code = code.lower().replace("_", "-")
    code = code.split("-")[0]

    return code if code in LANGUAGES else "tr"


def detect_language(text, browser="tr"):
    if not isinstance(text, str):
        return normalize_language(browser)

    scripts = [
        ("ja", r"[\u3040-\u30ff]"),
        ("ko", r"[\uac00-\ud7af]"),
        ("zh", r"[\u4e00-\u9fff]"),
        ("ar", r"[\u0600-\u06ff]"),
        ("he", r"[\u0590-\u05ff]"),
        ("hi", r"[\u0900-\u097f]"),
        ("bn", r"[\u0980-\u09ff]"),
        ("th", r"[\u0e00-\u0e7f]"),
        ("el", r"[\u0370-\u03ff]"),
        ("ru", r"[\u0400-\u04ff]")
    ]

    for language, pattern in scripts:
        if re.search(pattern, text):
            return language

    value = text.casefold()

    if re.search(r"[ğış]", value):
        return "tr"

    words = re.findall(r"[^\W\d_]+", value)

    scores = {
        language: sum(
            word in hints for word in words
        )
        for language, hints in LANGUAGE_WORDS.items()
    }

    winner = max(scores, key=scores.get)

    if scores[winner] > 0:
        return winner

    return normalize_language(browser)


def choose_language(text, selected="auto", browser="tr"):
    if selected != "auto":
        return normalize_language(selected)

    return detect_language(text, browser)


# ==================================================
# QWEN
# ==================================================

def ollama_request(endpoint, payload=None, timeout=120):
    url = OLLAMA + endpoint

    if payload is None:
        request = urllib.request.Request(url)
    else:
        request = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST"
        )

    with urllib.request.urlopen(
        request,
        timeout=timeout
    ) as response:
        return json.load(response)


def ask_qwen(
    prompt,
    language="tr",
    max_tokens=2000,
    system_extra=""
):
    language = normalize_language(language)

    language_name = LANGUAGES[language]

    system = f"""
You are Turkish AI Name by Burak.

Respond in {language_name}.

Rules:
- Answer in the user's selected language.
- Never begin in English unless English is selected.
- Preserve programming syntax.
- Do not invent test results.
- Do not claim code works without verification.
- Follow the user's actual request.
- If writing a game, provide complete code.
- Avoid unfinished placeholders.

{system_extra}
"""

    payload = {
        "model": MODEL,
        "stream": False,
        "think": False,
        "messages": [
            {
                "role": "system",
                "content": system
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        "options": {
            "temperature": 0.3,
            "num_predict": max_tokens
        }
    }

    result = ollama_request(
        "/api/chat",
        payload,
        timeout=600
    )

    answer = result.get(
        "message", {}
    ).get("content", "")

    if not answer.strip():
        raise RuntimeError("Qwen boş yanıt verdi.")

    return answer


# ==================================================
# 14 UZMAN ROLU
# ==================================================

AGENTS = [
    ("Yönetici", "Görevin hedeflerini belirle."),
    ("Planlamacı", "Uygulanabilir plan oluştur."),
    ("Yazılımcı", "Kod mimarisini incele."),
    ("Oyun Uzmanı", "Oynanışı değerlendir."),
    ("3B Uzmanı", "Üç boyutlu sahneyi değerlendir."),
    ("Grafik Uzmanı", "Görsel kaliteyi değerlendir."),
    ("Video Uzmanı", "Video üretimini değerlendir."),
    ("Tasarımcı", "Arayüzü değerlendir."),
    ("Performans Uzmanı", "Performansı değerlendir."),
    ("Güvenlik Uzmanı", "Güvenliği değerlendir."),
    ("Test Uzmanı", "Testleri belirle."),
    ("Hata Uzmanı", "Olası hataları belirle."),
    ("Dil Uzmanı", "Dil kalitesini değerlendir."),
    ("Kalite Müdürü", "Eksikleri ve kaliteyi değerlendir.")
]


def select_agents(count):
    if count not in (7, 10, 14):
        raise ValueError("Ajan sayısı geçersiz.")

    if count == 14:
        return AGENTS

    return AGENTS[:count - 1] + [AGENTS[-1]]


def run_agents(task, count, language):
    results = []

    for name, instruction in select_agents(count):
        prompt = f"""
Kullanıcı isteği:
{task}

Uzman:
{name}

Görev:
{instruction}

Kısa, somut ve uygulanabilir değerlendirme yap.
"""

        try:
            answer = ask_qwen(
                prompt,
                language,
                max_tokens=300
            )
        except Exception as error:
            answer = "Uzman çalıştırılamadı: " + str(error)

        results.append({
            "name": name,
            "answer": answer
        })

    return results


# ==================================================
# GOREV ALGILAMA
# ==================================================

def detect_task(text):
    text = text.casefold()

    if any(word in text for word in [
        "oyun", "game", "yarış",
        "racing", "platform", "futbol"
    ]):
        return "game"

    if any(word in text for word in [
        "video", "film", "animation"
    ]):
        return "video"

    if any(word in text for word in [
        "resim", "görsel", "image",
        "picture"
    ]):
        return "image"

    if any(word in text for word in [
        "kod", "code", "python",
        "javascript", "program"
    ]):
        return "code"

    return "chat"


# ==================================================
# OYUN URETIMI
# ==================================================

GAME_RULES = """
Create a complete playable HTML5 game.

Requirements:
- One complete HTML file.
- Embedded CSS and JavaScript.
- Working controls.
- A real game loop.
- Clear objective.
- Win or lose conditions.
- Restart functionality.
- Score or progress indicator.
- Responsive interface.
- Appropriate mechanics for the requested genre.
- Do not make the player win automatically.
- Do not end immediately without player interaction.
- Do not leave placeholder functions.
- Return only HTML code.

If the request asks for 3D:
- Use a real browser 3D library when appropriate.
- Explain external dependencies separately.
- Do not claim photorealism without suitable assets.
"""


def extract_html(text):
    match = re.search(
        r"<!doctype html>[\s\S]*?</html>",
        text,
        flags=re.IGNORECASE
    )

    return match.group(0) if match else ""


def check_javascript(html):
    node = shutil.which("node")

    if not node:
        return {
            "tested": False,
            "passed": False,
            "message": "Node.js bulunamadı."
        }

    scripts = re.findall(
        r"<script(?:\s[^>]*)?>([\s\S]*?)</script>",
        html,
        flags=re.IGNORECASE
    )

    if not scripts:
        return {
            "tested": True,
            "passed": False,
            "message": "JavaScript bulunamadı."
        }

    filename = ROOT / ("check_" + uuid.uuid4().hex + ".js")

    try:
        filename.write_text(
            "\n".join(scripts),
            encoding="utf-8"
        )

        result = subprocess.run(
            [node, "--check", str(filename)],
            capture_output=True,
            text=True,
            timeout=20
        )

        return {
            "tested": True,
            "passed": result.returncode == 0,
            "message": result.stderr[:1000]
        }

    finally:
        filename.unlink(missing_ok=True)


def check_game(html):
    lowered = html.casefold()

    checks = {
        "HTML başlangıcı": "<!doctype html>" in lowered,
        "HTML bitişi": "</html>" in lowered,
        "JavaScript": "<script" in lowered,
        "Oyun döngüsü": (
            "requestanimationframe" in lowered
            or "setinterval" in lowered
        ),
        "Kontroller": any(
            word in lowered for word in [
                "keydown", "pointerdown", "touchstart"
            ]
        ),
        "Yeniden başlatma": any(
            word in lowered for word in [
                "restart", "reset", "yeniden"
            ]
        )
    }

    syntax = check_javascript(html)

    return {
        "passed": all(checks.values()) and syntax["passed"],
        "checks": checks,
        "syntax": syntax
    }


def generate_game(task, language):
    last_error = ""

    for attempt in range(3):
        prompt = f"""
User request:
{task}

Previous validation problem:
{last_error}

{GAME_RULES}

Output a complete HTML document.
"""

        raw = ask_qwen(
            prompt,
            language,
            max_tokens=7000
        )

        html = extract_html(raw)

        validation = check_game(html)

        if validation["passed"]:
            filename = "game_" + uuid.uuid4().hex[:12] + ".html"

            path = GAMES / filename

            path.write_text(
                html,
                encoding="utf-8"
            )

            return {
                "created": True,
                "filename": filename,
                "validation": validation
            }

        last_error = json.dumps(
            validation,
            ensure_ascii=False
        )

    return {
        "created": False,
        "error": "Oyun üç denemede doğrulamadan geçemedi."
    }


# ==================================================
# ANA MOTOR
# ==================================================

def run_company(
    task,
    count=7,
    language="auto",
    browser_language="tr"
):
    if not isinstance(task, str):
        raise ValueError("Görev metin olmalı.")

    task = task.strip()

    if not task or len(task) > MAX_INPUT:
        raise ValueError("Geçersiz görev uzunluğu.")

    selected_language = choose_language(
        task,
        language,
        browser_language
    )

    task_type = detect_task(task)

    agents = run_agents(
        task,
        count,
        selected_language
    )

    result = {
        "task": task,
        "task_type": task_type,
        "language": selected_language,
        "language_name": LANGUAGES[selected_language],
        "agents": agents
    }

    if task_type == "game":
        result["game"] = generate_game(
            task,
            selected_language
        )

    elif task_type in ("image", "video"):
        result["answer"] = (
            "Bu sürümde gerçek görsel/video üretim motoru "
            "bağlı değil. Üretim tamamlandı olarak gösterilmiyor."
        )

    else:
        result["answer"] = ask_qwen(
            task,
            selected_language,
            max_tokens=3000
        )

    return result


# ==================================================
# BAGLANTI TESTLERI
# ==================================================

def diagnostics():
    report = {
        "server": True,
        "ollama": False,
        "model": False,
        "turkish_response": False
    }

    try:
        models = ollama_request("/api/tags", timeout=10)

        report["ollama"] = True

        names = [
            item.get("name", "")
            for item in models.get("models", [])
        ]

        report["model"] = MODEL in names

        if report["model"]:
            answer = ask_qwen(
                "Yalnızca MERHABA yaz.",
                "tr",
                max_tokens=30
            )

            report["turkish_response"] = (
                "merhaba" in answer.casefold()
            )

    except Exception as error:
        report["error"] = str(error)

    return report


# ==================================================
# WEB SUNUCUSU
# ==================================================

class Handler(BaseHTTPRequestHandler):

    def send_json(self, data, status=200):
        body = json.dumps(
            data,
            ensure_ascii=False
        ).encode("utf-8")

        self.send_response(status)
        self.send_header(
            "Content-Type",
            "application/json; charset=utf-8"
        )
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def authorized(self):
        if not TOKEN:
            return True

        supplied = self.headers.get("Authorization", "")

        return secrets.compare_digest(
            supplied,
            "Bearer " + TOKEN
        )

    def do_GET(self):
        path = urlparse(self.path).path

        if path == "/":
            file = ROOT / "index.html"

            if not file.exists():
                self.send_error(404)
                return

            content = file.read_bytes()

            self.send_response(200)
            self.send_header(
                "Content-Type",
                "text/html; charset=utf-8"
            )
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)
            return

        if path == "/api/health":
            self.send_json({
                "ok": True,
                "app": APP_NAME
            })
            return

        if path == "/api/diagnostics":
            if not self.authorized():
                self.send_json({"error": "Yetkisiz."}, 401)
                return

            self.send_json(diagnostics())
            return

        if path.startswith("/games/"):
            if not self.authorized():
                self.send_json({"error": "Yetkisiz."}, 401)
                return

            filename = path.split("/")[-1]

            if not re.fullmatch(
                r"game_[a-f0-9]{12}\.html",
                filename
            ):
                self.send_error(404)
                return

            file = GAMES / filename

            if not file.is_file():
                self.send_error(404)
                return

            content = file.read_bytes()

            self.send_response(200)
            self.send_header(
                "Content-Type",
                "text/html; charset=utf-8"
            )
            self.send_header(
                "Content-Security-Policy",
                "sandbox allow-scripts"
            )
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)
            return

        self.send_error(404)

    def do_POST(self):
        if self.path != "/api/run":
            self.send_error(404)
            return

        if not self.authorized():
            self.send_json({"error": "Yetkisiz."}, 401)
            return

        try:
            length = int(
                self.headers.get("Content-Length", "0")
            )

            if not 0 < length <= 50000:
                raise ValueError("Geçersiz istek.")

            payload = json.loads(
                self.rfile.read(length)
            )

            if not LOCK.acquire(blocking=False):
                self.send_json(
                    {"error": "Başka görev çalışıyor."},
                    429
                )
                return

            try:
                result = run_company(
                    task=payload.get("task", ""),
                    count=int(payload.get("count", 7)),
                    language=payload.get("language", "auto"),
                    browser_language=payload.get(
                        "browser_language", "tr"
                    )
                )
            finally:
                LOCK.release()

            self.send_json(result)

        except (ValueError, TypeError, json.JSONDecodeError):
            self.send_json(
                {"error": "Geçersiz istek."},
                400
            )

        except Exception as error:
            print("Sunucu hatası:", error)

            self.send_json(
                {"error": "İşlem başarısız."},
                500
            )


def main():
    print(APP_NAME)
    print("Model:", MODEL)
    print(f"Adres: http://{HOST}:{PORT}")

    if not TOKEN:
        print(
            "UYARI: Erişim anahtarı ayarlanmamış. "
            "Sunucuyu internete açmayın."
        )

    server = ThreadingHTTPServer(
        (HOST, PORT),
        Handler
    )

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
