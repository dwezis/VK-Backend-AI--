import os
from dotenv import load_dotenv

load_dotenv()

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

GIGACHAT_API_KEY = os.getenv("GIGACHAT_API_KEY")

GOOGLE_SHEETS_CREDENTIALS_FILE = os.getenv("GOOGLE_SHEETS_CREDENTIALS_FILE", "credentials.json")
GOOGLE_SHEETS_SPREADSHEET_ID = os.getenv("GOOGLE_SHEETS_SPREADSHEET_ID")

TESSERACT_CMD = os.getenv("TESSERACT_CMD")

MAX_FILE_SIZE = 20 * 1024 * 1024
SUPPORTED_FORMATS = ['.pdf', '.docx', '.txt', '.md', '.png', '.jpg', '.jpeg']

GIGACHAT_MODEL = "GigaChat"
SUMMARY_MAX_TOKENS = 200
KEYWORDS_COUNT = 10
GIGACHAT_VERIFY_SSL = os.getenv("GIGACHAT_VERIFY_SSL", "True").lower() == "true"

