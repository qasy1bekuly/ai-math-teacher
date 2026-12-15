import os
import json
import random
import re
from functools import wraps
from flask import Flask, render_template, request, jsonify, session, redirect, url_for
import sympy as sp
import database
import github_backup
import ai_teacher
import daily_facts
import visual_helper

app = Flask(__name__)
app.secret_key = "ai_math_teacher_super_secret_2024"
github_backup.restore_db()
database.init_db()

LOCALES_DIR = os.path.join(os.path.dirname(__file__), "locales")
TRANSLATIONS = {}
for lang in ["kk", "en"]:
    with open(os.path.join(LOCALES_DIR, f"{lang}.json"), encoding="utf-8") as f:
        TRANSLATIONS[lang] = json.load(f)


@app.context_processor
def inject_translations():
    lang = session.get("lang", "kk")
    return {
        "t": TRANSLATIONS.get(lang, TRANSLATIONS["kk"]),
        "current_lang": lang,
        "next_lang": "en" if lang == "kk" else "kk"
    }


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session or session.get("role") != "admin":
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


def sanitize_math_input(text):
    text = str(text).strip().lower().replace(" ", "")
    text = (text.replace("х", "x").replace("Х", "x")
                .replace("у", "y").replace("У", "y")
                .replace("с", "c").replace("С", "c"))
    text = (text.replace("−", "-").replace("–", "-").replace("—", "-")
                .replace("×", "*").replace("·", "*").replace("÷", "/"))
    text = text.replace("²", "**2").replace("³", "**3")
    text = text.replace("^", "**")
    text = text.replace(",", ".")
    text = text.replace("≥", ">=").replace("≤", "<=")

    is_derivative = "d/dx" in text or "derivative" in text
    is_integral = "integral" in text or "∫" in text

    if is_derivative:
        text = text.replace("d/dx", "").replace("derivative", "")
    if is_integral:
        text = text.replace("integral", "").replace("∫", "")

    if text.startswith("(") and text.endswith(")"):
        text = text[1:-1]

    text = re.sub(r'(\d)([a-zA-Z\(])', r'\1*\2', text)
    text = re.sub(r'(\))([a-zA-Z\(])', r'\1*\2', text)

    return text, is_derivative, is_integral


def detect_type(expr_str):
    s = expr_str.lower()
    if "d/dx" in s or "derivative" in s:
        return "Туынды"
    if "integral" in s or "∫" in s:
        return "Интеграл"
    if ";" in s:
        return "Теңдеулер жүйесі"
    if any(op in s for op in [">", "<", "≥", "≤"]):
        return "Теңсіздік"
    if "log" in s:
        return "Логарифмдік"
    if any(fn in s for fn in ["sin", "cos", "tan", "ctg"]):
        return "Тригонометриялық"
    if "^x" in s or "exp(" in s:
        return "Көрсеткіштік"
    if "/x" in s or "/(x" in s:
        return "Рационал"
    if "^3" in s or "^4" in s:
        return "Полиномдық (жоғары дәреже)"
    if "^2" in s:
        return "Квадраттық"
    return "Сызықтық"


def get_translation(key, lang):
    tr = {
        "kk": {
            "linear": r"Сызықтық теңдеу \(ax + b = 0\), шешімі \(x = -\frac{b}{a}\).",
            "quad": r"Квадраттық теңдеу \(ax^2 + bx + c = 0\), \(D = b^2 - 4ac\).",
            "deriv": r"Туынды — функцияның өзгеру жылдамдығы. \((x^n)' = n \cdot x^{n-1}\).",
            "integ": r"Анықталмаған интеграл. \(\int x^n dx = \frac{x^{n+1}}{n+1} + C\).",
            "sys": r"Теңдеулер жүйесі — бірнеше теңдеуді бірге шешу.",
            "ineq": r"Теңсіздік — үлкен/кіші шартын анықтайды.",
            "log": r"\(\log_a(b) = c \Leftrightarrow b = a^c\).",
            "trig": r"Тригонометриялық теңдеулер периодты шешім береді (\(2\pi k\)).",
            "exp": r"\(a^x = b \Rightarrow x = \log_a(b)\).",
            "rat": r"Рационал теңдеу — бөлшектерді ортақ бөлімге келтіру.",
            "poly": r"Жоғары дәрежелі полиномді факторлау арқылы шешу.",
            "general": r"теңдеуі."
        },
        "en": {
            "linear": r"Linear equation \(ax + b = 0\), \(x = -\frac{b}{a}\).",
            "quad": r"Quadratic equation \(ax^2 + bx + c = 0\), \(D = b^2 - 4ac\).",
            "deriv": r"Derivative — rate of change. \((x^n)' = n \cdot x^{n-1}\).",
            "integ": r"Indefinite integral. \(\int x^n dx = \frac{x^{n+1}}{n+1} + C\).",
            "sys": r"System of equations — solving multiple equations together.",
            "ineq": r"Inequality determines greater/less conditions.",
            "log": r"\(\log_a(b) = c \Leftrightarrow b = a^c\).",
            "trig": r"Trig equations have periodic solutions (\(2\pi k\)).",
            "exp": r"\(a^x = b \Rightarrow x = \log_a(b)\).",
            "rat": r"Rational equation — common denominator.",
            "poly": r"Higher degree polynomial — factoring.",
            "general": r"equation."
        }
    }
    return tr.get(lang, tr["kk"]).get(key, key)


def solve_problem(equation_str, lang="kk"):
    x = sp.Symbol("x")
    clean_eq, is_deriv, is_integ = sanitize_math_input(equation_str)
    ptype_kk = detect_type(equation_str)
    type_map = {
        "Сызықтық": "Linear",
        "Квадраттық": "Quadratic",
        "Туынды": "Derivative",
        "Интеграл": "Integral",
        "Теңдеулер жүйесі": "System",
        "Теңсіздік": "Inequality",
        "Логарифмдік": "Logarithmic",
        "Тригонометриялық": "Trigonometric",
        "Көрсеткіштік": "Exponential",
        "Рационал": "Rational",
        "Полиномдық (жоғары дәреже)": "Polynomial"
    }
    ptype = type_map.get(ptype_kk, ptype_kk) if lang == "en" else ptype_kk
    steps, roots, explanation = [], [], ""

    try:
        if is_deriv:
            expr = sp.sympify(clean_eq)
            result = sp.diff(expr, x)
            if lang == "kk":
                steps = [
                    rf"1-қадам: \(f(x) = {sp.latex(expr)}\)",
                    r"2-қадам: Туынды ережелерін қолданамыз",
                    rf"3-қадам: \(f'(x) = {sp.latex(result)}\)"
                ]
            else:
                steps = [
                    rf"Step 1: \(f(x) = {sp.latex(expr)}\)",
                    r"Step 2: Apply derivative rules",
                    rf"Step 3: \(f'(x) = {sp.latex(result)}\)"
                ]
            roots = [rf"\(f'(x) = {sp.latex(result)}\)"]
            explanation = get_translation("deriv", lang)

        elif is_integ:
            expr = sp.sympify(clean_eq)
            result = sp.integrate(expr, x)
            if lang == "kk":
                steps = [
                    rf"1-қадам: \(\int ({sp.latex(expr)}) \,dx\)",
                    r"2-қадам: Интегралдау ережелері",
                    rf"3-қадам: \(\int ({sp.latex(expr)}) \,dx = {sp.latex(result)} + C\)"
                ]
            else:
                steps = [
                    rf"Step 1: \(\int ({sp.latex(expr)}) \,dx\)",
                    r"Step 2: Apply integration rules",
                    rf"Step 3: \(\int ({sp.latex(expr)}) \,dx = {sp.latex(result)} + C\)"
                ]
            roots = [rf"\({sp.latex(result)} + C\)"]
            explanation = get_translation("integ", lang)

        elif ";" in clean_eq:
            parts = clean_eq.split(";")
            eqs, symbols = [], set()
            for p in parts:
                if "=" in p:
                    l, r = p.split("=")
                    le, re_ = sp.sympify(l), sp.sympify(r)
                    symbols |= le.free_symbols | re_.free_symbols
                    eqs.append(sp.Eq(le, re_))
            sym_list = sorted(symbols, key=lambda s: s.name)
            solution = sp.solve(eqs, sym_list, dict=True)
            if solution:
                roots = [rf"\({k} = {sp.latex(v)}\)" for k, v in solution[0].items()]
            explanation = get_translation("sys", lang)

        elif any(op in clean_eq for op in [">=", "<=", ">", "<"]):
            if ">=" in clean_eq:
                l, r = clean_eq.split(">=")
                expr = sp.sympify(l) - sp.sympify(r)
                rel = expr >= 0
                op = ">="
            elif "<=" in clean_eq:
                l, r = clean_eq.split("<=")
                expr = sp.sympify(l) - sp.sympify(r)
                rel = expr <= 0
                op = "<="
            elif ">" in clean_eq:
                l, r = clean_eq.split(">")
                expr = sp.sympify(l) - sp.sympify(r)
                rel = expr > 0
                op = ">"
            else:
                l, r = clean_eq.split("<")
                expr = sp.sympify(l) - sp.sympify(r)
                rel = expr < 0
                op = "<"
            result = sp.solve_univariate_inequality(rel, x, relational=False)
            if lang == "kk":
                steps = [
                    rf"1-қадам: \({sp.latex(expr)} {op} 0\)",
                    rf"2-қадам: Жауап: \(x \in {sp.latex(result)}\)"
                ]
            else:
                steps = [
                    rf"Step 1: \({sp.latex(expr)} {op} 0\)",
                    rf"Step 2: Answer: \(x \in {sp.latex(result)}\)"
                ]
            roots = [rf"\(x \in {sp.latex(result)}\)"]
            explanation = get_translation("ineq", lang)

        else:
            if "=" in clean_eq:
                l, r = clean_eq.split("=")
                expr = sp.sympify(l) - sp.sympify(r)
            else:
                expr = sp.sympify(clean_eq)

            if ptype_kk == "Квадраттық":
                poly = sp.Poly(expr, x)
                coeffs = poly.all_coeffs()
                if len(coeffs) == 3:
                    a, b, c = [int(co) for co in coeffs]
                    D = b ** 2 - 4 * a * c
                    if lang == "kk":
                        steps = [
                            rf"1-қадам: \(a = {a}, b = {b}, c = {c}\)",
                            r"2-қадам: \(D = b^2 - 4ac\)",
                            rf"3-қадам: \(D = {D}\)"
                        ]
                    else:
                        steps = [
                            rf"Step 1: \(a = {a}, b = {b}, c = {c}\)",
                            r"Step 2: \(D = b^2 - 4ac\)",
                            rf"Step 3: \(D = {D}\)"
                        ]
                    if D > 0:
                        x1 = sp.simplify((-b + sp.sqrt(D)) / (2 * a))
                        x2 = sp.simplify((-b - sp.sqrt(D)) / (2 * a))
                        roots = [
                            rf"\(x_1 = {sp.latex(x1)}\)",
                            rf"\(x_2 = {sp.latex(x2)}\)"
                        ]
                    elif D == 0:
                        x1 = sp.simplify(-b / (2 * a))
                        roots = [rf"\(x = {sp.latex(x1)}\)"]
                explanation = get_translation("quad", lang)
            else:
                solution = sp.solve(expr, x)
                roots = [rf"\(x = {sp.latex(s)}\)" for s in solution]
                key = {
                    "Сызықтық": "linear",
                    "Логарифмдік": "log",
                    "Тригонометриялық": "trig",
                    "Көрсеткіштік": "exp",
                    "Рационал": "rat",
                    "Полиномдық (жоғары дәреже)": "poly"
                }.get(ptype_kk, "general")
                explanation = get_translation(key, lang)

    except Exception as e:
        print(f"Solve error: {e}")
        return {
            "error": (
                f"Бұл есепті шығару мүмкін болмады. Синтаксисті тексеріңіз. ({str(e)})"
                if lang == "kk"
                else f"Could not solve. ({str(e)})"
            )
        }

    return {
        "type": ptype,
        "steps": steps,
        "roots": roots,
        "explanation": explanation
    }


def get_graph_data(equation_str):
    try:
        import numpy as np
        x_sym = sp.Symbol("x")
        clean_eq, is_deriv, is_integ = sanitize_math_input(equation_str)
        if is_deriv or is_integ or ";" in clean_eq:
            return None
        if any(op in clean_eq for op in [">=", "<=", ">", "<"]):
            return None
        if "=" in clean_eq:
            l, r = clean_eq.split("=")
            expr = sp.sympify(l) - sp.sympify(r)
        else:
            expr = sp.sympify(clean_eq)
        f = sp.lambdify(x_sym, expr, "numpy")
        xs = np.linspace(-10, 10, 200)
        with np.errstate(all="ignore"):
            ys = f(xs)
        if not hasattr(ys, "__iter__"):
            ys = np.full_like(xs, ys)
        cx, cy = [], []
        for xi, yi in zip(xs, ys):
            if isinstance(yi, complex) or np.isnan(yi) or np.isinf(yi):
                continue
            if abs(yi) > 1000:
                continue
            cx.append(float(xi))
            cy.append(float(yi))
        if not cx:
            return None
        return {"x": cx, "y": cy}
    except Exception as e:
        print(f"График қатесі: {e}")
        return None


def generate_similar_problem(equation_str):
    try:
        clean, is_deriv, is_integ = sanitize_math_input(equation_str)
        ptype = detect_type(equation_str)
        if is_deriv:
            return f"d/dx(x^{random.randint(2, 5)} + {random.randint(1, 5)}x)"
        if is_integ:
            return f"integral(x^{random.randint(2, 4)} + {random.randint(1, 5)})"
        if ";" in clean:
            a, b, c, d = [random.randint(1, 8) for _ in range(4)]
            e, f = random.randint(5, 20), random.randint(5, 20)
            return f"{a}x + {b}y = {e}; {c}x - {d}y = {f}"
        if any(op in clean for op in [">=", "<=", ">", "<"]):
            return f"x^2 - {random.randint(1, 10)} {random.choice(['>', '<'])} 0"
        if ptype == "Квадраттық":
            r1, r2 = random.randint(-6, 6), random.randint(-6, 6)
            if r1 == r2:
                r2 += 1
            a = random.choice([1, 1, 2])
            b = -a * (r1 + r2)
            c = a * r1 * r2
            bs = f" + {b}x" if b > 0 else f" - {-b}x" if b < 0 else ""
            cs = f" + {c}" if c > 0 else f" - {-c}" if c < 0 else ""
            return f"{'' if a == 1 else a}x^2{bs}{cs} = 0"
        if ptype == "Сызықтық":
            r = random.randint(-10, 10)
            a = random.randint(1, 9)
            b = random.randint(-15, 15)
            c = a * r + b
            bs = f" + {b}" if b > 0 else f" - {-b}" if b < 0 else ""
            return f"{a}x{bs} = {c}"
        if ptype == "Логарифмдік":
            return f"log(x) = {random.randint(1, 3)}"
        if ptype == "Тригонометриялық":
            return f"{random.choice(['sin', 'cos'])}(x) = {random.choice(['0', '1/2'])}"
        if ptype == "Көрсеткіштік":
            a = random.choice([2, 3, 5])
            n = random.randint(2, 4)
            return f"{a}^x = {a ** n}"
    except Exception as e:
        print(f"Similar error: {e}")
    return equation_str


TEST_BANK = {
    5: {
        1: [{"eq": "x + 5 = 12", "ans": "7"}, {"eq": "x - 3 = 9", "ans": "12"}, {"eq": "2x = 10", "ans": "5"}, {"eq": "3x = 15", "ans": "5"}, {"eq": "x + 2 = 10", "ans": "8"}],
        2: [{"eq": "2x + 3 = 11", "ans": "4"}, {"eq": "4x - 5 = 7", "ans": "3"}, {"eq": "5x + 2 = 17", "ans": "3"}, {"eq": "3x - 7 = 14", "ans": "7"}, {"eq": "x/2 = 5", "ans": "10"}],
        3: [{"eq": "2x + 5 = -3", "ans": "-4"}, {"eq": "3x - 4 = -19", "ans": "-5"}, {"eq": "-2x + 6 = 0", "ans": "3"}, {"eq": "5x - 10 = 0", "ans": "2"}, {"eq": "4x + 8 = 0", "ans": "-2"}]
    },
    6: {
        1: [{"eq": "4x - 8 = 0", "ans": "2"}, {"eq": "2x + 3 = 11", "ans": "4"}, {"eq": "7x = 21", "ans": "3"}, {"eq": "x/2 + 3 = 7", "ans": "8"}, {"eq": "3x - 9 = 0", "ans": "3"}],
        2: [{"eq": "5x - 10 = 0", "ans": "2"}, {"eq": "3x + 6 = 15", "ans": "3"}, {"eq": "2x - 6 = 4", "ans": "5"}, {"eq": "4x + 2 = 18", "ans": "4"}, {"eq": "6x - 12 = 0", "ans": "2"}],
        3: [{"eq": "-3x + 9 = 0", "ans": "3"}, {"eq": "2x - 8 = 0", "ans": "4"}, {"eq": "5x + 10 = 0", "ans": "-2"}, {"eq": "4x - 12 = 0", "ans": "3"}, {"eq": "7x + 14 = 0", "ans": "-2"}]
    },
    7: {
        1: [{"eq": "x + y = 5; x - y = 1", "ans": "x=3,y=2"}, {"eq": "x + y = 10; x - y = 4", "ans": "x=7,y=3"}, {"eq": "x + y = 8; x - y = 2", "ans": "x=5,y=3"}, {"eq": "x + y = 6; x - y = 0", "ans": "x=3,y=3"}, {"eq": "x + y = 4; x - y = 2", "ans": "x=3,y=1"}],
        2: [{"eq": "2x + y = 8; x - y = 1", "ans": "x=3,y=2"}, {"eq": "3x + y = 11; x - y = 1", "ans": "x=3,y=2"}, {"eq": "2x + 3y = 12; x - y = 1", "ans": "x=3,y=2"}, {"eq": "2x + y = 9; x - y = 3", "ans": "x=4,y=1"}, {"eq": "3x + 2y = 13; x - y = 1", "ans": "x=3,y=2"}],
        3: [{"eq": "3x + y = 10; x - y = 2", "ans": "x=3,y=1"}, {"eq": "4x + 3y = 18; x - y = 1", "ans": "x=3,y=2"}, {"eq": "5x + y = 17; x - y = 1", "ans": "x=3,y=2"}, {"eq": "3x + 4y = 17; x - y = 1", "ans": "x=3,y=2"}, {"eq": "2x + y = 10; x - y = 2", "ans": "x=4,y=2"}]
    },
    8: {
        1: [{"eq": "x^2 - x - 2 = 0", "ans": "-1,2"}, {"eq": "x^2 - 4x + 3 = 0", "ans": "1,3"}, {"eq": "x^2 - 5x + 6 = 0", "ans": "2,3"}, {"eq": "x^2 - x - 6 = 0", "ans": "-2,3"}, {"eq": "x^2 + 5x + 6 = 0", "ans": "-3,-2"}, {"eq": "x^2 - 5x + 4 = 0", "ans": "1,4"}],
        2: [{"eq": "2x^2 - 6x + 4 = 0", "ans": "1,2"}, {"eq": "2x^2 - 4x - 6 = 0", "ans": "-1,3"}, {"eq": "3x^2 - 15x + 18 = 0", "ans": "2,3"}, {"eq": "2x^2 - 8 = 0", "ans": "-2,2"}, {"eq": "2x^2 - 10x + 8 = 0", "ans": "1,4"}],
        3: [{"eq": "x^2 - 11x + 30 = 0", "ans": "5,6"}, {"eq": "x^2 - 13x + 42 = 0", "ans": "6,7"}, {"eq": "2x^2 - 14x + 24 = 0", "ans": "3,4"}, {"eq": "3x^2 - 21x + 30 = 0", "ans": "2,5"}, {"eq": "x^2 - 10x + 24 = 0", "ans": "4,6"}]
    },
    9: {
        1: [{"eq": "x^2 - 9 = 0", "ans": "-3,3"}, {"eq": "x^2 - 16 = 0", "ans": "-4,4"}, {"eq": "x^2 - 4 = 0", "ans": "-2,2"}, {"eq": "x^2 - 5x + 6 = 0", "ans": "2,3"}, {"eq": "x^2 - 7x + 12 = 0", "ans": "3,4"}],
        2: [{"eq": "x^2 - 6x + 8 = 0", "ans": "2,4"}, {"eq": "x^2 + x - 6 = 0", "ans": "-3,2"}, {"eq": "x^2 - 3x - 4 = 0", "ans": "-1,4"}, {"eq": "2x^2 - 5x + 2 = 0", "ans": "0.5,2"}, {"eq": "x^2 - 8x + 15 = 0", "ans": "3,5"}],
        3: [{"eq": "x^3 - 6x^2 + 11x - 6 = 0", "ans": "1,2,3"}, {"eq": "x^3 - 4x = 0", "ans": "-2,0,2"}, {"eq": "x^3 - x = 0", "ans": "-1,0,1"}, {"eq": "x^3 - 9x = 0", "ans": "-3,0,3"}, {"eq": "x^3 - 5x^2 + 6x = 0", "ans": "0,2,3"}]
    },
    10: {
        1: [{"eq": "2^x = 8", "ans": "3"}, {"eq": "2^x = 16", "ans": "4"}, {"eq": "3^x = 27", "ans": "3"}, {"eq": "5^x = 125", "ans": "3"}, {"eq": "2^x = 32", "ans": "5"}],
        2: [{"eq": "log(x) = 2", "ans": "100"}, {"eq": "log(x) = 1", "ans": "10"}, {"eq": "log(x) = 3", "ans": "1000"}, {"eq": "log(x) = 0", "ans": "1"}, {"eq": "log(x) = 4", "ans": "10000"}],
        3: [{"eq": "4^x = 16", "ans": "2"}, {"eq": "9^x = 81", "ans": "2"}, {"eq": "2^x = 64", "ans": "6"}, {"eq": "3^x = 81", "ans": "4"}, {"eq": "5^x = 625", "ans": "4"}]
    },
    11: {
        1: [{"eq": "d/dx(x^2)", "ans": "2x"}, {"eq": "d/dx(x^3)", "ans": "3x^2"}, {"eq": "d/dx(x)", "ans": "1"}, {"eq": "d/dx(5x^2)", "ans": "10x"}, {"eq": "d/dx(7x)", "ans": "7"}],
        2: [{"eq": "d/dx(x^2 + 3x)", "ans": "2x+3"}, {"eq": "d/dx(x^3 - 2x)", "ans": "3x^2-2"}, {"eq": "d/dx(2x^2 + 5x)", "ans": "4x+5"}, {"eq": "integral(x)", "ans": "x^2/2+C"}, {"eq": "integral(2x)", "ans": "x^2+C"}],
        3: [{"eq": "d/dx(x^4 - x^2)", "ans": "4x^3-2x"}, {"eq": "d/dx(3x^3 + 2x^2)", "ans": "9x^2+4x"}, {"eq": "integral(x^2)", "ans": "x^3/3+C"}, {"eq": "integral(x^3 + x)", "ans": "x^4/4+x^2/2+C"}, {"eq": "d/dx(x^3 + x^2 + x)", "ans": "3x^2+2x+1"}]
    }
}

LEVEL_LABELS = {1: "🟢 Жеңіл", 2: "🟡 Орташа", 3: "🔴 Қиын"}

FORMULAS_DB = [
    {"grade": 5, "topic": "Геометрия", "name_kk": "Тіктөртбұрыш ауданы", "name_en": "Rectangle area", "formula": r"\(S = a \cdot b\)", "desc_kk": "a — ұзындығы, b — ені", "desc_en": "a — length, b — width"},
    {"grade": 5, "topic": "Геометрия", "name_kk": "Шаршы ауданы", "name_en": "Square area", "formula": r"\(S = a^2\)", "desc_kk": "a — қабырғасы", "desc_en": "a — side"},
    {"grade": 5, "topic": "Геометрия", "name_kk": "Периметр", "name_en": "Perimeter", "formula": r"\(P = 2(a + b)\)", "desc_kk": "Тіктөртбұрыш периметрі", "desc_en": "Rectangle perimeter"},
    {"grade": 6, "topic": "Пропорция", "name_kk": "Пропорция ережесі", "name_en": "Proportion", "formula": r"\(\frac{a}{b} = \frac{c}{d} \Rightarrow a \cdot d = b \cdot c\)", "desc_kk": "Айқас көбейтінді", "desc_en": "Cross multiplication"},
    {"grade": 6, "topic": "Пайыз", "name_kk": "Пайыз формуласы", "name_en": "Percentage", "formula": r"\(p\% = \frac{p}{100}\)", "desc_kk": "Санның пайызын табу", "desc_en": "Finding percentage"},
    {"grade": 7, "topic": "Алгебра", "name_kk": "Қосындының квадраты", "name_en": "Square of sum", "formula": r"\((a+b)^2 = a^2 + 2ab + b^2\)", "desc_kk": "Қысқаша көбейту", "desc_en": "Short multiplication"},
    {"grade": 7, "topic": "Алгебра", "name_kk": "Айырманың квадраты", "name_en": "Square of difference", "formula": r"\((a-b)^2 = a^2 - 2ab + b^2\)", "desc_kk": "Қысқаша көбейту", "desc_en": "Short multiplication"},
    {"grade": 7, "topic": "Алгебра", "name_kk": "Квадраттар айырмасы", "name_en": "Difference of squares", "formula": r"\(a^2 - b^2 = (a-b)(a+b)\)", "desc_kk": "Көбейткіштерге жіктеу", "desc_en": "Factoring"},
    {"grade": 7, "topic": "Алгебра", "name_kk": "Кубтар қосындысы", "name_en": "Sum of cubes", "formula": r"\(a^3 + b^3 = (a+b)(a^2 - ab + b^2)\)", "desc_kk": "Кубтар", "desc_en": "Cubes"},
    {"grade": 8, "topic": "Квадраттық теңдеу", "name_kk": "Квадраттық теңдеу", "name_en": "Quadratic equation", "formula": r"\(ax^2 + bx + c = 0\)", "desc_kk": "Жалпы түрі", "desc_en": "General form"},
    {"grade": 8, "topic": "Квадраттық теңдеу", "name_kk": "Дискриминант", "name_en": "Discriminant", "formula": r"\(D = b^2 - 4ac\)", "desc_kk": "D > 0 екі түбір, D = 0 бір түбір, D < 0 түбір жоқ", "desc_en": "D>0 two roots, D=0 one, D<0 none"},
    {"grade": 8, "topic": "Квадраттық теңдеу", "name_kk": "Түбірлер формуласы", "name_en": "Roots formula", "formula": r"\(x_{1,2} = \frac{-b \pm \sqrt{D}}{2a}\)", "desc_kk": "Квадраттық теңдеу түбірлері", "desc_en": "Quadratic roots"},
    {"grade": 8, "topic": "Квадраттық теңдеу", "name_kk": "Виет теоремасы", "name_en": "Vieta's formulas", "formula": r"\(x_1 + x_2 = -\frac{b}{a}, \quad x_1 \cdot x_2 = \frac{c}{a}\)", "desc_kk": "Келтірілген теңдеу үшін", "desc_en": "For monic equation"},
    {"grade": 8, "topic": "Геометрия", "name_kk": "Пифагор теоремасы", "name_en": "Pythagorean theorem", "formula": r"\(a^2 + b^2 = c^2\)", "desc_kk": "Тікбұрышты үшбұрыш", "desc_en": "Right triangle"},
    {"grade": 8, "topic": "Түбір", "name_kk": "Квадрат түбір қасиеті", "name_en": "Square root property", "formula": r"\(\sqrt{a \cdot b} = \sqrt{a} \cdot \sqrt{b}\)", "desc_kk": "a, b ≥ 0", "desc_en": "a, b ≥ 0"},
    {"grade": 9, "topic": "Тригонометрия", "name_kk": "Негізгі тригонометриялық теңдік", "name_en": "Pythagorean identity", "formula": r"\(\sin^2 x + \cos^2 x = 1\)", "desc_kk": "Негізгі теңдік", "desc_en": "Fundamental identity"},
    {"grade": 9, "topic": "Тригонометрия", "name_kk": "Тангенс", "name_en": "Tangent", "formula": r"\(\tan x = \frac{\sin x}{\cos x}\)", "desc_kk": "Синус пен косинус қатынасы", "desc_en": "Ratio of sin and cos"},
    {"grade": 9, "topic": "Тригонометрия", "name_kk": "Қос бұрыш синусы", "name_en": "Double angle sine", "formula": r"\(\sin 2x = 2\sin x \cos x\)", "desc_kk": "Қос бұрыш", "desc_en": "Double angle"},
    {"grade": 9, "topic": "Прогрессия", "name_kk": "Арифметикалық прогрессия", "name_en": "Arithmetic progression", "formula": r"\(a_n = a_1 + (n-1)d\)", "desc_kk": "n-ші мүшесі", "desc_en": "n-th term"},
    {"grade": 9, "topic": "Прогрессия", "name_kk": "Арифм. прогрессия қосындысы", "name_en": "AP sum", "formula": r"\(S_n = \frac{a_1 + a_n}{2} \cdot n\)", "desc_kk": "Алғашқы n мүше қосындысы", "desc_en": "Sum of first n terms"},
    {"grade": 9, "topic": "Прогрессия", "name_kk": "Геометриялық прогрессия", "name_en": "Geometric progression", "formula": r"\(b_n = b_1 \cdot q^{n-1}\)", "desc_kk": "n-ші мүшесі", "desc_en": "n-th term"},
    {"grade": 10, "topic": "Логарифм", "name_kk": "Логарифм анықтамасы", "name_en": "Logarithm definition", "formula": r"\(\log_a b = c \Leftrightarrow a^c = b\)", "desc_kk": "a > 0, a ≠ 1, b > 0", "desc_en": "a>0, a≠1, b>0"},
    {"grade": 10, "topic": "Логарифм", "name_kk": "Көбейтінді логарифмі", "name_en": "Log of product", "formula": r"\(\log_a(bc) = \log_a b + \log_a c\)", "desc_kk": "Логарифм қасиеті", "desc_en": "Log property"},
    {"grade": 10, "topic": "Логарифм", "name_kk": "Дәреже логарифмі", "name_en": "Log of power", "formula": r"\(\log_a(b^c) = c \cdot \log_a b\)", "desc_kk": "Логарифм қасиеті", "desc_en": "Log property"},
    {"grade": 10, "topic": "Логарифм", "name_kk": "Негізгі логарифмдік теңдік", "name_en": "Fundamental log identity", "formula": r"\(a^{\log_a b} = b\)", "desc_kk": "Негізгі теңдік", "desc_en": "Fundamental identity"},
    {"grade": 10, "topic": "Көрсеткіштік", "name_kk": "Көрсеткіштік теңдеу", "name_en": "Exponential equation", "formula": r"\(a^x = b \Rightarrow x = \log_a b\)", "desc_kk": "Шешім", "desc_en": "Solution"},
    {"grade": 11, "topic": "Туынды", "name_kk": "Дәрежелік функция туындысы", "name_en": "Power rule", "formula": r"\((x^n)' = n \cdot x^{n-1}\)", "desc_kk": "Негізгі ереже", "desc_en": "Basic rule"},
    {"grade": 11, "topic": "Туынды", "name_kk": "Қосынды туындысы", "name_en": "Sum rule", "formula": r"\((f + g)' = f' + g'\)", "desc_kk": "Сызықтық қасиет", "desc_en": "Linearity"},
    {"grade": 11, "topic": "Туынды", "name_kk": "Көбейтінді туындысы", "name_en": "Product rule", "formula": r"\((uv)' = u'v + uv'\)", "desc_kk": "Көбейтінді ережесі", "desc_en": "Product rule"},
    {"grade": 11, "topic": "Туынды", "name_kk": "Бөлінді туындысы", "name_en": "Quotient rule", "formula": r"\(\left(\frac{u}{v}\right)' = \frac{u'v - uv'}{v^2}\)", "desc_kk": "Бөлінді ережесі", "desc_en": "Quotient rule"},
    {"grade": 11, "topic": "Туынды", "name_kk": "Синус туындысы", "name_en": "Derivative of sine", "formula": r"\((\sin x)' = \cos x\)", "desc_kk": "Тригонометриялық", "desc_en": "Trigonometric"},
    {"grade": 11, "topic": "Туынды", "name_kk": "Косинус туындысы", "name_en": "Derivative of cosine", "formula": r"\((\cos x)' = -\sin x\)", "desc_kk": "Тригонометриялық", "desc_en": "Trigonometric"},
    {"grade": 11, "topic": "Интеграл", "name_kk": "Дәрежелік функция интегралы", "name_en": "Power integral", "formula": r"\(\int x^n dx = \frac{x^{n+1}}{n+1} + C\)", "desc_kk": "n ≠ -1", "desc_en": "n ≠ -1"},
    {"grade": 11, "topic": "Интеграл", "name_kk": "Тұрақты интегралы", "name_en": "Constant integral", "formula": r"\(\int k \, dx = kx + C\)", "desc_kk": "k — тұрақты", "desc_en": "k — constant"},
    {"grade": 11, "topic": "Интеграл", "name_kk": "Синус интегралы", "name_en": "Integral of sine", "formula": r"\(\int \sin x \, dx = -\cos x + C\)", "desc_kk": "Тригонометриялық", "desc_en": "Trigonometric"},
    {"grade": 11, "topic": "Интеграл", "name_kk": "Косинус интегралы", "name_en": "Integral of cosine", "formula": r"\(\int \cos x \, dx = \sin x + C\)", "desc_kk": "Тригонометриялық", "desc_en": "Trigonometric"}
]

THEORY_BY_GRADE = {
    5: {
        "kk": {"theory": "5-сынып: натурал сандар, бөлшектер, геометриялық фигуралар.", "formulas": [r"\(S = a \cdot b\)", r"\(P = 2(a+b)\)"], "video_kk": "https://www.youtube.com/watch?v=NAAiQCeRr84", "video_en": "https://www.youtube.com/watch?v=H4cRbryTHBI"},
        "en": {"theory": "Grade 5: natural numbers, fractions, shapes.", "formulas": [r"\(S = a \cdot b\)", r"\(P = 2(a+b)\)"], "video_kk": "https://www.youtube.com/watch?v=NAAiQCeRr84", "video_en": "https://www.youtube.com/watch?v=H4cRbryTHBI"}
    },
    6: {
        "kk": {"theory": "6-сынып: бөлшектер, пропорциялар, пайыздар.", "formulas": [r"\(\frac{a}{b} = \frac{c}{d}\)", r"\(p\% = \frac{p}{100}\)"], "video_kk": "https://www.youtube.com/watch?v=SxvShrBJ-xo", "video_en": "https://www.youtube.com/watch?v=8ec2TW5XKZY"},
        "en": {"theory": "Grade 6: fractions, proportions, percentages.", "formulas": [r"\(\frac{a}{b} = \frac{c}{d}\)", r"\(p\% = \frac{p}{100}\)"], "video_kk": "https://www.youtube.com/watch?v=SxvShrBJ-xo", "video_en": "https://www.youtube.com/watch?v=8ec2TW5XKZY"}
    },
    7: {
        "kk": {"theory": "7-сынып: қысқаша көбейту, сызықтық теңдеулер.", "formulas": [r"\((a+b)^2 = a^2 + 2ab + b^2\)", r"\(a^2 - b^2 = (a-b)(a+b)\)"], "video_kk": "https://www.youtube.com/playlist?list=PLo4WYWDSNtbejVGlo54tu8V0_u6Dr_ka-", "video_en": "https://www.youtube.com/watch?v=0S7S6EqOnEo"},
        "en": {"theory": "Grade 7: formulas, linear equations.", "formulas": [r"\((a+b)^2 = a^2 + 2ab + b^2\)", r"\(a^2 - b^2 = (a-b)(a+b)\)"], "video_kk": "https://www.youtube.com/playlist?list=PLo4WYWDSNtbejVGlo54tu8V0_u6Dr_ka-", "video_en": "https://www.youtube.com/watch?v=0S7S6EqOnEo"}
    },
    8: {
        "kk": {"theory": "8-сынып: квадраттық теңдеулер, Пифагор теоремасы.", "formulas": [r"\(ax^2 + bx + c = 0\)", r"\(D = b^2 - 4ac\)"], "video_kk": "https://www.youtube.com/playlist?list=PLmfoppxjhoP1RTgCKx8pWY3U-bmpgaaLP", "video_en": "https://www.youtube.com/playlist?list=PLmyPRNzhmtPEoLnTqnhg-VDJ6HBx_vji2"},
        "en": {"theory": "Grade 8: quadratic equations, Pythagorean theorem.", "formulas": [r"\(ax^2 + bx + c = 0\)", r"\(D = b^2 - 4ac\)"], "video_kk": "https://www.youtube.com/playlist?list=PLmfoppxjhoP1RTgCKx8pWY3U-bmpgaaLP", "video_en": "https://www.youtube.com/playlist?list=PLmyPRNzhmtPEoLnTqnhg-VDJ6HBx_vji2"}
    },
    9: {
        "kk": {"theory": "9-сынып: тригонометрия, прогрессиялар.", "formulas": [r"\(\sin^2 x + \cos^2 x = 1\)", r"\(a_n = a_1 + (n-1)d\)"], "video_kk": "https://www.youtube.com/playlist?list=PLnKCKJL_8SFhaxQ2XI4R9FOqXDfmCHt2y", "video_en": "https://www.youtube.com/@learnmathwithanna"},
        "en": {"theory": "Grade 9: trigonometry, progressions.", "formulas": [r"\(\sin^2 x + \cos^2 x = 1\)", r"\(a_n = a_1 + (n-1)d\)"], "video_kk": "https://www.youtube.com/playlist?list=PLnKCKJL_8SFhaxQ2XI4R9FOqXDfmCHt2y", "video_en": "https://www.youtube.com/@learnmathwithanna"}
    },
    10: {
        "kk": {"theory": "10-сынып: логарифмдер, көрсеткіштік функциялар.", "formulas": [r"\(\log_a(bc) = \log_a b + \log_a c\)", r"\(a^x = b \Rightarrow x = \log_a b\)"], "video_kk": "https://www.youtube.com/playlist?list=PLnKCKJL_8SFhaxQ2XI4R9FOqXDfmCHt2y", "video_en": "https://www.youtube.com/@learnmathwithanna"},
        "en": {"theory": "Grade 10: logarithms, exponential functions.", "formulas": [r"\(\log_a(bc) = \log_a b + \log_a c\)", r"\(a^x = b \Rightarrow x = \log_a b\)"], "video_kk": "https://www.youtube.com/playlist?list=PLnKCKJL_8SFhaxQ2XI4R9FOqXDfmCHt2y", "video_en": "https://www.youtube.com/@learnmathwithanna"}
    },
    11: {
        "kk": {"theory": "11-сынып: туынды, интеграл.", "formulas": [r"\((x^n)' = n x^{n-1}\)", r"\(\int x^n dx = \frac{x^{n+1}}{n+1} + C\)"], "video_kk": "https://www.youtube.com/playlist?list=PLnKCKJL_8SFhaxQ2XI4R9FOqXDfmCHt2y", "video_en": "https://www.youtube.com/@learnmathwithanna"},
        "en": {"theory": "Grade 11: derivatives, integrals.", "formulas": [r"\((x^n)' = n x^{n-1}\)", r"\(\int x^n dx = \frac{x^{n+1}}{n+1} + C\)"], "video_kk": "https://www.youtube.com/playlist?list=PLnKCKJL_8SFhaxQ2XI4R9FOqXDfmCHt2y", "video_en": "https://www.youtube.com/@learnmathwithanna"}
    }
}

EXAMPLES_BY_GRADE = {
    5: {
        "kk": [("x + 5 = 12", "Сызықтық"), ("3x = 15", "Сызықтық"), ("x - 7 = 8", "Сызықтық"), ("2x + 4 = 10", "Сызықтық")],
        "en": [("x + 5 = 12", "Linear"), ("3x = 15", "Linear"), ("x - 7 = 8", "Linear"), ("2x + 4 = 10", "Linear")]
    },
    6: {
        "kk": [("4x - 8 = 0", "Сызықтық"), ("2x + 3 = 11", "Сызықтық"), ("5x - 10 = 0", "Сызықтық"), ("x/2 + 3 = 7", "Сызықтық")],
        "en": [("4x - 8 = 0", "Linear"), ("2x + 3 = 11", "Linear"), ("5x - 10 = 0", "Linear"), ("x/2 + 3 = 7", "Linear")]
    },
    7: {
        "kk": [("x + y = 5; x - y = 1", "Жүйе"), ("2x + 3y = 12; x - y = 1", "Жүйе"), ("3x - 7 = 14", "Сызықтық"), ("x + y = 10; x - y = 4", "Жүйе")],
        "en": [("x + y = 5; x - y = 1", "System"), ("2x + 3y = 12; x - y = 1", "System"), ("3x - 7 = 14", "Linear"), ("x + y = 10; x - y = 4", "System")]
    },
    8: {
        "kk": [("x^2 - 5x + 6 = 0", "Квадраттық"), ("x^2 - 9 = 0", "Квадраттық"), ("x^2 + 2x + 1 = 0", "Квадраттық"), ("x^2 - 7x + 12 = 0", "Квадраттық")],
        "en": [("x^2 - 5x + 6 = 0", "Quadratic"), ("x^2 - 9 = 0", "Quadratic"), ("x^2 + 2x + 1 = 0", "Quadratic"), ("x^2 - 7x + 12 = 0", "Quadratic")]
    },
    9: {
        "kk": [("x^2 - 4 > 0", "Теңсіздік"), ("x^2 - 5x + 6 = 0", "Квадраттық"), ("x^2 - 6x + 5 < 0", "Теңсіздік"), ("x^3 - 6x^2 + 11x - 6 = 0", "Полином")],
        "en": [("x^2 - 4 > 0", "Inequality"), ("x^2 - 5x + 6 = 0", "Quadratic"), ("x^2 - 6x + 5 < 0", "Inequality"), ("x^3 - 6x^2 + 11x - 6 = 0", "Polynomial")]
    },
    10: {
        "kk": [("log(x) + log(x+1) = 1", "Логарифм"), ("sin(x) = 1/2", "Тригонометрия"), ("2^x = 8", "Көрсеткіштік"), ("cos(x) = 0", "Тригонометрия")],
        "en": [("log(x) + log(x+1) = 1", "Logarithmic"), ("sin(x) = 1/2", "Trigonometric"), ("2^x = 8", "Exponential"), ("cos(x) = 0", "Trigonometric")]
    },
    11: {
        "kk": [("d/dx(x^2 + 3x)", "Туынды"), ("integral(x^2 + 1)", "Интеграл"), ("d/dx(sin(x) + x^2)", "Туынды"), ("log(x) + log(x+1) = 1", "Логарифм")],
        "en": [("d/dx(x^2 + 3x)", "Derivative"), ("integral(x^2 + 1)", "Integral"), ("d/dx(sin(x) + x^2)", "Derivative"), ("log(x) + log(x+1) = 1", "Logarithmic")]
    }
}


def generate_worksheet_problems(grade, count):
    problems = []
    for _ in range(count):
        if grade <= 6:
            a = random.randint(1, 10)
            b = random.randint(-15, 15)
            c = random.randint(-20, 20)
            sb = "+" if b >= 0 else "-"
            problems.append(f"{a}x {sb} {abs(b)} = {c}")
        elif grade <= 8:
            a = random.choice([1, 1, 1, 2])
            b = random.randint(-8, 8)
            c = random.randint(-10, 10)
            sb = "+" if b >= 0 else "-"
            sc = "+" if c >= 0 else "-"
            problems.append(f"{'' if a == 1 else a}x^2 {sb} {abs(b)}x {sc} {abs(c)} = 0")
        elif grade == 9:
            a = random.randint(1, 4)
            b = random.randint(1, 8)
            problems.append(f"{a}x^2 - {b} {random.choice(['>', '<'])} 0")
        elif grade == 10:
            a = random.choice([2, 3])
            n = random.randint(2, 4)
            problems.append(f"{a}^x = {a ** n}")
        else:
            a = random.randint(1, 5)
            b = random.randint(1, 5)
            if random.random() < 0.5:
                problems.append(f"d/dx({a}x^2 + {b}x)")
            else:
                problems.append(f"integral({a}x + {b})")
    return problems


# ============= ROUTES =============

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user = database.verify_user(username, password)
        if user:
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["role"] = user["role"]
            session["grade"] = user.get("grade", 0)
            session.setdefault("lang", "kk")
            return redirect(url_for("index"))
        return render_template("login.html", error="error")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/set_lang/<lang>")
def set_lang(lang):
    if lang in ["kk", "en"]:
        session["lang"] = lang
    return redirect(request.referrer or url_for("index"))


@app.route("/")
def index():
    if "user_id" not in session:
        return redirect(url_for("login"))
    if session.get("role") == "admin":
        return redirect(url_for("admin_panel"))
    return redirect(url_for("student_dashboard"))


@app.route("/admin")
@admin_required
def admin_panel():
    students = database.get_all_students()
    stats = database.get_all_stats()
    error = request.args.get("error")
    lang = session.get("lang", "kk")
    type_map = {
        "Сызықтық": "Linear", "Квадраттық": "Quadratic", "Туынды": "Derivative",
        "Интеграл": "Integral", "Теңдеулер жүйесі": "System", "Теңсіздік": "Inequality",
        "Логарифмдік": "Logarithmic", "Тригонометриялық": "Trigonometric",
        "Көрсеткіштік": "Exponential", "Рационал": "Rational",
        "Полиномдық (жоғары дәреже)": "Polynomial"
    }
    codes = database.get_all_class_codes()
    homework_list = database.get_all_homework()
    hw_submissions = {h["id"]: database.get_homework_submissions_count(h["id"]) for h in homework_list}
    return render_template("admin.html", students=students, stats=stats, error=error,
                           type_map=type_map, lang=lang, codes=codes,
                           homework_list=homework_list, hw_submissions=hw_submissions)


@app.route("/admin/student_history/<username>")
@admin_required
def admin_student_history(username):
    user = database.get_user(username)
    if not user:
        return jsonify({"error": "User not found"}), 404
    return jsonify(database.get_user_history(user["id"], limit=50))


@app.route("/admin/add_student", methods=["POST"])
@admin_required
def admin_add_student():
    username = request.form.get("username", "").strip()
    password = request.form.get("password", "").strip()
    grade = int(request.form.get("grade", 5))
    if not username or not password:
        return redirect(url_for("admin_panel", error="Логин және пароль толтырылуы керек"))
    if grade < 5 or grade > 11:
        return redirect(url_for("admin_panel", error="Сынып 5-11 аралығында болуы керек"))
    ok, msg = database.create_user(username, password, "student", grade)
    if not ok:
        return redirect(url_for("admin_panel", error=msg))
    return redirect(url_for("admin_panel"))


@app.route("/admin/delete/<int:uid>", methods=["POST"])
@admin_required
def admin_delete_student(uid):
    database.delete_user(uid)
    return redirect(url_for("admin_panel"))


@app.route("/admin/create_code", methods=["POST"])
@admin_required
def admin_create_code():
    code = request.form.get("code", "").strip().upper()
    grade = int(request.form.get("grade", 5))
    if code and 5 <= grade <= 11:
        database.create_class_code(code, grade)
    return redirect(url_for("admin_panel"))


@app.route("/admin/delete_code/<int:cid>", methods=["POST"])
@admin_required
def admin_delete_code(cid):
    database.delete_class_code(cid)
    return redirect(url_for("admin_panel"))


@app.route("/admin/create_homework", methods=["POST"])
@admin_required
def admin_create_homework():
    title = request.form.get("title", "Үй тапсырмасы").strip()
    equations = request.form.get("equations", "").strip()
    grade = int(request.form.get("grade", 5))
    if equations:
        database.create_homework(title, equations, grade)
    return redirect(url_for("admin_panel"))


@app.route("/admin/create_homework_json", methods=["POST"])
@admin_required
def admin_create_homework_json():
    d = request.get_json()
    title = (d.get("title") or "Үй тапсырмасы").strip()
    equations = (d.get("equations") or "").strip()
    grade = int(d.get("grade", 5))
    if not equations:
        return jsonify({"error": "Есептер жоқ"}), 400
    database.create_homework(title, equations, grade)
    return jsonify({"ok": True})


@app.route("/admin/delete_homework/<int:hid>", methods=["POST"])
@admin_required
def admin_delete_homework(hid):
    database.delete_homework(hid)
    return redirect(url_for("admin_panel"))


@app.route("/admin/analytics")
@admin_required
def admin_analytics_data():
    return jsonify({
        "by_type": database.get_analytics_by_type(),
        "weekly": database.get_weekly_activity()
    })


@app.route("/admin/worksheet", methods=["POST"])
@admin_required
def admin_worksheet():
    grade = int(request.form.get("grade", 8))
    count = int(request.form.get("count", 5))
    problems = generate_worksheet_problems(grade, count)

    def clean_answer(s):
        s = str(s).replace("$", "").replace("\\left", "").replace("\\right", "")
        s = re.sub(r'\\frac\{([^}]*)\}\{([^}]*)\}', r'\1/\2', s)
        s = s.replace("\\cdot", "*").replace("\\,", " ")
        return s

    items = []
    for p in problems:
        try:
            res = solve_problem(p, lang="kk")
            ans = ", ".join(res.get("roots", [])) if res.get("roots") else "—"
            ans = clean_answer(ans)
        except Exception:
            ans = "—"
        items.append({"problem": p, "answer": ans})
    return render_template("worksheet.html", items=items, grade=grade)


@app.route("/admin/copilot", methods=["POST"])
@admin_required
def admin_copilot():
    d = request.get_json()
    topic = (d.get("topic") or "").strip()
    grade = int(d.get("grade", 5))
    count = int(d.get("count", 5))
    if not topic:
        return jsonify({"error": "Тақырыпты жазыңыз"}), 400
    problems = ai_teacher.generate_quiz(topic, grade, count, lang=session.get("lang", "kk"))
    if not problems:
        return jsonify({"error": "AI қолжетімсіз немесе жауап алынбады"}), 500
    return jsonify({"problems": problems})


@app.route("/admin/lesson_plan", methods=["POST"])
@admin_required
def admin_lesson_plan():
    d = request.get_json()
    topic = (d.get("topic") or "").strip()
    grade = int(d.get("grade", 5))
    duration = int(d.get("duration", 45))
    if not topic:
        return jsonify({"error": "Тақырыпты жазыңыз"}), 400
    plan = ai_teacher.generate_lesson_plan(topic, grade, duration, lang=session.get("lang", "kk"))
    if not plan:
        return jsonify({"error": "AI қолжетімсіз немесе жауап алынбады"}), 500
    return jsonify({"plan": plan})


@app.route("/student")
@login_required
def student_dashboard():
    if session.get("role") == "admin":
        return redirect(url_for("admin_panel"))
    user_id = session["user_id"]
    user = database.get_user_by_id(user_id)
    if not user:
        session.clear()
        return redirect(url_for("login"))
    grade = session.get("grade", 5)
    lang = session.get("lang", "kk")
    history = database.get_user_history(user_id, limit=20)
    test_stats = database.get_user_test_stats(user_id)
    examples = EXAMPLES_BY_GRADE.get(grade, EXAMPLES_BY_GRADE[5]).get(lang, [])
    theory = THEORY_BY_GRADE.get(grade, THEORY_BY_GRADE[5]).get(lang, {})
    solved_count, achievements = database.check_achievements(user_id)
    level = database.get_user_level(user["points"])
    progress, max_progress = database.get_level_progress(user["points"])
    streak = user.get("streak", 0) or 0
    hw_list = database.get_homework_for_grade(grade)
    homework_items = []
    for h in hw_list:
        homework_items.append({
            "id": h["id"],
            "title": h["title"],
            "equations": [e.strip() for e in h["equations"].split("\n") if e.strip()],
            "submitted": database.is_homework_submitted(h["id"], user_id)
        })
    daily_fact = daily_facts.get_daily_fact(lang)
    return render_template(
        "student.html",
        grade=grade,
        history=history,
        test_stats=test_stats,
        examples=examples,
        user=user,
        theory=theory,
        solved_count=solved_count,
        achievements=achievements,
        level=level,
        progress=progress,
        max_progress=max_progress,
        streak=streak,
        homework_items=homework_items,
        formulas=FORMULAS_DB,
        daily_fact=daily_fact
    )


@app.route("/solve", methods=["POST"])
@login_required
def solve():
    data = request.get_json()
    eq = data.get("equation", "").strip()
    if not eq:
        return jsonify({"error": "Есеп енгізіңіз"}), 400
    try:
        lang = session.get("lang", "kk")
        result = solve_problem(eq, lang=lang)
        if "error" in result:
            return jsonify(result), 400
        database.save_history(session["user_id"], eq, result["type"], result["roots"], result["steps"])
        database.update_streak(session["user_id"])
        result["graph_data"] = get_graph_data(eq)
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": f"Қате: {str(e)}"}), 400


@app.route("/generate_similar", methods=["POST"])
@login_required
def generate_similar():
    data = request.get_json()
    eq = data.get("equation", "").strip()
    if not eq:
        return jsonify({"error": "Есеп берілмеді"}), 400
    return jsonify({"equation": generate_similar_problem(eq)})


@app.route("/ai_explain", methods=["POST"])
@login_required
def ai_explain():
    data = request.get_json()
    text = ai_teacher.explain_solution(
        data.get("equation", ""),
        data.get("steps", []),
        data.get("roots", []),
        lang=session.get("lang", "kk"),
        level=data.get("level", "standard")
    )
    if text is None:
        return jsonify({"ai_explanation": None, "unavailable": True})
    return jsonify({"ai_explanation": text})


@app.route("/ai_chat", methods=["POST"])
@login_required
def ai_chat():
    data = request.get_json()
    message = data.get("message", "").strip()
    if not message:
        return jsonify({"error": "Сұрақ енгізіңіз"}), 400
    answer = ai_teacher.chat_with_ai(message, data.get("equation", ""), lang=session.get("lang", "kk"))
    return jsonify({"answer": answer})


@app.route("/analyze_mistake", methods=["POST"])
@admin_required
def analyze_mistake():
    data = request.get_json()
    eq = data.get("equation", "").strip()
    correct = data.get("correct_answer", "").strip()
    student = data.get("student_answer", "").strip()
    if not eq or not correct or not student:
        return jsonify({"error": "Барлық өрістерді толтырыңыз"}), 400
    analysis = ai_teacher.analyze_mistake(eq, correct, student, lang=session.get("lang", "kk"))
    return jsonify({"analysis": analysis})


@app.route("/join_class", methods=["POST"])
@login_required
def join_class():
    data = request.get_json()
    code = data.get("code", "").strip().upper()
    cls = database.get_class_by_code(code)
    if not cls:
        return jsonify({"error": "Код табылмады"}), 404
    database.set_user_grade(session["user_id"], cls["grade"])
    session["grade"] = cls["grade"]
    return jsonify({"ok": True, "grade": cls["grade"]})


@app.route("/homework/submit", methods=["POST"])
@login_required
def homework_submit():
    data = request.get_json()
    if data.get("homework_id"):
        database.mark_homework_submitted(data["homework_id"], session["user_id"])
    return jsonify({"ok": True})


@app.route("/history")
@login_required
def history():
    return jsonify(database.get_user_history(session["user_id"]))


@app.route("/history/clear", methods=["POST"])
@login_required
def clear_history():
    database.clear_user_history(session["user_id"])
    return jsonify({"ok": True})


@app.route("/test")
@login_required
def test_page():
    grade = session.get("grade", 5)
    level = database.get_adaptive_level(session["user_id"])
    bank = TEST_BANK.get(grade, TEST_BANK[5])
    pool = bank.get(level, bank[1])
    problems = random.sample(pool, min(5, len(pool)))
    if grade <= 6:
        base = 35
    elif grade <= 8:
        base = 45
    elif grade <= 10:
        base = 60
    else:
        base = 75
    factor = {1: 1.0, 2: 0.85, 3: 0.75}.get(level, 1.0)
    time_limit = max(60, int(len(problems) * base * factor))
    return render_template(
        "test.html",
        problems=problems,
        grade=grade,
        level=level,
        level_label=LEVEL_LABELS.get(level, ""),
        time_limit=time_limit
    )


@app.route("/test/submit", methods=["POST"])
@login_required
def test_submit():
    data = request.get_json()
    answers = data.get("answers", [])
    time_spent = int(data.get("time_spent", 0))
    score, total, details = 0, len(answers), []
    for a in answers:
        correct = a.get("correct", "").replace(" ", "").lower()
        user_ans = a.get("user", "").replace(" ", "").lower()
        is_ok = correct == user_ans
        if is_ok:
            score += 1
        details.append({
            "eq": a.get("eq"),
            "correct": correct,
            "user": user_ans,
            "ok": is_ok
        })
    database.save_test(session["user_id"], score, total)
    new_level = database.update_adaptive_after_test(session["user_id"], score, total)
    medal = (
        "🥇" if score >= total * 0.9
        else "🥈" if score >= total * 0.7
        else "🥉" if score >= total * 0.5
        else "💪"
    )
    return jsonify({
        "score": score,
        "total": total,
        "medal": medal,
        "details": details,
        "level": new_level,
        "level_label": LEVEL_LABELS.get(new_level, ""),
        "time_spent": time_spent
    })


@app.route("/visualize", methods=["POST"])
@login_required
def visualize():
    data = request.get_json()
    formula = data.get("formula", "").strip()
    if not formula:
        return jsonify({"error": "Формула енгізіңіз"}), 400
    lang = session.get("lang", "kk")
    res = ai_teacher.visualize_formula(formula, lang=lang)
    if not res or not res.get("svg"):
        res = visual_helper.generate_svg(formula, lang=lang)
    return jsonify(res)

@app.route("/sw.js")
def service_worker():
    resp = app.send_static_file("sw.js")
    resp.headers["Service-Worker-Allowed"] = "/"
    resp.headers["Content-Type"] = "application/javascript"
    resp.headers["Cache-Control"] = "no-cache"
    return resp


@app.route("/favicon.ico")
def favicon():
    return app.send_static_file("icon-192x192.png")

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)