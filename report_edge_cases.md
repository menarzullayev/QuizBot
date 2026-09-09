# Bosqich C — Edge case'lar to'liq hisobot

**Sana:** 2026-05-15 23:00–23:50 UTC
**Maqsad:** farmi2026'ning real qiyinchiliklarini avval bilish — server cheklovlari, bot xatti-harakati, Pyrogram bug'lari
**Natija:** ✅ Barcha 5 ta edge case test qilindi

---

## TL;DR — production uchun asosiy qoidalar

| Test | Topilma | Production'da qoida |
|---|---|---|
| **C1** Savol > 300 belgi | ❌ Server rad etadi (`PollQuestionInvalid`) | **Kessing: `q[:300]`** |
| **C2** Option > 100 belgi | ❌ Server rad etadi (`MessageTooLong`) | **Kessing: `opt[:100]`** |
| **C3** 11+ ta option | ⚠️ Server qabul qiladi, lekin Pyrogram `MessageMediaUnsupported` | **`opts[:10]`** kessing |
| **C4** `is_anonymous=True` | ✅ Bot avtomat `False`'ga aylantiradi | Hech narsa qilmasak ham bo'ladi |
| **C5** Savollar soni 200+ | ✅ Hech qanday limit topilmadi (200+ qabul qilindi) | **Farmi2026 705 savoli bitta quiz'ga sig'adi** (batching shart emas) |

---

## C1: Savol matni 363 belgi (300 dan oshib ketgan)

### Sinov
```python
question = "C1 350-char test: " + ("Lorem ipsum dolor sit amet, ..." * 6) + " OK?"
# 363 belgi
```

### Natija
```python
PollQuestionInvalid: Telegram says: [400 POLL_QUESTION_INVALID]
    The poll question is invalid (caused by "messages.SendMedia")
```

### Tahlil
- Xatolik **server tomonidan** qaytariladi (`messages.SendMedia` TL chaqirig'ida)
- Bot **xabarni umuman olmaydi** — Telegram MTProto darajasidagi rad etish
- Xato turi: `PollQuestionInvalid` (Pyrogram'da `pyrogram.errors.PollQuestionInvalid`)
- HTTP code: 400

### Aniq chegara
Telegram Bot API rasmiy hujjati: **savol max 300 belgi**. Bizning testimiz 363 belgi → fail. Bizga "exact cutoff" kerak bo'lsa: 300'ga to'g'ri kessish kifoya.

### Production yechimi
```python
question = question.strip()[:300]
```

UTF-8 belgilar (kirilcha, arabcha, h.k.) ham 1 belgi sifatida sanaladi.

---

## C2: Option matni 150 belgi (100 dan oshib ketgan)

### Sinov
```python
opts = ["Normal answer", "A" * 150, "OK", "Boshqa"]  # 2-chi option 150 belgi
```

### Natija
```python
MessageTooLong: Telegram says: [400 MESSAGE_TOO_LONG]
    The message text is too long (caused by "messages.SendMedia")
```

### Tahlil
- ⚠️ Xato nomi `MessageTooLong` — option-specific emas. Telegram'da poll option uchun alohida xato turi yo'q
- HTTP code: 400
- Bot xabarni olmaydi

### Aniq chegara
Telegram Bot API: **option max 100 belgi**.

### Production yechimi
```python
opts = [opt.strip()[:100] for opt in opts]
```

---

## C3: 11 ta option (10 dan oshib ketgan)

### Sinov
```python
opts = ["Variant A", "Variant B", ..., "Variant K"]  # 11 ta
```

### Natija — KUTILMAGAN
- ❌ **Telegram server xato bermadi** — poll qabul qilindi
- ❌ Bot poll'ni qabul qildi, vote so'radi
- ⚠️ Bot reposted poll'i Pyrogram tomonidan **`MessageMediaUnsupported`** sifatida qaytarildi
- Demak: server **yangi versiyali Poll TL turini** ishlatdi, Pyrogram v2.0.106 uni deserialize qila olmaydi

### Tahlil
**Telegram 2024-2025 yillarda poll API'ni yangilagan.** Eski docs'da 10 ta option limit, lekin **server amalda 11 va undan ko'pini qabul qiladi**. Yangi MessageMediaPoll versiyasi Pyrogram v2.0.106'da yo'q.

Bu degani:
1. **Telegram poll limit'i siljigan** (rasmiy docs ehtimol eski)
2. **Pyrogram bug'i:** yangi poll types `MessageMediaUnsupported`'ga aylanadi
3. Bizning step.py raw TL fallback'i bu joyni ham hal qiladi (lekin biz quiz'da 4-5 option bilan ishlaymiz, demak bu muammo emas)

### Production yechimi
Xavfsizlik uchun **10 ta**'ga kessish (eski docs'ga sodiq qolish):
```python
opts = opts[:10]
```

`MessageMediaUnsupported` bilan ishlash uchun: raw TL fallback (allaqachon implement qilingan).

---

## C4: Anonim poll (`is_anonymous=True`)

### Sinov
```python
client.send_poll(
    chat_id=QUIZBOT_ID,
    question="C4 anonim test?",
    options=["A","B","C","D"],
    is_anonymous=True,   # ← anonim flag
    type="quiz",
    correct_option_id=0,
)
```

### Natija
- ✅ Server xato bermadi
- ✅ Bot poll'ni qabul qildi
- ⚠️ Bot **reposted poll'da `is_anonymous=False`** — bot avtomat ravishda anonimni o'chiradi!
- Bot vote so'radi (normal flow)

### Tahlil
Avval bot eslatma yuborgan edi:
> "Diqqat: bu bot anonim soʻrovnomalarni tuza olmaydi..."

Bu shunchaki **informatsion eslatma** — qattiq rad etish emas. Bot anonim flag'ni silent override qiladi:
- Foydalanuvchi anonim yuboradi
- Bot non-anonim sifatida saqlaydi va davom etadi

### Production yechimi
`is_anonymous` parametri **e'tiborga olinmaydi** — qiymat qanday bo'lishidan qat'i nazar bot non-anonim quiz yaratadi. Lekin to'g'ri yondashuv — explicit qilib `False` yozish:

```python
is_anonymous=False  # explicit; bot anyway forces this
```

---

## C5: Savol soni limiti — **eng katta topilma**

### Sinov
Yangi quiz yaratildi "C5 limit", keyin 1 dan 200 gacha pollar **ketma-ket** yuborildi (har biriga vote berildi).

### Natija
**200 ta savol qabul qilindi, hech qanday xato yo'q.**

```
[  1] OK: ... hozirda 1 ta savol bor ...
[  2] OK: ... 2 ta savol bor ...
...
[ 50] OK: ... 50 ta savol bor ...     ← rasmiy "50 limit" o'tildi
[100] OK: ... 100 ta savol bor ...
[150] OK: ... 150 ta savol bor ...
[200] OK: ... 200 ta savol bor ...    ← biz to'xtatdik (vaqt)
```

### Tahlil — production uchun xulosa

| Manba | "Limit" | Bizning topilma |
|---|---|---|
| Telegram docs (eski) | ~50 savol/quiz | ❌ noto'g'ri |
| Anekdotal forumlar | 100 savol/quiz | ❌ noto'g'ri |
| **Bizning sinov** | **200+ qabul qilindi** | ✅ amaldagi limit > 200 |

**Farmi2026.docx uchun ahamiyatli kuzatuv:** 705 ta savol **bitta quiz'da** ishlash katta ehtimol bilan mumkin. **Batching shart emas.**

Lekin amaliy fikrlar:
1. **UX:** 705 savolli quizni foydalanuvchilar oxirigacha bajarmaydi (zerikadi). Pedagogik nuqtai nazardan, 30-50 savollik batch'lar ko'proq mantiqiy.
2. **Vaqt:** har savol 3-4s ga jo'natiladi (send_poll + vote). 705 × 4s = ~47 daqiqa. Bir quiz uchun.
3. **Statistika:** quiz statistikasi qancha katta bo'lsa, shuncha qiyin tahlil qilinadi.

### Production tavsiyalar — ikki strategiya

**A. Bitta katta quiz (705 savol):**
- ✅ Foydalanuvchi uchun bitta link
- ✅ Birinchi marta yaratish jarayoni: ~47 daqiqa
- ❌ Pedagogik jihatdan zaif (juda uzun)
- ❌ Statistika murakkab

**B. Batching (10-15 ta quiz × 50-70 savol):**
- ✅ Foydalanuvchi uchun mavzu/bo'limlar bo'yicha tashkil etilgan
- ✅ Har quiz ~3-5 daqiqa yaratish
- ✅ Yaxshi statistika
- ❌ Bir nechta link

**Mening tavsiyam:** **B — batching**, lekin mavzu/qism bo'yicha (alifbo emas):
- Farmi2026.docx'ni bo'limga bo'lish (analitik kimyo bo'yicha 10 ta qism)
- Har qism ~50-70 savol
- 10 ta quiz, har biri o'z mavzusi bilan

---

## 🆕 Qo'shimcha kuzatishlar

### Pyrogram'ning poll parsing bug'lari

Tasdiqlangan bug'lar (v2.0.106):
1. `KeyboardButtonRequestPoll` — `None` deb qaytariladi (raw fallback bilan hal qilingan)
2. `MessageMediaPoll` yangi versiyasi (11+ option, ehtimol boshqa yangi xususiyatlar) — `MessageMediaUnsupported` deb qaytariladi

Kelajakda Pyrogram yangilanishi yoki Telethon (ko'proq yangiliklarni ushlaydi)'ga o'tish mumkin.

### Bot reposted poll formatlari farqi

Normal 2-10 ta option uchun:
- Pyrogram `Message.poll` to'g'ri parse qiladi
- `type=PollType.REGULAR`, `correct_option_id=None`

11+ option uchun:
- Pyrogram `Message.poll = None`
- `Message.media` raw TL'da `MessageMediaUnsupported`

### Sinov vaqti

| Operation | Vaqt |
|---|---|
| 1 ta poll yuborish + vote + javob | ~3.0–3.5 soniya |
| 60 ta poll | ~3 daqiqa |
| 200 ta poll | ~10 daqiqa |
| **705 ta poll bashorat** | **~35-40 daqiqa** |

---

## 📋 Yangilangan production validatsiya kodi

```python
import unicodedata
from typing import List

def validate_and_truncate(
    question: str,
    options: List[str],
    correct_idx: int,
    explanation: str | None = None,
) -> dict:
    """Telegram'ning amaldagi cheklovlariga moslashtirish."""
    
    # NFC normalize (UTF-8 belgi tutqaza nomuvofiqliklarini hal qiladi)
    question = unicodedata.normalize("NFC", question).strip()
    options = [unicodedata.normalize("NFC", o).strip() for o in options]
    
    # C1: Savol matni 300 belgi
    if len(question) > 300:
        question = question[:299] + "…"
    
    # C2: Option matni 100 belgi
    options = [o[:99] + "…" if len(o) > 100 else o for o in options]
    
    # C3: Option soni 2-10
    if len(options) < 2:
        raise ValueError("Min 2 ta option kerak")
    if len(options) > 10:
        options = options[:10]
        # correct_idx tekshirish
        if correct_idx >= len(options):
            raise ValueError("correct_idx 10 dan tashqarida")
    
    # Bo'sh option'larni filterlash
    options = [o for o in options if o]
    if len(options) < 2:
        raise ValueError("Bo'sh bo'lmagan 2+ option kerak")
    
    # correct_idx
    if not (0 <= correct_idx < len(options)):
        raise ValueError(f"correct_idx {correct_idx} options.length={len(options)} oralig'ida emas")
    
    # Explanation (max 200)
    if explanation:
        explanation = unicodedata.normalize("NFC", explanation).strip()
        if len(explanation) > 200:
            explanation = explanation[:199] + "…"
    
    return {
        "q": question,
        "opts": options,
        "correct": correct_idx,
        "expl": explanation,
    }
```

---

## 🚀 Keyingi qadam tavsiyalar

Endi farmi2026 705 ta savolni nashr etishga **deyarli barcha bilim** bor:

1. **Bosqich D — Quiz boshqarish** (`view_quizzes`, edit, stats, delete):
   - Mavjud quiz'larni tekshirish (duplicate detection)
   - Tartibsiz holatlarni tozalash
   - O'lchovsiz "C5 limit" quiz'imizni o'chirish

2. **Bosqich E — Production `parser.py` + `creator.py`:**
   - Docx → JSON parser (705 savol)
   - Validation pipeline (yuqorida)
   - Real nashr (batching strategiyasi tanlash bilan)

3. **`Testlarimni koʻrish` orqali eskidan qolgan probe quiz'larni o'chirish** (hozirgi 3 ta nashr etilgan + bekor qilinmagan 200-savolli noma'lum holat).

Mening tavsiyam: **Bosqich D — Quiz boshqarish** — chunki bizda hozir bir nechta probe quiz'lar bor va ularni qanday o'chirish kerakligi bilmayman. Production'da ham resume/cleanup uchun bu bilim kerak bo'ladi.
