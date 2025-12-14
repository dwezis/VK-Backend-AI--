# Работа с Google Sheets API.

from typing import Dict, Optional
from datetime import datetime

try:
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from google.auth.transport.requests import Request
    from googleapiclient.discovery import build
    from googleapiclient.errors import HttpError
    import os
    import pickle
except ImportError:
    Credentials = None
    InstalledAppFlow = None
    Request = None
    build = None
    HttpError = None

from config import GOOGLE_SHEETS_CREDENTIALS_FILE, GOOGLE_SHEETS_SPREADSHEET_ID

SCOPES = ['https://www.googleapis.com/auth/spreadsheets']


class SheetsManager:
    
    def __init__(self):
        if build is None:
            raise ImportError("Google API libraries are not installed")
        
        if not GOOGLE_SHEETS_SPREADSHEET_ID:
            raise ValueError("GOOGLE_SHEETS_SPREADSHEET_ID is not set")
        
        self.spreadsheet_id = GOOGLE_SHEETS_SPREADSHEET_ID
        self.service = None
        self._authenticate()
    
    def _authenticate(self):
        creds = None
        token_file = 'token.pickle'
        
        if os.path.exists(token_file):
            with open(token_file, 'rb') as token:
                creds = pickle.load(token)
        
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                if not os.path.exists(GOOGLE_SHEETS_CREDENTIALS_FILE):
                    raise FileNotFoundError(
                        f"Credentials file '{GOOGLE_SHEETS_CREDENTIALS_FILE}' not found. "
                        "Please download it from Google Cloud Console."
                    )
                flow = InstalledAppFlow.from_client_secrets_file(
                    GOOGLE_SHEETS_CREDENTIALS_FILE, SCOPES)
                creds = flow.run_local_server(port=0)
            
            with open(token_file, 'wb') as token:
                pickle.dump(creds, token)
        
        self.service = build('sheets', 'v4', credentials=creds)
    
    def _get_sheet_name(self) -> str:
        try:
            spreadsheet = self.service.spreadsheets().get(
                spreadsheetId=self.spreadsheet_id
            ).execute()
            sheets = spreadsheet.get('sheets', [])
            if sheets:
                return sheets[0]['properties']['title']
            return 'Sheet1'
        except HttpError:
            return 'Sheet1'
    
    def _format_range(self, sheet_name: str, range_part: str) -> str:
        if ' ' in sheet_name or any(char in sheet_name for char in ['-', "'", '"']):
            return f"'{sheet_name}'!{range_part}"
        return f"{sheet_name}!{range_part}"
    
    def initialize_sheet(self):
        try:
            sheet_name = self._get_sheet_name()
            range_name = self._format_range(sheet_name, 'A1:F1')
            
            result = self.service.spreadsheets().values().get(
                spreadsheetId=self.spreadsheet_id,
                range=range_name
            ).execute()
            
            values = result.get('values', [])
            
            if not values or values[0] != ['timestamp', 'uploader', 'file_name', 'file_size', 'summary', 'keywords']:
                headers = [['timestamp', 'uploader', 'file_name', 'file_size', 'summary', 'keywords']]
                body = {'values': headers}
                
                self.service.spreadsheets().values().update(
                    spreadsheetId=self.spreadsheet_id,
                    range=range_name,
                    valueInputOption='RAW',
                    body=body
                ).execute()
        except HttpError as error:
            raise
    
    def add_document(self, data: Dict) -> Optional[str]:
        try:
            timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            keywords_str = ', '.join(data.get('keywords', []))
            
            values = [[
                timestamp,
                data.get('uploader', 'Unknown'),
                data.get('file_name', 'Unknown'),
                data.get('file_size', 'Unknown'),
                data.get('summary', ''),
                keywords_str
            ]]
            
            body = {'values': values}
            
            sheet_name = self._get_sheet_name()
            range_name = self._format_range(sheet_name, 'A:F')
            
            result = self.service.spreadsheets().values().append(
                spreadsheetId=self.spreadsheet_id,
                range=range_name,
                valueInputOption='RAW',
                insertDataOption='INSERT_ROWS',
                body=body
            ).execute()
            
            return None
            
        except HttpError as error:
            error_msg = f"Error adding document to sheet: {error}"
            return error_msg

