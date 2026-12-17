from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import Application, CallbackQueryHandler, CommandHandler, ContextTypes

TOKEN = "9025511840:AAF6F6DooESezZpsrg9m7vfnEAe9fBmjz0c"

KITOBLAR = [
    {
        "id": 1,
        "nomi": "Alkimyogar",
        "muallif": "Paulo Koelo",
        "holat": "band",
        "qaytish_kuni": 3,
        "egasi_id": None,
        "navbat": [],
        "baho": 4.8,
        "sharhlar": [
            "Juda ta’sirli va motivasiya beradigan kitob!",
            "Bir nafasda o‘qib chiqdim.",
        ],
    },
    {
        "id": 2,
        "nomi": "O‘tkan kunlar",
        "muallif": "Abdulla Qodiriy",
        "holat": "bo‘sh",
        "qaytish_kuni": 0,
        "egasi_id": None,
        "navbat": [],
        "baho": 4.9,
        "sharhlar": [
            "O‘zbek adabiyotining durdonasi.",
        ],
    },
    {
        "id": 3,
        "nomi": "Atom odatlar",
        "muallif": "Jeyms Klir",
        "holat": "bo‘sh",
        "qaytish_kuni": 0,
        "egasi_id": None,
        "navbat": [],
        "baho": 4.7,
        "sharhlar": [
            "Kundalik odatlarni o‘zgartirish uchun eng zo‘r qo‘llanma.",
        ],
    },
]

# kitobxonlik reytingi: user_id -> {"ism": str, "soni": int}
KITOBXONLAR = {}


def kitob_matni(k: dict) -> str:
    if k["holat"] == "band":
        holat_qatori = f"Holati: band, {k['qaytish_kuni']} kunda qaytadi"
    else:
        holat_qatori = "Holati: bo‘sh (olib o‘qish mumkin)"

    sharh_soni = len(k["sharhlar"])
    return (
        f"«{k['nomi']}» — {k['muallif']}\n"
        f"{holat_qatori}\n"
        f"Baho: {k['baho']} ({sharh_soni} sharh)"
    )


def kitob_klaviaturasi(k: dict) -> InlineKeyboardMarkup:
    birinchi_tugma = (
        InlineKeyboardButton("Navbatga yozilish", callback_data=f"queue_{k['id']}")
        if k["holat"] == "band"
        else InlineKeyboardButton("Band qilish", callback_data=f"take_{k['id']}")
    )
    return InlineKeyboardMarkup([
        [
            birinchi_tugma,
            InlineKeyboardButton("Sharhlar", callback_data=f"rev_{k['id']}"),
        ]
    ])


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Kitob almashish klubi botiga xush kelibsiz!\n"
        "Buyruqlar:\n"
        "/qidir <nom yoki muallif> — masalan: /qidir Alkimyogar\n"
        "/kitoblarim — olgan va navbatdagi kitoblaringiz\n"
        "/qoshish <Nomi> - <Muallif> — yangi kitob qo‘shish\n"
        "/top — oyning eng faol kitobxonlari"
    )


async def qidir(update: Update, context: ContextTypes.DEFAULT_TYPE):
    sorov = " ".join(context.args).strip().lower()
    if not sorov:
        await update.message.reply_text("Kitob nomi yoki muallifini yozing. Masalan: /qidir Alkimyogar")
        return

    mos = [
        k for k in KITOBLAR
        if sorov in k["nomi"].lower() or sorov in k["muallif"].lower()
    ]

    if not mos:
        await update.message.reply_text(f"«{sorov}» bo‘yicha kitob topilmadi.")
        return

    for k in mos:
        await update.message.reply_text(
            kitob_matni(k),
            reply_markup=kitob_klaviaturasi(k),
        )


async def tugma_boshqar(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    uid = query.from_user.id
    ism = query.from_user.first_name or "Kitobxon"

    amal, k_id_str = query.data.split("_", 1)
    k_id = int(k_id_str)
    kitob = next((k for k in KITOBLAR if k["id"] == k_id), None)

    if not kitob:
        await query.edit_message_text("Kitob topilmadi.")
        return

    if amal == "queue":
        if uid in kitob["navbat"]:
            orin = kitob["navbat"].index(uid) + 1
            await query.message.reply_text(f"Siz allaqachon navbatdasiz ({orin}-o‘rin).")
            return
        kitob["navbat"].append(uid)
        orin = len(kitob["navbat"])
        await query.message.reply_text(
            f"Siz navbatda {orin}-o‘rindasiz. Kitob qaytganda xabar beramiz!"
        )
    elif amal == "take":
        if kitob["holat"] == "band":
            await query.edit_message_text(kitob_matni(kitob), reply_markup=kitob_klaviaturasi(kitob))
            return
        kitob["holat"] = "band"
        kitob["qaytish_kuni"] = 7
        kitob["egasi_id"] = uid

        KITOBXONLAR.setdefault(uid, {"ism": ism, "soni": 0})
        KITOBXONLAR[uid]["ism"] = ism
        KITOBXONLAR[uid]["soni"] += 1

        await query.edit_message_text(
            f"«{kitob['nomi']}» sizga band qilindi (7 kunga).\n"
            "Qaytarish muddatidan 2 kun oldin eslatamiz!"
        )

    elif amal == "rev":
        sharh_matn = "\n".join(f"• {s}" for s in kitob["sharhlar"]) or "Hali sharhlar yo‘q."
        await query.message.reply_text(
            f"«{kitob['nomi']}» sharhlari (baho {kitob['baho']}):\n{sharh_matn}"
        )


async def kitoblarim(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    olingan = [k for k in KITOBLAR if k["egasi_id"] == uid]
    navbatdagi = [k for k in KITOBLAR if uid in k["navbat"]]

    if not olingan and not navbatdagi:
        await update.message.reply_text("Sizda hozircha olingan yoki navbatdagi kitob yo‘q.")
        return

    qatorlar = []
    for k in olingan:
        qatorlar.append(f"📖 «{k['nomi']}» — {k['qaytish_kuni']} kun qoldi")
    for k in navbatdagi:
        orin = k["navbat"].index(uid) + 1
        qatorlar.append(f"⏳ «{k['nomi']}» — navbatda {orin}-o‘rin")

    await update.message.reply_text("\n".join(qatorlar))


async def qoshish(update: Update, context: ContextTypes.DEFAULT_TYPE):
    matn = " ".join(context.args).strip()
    if "-" not in matn:
        await update.message.reply_text("Format: /qoshish Kitob nomi - Muallif")
        return

    nomi, muallif = [q.strip() for q in matn.split("-", 1)]
    if not nomi or not muallif:
        await update.message.reply_text("Format: /qoshish Kitob nomi - Muallif")
        return

    yangi_id = max(k["id"] for k in KITOBLAR) + 1
    KITOBLAR.append({
        "id": yangi_id,
        "nomi": nomi,
        "muallif": muallif,
        "holat": "bo‘sh",
        "qaytish_kuni": 0,
        "egasi_id": None,
        "navbat": [],
        "baho": 5.0,
        "sharhlar": [],
    })
    await update.message.reply_text(f"Katalogga qo‘shildi: «{nomi}» — {muallif}")


async def top(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not KITOBXONLAR:
        await update.message.reply_text("Hali reyting bo‘sh. /qidir orqali kitob band qiling!")
        return
    saralangan = sorted(KITOBXONLAR.items(), key=lambda x: x[1]["soni"], reverse=True)[:10]
    qatorlar = [f"{i + 1}. {d['ism']} — {d['soni']} ta kitob" for i, (_, d) in enumerate(saralangan)]
    await update.message.reply_text("📚 Oyning eng faol kitobxonlari:\n" + "\n".join(qatorlar))


app = Application.builder().token(TOKEN).build()
app.add_handler(CommandHandler("start", start))
app.add_handler(CommandHandler("qidir", qidir))
app.add_handler(CommandHandler("kitoblarim", kitoblarim))
app.add_handler(CommandHandler("qoshish", qoshish))
app.add_handler(CommandHandler("top", top))
app.add_handler(CallbackQueryHandler(tugma_boshqar, pattern="^(queue|take|rev)_"))

print("Kitob almashish klubi boti ishga tushdi...")
app.run_polling()