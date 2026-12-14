from datetime import date

FACTS = [
    {"emoji": "0️⃣", "kk": "0! = 1. Себебі бос көбейтінді 1-ге тең деп қабылданған — сол себепті комбинаторикада да 0! = 1.", "en": "0! = 1, because an empty product is defined as 1 — essential in combinatorics."},
    {"emoji": "🔢", "kk": "1-ден 100-ге дейінгі сандардың қосындысы 5050. Карл Гаусс мұны 9 жасында лезде есептеп шыққан.", "en": "The sum from 1 to 100 is 5050. Carl Gauss found it instantly at age 9."},
    {"emoji": "🟣", "kk": "π саны — иррационал сан. Оның ондық жазылуы ешқашан қайталанбайды және шексіз.", "en": "π is irrational — its decimal expansion never repeats and goes on forever."},
    {"emoji": "📐", "kk": "Пифагор теоремасында 2000 жылдан астам уақыт бойы 400-ден астам түрлі дәлел табылған.", "en": "There are over 400 known proofs of the Pythagorean theorem."},
    {"emoji": "📜", "kk": "«Алгебра» сөзі атақты ғалым Әл-Хорезмидің «Ал-Жәбр» еңбегінен шыққан.", "en": "The word 'algebra' comes from Al-Khwarizmi's book 'Al-Jabr'."},
    {"emoji": "🧮", "kk": "9-ға бөлінгіштік белгісі: санның цифрлары қосындысы 9-ға бөлінсе, сан да 9-ға бөлінеді.", "en": "Divisibility by 9: if the sum of digits is divisible by 9, the number is too."},
    {"emoji": "♾️", "kk": "Шексіздік белгісін (∞) алғаш рет 1655 жылы Джон Валлис қолданған.", "en": "The infinity symbol (∞) was first used by John Wallis in 1655."},
    {"emoji": "📄", "kk": "Қағазды 42 рет бүктеуге болатын болса, оның қалыңдығы Жерден Айға дейінгі қашықтықтан асып түсер еді.", "en": "If you could fold a paper 42 times, it would reach beyond the Moon."},
    {"emoji": "🔺", "kk": "Үшбұрыштың барлық бұрыштарының қосындысы әрқашан 180°-қа тең.", "en": "The sum of angles in any triangle is always 180°."},
    {"emoji": "✨", "kk": "Алтын қима φ ≈ 1.618. Ол табиғатта, архитектурада және өнерде кеңінен кездеседі.", "en": "The golden ratio φ ≈ 1.618 appears throughout nature, art and architecture."},
    {"emoji": "🧩", "kk": "142857 — сиқырлы сан. Оны 1-ден 6-ға дейін көбейтсеңіз, сол цифрлардың әртүрлі реттелуі шығады.", "en": "142857 is a cyclic number: multiplying by 1–6 gives rotations of the same digits."},
    {"emoji": "🔢", "kk": "1729 = 1³ + 12³ = 9³ + 10³ — екі түрлі куб қосындысы ретінде жазылатын ең кіші сан.", "en": "1729 = 1³+12³ = 9³+10³ — the smallest number expressible as a sum of two cubes in two ways."},
    {"emoji": "📊", "kk": "Нөлдің тарихы 5 мың жылдан астам. Оны алғаш рет ежелгі Үндістанда тұрақты сан ретінде қолданған.", "en": "Zero as a number was first used systematically in ancient India."},
    {"emoji": "🌀", "kk": "Мёбиус жолағы — тек бір жағы бар бет. Оны қағаздан жасап, қаламмен сызып көруге болады.", "en": "The Möbius strip is a surface with only one side — you can draw a line along its center without lifting the pen."},
    {"emoji": "🕰️", "kk": "Шеңбер 360°-қа бөлінгені — ежелгі вавилондықтардың 60-тық санау жүйесінен қалған мұра.", "en": "Dividing a circle into 360° comes from the ancient Babylonian base-60 system."},
    {"emoji": "🐇", "kk": "Фибоначчи сандары (1, 1, 2, 3, 5, 8...) күнбағыс тұқымдарының спиральді санында кездеседі.", "en": "Fibonacci numbers (1, 1, 2, 3, 5, 8...) appear in sunflower seed spirals."},
    {"emoji": "🎯", "kk": "Пифагорлық үштіктер: 3² + 4² = 5², 5² + 12² = 13², 7² + 24² = 25².", "en": "Pythagorean triples: 3²+4²=5², 5²+12²=13², 7²+24²=25²."},
    {"emoji": "🔬", "kk": "Ферманың Үлкен теоремасын 350 жылдан астам уақыт ешкім дәлелдей алмаған, тек 1994 жылы Эндрю Уайлс дәлелдеді.", "en": "Fermat's Last Theorem remained unproven for over 350 years, until Andrew Wiles in 1994."},
    {"emoji": "🧠", "kk": "Математика — барлық ғылымдардың негізі. Оны «ғылымдар патшасы» деп атаған Карл Фридрих Гаусс.", "en": "Carl Friedrich Gauss called mathematics 'the queen of sciences'."},
    {"emoji": "📈", "kk": "Логарифм кестелерін алғашқы рет 1614 жылы Джон Непер жасаған.", "en": "The first logarithm tables were published by John Napier in 1614."},
    {"emoji": "🎲", "kk": "Ықтималдық теориясы алғашында құмар ойындарды талдау үшін пайда болған.", "en": "Probability theory originated from analyzing games of chance."},
    {"emoji": "🌐", "kk": "Топологияда кофе кесесі мен пончик (тор) — бірдей пішін, өйткені екеуінде де бір тесік бар.", "en": "In topology, a coffee cup and a donut are the same shape — both have one hole."},
    {"emoji": "⚡", "kk": "2¹⁰ ≈ 10³ (1024 ≈ 1000). Сол себепті информатикада 1 КБ = 1024 байт деп қабылданған.", "en": "2¹⁰ ≈ 10³ (1024 ≈ 1000), which is why 1 KB = 1024 bytes."},
    {"emoji": "🔺", "kk": "Тригонометрия сөзі грек тілінен шыққан: «trigonon» (үшбұрыш) + «metron» (өлшеу).", "en": "'Trigonometry' comes from Greek 'trigonon' (triangle) + 'metron' (measure)."},
    {"emoji": "🧮", "kk": "Рим цифрларында 0 жоқ. Олар 0-ді қолданбағандықтан, үлкен сандарды жазу қиын болған.", "en": "Roman numerals had no zero, which made arithmetic harder."},
    {"emoji": "🔁", "kk": "3n+1 (Коллатц) есебі әлі күнге дейін шешілмеген: кез келген натурал саннан 1-ге жетуге бола ма?", "en": "The 3n+1 (Collatz) conjecture is still open: does every integer eventually reach 1?"},
    {"emoji": "📉", "kk": "Туынды ұғымын Ньютон мен Лейбниц бір-біріне тәуелсіз, бір мезгілде дерлік ашқан.", "en": "Calculus was discovered independently by Newton and Leibniz."},
    {"emoji": "🧊", "kk": "Кватерниондар 3D графикада, робототехникада және ғарыштық бағдарлауда кеңінен қолданылады.", "en": "Quaternions are widely used in 3D graphics, robotics, and spacecraft orientation."},
    {"emoji": "🔢", "kk": "1089 × 9 = 9801. Яғни 1089-ды 9-ға көбейтсеңіз, цифрлары керісінше айналады!", "en": "1089 × 9 = 9801 — the digits reverse!"},
    {"emoji": "🎓", "kk": "Евклидтің «Бастамалары» — тарихтағы ең танымал геометрия кітабы. Ол 2000 жылдан астам оқулық болған.", "en": "Euclid's 'Elements' was the standard geometry textbook for over 2000 years."},
]

def get_daily_fact(lang="kk"):
    idx = date.today().toordinal() % len(FACTS)
    fact = FACTS[idx]
    return {
        "emoji": fact["emoji"],
        "text": fact["en"] if lang == "en" else fact["kk"],
        "day": idx + 1,
        "total": len(FACTS),
    }