# `/help` — to'liq hisobot

**Sana:** 2026-05-15 21:06:56 UTC
**Yuborildi:** `/help`
**Qabul qiluvchi:** [@QuizBot](https://t.me/QuizBot) (`user983000232`)
**Manba JSON:** [output/step_help.json](output/step_help.json)

---

## TL;DR

**`/help` javobi `/start` bilan to'liq aynan bir xil.** Faqat `msg_id` va `date` farq qiladi. Matn, entities, klaviatura turi, inline tugmalar — barchasi xuddi shu.

---

## 1. Bot javobi: bitta xabar

- **msg_id:** `577488`
- **sana:** `2026-05-15T21:06:56`
- **is_edit:** `false`
- **reply_to_message_id:** `null`
- **via_bot:** `null`

`/start` va `/help` orasidagi farq:

| | `/start` | `/help` |
|---|---|---|
| msg_id | `577480` | `577488` |
| date | `21:03:29` | `21:06:56` |
| matn | (bir xil) | (bir xil) |
| tugmalar | (bir xil) | (bir xil) |

## 2. Matn

```
Bu bot sizga bir nechta test savollari bilan test tuzishga yordam beradi.
```

## 3. Entities

| # | type | offset | length | bold text |
|---|---|---|---|---|
| 1 | `MessageEntityType.BOLD` | 24 | 14 | `test savollari` |
| 2 | `MessageEntityType.BOLD` | 45 | 13 | `test tuzishga` |

## 4. Klaviatura turi

**`InlineKeyboardMarkup`** — sof inline tugmalar.

## 5. Inline tugmalar

| qator | tugma matni | callback_data |
|---|---|---|
| 0 | **Yangi test tuzish** | `{"a":"create_quiz"}` |
| 1 | **Testlarimni koʻrish** | `{"a":"view_quizzes"}` |
| 2 | **Til: Oʻzbek** | `{"a":"change_lang"}` |

## 6. Media

Yo'q (sof matnli xabar).

---

## 7. Xulosa

- `/help` buyrug'i [@QuizBot](https://t.me/QuizBot) tomonidan **`/start` bilan bir xil tarzda qayta ishlanadi**. Yani bot uchun ikkalasi ham "menyuni ko'rsatish" buyrug'i.
- Bu tipik Telegram bot patterni — yangi foydalanuvchi qaerga bossin biladi.
- Statusga qarab javob o'zgarmaydi: foydalanuvchining quiz holatidan qat'i nazar shu menyu chiqadi (bot stateless javob beradi).
- **Avtomatlashtirish nuqtai nazaridan:** `/start` va `/help` interchangeable. Faqat birini ishlatsa kifoya.

## 8. Kuzatuv: oldingi suhbatdagi farq

[result.json](result.json) (eski eksport 2026-05-15 20:29-30) da `/help` boshqacha edi: faqat menyu ko'rsatardi, lekin holat bilan **interaksiyaga e'tibor bermay** qaytarardi. Bu mantiqiy — bot `/help` ni hech qachon holat-o'zgartiruvchi sifatida qarmagan.

Lekin **bitta nyuans bor:** o'sha eksportda `/help` so'rovi yakunlanmagan quiz mavjudligini **e'tiborga olmagan**. Bu shuni anglatadi: `/help` quiz creation oqimini **uzmaydi va o'zgartirmaydi**. Demak, `/help` ni xavfsiz buyruq deb hisoblash mumkin — istalgan vaqtda yuborilsa, bot oqimini buzmaydi.

---

## 9. Tavsiya: keyingi qadam

`/start` va `/help` bir xil bo'lgani uchun, ikkalasini ham eslatma sifatida saqlaymiz va keyingi navbatda **yangi marshrutga** o'tamiz. Variantlar:

1. **`Yangi test tuzish`** tugmasini bosish (`{"a":"create_quiz"}` callback) — quiz yaratishga kirish
2. **`Testlarimni koʻrish`** tugmasini bosish — mavjud testlar ro'yxati
3. **`Til: Oʻzbek`** tugmasini bosish — til menyusi
4. Boshqa buyruqlar: `/newquiz`, `/quizzes`, `/lang`, `/cancel`, `/stop`, `/done`, `/skip`, `/undo`

Qaysisidan boshlasak — siz tanlang.
