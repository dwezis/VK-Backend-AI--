# Извлечение текста из PDF, DOCX, TXT, MD

import os
from typing import Optional, Tuple
from pathlib import Path

try:
    import PyPDF2
except ImportError:
    PyPDF2 = None

try:
    from docx import Document
except ImportError:
    Document = None

try:
    import pytesseract
    from PIL import Image
    from pdf2image import convert_from_path
except ImportError:
    pytesseract = None
    Image = None
    convert_from_path = None


class FileProcessor:
    
    def __init__(self):
        from config import TESSERACT_CMD
        if pytesseract and TESSERACT_CMD:
            pytesseract.pytesseract.tesseract_cmd = TESSERACT_CMD
    
    def extract_text(self, file_path: str, file_type: str) -> Tuple[str, Optional[str]]:
        file_ext = Path(file_path).suffix.lower()
        
        try:
            if file_ext == '.pdf':
                return self._extract_from_pdf(file_path)
            elif file_ext == '.docx':
                return self._extract_from_docx(file_path)
            elif file_ext in ['.txt', '.md']:
                return self._extract_from_text(file_path)
            elif file_ext in ['.png', '.jpg', '.jpeg']:
                return self._extract_from_image(file_path)
            else:
                return "", f"Unsupported file format: {file_ext}"
        except Exception as e:
            return "", str(e)
    
    def _extract_from_pdf(self, file_path: str) -> Tuple[str, Optional[str]]:
        if PyPDF2 is None:
            return "", "PyPDF2 library is not installed"
        
        try:
            text = ""
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                for page in pdf_reader.pages:
                    text += page.extract_text() + "\n"
            
            if not text.strip() and pytesseract and convert_from_path:
                try:
                    images = convert_from_path(file_path)
                    text = ""
                    for image in images:
                        text += pytesseract.image_to_string(image) + "\n"
                except Exception as ocr_error:
                    pass
            
            return text.strip(), None
        except Exception as e:
            return "", f"Error reading PDF: {str(e)}"
    
    def _extract_from_docx(self, file_path: str) -> Tuple[str, Optional[str]]:
        if Document is None:
            return "", "python-docx library is not installed"
        
        try:
            doc = Document(file_path)
            text = "\n".join([paragraph.text for paragraph in doc.paragraphs])
            return text.strip(), None
        except Exception as e:
            return "", f"Error reading DOCX: {str(e)}"
    
    def _extract_from_text(self, file_path: str) -> Tuple[str, Optional[str]]:
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                text = file.read()
            return text.strip(), None
        except UnicodeDecodeError:
            try:
                with open(file_path, 'r', encoding='cp1251') as file:
                    text = file.read()
                return text.strip(), None
            except Exception as e:
                return "", f"Error reading text file: {str(e)}"
        except Exception as e:
            return "", f"Error reading text file: {str(e)}"
    
    def _extract_from_image(self, file_path: str) -> Tuple[str, Optional[str]]:
        if pytesseract is None or Image is None:
            return "", "OCR libraries (pytesseract, Pillow) are not installed"
        
        try:
            image = Image.open(file_path)
            text = pytesseract.image_to_string(image)
            return text.strip(), None
        except Exception as e:
            return "", f"Error performing OCR: {str(e)}"
    
    def detect_language(self, text: str) -> str:
        if not text:
            return "unknown"
        
        cyrillic_count = sum(1 for char in text if '\u0400' <= char <= '\u04FF')
        latin_count = sum(1 for char in text if char.isalpha() and ord(char) < 128)
        
        if cyrillic_count > latin_count:
            return "ru"
        elif latin_count > 0:
            return "en"
        else:
            return "unknown"

