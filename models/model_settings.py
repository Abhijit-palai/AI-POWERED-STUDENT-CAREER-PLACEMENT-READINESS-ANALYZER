from config.setting import google_api_key
from langchain_google_genai import ChatGoogleGenerativeAI

model = ChatGoogleGenerativeAI(
    model = 'gemini-3.5-flash-lite',
    api_key = google_api_key,
    temperature = 0.2
)