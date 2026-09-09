# Telegram Quiz Poll — barcha sozlamalar tushuntirildi

> Bu sozlamalar Telegram klientining native "New poll" UI'sida ko'rinadi (`Savol tuzish` tugmasi bosilganda). Hammasi — Telegram **Bot API**'da hujjatlangan rasmiy parametrlar.

## 📚 Manbalar (Telegram rasmiy hujjatlari)

| Hujjat | URL | Mavzu |
|---|---|---|
| Bot API: `sendPoll` | https://core.telegram.org/bots/api#sendpoll | Bot yoki userbot orqali poll yuborish |
| Bot API: `Poll` ob'ekti | https://core.telegram.org/bots/api#poll | Poll'ning maydonlari |
| Bot API: `PollAnswer` | https://core.telegram.org/bots/api#pollanswer | Foydalanuvchi tomonidan tanlangan javob |
| MTProto TL: `Poll` | https://core.telegram.org/type/Poll | Raw protokol darajasi |
| Pyrogram docs: `send_poll` | https://docs.pyrogram.org/api/methods/send_poll | Pyrogram'da implementatsiya |
| Telethon docs: polls | https://docs.telethon.dev/en/stable/quick-references/objects-reference.html#poll | Telethon muqobil |

---

## 🎯 Quiz vs Regular Poll — asosiy farq

Telegram'da **2 turdagi poll** bor:

| Tur | `type` qiymati | Maqsadi |
|---|---|---|
| Regular poll | `regular` (yoki yo'q) | Oddiy ovoz berish, "to'g'ri javob" yo'q |
| **Quiz poll** | `quiz` | Test savoli, **bitta to'g'ri javob** bor |

@QuizBot **faqat quiz** turini qabul qiladi (`Savol tuzish` tugmasi `request_poll: {quiz: true}` ekan, biz oldingi hisobotda topdik).

Quiz rejimida ba'zi sozlamalar **majburiy** yoki **bloklangan**:
- ✅ `correct_option_id` — **majburiy** (qaysi javob to'g'ri)
- ❌ `allows_multiple_answers` — **bloklangan** (faqat 1 ta to'g'ri javob bo'lishi mumkin)

---

## 🔧 UI sozlamalarining batafsil tushuntirilishi

### Yuqori qismidagi maydonlar

#### 1. **Add Description (optional)** — savol matni
- **API parametr:** `question` (`str`, **majburiy**)
- **Bot API limit:** 1-300 belgi (yangi versiyada 300, eski versiyada 256)
- **Pyrogram:** `send_poll(question="...", ...)`
- ⚠️ UI'da "Description" deyilgan, lekin bu aslida **savolning o'zi**

#### 2. **Poll options** — javob variantlari
- **API parametr:** `options` (`list[str]`, **majburiy**)
- **Limit:** **2-10 ta variant**. UI'da "You can add 12 more options" yozilgan, lekin Telegram chegarasi 10 ta (UI eski limit'ni ko'rsatayotgan bo'lishi mumkin).
- **Har bir variant:** 1-100 belgi
- **Pyrogram:** `send_poll(options=["A", "B", "C", "D"], ...)`

---

### Settings (sozlamalar)

#### 3. **Show Who Voted** — kim ovoz berganini ko'rsatish
- **API parametr (teskari):** `is_anonymous: bool`
- **Toggle ON** = `is_anonymous=False` (ovozlar **anonim emas**, kim ovoz berganini ko'rinadi)
- **Toggle OFF** = `is_anonymous=True` (anonim)
- **@QuizBot uchun majburiy:** `is_anonymous=False` (bot anonim quiz qabul qilmaydi — avval ko'rsatilgan "Diqqat: bu bot anonim soʻrovnomalarni tuza olmaydi" xabari)
- **Pyrogram:** `send_poll(is_anonymous=False, ...)`

#### 4. **Allow Multiple Answers** — bir nechta variantni tanlashga ruxsat
- **API parametr:** `allows_multiple_answers: bool`
- **Regular poll'da:** ishlatilishi mumkin (foydalanuvchi bir nechta variant tanlay oladi)
- **Quiz poll'da:** **bloklangan** — har doim `False` bo'lishi kerak (faqat 1 javob to'g'ri)
- Screenshot'da bu toggle ON ko'rinmoqda, lekin Telegram klienti `Set Correct Answer` (quiz) bilan birga **avtomat OFF qiladi** submit paytida
- **Pyrogram:** `send_poll(allows_multiple_answers=False, ...)` (quiz'da default)

#### 5. **Allow Adding Options** — foydalanuvchilar yangi variant qo'shishi mumkin
- **API parametr:** Telegram **Bot API'da YO'Q** (faqat user-to-user UI funksiyasi)
- Bot tomonidan yuborilgan poll'da bu opsiya **ishlamaydi**
- Screenshot'da bu toggle OFF — bu to'g'ri, bot quiz'da bu opsiyani qabul qilmaydi

#### 6. **Allow Revoting** — ovozni o'zgartirishga ruxsat
- **API parametr:** Telegram **Bot API'da yo'q** (UI funksiyasi)
- Lekin amaliyatda: **quiz** poll'da ovoz bir marta beriladi va o'zgartirib bo'lmaydi (chunki bu test — javob qaytarib olinmaydi)
- **Regular poll**'da foydalanuvchi ovozini olib tashlay oladi (Telegram default)

#### 7. **Shuffle Options** — variantlarni aralashtirish
- **API parametr:** Telegram **Bot API'da yo'q** (UI funksiyasi)
- Lekin har bir foydalanuvchi uchun variantlar **tasodifiy tartibda** ko'rsatiladi (Telegram klienti shu opsiya ON bo'lsa)
- **Diqqat:** bu poll'ning o'zida saqlanadi yoki yo'qmi — aniq emas. Lekin @QuizBot'ning yakuniy quiz nashr qilinish bosqichida **"Shuffle: 🔀 barchasi"** xususiyati ko'rilgan (eski `result.json`'da)

#### 8. **Set Correct Answer** — to'g'ri javobni belgilash 🔒 **bloklangan (quiz uchun)**
- **API parametr:** `correct_option_id: int` (0-indexed)
- **Quiz uchun MAJBURIY** — bu maydon screenshot'da **lock icon** bilan ko'rsatilgan (o'chirib bo'lmaydi)
- Foydalanuvchi UI'da qaysi variantni **"green tick"** bilan belgilasa, shu `correct_option_id`
- **Pyrogram:** `send_poll(correct_option_id=2, type='quiz', ...)`

#### 9. **Limit Duration** — vaqt chegarasi
- **API parametr:** `open_period: int` (sekundlar) — `5-600` oralig'ida
- Yoki: `close_date: int` (Unix timestamp) — kelajakdagi vaqt
- **Tavsiya:** quiz'lar uchun har savol uchun vaqt chegarasi (10/30/60 soniya)
- Screenshot'da bu toggle OFF
- **Pyrogram:** `send_poll(open_period=30, ...)`
- ⚠️ **Diqqat:** @QuizBot oqimida vaqt chegarasi **alohida bosqichda** (poll yuborilgandan keyin, /done bosqichida) so'raladi — har poll uchun emas, **butun quiz uchun bitta vaqt**

---

### Pastdagi qism

#### 10. **Explanation** — to'g'ri javob tushuntirishi (ixtiyoriy)
- **API parametr:** `explanation: str` (max 200 belgi)
- **Quiz uchun:** foydalanuvchi noto'g'ri javob bersa, bu matn pop-up'da ko'rsatiladi
- **Faqat quiz**'da ishlaydi (regular poll'da yo'q)
- **Bot API qo'shimchasi:** `explanation_parse_mode` (HTML/Markdown), `explanation_entities`
- **Pyrogram:** `send_poll(explanation="HTTP = HyperText Transfer Protocol", ...)`

---

## 📝 To'liq `send_poll` chaqiruvi (production misol)

```python
from pyrogram import Client

await client.send_poll(
    chat_id=983000232,           # @QuizBot ID
    
    # Asosiy maydonlar (MAJBURIY)
    question="What does HTTP stand for?",
    options=[
        "Hyper Text Transfer Protocol",     # index 0 (to'g'ri)
        "High Transfer Type Protocol",      # index 1
        "Hyperlink Text Transit Process",   # index 2
        "Home Transfer Tunnel Protocol",    # index 3
    ],
    
    # Quiz-specific (MAJBURIY)
    type="quiz",
    correct_option_id=0,         # birinchi variant to'g'ri
    
    # @QuizBot uchun majburiy
    is_anonymous=False,
    
    # Ixtiyoriy
    explanation="HTTP = HyperText Transfer Protocol — web brauzerlar uchun protokol.",
    explanation_parse_mode="markdown",  # yoki "html"
    
    # Bu yerda emas — keyingi bosqichda so'raladi:
    # open_period=30,              # @QuizBot bunday qabul qilmaydi
)
```

---

## ⚠️ Telegram Poll'ning umumiy chegaralari

| Parametr | Min | Max |
|---|---|---|
| `question` (savol matni) | 1 belgi | 300 belgi |
| `options` (variantlar soni) | 2 | 10 |
| Har bir option matni | 1 belgi | 100 belgi |
| `explanation` | 0 | 200 belgi |
| `open_period` (vaqt) | 5 sek | 600 sek (10 daqiqa) |
| `correct_option_id` | 0 | options.length - 1 |

**Bizning farmi2026.docx loyihasi uchun ahamiyatli:**
- ✅ 705 savolning ko'pchiligi standart 4 variantli → muammo yo'q
- ⚠️ Ba'zi savollarda matn 300 belgidan oshishi mumkin → kesib qisqartirish kerak
- ⚠️ Ba'zi variantlar 100 belgidan oshsa → kesish kerak
- ⚠️ Tushuntirish kiritmoqchi bo'lsak — 200 belgiga sig'ishi kerak

---

## 🔍 @QuizBot'ning ushbu sozlamalarga munosabati

@QuizBot **ko'p sozlamalarni o'zi boshqaradi** — foydalanuvchidan har bir poll'ga sozlama so'rab o'tirmaydi:

| Sozlama | @QuizBot xulq-atvori |
|---|---|
| `is_anonymous` | **Majburiy False** (bot tomonidan o'rnatiladi) |
| `allows_multiple_answers` | **Majburiy False** (quiz tabiati) |
| `correct_option_id` | **Majburiy** (har savol uchun) |
| `explanation` | Ixtiyoriy, har poll'ga foydalanuvchi qo'shadi |
| `open_period` | Bot **butun quiz uchun bitta vaqtni** alohida bosqichda so'raydi (10s/30s/60s va h.k.) |
| Shuffle | Bot **butun quiz darajasida** belgilaydi (publish bosqichida) |

**Demak:** har bir savolda Telegram native UI'ning ko'p toggle'lari (Allow Adding Options, Shuffle, etc.) **aslida hech qanday ta'sir qilmaydi** — bot quiz'ni qabul qilgandan keyin keyingi bosqichlarda butun quiz uchun parametrlarni qaytadan so'raydi.

---

## 🎯 Production'da bizga kerak bo'lgan minimal poll

farmi2026 testlari uchun **eng sodda variant**:

```python
await client.send_poll(
    chat_id=QUIZBOT_ID,
    question=question_text[:300],
    options=[opt[:100] for opt in options],
    type="quiz",
    correct_option_id=correct_index,
    is_anonymous=False,
)
```

Tushuntirish (`explanation`) qo'shsak — quiz sifati yaxshiroq bo'ladi, lekin farmi2026.docx'da yo'q. Tashlab ketishimiz mumkin.

---

## 📖 Qo'shimcha o'qish

- **Telegram Bot API rasmiy hujjati:** https://core.telegram.org/bots/api#sendpoll — eng to'liq manba
- **Bot API'dagi Poll TL types:** https://core.telegram.org/type/messages.UpdatePoll
- **Stack Overflow tag:** `telegram-bot` + `poll`
- **GitHub: Pyrogram source:** https://github.com/pyrogram/pyrogram/blob/master/pyrogram/methods/messages/send_poll.py

Telegram bu poll API'ni 2018-yilda joriy etgan, quiz turini esa 2019-yilda qo'shgan. Asosiy parametrlar barqaror, lekin yangilanishlar ham bo'lib turadi (masalan, `question_parse_mode` 2024-da qo'shilgan).
