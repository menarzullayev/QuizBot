# `Til: Oʻzbek` tugmasini bosish — to'liq hisobot

**Sana:** 2026-05-15 21:11:50 UTC
**Harakat:** `click` (inline tugma bosildi)
**Tugma:** `Til: Oʻzbek`, **callback_data:** `{"a":"change_lang"}`
**Bosilgan xabar:** msg_id `577488` (oldingi `/help` javobi)
**Manba JSON:** [output/step_click_a_change_lang.json](output/step_click_a_change_lang.json)

---

## 1. Callback javobi (server tomonidan)

```json
{
  "_": "types.messages.BotCallbackAnswer",
  "cache_time": 0,
  "alert": false,
  "has_url": false,
  "native_ui": true
}
```

| maydon | qiymat | ma'no |
|---|---|---|
| `cache_time` | `0` | Server bu callback'ni keshlamaydi (har bosishda yangi javob) |
| `alert` | `false` | Foydalanuvchiga popup chiqarilmaydi |
| `has_url` | `false` | URL ochilmaydi |
| `native_ui` | `true` | Telegram'ning native UI'si ishlatiladi |

## 2. Bot reaksiyasi: **xabarni edit qildi**

Bot yangi xabar yubormadi — **eski xabar (`577488`)ni edit qildi**:

| | oldin (`/help` javobi) | keyin (Til menyusi) |
|---|---|---|
| msg_id | 577488 | 577488 (xuddi shu) |
| `is_edit` | false | **true** |
| matn | "Bu bot sizga..." | "**Tilingizni tanlang:**" |
| entities | 2 ta bold | yo'q |
| tugmalar | 3 ta (`create_quiz`, `view_quizzes`, `change_lang`) | **18 ta til** |

Bu standart Telegram bot patterni — bir xabarni qayta ishlatib UX'ni toza qilish.

## 3. Menyu matni

```
Tilingizni tanlang:
```

## 4. Tillar ro'yxati — 18 ta (9 qator × 2 ustun)

Har bir tugmaning `callback_data` formati: `{"a":"select_lang","l":"<code>"}`

| qator | chap tugma | kod | o'ng tugma | kod |
|---|---|---|---|---|
| 0 | English | `en` | العربية | `ar` |
| 1 | Català | `ca` | Nederlands | `nl` |
| 2 | Français | `fr` | Deutsch | `de` |
| 3 | Bahasa Indonesia | `id` | Italiano | `it` |
| 4 | 한국어 | `ko` | Bahasa Melayu | `ms` |
| 5 | فارسی | `fa` | Polski | `pl` |
| 6 | Português (Brasil) | `pt-br` | Русский | `ru` |
| 7 | Español | `es` | Türkçe | `tr` |
| 8 | Українська | `uk` | **O'zbek** | `uz` |

### Til kodlari to'plami (alifboga ko'ra)

`ar, ca, de, en, es, fa, fr, id, it, ko, ms, nl, pl, pt-br, ru, tr, uk, uz`

**Kuzatuv:** Bu ISO 639-1 codelar, lekin **Português** uchun standartdan tashqari `pt-br` (BCP 47 region) ishlatilgan — chunki Brazil portugal tili ajratiladi.

## 5. Klaviatura turi

- **Type:** `InlineKeyboardMarkup`
- `resize_keyboard`, `one_time_keyboard`, `selective`, `placeholder`, `is_persistent` — barchasi `null`

## 6. Entities, media

- Entities yo'q (sof matn, bold ham yo'q)
- Media yo'q (faqat matn + tugmalar)

---

## 7. Unicode kuzatuv (qiziq detal)

- `/start` javobida tugma matni: **"Til: O`ʻ`zbek"** (`ʻ` = `U+02BB` MODIFIER LETTER TURNED COMMA — to'g'ri o'zbek apostrof)
- Til tanlash menyusida o'zbek tugmasi: **"O`'`zbek"** (`'` = `U+2018` LEFT SINGLE QUOTATION MARK — boshqa Unicode kod)

Ya'ni bot ichida tarjimalar **bir-biriga moslashtirilmagan** — bu mayda lokalizatsiya nomuvofiqligi. Bizning kodimiz uchun amaliy ahamiyati yo'q, lekin matn solishtirishlarda (`btn.text == "..."`) bunga e'tibor berish kerak.

## 8. Avtomatlashtirish uchun foyda

- **Tilni o'zgartirish** bitta callback bilan amalga oshiriladi: `{"a":"select_lang","l":"uz"}`
- Kelajakda kerak bo'lsa, har xil tillarda quiz oqimlarini tekshirish mumkin — masalan, `en`'ga o'tib @QuizBot oqimini ingliz tilida tekshirish.
- Hozirgi rejada bu bizga kerak emas — biz o'zbek tilida qolayapmiz.

---

## 9. Boshqa kuzatishlar

1. **Callback button history scan:** Step.py endi oxirgi 20 ta xabarni skanerlab kerakli tugmani topadi. Bu robust — agar oraliqda boshqa xabar bo'lsa (masalan, `/cancel` javobi), kerakli menyuga to'g'ri ulanadi.
2. **Hech qanday flood-wait yo'q** — birinchi marta bosildi, bot darhol javob berdi.
3. **18 ta til** Telegram'ning standart taqdimoti bilan deyarli aynan bir xil ([result.json](result.json)'da ham xuddi shu 18 ta til ko'rindi).

---

## 10. Keyingi qadam — tavsiyalar

- **`Bekor qilish`** tugmasi yo'q ekan menyuda — qaytib chiqish uchun nima bo'lishini sinash mumkin (`/start` yuborish menyuni almashtiradimi yoki yangi xabar yuboradimi?)
- Yoki **boshqa tilga o'tib** ko'rish (`en`) — javob qanday o'zgaradi?
- Yoki **shu menyudan chiqib** asosiy yo'lga qaytib `Yangi test tuzish`'ga o'tish

Siz tanlang.
