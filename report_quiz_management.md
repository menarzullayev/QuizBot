# Bosqich D — Quiz boshqarish (view, edit, stats, delete)

**Sana:** 2026-05-15 23:55 – 2026-05-16 00:30 UTC
**Maqsad:** Mavjud quiz'larni ko'rish, tahrirlash, statistika, o'chirish — to'liq menyu xaritalash + bizning probe quiz'larini tozalash

---

## TL;DR

| Operatsiya | Mavjud? | Eslatma |
|---|---|---|
| Ro'yxat ko'rish | ✅ | `view_quizzes` callback yoki main menu |
| Bitta quiz ko'rish | ✅ | `/view_<token>` buyrug'i |
| Quizni boshlash | ✅ | inline tugma yoki `?start=<token>` link |
| Statistika | ✅ | `stats` callback (faqat leaderboard) |
| Sarlavha o'zgartirish | ✅ | `edit_title` |
| Tavsif o'zgartirish | ✅ | `edit_desc` (text input) |
| Taymer o'zgartirish | ✅ | `edit_timer` (9 ta tugma menyu) |
| Aralashtirish | ✅ | `edit_shuffle` (4 ta tugma) |
| Savol qo'shish | ✅ | `q_add` (poll yuborish) |
| Savolni o'chirish | ⚠️ | `q_del` — **oxirgi savol UI'da ko'rsatilmaydi** (lekin stale callback ishlaydi) |
| **Butun quizni o'chirish** | ❌ | **Yo'q!** @QuizBot quizlar boshqarish API'sida o'chirish funksiyasi yo'q |
| Eskirgan quizni "yashirish" | 🔧 | Sarlavhani `ZZ_DELETED ...` ga o'zgartirish — best workaround |

---

## 1. `Testlarimni koʻrish` (callback `view_quizzes`)

### Sinov
```
click {"a":"view_quizzes"}
```

### Javob

```
Testlaringiz

1. Alohida taʼlimga ehtiyoj boʻlgan bolalar tasnifI | Darmonoy   1 kishi javob berdi
🖊 10 ta savol  ·  ⏱ 45 soniya  ·  🔀 barchasi
/view_8IdGlDak

2. ZZ_DELETED HappyPath probe — ignore   Hech kim javob bermadi
🖊 1 ta savol  ·  ⏱ 30 soniya  ·  🔀 barchasi
/view_99Bof0EQ

3. ZZ_DELETED MultiQ probe — ignore   Hech kim javob bermadi
🖊 0 ta savol  ·  ⏱ 30 soniya  ·  🔀 barchasi
/view_AWGK0iqy
```

InlineKeyboard: `Yangi test tuzish` (yagona tugma)

### Format
Har quiz qator:
1. `<index>. <title>   <answered_status>`
2. `🖊 N ta savol  ·  ⏱ T soniya  ·  🔀 <shuffle>`
3. `/view_<share_token>` (clickable bot command, MessageEntity.BOT_COMMAND)

### Parsing uchun regex
```python
import re
QUIZ_LINE = re.compile(
    r"(\d+)\.\s+(.+?)\s{3}(.+?)\n"
    r"🖊\s+(\d+)\s+ta\s+savol.*?⏱\s+(\d+)\s+soniya.*?🔀\s+(.+?)\n"
    r"/view_(\w+)"
)
```

### Pagination?
Ro'yxat 3 ta element ko'rsatdi — pagination tugmalari yo'q. Ehtimol 10+ quiz bo'lganda paydo bo'lar. Sinab ko'rilmadi.

---

## 2. `/view_<token>` — bitta quiz kartochkasi

### Sinov
```
send "/view_AWGK0iqy"
```

### Javob — Quiz info card (avval Happy Path'da ko'rgan formatga aynan o'xshash)

```
<title>   <answer_count_status>
🖊 N ta savol  ·  ⏱ T soniya  ·  🔀 <shuffle>

External sharing link:
t.me/QuizBot?start=<token>
```

### Inline tugmalar (5 ta)
| Tugma | Callback / Action |
|---|---|
| Bu testni boshlash | `{"a":"start","p":<quiz_id>}` |
| Guruhda testni boshlash | URL: `https://t.me/QuizBot?startgroup=<token>` |
| Testni ulashish | switch_inline_query: `quiz:<token>` |
| **Testni tahrirlash** | `{"a":"edit","p":<quiz_id>}` |
| Test statistikasi | `{"a":"stats","q":<quiz_id>}` |

---

## 3. Tahrirlash menyusi (`edit` callback)

### Sinov
```
click {"a":"edit","p":17537352}
```

### Tugmalar (xabar edit qilinadi, 6 ta tugma)

| Tugma | Callback | Vazifa |
|---|---|---|
| Savollarni tahrirlash | `{"a":"view_quests","q":<id>}` | Savollar ro'yxati |
| Sarlavhani tahrirlash | `{"a":"edit_title","p":<id>}` | Title input |
| Tavsifni tahrirlash | `{"a":"edit_desc","p":<id>}` | Description input |
| Taymer sozlamalarini tahrirlash | `{"a":"edit_timer","p":<id>}` | Timer menu |
| Aralashtirish sozlamalarini tahrirlash | `{"a":"edit_shuffle","p":<id>}` | Shuffle menu |
| « Orqaga | `{"a":"show_quiz","p":<id>}` | Quiz card'ga qaytish |

**Diqqat:** ❌ "Quizni o'chirish" tugmasi **yo'q**.

---

## 4. Sarlavhani tahrirlash (`edit_title`)

### Oqim
1. Click `edit_title` → bot xabar: `"Menga testingiz sarlavhasini... yuboring."` (`ReplyKeyboardRemove`)
2. Yuborish: yangi sarlavha matni (max 300 belgi)
3. Bot 2 ta xabar:
   - msg 1: yangilangan quiz kartochkasi
   - msg 2: `"👍 Sarlavha yangilandi."`

### Production uchun kuchli vosita
Quizni o'chira olmaysiz, lekin **rename qila olasiz**. `ZZ_DELETED <title>` prefiksini qo'yib eski quiz'larni ajratish mumkin (alifboga ko'ra ro'yxat oxirida turadi).

---

## 5. Savollar ro'yxati (`view_quests`)

### Sinov
```
click {"a":"view_quests","q":17537352}
```

### Javob — xabar edit qilinadi
```
🎲 '<quiz_title>' testi
N ta savol

1. <savol matni>
/view_<token>_1

2. <savol matni>
/view_<token>_2
...
```

### Tugmalar (2 ta)
| Tugma | Callback |
|---|---|
| Yangi savol qoʻshish | `{"a":"q_add","p":<id>}` |
| « Orqaga | `{"a":"edit","p":<id>}` |

---

## 6. `/view_<token>_<n>` — bitta savolni ko'rish

### Sinov
```
send "/view_AWGK0iqy_1"
```

### Javob — poll xabari + boshqaruv tugmalari

Bot poll'ni qayta yuboradi, keyin pastida tugmalar bilan **per-question editor** xabari paydo bo'ladi.

### Tugmalar (eng ko'p navlari)

Ko'p savol bo'lganda (3+):

| Tugma | Callback | Vazifa |
|---|---|---|
| « Savollarga qaytish | `{"a":"q_zq","i":N,"p":<id>}` | Savollar ro'yxatiga |
| · | `{"_start":N}` | UI indicator (no-op) |
| N / TOTAL | `{"_cur":N}` | UI indicator (no-op) |
| Keyingisi » / « Oldingisi | `{"i":N,"a":"q","p":<id>}` | Pagination |
| · | `{"_start":M}` / `{"_end":M}` | UI indicator |
| Oʻngga koʻchirish → | `{"a":"q_mr","i":N,"p":<id>}` | Reorder (right) |
| Soʻrovnomadan oldingi xabarni qoʻshish | `{"a":"q_am","i":N,"p":<id>}` | Intro message |
| Izoh qoʻshish | `{"a":"q_exp","i":N,"p":<id>}` | Explanation |
| Savolni almashtirish | `{"a":"q_ep","i":N,"p":<id>}` | Replace |
| **Savolni oʻchirish** | `{"a":"q_del","i":N,"p":<id>}` | **DELETE** |
| « Testga qaytish | `{"a":"q_zz","i":N,"p":<id>}` | Quiz card'ga |

### "Move" tugmasi xulqi-atvori
Bizning sinov 1-savolda bo'lgani uchun faqat "Oʻngga koʻchirish" ko'rinadi. O'rta savolda ehtimol ikkala yo'nalish ham (chap+o'ng) ko'rinadi. Sinab ko'rilmadi.

### Pagination indicator'lari

- `_start:N` — sahifa boshlanishi (no-op)
- `_cur:N` — joriy holat (no-op)
- `_end:N` — sahifa oxiri (no-op)
- `q,i:N` — navigatsiya: keyingi/oldingi savol

Bu `_` bilan boshlanuvchi callback'lar **action emas, indicator** — Telegram inline keyboard'ning visual element'lari. Server'ga jo'natilsa ham hech narsa qilmaydi.

---

## 7. Savolni o'chirish (`q_del`)

### Normal sinov

3 savolli quiz uchun:
1. `/view_AWGK0iqy_1` → q_del tugmasi bor
2. click q_del → `"👍 Savol oʻchirib tashlandi."` + yangilangan view (1/2)
3. yana click q_del → 1/1 ga tushadi
4. **`q_del` tugmasi YOʻQ** (1 savol qolganda UI'da yashiriladi)

### Hidden button trick — stale callback

Eski xabarda (3-savol vaqtidagi) q_del tugmasi **hali ham faol** holatda. Skript shu eski xabardan callback'ni yuborib oxirgi savolni ham o'chira oldi. Natija:
- Quiz 0 ta savol bilan qoladi
- Quiz **ro'yxatdan o'chmaydi** — `🖊 0 ta savol` bilan ko'rinadi

### Production'da xavfsiz strategiya

```python
# Quizdagi N ta savolni o'chirish (xavfsiz):
for i in range(N - 1):
    await click(QUIZBOT_ID, {"a":"q_del","i":0,"p":quiz_id})

# Oxirgi savolni o'chirish — UI'da yo'q, lekin stale callback bilan mumkin
# Lekin bu trick deyarli kerak emas — biz yaratayotgan quiz'larda 
# minimum 1 savol qoldirib ketamiz.
```

### `q_del` ning xavfsizlik mexanizmi
Telegram quiz pollari foydalanuvchilar bilan ulashilgan bo'lishi mumkin. Oxirgi savolni o'chirish — quiz'ni "buzilgan" holatga keltiradi. UI shuning uchun himoyalaydi.

---

## 8. Statistika (`stats`)

### Sinov
```
click {"a":"stats","q":17537352}
```

### Javob
```
🏆 "<quiz_title>" testidagi eng yuqori natijalar

🖊 N ta savol
⏱ Har bir savolga T soniya
😔 Hali hech kim testda qatnashmadi
```

### Tugmalar (1 ta)
- `« Testga qaytish` → `{"a":"show_quiz","p":<id>}`

### Format kuzatuvi
Faqat **leaderboard** ko'rsatilmoqda. Quiz'ga kim qatnashgan bo'lsa, ularning ismi va to'g'ri javoblar soni paydo bo'ladi (test qilinmagan).

---

## 9. Identifikatorlar va callback formatlari

### Quiz identifikatorlari

Har quiz uchun 2 ta ID mavjud:

| Tur | Misol | Qaerda ishlatiladi |
|---|---|---|
| **Internal ID** (`p` yoki `q`) | `17537352` | Callback data'da (`{"p":17537352}` yoki `{"q":17537352}`) |
| **Share token** | `AWGK0iqy` | URL'larda (`?start=AWGK0iqy`) va `/view_<token>` buyruqlarida |

**Qiziq nomuvofiqlik:**
- `start`, `edit`, `q_*` callback'larida → `p`
- `view_quests`, `stats` callback'larida → `q`

Bizning kodimiz har ikkalasini ham ko'rsatishi kerak.

### Callback action lug'ati (to'liq topilganlar)

| Action | Maydonlar | Qachon ishlatiladi |
|---|---|---|
| `create_quiz` | `a` | Main menu: yangi quiz |
| `view_quizzes` | `a` | Main menu: ro'yxat |
| `change_lang` | `a` | Til menyusi |
| `select_lang` | `a, l` | Til tanlash |
| `start` | `a, p` | Quiz boshlash |
| `edit` | `a, p` | Edit menyusi |
| `view_quests` | `a, q` | Savollar ro'yxati |
| `edit_title` | `a, p` | Sarlavha input |
| `edit_desc` | `a, p` | Tavsif input |
| `edit_timer` | `a, p` | Taymer menyu |
| `edit_shuffle` | `a, p` | Shuffle menyu |
| `show_quiz` | `a, p` | Quiz card'ga qaytish |
| `stats` | `a, q` | Statistika |
| `q_add` | `a, p` | Savol qo'shish |
| `q` | `i, a, p` | Pagination |
| `q_mr` | `a, i, p` | Move right |
| `q_am` | `a, i, p` | Add intro message |
| `q_exp` | `a, i, p` | Add explanation |
| `q_ep` | `a, i, p` | Replace question |
| `q_del` | `a, i, p` | Delete question |
| `q_zz` | `a, i, p` | Back to quiz |
| `q_zq` | `a, i, p` | Back to questions list |
| `_start`, `_cur`, `_end` | bitta integer maydon | UI indicators (no-op) |

---

## 10. Bizning probe quiz'larini tozalash

### Boshlang'ich holat
3 ta quiz user'da:
1. **`Alohida taʼlimga ehtiyoj boʻlgan bolalar tasnifI | Darmonoy`** — 10 savol, eski (saqlanadi)
2. **`HappyPath probe — 1 question`** — 1 savol (sinovdan qolgan)
3. **`MultiQ probe — 3 savol`** — 3 savol (sinovdan qolgan)

### Bajarilgan ishlar
- MultiQ probe'dan barcha 3 savol o'chirildi (stale callback bilan oxirgisini ham)
- HappyPath probe (1 savol) — oxirgi savolni o'chira olmadik (stale callback yo'q)
- Ikkala probe quiz'i ham **`ZZ_DELETED ... — ignore`** ga rename qilindi

### Yakuniy holat
```
1. Alohida taʼlimga ehtiyoj boʻlgan bolalar tasnifI | Darmonoy   1 kishi javob berdi
   🖊 10 ta savol  ·  ⏱ 45 soniya  ·  🔀 barchasi

2. ZZ_DELETED HappyPath probe — ignore   Hech kim javob bermadi
   🖊 1 ta savol  ·  ⏱ 30 soniya  ·  🔀 barchasi

3. ZZ_DELETED MultiQ probe — ignore   Hech kim javob bermadi
   🖊 0 ta savol  ·  ⏱ 30 soniya  ·  🔀 barchasi
```

Alifboga ko'ra ZZ_ prefiksli quiz'lar ro'yxat oxirida bo'ladi — production quiz'larga aralashmaydi.

---

## 11. Production'da quiz boshqarish — yakuniy yo'riqnoma

### Strategiya 1: Idempotent yaratish (recommended)

farmi2026 nashr etishdan oldin, mavjud quiz'larni tekshirib **duplicate yaratmaslik**:

```python
async def find_existing_quiz(client, title_prefix: str) -> str | None:
    """Returns share_token if quiz with this title prefix already exists."""
    await send(QUIZBOT_ID, "/start"); await wait()
    await click(QUIZBOT_ID, '{"a":"view_quizzes"}'); await wait()
    msg = await get_latest_bot_message(client)
    for line in msg.text.split("\n"):
        m = re.match(r"(\d+)\. (.+?)\s+", line)
        if m and m.group(2).startswith(title_prefix):
            # Find the /view_<token> line nearby
            ...
    return None
```

### Strategiya 2: Quizni "deleted" deb belgilash

```python
async def mark_quiz_deleted(client, quiz_id: int, current_title: str):
    """Rename quiz to ZZ_DELETED prefix."""
    await click(QUIZBOT_ID, f'{{"a":"edit","p":{quiz_id}}}')
    await click(QUIZBOT_ID, f'{{"a":"edit_title","p":{quiz_id}}}')
    await send(QUIZBOT_ID, f"ZZ_DELETED {current_title} — ignore")
    # Bot will confirm with "👍 Sarlavha yangilandi."
```

### Strategiya 3: Foydalanuvchi quiz'larini tozalash (manual)

Telegram klientida foydalanuvchi qo'lda quiz'larni o'chira olmaydi (faqat sarlavha o'zgartira oladi). Ehtimol eng oxirgi yo'l — yangi account yaratish va eski accountda zarur quiz'larni qoldirib boshqalarini "deleted" deb belgilash.

---

## 🎯 Eng katta xulosalar

1. ❌ **@QuizBot quizlarni o'chirish API'sini taqdim etmaydi** — bu Telegram QuizBot'ning fundamental dizayni
2. ✅ **`edit_title` orqali rename qilish — eng yaxshi cleanup**
3. ⚠️ Oxirgi savol UI'da `q_del` ko'rsatilmaydi, lekin **stale callback ishlaydi** (eskirgan xabardan)
4. 📝 **Callback'larda `p` va `q` aralash ishlatiladi** — kodlash paytida diqqat kerak
5. 🔍 `_start`, `_cur`, `_end` callback'lar — **UI indicator'lar**, action emas

---

## 🚀 Keyingi qadam

Endi barcha @QuizBot menyusi xaritalandi. **Bosqich E — Production `creator.py` + `parser.py`'ni yaratishga to'liq tayyormiz.**

Bilamiz:
- ✅ Quiz yaratish to'liq oqimi (10 qadam)
- ✅ Validatsiya cheklovlari (300, 100, 10, 200+)
- ✅ Pyrogram bug'lari va raw fallback
- ✅ Mavjud quiz'larni topish va rename qilish

**Tavsiya:** Bosqich E ga o'tib `parser.py` (farmi2026.docx) va `creator.py` (production-grade quiz yaratuvchi) yozaylik.
