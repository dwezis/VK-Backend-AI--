# Обработка текста с помощью GigaChat
# Класс AIProcessor:
# Аунтефикация
# Создание резюме
# Ключевые слова
# Обработка ответов от API и парсинг результатов

import requests
from typing import List, Tuple, Optional

from config import GIGACHAT_API_KEY, GIGACHAT_MODEL, SUMMARY_MAX_TOKENS, KEYWORDS_COUNT, GIGACHAT_VERIFY_SSL

# Класс для работы с GigaChat

class AIProcessor:
    
    def __init__(self):
        if not GIGACHAT_API_KEY:
            raise ValueError("GIGACHAT_API_KEY is not set in environment variables")
        
        # Сохранение конфигурации
        self.api_key = GIGACHAT_API_KEY
        self.model = GIGACHAT_MODEL
        self.auth_url = "https://ngw.devices.sberbank.ru:9443/api/v2/oauth"
        self.base_url = "https://gigachat.devices.sberbank.ru/api/v1"
        self.access_token = None
        self.verify_ssl = GIGACHAT_VERIFY_SSL
        
        self._authenticate()
    
    def _authenticate(self):
        try:
            import uuid
            import base64
            
            # Генерация уникального идентификатора запроса
            rq_uid = str(uuid.uuid4())
            
            # Проверка base64
            is_base64_key = False
            try:
                decoded = base64.b64decode(self.api_key).decode('utf-8')
                if ':' in decoded:
                    is_base64_key = True
            except Exception:
                pass
            
            if is_base64_key:
                auth_header_basic = f"Basic {self.api_key}"
                
                headers = {
                    "Authorization": auth_header_basic,
                    "RqUID": rq_uid,
                    "Content-Type": "application/x-www-form-urlencoded",
                    "User-Agent": "Python-requests/GigaChat-Bot",
                    "Accept": "application/json"
                }
                
                data = {
                    "scope": "GIGACHAT_API_PERS"
                }
                
                response = requests.post(self.auth_url, headers=headers, data=data, verify=self.verify_ssl, timeout=10)
            else:
                headers = {
                    "Authorization": f"Bearer {self.api_key}",
                    "RqUID": rq_uid,
                    "Content-Type": "application/x-www-form-urlencoded"
                }
                data = {
                    "scope": "GIGACHAT_API_PERS"
                }
                response = requests.post(self.auth_url, headers=headers, data=data, verify=self.verify_ssl, timeout=10)
            
            if response.status_code == 200:
                try:
                    result = response.json()
                    self.access_token = result.get("access_token")
                    if not self.access_token:
                        self.access_token = self.api_key
                except Exception as e:
                    self.access_token = self.api_key
            elif response.status_code == 401:
                self.access_token = self.api_key
            elif response.status_code == 403:
                self.access_token = self.api_key
            else:
                self.access_token = self.api_key
                
        except Exception as e:
            self.access_token = self.api_key
    
    def summarize_and_extract_keywords(self, text: str, language: str = "ru") -> Tuple[str, List[str], Optional[str]]:
        """
        Создает краткое резюме текста и извлекает ключевые слова.
        
        Args:
            text: Текст для обработки
            language: Язык текста (по умолчанию "ru")
            
        Returns:
            Tuple[str, List[str], Optional[str]]: (резюме, список ключевых слов, ошибка или None)
        """
        # Проверка минимальной длины текста
        if not text or len(text.strip()) < 50:
            return "", [], "Текст слишком короткий для обработки"
        
        # Ограничение длины текста
        max_chars = 8000
        if len(text) > max_chars:
            text = text[:max_chars] + "..."
        
        prompt = f"""Проанализируй следующий текст и предоставь:
1. Краткое резюме (3-7 предложений) на русском языке
2. Список из 5-10 ключевых слов/фраз, которые лучше всего описывают содержание

Текст:
{text}

Пожалуйста, отформатируй ответ следующим образом:
РЕЗЮМЕ:
[твоё резюме здесь]

КЛЮЧЕВЫЕ СЛОВА:
[keyword1, keyword2, keyword3, ...]
"""
        
        try:
            # Запрос к GigaChat
            chat_url = f"{self.base_url}/chat/completions"
            headers = {
                "Authorization": f"Bearer {self.access_token}",
                "Content-Type": "application/json"
            }
            
            # Настройка параметров запроса
            payload = {
                "model": self.model,
                "messages": [
                    {
                        "role": "system",
                        "content": "Ты помощник, который создаёт краткие резюме документов и извлекает ключевые слова."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                "temperature": 0.3,  # Низкая температура для более детерминированных результатов
                "max_tokens": SUMMARY_MAX_TOKENS + 100
            }
            
            # Отправка запроса
            response = requests.post(chat_url, headers=headers, json=payload, verify=self.verify_ssl, timeout=30)
            
            # Обработка успешного ответа
            if response.status_code == 200:
                result_data = response.json()
                result = result_data.get("choices", [{}])[0].get("message", {}).get("content", "")
                
                if not result:
                    return "", [], "Пустой ответ от API"
                
                # Парсинг ответа от AI
                summary, keywords = self._parse_response(result)
                
                return summary, keywords, None
            elif response.status_code == 401:
                # Ошибка авторизации
                error_msg = "Ошибка авторизации GigaChat API. Проверьте правильность API ключа (Client ID) в файле .env"
                return "", [], error_msg
            elif response.status_code == 403:
                # Доступ запрещен
                error_msg = "Доступ запрещён к GigaChat API. Проверьте: 1) Правильность API ключа, 2) Активацию ключа в личном кабинете, 3) Доступность API для вашего аккаунта"
                return "", [], error_msg
            else:
                # Другие ошибки 
                error_msg = f"Ошибка API: {response.status_code} - {response.text[:200]}"
                return "", [], error_msg
                
        except requests.exceptions.RequestException as e:
            # Ошибки сети
            return "", [], f"Ошибка сети: {str(e)}"
        except Exception as e:
            # Общие ошибки обработки
            return "", [], f"Ошибка обработки: {str(e)}"
    
    def _parse_response(self, response: str) -> Tuple[str, List[str]]:
        """
        Приватный метод для парсинга ответа от AI.
        Извлекает резюме и ключевые слова из структурированного ответа.
        
        Args:
            response: Текст ответа от AI
            
        Returns:
            Tuple[str, List[str]]: (резюме, список ключевых слов)
        """
        summary = ""
        keywords = []
        
        # Разбиение ответа на строки
        lines = response.split('\n')
        current_section = None
        
        # Парсинг по строкам
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            if line.upper().startswith('РЕЗЮМЕ') or line.upper().startswith('SUMMARY'):
                current_section = 'summary'
                if ':' in line:
                    continue
            elif line.upper().startswith('КЛЮЧЕВЫЕ') or line.upper().startswith('KEYWORD'):
                current_section = 'keywords'
                if ':' in line:
                    continue
            
            # Сбор резюме
            if current_section == 'summary':
                summary += line + " "

            # Сбор ключевых слов 
            elif current_section == 'keywords':
                if line.startswith('[') and line.endswith(']'):
                    # Формат: [keyword1, keyword2, ...]
                    keywords_str = line[1:-1]
                    keywords = [k.strip().strip('"\'') for k in keywords_str.split(',')]
                elif ',' in line:
                    # Формат: keyword1, keyword2, ...
                    keywords = [k.strip().strip('"\'') for k in line.split(',')]
                else:
                    # Формат: - keyword или • keyword
                    keyword = line.lstrip('-•*').strip().strip('"\'')
                    if keyword:
                        keywords.append(keyword)
        
        if not keywords and summary:
            words = summary.split()[:KEYWORDS_COUNT]
            keywords = [w.strip('.,!?;:') for w in words if len(w) > 3]
        
        if not summary and response:
            summary = response[:500]
        
        return summary.strip(), keywords[:KEYWORDS_COUNT]
