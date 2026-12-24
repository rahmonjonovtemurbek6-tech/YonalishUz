from django.core.management.base import BaseCommand
from courses.models import Dars, Kurs, Soha
from learning.models import Achievement, ExerciseQuestion, ExerciseSet


class Command(BaseCommand):
    help = 'YonalishUZ uchun boshlangʻich sohalar, kurslar, darslar, mashqlar va yutuqlarni yaratadi'

    def handle(self, *args, **options):
        fields_data = [
            ('dev', 'Dasturlash', '💻', 'Python, JavaScript, Web va mobil dasturlash asoslari', 1),
            ('lang', 'Tillar', '🌐', 'Ingliz tili, IELTS, rus va boshqa xorijiy tillar', 2),
            ('design', 'Dizayn', '🎨', 'UI/UX dizayn, grafik dizayn va Figma amaliyoti', 3),
            ('biz', 'Biznes', '📈', 'Tadbirkorlik, marketing va loyiha boshqaruvi', 4),
            ('science', 'Fan va texnologiyalar', '🔬', 'Matematika, fizika, sunʼiy intellekt va maʼlumotlar tahlili', 5),
            ('other', 'Boshqa sohalar', '📚', 'Shaxsiy rivojlanish, nutq madaniyati va yumshoq koʻnikmalar', 6),
        ]

        soha_map = {}
        for code, nomi, emoji, tavsifi, tartib in fields_data:
            obj = Soha.objects.filter(field_code=code).first()
            if not obj:
                obj = Soha.objects.create(
                    field_code=code, nomi=nomi, emoji=emoji, tavsifi=tavsifi, tartib=tartib
                )
            else:
                if not obj.emoji:
                    obj.emoji = emoji
                if not obj.tavsifi:
                    obj.tavsifi = tavsifi
                obj.save()
            soha_map[code] = obj

        courses_data = [
            (
                'dev', 'Python dasturlash asoslari', 'beginner', '4 hafta', 'Azizbek Karimov',
                'Noldan Python tilida dasturlash: oʻzgaruvchilar, shartlar, sikllar va funksiyalar.',
                [
                    ('Python bilan tanishuv va oʻrnatish', 'https://www.youtube.com/watch?v=kqtD5dpn9C8', 15, 25,
                     'Python — oʻrganish uchun eng qulay va kuchli dasturlash tillaridan biridir.\n\nUshbu darsda Python muhitini sozlash va birinchi "Salom, dunyo!" dasturini yozishni oʻrganasiz.'),
                    ('Oʻzgaruvchilar va maʼlumot turlari', 'https://www.youtube.com/watch?v=khKv-8q7YmY', 20, 25,
                     'int, float, str, bool maʼlumot turlari hamda ulardan amaliy foydalanish qoidalari.'),
                    ('Shart operatorlari (if / elif / else)', 'https://www.youtube.com/watch?v=DZwmZ8Usvnk', 20, 30,
                     'Dasturda mantiqiy qarorlar qabul qilish uchun shart operatorlaridan foydalanish.'),
                ],
            ),
            (
                'dev', 'Vue.js 3 bilan zamonaviy Frontend', 'intermediate', '6 hafta', 'Madina Rustamova',
                'Komponentlar, reaktivlik, Vue Router va REST API bilan ishlash.',
                [
                    ('Vue 3 Composition API asoslari', 'https://www.youtube.com/watch?v=YrxBCBibVo0', 25, 30,
                     'ref, reactive va computed yordamida tezkor foydalanuvchi interfeyslarini yaratish.'),
                    ('Backend bilan API orqali bogʻlanish', 'https://www.youtube.com/watch?v=F7PLPJqVgs4', 25, 35,
                     'fetch va JWT tokenlar yordamida xavfsiz maʼlumot almashish.'),
                ],
            ),
            (
                'lang', 'Ingliz tili: Kundalik va IT muloqot', 'beginner', '8 hafta', 'Nilufar Tursunova',
                'Grammatika, soʻz boyligi va ish suhbatlari uchun amaliy ingliz tili.',
                [
                    ('Present Simple va kundalik iboralar', 'https://www.youtube.com/watch?v=nvVdIJ0las0', 18, 25,
                     'Har kungi odatlar va faktlarni ingliz tilida toʻgʻri ifodalash qoidalari.'),
                    ('Texnik intervyuda oʻzini tanishtirish', 'https://www.youtube.com/watch?v=HG68Ymazo18', 22, 30,
                     'IT kompaniyalarda ingliz tilida oʻzingiz va tajribangiz haqida gapirish.'),
                ],
            ),
            (
                'design', 'UI/UX Dizayn va Figma asoslari', 'beginner', '5 hafta', 'Jasur Alimov',
                'Foydalanuvchi interfeysi, ranglar tizimi, tipografika va prototiplash.',
                [
                    ('UI va UX oʻrtasidagi farq', 'https://www.youtube.com/watch?v=c9Wg6Cb_YlU', 15, 25,
                     'Foydalanuvchi tajribasi (UX) va vizual interfeys (UI) tamoyillari.'),
                    ('Figma komponentlari va Auto Layout', 'https://www.youtube.com/watch?v=FTFaQWZBqQ8', 25, 30,
                     'Moslashuvchan dizayn tizimini yaratish boʻyicha amaliy mashgʻulot.'),
                ],
            ),
            (
                'biz', 'Raqamli marketing va Startap boshqaruvi', 'intermediate', '4 hafta', 'Sardorbek Qodirov',
                'Bozorni tahlil qilish, mahsulot strategiyasi va mijozlarni jalb qilish.',
                [
                    ('MVP nima va startapni qanday boshlash kerak?', 'https://www.youtube.com/watch?v=QRZ_l7cVzzU', 20, 25,
                     'Minimal hayotiy mahsulot (MVP) yaratish va ilk foydalanuvchilarni topish.'),
                ],
            ),
            (
                'science', 'Matematika va Mantiqiy fikrlash', 'beginner', '6 hafta', 'Prof. Dilshod Mahmudov',
                'Dasturlash va muhandislik uchun zarur matematika hamda algoritmik mantiq.',
                [
                    ('Toʻplamlar va mantiqiy amallar', 'https://www.youtube.com/watch?v=tyDKR4FG3Yw', 20, 30,
                     'AND, OR, NOT mantiqiy amallari va ularning algoritmlardagi oʻrni.'),
                ],
            ),
            (
                'other', 'Vaqtni boshqarish va Samarali oʻqish', 'beginner', '2 hafta', 'Kamola Ahmadjonova',
                'Pomodoro texnikasi, diqqatni jamlash va doimiy oʻsish odatlari.',
                [
                    ('Pomodoro va chuqur diqqat usuli', 'https://www.youtube.com/watch?v=mNBmG24djoY', 12, 20,
                     'Kuniga 30-60 daqiqa samarali oʻqish orqali katta natijalarga erishish sirlari.'),
                ],
            ),
        ]

        kurs_map = {}
        for field_code, title, level, duration, teacher, desc, lessons in courses_data:
            kurs, created = Kurs.objects.get_or_create(
                nomi=title,
                defaults={
                    'soha': soha_map[field_code],
                    'daraja': level,
                    'davomiyligi': duration,
                    'oqituvchi': teacher,
                    'tavsifi': desc,
                    'is_published': True,
                },
            )
            kurs_map[title] = kurs
            if created or not kurs.darslar.exists():
                for idx, (l_title, l_vid, l_min, l_xp, l_text) in enumerate(lessons, start=1):
                    Dars.objects.get_or_create(
                        kurs=kurs,
                        nomi=l_title,
                        defaults={
                            'video': l_vid,
                            'davomiyligi_min': l_min,
                            'xp_reward': l_xp,
                            'matn': l_text,
                            'tartib': idx,
                        },
                    )

        # 5 xil turdagi mashqlar va savollar
        exercises_data = [
            (
                'Python asoslari: Variantli test',
                'quiz',
                'dev',
                'Python dasturlash asoslari',
                0, 10, 15,
                'Python sintaksisi va asosiy maʼlumot turlari boʻyicha bilimingizni sinang.',
                [
                    ('quiz', 'Python-da ekranga matn chiqarish uchun qaysi funksiya ishlatiladi?',
                     ['echo()', 'print()', 'console.log()', 'write()'], '1',
                     'Python-da konsolga maʼlumot chiqarish uchun print() funksiyasidan foydalaniladi.', ''),
                    ('quiz', 'Quyidagilardan qaysi biri butun son (integer) turiga kiradi?',
                     ['"42"', '42.0', '42', 'True'], '2',
                     'Qoʻshtirnoqsiz va kasr nuqtasiz yozilgan 42 qiymati int (butun son) hisoblanadi.', ''),
                    ('quiz', 'Python-da roʻyxat (list) qaysi qavslar bilan yaratiladi?',
                     ['()', '{}', '[]', '<>'], '2',
                     'Roʻyxatlar kvadrat qavslar [] ichida yoziladi, masalan: [1, 2, 3].', ''),
                ],
            ),
            (
                'Ingliz tili: Boʻsh joyni toʻldirish',
                'fill',
                'lang',
                'Ingliz tili: Kundalik va IT muloqot',
                0, 12, 15,
                'Jumladagi tushirib qoldirilgan soʻzni toʻgʻri yozing yoki tanlang.',
                [
                    ('fill', 'I ___ to school every day.',
                     ['go', 'goes', 'went', 'going'], 'go',
                     '"I" olmoshi bilan Present Simple zamonida feʼlning asosiy shakli "go" ishlatiladi.', 'Men har kuni maktabga boraman.'),
                    ('fill', 'She ___ a talented software engineer.',
                     ['am', 'is', 'are', 'be'], 'is',
                     'Uchinchi shaxs birlik (She/He/It) bilan "is" bogʻlovchi feʼli keladi.', 'U iqtidorli dasturchi.'),
                    ('fill', 'Python-da funksiya eʼlon qilish uchun ___ kalit soʻzi ishlatiladi.',
                     [], 'def',
                     'Python-da funksiyalar "def" (define) kalit soʻzi yordamida yaratiladi.', '3 harfli kalit soʻz'),
                ],
            ),
            (
                'Soʻzlarni toʻgʻri tartiblash mashqi',
                'order',
                'lang',
                'Ingliz tili: Kundalik va IT muloqot',
                0, 15, 20,
                'Berilgan soʻzlardan grammatik jihatdan toʻgʻri gap tuzing.',
                [
                    ('order', 'Gapni tuzing: "U har kuni ertalab qahva ichadi."',
                     ['coffee', 'She', 'morning', 'drinks', 'the', 'always', 'in'],
                     'She always drinks coffee in the morning',
                     'Ega (She) + ravish (always) + feʼl (drinks) + toʻldiruvchi (coffee) + vaqt (in the morning).', ''),
                    ('order', 'Gapni tuzing: "Men har kuni dasturlashni oʻrganaman."',
                     ['day', 'programming', 'learn', 'every', 'I'],
                     'I learn programming every day',
                     'Ingliz tilida odatiy tartib: Ega (I) + Feʼl (learn) + Toʻldiruvchi (programming) + Vaqt (every day).', ''),
                ],
            ),
            (
                'Dasturlash va UI/UX: Savol-javob',
                'qa',
                'dev',
                'Vue.js 3 bilan zamonaviy Frontend',
                0, 15, 20,
                'Savollarga qisqa va aniq javob yozing.',
                [
                    ('qa', 'HTML nimaning qisqartmasi?',
                     [], 'HyperText Markup Language',
                     'HTML — HyperText Markup Language (Gipermatnli belgilash tili) degan maʼnoni anglatadi.', 'Inglizcha toʻliq nomi'),
                    ('qa', 'CSS veb-sahifada nima uchun ishlatiladi?',
                     [], 'dizayn|uslub|bezash|koʻrinish|style',
                     'CSS sahifa elementlarining ranglari, shriftlari, joylashuvi va umumiy dizaynini belgilash uchun ishlatiladi.', 'Sahifaning tashqi koʻrinishi'),
                ],
            ),
            (
                'Tezkor bilim sinovi (Vaqtli test)',
                'timed',
                'dev',
                'Python dasturlash asoslari',
                90, 15, 25,
                '90 soniya ichida barcha savollarga toʻgʻri javob berishga harakat qiling!',
                [
                    ('quiz', 'HTTP soʻrovlarida maʼlumot olish uchun qaysi metod ishlatiladi?',
                     ['POST', 'GET', 'DELETE', 'PATCH'], '1',
                     'GET metodi serverdan maʼlumot olish uchun ishlatiladi.', ''),
                    ('quiz', 'JWT token nimaga xizmat qiladi?',
                     ['Rasmlarni siqish', 'Foydalanuvchini autentifikatsiya qilish', 'Maʼlumotlar bazasini zaxiralash', 'CSS kompilyatsiya qilish'], '1',
                     'JWT (JSON Web Token) foydalanuvchi sessiyasini xavfsiz tasdiqlash uchun qoʻllaniladi.', ''),
                    ('quiz', 'SQLite va PostgreSQL nimaga misol boʻla oladi?',
                     ['Frontend freymvork', 'Maʼlumotlar bazasi tizimi', 'Matn muharriri', 'Operatsion tizim'], '1',
                     'SQLite va PostgreSQL — relyatsion maʼlumotlar bazasini boshqarish tizimlaridir.', ''),
                ],
            ),
        ]

        for title, ex_type, field_code, kurs_title, time_limit, xp_c, bonus_xp, desc, qs in exercises_data:
            ex_set, created = ExerciseSet.objects.get_or_create(
                title=title,
                defaults={
                    'exercise_type': ex_type,
                    'soha': soha_map.get(field_code),
                    'kurs': kurs_map.get(kurs_title),
                    'time_limit_seconds': time_limit,
                    'xp_per_correct': xp_c,
                    'bonus_xp': bonus_xp,
                    'description': desc,
                    'is_published': True,
                },
            )
            if created or not ex_set.questions.exists():
                for idx, (qtype, prompt, opts, ans, expl, hint) in enumerate(qs, start=1):
                    ExerciseQuestion.objects.create(
                        exercise_set=ex_set,
                        question_type=qtype,
                        prompt=prompt,
                        options=opts,
                        correct_answer=ans,
                        explanation=expl,
                        hint=hint,
                        order_index=idx,
                    )

        achievements_data = [
            ('first_lesson', 'Birinchi qadam', 'Ilk darsingizni muvaffaqiyatli tugating', 'flag', 50, 'lessons_count', 1),
            ('five_lessons', 'Faol oʻquvchi', '5 ta darsni yakunlang', 'book', 75, 'lessons_count', 5),
            ('ten_lessons', 'Bilimdon', '10 ta darsni yakunlang', 'trophy', 120, 'lessons_count', 10),
            ('first_test', 'Ilk sinov', 'Birinchi test yoki mashqni bajaring', 'clipboard', 40, 'tests_count', 1),
            ('perfect_score', '100% Natija', 'Istalgan testda 100% natija koʻrsating', 'award', 100, 'perfect_test', 1),
            ('streak_3', '3 kunlik seriya', 'Ketma-ket 3 kun oʻqish', 'flame', 60, 'streak_days', 3),
            ('streak_7', '7 kunlik seriya', 'Ketma-ket 7 kun uzluksiz oʻqish', 'flame', 150, 'streak_days', 7),
            ('xp_500', '500 XP ustasi', 'Jami 500 XP toʻplang', 'trend', 100, 'xp_total', 500),
            ('course_master', 'Kurs bitiruvchisi', 'Kamida 1 ta kursni 100% yakunlang', 'award', 200, 'courses_completed', 1),
        ]

        for code, title, desc, icon, xp_bonus, rule_type, threshold in achievements_data:
            Achievement.objects.get_or_create(
                code=code,
                defaults={
                    'title': title,
                    'description': desc,
                    'icon': icon,
                    'xp_bonus': xp_bonus,
                    'rule_type': rule_type,
                    'threshold': threshold,
                },
            )

        self.stdout.write(self.style.SUCCESS('YonalishUZ boshlangʻich maʼlumotlari tayyor!'))
