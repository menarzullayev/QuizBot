# Bosqich B — Ko'p savolli quiz + `/undo` tahlili

**Sana:** 2026-05-15 22:30–22:50 UTC
**Maqsad:** 3 ta savolli quiz nashr etish + `/undo` xulqi-atvorini aniqlash
**Natija:** ✅ **MUVAFFAQIYAT**

🔗 **Yakuniy quiz:** [`t.me/QuizBot?start=AWGK0iqy`](https://t.me/QuizBot?start=AWGK0iqy)
- 3 ta savol, 30 soniya, barchasi aralashtirilgan
- Internal ID: `17537352`

---

## 🎯 Eng katta topilmalar

### 1. `step.py`'da kritik bug topildi va tuzatildi 🐛

**Muammo:** Pyrogram handler'lar `client.start()`'dan **keyin** ro'yxatga olinardi. Bu shuni anglatardi:
- Client ulanish paytida bot'dan kelgan "pending updates" handler ro'yxatga olinishidan **avval** kelar
- Bizning queue'ga tushmasdan yo'qolardi
- Natija: bot 2 ta javob yuborsa, biz 1 ta ko'rardik (yoki umuman bot javobini ko'rmasdik)

**Yechim:**
```python
# Before:
await client.start()  # ❌ pending updates lost
@client.on_message(filters.user(QUIZBOT_ID))   # registered too late
async def _on_msg(...): ...

# After:
@client.on_message(filters.user(QUIZBOT_ID))   # ✅ registered first
async def _on_msg(...): ...
await client.start()
await asyncio.sleep(0.7)  # let pending drain
while not queue.empty():
    queue.get_nowait()   # discard stale updates
```

Bu tuzatishdan keyin har `send_poll` ikkita javob bilan to'g'ri kuzatilmoqda:
- **reply[0]:** bot'ning re-posted poll'i (`PollType.REGULAR`, `correct_option_id=None`)
- **reply[1]:** "Endi to'g'ri variantga ovoz bering" + `ReplyKeyboardRemove`

### 2. Userbot send_poll natijasi — to'liq tasdiqlandi

```python
# Userbot tomondan:
await client.send_poll(
    chat_id=QUIZBOT_ID,
    question="2 + 2 = ?",
    options=["3","4","5","6"],
    type="quiz",            # ❌ server stripping qiladi
    correct_option_id=1,    # ❌ server stripping qiladi
    is_anonymous=False,
)
```

**Bot reposted poll'ning xom holati:**
```json
{
  "poll": {
    "id": "...",
    "question": "2 + 2 = ?",
    "options": [{"text":"3"},{"text":"4"},{"text":"5"},{"text":"6"}],
    "type": "PollType.REGULAR",        // ❌ QUIZ emas
    "correct_option_id": null,         // ❌ NULL
    "is_anonymous": false,
    "allows_multiple_answers": null
  }
}
```

Demak userbot **haqiqatdan ham quiz yarata olmaydi**. @QuizBot vote orqali to'g'ri javobni belgilashni so'raydi.

### 3. `/undo` to'liq history stack 🎯

`/undo` har bosqichni teskari qaytaradi:

| Hozirgi holat | `/undo` natijasi |
|---|---|
| 3 ta savol | 2 ta savol (Q3 o'chirildi) |
| 2 ta savol | 1 ta savol (Q2 o'chirildi) |
| 1 ta savol | 0 ta savol — "birinchi soʻrovnoma kuting" |
| 0 ta savol | **DESCRIPTION** prompt'iga qaytadi |
| Description | **TITLE** prompt'iga qaytadi |
| Title | **"Test bekor qilindi"** — `/cancel`'ga teng |

Bu juda kuchli xususiyat! Production'da xatolikni avtomatik tuzatish uchun ishlatish mumkin:
- Agar oxirgi savol parsing'i noto'g'ri bo'lsa → `/undo` → savolni qaytadan yuborish
- To'liq quiz noto'g'ri parse'lansa → `/undo` `/undo` ... → bekor qilish

---

## 📋 To'liq oqim

```
1. /newquiz                    → "sarlavha kuting"
2. "MultiQ probe — 3 savol"    → "tavsif kuting"  
3. /skip                       → "soʻrovnoma kuting" [rkbd: Savol tuzish]
4. send_poll Q1 (2+2=?)        → 2 javob: bot poll repost + vote prompt
5. vote(poll_msg, 1)           → "1 ta savol bor" [rkbd: Savol tuzish]
6. send_poll Q2 (Toshkent)     → 2 javob: bot poll repost + vote prompt
7. vote(poll_msg, 2)           → "2 ta savol bor" [rkbd: Savol tuzish]
8. send_poll Q3 (Yupiter)      → 2 javob: bot poll repost + vote prompt
9. vote(poll_msg, 1)           → "3 ta savol bor" [rkbd: Savol tuzish]
10. /done                      → "vaqt belgilang" [9 ta vaqt tugmasi]
11. "30 soniya"                → "aralashtirish?" [4 ta shuffle tugmasi]
12. "Barchasini aralashtirish" → "👍 Test tuzildi" + Quiz card
```

**Har savol uchun 2 ta tarmoq operatsiyasi:** `send_poll` + `vote_poll` (ya'ni 705 savol = 1410 ta API chaqiruvi).

---

## 🔬 `/undo` xulqi-atvori — chuqurroq tahlil

Sinov ketma-ketligi:
1. 3 ta savol qo'shildi → "3 ta savol bor"
2. `/undo` → "2 ta savol bor" (Q3 o'chirildi)
3. `/undo` → "1 ta savol bor" (Q2 o'chirildi)
4. `/undo` → 0 savol, "birinchi soʻrovnomani yuboring" (Q1 o'chirildi, `Savol tuzish` keyboard qaytdi)
5. `/undo` → "tavsifni yuboring yoki /skip" (description prompt, `ReplyKeyboardRemove`)
6. `/undo` → "sarlavhani yuboring" (title prompt, `ReplyKeyboardRemove`)
7. `/undo` → "Test bekor qilindi" (IDLE state)

### Production'da foydalanish strategiyalari

**Strategiya A: konservativ resume**
Agar oqim o'rtasida xato yuz bersa:
```python
# Agar holat noma'lum bo'lsa:
await send("/cancel")  # toza state
await send("/newquiz") # qaytadan boshlash
# ... bosqichlarni qaytadan o'tish
```

**Strategiya B: tahliliy resume**
Holatni aniqlab, kerakli darajaga qaytarish:
```python
# Agar oxirgi vote muvaffaqiyatsiz bo'lsa, lekin Q3 jo'natilgan bo'lsa:
await send("/undo")  # Q3 o'chiriladi
# qaytadan send_poll + vote
```

**Strategiya C: granular validation**
Har vote'dan keyin bot javobini tekshirib, savol soni mantiqiymi yo'qmi:
```python
expected_count = i + 1
if f"{expected_count} ta savol bor" not in reply.text:
    await send("/undo")  # bir necha marta
    # qaytadan tuzatish
```

---

## 📊 Telegram API'da quiz nashr etish — yakuniy state diagram

```
            ┌──────────────┐
            │  IDLE        │
            └──────┬───────┘
                   │ /newquiz | click create_quiz
                   ▼
            ┌──────────────┐
            │ TITLE        │  rkbd: REMOVE
            └──────┬───────┘
                   │ <text>
                   ▼
            ┌──────────────┐
            │ DESCRIPTION  │  rkbd: REMOVE
            └──────┬───────┘
                   │ <text> | /skip
                   ▼
            ┌──────────────┐
            │ POLL_n       │  rkbd: Savol tuzish (quiz=true)
            └──────┬───────┘
                   │ send_poll(...)
                   ▼
            ┌──────────────┐
            │ VOTE_n       │  rkbd: REMOVE
            │ (poll msg    │  "to'g'ri variantga ovoz bering"
            │  reposted by │
            │  bot)        │
            └──────┬───────┘
                   │ vote_poll(bot_poll_msg, correct_idx)
                   ▼
            ┌──────────────┐
            │ POLL_n+1     │  rkbd: Savol tuzish
            │ OR DONE      │  "n ta savol bor"
            └──┬───────────┘
               │
        /done  │      send_poll → loop back to VOTE_n+1
               ▼
            ┌──────────────┐
            │ AWAIT_TIME   │  rkbd: 9 ta vaqt tugmasi
            └──────┬───────┘
                   │ "<X soniya/daqiqa>" text
                   ▼
            ┌──────────────┐
            │ AWAIT_SHUFFLE│  rkbd: 4 ta shuffle tugmasi
            └──────┬───────┘
                   │ "<shuffle option>" text
                   ▼
            ┌──────────────┐
            │ PUBLISHED ✅ │  2 ta xabar:
            │              │   1) "👍 Test tuzildi"
            │              │   2) Quiz info card (5 ta inline tugma)
            └──────────────┘

ANYWHERE: /undo → bir bosqichga orqaga
          /cancel → IDLE
          /start, /help → main menu (lekin quiz state buzilmaydi)
```

---

## ⚙️ Production `creator.py` uchun yakuniy minimal pseudokod

```python
@dataclass
class QuizQ:
    question: str        # max 300 chars
    options: list[str]   # 2..10, har biri max 100
    correct_idx: int     # 0..len(options)-1

async def create_quiz(
    client, title: str, questions: list[QuizQ],
    *, time_label: str = "30 soniya",
    shuffle_label: str = "Barchasini aralashtirish",
    description: str | None = None,
) -> str:
    """Return share token (e.g. 'AWGK0iqy')."""
    # 0. Toza state (paranoidlik uchun)
    await send(QUIZBOT_ID, "/cancel"); await sleep(1)
    
    # 1. Boshlash
    await send(QUIZBOT_ID, "/newquiz")
    await expect_reply("sarlavhasini")
    
    # 2. Sarlavha
    await send(QUIZBOT_ID, title[:300])
    await expect_reply("tavsifini")
    
    # 3. Tavsif
    if description:
        await send(QUIZBOT_ID, description[:300])
    else:
        await send(QUIZBOT_ID, "/skip")
    await expect_reply("soʻrovnoma")
    
    # 4. Savollar
    for i, q in enumerate(questions, 1):
        # Validation
        assert 2 <= len(q.options) <= 10
        assert 0 <= q.correct_idx < len(q.options)
        
        # 4a. Send poll
        poll = await client.send_poll(
            chat_id=QUIZBOT_ID,
            question=q.question[:300],
            options=[opt[:100] for opt in q.options],
            type="quiz",  # ignored but harmless
            is_anonymous=False,
        )
        
        # 4b. Wait for bot's reposted poll + vote prompt
        bot_poll_msg, vote_prompt = await wait_two_replies()
        assert bot_poll_msg.poll is not None
        assert "ovoz bering" in vote_prompt.text
        
        # 4c. Vote on bot's reposted poll
        await client.vote_poll(QUIZBOT_ID, bot_poll_msg.msg_id, q.correct_idx)
        confirmation = await wait_reply()
        assert f"{i} ta savol" in confirmation.text  # validate
        
        # Rate limiting
        await sleep(random.uniform(1.5, 2.5))
    
    # 5. Done + time + shuffle
    await send(QUIZBOT_ID, "/done")
    await expect_reply("vaqt belgilang")
    await send(QUIZBOT_ID, time_label)
    await expect_reply("aralashtirilsinmi")
    await send(QUIZBOT_ID, shuffle_label)
    
    # 6. Final card
    success_msg, card = await wait_two_replies()
    assert "Test tuzildi" in success_msg.text
    
    # 7. Extract token: "t.me/QuizBot?start=<TOKEN>"
    import re
    m = re.search(r"t\.me/QuizBot\?start=(\S+)", card.text)
    return m.group(1)
```

---

## ⏱ Production'da kutilayotgan vaqt

- **Har savol uchun:** ~3 ta API chaqirig'i (send_poll + vote + reply wait) + 1.5-2.5s rate limit
- **705 savol uchun:** ~705 × 4s = ~47 daqiqa (rate-limit'ga qaramay)
- **Batching bilan (50 savol/quiz × 15 batch):** har batch ~3.5 daqiqa, jami ~55 daqiqa + bot-darajadagi navigatsiya overhead

---

## 🧪 Yana noma'lum qolgan savollar (kelajak uchun)

1. **Explanation parameter ishlaydimi?** `send_poll(explanation="...")` server uni saqlaydimi yoki tashlaydimi?
2. **Question > 300 belgi yuborilsa nima bo'ladi?** Telegram API error qaytaradimi? Yoki server kesib jo'natadimi?
3. **Bot 50+ savol limit'ni qanday hujjatlaydi?** Avtomatik to'xtaydimi?
4. **`/cancel` o'rtada xavfsizmi?** Quiz state'i butunlay yo'qoladimi?
5. **Tahrirlash:** `{"a":"edit","p":17537352}` callback nima qaytaradi?
6. **Statistika:** `{"a":"stats","q":17537352}` callback formatni qanday?

---

## ✅ Yakuniy holat

- **Hozir nashr etilgan quiz'lar:**
  1. `t.me/QuizBot?start=99Bof0EQ` — "HappyPath probe — 1 question" (1 savol, happy path)
  2. **`t.me/QuizBot?start=AWGK0iqy` — "MultiQ probe — 3 savol"** ✨ (yangi)
  3. Mavjud eski: "Alohida taʼlimga ehtiyoj boʻlgan bolalar tasnifI | Darmonoy" (10 savol)
  
- **Bot state:** IDLE (yangi nashr ko'rsatilgandan keyin)
- **step.py:** kritik bug tuzatildi (handler order)

## 🚀 Keyingi qadam tavsiyalar (strategy.md'dan)

- **Bosqich C** — Edge cases (300+ belgi, 100+ option, 11 ta option, anonim poll, 51 ta savol)
- **Bosqich D** — `view_quizzes`, edit, stats orqali quiz boshqarish
- **Bosqich E** — `creator.py` to'liq implementation va `parser.py` farmi2026 uchun

Mening tavsiyam: **Bosqich C** edge case'lar — chunki farmi2026 705 savolida real cheklovlarga duch kelishimiz mumkin. Avval bilamiz, keyin parser bilan boshlaymiz.
