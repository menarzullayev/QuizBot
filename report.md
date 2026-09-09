# `/start` — to'liq hisobot

**Sana:** 2026-05-15 21:03:29 UTC
**Yuborildi:** `/start`
**Qabul qiluvchi:** [@QuizBot](https://t.me/QuizBot) (`user983000232`)
**Manba JSON:** [output/step_start.json](output/step_start.json)

---

## 1. Bot javobi: bitta xabar

Bot **1 ta xabar** yubordi (multi-message burst yo'q):

- **msg_id:** `577480`
- **sana:** `2026-05-15T21:03:29`
- **is_edit:** `false` (yangi xabar, edit emas)
- **reply_to_message_id:** `null`
- **via_bot:** `null` (bot inline emas, oddiy chat botidan)

---

## 2. Matn

```
Bu bot sizga bir nechta test savollari bilan test tuzishga yordam beradi.
```

(O'zbek lotin, hech qanday emoji yo'q)

## 3. Entities (matn formatlash)

Bot matnda 2 ta **bold** belgilangan:

| # | type | offset | length | bold text |
|---|---|---|---|---|
| 1 | `MessageEntityType.BOLD` | 24 | 14 | `test savollari` |
| 2 | `MessageEntityType.BOLD` | 45 | 13 | `test tuzishga` |

Boshqa entity turlari (URL, mention, hashtag, code) yo'q.

## 4. Klaviatura turi

**`InlineKeyboardMarkup`** — xabarning ostiga biriktirilgan inline tugmalar.

- `resize_keyboard`: `null`
- `one_time_keyboard`: `null`
- `selective`: `null`
- `placeholder`: `null`
- `is_persistent`: `null`

(reply keyboard ham, custom keyboard ham emas — sof inline)

## 5. Inline tugmalar (3 ta, har biri o'z qatorida)

| qator | tugma matni | callback_data |
|---|---|---|
| 0 | **Yangi test tuzish** | `{"a":"create_quiz"}` |
| 1 | **Testlarimni koʻrish** | `{"a":"view_quizzes"}` |
| 2 | **Til: Oʻzbek** | `{"a":"change_lang"}` |

**Muhim kuzatuv:** Barcha `callback_data` qiymatlari **toza JSON string** — base64 emas, gzip emas, binar emas. Avvalgi sinovlarda men noto'g'ri parse qilgan edim (string'ni qaytadan base64 deb dekod qilgan edim), shuning uchun `i��j׿��` kabi "garbage" ko'rilgan edi. Aslida:

- `Yangi test tuzish` → `{"a":"create_quiz"}` (toza JSON, 19 belgi)
- `Testlarimni koʻrish` → `{"a":"view_quizzes"}` (toza JSON, 20 belgi)
- `Til: Oʻzbek` → `{"a":"change_lang"}` (toza JSON, 19 belgi)

Tugmalarda **`url`**, **`switch_inline_query`**, **`login_url`**, **`web_app`** maydonlari yo'q — faqat callback_data.

## 6. Media

- `has_photo`: `false`
- `has_video`: `false`
- `has_animation`: `false`
- `has_document`: `false`

Xabar sof matnli.

---

## 7. Xulosalar

1. **Til:** Bot avvalgi sessiyada **O'zbek** tilida o'rnatilgan (`Til: Oʻzbek` tugmasi). `/start` har safar shu tildagi xabarni qaytaradi.
2. **Stateless javob:** Foydalanuvchining oldingi quiz holatidan qat'i nazar, `/start` har doim shu menyuni ko'rsatadi.
3. **3 ta asosiy yo'l:**
   - **`create_quiz`** — yangi test tuzishga kirish
   - **`view_quizzes`** — mavjud testlarni ko'rish
   - **`change_lang`** — tilni o'zgartirish menyusi
4. **Callback format barqaror:** Hammasi `{"a":"<action>"}` shaklida JSON. Bu format avtomatlashtirish uchun juda qulay.
5. **Tugma bosish usuli:** Pyrogram'da:
   ```python
   await message.click("Yangi test tuzish")   # text bo'yicha
   # YOKI
   await message.click(0)                      # birinchi tugma indeks bo'yicha
   # YOKI
   await client.request_callback_answer(QUIZBOT_ID, msg_id, b'{"a":"create_quiz"}')
   ```

## 8. Tavsiya: keyingi qadam

`Yangi test tuzish` tugmasini bosib (yoki `/newquiz` yuborib) **2-bosqich javobini** olish — bot u yerda nimani so'rashini ko'ramiz.
