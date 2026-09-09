# Happy Path — 1 ta savolli quiz to'liq nashr etish

**Sana:** 2026-05-15 22:04–22:08 UTC
**Maqsad:** Boshidan oxirigacha 1 ta savolli quiz yaratish va nashr etish
**Natija:** ✅ **MUVAFFAQIYAT — quiz nashr etildi**

🔗 **Yakuniy link:** [`t.me/QuizBot?start=99Bof0EQ`](https://t.me/QuizBot?start=99Bof0EQ)

---

## 🎯 Eng katta topilma

**Userbot Telegram'da quiz turidagi poll yarata olmaydi.** Pyrogram `send_poll(type='quiz', correct_option_id=N)` chaqirsak ham — server `correct_option_id`'ni **stripping qiladi**. Faqat **bot account'lar** quiz poll yarata oladi.

@QuizBot bu cheklovni quyidagicha **chetlab o'tadi**:
1. Userbot oddiy poll (multi-option) yuboradi
2. Bot bu poll'ga "to'g'ri variantga ovoz bering" deb javob beradi
3. Userbot o'z poll'iga ovoz beradi (`client.vote_poll(...)`)
4. Bot bu ovozni **to'g'ri javob** sifatida saqlaydi

Demak quiz yaratish jarayonida har savol uchun **2 ta tarmoq operatsiyasi** kerak:
- `send_poll(...)` — savolni yuborish
- `vote_poll(chat, msg_id, correct_option_id)` — to'g'ri javobni belgilash

---

## 📋 To'liq oqim (8 qadam)

```
1. /cancel               → "Bekor qilish uchun hech narsa yo'q.."  [IDLE]
2. /start                → Main menu [3 inline tugma]
3. click create_quiz     → "sarlavha kuting" [ReplyKeyboardRemove]
4. "HappyPath probe..."  → "tavsif kuting" [ReplyKeyboardRemove]
5. /skip                 → "soʻrovnoma kuting" [ReplyKeyboardMarkup{Savol tuzish}]
6. send_poll(...)        → bot poll'ni qayta yuboradi + "to'g'ri variantga ovoz bering"
7. vote_poll(msg, 0)     → "1 ta savol bor. Endi keyingisini yoki /done" [Savol tuzish]
8. /done                 → "Vaqt belgilang" [ReplyKeyboardMarkup{10s,15s,30s,45s,1m,2m,3m,4m,5m}]
9. "30 soniya"           → "Aralashtirish?" [ReplyKeyboardMarkup{4 ta variant}]
10. "Barchasini..."      → "👍 Test tuzildi" + Quiz info card [InlineKeyboardMarkup{5 tugma}]
```

---

## 🔍 Har bir qadamning xom javobi

### Qadam 6: `send_poll` natijasi (eng muhim)

Userbot tomondan jo'natilgan:
```python
client.send_poll(
    chat_id=983000232,
    question="1 + 1 = ?",
    options=["2", "3", "4", "5"],
    is_anonymous=False,
    type="quiz",                     # ❌ server ignore qiladi (userbot uchun)
    correct_option_id=0,             # ❌ server ignore qiladi (userbot uchun)
    explanation="One plus one..."    # ❓ server ignore qiladimi yoki yo'qmi — aniq emas
)
```

Bot 2 ta xabar bilan javob berdi:
1. **msg 577553** — bot poll'ni **qayta yubordi** (regular poll sifatida, quiz emas)
2. **msg 577554** — `"Endi toʻgʻri variantga ovoz bering."` + ReplyKeyboardRemove

### Qadam 7: `vote_poll(577553, 0)` natijasi

Pyrogram API: `client.vote_poll(chat_id, msg_id, options)` → `Poll` ob'ekti qaytaradi (option index list bilan).

Bot tasdig'i:
> "Yaxshi. 'HappyPath probe — 1 question' testingizda hozirda **1 ta savol bor**. Agar savolda xatoga yoʻl qoʻygan boʻlsangiz, `/undo` buyrugʻini yuborish orqali orqaga qaytarishingiz mumkin.
>
> Endi keyingi savolni yoki undan oldin koʻrsatiladigan matn yoki mediafaylni yuboring.
>
> Bajarganingizdan keyin, test tuzishni yakunlash uchun shunchaki `/done` buyrugʻini yuboring."

Reply keyboard yana `Savol tuzish` bilan — endi yana savol qo'shish yoki `/done` bilan yakunlash mumkin.

### Qadam 8: `/done` — vaqt menyusi

```
"Savollar uchun vaqt belgilang. Guruhlarda bot vaqt tugashi bilanoq keyingi savolni yuboradi.

Agar savolingiz murakkab masalalarni oʻz ichiga olsa (masalan, matematika va boshqalar), uzoqroq vaqt ajratishingizni maslahat beramiz. Koʻplab oddiy testlar uchun 10-30 soniya kifoya qiladi."
```

ReplyKeyboardMarkup, **3 qator × 3 ustun = 9 ta tugma**:

| qator | tugma 1 | tugma 2 | tugma 3 |
|---|---|---|---|
| 0 | `10 soniya` | `15 soniya` | `30 soniya` |
| 1 | `45 soniya` | `1 daqiqa` | `2 daqiqa` |
| 2 | `3 daqiqa` | `4 daqiqa` | `5 daqiqa` |

📌 **Diqqat:** "Vaqt yo'q" tugmasi **yo'q** ekan — vaqt chegarasi **majburiy**.

📌 Bu oddiy `KeyboardButton`'lar (`request_poll: null`) — text matnini yuborish kifoya. Pyrogram bu turni **to'g'ri parse qiladi** (faqat `KeyboardButtonRequestPoll` buggy).

### Qadam 9: `30 soniya` → shuffle menyusi

```
"Savollar va javob variantlari aralashtirilsinmi?"
```

ReplyKeyboardMarkup, **2 qator × 2 ustun = 4 ta tugma**:

| qator | tugma 1 | tugma 2 |
|---|---|---|
| 0 | `Barchasini aralashtirish` | `Aralashtirilmasin` |
| 1 | `Faqat savollar` | `Faqat javoblar` |

### Qadam 10: `Barchasini aralashtirish` → 🏆 quiz nashr etildi

Bot 2 ta yakuniy xabar yubordi:

**msg 577561:**
```
👍 Test tuzildi.
```
+ `ReplyKeyboardRemove` (klaviatura tozalandi)

**msg 577562 — Quiz info kartochkasi:**
```
HappyPath probe — 1 question   Hech kim javob bermadi
🖊 1 ta savol  ·  ⏱ 30 soniya  ·  🔀 barchasi

External sharing link:
t.me/QuizBot?start=99Bof0EQ
```

InlineKeyboardMarkup, **5 ta tugma**:

| # | Tugma matni | callback / url / switch_inline |
|---|---|---|
| 1 | `Bu testni boshlash` | callback `{"a":"start","p":17537050}` |
| 2 | `Guruhda testni boshlash` | url `https://t.me/QuizBot?startgroup=99Bof0EQ` |
| 3 | `Testni ulashish` | switch_inline_query `quiz:99Bof0EQ` |
| 4 | `Testni tahrirlash` | callback `{"a":"edit","p":17537050}` |
| 5 | `Test statistikasi` | callback `{"a":"stats","q":17537050}` |

---

## 🔑 Identifikatorlar va formatlar

### Quiz uchun 2 ta ID

| Tur | Misol qiymat | Qaerda ishlatiladi |
|---|---|---|
| **Internal quiz ID** | `17537050` | Callback data'lar: `"p":17537050` yoki `"q":17537050` |
| **Public share token** | `99Bof0EQ` | URL: `t.me/QuizBot?start=99Bof0EQ` |

`p` = "poll/quiz ID" (start/edit callback'larida)
`q` = "quiz ID" (stats callback'da — nima uchun farq qilish kerakligi noma'lum)

### Ulashish URL'lari

| Maqsad | URL formati |
|---|---|
| Quiz'ni yakka boshlash | `t.me/QuizBot?start=<token>` |
| Guruhga qo'shish | `t.me/QuizBot?startgroup=<token>` |
| Inline ulashish | `quiz:<token>` (Telegram'ning inline query mexanizmi) |

---

## ⚠ Texnik kuzatishlar

### 1. `send_poll` parametrlari userbot uchun

| Parametr | Server'da hurmat qilinadimi? | Izoh |
|---|---|---|
| `question` | ✅ | matn saqlanadi |
| `options` | ✅ | variantlar saqlanadi |
| `is_anonymous` | ⚠️ | Server haqiqatan ham qabul qiladimi tekshirilmadi |
| `type='quiz'` | ❌ | Server uni oddiy poll'ga aylantiradi |
| `correct_option_id` | ❌ | Server stripping qiladi |
| `explanation` | ❓ | Aniq emas — keyingi sinovda tekshirish kerak |

**Yechim:** to'g'ri javobni alohida `vote_poll(...)` orqali belgilash. Bot avtomatik ravishda buni quiz savoliga aylantiradi.

### 2. ReplyKeyboard text bo'yicha yuborish

Vaqt va shuffle bosqichlarida tugma matnlari to'g'ridan-to'g'ri `send_message` orqali yuborildi. Bu ishladi — chunki Telegram reply keyboard tugmalari bosilganda **bot oddiy text xabar oladi** (button text bilan). Demak production'da text matn bilan yuborish kifoya.

**Lokalizatsiya muammosi:** "30 soniya", "Barchasini aralashtirish" — O'zbekcha. Boshqa tilda bot quyidagi matnlarni boshqacha jo'natadi. Production avtomatlashtirish uchun:
- **Variant A:** har doim O'zbekcha til o'rnatib turish (avval `select_lang,l:uz` orqali)
- **Variant B:** matn matchini fuzzy qilish ("30 soniya" yoki "30 sec" yoki "30s" — qisqartirish bilan)
- **Variant C:** har xil tillar uchun lookup table

Bizning farmi2026 loyihasi uchun **A varianti** eng oddiy — O'zbekcha tilda qolish.

### 3. Vote API

```python
poll_msg_id = 577553   # bot tomonidan qayta yuborilgan poll
correct_idx = 0        # to'g'ri javob indeksi (0..N-1)
result = await client.vote_poll(QUIZBOT_ID, poll_msg_id, correct_idx)
# result: Poll ob'ekti (yangilangan vote counts bilan)
```

Tasdiqlovchi mexanizm — server `Poll` ob'ektini qaytaradi. Agar xato bo'lsa `RPCError` ko'tariladi.

### 4. Quiz info card xabari — UPSERT pattern

Final card xabar **yangi xabar** sifatida yuborildi (`is_edit: false`). Demak bot har quiz uchun yangi card jo'natadi. Bu yaxshi — chat tarixida har quiz alohida ko'rinadi.

---

## 📐 Production state machine (yangilangan)

```
                ┌──────────────┐
                │  IDLE        │
                └──────┬───────┘
                       │ /start, /help
                       ▼
                ┌──────────────┐
                │  MAIN_MENU   │
                └──────┬───────┘
                       │ click create_quiz | /newquiz
                       ▼
                ┌──────────────┐
                │ AWAIT_TITLE  │  ← rkbd: REMOVE
                └──────┬───────┘
                       │ <text>
                       ▼
                ┌──────────────┐
                │ AWAIT_DESC   │  ← rkbd: REMOVE
                └──────┬───────┘
                       │ <text> | /skip
                       ▼
                ┌────────────────┐
                │ AWAIT_POLL     │  ← rkbd: {Savol tuzish, quiz=True}
                └──────┬─────────┘
                       │ send_poll(...)
                       ▼
                ┌────────────────┐
                │ AWAIT_VOTE     │  ← rkbd: REMOVE
                │ (bot's poll    │     "to'g'ri variantga ovoz bering"
                │  re-posted)    │
                └──────┬─────────┘
                       │ vote_poll(bot_poll_msg_id, correct_idx)
                       ▼
                ┌────────────────┐
                │ AWAIT_POLL or  │  ← rkbd: {Savol tuzish, quiz=True}
                │ DONE           │
                └──────┬─────────┘
                       │ send_poll(...)  yoki  /done
                       │
                       │ /done branch:
                       ▼
                ┌────────────────┐
                │ AWAIT_TIME     │  ← rkbd: 9 ta vaqt tugmasi
                └──────┬─────────┘
                       │ "30 soniya" (matn)
                       ▼
                ┌────────────────┐
                │ AWAIT_SHUFFLE  │  ← rkbd: 4 ta shuffle tugmasi
                └──────┬─────────┘
                       │ "Barchasini aralashtirish" (matn)
                       ▼
                ┌────────────────┐
                │ PUBLISHED ✅   │  ← 2 ta xabar:
                │                │    "Test tuzildi" + quiz card
                └────────────────┘
                       │ /undo orqali quiz state mid-flow'da bekor qilinishi mumkin
                       │ /cancel ham har joydan IDLE'ga qaytaradi
```

---

## 🧪 Ish davomida noma'lum qolgan savollar

1. **Telegram chegaralari amalda nima qiladi?** Savol 300+ belgi yuborilsa bot xato beradimi, kesib jo'natadimi?
2. **`explanation` saqlanganmi?** `send_poll(explanation="...")` userbot uchun ishlaydimi? Vote qilingandan keyin bot uni saqlab qoldimi?
3. **50+ savolli quiz** — Telegram poll limiti qaerda? Bot avtomat ravishda batch ajratib beradimi?
4. **Tahrirlash oqimi** — `{"a":"edit","p":...}` callback qanday menyu ochadi?
5. **Statistika** — `{"a":"stats","q":...}` callback qaytaradimi?
6. **`Testlarimni koʻrish`** orqali quiz'lar ro'yxati qanday ko'rinadi?

---

## ✅ Production uchun mukammal `creator.py` minimal pseudokod

```python
async def create_quiz_via_bot(client, title: str, questions: list[QuizQ], 
                              time_label: str = "30 soniya",
                              shuffle_label: str = "Barchasini aralashtirish",
                              description: str | None = None) -> str:
    """Returns the share token (e.g. '99Bof0EQ')."""
    await send(QUIZBOT_ID, "/cancel"); await sleep(1)
    await send(QUIZBOT_ID, "/newquiz"); await wait_reply()
    await send(QUIZBOT_ID, title); await wait_reply()
    if description:
        await send(QUIZBOT_ID, description)
    else:
        await send(QUIZBOT_ID, "/skip")
    await wait_reply()
    
    for q in questions:
        # Send poll without correct answer (Telegram strips it for userbots)
        poll_msg = await client.send_poll(
            chat_id=QUIZBOT_ID,
            question=q.text[:300],
            options=[opt[:100] for opt in q.options],
            is_anonymous=False,
            type="quiz",  # ignored but doesn't hurt
        )
        # Wait for bot's re-posted poll + vote prompt
        bot_poll_msg, prompt_msg = await wait_two_replies()
        # Vote on the bot's poll to mark correct answer
        await client.vote_poll(QUIZBOT_ID, bot_poll_msg.id, q.correct_index)
        await wait_reply()  # bot confirms "1 ta savol bor"
    
    await send(QUIZBOT_ID, "/done"); await wait_reply()      # time menu
    await send(QUIZBOT_ID, time_label); await wait_reply()    # shuffle menu
    await send(QUIZBOT_ID, shuffle_label)
    
    # Two final messages: "Test tuzildi" + quiz card
    cards = await wait_two_replies()
    # Extract token from card text: "t.me/QuizBot?start=<TOKEN>"
    token = extract_token(cards[1].text)
    return token
```

Bu bilan farmi2026.docx ning **705 savolini** avtomat nashr etish uchun barcha bilim yetarli.

---

## 🎯 Yakuniy holat

- **Quiz yaratildi:** ✅ `t.me/QuizBot?start=99Bof0EQ`
- **Internal ID:** `17537050`
- **Bot holati:** IDLE (Test tuzildi xabaridan keyin, ReplyKeyboardRemove)
- **Foydalanuvchi quiz'lari soni:** 1 dan 2 ga ortdi
  - Eski: "Alohida taʼlimga ehtiyoj boʻlgan bolalar tasnifI | Darmonoy" (10 savol)
  - Yangi: "HappyPath probe — 1 question" (1 savol) ✨

Quiz qo'lda o'chirilishi mumkin (`Testlarimni koʻrish` → tahrirlash → o'chirish — kelgusi bosqichlarda o'rganamiz).

---

## 🚀 Keyingi qadam tavsiyalar

1. **Bosqich B — Multi-question quiz** — 2-3 savolli, `/undo` bilan birga sinash
2. **Bosqich C — Edge cases** — 300+ belgi savol, 100+ belgi option, 11+ ta variant
3. **Bosqich D — view_quizzes / edit / stats** — mavjud quiz'lar bilan ishlash
4. **Bosqich E — `creator.py`** — yuqoridagi pseudokod'ni real implement qilish

Mening tavsiyam: **Bosqich B** — chunki ko'p savolli oqim production uchun asosiy. Yangi qiziq narsalar paydo bo'lishi mumkin.
