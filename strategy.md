# Keyingi qadamlar strategiyasi

> **Falsafa:** har bir qadamda **bitta noaniq narsani** tekshirish va alohida hisobot yozish. Sinov uchun **eng oddiy** (1 savol, qisqa matn) bilan boshlash, keyin asta-sekin to'liq farmi2026 oqimiga o'tish.

> **Tasdiqlangan principlar:**
> - Faqat callback_data orqali ishlash (tugma matni — lokalizatsiya qilingan)
> - State tracking — har qadamdan keyin bot holatini saqlash
> - Raw TL fallback — Pyrogram bug'lari uchun
> - `/cancel` ham vositа hisoblanadi — kerak bo'lsa har doim ishlatamiz

---

## 🗺 Hozirgi xarita (bilamiz)

```
                    ┌──────────────┐
                    │   IDLE       │  (no quiz state)
                    └──────┬───────┘
                           │ /start, /help
                           ▼
                    ┌──────────────┐
                    │  MAIN MENU   │  inline: create_quiz | view_quizzes | change_lang
                    └──────┬───────┘
                           │ create_quiz   yoki   /newquiz
                           ▼
                    ┌──────────────┐
                    │ AWAIT TITLE  │  ReplyKeyboardRemove
                    └──────┬───────┘
                           │ text yuborish
                           ▼
                    ┌──────────────┐
                    │ AWAIT DESC   │  ReplyKeyboardRemove
                    └──────┬───────┘
                           │ text / /skip
                           ▼
                    ┌──────────────┐
                    │ AWAIT POLL   │  ReplyKeyboardMarkup{Savol tuzish, quiz=true}
                    └──────┬───────┘
                           │   ???
                           ▼
                       (NOMA'LUM)
```

---

## ❓ Hali noaniq nuqtalar

| # | Savol | Qanday tekshirish |
|---|---|---|
| Q1 | `send_poll(type='quiz')` chaqirsak bot nima qaytaradi? | Real send_poll → response capture |
| Q2 | 1 ta savoldan keyin nima bo'ladi (yana poll kutadimi, yoki /done kerak)? | 1 poll yuborib javobni o'qish |
| Q3 | `/done` qachon mumkin (1 savol kifoyami, kamida 2 kerakmi)? | Sinab ko'rish |
| Q4 | `/done` yuborganda qanday sozlamalar so'raladi (vaqt, shuffle, h.k.)? | Sinab ko'rish |
| Q5 | Yakuniy quiz linki qanday tarkibda keladi? | To'liq oqim |
| Q6 | `Testlarimni koʻrish` orqali mavjud quiz'larni qanday olamiz? | Klik test |
| Q7 | Ko'p savolli quizda 50 dan oshsa nima bo'ladi (Telegram limit)? | Keyingi bosqichda |
| Q8 | Quiz limit oshirilsa bot error berarmi yoki avtomatik to'xtatarmi? | Edge case test |
| Q9 | Quiz title 300 belgidan oshsa nima bo'ladi? | Edge case |
| Q10 | Option 100 belgidan oshsa nima bo'ladi? | Edge case |

---

## 🎯 Strategiya — 5 ta bosqich

### Bosqich A — **Happy path** (eng oddiy quiz)

**Maqsad:** Boshidan oxirigacha **bitta** test ishlab chiqarish — 1 ta savolli quiz. Har bot javobi alohida saqlanadi.

| Qadam | Yuborish | Kutish | Hisobot |
|---|---|---|---|
| A1 | klik `create_quiz` (allaqachon bor) | "sarlavha kut" | (allaqachon yozilgan) |
| A2 | "TestProbe — 1 question" (sarlavha) | "tavsif kut" | (allaqachon yozilgan) |
| A3 | `/skip` | "soʻrovnoma kut" + Savol tuzish | (allaqachon yozilgan) |
| **A4** | `send_poll(quiz, "1+1?", [2,3,4,5], correct=0, expl="...")` | **???** | `report_first_poll.md` |
| **A5** | `/done` | **???** | `report_done.md` |
| **A6** | (har bot so'rovi uchun klik / matn) | quiz nashr etilgunga qadar | `report_publish.md` |
| **A7** | Yakuniy link | matn formati: `t.me/QuizBot?start=...` | `report_quiz_link.md` |

**Natija:** birinchi **real nashr etilgan quiz** + nashr oqimining to'liq xaritasi.

**Hozirgi xom JSON fayllar:** A1-A3 uchun bor. Boshlash kerak: **A4 — birinchi haqiqiy quiz poll**.

---

### Bosqich B — **Multi-question quiz** (2-3 savol)

**Maqsad:** bir nechta savolli oqim ketma-ketligini aniqlash.

| Qadam | Yuborish | Kutish | Hisobot |
|---|---|---|---|
| B1 | 1-savol poll | "1 ta savol bor, keyingi yoki /done" | `report_after_poll.md` |
| B2 | 2-savol poll | "2 ta savol bor, keyingi yoki /done" | (qisqa qo'shimcha) |
| B3 | 3-savol poll | shu kabi | (qisqa qo'shimcha) |
| **B4** | `/undo` (oxirgi savolni o'chirish) | nima bo'ladi? | `report_undo_poll.md` |
| **B5** | `/done` (3 savol bilan) | publish oqimini ko'rish | (Bosqich A6'ga ulanadi) |

**Natija:** ko'p savolli oqim aniq tushunilgan + `/undo` xatti-harakati.

---

### Bosqich C — **Edge cases / xatolar**

**Maqsad:** xatolarni rejalashtirish, production'da o'zini tutishini bilish.

| Qadam | Sinov | Kutilgan natija |
|---|---|---|
| C1 | 0 savol bilan `/done` | bot xato yoki rad etadi |
| C2 | Question 350 belgi (300+) | Telegram yoki bot rad etadi |
| C3 | Option 150 belgi (100+) | rad etish |
| C4 | 11 ta option (10+) | rad etish |
| C5 | Anonim poll yuborish (`is_anonymous=True`) | bot rad etadi (avval ko'rgan eslatma) |
| C6 | Regular poll yuborish (`type='regular'`) | bot rad etadi |
| C7 | `/done` o'rtasida `/cancel` | quiz yo'qoladimi yoki saqlanadi? |
| C8 | Quiz creation paytida `/start` | nima bo'ladi (oldindan ko'rgan: yangi xabar) |
| C9 | 51 ta savol yuborish | Telegram chegarasiga yetadi (?) |

**Natija:** `report_edge_cases.md` — barcha edge case javoblari.

---

### Bosqich D — **Mavjud quiz'larni o'qish**

**Maqsad:** `Testlarimni koʻrish` orqali mavjud quiz'larni inventar qilish — duplicate'larni oldini olish uchun.

| Qadam | Sinov | Hisobot |
|---|---|---|
| D1 | klik `view_quizzes` | nimani qaytaradi (1 ta xabar yoki ko'p)? `report_view_quizzes.md` |
| D2 | `/view_<id>` linkini bosish (eski quiz) | bitta quiz tafsiloti |
| D3 | Bot quiz'larni qanday ko'rsatadi (paginate, ko'p xabar, link) | mexanizmni hujjatlash |

**Natija:** mavjud quiz'larni dasturda o'qish strategiyasi (duplicate detection uchun).

---

### Bosqich E — **Production hardening**

**Maqsad:** Bosqich A-D dan keyin ishlaydigan `creator.py` yozish.

Bunga kiradi:
1. **State machine** — `BotState` dataclass + transition kuzatuvi
2. **Rate limiting** — har bot interaktsiyadan keyin 1.5-2.5s random sleep
3. **FloodWait handling** — `tenacity` bilan retry
4. **Resume** — `output/creator_state.json` saqlash, restart'da davom etish
5. **Validation** — savol / option uzunligini avval tekshirish, ortiqcha bo'lsa kesish
6. **Batching** — 705 savolni 50 talikga bo'lish (Telegram quiz limiti)
7. **Logging** — har qadam log'i `output/creator_run_<timestamp>.log`'ga
8. **Dry-run rejimi** — terminal'da preview, bot'ga jo'natmasdan

**Natija:** `python -m quizbot.modules.quiz.application.creator run --batch-size 50` orqali farmi2026'ning 705 savolini avtomat nashr etish.

---

## 🚦 Tavsiya etilgan tartib

Bugun (yoki shu sessiyada) qila olishimiz:

### Variant 1: To'liq A bosqichi
Eng tezroq natija — 1 ta real quiz nashr etish. ~5-7 ta qadam (har biri alohida hisobot).

### Variant 2: Faqat A4 (birinchi poll)
Eng kritik noma'lum — bot poll'ni qabul qilarmi? Bitta send_poll, 1 ta hisobot. Keyin keyingi qadamni rejalashtiramiz.

### Variant 3: D bosqichni avval (mavjud quiz'larni o'qish)
`view_quizzes` interfeysi kelajakda kerak bo'ladi (duplicate detection). Hozir A oqimiga aralashmaydi.

### Variant 4: C bosqich (edge case'lar avval)
"Production'da nima sinishi mumkin"ni avvalroq bilish.

---

## 📊 Qaror matritsasi

| Variant | Vaqt | Risk | Bilim ortishi | Tavsiya |
|---|---|---|---|---|
| 1: To'liq A | 30-60 daqiqa | Past (eng oddiy quiz) | **Yuqori** | ⭐ asosiy |
| 2: Faqat A4 | 5 daqiqa | Past | O'rta | 🚀 tez ko'rish |
| 3: D avval | 15 daqiqa | Past | O'rta | 📦 yon yo'l |
| 4: C avval | 30+ daqiqa | Yuqori (xatolar) | O'rta | ⏳ keyinroq |

**Mening tavsiyam:** **Variant 2** — avval **A4** ni bajarib `send_poll` qanday ishlashini ko'ramiz. Bu eng kritik noma'lumlik. Natijaga qarab A5-A7 ni davom ettiramiz (Variant 1 ga aylanadi) yoki to'xtab muhokama qilamiz.

---

## 🔧 Sinov uchun tayyorgarlik

A4 uchun **bitta yangi step modi** kerak: `python -m quizbot.modules.probe.application.step send_poll ...`. Hozirgi `step.py` faqat text/click qila oladi. Buni qisqa qo'shamiz.

```bash
# Kelajakdagi foydalanish:
python -m quizbot.modules.probe.application.step send_poll '{"q":"1+1?","opts":["2","3","4","5"],"correct":0,"expl":"basic math"}'
```

Yoki sodda fayldan o'qish:
```bash
python -m quizbot.modules.probe.application.step send_poll data/test_poll.json
```

Bu o'zgartirish ~30 qator kod — tez qilamiz.

---

## ⚠ Eslatma — sinov xavfsizligi

- **Test quiz'lar real chiqadi va @QuizBot account'imda paydo bo'ladi.** Keyin qo'lda o'chirib bo'ladi (`Testlarimni koʻrish` orqali yoki har quiz uchun delete tugmasi orqali — keyin shuni ham aniqlaymiz).
- Sinov nomlari bilan belgilanadi: `"TestProbe — ..."` prefiksli — keyin osongina topiladi.
- Real farmi2026 nashri faqat Bosqich E dan keyin amalga oshiriladi.
