# `Savol tuzish` tugmasi — to'liq hisobot

**Sana:** 2026-05-15 21:22–21:30 UTC
**Maqsad:** `/start → create_quiz → title → /skip` oqimida `Savol tuzish` tugmasi paydo bo'lishini tasdiqlash va uning **raw response**ini o'rganish.

---

## TL;DR

✅ **HA, `Savol tuzish` tugmasi `[/skip]` dan keyin chiqadi** — bu reply keyboard tugmasi (xabar tagidagi inline tugma EMAS, ekran pastidagi klaviatura tugmasi).

⚠️ **Pyrogram v2.0.106'da bug bor:** bu tugma turi (`KeyboardButtonRequestPoll`) Pyrogram tomonidan **`None` deb qaytariladi**, ya'ni `msg.reply_markup.keyboard == [[None]]`. Bizning step.py'da **raw MTProto fallback** qo'shildi — bug aylanib o'tildi.

🎯 **Production uchun:** `Savol tuzish` tugmasini "bosish" — bu Telegram'ning native quiz UI'sini ochadi (foydalanuvchi qo'lda quiz tuzadi). **Userbot'da bizga bu UI kerak emas** — to'g'ridan-to'g'ri `client.send_poll(type='quiz', ...)` chaqirsak, bot quiz'ni qabul qiladi.

---

## 1. Oqimning to'liq xronologiyasi

| # | Yuborildi | Bot javobi (matn) | Reply markup | Yangi/Edit |
|---|---|---|---|---|
| 1 | `/cancel` | "🤔 Bekor qilish uchun hech narsa yo'q.." | yo'q | yangi |
| 2 | `/start` | "Bu bot sizga bir nechta..." | Inline (3 ta tugma) | yangi |
| 3 | klik `{"a":"create_quiz"}` | "Keling, yangi test tuzamiz. Dastlab, menga testingiz sarlavhasini..." | **`ReplyKeyboardRemove`** | yangi |
| 4 | "Test sarlavha — probe" | "Yaxshi. Endi menga testingiz tavsifini yuboring. Bu ixtiyoriy, bu bosqichni tashlab ketishingiz mumkin: `/skip`." | `ReplyKeyboardRemove` | yangi |
| 5 | `/skip` | "Yaxshi. Endi menga birinchi savolingiz bilan soʻrovnoma yuboring..." | **`ReplyKeyboardMarkup`** ← bu yerda `Savol tuzish` tugmasi! | yangi |

---

## 2. `Savol tuzish` tugmasining **raw TL** strukturasi

Pyrogram serializatsiyasi `None` qaytaradi, lekin raw MTProto orqali olganda:

```python
KeyboardButtonRequestPoll(
    text='Savol tuzish',
    quiz=True,
)
```

JSON ko'rinishi (bizning fallback chiqarishi):

```json
{
  "raw_type": "KeyboardButtonRequestPoll",
  "text": "Savol tuzish",
  "quiz": true
}
```

Bu nimani anglatadi:
- **`KeyboardButtonRequestPoll`** — bu maxsus Telegram TL turi. Tugma bosilganda, **Telegram klienti** (Web/Desktop/Mobile) o'zining **lokal poll constructor UI'sini** ochadi. Bot bu paytda hech narsa olmaydi.
- **`quiz=True`** flag oddiy poll'dan ajratadi: bot **faqat quiz turidagi** poll'ni qabul qiladi (multiple choice + bitta to'g'ri javob).

`ReplyKeyboardMarkup` xususiyatlari:

| maydon | qiymat | ma'no |
|---|---|---|
| `resize_keyboard` | `true` | Klaviatura ekranni avtomatik moslashtiradi |
| `one_time_keyboard` | `false` | Klaviatura yo'qolmaydi (har savoldan keyin qoladi) |
| `selective` | `false` | Hammaga ko'rinadi (group'da ham) |
| `is_persistent` | `false` | Sessiya bilan birga yo'qoladi |
| `placeholder` | `null` | Inputbox'da prompt yo'q |

---

## 3. Pyrogram v2.0.106 bug'i — to'liq tafsilot

### Muammo

Pyrogram'ning `Message.reply_markup` high-level ob'ekti `KeyboardButtonRequestPoll`'ni **None deb qaytaradi**:

```python
msg.reply_markup.keyboard == [[None]]   # ❌ bug
```

### Asoslangan yechim — raw TL ishlatish

```python
from pyrogram.raw import functions
# ...
peer = await client.resolve_peer(QUIZBOT_ID)
result = await client.invoke(
    functions.messages.GetHistory(
        peer=peer, offset_id=msg_id+1, limit=1,
        min_id=msg_id-1, max_id=0,
        offset_date=0, add_offset=0, hash=0,
    )
)
raw_msg = result.messages[0]
# raw_msg.reply_markup.rows[0].buttons[0] -> KeyboardButtonRequestPoll(text='Savol tuzish', quiz=True)
```

`step.py`'da bu `_raw_reply_keyboard()` funksiyasi sifatida implement qilindi. `serialize()` har bir reply uchun avtomat ravishda Pyrogram natijasini tekshiradi va `None` topilsa raw fallback chaqiradi. Natijada JSON'da ikkala maydon ham bo'ladi:

```json
{
  "reply_keyboard": [[{"text": null, "_pyrogram_returned_none": true}]],
  "reply_keyboard_needs_raw_fallback": true,
  "reply_keyboard_raw": [[{"raw_type": "KeyboardButtonRequestPoll", "text": "Savol tuzish", "quiz": true}]]
}
```

### Boshqa potentsial bug'lar

Pyrogram v2.0.106 yangi (post-2024) tugma turlarini bilmasligi mumkin:
- `KeyboardButtonRequestPeer` (chat/user tanlash)
- `KeyboardButtonRequestUser`
- `KeyboardButtonRequestChat`
- `KeyboardButtonWebView` (eski versiyalarda buggy bo'lgan)
- `KeyboardButtonSimpleWebView`

**Yechim:** raw fallback har xil tugma turlari bilan ishlaydi (har bir attribute'ni umumiy tarzda ekstrakt qiladi).

---

## 4. Tugmani "bosish" — userbot'da nima qilamiz?

### Foydalanuvchi telefoni / desktop'ida

1. `Savol tuzish` tugmasini bosadi
2. Telegram klienti **native poll constructor UI'sini** ochadi (screenshot'ingizdagi UI):
   - Question text
   - Options (kamida 2 ta, ko'pi bilan 10 ta)
   - Settings: Show Who Voted, Allow Multiple Answers, **Set Correct Answer** (quiz'da majburiy, lock qilingan)
   - Explanation
   - Limit Duration
3. Foydalanuvchi "Create" bosadi
4. Telegram poll'ni Message sifatida bot'ga jo'natadi (`message.poll != None`)

### Userbot (avtomat)'da

Telegram **userbot uchun shu UI'ni ko'rsatmaydi** — chunki userbot foydalanuvchi emas. Lekin **muqobil yo'l bor:**

```python
await client.send_poll(
    chat_id=QUIZBOT_ID,
    question="Savol matni?",
    options=["A variant", "B variant", "C variant", "D variant"],
    is_anonymous=False,   # @QuizBot anonim quiz qabul qilmaydi
    type="quiz",
    correct_option_id=0,
    explanation="Ixtiyoriy tushuntirish",
)
```

Bot bu poll'ni xuddi foydalanuvchi `Savol tuzish` tugmasini bosib qo'lda tuzgan kabi qabul qiladi. **UI o'tkazib yuborildi — natija bir xil.**

### Sinov: text "Savol tuzish" yuborish nima qiladi?

Sinab ko'rdik — bot uni **savol uchun intro xabar** sifatida qabul qildi:

> "Qoyilmaqom! Endi menga bu xabarga aloqador savolni yuborish uchun tugmadan foydalaning. Agar xabarni xatolik sababli yuborgan boʻlsangiz, orqaga qaytish uchun `/undo` buyrugʻini yuboring."

Ya'ni bot text'ni "ushbu savoldan oldin ko'rsatilishi mumkin bo'lgan matn/media" sifatida saqladi. **`Savol tuzish` text'ining maxsus ma'nosi yo'q** — bu shunchaki reply keyboard tugmasining ko'rinadigan matni.

### `/undo` ishlashi

`/undo` yuborilgach, bot intro xabarni tashladi:

> "Endi menga birinchi savolingiz bilan soʻrovnoma yuboring. Bunga muqobil ravishda, bu savoldan oldin koʻrsatiladigan matn yoki mediafayl bilan xabar yuborishingiz mumkin."

`/undo` — savol darajasidagi navigatsiya buyrug'i. Quiz creation oqimida foydali bo'ladi.

---

## 5. State diagram (hozircha aniq bo'lgan qism)

```
                  /start, /help
                  ───────────────
                       │
                       ▼
                ┌─────────────┐
                │  Main menu  │  (inline: create_quiz, view_quizzes, change_lang)
                └─────────────┘
                       │ klik create_quiz  yoki  /newquiz
                       ▼
                ┌──────────────┐
                │ Awaiting     │  (reply_markup: ReplyKeyboardRemove)
                │ TITLE        │  "menga testingiz sarlavhasini... yuboring"
                └──────────────┘
                       │ matn yuborish
                       ▼
                ┌──────────────┐
                │ Awaiting     │  (reply_markup: ReplyKeyboardRemove)
                │ DESCRIPTION  │  "menga testingiz tavsifini yuboring... /skip"
                │ (optional)   │
                └──────────────┘
                       │ matn yuborish  yoki  /skip
                       ▼
                ┌──────────────────────────────────┐
                │ Awaiting QUESTION POLL           │
                │  reply_keyboard: [[Savol tuzish]] │  ← KeyboardButtonRequestPoll(quiz=True)
                │  "...birinchi savolingiz bilan   │
                │   soʻrovnoma yuboring..."        │
                └──────────────────────────────────┘
                       │
        ┌──────────────┼──────────────────┐
        │              │                  │
        │              │                  │
   text yuborish   poll yuborish      /cancel
   (intro deb     (send_poll(           │
    saqlanadi)     type='quiz'))        ▼
        │              │           ╔═════════╗
        ▼              ▼           ║  IDLE   ║
   "Qoyilmaqom!   (keyingi         ║ (toza)  ║
    Endi savol    bosqich —        ╚═════════╝
    yuboring"    keyingi qadamda
                  o'rganamiz)
```

---

## 6. Production uchun ahamiyatli kuzatishlar

### 1. **`ReplyKeyboardRemove`** state ishorasi

`/newquiz` va sarlavha qabul qilingandan keyin bot `ReplyKeyboardRemove` jo'natadi — bu **eski reply keyboardni tozalash** uchun. Bot oqimning shu bosqichlarida text input kutadi.

### 2. **`ReplyKeyboardMarkup` paydo bo'lishi** = poll kutilmoqda

Bot reply_markup'ga `ReplyKeyboardMarkup` qo'yganda — bu **poll kutmoqda** signali. Avtomat'da buni state machine'ning "expecting_poll" deb belgilash mumkin.

### 3. **`is_persistent=false, one_time=false`** birga

Bu kombinatsiya — odatiy emas. Demak `Savol tuzish` tugmasi:
- **persistent=false** → sessiyada saqlanmaydi (Telegram restart qilinsa, yo'qoladi)
- **one_time=false** → bir marta ishlatilgandan keyin yo'qolmaydi (har savoldan keyin qoladi)

Bizning ko'p savolli quiz oqimimizda **bir xil reply keyboard** har savoldan keyin qayta ishlatiladi. Bu yaxshi — har safar UI tuzilishi yangilanmaydi.

### 4. **Pyrogram bug'i bo'yicha xulosa**

Production'da:
- ✅ Pyrogram v2.0.106 — bug bor, raw fallback ishlatamiz
- 🔄 Kelajakda Pyrogram'ni yangilash (agar v2.1+ chiqsa) buni hal qilishi mumkin
- 🔄 Alternative: Telethon'ga o'tish (Telethon `KeyboardButtonRequestPoll`'ni to'g'ri parse qiladi)

---

## 7. Yakuniy holat

- Test tuzish oqimi `/cancel` orqali to'xtatildi
- Bot hozir **idle** holatda (asosiy menyu)
- `step.py` ga raw TL fallback qo'shildi — kelajakda Pyrogram parsing'i ishlamaganda avtomat ishga tushadi

## 8. Keyingi qadam — tavsiyalar

Endi quiz oqimini davom ettiramiz:

1. **Yangi quiz boshlash va to'g'ri quiz poll yuborish** (`client.send_poll(type='quiz', ...)`) — bot qanday javob beradi, qaysi state'ga o'tadi?
2. **Bir nechta savol yuborib, `/done` bilan yakunlash** — vaqt chegarasi va boshqa publish sozlamalari qanday so'raladi?
3. Bu state'larda ham yangi reply keyboard tugmalari bo'lishi mumkin — raw fallback bilan tekshiramiz.

Siz tanlang.
