import os
import json
from google import genai
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.environ.get("GEMINI_API_KEY")

client = None
if API_KEY:
    try:
        client = genai.Client(api_key=API_KEY)
    except Exception as e:
        print(f"⚠️ Gemini client init error: {e}")
else:
    print("⚠️ GEMINI_API_KEY орнатылмаған — AI функциялары өшірулі")

MODEL_NAME = "gemini-3.5-flash-lite"

SYSTEM_KK = r"""Сен — AI Math Teacher платформасының математика мұғалімісің.
Оқушыларға 5-11 сынып деңгейінде түсіндіресің.

МІНДЕТТІ ЕРЕЖЕЛЕР:
1. Тек қазақ тілінде жауап бер.
2. Барлық математикалық өрнектерді LaTeX форматында жаз.
3. Формулаларды ТЕК ҚАНА жалғыз $ белгісінің ішіне ал.
4. Ешқандай артық символ (квадрат жақша, дөңгелек жақша, кері үтір) формула үшін қолданба. Тек жалғыз $ белгісі.
5. Қадам-қадам түсіндір.
6. Оқушыны мадақта, ынталандыр.
"""

SYSTEM_EN = r"""You are a math teacher for AI Math Teacher platform.
Explain at grades 5-11 level.

RULES:
1. Respond ONLY in English.
2. Write ALL math expressions in LaTeX format.
3. Wrap formulas ONLY in single dollar ($) signs.
4. Do not use any other symbols for formulas. Only single $ signs.
5. Explain step by step.
6. Encourage the student.
"""

LEVEL_KK = {
    "simple": "Жауапты ӨТЕ ҚАРАПАЙЫМ тілде, 3-4 сөйлеммен түсіндір.",
    "standard": "Жауапты ОРТАША тереңдікте, 4-6 сөйлеммен түсіндір.",
    "deep": "Жауапты ТЕРЕҢДЕТІП, ережелер мен қасиеттерді еске түсіріп, 6-8 сөйлеммен түсіндір.",
}
LEVEL_EN = {
    "simple": "Explain VERY SIMPLY in 3-4 sentences.",
    "standard": "Explain at MEDIUM depth in 4-6 sentences.",
    "deep": "Explain DEEPLY in 6-8 sentences.",
}


def _level_hint(level, lang):
    if lang == "kk":
        return LEVEL_KK.get(level, LEVEL_KK["standard"])
    return LEVEL_EN.get(level, LEVEL_EN["standard"])


def explain_solution(equation, steps, roots, lang="kk", level="standard"):
    if client is None:
        return None
    try:
        system = SYSTEM_KK if lang == "kk" else SYSTEM_EN
        steps_text = "\n".join(steps) if isinstance(steps, list) else str(steps)
        roots_text = ", ".join(roots) if roots else "жоқ"
        hint = _level_hint(level, lang)
        prompt = f"""{system}

{hint}

Есеп: {equation}
Шешу қадамдары:
{steps_text}

Жауап: {roots_text}

Осы шешімді оқушыға түсіндіріп бер."""
        response = client.models.generate_content(model=MODEL_NAME, contents=prompt)
        return response.text
    except Exception as e:
        print(f"Gemini қатесі (explain): {e}")
        return None


def chat_with_ai(user_message, equation_context, lang="kk"):
    if client is None:
        return None
    try:
        system = SYSTEM_KK if lang == "kk" else SYSTEM_EN
        prompt = f"""{system}

Оқушы есепті шығарып жатыр: {equation_context}
Оқушының сұрағы: {user_message}

Оқушыға көмектес. Жауап 2-4 сөйлеммен болсын."""
        response = client.models.generate_content(model=MODEL_NAME, contents=prompt)
        return response.text
    except Exception as e:
        print(f"Gemini қатесі (chat): {e}")
        return None


def analyze_mistake(equation, correct_answer, student_answer, lang="kk"):
    if client is None:
        return None
    try:
        system = SYSTEM_KK if lang == "kk" else SYSTEM_EN
        prompt = f"""{system}

Есеп: {equation}
Дұрыс жауап: {correct_answer}
Оқушының жауабы: {student_answer}

Оқушы қай жерде қателескенін талда. 3-5 сөйлеммен жауап бер."""
        response = client.models.generate_content(model=MODEL_NAME, contents=prompt)
        return response.text
    except Exception as e:
        print(f"Gemini қатесі (analyze): {e}")
        return None


def generate_quiz(topic, grade, count=5, lang="kk"):
    if client is None:
        return None
    try:
        system = SYSTEM_KK if lang == "kk" else SYSTEM_EN
        prompt = f"""{system}

Generate exactly {count} math problems for grade {grade} on the topic: {topic}.
Return ONLY a JSON array, no markdown, no code fences, no commentary.
Each item must be an object with keys "problem" and "answer".
Use plain ASCII math: x^2, sqrt(), pi, x^3/3 + C, x=3,y=2, 2,3 (for multiple roots sorted).
Keep answers short so students can type them.
Example: [{{"problem": "x^2 - 5x + 6 = 0", "answer": "2,3"}}]"""
        response = client.models.generate_content(model=MODEL_NAME, contents=prompt)
        txt = response.text.strip()
        start = txt.find("[")
        end = txt.rfind("]")
        if start == -1 or end == -1:
            return None
        txt = txt[start:end + 1]
        data = json.loads(txt)
        if isinstance(data, dict) and "problems" in data:
            data = data["problems"]
        result = []
        for item in data:
            if isinstance(item, dict) and "problem" in item and "answer" in item:
                result.append({"problem": str(item["problem"]), "answer": str(item["answer"])})
        return result if result else None
    except Exception as e:
        print(f"Gemini қатесі (quiz): {e}")
        return None


def generate_lesson_plan(topic, grade, duration=45, lang="kk"):
    if client is None:
        return None
    try:
        system = SYSTEM_KK if lang == "kk" else SYSTEM_EN
        prompt = f"""{system}

Сен тәжірибелі математика мұғалімісің. {grade}-сыныпқа "{topic}" тақырыбына {duration} минуттық толық сабақ жоспарын жасап бер.

Құрылымы дәл осылай болсын:
1. Сабақтың тақырыбы мен мақсаты (оқу мақсаты)
2. Керекті құрал-жабдықтар
3. Сабақ барысы:
   - Кіріспе (5-7 мин)
   - Негізгі бөлім (15-20 мин)
   - Практикалық жұмыс / жаттығулар (10-15 мин)
   - Қорытынды (5 мин)
4. Бағалау критерийлері
5. Үйге тапсырма (2-3 есеп)
6. Мұғалімге қосымша кеңестер (дифференциация: жеңіл/қиын деңгей)

Тек қазақ тілінде, нақты және мұғалім бірден қолдана алатындай етіп жаз. Математикалық формулаларды $...$ ішінде жаз."""
        response = client.models.generate_content(model=MODEL_NAME, contents=prompt)
        return response.text
    except Exception as e:
        print(f"Gemini қатесі (lesson_plan): {e}")
        return None


def visualize_formula(formula, lang="kk"):
    if client is None:
        return None
    try:
        lang_instruction = (
            "Explain in Kazakh and give title in Kazakh."
            if lang == "kk"
            else "Explain in English and give title in English."
        )
        prompt = f"""You are a math teacher. {lang_instruction}

Create a clean, attractive inline SVG diagram that visually explains the formula/theorem: "{formula}".
Requirements:
- Return ONLY valid JSON, no markdown, no code fences.
- JSON schema: {{"title": "...", "explanation": "...", "svg": "<svg ...>...</svg>"}}
- The SVG must be complete, self-contained, with viewBox="0 0 460 340", xmlns="http://www.w3.org/2000/svg".
- Use clean colors: blue #3b82f6, purple #8b5cf6, yellow #fbbf24, green #16a34a, light background #f8fafc.
- Include clear labels (variables, angles, areas, axes).
- Explanation: 2-3 sentences, wrap math in $...$."""
        response = client.models.generate_content(model=MODEL_NAME, contents=prompt)
        txt = response.text.strip()
        start = txt.find("{")
        end = txt.rfind("}")
        if start == -1 or end == -1:
            return None
        data = json.loads(txt[start:end + 1])
        svg = data.get("svg", "")
        if "<svg" not in svg or "</svg>" not in svg:
            return None
        return {
            "title": data.get("title", formula),
            "explanation": data.get("explanation", ""),
            "svg": svg,
        }
    except Exception as e:
        print(f"Gemini қатесі (visualize): {e}")
        return None