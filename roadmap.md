# Universal Quiz Maker — Roadmap

> **Yondashuv:** har bir bosqichda @QuizBot'dan **bitta** javobni olib, uni o'rganamiz va tasdiqdan keyin keyingi bosqichga o'tamiz. Hech qanday taxminlar yo'q — har bir transition o'z hisoboti bilan.

---

## ✅ Tugatilgan

### Phase 0 — Setup
- Python venv, requirements.txt, .env, .gitignore tayyorlandi
- `pyrogram==2.0.106` + `tgcrypto` + `python-docx` + `python-dotenv` + `rich` o'rnatildi

### Phase 1 — Auth
- `src/quizbot/config.py (sozlamalar, yo'llar); mijoz: src/quizbot/infrastructure/telegram.py` — settings loader, client factory
- `src/quizbot/modules/auth/application/auth.py` — interaktiv login (`python -m quizbot.modules.auth.application.auth interactive`)
- Telegram account ulangan: `@NarzullayevS` (id `1396503733`)
- `.session` fayl saqlangan (chmod 600)

### Phase 2 — Single-step probe framework
- `src/quizbot/modules/probe/application/step.py` — bitta payload yuborib, bot javobini to'liq strukturada saqlaydi
- Foydalanish: `python -m quizbot.modules.probe.application.step "<payload>"`
- Chiqish: `output/step_<slug>.json` (xabar matni, entities, klaviatura turi, inline/reply tugmalar, media, h.k.)

### Step 2.1 — `/start`
- Yuborildi, javob qabul qilindi va analiz qilindi
- **Natija:** [report.md](report.md)
- **Xulosa:** 3 ta inline tugma → `create_quiz`, `view_quizzes`, `change_lang` (JSON callback)

### Step 2.2 — `/help`
- Yuborildi
- **Natija:** [report_help.md](report_help.md)
- **Xulosa:** `/help` va `/start` **bir xil javob beradi** (msg_id va date'dan boshqa). Bot uchun ikkalasi ham "menyuni ko'rsat" buyrug'i.

### Step 2.3 — `Til: Oʻzbek` tugmasini bosish
- `{"a":"change_lang"}` callback bosildi
- **Natija:** [report_lang.md](report_lang.md)
- **Xulosa:** Bot **eski xabarni edit qildi** (yangisini yubormay), 18 ta til menyusini chiqardi. Har bir tugma `{"a":"select_lang","l":"<code>"}` callback bilan: `en, ar, ca, nl, fr, de, id, it, ko, ms, fa, pl, pt-br, ru, es, tr, uk, uz`.

### Step 2.4 — Til menyusidan asosiy menyuga qaytish (`/start`)
- Til menyusi holatida `/start` yuborildi
- **Natija:** [report_main_menu_recovery.md](report_main_menu_recovery.md)
- **Xulosa:** `/start` **yangi xabar yuboradi**, lekin eski til menyusi xabari **faol qoladi** (stale buttons muammosi). Production'da state tracking yoki `/cancel`+`/start` patterni kerak.

### Step 2.5 — Tilni o'zgartirish (English ↔ O'zbek)
- `English` → `Language: English` → til menyusi → `O'zbek` (3 ta klik)
- **Natija:** [report_lang_switch.md](report_lang_switch.md)
- **🎯 Asosiy topilma:** **Callback ID'lar (`a`, `l` qiymatlari) tildan mustaqil.** Faqat tugma matni va xabar matni lokalizatsiya qilingan. Production kod **faqat callback_data orqali** ishlasa, har qanday tilda buzilmaydi.
- Avval `change_lang` callback'da `message` maydoni bo'lmagan, lekin `select_lang` callback'da `message` maydoni bor: `"👍 Now I will speak English"` / `"👍 Endi men oʻzbek tilida gapiraman"`.

---

## ⏳ Keyingi qadamlar (foydalanuvchi tasdig'idan keyin)

### Step 2.10 — Bosqich D: Quiz boshqarish (view, edit, stats, delete)
- `view_quizzes`, `/view_<token>`, `/view_<token>_<N>`, `edit`, `edit_title`, `view_quests`, `q_del`, `stats` callback'lar to'liq xaritalandi
- **Natija:** [report_quiz_management.md](report_quiz_management.md)
- **🎯 Eng katta xulosa:** **@QuizBot quizlarni butunlay o'chirish API'sini taqdim etmaydi.** Faqat individual savollar o'chirilishi mumkin (oxirgi savol UI'da bloklangan, lekin stale callback bilan ishlaydi).
- **Workaround:** `edit_title` orqali `ZZ_DELETED ... — ignore` prefiksiga rename qilish — eskirgan quiz'larni alifboga ko'ra ro'yxat oxiriga itarish
- Callback ID'lar lug'ati: 20+ ta action turi to'liq topildi (`create_quiz`, `view_quizzes`, `edit`, `q_del`, `q_add`, h.k.)
- Pagination tugmalarining `_start/_cur/_end` callback'lari **UI indicator** (action emas)
- Probe quiz'larimiz tozalandi: `ZZ_DELETED HappyPath/MultiQ probe — ignore` deb rename qilindi

### Step 2.9 — Bosqich C: Edge case'lar
- 5 ta edge case sinov qilindi
- **Natija:** [report_edge_cases.md](report_edge_cases.md)
- **C1** Savol > 300 belgi → ❌ `PollQuestionInvalid` (server rad etadi)
- **C2** Option > 100 belgi → ❌ `MessageTooLong` (server rad etadi)
- **C3** 11+ option → ⚠️ Server qabul qiladi, lekin Pyrogram `MessageMediaUnsupported` (yangi TL turi)
- **C4** `is_anonymous=True` → ✅ Bot avtomat `False`'ga aylantiradi (silent override)
- **C5** Savol soni limiti → 🎯 **200+ qabul qilindi, limit topilmadi!** Eski "50 limit" doc noto'g'ri. Farmi2026 705 savoli **bitta quiz'ga sig'adi**, batching shart emas (lekin UX nuqtai nazaridan tavsiya etiladi).

### Step 2.8 — Bosqich B: Multi-question quiz + `/undo` tahlili
- 3 savolli quiz nashr etildi + `/undo` to'liq xulqi-atvor xaritalandi
- **Natija:** [report_multi_question.md](report_multi_question.md)
- 🔗 **Yangi quiz:** [`t.me/QuizBot?start=AWGK0iqy`](https://t.me/QuizBot?start=AWGK0iqy)
- 🐛 **Bug tuzatildi:** `step.py`'da handler `start()`'dan keyin ro'yxatga olinardi → pending update'lar yo'qolardi. Endi handler avval ro'yxatga olinadi, keyin queue drain qilinadi.
- **🎯 `/undo` to'liq history stack:** har bosqichni teskari qaytaradi — 3 savol → 2 → 1 → 0 → DESC → TITLE → IDLE. Production'da xatolikni tuzatish uchun foydali.
- **Userbot send_poll natijasi tasdiqlandi:** server `type=quiz` va `correct_option_id`'ni stripping qiladi (bot reposted poll `PollType.REGULAR` ko'rinadi). Vote majburiy.

### Step 2.7 — 🏆 To'liq Happy Path: 1 ta savolli quiz nashr etish
- Boshidan oxirigacha: `/cancel → /start → create_quiz → title → /skip → send_poll → vote_poll → /done → 30s → Barchasini aralashtirish → PUBLISHED`
- **Natija:** [report_happy_path.md](report_happy_path.md)
- 🔗 **Yakuniy link:** [`t.me/QuizBot?start=99Bof0EQ`](https://t.me/QuizBot?start=99Bof0EQ)
- **🎯 Eng katta kashfiyot:** Userbot **quiz turidagi poll yarata olmaydi** — server `correct_option_id`'ni stripping qiladi. @QuizBot bu cheklovni `vote_poll` orqali aylanib o'tadi: userbot oddiy poll yuboradi → bot uni qayta yuboradi → userbot o'z poll'iga ovoz beradi → bot uni quiz savoliga aylantiradi.
- **Vaqt tugmalari:** 9 ta (10s, 15s, 30s, 45s, 1m, 2m, 3m, 4m, 5m), "Vaqt yo'q" yo'q
- **Shuffle tugmalari:** 4 ta (Barchasini aralashtirish, Aralashtirilmasin, Faqat savollar, Faqat javoblar)
- **Quiz card tugmalari:** 5 ta (Boshlash, Guruhda, Ulashish, Tahrirlash, Statistika)
- ID'lar: `p=17537050` (internal), `quiz:99Bof0EQ` (share token)

### Step 2.6 — Quiz creation oqimi: `create_quiz → title → /skip → Savol tuzish?`
- To'liq oqim bosib o'tildi: klik `create_quiz`, sarlavha, `/skip` → `Savol tuzish` reply keyboard tugmasi paydo bo'ldi
- **Natija:** [report_savol_tuzish.md](report_savol_tuzish.md)
- **🎯 Asosiy topilmalar:**
  - `Savol tuzish` raw TL turi: `KeyboardButtonRequestPoll(text='Savol tuzish', quiz=True)`
  - **Pyrogram v2.0.106 bug'i:** bu tugma turini `None` deb qaytaradi
  - **Yechim:** `step.py`'ga **raw MTProto fallback** qo'shildi (`_raw_reply_keyboard()`)
  - Tugmani "bosish" — Telegram'ning native quiz UI'sini ochadi (faqat foydalanuvchi uchun)
  - **Userbot uchun:** `client.send_poll(type='quiz', ...)` to'g'ridan-to'g'ri ishlaydi, UI o'tkazib yuboriladi
  - `Savol tuzish` text sifatida yuborilsa, bot uni "savol uchun intro xabar" deb qabul qiladi
  - `/undo` — intro xabarni tashlaydi (savol darajasida orqaga qaytish)

### Step 2.9 — Birinchi savol (native quiz poll yuborish)
- `client.send_poll(type='quiz', ...)` ishlashini tekshirish
- Bot navbatdagi nima so'rashini topish
- `report_first_poll.md`

### Step 2.10 — Ikkinchi savol va `/done`
- `report_done.md`

### Step 2.11 — Vaqt chegarasi (reply keyboard tugmalari)
- Reply keyboard tugmalarining aniq matnini topish
- `report_time_limit.md`

### Step 2.12 — Shuffle / publish bosqichlari
- Boshqa publish-time sozlamalar mavjudligini tekshirish
- `report_publish.md`

### Step 2.13 — Yakuniy link va `/view_*` formati
- Nashr etilgan quiz linki qanday tuzilganini topish
- `report_final_link.md`

---

## 🎯 Phase 3+ (kelajakda)

### Phase 3 — Docx parser
- `farmi2026.docx` → `data/parsed_questions.json` (705 ta savol)

### Phase 4 — Universal quiz creator
- Topilgan FSM bo'yicha 705 ta savolni avtomat ravishda @QuizBot'ga yuborish
- Batching (15 ta quiz × ~50 savol)
- Rate limiting + resume

### Phase 5 — README + cleanup

---

## 📋 Qoidalar

1. **Taxminlar qilmaslik.** Har bir qadamda real javobni ko'rib, keyin o'tish.
2. **Bitta qadam — bitta hisobot.** Har bir transition o'z `.md` fayli bilan.
3. **Foydalanuvchi tasdig'isiz keyingi bosqichga o'tish yo'q.**
4. **Kichik commit'lar.** Har bir bosqichdan keyin (foydalanuvchi xohlasa) commit qilish.

---

## 📁 Loyiha tuzilmasi (joriy)

```
QuizBot/
├── .env                          (API_ID, API_HASH, PHONE, 2FA, gitignored)
├── .env.example
├── .gitignore
├── requirements.txt
├── roadmap.md                    ← bu fayl
├── report.md                     ← /start javobi
├── report_help.md                ← /help javobi
├── report_lang.md                ← Til menyusi (Til: Oʻzbek bosilgan)
├── report_main_menu_recovery.md  ← Til menyusidan /start orqali chiqish
├── report_lang_switch.md         ← Til o'zgartirish (en↔uz), production muammolar
├── report_savol_tuzish.md        ← create_quiz → title → /skip → Savol tuzish tugmasi
├── report_poll_api.md            ← Telegram Poll API barcha sozlamalari tushuntirilgan
├── strategy.md                   ← Keyingi qadamlar strategiyasi (A-E bosqichlar)
├── report_happy_path.md          ← 🏆 1 ta savolli quiz to'liq nashr etish
├── report_multi_question.md      ← 3 savolli quiz + /undo to'liq tahlili
├── report_edge_cases.md          ← Bosqich C — 5 ta edge case (C1-C5)
├── report_quiz_management.md     ← Bosqich D — view/edit/stats/delete to'liq xaritalash
├── farmi2026.docx                ← manba: 705 savol
├── result.json                   ← Telegram chat eksport (referans)
├── quizmaker.session             (gitignored, chmod 600)
├── .venv/
├── src/
│   ├── __init__.py
│   ├── common.py                 (client, settings, constants)
│   ├── auth.py                   (interaktiv login)
│   └── step.py                   (1-step probe)
├── output/
│   ├── step_start.json
│   ├── step_help.json
│   ├── step_click_a_change_lang.json
│   ├── step_send_start.json
│   ├── step_click_a_select_lang_l_en.json
│   ├── step_click_text_language_english.json
│   └── step_click_a_select_lang_l_uz.json
└── data/                          (bo'sh — parser keyinroq)
```
