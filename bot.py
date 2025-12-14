# Telegram бот для автоматической обработки документов и построения базы знаний.

import os
import tempfile
from pathlib import Path
from typing import Optional

from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

from config import (
    TELEGRAM_BOT_TOKEN, MAX_FILE_SIZE, SUPPORTED_FORMATS
)
from file_processor import FileProcessor
from ai_processor import AIProcessor
from sheets_manager import SheetsManager

file_processor = FileProcessor()
ai_processor = AIProcessor()
sheets_manager = SheetsManager()

try:
    sheets_manager.initialize_sheet()
except Exception as e:
    pass


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    welcome_message = """
👋 Привет! Я бот для построения базы знаний.

📄 Отправь мне документ (PDF, DOCX, TXT, MD или изображение), и я:
1. Извлеку текст из документа
2. Создам краткое резюме
3. Извлеку ключевые слова
4. Сохраню всё в Google Sheets

Просто отправь файл, и я начну обработку!
"""
    await update.message.reply_text(welcome_message)


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    help_text = """
📚 Справка по использованию бота:

1. Отправь документ одним из поддерживаемых форматов:
   • PDF (.pdf)
   • Word (.docx)
   • Текст (.txt, .md)
   • Изображения (.png, .jpg, .jpeg) - с поддержкой OCR

2. Бот автоматически:
   • Извлечёт текст
   • Создаст резюме (3-7 предложений)
   • Найдёт ключевые слова (5-10)
   • Сохранит результаты в Google Sheets

3. Максимальный размер файла: 20 МБ

Команды:
/start - Начать работу
/help - Показать эту справку
"""
    await update.message.reply_text(help_text)


async def handle_document(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Обработчик документов: валидация, извлечение текста, создание резюме и сохранение в Google Sheets.
    Процесс: проверка размера/формата → скачивание → извлечение текста → AI-анализ → сохранение.
    """
    document = update.message.document
    
    if not document:
        await update.message.reply_text("❌ Не удалось получить информацию о файле.")
        return
    
    file_name = document.file_name
    file_size = document.file_size
    file_id = document.file_id
    
    if file_size and file_size > MAX_FILE_SIZE:
        await update.message.reply_text(
            f"❌ Файл слишком большой. Максимальный размер: {MAX_FILE_SIZE / 1024 / 1024:.1f} МБ"
        )
        return
    
    file_ext = Path(file_name).suffix.lower() if file_name else ""
    if file_ext not in SUPPORTED_FORMATS:
        await update.message.reply_text(
            f"❌ Неподдерживаемый формат файла. Поддерживаются: {', '.join(SUPPORTED_FORMATS)}"
        )
        return
    
    processing_msg = await update.message.reply_text(
        f"⏳ Обрабатываю файл: {file_name}\n"
        "Это может занять некоторое время..."
    )
    
    try:
        file = await context.bot.get_file(file_id)
        
        # Скачивание файла во временную директорию
        with tempfile.TemporaryDirectory() as temp_dir:
            file_path = os.path.join(temp_dir, file_name)
            await file.download_to_drive(file_path)
            
            await processing_msg.edit_text("📄 Извлекаю текст из документа...")
            text, error = file_processor.extract_text(file_path, file_ext)
            
            if error or not text:
                await processing_msg.edit_text(
                    f"❌ Ошибка при извлечении текста: {error or 'Текст не найден'}"
                )
                return
            
            language = file_processor.detect_language(text)
            
            await processing_msg.edit_text("🤖 Анализирую содержимое и создаю резюме...")
            summary, keywords, ai_error = ai_processor.summarize_and_extract_keywords(text, language)
            
            if ai_error or not summary:
                await processing_msg.edit_text(
                    f"❌ Ошибка при обработке: {ai_error or 'Не удалось создать резюме'}"
                )
                return
            
            await processing_msg.edit_text("💾 Сохраняю результаты в Google Sheets...")
            
            user = update.message.from_user
            uploader = f"{user.first_name or ''} {user.last_name or ''}".strip() or user.username or "Unknown"
            
            sheet_data = {
                'uploader': uploader,
                'file_name': file_name,
                'file_size': f"{file_size / 1024:.1f} KB" if file_size else "Unknown",
                'summary': summary,
                'keywords': keywords
            }
            
            sheet_error = sheets_manager.add_document(sheet_data)
            
            if sheet_error:
                await processing_msg.edit_text(
                    f"⚠️ Обработка завершена, но не удалось сохранить в таблицу:\n{sheet_error}\n\n"
                    f"📝 Резюме:\n{summary}\n\n"
                    f"🔑 Ключевые слова: {', '.join(keywords)}"
                )
            else:
                keywords_str = ', '.join(keywords[:5])
                if len(keywords) > 5:
                    keywords_str += f" (+{len(keywords) - 5} ещё)"
                
                success_message = (
                    f"✅ Документ успешно обработан и сохранён!\n\n"
                    f"📄 Файл: {file_name}\n"
                    f"📝 Резюме:\n{summary}\n\n"
                    f"🔑 Ключевые слова: {keywords_str}"
                )
                await processing_msg.edit_text(success_message)
                
    except Exception as e:
        await processing_msg.edit_text(
            f"❌ Произошла ошибка при обработке файла: {str(e)}"
        )


async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message.photo:
        photo = update.message.photo[-1]
        
        class PhotoDocument:
            def __init__(self, photo_obj):
                self.file_id = photo_obj.file_id
                self.file_name = f"photo_{photo_obj.file_id}.jpg"
                self.file_size = photo_obj.file_size
        
        update.message.document = PhotoDocument(photo)
        await handle_document(update, context)


def main():
    """
    Инициализация и запуск Telegram бота.
    Регистрирует обработчики команд и сообщений, затем запускает polling для получения обновлений.
    """
    if not TELEGRAM_BOT_TOKEN:
        raise ValueError("TELEGRAM_BOT_TOKEN is not set in environment variables")
    
    application = Application.builder().token(TELEGRAM_BOT_TOKEN).build()
    
    # Команды /start и /help, документы и фотографии
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(MessageHandler(filters.Document.ALL, handle_document))
    application.add_handler(MessageHandler(filters.PHOTO, handle_photo))
    
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == '__main__':
    main()

