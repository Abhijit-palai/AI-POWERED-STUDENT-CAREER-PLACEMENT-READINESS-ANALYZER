from dotenv import load_dotenv
import os

load_dotenv(dotenv_path='../.env')

google_api_key = os.getenv('GOOGLE_API_KEY')
