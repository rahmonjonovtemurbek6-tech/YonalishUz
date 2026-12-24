from django.core.management.base import BaseCommand
from career_test.models import Question

F = ['dev', 'lang', 'design', 'biz', 'science']
DATA = [
    ('Boʻsh vaqtda nima qilish yoqadi?', ['Dastur yoki oʻyin yasash', 'Chet tilida film koʻrish', 'Rasm chizish', 'Savdo rejalashtirish', 'Tajriba qilish']),
    ('Qaysi maktab fani sizga yaqin?', ['Informatika', 'Ingliz tili', 'Tasviriy sanʼat', 'Iqtisod', 'Fizika yoki matematika']),
    ('Jamoada qaysi ishni olasiz?', ['Texnik qismni', 'Tarjima va muloqotni', 'Koʻrinishni bezashni', 'Boshqarish va sotishni', 'Tahlil qilishni']),
    ('Qaysi natija sizni quvontiradi?', ['Ishlaydigan ilova', 'Erkin suhbat', 'Chiroyli maket', 'Foyda keltirgan loyiha', 'Yechilgan murakkab masala']),
    ('Kelajakda kim boʻlmoqchisiz?', ['Dasturchi', 'Tarjimon', 'Dizayner', 'Tadbirkor', 'Olim']),
]


class Command(BaseCommand):
    help = 'Kasb tanlash testi savollarini qoʻshadi'

    def handle(self, *args, **options):
        for order, (text, answers) in enumerate(DATA, 1):
            question, created = Question.objects.get_or_create(question=text, defaults={'tartib': order})
            if created:
                for code, answer in zip(F, answers):
                    question.options.create(text=answer, field_code=code)
        self.stdout.write(self.style.SUCCESS('Tayyor'))
