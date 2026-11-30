import os
from dotenv import load_dotenv

load_dotenv()  # load .env file

class Config:
    SUPABASE_URL = os.getenv("SUPABASE_URL")
    SUPABASE_KEY = os.getenv("SUPABASE_KEY")
    SUPABASE_SERVICE_KEY = os.getenv("SUPABASE_SERVICE_KEY")
    SUPABASE_JWT_SECRET = os.getenv("SUPABASE_JWT_SECRET")
    FLASK_SECRET_KEY = os.getenv("FLASK_SECRET_KEY", "default_secret")
    PIPELINE_PASSWORD = os.getenv("PIPELINE_PASSWORD", "default_pipeline_password")
    OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
    INDIAN_API_KEY = os.getenv("INDIAN_API_KEY")
    SIN_API_TOKEN = os.getenv("SIN_API_TOKEN")