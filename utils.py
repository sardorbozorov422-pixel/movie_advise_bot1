import logging
import os
import google.generativeai as genai
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Gemini API Setup
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel('gemini-flash-lite-latest')

# Janr nomlari (o'zbekcha -> inglizcha)
GENRE_NAMES = {
    "drama": "Drama",
    "ko'cha janjal": "Action (Jangari)",
    "sevgi": "Romance (Sevgi)",
    "qo'rqinchli": "Horror (Qo'rqinchli)",
    "komediya": "Comedy (Komediya)"
}

def get_movies_by_genre(genre_uz):
    """Gemini AI orqali janr bo'yicha kinolarni topish"""
    try:
        genre_name = GENRE_NAMES.get(genre_uz.lower(), genre_uz)
        
        prompt = (
            f"Sen kino mutaxassisisan. "
            f"'{genre_name}' janriga mos 15 ta eng mashhur va qiziqarli filmlarni ro'yxat qil. "
            f"Faqat film nomlarini yoz, har birini yangi qatorga yoz. "
            f"Har bir film nomining inglizchasidan keyin qavs ichida o'zbekcha nomini ham yozgin. "
            f"Raqam yoki boshqa belgi qo'shma, faqat film nomi va qavs ichida o'zbekchasi bo'lsin. "
            f"Masalan:\nThe Shawshank Redemption (Shoushenkdan qochish)\nForrest Gump (Forrest Gamp)"
        )
        
        response = model.generate_content(prompt)
        text = response.text.strip()
        
        # Har bir qatorni ajratib, bo'sh qatorlarni olib tashlash
        movies = [line.strip().lstrip('0123456789.-) ') for line in text.split('\n') if line.strip()]
        # Bo'sh nomlarni olib tashlash
        movies = [m for m in movies if m and len(m) > 1]
        
        return movies[:15]
    except Exception as e:
        logging.error(f"Error in get_movies_by_genre: {e}")
        return []

def search_actor_movies(actor_name):
    """Gemini AI orqali aktyor filmografiyasini topish"""
    try:
        prompt = (
            f"Sen kino mutaxassisisan. "
            f"'{actor_name}' aktyor/aktrisaning eng mashhur 20 ta filmini ro'yxat qil. "
            f"Birinchi qatorda aktyorning to'liq ismini yoz. "
            f"Keyin har bir film nomini yangi qatorga yoz. "
            f"Har bir film nomining inglizchasidan keyin qavs ichida o'zbekcha nomini ham yozgin. "
            f"Raqam yoki boshqa belgi qo'shma, faqat film nomi va qavs ichida o'zbekchasi bo'lsin."
        )
        
        response = model.generate_content(prompt)
        text = response.text.strip()
        lines = [line.strip().lstrip('0123456789.-) ') for line in text.split('\n') if line.strip()]
        lines = [l for l in lines if l and len(l) > 1]
        
        if not lines:
            return None
        
        actor_name_real = lines[0]
        movie_titles = lines[1:]
        
        return {
            'name': actor_name_real,
            'movies': movie_titles
        }
    except Exception as e:
        logging.error(f"Error in search_actor_movies: {e}")
        return None

def get_ai_recommendation(prompt):
    """Gemini orqali kino tavsiyasi olish"""
    try:
        full_prompt = f"Sen kino mutaxassisisan. Quyidagi so'rov bo'yicha qiziqarli kinolar tavsiya qil va nima uchunligini qisqacha tushuntir. Javobni faqat o'zbek tilida ber: {prompt}"
        response = model.generate_content(full_prompt)
        return response.text
    except Exception as e:
        logging.error(f"Error in get_ai_recommendation: {e}")
        return "Kechirasiz, AI bilan bog'lanishda xatolik yuz berdi."