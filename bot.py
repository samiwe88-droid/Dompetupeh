
import os
import re
import json
from datetime import datetime
from telegram import Update
from telegram.ext import (
    Application, CommandHandler,
    MessageHandler, ContextTypes, filters
)

TOKEN = os.getenv("BOT_TOKEN")
DATA_FILE = "transaksi.json"

def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r") as f:
            return json.load(f)
    return []

def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=2)

def parse_amount(text):
    match = re.search(r'(\d+(?:[.,]\d+)?)\s*(rb|ribu|k|jt|juta)?', text.lower())
    if not match:
        return None

    amount = float(match.group(1).replace(",", "."))
    unit = match.group(2)

    if unit in ("rb", "ribu", "k"):
        amount *= 1000
    elif unit in ("jt", "juta"):
        amount *= 1000000

    return int(amount)

def get_category(text):
    categories = {
        "Makanan": ["bakso", "nasi", "mie", "ayam", "sate", "makan"],
        "Minuman": ["kopi", "es", "teh", "jus", "minum"],
        "Transportasi": ["bensin", "parkir", "ojek", "grab", "gojek"],
        "Belanja": ["baju", "celana", "sepatu", "belanja"],
        "Tagihan": ["wifi", "listrik", "air", "pulsa"],
        "Hiburan": ["game", "bioskop", "nonton"]
    }

    for category, words in categories.items():
        if any(word in text.lower() for word in words):
            return category
    return "Lainnya"

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Halo! Aku Dompet Pintar 💰\n\n"
        "Kirim transaksi seperti:\n"
        "Beli bakso 15rb\n"
        "Bensin 30rb\n"
        "Dapat gaji 2jt\n\n"
        "/hariini - Rekap hari ini\n"
        "/bulanini - Rekap bulan ini\n"
        "/riwayat - Transaksi terakhir"
    )

async def record(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    amount = parse_amount(text)

    if amount is None or amount <= 0:
        await update.message.reply_text(
            "Nominal belum terbaca 😅\nContoh: Beli bakso 15rb"
        )
        return

    income = any(x in text.lower() for x in [
        "dapat", "gaji", "masuk", "terima", "pemasukan"
    ])

    data = load_data()
    item = {
        "user": update.effective_user.id,
        "nama": text,
        "jumlah": amount,
        "kategori": "Pemasukan" if income else get_category(text),
        "jenis": "Pemasukan" if income else "Pengeluaran",
        "tanggal": datetime.now().strftime("%Y-%m-%d")
    }
    data.append(item)
    save_data(data)

    await update.message.reply_text(
        "✅ Berhasil dicatat!\n\n"
        f"Transaksi: {text}\n"
        f"Jumlah: Rp{amount:,.0f}\n"
        f"Kategori: {item['kategori']}\n"
        f"Jenis: {item['jenis']}"
    )

async def today(update: Update, context: ContextTypes.DEFAULT_TYPE):
    data = load_data()
    uid = update.effective_user.id
    date = datetime.now().strftime("%Y-%m-%d")

    items = [x for x in data if x["user"] == uid and x["tanggal"] == date]
    total = sum(x["jumlah"] for x in items if x["jenis"] == "Pengeluaran")

    await update.message.reply_text(
        f"📊 Pengeluaran hari ini: Rp{total:,.0f}\n"
        f"Jumlah transaksi: {len(items)}"
    )

async def month(update: Update, context: ContextTypes.DEFAULT_TYPE):
    data = load_data()
    uid = update.effective_user.id
    current = datetime.now().strftime("%Y-%m")

    items = [
        x for x in data
        if x["user"] == uid and x["tanggal"].startswith(current)
    ]
    total = sum(x["jumlah"] for x in items if x["jenis"] == "Pengeluaran")

    await update.message.reply_text(
        f"📅 Pengeluaran bulan ini: Rp{total:,.0f}\n"
        f"Jumlah transaksi: {len(items)}"
    )

async def history(update: Update, context: ContextTypes.DEFAULT_TYPE):
    data = load_data()
    uid = update.effective_user.id
    items = [x for x in data if x["user"] == uid][-10:]

    if not items:
        await update.message.reply_text("Belum ada transaksi.")
        return

    result = "📋 10 Transaksi Terakhir:\n\n"
    for x in reversed(items):
        result += f"• {x['nama']} — Rp{x['jumlah']:,} ({x['kategori']})\n"

    await update.message.reply_text(result)

def main():
    if not TOKEN:
        raise ValueError("BOT_TOKEN belum diatur!")

    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("hariini", today))
    app.add_handler(CommandHandler("bulanini", month))
    app.add_handler(CommandHandler("riwayat", history))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, record))

    app.run_polling()

if __name__ == "__main__":
    main()
