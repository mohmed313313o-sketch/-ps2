import logging
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from rapidfuzz import process, fuzz

# تفعيل سجل الأخطاء
logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)

# البيانات الأساسية التي قدمتها
BOT_TOKEN = "8851698233:AAGPG_bEMdFjABeQrttb6ixJGJR_L4RV1bU"
CHANNELS = [-1004461363267, -1003924038588, -1004349393031]

# قاعدة البيانات المؤقتة لتخزين الملفات (اسم الملف: معرف الملف البرمجي)
# في التطبيقات الضخمة يفضل استخدام SQLite
files_database = {}

# دالة الترحيب
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("اهلا بك في بوت البحث الذكي! اكتب اسم اللعبة وسأبحث عنها في القنوات.")

# دالة سحب وتحديث الملفات من القنوات الخاصة تلقائياً
async def update_db(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("جاري فحص القنوات وتحديث قاعدة البيانات... انتظر لحظة.")
    count = 0
    
    for channel_id in CHANNELS:
        try:
            # جلب آخر 100 رسالة من كل قناة (يمكنك زيادة الرقم)
            async for message in context.bot.get_chat_history(chat_id=channel_id, limit=100):
                # التحقق إذا كانت الرسالة تحتوي على ملف (مستند، فيديو، صوت)
                file_name = None
                if message.document:
                    file_name = message.document.file_name
                elif message.caption:  # إذا كان الاسم مكتوب تحت نص أو صورة
                    file_name = message.caption
                
                if file_name:
                    # تخزين الاسم برابط الرسالة المباشر
                    link = f"https://t.me{str(channel_id).replace('-100', '')}/{message.message_id}"
                    files_database[file_name.lower()] = {
                        "name": file_name,
                        "link": link
                    }
                    count += 1
        except Exception as e:
            logging.error(f"خطأ في القناة {channel_id}: {e}")
            
    await update.message.reply_text(f"تم بنجاح! تم أرشفة {count} ملف من القنوات الخاصة.")

# محرك البحث الذكي (Fuzzy Search)
async def search_files(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_query = update.message.text.lower()
    
    if not files_database:
        await update.message.reply_text("⚠️ قاعدة البيانات فارغة. اطلب من المطور تفعيل أمر /update أولاً.")
        return

    # جلب جميع أسماء الألعاب المؤرشفة
    choices = list(files_database.keys())
    
    # البحث الذكي الشبيه بـ Google بنسبة تطابق مرنة
    results = process.extract(user_query, choices, scorer=fuzz.WRATIO, limit=3)
    
    # تصفية النتائج التي تزيد نسبة تشابهها عن 55%
    good_results = [res for res in results if res[1] > 55]
    
    if good_results:
        response_text = "🔍 **النتائج الأقرب لبحثك:**\n\n"
        for match, score, _ in good_results:
            game_data = files_database[match]
            response_text += f"🎮 **{game_data['name']}**\n📥 [اضغط هنا لتحميل الملف]({game_data['link']})\n\n"
        
        await update.message.reply_text(response_text, parse_mode="Markdown", disable_web_page_preview=True)
    else:
        await update.message.reply_text("❌ لم أجد لعبة بهذا الاسم، تأكد من كتابة الكلمات الأساسية بشكل صحيح.")

def main():
    # بناء البوت
    app = Application.builder().token(BOT_TOKEN).build()

    # الأوامر
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("update", update_db)) # أمر خاص بك لتحديث الملفات
    
    # استقبال نص البحث من المستخدم
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, search_files))

    # تشغيل البوت بنظام الاستماع المستمر
    print("البوت يعمل الآن...")
    app.run_polling()

if __name__ == '__main__':
    main()
