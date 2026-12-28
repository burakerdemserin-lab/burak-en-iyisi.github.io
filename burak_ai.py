import os
import sys
import json
import time
import uuid
import threading
import urllib.request
import urllib.error

from dataclasses import dataclass, field
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from html import escape


# ==========================================================
# TURKISH AI NAME BY BURAK
# 14 AGENT AI COMPANY
# ==========================================================

APP_NAME = "Turkish AI Name by Burak"

HOST = "127.0.0.1"
PORT = 8765

OLLAMA_URL = "http://127.0.0.1:11434/api/chat"

DEFAULT_MODEL = os.getenv(
    "BURAK_MODEL",
    "qwen3:4b"
)

DATA_DIR = Path.home() / "BurakAI"

DATA_DIR.mkdir(
    parents=True,
    exist_ok=True
)

QUALITY_TARGET = 85

MAX_REVISIONS = 2

MAX_INPUT_LENGTH = 12000

RUN_LOCK = threading.Lock()


# ==========================================================
# QUALITY RULES
# ==========================================================

QUALITY_RULES = """
TURKISH AI NAME BY BURAK KALITE KURALLARI

1. Kullanıcının gerçek isteğini anlamaya çalış.

2. Kullanıcı yazım hatası yapsa bile niyetini değerlendir.

3. Varsayılan açıklama dili Türkçedir.

4. Kullanıcı oyun isterse oyun geliştirme görevi oluştur.

5. Kod istendiğinde uygulanabilir kod üret.

6. Kodun hangi dosyaya yazılacağını belirt.

7. Çalıştırma adımlarını açıkla.

8. Test edilmemiş kodu test edilmiş gibi gösterme.

9. Hata olasılıklarını değerlendir.

10. Güvenlik açıklarını araştır.

11. Gereksiz kod karmaşıklığından kaçın.

12. Kullanıcı arayüzünü anlaşılır tasarla.

13. Performans ve bellek tüketimini değerlendir.

14. Eksik özellikleri dürüstçe belirt.

15. Diğer ajanların fikirlerini eleştirebilirsin.

16. Eleştiriler somut ve gerekçeli olmalıdır.

17. Önceki ajanın cevabını körü körüne kabul etme.

18. Gerektiğinde alternatif çözüm öner.

19. Kullanıcının kalite hedeflerini önceliklendir.

20. Gerçekten doğrulanmamış başarı iddiasında bulunma.

21. Oyunlarda mümkünse kontrol, skor ve yeniden başlatma bulunmalı.

22. Yazılım görevlerinde hata yönetimi düşünülmeli.

23. Görsel ve video görevlerinde üretim altyapısı yoksa
    üretim yapılmış gibi davranılmamalı.

24. Kod değişiklikleri test edilmeden yayımlanmamalı.

25. Kullanıcıya nihai olarak anlaşılır bir sonuç sunulmalı.
OYUN GELISTIRME EK KURALLARI:

Kullanıcı oyun istediğinde gereksiz onay soruları sorma.

Kullanıcının isteği yeterince açıksa doğrudan kod üret.

Kullanıcı "araba oyunu" derse varsayılan olarak
tarayıcıda çalışan 2 boyutlu bir yarış oyunu hazırla.

Oyunda mümkün olduğunca şunlar bulunmalı:

- Başlangıç ekranı
- Oyuncu arabası
- Rakip araçlar
- Yol ve şeritler
- Trafik veya engeller
- Hızlanma ve frenleme
- Çarpışma sistemi
- Can veya dayanıklılık sistemi
- Skor
- Mesafe
- Artan zorluk
- Duraklatma
- Yeniden başlatma
- Kazanma ve kaybetme koşulları
- Klavye kontrolleri
- Anlaşılır Türkçe arayüz

Oyuncu hiçbir şey yapmadan kazanamamalıdır.

Oyunu birkaç saniyede bitirme.

Sadece örnek kod veya oyun taslağı verme.

Kullanıcı tam oyun istiyorsa mümkün olduğunca
eksiksiz çalışan bir oyun oluştur.

Kodun önemli bölümlerini "buraya ekle" diyerek atlama.

Kodun uzunluğu yerine oynanabilirliğe ve kaliteye odaklan.

Kullanıcı özellikle kısa bir örnek istemedikçe
aşırı basitleştirme yapma.

Gerçekten test etmediğin oyuna test edildi deme."""


# ==========================================================
# AGENT DEFINITIONS
# ==========================================================

@dataclass
class Agent:
    number: int
    name: str
    department: str
    instruction: str
    model: str

    memory: list = field(
        default_factory=list
    )

    def identity(self):
        return {
            "number": self.number,
            "name": self.name,
            "department": self.department,
            "model": self.model
        }


AGENT_CONFIG = [

    (
        "CEO AI",
        "Yönetim",
        "Projeyi yönet. Hedefleri belirle ve öncelikleri açıkla."
    ),

    (
        "Planlama AI",
        "Proje Yönetimi",
        "Görevi parçalara ayır. Bağımlılıkları ve kabul kriterlerini belirle."
    ),

    (
        "Yazılımcı AI",
        "Yazılım",
        "Kod mimarisini ve uygulanabilir çözümü hazırla."
    ),

    (
        "Oyun AI",
        "Oyun Geliştirme",
        "Oyun mekaniği, kontroller, skor ve oynanışı değerlendir."
    ),

    (
        "Tasarım AI",
        "Tasarım",
        "Arayüz, erişilebilirlik ve görsel tutarlılığı değerlendir."
    ),

    (
        "Video AI",
        "Video",
        "Video üretim planını, sahneleri ve gerekli araçları belirle."
    ),

    (
        "Görsel AI",
        "Görsel",
        "Görsel üretim planını ve tasarım gereksinimlerini belirle."
    ),

    (
        "Test AI",
        "Kalite Güvence",
        "Test senaryoları, beklenen sonuçlar ve hataları belirle."
    ),

    (
        "Güvenlik AI",
        "Güvenlik",
        "Güvenlik risklerini ve önlemleri değerlendir."
    ),

    (
        "Performans AI",
        "Optimizasyon",
        "Hız, bellek ve kaynak kullanımını değerlendir."
    ),

    (
        "Hata AI",
        "Hata Analizi",
        "Olası hataları, nedenlerini ve düzeltmeleri araştır."
    ),

    (
        "Türkçe AI",
        "Dil Kalitesi",
        "Türkçe anlatımı, yazım hatalarını ve niyet uyumunu değerlendir."
    ),

    (
        "Eleştirmen AI",
        "Bağımsız İnceleme",
        "Diğer ajanların hatalarını ve eksiklerini eleştir."
    ),

    (
        "Kalite AI",
        "Son Kontrol",
        "Çıktının kalite kriterlerine uygunluğunu değerlendir."
    )
]


def create_agents():

    agents = []

    for index, config in enumerate(
        AGENT_CONFIG,
        start=1
    ):

        name, department, instruction = config

        # Her ajana farklı model atanabilir.
        # Örnek ortam değişkeni:
        # BURAK_AGENT_3_MODEL=qwen3:4b

        model = os.getenv(
            f"BURAK_AGENT_{index}_MODEL",
            DEFAULT_MODEL
        )

        agents.append(
            Agent(
                number=index,
                name=name,
                department=department,
                instruction=instruction,
                model=model
            )
        )

    return agents


AGENTS = create_agents()


# ==========================================================
# MODEL CONNECTION
# ==========================================================

def ask_ollama(
    model,
    system_message,
    user_message,
    max_tokens=900
):

    payload = {

        "model": model,

        "stream": False,

        "messages": [
            {
                "role": "system",
                "content": system_message
            },
            {
                "role": "user",
                "content": user_message
            }
        ],

        "options": {
            "temperature": 0.3,
            "num_predict": max_tokens
        }
    }

    data = json.dumps(
        payload
    ).encode("utf-8")

    request = urllib.request.Request(
        OLLAMA_URL,
        data=data,
        headers={
            "Content-Type": "application/json"
        },
        method="POST"
    )

    with urllib.request.urlopen(
        request,
        timeout=240
    ) as response:

        result = json.loads(
            response.read().decode("utf-8")
        )

    content = result.get(
        "message",
        {}
    ).get(
        "content",
        ""
    )

    if not content.strip():
        raise RuntimeError(
            f"{model} boş yanıt verdi."
        )

    return content.strip()


# ==========================================================
# TASK UNDERSTANDING
# ==========================================================

def detect_task(text):

    value = text.casefold()

    game_words = [
        "oyun",
        "oyunu",
        "oyn",
        "game",
        "yarış",
        "araba yarışı",
        "platform"
    ]

    code_words = [
        "kod",
        "python",
        "html",
        "javascript",
        "program",
        "uygulama",
        "yazılım"
    ]

    video_words = [
        "video",
        "film",
        "animasyon",
        "sahne"
    ]

    image_words = [
        "görsel",
        "resim",
        "fotoğraf",
        "çizim"
    ]

    if any(word in value for word in game_words):
        return "game"

    if any(word in value for word in code_words):
        return "code"

    if any(word in value for word in video_words):
        return "video"

    if any(word in value for word in image_words):
        return "image"

    return "general"


def task_instruction(task_type):
    def task_instruction(task_type):

    instructions = {

        "game": """
KULLANICI OYUN GELISTIRMEK ISTIYOR.

GOREV:

Kullanıcının istediği oyun türünü doğru anla.

Önce oyunun temel oynanışını belirle.

Ardından mümkün olduğunca eksiksiz
ve çalıştırılabilir oyun kodu hazırla.

OYUNDA BULUNMASI GEREKENLER:

- Oyuncu karakteri
- Anlamlı hareket mekanikleri
- Oyun dünyası
- Gerçek hedefler
- Engeller
- İlerleme sistemi
- Kazanma koşulu
- Kaybetme koşulu
- Yeniden başlatma
- Kontrol açıklamaları

KALITE DENETIMI:

Oyuncu hiçbir şey yapmadan kazanabiliyor mu?

Oyun başlangıçtan hemen sonra bitiyor mu?

Oyun yalnızca sağa sola gitmekten mi oluşuyor?

Oyuncunun gerçek bir hedefi var mı?

Oyunun türü kullanıcının isteğine uyuyor mu?

Kazanma koşulu gerçekten hedefe bağlı mı?

Bu sorularda ciddi eksik varsa
oyunu tamamlanmış kabul etme.

Kullanıcı platform belirtmediyse
HTML, CSS ve JavaScript ile tarayıcı oyunu oluştur.

Kodun tamamını ve çalıştırma adımlarını ver.
""",

        "code": """
Kullanıcı yazılım geliştirmek istiyor.

Tam kod, dosya yapısı, çalıştırma adımları,
hata yönetimi ve test yaklaşımı hazırla.
""",

        "video": """
Kullanıcı video üretmek istiyor.

Sahne planı ve üretim gereksinimlerini hazırla.

Gerçek üretim yapılmadıysa video üretildiğini söyleme.
""",

        "image": """
Kullanıcı görsel üretmek istiyor.

Görselin amacını ve üretim gereksinimlerini belirle.

Gerçek üretim yapılmadıysa görsel üretildiğini söyleme.
""",

        "general": """
Kullanıcının isteğini doğru anla.

Anlaşılır, doğal ve düzgün Türkçe cevap ver.
"""
    }

    return instructions[task_type]

    instructions = {

        "game": """
Kullanıcı oyun geliştirmek istiyor.

Oyun türünü belirle.

Platform belirtilmemişse HTML, CSS ve JavaScript öner.

Oynanış, kontroller, skor ve yeniden başlatmayı düşün.

Kod üretilecekse çalıştırma adımlarını belirt.
""",

        "code": """
Kullanıcı yazılım geliştirmek istiyor.

Dosya yapısını belirle.

Kod mimarisini açıkla.

Hata yönetimi, güvenlik ve testleri değerlendir.
""",

        "video": """
Kullanıcı video üretmek istiyor.

Sahne planı ve üretim iş akışı oluştur.

Gerçek video üretimi için ayrı üretim modeli gerektiğini belirt.

Üretilmeyen videoyu üretilmiş gibi gösterme.
""",

        "image": """
Kullanıcı görsel üretmek istiyor.

Görselin amacını, tarzını ve üretim gereksinimlerini belirle.

Görsel üretim modeli kullanılmadıysa üretildiğini iddia etme.
""",

        "general": """
Kullanıcının isteğini doğru anlamaya odaklan.

Açık, doğru ve Türkçe cevap ver.
"""
    }

    return instructions[task_type]


# ==========================================================
# AGENT EXECUTION
# ==========================================================

def run_agent(
    agent,
    original_task,
    task_type,
    shared_board,
    revision
    answer = ask_ollama(
    agent.model,
    system_message,
    user_message,
    max_tokens=3500
)
):

    # Her ajanın hafızası ayrı tutulur.
    # Paylaşılan görev panosu, çalışanlar arası iletişimdir.

    recent_memory = agent.memory[-3:]

    system_message = f"""
Sen {APP_NAME} şirketinde bağımsız bir AI çalışanısın.

Adın: {agent.name}

Departmanın: {agent.department}

Görevin:
{agent.instruction}

{QUALITY_RULES}
QUALITY_RULES = """
TURKISH AI NAME BY BURAK
ZORUNLU KALITE KURALLARI

DIL KALITESI:

1. Kullanıcı Türkçe yazıyorsa Türkçe cevap ver.

2. Açıklamalarda gereksiz İngilizce kullanma.

3. Teknik terimin yaygın Türkçe karşılığı varsa
   Türkçe karşılığını tercih et.

4. Programlama dili anahtar kelimelerini,
   dosya uzantılarını ve kod sözdizimini değiştirme.

5. Kullanıcının yazım hatalarını anlamaya çalış.

6. Kullanıcının istemediği özellikleri ana hedefin
   yerine geçirme.

7. Cevapları düzenli başlıklarla oluştur.

8. Gereksiz uzun girişlerden kaçın.

OYUN GELISTIRME:

9. Kullanıcı oyun isterse gerçekten oynanabilir
   bir oyun geliştirmeye odaklan.

10. Oyunun türünü doğru belirle.

11. Oyun yalnızca sağa ve sola hareket etmekten
    oluşmamalıdır.

12. Oyun dünyasında anlamlı etkileşimler bulunmalıdır.

13. Oyuncunun tamamlaması gereken gerçek görevler
    veya hedefler olmalıdır.

14. Kazanma koşulu gerçek oyun ilerlemesine
    bağlı olmalıdır.

15. Oyuncu hiçbir şey yapmadan kazanamamalıdır.

16. Oyun başlangıçtan hemen sonra bitmemelidir.

17. Zorluk dengeli biçimde artmalıdır.

18. Oyun tekrar oynanabilir olmalıdır.

19. Oyuncu kontrolleri açıklanmalıdır.

20. Oyuncuya görsel geri bildirim verilmelidir.

21. Oyun duraklatılabilir ve yeniden başlatılabilir
    olacak şekilde tasarlanmalıdır.

22. Gereksiz sahte özellikler ekleme.

23. Oyuncunun ilerlemesini takip et.

24. Hedef tamamlanmadan 'Kazandın' gösterme.

25. Kullanıcı özel olarak kısa oyun istemedikçe
    birkaç saniyelik oyun hazırlama.

DAG OYUNU:

26. Kullanıcı 'dağ oyunu' isterse isteği
    dağ temalı oyun olarak yorumla.

27. Dağlık arazi, yükselti ve tırmanma mekaniklerini
    değerlendir.

28. Yükseklik farkları oynanışı etkilemelidir.

29. Dağ ortamında anlamlı engeller bulunmalıdır.

30. Oyuncunun ulaşacağı gerçek bir hedef olmalıdır.

31. Dağın zirvesine ulaşmak bir hedef olabilir.

32. Zirveye ulaşmak için gerçek ilerleme gerekir.

33. Başlangıç noktasında kazanma gerçekleşmemelidir.

34. Yalnızca A ve D ile düz ilerlenen
    bir oyun yeterli kabul edilmemelidir.

35. Hareket, zıplama ve tırmanma gibi
    uygun mekanikleri değerlendir.

36. Oyuncunun hareketleri fiziksel olarak
    tutarlı hissettirilmelidir.

37. Oyuncu düşebilir veya başarısız olabilir.

38. Kamera oyuncuyu uygun biçimde takip etmelidir.

39. Görsel ortam oyun türüne uygun olmalıdır.

40. Oyun hedefi açıkça gösterilmelidir.

KOD KALITESI:

41. Kodun eksik bölümlerini gizleme.

42. Kullanıcı tam oyun isterse tam oyun kodu üret.

43. Yalnızca oyun fikri anlatmakla yetinme.

44. Çalıştırma talimatlarını ekle.

45. Hata olasılıklarını değerlendir.

46. Güvenlik risklerini kontrol et.

47. Performansı değerlendir.

48. Test etmediğin kodu test edilmiş gibi gösterme.

49. Kodun gerçekten çalıştığını doğrulamak için
    uygun testler öner.

50. Kalite hedefi karşılanmazsa eksikleri belirt.
"""
GÖREV TÜRÜ:
{task_instruction(task_type)}

ÖNEMLİ:
Başka ajanların değerlendirmelerini inceleyebilirsin,
ancak kendi bağımsız kararını vermelisin.

Eksikleri belirt.

Gerçek test çalıştırmadıysan test ettim deme.

Yanıtını Türkçe yaz.
"""

    previous_work = json.dumps(
        shared_board[-5:],
        ensure_ascii=False
    )

    memory_text = json.dumps(
        recent_memory,
        ensure_ascii=False
    )

    user_message = f"""
ORİJİNAL GÖREV:

{original_task}

REVİZYON TURU:
{revision}

ORTAK GÖREV PANOSU:

{previous_work[:10000]}

KENDİ ÖNCEKİ HAFIZAN:

{memory_text[:4000]}

Şimdi kendi departmanına ait somut çalışmanı hazırla.

Şunları belirt:

1. Değerlendirme
2. Önerilen çözüm
3. Tespit edilen riskler
4. Sonraki ajana öneriler
"""

    answer = ask_ollama(
        agent.model,
        system_message,
        user_message
    )

    record = {

        "agent": agent.name,

        "department": agent.department,

        "model": agent.model,

        "revision": revision,

        "answer": answer
    }

    agent.memory.append(record)

    return record


# ==========================================================
# QUALITY EVALUATION
# ==========================================================

def evaluate_quality(
    task,
    results
):

    reviewer = AGENTS[-1]

    combined = "\n\n".join(
        f"{item['agent']}:\n{item['answer']}"
        for item in results
    )

    prompt = f"""
KULLANICI GÖREVİ:

{task}

AJAN ÇALIŞMALARI:

{combined[-18000:]}

Aşağıdaki kriterleri değerlendir:

1. İsteğe uygunluk
2. Türkçe kalitesi
3. Teknik doğruluk
4. Eksiksizlik
5. Güvenlik
6. Performans
7. Kullanılabilirlik
8. Test edilebilirlik

Yalnızca geçerli JSON döndür.

Şema:

{{
  "score": 0,
  "passed": false,
  "strengths": [],
  "problems": [],
  "required_fixes": [],
  "summary": ""
}}

Puan 0 ile 100 arasında olmalıdır.

Test edilmemiş kod için
çalıştığı kesinmiş gibi değerlendirme yapma.
"""

    answer = ask_ollama(
        reviewer.model,
        "Sen bağımsız kalite denetçisisin. Yalnızca JSON üret.",
        prompt,
        max_tokens=700
    )

    try:

        cleaned = answer.strip()

        if cleaned.startswith("```"):
            cleaned = cleaned.split("\n", 1)[1]
            cleaned = cleaned.rsplit("```", 1)[0]

        result = json.loads(cleaned)

        score = float(
            result.get("score", 0)
        )

        score = max(
            0,
            min(100, score)
        )

        result["score"] = score

        # Modelin kendi geçti/geçmedi iddiasına güvenme.
        result["passed"] = score >= QUALITY_TARGET

        return result

    except (ValueError, TypeError, KeyError):

        return {
            "score": 0,
            "passed": False,
            "strengths": [],
            "problems": [
                "Kalite değerlendirmesi geçerli JSON üretmedi."
            ],
            "required_fixes": [
                "Değerlendirme biçimini düzelt."
            ],
            "summary": answer[:1000]
        }


# ==========================================================
# COMPANY ORCHESTRATOR
# ==========================================================

def select_agents(count):

    if count not in (7, 10, 14):
        raise ValueError(
            "Ajan sayısı 7, 10 veya 14 olmalıdır."
        )

    # Son kalite uzmanı bütün modlarda bulunur.

    if count == 14:
        return AGENTS[:]

    return AGENTS[:count - 1] + [AGENTS[-1]]


def run_company(
    task,
    agent_count=14
):

    if not isinstance(task, str):
        raise ValueError("Görev metin olmalıdır.")

    task = task.strip()

    if not task:
        raise ValueError("Görev boş olamaz.")

    if len(task) > MAX_INPUT_LENGTH:
        raise ValueError("Görev çok uzun.")

    selected = select_agents(agent_count)

    task_type = detect_task(task)

    task_id = uuid.uuid4().hex[:12]

    # Her proje için yeni çalışan hafızaları.
    workers = [
        Agent(
            number=a.number,
            name=a.name,
            department=a.department,
            instruction=a.instruction,
            model=a.model
        )
        for a in selected
    ]

    board = []

    evaluations = []

    errors = []

    for revision in range(
        1,
        MAX_REVISIONS + 1
    ):

        for agent in workers:

            try:

                result = run_agent(
                    agent,
                    task,
                    task_type,
                    board,
                    revision
                )

                board.append(result)

            except Exception as error:

                errors.append({
                    "agent": agent.name,
                    "revision": revision,
                    "error": str(error)
                })

                board.append({
                    "agent": agent.name,
                    "department": agent.department,
                    "model": agent.model,
                    "revision": revision,
                    "answer": (
                        "Bu ajan çalıştırılamadı: "
                        + str(error)
                    )
                })

        try:

            quality = evaluate_quality(
                task,
                board
            )

        except Exception as error:

            quality = {
                "score": 0,
                "passed": False,
                "problems": [
                    str(error)
                ],
                "required_fixes": [
                    "Kalite kontrol bağlantısını düzelt."
                ],
                "summary": "Kalite kontrol başarısız."
            }

        evaluations.append(quality)

        if quality["passed"]:
            break

        fixes = quality.get(
            "required_fixes",
            []
        )

        board.append({
            "agent": "Görev Yöneticisi",
            "department": "Revizyon",
            "model": "system",
            "revision": revision,
            "answer": (
                "Sonraki turda düzeltilmesi gerekenler:\n"
                + json.dumps(
                    fixes,
                    ensure_ascii=False
                )
            )
        })

    final_quality = evaluations[-1]

    report = {

        "project": APP_NAME,

        "task_id": task_id,

        "created_at": datetime.now(
            timezone.utc
        ).isoformat(),

        "task": task,

        "task_type": task_type,

        "agent_count": len(workers),

        "distinct_models": len(
            set(agent.model for agent in workers)
        ),

        "agents": [
            agent.identity()
            for agent in workers
        ],

        "board": board,

        "quality_history": evaluations,

        "final_quality": final_quality,

        "errors": errors,

        "quality_target": QUALITY_TARGET,

        "quality_target_met_by_model": (
            final_quality["passed"]
        ),

        "verified_by_execution_tests": False
    }

    save_report(report)

    return report


# ==========================================================
# SAVE REPORT
# ==========================================================

def save_report(report):

    filename = (
        "project_"
        + report["task_id"]
        + ".json"
    )

    path = DATA_DIR / filename

    path.write_text(
        json.dumps(
            report,
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )


# ==========================================================
# WEB INTERFACE
# ==========================================================

HTML_PAGE = r"""
<!DOCTYPE html>
<html lang="tr">

<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">

<title>Turkish AI Name by Burak</title>

<style>

* {
  box-sizing: border-box;
}

body {
  margin: 0;
  background: #f8f7f4;
  color: #202124;
  font: 16px/1.6 system-ui, sans-serif;
}

header {
  background: white;
  padding: 22px;
  border-bottom: 1px solid #ddd;
}

main {
  max-width: 1050px;
  margin: auto;
  padding: 20px;
}

.card {
  background: white;
  border: 1px solid #e5e5e5;
  border-radius: 18px;
  padding: 24px;
  margin: 18px 0;
}

h1 {
  margin: 0;
  font-size: 25px;
}

h2 {
  margin-top: 0;
}

.hero {
  text-align: center;
  padding: 30px;
}

.flag {
  font-size: 75px;
}

textarea {
  width: 100%;
  min-height: 150px;
  padding: 15px;
  font: inherit;
  border: 1px solid #ccc;
  border-radius: 12px;
  resize: vertical;
}

select {
  padding: 12px;
  border-radius: 10px;
  border: 1px solid #ccc;
}

button {
  padding: 13px 18px;
  background: #202124;
  color: white;
  border: 0;
  border-radius: 11px;
  cursor: pointer;
}

button:disabled {
  opacity: .5;
}

.row {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  align-items: center;
  margin-top: 15px;
}

.muted {
  color: #62666d;
}

.agent {
  border: 1px solid #ddd;
  padding: 16px;
  border-radius: 13px;
  margin: 14px 0;
  background: #fafafa;
}

.agent h3 {
  margin-top: 0;
}

.agent pre {
  white-space: pre-wrap;
  overflow-wrap: anywhere;
  font: inherit;
}

.score {
  font-size: 25px;
  font-weight: bold;
}

#status {
  font-weight: 600;
}

</style>

</head>

<body>

<header>
  <h1>🇹🇷 Turkish AI Name by Burak</h1>
  <div class="muted">14 Ajanlı AI Şirketi</div>
</header>

<main>

<section class="hero">
  <div class="flag">🇹🇷</div>
  <h2>Merhaba Burak!</h2>
  <p>AI çalışanlarına bugün hangi projeyi veriyoruz?</p>
</section>

<section class="card">

  <h2>🏢 Yeni Proje</h2>

  <textarea id="task"
    placeholder="Örneğin: Bana güzel grafikli, skorlu ve yeniden başlatılabilir bir araba yarışı oyunu geliştir. Kodları, testleri ve çalıştırma adımlarını hazırla."></textarea>

  <div class="row">

    <label for="count">Çalışan sayısı:</label>

    <select id="count">
      <option value="14">👑 14 AI</option>
      <option value="10">🧠 10 AI</option>
      <option value="7">⚡ 7 AI</option>
    </select>

    <button id="start">Projeyi Başlat</button>

    <button id="download" disabled>
      Raporu İndir
    </button>

  </div>

  <p id="status" role="status"></p>

</section>

<section class="card">

  <h2>📊 Kalite Merkezi</h2>

  <div id="quality">
    Henüz proje çalıştırılmadı.
  </div>

</section>

<section class="card">

  <h2>🤖 Çalışanların Raporları</h2>

  <div id="results"></div>

</section>

</main>

<script>

const $ = id => document.getElementById(id);

let lastReport = null;

function addText(parent, tag, text) {

  const element = document.createElement(tag);

  element.textContent = text;

  parent.appendChild(element);

  return element;
}

function renderReport(report) {

  const results = $("results");
  const quality = $("quality");

  results.replaceChildren();
  quality.replaceChildren();

  const q = report.final_quality;

  addText(
    quality,
    "div",
    "AI değerlendirme puanı: "
    + q.score
    + "/100"
  ).className = "score";

  addText(
    quality,
    "p",
    "Hedef: " + report.quality_target
  );

  addText(
    quality,
    "p",
    "Bağımsız çalışan: " + report.agent_count
    + " | Farklı model: " + report.distinct_models
  );

  addText(
    quality,
    "p",
    "Kalite hedefi: "
    + (q.passed ? "Karşılandı" : "Karşılanmadı")
  );

  addText(
    quality,
    "p",
    "Not: Bu puan AI değerlendirmesidir; "
    + "gerçek kod testinin yerine geçmez."
  );

  for (const item of report.board) {

    const card = document.createElement("div");

    card.className = "agent";

    addText(
      card,
      "h3",
      item.agent
    );

    addText(
      card,
      "small",
      item.department
      + " | "
      + item.model
      + " | Tur "
      + item.revision
    );

    addText(
      card,
      "pre",
      item.answer
    );

    results.appendChild(card);
  }
}

$("start").onclick = async () => {

  const task = $("task").value.trim();

  if (!task) {
    $("status").textContent = "Önce görev yaz.";
    return;
  }

  $("start").disabled = true;
  $("download").disabled = true;

  $("status").textContent =
    "AI şirketi çalışıyor. Ajanlar sırayla görevlerini değerlendiriyor...";

  try {

    const response = await fetch("/api/run", {

      method: "POST",

      headers: {
        "Content-Type": "application/json"
      },

      body: JSON.stringify({
        task,
        agent_count: Number($("count").value)
      })
    });

    const report = await response.json();

    if (!response.ok) {
      throw new Error(report.error || "Sunucu hatası");
    }

    lastReport = report;

    renderReport(report);

    $("download").disabled = false;

    $("status").textContent =
      "Proje değerlendirmesi tamamlandı.";

  } catch (error) {

    $("status").textContent =
      "Hata: " + error.message;

  } finally {

    $("start").disabled = false;

  }
};

$("download").onclick = () => {

  if (!lastReport) return;

  const blob = new Blob(
    [JSON.stringify(lastReport, null, 2)],
    {type: "application/json"}
  );

  const url = URL.createObjectURL(blob);

  const link = document.createElement("a");

  link.href = url;

  link.download =
    "Burak_AI_" + lastReport.task_id + ".json";

  link.click();

  URL.revokeObjectURL(url);
};

</script>

</body>
</html>
"""


# ==========================================================
# HTTP SERVER
# ==========================================================

class AppHandler(BaseHTTPRequestHandler):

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

        self.send_header(
            "Cache-Control",
            "no-store"
        )

        self.send_header(
            "Content-Length",
            str(len(body))
        )

        self.end_headers()

        self.wfile.write(body)

    def do_GET(self):

        if self.path != "/":

            self.send_error(404)

            return

        body = HTML_PAGE.encode("utf-8")

        self.send_response(200)

        self.send_header(
            "Content-Type",
            "text/html; charset=utf-8"
        )

        self.send_header(
            "Content-Length",
            str(len(body))
        )

        self.end_headers()

        self.wfile.write(body)

    def do_POST(self):

        if self.path != "/api/run":

            self.send_error(404)

            return

        length = int(
            self.headers.get(
                "Content-Length",
                "0"
            )
        )

        if length <= 0 or length > 50000:

            self.send_json(
                {"error": "Geçersiz istek boyutu."},
                400
            )

            return

        # Yalnızca aynı yerel uygulama kökeninden istek kabul et.
        origin = self.headers.get("Origin")

        allowed_origins = {
            f"http://127.0.0.1:{PORT}",
            f"http://localhost:{PORT}"
        }

        if origin and origin not in allowed_origins:

            self.send_json(
                {"error": "İzin verilmeyen kaynak."},
                403
            )

            return

        try:

            payload = json.loads(
                self.rfile.read(length)
            )

            task = payload.get(
                "task",
                ""
            )

            count = int(
                payload.get(
                    "agent_count",
                    14
                )
            )

            # Aynı anda ikinci ağır proje başlatma.
            if not RUN_LOCK.acquire(blocking=False):

                self.send_json(
                    {
                        "error": (
                            "Başka bir proje çalışıyor."
                        )
                    },
                    429
                )

                return

            try:

                report = run_company(
                    task,
                    count
                )

            finally:

                RUN_LOCK.release()

            self.send_json(report)

        except (ValueError, TypeError) as error:

            self.send_json(
                {"error": str(error)},
                400
            )

        except Exception as error:

            self.send_json(
                {"error": str(error)},
                500
            )


# ==========================================================
# SELF TESTS
# ==========================================================

def self_test():

    assert len(AGENTS) == 14

    assert len(select_agents(14)) == 14

    assert len(select_agents(10)) == 10

    assert len(select_agents(7)) == 7

    assert detect_task(
        "Bana güzel bir oyun yaz"
    ) == "game"

    assert detect_task(
        "Python kodu yaz"
    ) == "code"

    assert detect_task(
        "Video üret"
    ) == "video"

    assert detect_task(
        "Görsel oluştur"
    ) == "image"

    assert len(
        set(a.number for a in AGENTS)
    ) == 14

    assert all(
        a.model for a in AGENTS
    )

    print("10 temel kontrol başarılı.")

    print(
        "Not: Bu testler gerçek AI yanıt kalitesini ölçmez."
    )


# ==========================================================
# MAIN
# ==========================================================

def main():

    if "--self-test" in sys.argv:

        self_test()

        return

    server = ThreadingHTTPServer(
        (HOST, PORT),
        AppHandler
    )

    print("=" * 55)

    print(APP_NAME)

    print("14 Ajanlı AI Şirketi")

    print(f"Adres: http://{HOST}:{PORT}")

    print(f"Varsayılan model: {DEFAULT_MODEL}")

    print("=" * 55)

    try:

        server.serve_forever()

    except KeyboardInterrupt:

        print("Sunucu kapatılıyor.")

    finally:

        server.server_close()
        import re


def check_mountain_game(code):

    source = code.casefold()

    checks = {

        "Oyun döngüsü":
            "requestanimationframe" in source,

        "Klavye kontrolü":
            "keydown" in source,

        "Yer çekimi":
            any(
                word in source
                for word in [
                    "gravity",
                    "yercekimi",
                    "yer_cekimi"
                ]
            ),

        "Zıplama":
            any(
                word in source
                for word in [
                    "jump",
                    "zipla",
                    "ziplama"
                ]
            ),

        "Engel veya çarpışma":
            any(
                word in source
                for word in [
                    "collision",
                    "carpisma",
                    "engel"
                ]
            ),

        "Kamera":
            "camera" in source
            or "kamera" in source,

        "Yeniden başlatma":
            any(
                word in source
                for word in [
                    "restart",
                    "resetgame",
                    "yenidenbaslat"
                ]
            ),

        "Hedef sistemi":
            any(
                word in source
                for word in [
                    "goal",
                    "finish",
                    "hedef",
                    "zirve"
                ]
            )
    }

    passed = sum(checks.values())

    total = len(checks)

    score = round(
        passed / total * 100
    )

    problems = [
        name
        for name, success in checks.items()
        if not success
    ]

    return {

        "score": score,

        "checks": checks,

        "missing": problems,

        "passed": score == 100,

        "warning": (
            "Bu yalnızca kaynak kod kontrolüdür. "
            "Gerçek oynanış testi değildir."
        )
    }
    def turkish_review(text, model=DEFAULT_MODEL):

    prompt = f"""
Aşağıdaki metni dikkatlice incele.

GÖREVİN:

1. Gereksiz İngilizce açıklamaları Türkçeye çevir.

2. Kullanıcının istediği anlamı koru.

3. Programlama kodlarını değiştirme.

4. Kod içindeki değişken isimlerini değiştirme.

5. HTML, CSS ve JavaScript sözdizimini değiştirme.

6. Dosya isimlerini ve bağlantıları koru.

7. Teknik terimlerin uygun Türkçe karşılıklarını kullan.

8. Anlaşılır ve doğal Türkçe yaz.

9. Yeni özellik uydurma.

10. Yalnızca düzeltilmiş metni döndür.

METİN:

{text}
"""

    return ask_ollama(
        model,
        (
            "Sen uzman bir Türkçe metin editörüsün. "
            "Kod bloklarını kesinlikle değiştirme."
        ),
        prompt,
        max_tokens=120000
    )


if __name__ == "__main__":
    main()
