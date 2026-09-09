# Til menyusidan asosiy menyuga qaytish — hisobot

**Sana:** 2026-05-15 21:16:45 UTC
**Holat boshlanishi:** Til menyusi ko'rinmoqda (msg_id `577488` edit qilinib, 18 ta til tugmasi)
**Sinov:** `/start` yuborib menyudan chiqishga harakat qilish
**Manba JSON:** [output/step_send_start.json](output/step_send_start.json)

---

## TL;DR

✅ `/start` til menyusidan **chiqishni ta'minlaydi** — asosiy menyu qaytadi.

❌ **Lekin muammoli:** bot **yangi xabar** yuboradi va **eski til menyusi xabari faol holatda qoladi**. Bu suhbatda 2 ta faol inline-tugmali xabar paydo bo'ladi:

| msg_id | matn | tugmalar | holat |
|---|---|---|---|
| 577488 | "Tilingizni tanlang:" | 18 ta til | **hali ham bosilishi mumkin** |
| 577492 | "Bu bot sizga..." | 3 ta asosiy | yangi |

---

## 1. Bot reaksiyasi

| Xususiyat | Qiymat |
|---|---|
| **Yangi xabar?** | ✅ Ha (msg_id `577492`) |
| **Eski xabar (`577488`) edit qilindimi?** | ❌ Yo'q — o'sha holatida til menyusi sifatida qoldi |
| **`is_edit`** | `false` |
| **`reply_to_message_id`** | `null` |

## 2. Yangi xabar matni va tugmalari

```
Bu bot sizga bir nechta test savollari bilan test tuzishga yordam beradi.
```

| qator | tugma | callback |
|---|---|---|
| 0 | Yangi test tuzish | `{"a":"create_quiz"}` |
| 1 | Testlarimni koʻrish | `{"a":"view_quizzes"}` |
| 2 | Til: Oʻzbek | `{"a":"change_lang"}` |

Bu `/start` ning **standart javobi** — til menyusining mavjudligidan qat'i nazar `/start` har doim shu yangi xabarni yuboradi.

---

## 3. Production avtomatlashtirishda muammolar

### 🚨 Muammo 1: **Stale (eskirgan) tugmalar muammosi**

Til menyusi xabari (`577488`) hali ham **bosilishi mumkin** holatda. Foydalanuvchi yoki avtomat agar adashib uni bossa:
- Telegram callback'ni yuboradi
- Bot uni qabul qiladi va shu eskirgan menyuni qayta ishlatadi
- Asosiy menyu ham mavjud — ikkita holat o'rtasida noaniq

**Misol:** agar bizning kodimiz tugma matn bo'yicha (`Til: Oʻzbek`) qidirsa, u `577492`'da topadi. Lekin `English` izlash u yerda yo'q — `577488`'da bor. Shuning uchun stale menyuga bosadi.

### 🚨 Muammo 2: **`get_chat_history` natijalari ko'p tarmoqli**

Bizning `_find_button_in_history(scan_limit=20)` strategiyasi xronologik tartibda **yangidan eskigacha** skanerlaydi. Agar bir necha xabarda bir xil tugma bo'lsa (masalan, ikkita `/start` javobi har biri `{"a":"create_quiz"}` tutmasi bilan), faqat **eng yangisi** topiladi. Bu yaxshi va xavfsiz default, lekin:

- Til menyusining `select_lang` tugmalari faqat lang menyusida bo'ladi
- `create_quiz` tugmasi faqat asosiy menyuda bo'ladi
- Demak chaqirishlar to'g'ri ishlaydi, **agar** biz har doim eng yangi mos xabarni bosсsek

### 🚨 Muammo 3: **Suhbat tarixi xira**

User Telegram'da QuizBot chatini ochsa, eski `Tilingizni tanlang:` xabari hali ham ko'rinadi. Bu user UX'i uchun chalkash bo'lishi mumkin. Shaxsiy avtomatlashtirishda muammo emas, lekin guruh kontekstida (agar bot guruhda ishlatilsa) — muammo bo'lishi mumkin.

---

## 4. Production tavsiyalar

### Tavsiya 1: Har doim **eng yangi mos xabarni** topish

`_find_button_in_history` (newest-first) — to'g'ri yondashuv. **Saqlash kerak.**

### Tavsiya 2: Stale tugmalardan saqlanish — yo'l 1 (zaif): `delete_messages`

```python
# Klik qilingach, eski menyu xabarini o'chirish:
await client.delete_messages(QUIZBOT_ID, [stale_msg_id])
```

**Muammo:** user'lar @QuizBot xabarlarini o'zlari o'chira oladi, lekin Telegram'da boshqalardan kelgan xabarni o'chirish 48 soat ichida cheklangan. Va bot xabarini siz o'chirsangiz ham bot davom etadi.

### Tavsiya 3: Stale tugmalardan saqlanish — yo'l 2 (kuchli): **state tracking**

```python
@dataclass
class BotState:
    active_menu_msg_id: int | None = None  # eng oxirgi faol menyu xabari
    active_menu_kind: str | None = None    # "main", "lang", "quiz_list", ...
    in_quiz_creation: bool = False
    quiz_step: str | None = None           # "awaiting_title", "awaiting_desc", "awaiting_poll", ...
```

Bizning klik qilish kodi shu state'ni **yangilab borishi kerak**: har klik/send'dan keyin yangi state'ni belgilash, eskisini "consumed" deb belgilash.

### Tavsiya 4: **Idempotent callback'lardan foydalanish**

Aksariyat bot callback'lari **idempotent** — `{"a":"create_quiz"}` ni necha marta bossangiz ham, bir xil natija (yoki eshik "yana yangi quiz" xabari). Shuning uchun stale tugmani bosish odatda halokatli emas, lekin **kutilmagan state**ga olib kelishi mumkin.

### Tavsiya 5: **Foydalanuvchi yo'liga `/cancel` orqali boshqarish**

Production'da har bir avtomatlashtirilgan oqim boshlanishidan oldin:
```python
await client.send_message(QUIZBOT_ID, "/cancel")  # toza state
await client.send_message(QUIZBOT_ID, "/start")   # tushunarli boshlanish
```

So'ng asosiy menyu xabariga taʼsir qilish.

---

## 5. Boshqa "menyudan chiqish" usullari (sinab ko'rilmagan, lekin nazariy)

Quyidagilarni keyinroq sinab ko'rish mumkin:

| Buyruq/Harakat | Kutilgan ta'sir | Sinov holati |
|---|---|---|
| `/start` | Asosiy menyu yangi xabar sifatida | ✅ Tasdiqlandi |
| `/help` | Asosiy menyu (xuddi `/start`) | (avval tasdiqlandi) |
| `/cancel` | "Bekor qilish uchun hech narsa yo'q.." | (avval `/cancel` sinab ko'rilgan) |
| Boshqa til tugmasi bosish | Til o'zgaradi, til menyusi tugaydi, asosiy menyu chiqadi | Keyingi hisobotda |
| Arbitrary text yuborish | ??? | Sinab ko'rilmagan |
| `/quizzes` | ??? | Sinab ko'rilmagan |
| `/lang` | ??? | Sinab ko'rilmagan |

---

## 6. Xulosa

- **Asosiy savol:** Til menyusidan asosiy menyuga qaytish mumkinmi? — **Ha**, `/start` yuborib.
- **Lekin:** bu **toza chiqish** emas — eski menyu xabari fonda qoladi.
- **Production'da:** state tracking yoki `/cancel`+`/start` patterni yoki har klik'dan keyin eski menyuni delete qilish kerak.
