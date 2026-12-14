def generate_svg(formula, lang="kk"):
    f = formula.lower().strip()

    if "пифагор" in f or "pythagor" in f or "a^2 + b^2" in f or "a² + b²" in f:
        return _pythagoras(lang)
    if "дискриминант" in f or "discriminant" in f or "d = b" in f:
        return _discriminant(lang)
    if "(a+b)^2" in f or "(a + b)^2" in f or "(a+b)²" in f:
        return _square_sum(lang)
    if "a^2 - b^2" in f or "a² - b²" in f:
        return _diff_squares(lang)
    if "sin" in f or "cos" in f or "тригонометр" in f or "trigono" in f:
        return _unit_circle(lang)
    if "log" in f or "логарифм" in f or "logarith" in f:
        return _log_graph(lang)
    if "x^2" in f or "x²" in f or "квадрат" in f or "parabol" in f:
        return _parabola(lang)
    return _generic(formula, lang)


def _pythagoras(lang):
    title = "Пифагор теоремасы" if lang == "kk" else "Pythagorean Theorem"
    expl = ("Тікбұрышты үшбұрыштың катеттерінің квадраттарының қосындысы гипотенузаның квадратына тең: "
            "$a^2 + b^2 = c^2$. Суретте a және b катеттеріне салынған шаршылардың аудандары "
            "гипотенуза c-ға салынған үлкен шаршының ауданына тең екені көрсетілген." if lang == "kk"
            else "In a right triangle, the sum of the squares of the legs equals the square of the hypotenuse: "
                 "$a^2 + b^2 = c^2$. The areas of the squares on legs a and b add up to the area of the square on c.")
    svg = """<svg viewBox="0 0 480 380" xmlns="http://www.w3.org/2000/svg">
      <rect width="480" height="380" fill="#f8fafc"/>
      <!-- Square on leg a (bottom) -->
      <rect x="150" y="230" width="150" height="110" fill="#93c5fd" stroke="#1d4ed8" stroke-width="2"/>
      <text x="225" y="292" font-size="18" text-anchor="middle" fill="#1e3a8a" font-weight="bold">a²</text>
      <!-- Square on leg b (right) -->
      <rect x="300" y="120" width="110" height="110" fill="#c4b5fd" stroke="#6d28d9" stroke-width="2"/>
      <text x="355" y="182" font-size="18" text-anchor="middle" fill="#4c1d95" font-weight="bold">b²</text>
      <!-- Square on hypotenuse c (tilted) -->
      <polygon points="150,230 300,120 440,60 290,170" fill="#fde68a" stroke="#b45309" stroke-width="2"/>
      <text x="295" y="120" font-size="18" text-anchor="middle" fill="#92400e" font-weight="bold">c²</text>
      <!-- Triangle -->
      <polygon points="150,230 300,230 300,120" fill="#fff" stroke="#111827" stroke-width="3"/>
      <rect x="282" y="212" width="18" height="18" fill="none" stroke="#111827" stroke-width="2"/>
      <text x="225" y="255" font-size="16" text-anchor="middle" fill="#111827">a</text>
      <text x="318" y="175" font-size="16" fill="#111827">b</text>
      <text x="210" y="160" font-size="16" fill="#111827">c</text>
    </svg>"""
    return {"title": title, "explanation": expl, "svg": svg}


def _discriminant(lang):
    title = "Дискриминант" if lang == "kk" else "Discriminant"
    expl = ("Дискриминант $D = b^2 - 4ac$ квадраттық теңдеудің түбірлер санын анықтайды. "
            "$D > 0$ — екі түбір; $D = 0$ — бір түбір; $D < 0$ — нақты түбір жоқ." if lang == "kk"
            else "The discriminant $D = b^2 - 4ac$ determines the number of roots. "
                 "$D>0$: two roots; $D=0$: one; $D<0$: none.")
    svg = """<svg viewBox="0 0 480 320" xmlns="http://www.w3.org/2000/svg">
      <rect width="480" height="320" fill="#f8fafc"/>
      <line x1="30" y1="180" x2="450" y2="180" stroke="#64748b" stroke-width="2"/>
      <!-- D > 0 -->
      <text x="100" y="40" font-size="16" text-anchor="middle" font-weight="bold" fill="#16a34a">D &gt; 0</text>
      <circle cx="70" cy="180" r="7" fill="#16a34a"/><text x="70" y="210" font-size="13" text-anchor="middle">x₁</text>
      <circle cx="130" cy="180" r="7" fill="#16a34a"/><text x="130" y="210" font-size="13" text-anchor="middle">x₂</text>
      <path d="M45 100 Q100 240 155 100" fill="none" stroke="#16a34a" stroke-width="3"/>
      <!-- D = 0 -->
      <text x="240" y="40" font-size="16" text-anchor="middle" font-weight="bold" fill="#f59e0b">D = 0</text>
      <circle cx="240" cy="180" r="7" fill="#f59e0b"/><text x="240" y="210" font-size="13" text-anchor="middle">x</text>
      <path d="M185 90 Q240 210 295 90" fill="none" stroke="#f59e0b" stroke-width="3"/>
      <!-- D < 0 -->
      <text x="380" y="40" font-size="16" text-anchor="middle" font-weight="bold" fill="#dc2626">D &lt; 0</text>
      <path d="M325 110 Q380 160 435 110" fill="none" stroke="#dc2626" stroke-width="3"/>
      <text x="380" y="230" font-size="13" text-anchor="middle" fill="#dc2626">түбір жоқ / no roots</text>
    </svg>"""
    return {"title": title, "explanation": expl, "svg": svg}


def _parabola(lang):
    title = "Парабола (x²)" if lang == "kk" else "Parabola (x²)"
    expl = ("$y = x^2$ функциясының графигі — U тәрізді парабола. Оның төбесі $(0; 0)$ нүктесінде, "
            "және ол симметриялық қисық." if lang == "kk"
            else "The graph of $y = x^2$ is a U-shaped parabola with vertex at $(0; 0)$; it is symmetric.")
    svg = """<svg viewBox="0 0 420 360" xmlns="http://www.w3.org/2000/svg">
      <rect width="420" height="360" fill="#f8fafc"/>
      <line x1="20" y1="280" x2="400" y2="280" stroke="#64748b" stroke-width="2"/>
      <line x1="210" y1="20" x2="210" y2="340" stroke="#64748b" stroke-width="2"/>
      <path d="M110 20 Q210 560 310 20" fill="none" stroke="#3b82f6" stroke-width="4"/>
      <circle cx="210" cy="280" r="6" fill="#ef4444"/>
      <text x="220" y="275" font-size="13" fill="#ef4444">(0;0)</text>
      <text x="395" y="270" font-size="13" fill="#64748b">x</text>
      <text x="218" y="30" font-size="13" fill="#64748b">y</text>
      <text x="290" y="90" font-size="18" font-weight="bold" fill="#1d4ed8">y = x²</text>
    </svg>"""
    return {"title": title, "explanation": expl, "svg": svg}


def _square_sum(lang):
    title = "Қосындының квадраты" if lang == "kk" else "Square of sum"
    expl = ("$(a+b)^2 = a^2 + 2ab + b^2$. Үлкен шаршының ауданы $(a+b)^2$, ал ол екі кіші шаршы "
            "$a^2, b^2$ және екі тіктөртбұрыш $ab$-дан құралады." if lang == "kk"
            else "$(a+b)^2 = a^2 + 2ab + b^2$. A big square of side $(a+b)$ decomposes into two squares $a^2, b^2$ and two rectangles $ab$.")
    svg = """<svg viewBox="0 0 380 340" xmlns="http://www.w3.org/2000/svg">
      <rect width="380" height="340" fill="#f8fafc"/>
      <rect x="60" y="50" width="160" height="160" fill="#93c5fd" stroke="#1d4ed8" stroke-width="2"/>
      <rect x="220" y="50" width="100" height="160" fill="#fde68a" stroke="#b45309" stroke-width="2"/>
      <rect x="60" y="210" width="160" height="100" fill="#fde68a" stroke="#b45309" stroke-width="2"/>
      <rect x="220" y="210" width="100" height="100" fill="#c4b5fd" stroke="#6d28d9" stroke-width="2"/>
      <text x="140" y="140" font-size="22" text-anchor="middle" font-weight="bold">a²</text>
      <text x="270" y="140" font-size="22" text-anchor="middle" font-weight="bold">ab</text>
      <text x="140" y="270" font-size="22" text-anchor="middle" font-weight="bold">ab</text>
      <text x="270" y="270" font-size="22" text-anchor="middle" font-weight="bold">b²</text>
      <text x="190" y="35" font-size="16" text-anchor="middle" fill="#1e293b">a + b</text>
    </svg>"""
    return {"title": title, "explanation": expl, "svg": svg}


def _diff_squares(lang):
    title = "Квадраттар айырмасы" if lang == "kk" else "Difference of squares"
    expl = ("$a^2 - b^2 = (a-b)(a+b)$. Үлкен шаршыдан кіші шаршыны алып тастағанда қалатын фигураны "
            "екі тіктөртбұрыш ретінде көрсетуге болады." if lang == "kk"
            else "$a^2 - b^2 = (a-b)(a+b)$. Cutting a small square from a big one leaves two rectangles.")
    svg = """<svg viewBox="0 0 420 320" xmlns="http://www.w3.org/2000/svg">
      <rect width="420" height="320" fill="#f8fafc"/>
      <rect x="60" y="50" width="200" height="200" fill="#bfdbfe" stroke="#1d4ed8" stroke-width="2"/>
      <rect x="180" y="170" width="80" height="80" fill="#fee2e2" stroke="#dc2626" stroke-width="2" stroke-dasharray="6,4"/>
      <text x="150" y="150" font-size="20" text-anchor="middle" font-weight="bold" fill="#1e3a8a">a²</text>
      <text x="220" y="220" font-size="16" text-anchor="middle" fill="#dc2626">b²</text>
      <text x="340" y="120" font-size="18" text-anchor="middle" fill="#111827">= (a−b)(a+b)</text>
    </svg>"""
    return {"title": title, "explanation": expl, "svg": svg}


def _unit_circle(lang):
    title = "Тригонометриялық бірлік шеңбер" if lang == "kk" else "Trigonometric unit circle"
    expl = ("Бірлік шеңберде $\\sin^2 x + \\cos^2 x = 1$. Бұрыштың косинусы — горизонталь координат, "
            "синусы — вертикаль координат." if lang == "kk"
            else "On the unit circle $\\sin^2 x + \\cos^2 x = 1$. Cosine is the x-coordinate, sine is the y-coordinate.")
    svg = """<svg viewBox="0 0 400 360" xmlns="http://www.w3.org/2000/svg">
      <rect width="400" height="360" fill="#f8fafc"/>
      <line x1="20" y1="180" x2="380" y2="180" stroke="#64748b" stroke-width="2"/>
      <line x1="200" y1="20" x2="200" y2="340" stroke="#64748b" stroke-width="2"/>
      <circle cx="200" cy="180" r="120" fill="none" stroke="#3b82f6" stroke-width="3"/>
      <line x1="200" y1="180" x2="280" y2="95" stroke="#8b5cf6" stroke-width="3"/>
      <line x1="280" y1="95" x2="280" y2="180" stroke="#dc2626" stroke-width="3"/>
      <line x1="200" y1="180" x2="280" y2="180" stroke="#16a34a" stroke-width="3"/>
      <circle cx="280" cy="95" r="5" fill="#8b5cf6"/>
      <text x="285" y="165" font-size="14" fill="#16a34a">cos x</text>
      <text x="285" y="135" font-size="14" fill="#dc2626">sin x</text>
      <text x="225" y="130" font-size="14" fill="#8b5cf6">1</text>
    </svg>"""
    return {"title": title, "explanation": expl, "svg": svg}


def _log_graph(lang):
    title = "Логарифм графигі" if lang == "kk" else "Logarithm graph"
    expl = ("$y = \\log_a x$ және $y = a^x$ — өзара кері функциялар. Олардың графиктері "
            "$y = x$ түзуіне қатысты симметриялы." if lang == "kk"
            else "$y=\\log_a x$ and $y=a^x$ are inverse functions; their graphs are symmetric across $y=x$.")
    svg = """<svg viewBox="0 0 400 360" xmlns="http://www.w3.org/2000/svg">
      <rect width="400" height="360" fill="#f8fafc"/>
      <line x1="20" y1="300" x2="380" y2="300" stroke="#64748b" stroke-width="2"/>
      <line x1="60" y1="20" x2="60" y2="340" stroke="#64748b" stroke-width="2"/>
      <line x1="60" y1="300" x2="360" y2="30" stroke="#94a3b8" stroke-width="1.5" stroke-dasharray="5,5"/>
      <path d="M70 295 Q120 200 360 50" fill="none" stroke="#3b82f6" stroke-width="3"/>
      <path d="M65 60 Q150 150 355 290" fill="none" stroke="#16a34a" stroke-width="3"/>
      <text x="310" y="70" font-size="14" fill="#3b82f6">y = aˣ</text>
      <text x="300" y="270" font-size="14" fill="#16a34a">y = logₐ x</text>
      <text x="340" y="45" font-size="12" fill="#64748b">y = x</text>
    </svg>"""
    return {"title": title, "explanation": expl, "svg": svg}


def _generic(formula, lang):
    title = "Формула визуализациясы" if lang == "kk" else "Formula visualization"
    expl = ("Бұл формуланың мағынасы: ол шамалар арасындағы байланысты сипаттайды. "
            "Оны график, диаграмма немесе геометриялық фигура арқылы түсінуге болады." if lang == "kk"
            else "This formula describes a relation between quantities. It can be visualized via a graph or geometric shape.")
    safe = (formula or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    svg = f"""<svg viewBox="0 0 460 300" xmlns="http://www.w3.org/2000/svg">
      <rect width="460" height="300" fill="#f8fafc"/>
      <rect x="40" y="40" width="380" height="220" rx="18" fill="#eff6ff" stroke="#93c5fd" stroke-width="2"/>
      <text x="230" y="160" font-size="26" text-anchor="middle" fill="#1e40af" font-weight="bold" font-family="Segoe UI, Arial">{safe}</text>
      <text x="230" y="210" font-size="14" text-anchor="middle" fill="#64748b">AI Math Teacher — visual</text>
    </svg>"""
    return {"title": title, "explanation": expl, "svg": svg}