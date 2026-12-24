# YonalishUZ — Onlayn Taʼlim Platformasi

YonalishUZ — Django REST Framework (backend) va Vue.js 3 + Tailwind CSS + Vue Router (frontend) asosida qurilgan toʻliq professional taʼlim platformasi.

## 1. Loyiha tuzilmasi

- `backend/` — Django 5.2 + DRF + SimpleJWT backend
  - `config/` — sozlamalar, JWT, CORS, PostgreSQL/SQLite konfiguratsiyasi
  - `register/` — roʻyxatdan oʻtish, kirish, chiqish, profil, rasm yuklash, parolni oʻzgartirish va tiklash
  - `courses/` — sohalar (6 ta yoʻnalish), kurslar, darslar (video/matn/PDF/fayl), yozilish, sevimlilar va dars progressi
  - `learning/` — 5 turdagi test/mashqlar, XP/daraja/seriya, yutuqlar, reyting, statistika, bildirishnomalar, oʻqish jadvali, sertifikatlar va Admin API
- `yonalishuz/` — Vue.js 3 + Vite + Tailwind CSS v4 + Vue Router frontend

## 2. Backendni ishga tushirish

```bash
cd backend
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_yonalishuz
python manage.py createsuperuser  # ixtiyoriy, yangi admin yaratish uchun
python manage.py runserver
```

Backend manzili: `http://127.0.0.1:8000`

### Railway’da deploy qilish

Repository ildizidagi `Dockerfile` Railway’da Django backendni ishga tushiradi. Railway service’ni repository ildiziga ulang; build va start buyruqlarini alohida kiritish shart emas. Deploy sozlamalarida quyidagi environment variable’larni belgilang:

- `DJANGO_SECRET_KEY` — maxfiy, tasodifiy production kaliti
- `DJANGO_ALLOWED_HOSTS` — Railway bergan domen (masalan, `my-app.up.railway.app`)
- `DB_ENGINE=postgresql` va `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` — Railway PostgreSQL service’iga ulanish qiymatlari
- `ADMIN_USERNAME` — serverga yaratiladigan admin username (masalan, `admin`)
- `ADMIN_PASSWORD` — admin uchun kuchli parol
- `ADMIN_FIRST_NAME` — ixtiyoriy, admin ism (standart: `Admin`)
- `ADMIN_EMAIL` — ixtiyoriy admin email

Container ishga tushganda ma’lumotlar bazasi migratsiyalari avtomatik bajariladi. Frontend (`yonalishuz/`) alohida deploy qilinadi; uning `VITE_API_SERVER` qiymatini backend’ning public URL manziliga o‘rnating.

### Maʼlumotlar bazasini PostgreSQL ga oʻtkazish (kelajakda)
`backend/.env.example` faylidan `backend/.env` nusxasini yarating va `DB_ENGINE=postgresql` hamda PostgreSQL maʼlumotlarini kiriting. Production muhitida `DJANGO_DEBUG=False` va kuchli `DJANGO_SECRET_KEY` oʻrnating.

## 3. Telegram va telefon bildirishnomalari

1. Telegram’da `@BotFather` orqali bot yarating. Bot tokenini `backend/.env` faylidagi `TELEGRAM_BOT_TOKEN` qiymatiga kiriting. Username bo‘sh qolishi mumkin — backend token orqali aniqlaydi. Tokenni `backend/.env.example` ga, frontendga yoki repozitoriyga qoʻymang.
2. Mahalliy ishlatishda backendning alohida terminalida Telegram polling jarayonini ishga tushiring. Ommaviy HTTPS domen talab qilinmaydi. Bot ichida `/register` yoki saytdagi roʻyxatdan oʻtish tugmasi orqali yangi akkaunt yaratiladi. `/login` buyrugʻi login kodi shu chatga yuborilishini tushuntiradi; kodni olish uchun saytda telefon raqamingizni kiriting:

   ```powershell
   python ..\telegram_bot\run.py
   ```

   Buyruqni `backend/` ichidagi terminaldan ishga tushiring. Telegram bot alohida jarayon sifatida ishlaydi, lekin backend ma’lumotlar bazasi va kodidan foydalanadi. Bu terminal ochiq turgan paytda bot update’larni oladi. Polling va webhookni bir vaqtda ishlatmang.
   Login kodi 5 daqiqa amal qiladi va bir marta ishlaydi.
3. Production’da serverni ommaga ochiq HTTPS domenida ishga tushiring, soʻng webhookni sozlang. `TELEGRAM_WEBHOOK_SECRET` qiymatini ham backend `.env` fayliga kiriting:

   `backend/.env` dagi maxfiy qiymatlarni ochmasdan webhookni sozlash uchun `backend/` ichida quyidagini ishga tushiring:

   ```powershell
   python manage.py set_telegram_webhook https://YOUR-DOMAIN/api/telegram/webhook/
   ```

4. VAPID kalit juftligini bir marta yarating (`backend/` ichidan ishga tushiring). Maxfiy PEM faylni repozitoriyga qoʻshmang; `.gitignore` uni eʼtiborsiz qoldiradi:

   ```powershell
   python -c "from py_vapid import Vapid; import base64; from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat; v=Vapid(); v.generate_keys(); v.save_key('vapid_private.pem'); print(base64.urlsafe_b64encode(v.public_key.public_bytes(Encoding.X962,PublicFormat.UncompressedPoint)).rstrip(b'=').decode())"
   ```

   Chop etilgan ochiq kalitni `VAPID_PUBLIC_KEY`, `vapid_private.pem` yoʻlini esa `VAPID_PRIVATE_KEY` qilib `backend/.env` yoki server environment’iga kiriting. `VAPID_SUBJECT` uchun amaldagi `mailto:` manzilini belgilang.
5. `python manage.py migrate` bajaring va backendni qayta ishga tushiring. Foydalanuvchi Profil → tahrirlash → Telegramni ulash yoki Telefon bildirishnomalari → Yoqish orqali ulanishni yakunlaydi. Telegram ulash havolasi bir martalik va 15 daqiqalik.
6. Push xabarlari localhost’da test uchun, production’da esa HTTPS orqali ishlaydi. iPhone’da saytni Home Screen’ga qoʻshib, ilova sifatida ochish kerak.

## 4. Frontendni ishga tushirish

```bash
cd yonalishuz
npm install
npm run dev
```

Frontend manzili: `http://localhost:5173`

## 5. Testlarni tekshirish

Backend testlari:
```bash
cd backend
python manage.py test learning register courses
```

Frontend production build:
```bash
cd yonalishuz
npm run build
```
