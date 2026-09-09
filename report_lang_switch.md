# Tilni o'zgartirish (English ↔ O'zbek) — hisobot

**Sana:** 2026-05-15 21:17:12 UTC
**Sinovlar:**
1. `English` tugmasini bosish (`{"a":"select_lang","l":"en"}`)
2. `Language: English` ni qaytadan bosish (til menyusi qaytadi, English'da)
3. `O'zbek` tugmasini bosish (`{"a":"select_lang","l":"uz"}`)

**Manba JSON fayllar:**
- [output/step_click_a_select_lang_l_en.json](output/step_click_a_select_lang_l_en.json)
- [output/step_click_text_language_english.json](output/step_click_text_language_english.json)
- [output/step_click_a_select_lang_l_uz.json](output/step_click_a_select_lang_l_uz.json)

---

## TL;DR

✅ Til o'zgartirish **idempotent va ishonchli** — har safar bir xil natija beradi.

**Eng muhim topilma:** Bot **callback identifikatorlari (`a`, `l`) tildan mustaqil** — `create_quiz`, `view_quizzes`, `change_lang`, `select_lang` har qanday tilda bir xil. Faqat **tugma matni va xabar matni** lokalizatsiya qilingan.

> 🎯 **Production uchun:** avtomatlashtirilgan kodimiz **faqat callback_data orqali** ishlasa, bot tili o'zgarganda **buzilmaydi**.

---

## 1. English ga o'tish (`{"a":"select_lang","l":"en"}`)

### Callback javobi (server-side feedback)

```json
{
  "_": "types.messages.BotCallbackAnswer",
  "cache_time": 0,
  "alert": false,
  "has_url": false,
  "native_ui": true,
  "message": "👍 Now I will speak English"
}
```

🆕 **Yangi maydon:** `"message"` — Telegram'ning native toast notification matni. Foydalanuvchining ekranida qisqa muddatga ko'rinadi. (Avval `change_lang` callback'da bu maydon **bo'lmagan** edi.)

### Bot reaksiyasi — **eski xabar (`577488`) edit qilindi**

- `is_edit`: `true`
- Bot **bir xil msg_id'ni** qayta ishlatdi (lang menyusi → asosiy menyu, English'da)
- Yangi xabar yuborilmadi

### English matni

```
This bot will help you create a quiz with a series of multiple choice questions.
```

| | O'zbek | English |
|---|---|---|
| Belgilar soni | 72 | 80 |
| Bold entities | 2 | 2 |
| Bold #1 | `test savollari` (offset 24, len 14) | `create a quiz` (offset 23, len 13) |
| Bold #2 | `test tuzishga` (offset 45, len 13) | `multiple choice questions` (offset 54, len 25) |

**Diqqat:** Entity offsetlari va matnlari **butunlay farq qiladi** — kontekstga (mazmuniga) qarab. Avtomatlashtirilgan kod entity offsetlariga **tayanmasligi** kerak.

### English tugmalari

| qator | matn | callback_data |
|---|---|---|
| 0 | **Create New Quiz** | `{"a":"create_quiz"}` |
| 1 | **View My Quizzes** | `{"a":"view_quizzes"}` |
| 2 | **Language: English** | `{"a":"change_lang"}` |

📌 **Callback'lar O'zbek bilan aynan bir xil!** Faqat ko'rinadigan matn o'zgargan.

---

## 2. English til menyusi (`Language: English` tugmasini bosish)

### Bot reaksiyasi — yana **bir xil msg_id'ni edit qildi**

- `is_edit`: `true`
- Eski msg `577488` qayta ishlatildi

### Menyu matni

```
Choose your language:
```

(O'zbek varianti: `Tilingizni tanlang:`)

### Tugmalar — **bir xil 18 ta til**

Til kodlari aynan bir xil:
`en, ar, ca, nl, fr, de, id, it, ko, ms, fa, pl, pt-br, ru, es, tr, uk, uz`

Faqat ba'zi tugmalar **nomi** o'zgargan (lokal nomda ko'rsatiladi):
- `pt-br`: "Português (Brasil)" — har ikki tilda bir xil
- `ko`: "한국어" — bir xil (chunki o'z tilida yozilgan)

Demak til menyusi **universal** — qaysi tilda bo'lsangiz ham, **boshqa tilning o'z nomi** ko'rinadi.

---

## 3. O'zbekka qaytish (`{"a":"select_lang","l":"uz"}`)

### Callback javobi

```json
{
  "_": "types.messages.BotCallbackAnswer",
  "cache_time": 0,
  "alert": false,
  "has_url": false,
  "native_ui": true,
  "message": "👍 Endi men oʻzbek tilida gapiraman"
}
```

### Bot reaksiyasi

- Yana `577488` msg edit qilindi
- Matn O'zbekka qaytdi: "Bu bot sizga bir nechta test savollari bilan test tuzishga yordam beradi."
- 3 ta asosiy tugma (Yangi test tuzish, Testlarimni koʻrish, Til: Oʻzbek)

✅ Avval `/start` orqali yangi xabar (`577492`) yaratilgan bo'lsa-da, til o'zgartirish **eski lang menyusi xabari** (`577488`) ustida ishlaydi.

---

## 4. Production uchun muhim xulosalar

### ✅ Yaxshi yangiliklar

1. **Callback ID'lar tildan mustaqil** — kodimiz har qanday tilda ishlaydi
2. **Til o'zgartirish idempotent** — har safar bir xil natija
3. **Edit-in-place pattern** — bot menyu xabarini qayta yaratmasdan edit qiladi, bu chat tarixini toza saqlaydi
4. **`message` maydoni callback javobida** — foydalanuvchiga real-time feedback berish uchun foydali (lekin avtomatlashtirishda ahamiyatli emas)

### ⚠️ Ehtiyot bo'lish kerak bo'lgan joylar

1. **Tugma matni — lokalizatsiya** — agar matn bo'yicha qidirayotgan bo'lsangiz (`btn.text == "Create New Quiz"`), kodingiz boshqa tilda **buziladi**. **Faqat `callback_data` orqali izlash kerak.**

2. **Entity offsetlari farq qiladi** — agar matnda bold/italic qismni qidirayotgan bo'lsangiz, har xil tilda offset boshqacha. Buni hisoblang.

3. **Xabar uzunligi farq qiladi** — Telegram'da xabar 4096 belgidan oshmasligi kerak. Agar O'zbekda matnimiz 4000 belgi bo'lsa, ingliz tilida 4200 bo'lib limit oshib ketishi mumkin.

4. **`message` matni mavjudligi turlicha:**
   - `change_lang` callback'ida `message` yo'q (faqat menyu chiqaradi)
   - `select_lang` callback'ida `message` bor ("Now I will speak English")
   - Bu inconsistent — har callback'ni alohida tekshirib o'tish kerak

### 🛡 Production'da tavsiya etiladigan **best practice**lar

```python
# ❌ Yomon: tugma matni bo'yicha
if btn.text == "Create New Quiz":
    await msg.click(btn.text)

# ✅ Yaxshi: callback_data bo'yicha
if btn.callback_data == '{"a":"create_quiz"}':
    await msg.click(btn.callback_data)

# ✅ Eng yaxshi: action ID'ni JSON'dan oling
data = json.loads(btn.callback_data) if btn.callback_data else {}
if data.get("a") == "create_quiz":
    ...
```

### 🔒 Tilni "pin" qilish strategiyasi

Production'da avtomatlashtirish boshlanishidan oldin:

```python
async def ensure_uzbek(client):
    """Bot tilini o'zbekka o'rnatish (yoki tasdiqlash)."""
    # 1. /start yuborib joriy holatni olish
    await client.send_message(QUIZBOT_ID, "/start")
    msg = await get_latest_bot_message(client)
    
    # 2. Til tugmasi matnini tekshirish — callback bir xil, matn farq qiladi
    lang_btn = find_button_by_callback(msg, '{"a":"change_lang"}')
    if "Oʻzbek" not in lang_btn.text and "O'zbek" not in lang_btn.text:
        # Boshqa tilda — Til menyusiga o'tib O'zbekka o'tkazish
        await client.request_callback_answer(QUIZBOT_ID, msg.id, b'{"a":"change_lang"}')
        # ... O'zbekni tanlash
```

Yoki sodda yondashuv: har safar `select_lang,l:uz` callback'ni jo'natish (boshqa tilda bo'lsa ham, lang menyusi orqali o'tib bo'lmaydi — to'g'ridan to'g'ri jo'natilsa ham ishlamasligi mumkin, bu sinashga arzir).

---

## 5. Hozir tildalik holati

Bot **O'zbek**ka qaytarildi (foydalanuvchi ishlari uzilmasligi uchun). msg `577488` hozir asosiy menyu sifatida, msg `577492` ham asosiy menyu (lekin avval `/start` orqali kelgan). Ikkalasi ham faol holatda — keyingi tugma bosishlarda buni hisobga olish kerak.

---

## 6. Tavsiya — keyingi qadam

Endi `Yangi test tuzish` tugmasini bosib **quiz yaratish oqimini** o'rganishni boshlashimiz mumkin. Yoki `Testlarimni koʻrish` bilan mavjud quiz'larni ko'rib chiqamiz.
