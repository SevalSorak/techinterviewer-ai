<div align="center">

# 🤖 TechInterview AI

**Yapay Zeka Destekli Türkçe Teknik Mülakat Simülatörü**

[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Groq](https://img.shields.io/badge/Groq-LLaMA%203.3%2070B-F55036?style=for-the-badge)](https://groq.com/)
[![License](https://img.shields.io/badge/Lisans-MIT-green?style=for-the-badge)](LICENSE)

> Gerçekçi yapay zeka avatar ile Türkçe teknik mülakat deneyimi.  
> Anlık değerlendirme, sesli geri bildirim ve profesyonel PDF rapor.

---

### 🎬 Demo Video

[![TechInterview AI Demo](https://img.youtube.com/vi/z6rJ86e0UXY/maxresdefault.jpg)](https://youtu.be/z6rJ86e0UXY?si=wPaqSu9CxnMi2tts)

> ▶️ **[YouTube'da İzle →](https://youtu.be/z6rJ86e0UXY?si=wPaqSu9CxnMi2tts)**

</div>

---

## 📸 Arayüz Görüntüleri

| 🏠 Mülakat Başlatma | 🎙️ Canlı Mülakat | 📊 Sonuç Raporu |
|:---:|:---:|:---:|
| ![Sayfa 1](assets/uı/Sayfa%201%20-%20Mülakatı%20Başlat.png) | ![Sayfa 2](assets/uı/Sayfa%202%20-%20Canlı%20Mülakat.png) | ![Sayfa 3](assets/uı/Sayfa%203%20-%20Mülakat%20Sonucu.png) |
| Rol ve zorluk seçimi | Aylin ile gerçek zamanlı mülakat | Skor, grafik ve analiz |

---

## ✨ Özellikler

### 🎙️ Çok Modlu Etkileşim
- **Sesli Yanıt:** Tarayıcı mikrofonu üzerinden konuşarak yanıt verme
- **Yazılı Yanıt:** Metin kutusuyla yazarak yanıt verme
- **Anlık Transkripsiyon:** OpenAI Whisper ile gerçek zamanlı konuşma-metne dönüşüm (Türkçe)

### 🤖 Yapay Zeka Motoru
- **LLM:** Groq üzerinde `llama-3.3-70b-versatile` modeli
- **Değerlendirici:** Her cevap 0–10 puan arasında puanlanır, güçlü ve eksik noktalar belirlenir
- **Niyet Analizi:** "Bilmiyorum" veya "pas" gibi ifadeler otomatik tanınır ve sıradaki soruya geçilir

### 🗣️ Konuşan Avatar (Aylin)
- **TTS:** Microsoft Edge TTS (`tr-TR-EmelNeural`) ile Türkçe nöral ses sentezi
- **Sprite Animasyon:** Ağız hareketi sprite tabanlı lip-sync animasyonu
- **Kişilik:** Sıcak, profesyonel ve deneyimli senior teknik mülakat uzmanı

### 📊 Raporlama
- **Web Raporu:** Soru bazlı çubuk grafik, puanlar, güçlü/zayıf yönler
- **PDF Raporu:** ReportLab ile profesyonel, karanlık temalı PDF indirme
- **Türkçe Karakter:** Arial TTF font kaydı ile ı, ğ, ş, ç, ö, ü tam desteği

### ⚡ Performans Optimizasyonları
- **Soru Önbelleği:** Sesli sorular önceden üretilip `cache/` dizinine kaydedilir
- **Prefetch:** Bir sonraki soru kullanıcı cevap verirken arka planda hazırlanır
- **Timing:** Her endpoint'in milisaniye bazlı performans logu

---

## 🏗️ Proje Yapısı

```
techinterviewer-ai/
├── backend/
│   ├── main.py                  # FastAPI uygulaması, endpoint'ler
│   ├── config.py                # Ortam değişkenleri ve ayarlar
│   ├── llm_engine.py            # Groq LLM bağlantısı, term çevirisi
│   ├── evaluator.py             # Cevap değerlendirme motoru
│   ├── tts_engine.py            # Edge TTS ses sentezi
│   ├── stt_engine.py            # Whisper konuşma tanıma
│   ├── avatar_engine.py         # Avatar video/animasyon motoru
│   ├── session_manager.py       # Mülakat oturumu yönetimi
│   ├── question_loader.py       # CSV soru veri seti yükleyici
│   ├── pdf_report_endpoint.py   # ReportLab PDF rapor oluşturucu
│   └── build_cache.py           # Soru ses önbelleği oluşturucu
├── frontend/
│   ├── index.html               # Tek sayfa uygulama (SPA)
│   ├── css/styles.css           # Koyu tema, animasyonlar, düzen
│   └── js/app.js                # Mülakat akışı, WebSocket, rapor
├── data/
│   └── technical_questions.csv  # Soru veri seti (rol, zorluk, cevap)
├── assets/
│   ├── avatar_base.png          # Temel avatar görseli
│   ├── avatar_mouth_*.png       # Lip-sync sprite görselleri (0–15)
│   └── generated_videos/        # Üretilen ses/video dosyaları
├── .env                         # API anahtarları (örnek: .env.example)
├── requirements.txt
├── measure_metrics.py           # Performans ölçüm aracı
└── start.sh                     # Sunucu başlatma betiği (Linux/macOS)
```

---

## 🚀 Kurulum

### Gereksinimler

| Araç | Minimum Sürüm | Açıklama |
|------|:---:|---------|
| Python | 3.11+ | Backend runtime |
| pip | – | Paket yöneticisi |
| GROQ API Key | – | [Ücretsiz al →](https://console.groq.com/) |
| ffmpeg | – | Ses dönüştürme (Whisper için) |

> **Not:** GPU zorunlu değildir. Whisper CPU modunda da çalışır ancak CUDA destekli NVIDIA GPU ile çok daha hızlıdır.

---

### 1. Repoyu Klonlayın

```bash
git clone https://github.com/kullanici_adi/techinterviewer-ai.git
cd techinterviewer-ai
```

### 2. Sanal Ortam Oluşturun (Önerilir)

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Linux/macOS
source venv/bin/activate
```

### 3. Bağımlılıkları Yükleyin

```bash
pip install -r requirements.txt
```

### 4. Ortam Değişkenlerini Ayarlayın

`.env` dosyası oluşturun:

```env
# Zorunlu
GROQ_API_KEY=gsk_xxxxxxxxxxxxxxxxxxxxxxxxxx

# Opsiyonel (LLM yapılandırması)
LLM_MODEL=llama-3.3-70b-versatile
LLM_PROVIDER=groq

# Opsiyonel (ElevenLabs TTS — kullanılmıyorsa Edge TTS devreye girer)
ELEVENLABS_API_KEY=
ELEVENLABS_VOICE_ID=
```

> 🔑 Groq API anahtarını [console.groq.com](https://console.groq.com/) adresinden ücretsiz edinebilirsiniz.

### 5. Sunucuyu Başlatın

```bash
uvicorn backend.main:app --host 0.0.0.0 --port 8000
```

Tarayıcınızda açın: **[http://localhost:8000](http://localhost:8000)**

---

## 🎮 Kullanım

### Mülakat Akışı

```
1. Pozisyon seçin     →  Yapay Zeka, Frontend, Backend vb.
2. Zorluk seçin       →  easy / medium / hard
3. Soru sayısı        →  5 / 10 / 15 veya özel
4. "Mülakatı Başlat"  →  3 saniyelik geri sayım
5. Aylin sorar        →  Sesli (mikrofon) veya yazılı yanıtlayın
6. Anlık değerlendirme → Her cevap puanlanır
7. Mülakat biter      →  Rapor ekranı açılır
8. PDF İndir          →  Profesyonel rapor kaydedin
```

### Soru Veri Seti

Veri seti `data/technical_questions.csv` dosyasında bulunur. Format:

```csv
id,role,subcategory,difficulty,question,answer
1,Yapay Zeka,Temel Kavramlar,easy,"Makine öğrenmesi nedir?","..."
```

---

## ⚡ Önbellek Oluşturma (Opsiyonel)

Mülakat başlangıç sürelerini kısaltmak için soru seslerini önceden üretebilirsiniz:

```bash
python -m backend.build_cache
```

Bu komut:
- Her rol için 5 `easy` soruyu seçer
- LLM ile Aylin'in ağzından soruyu yeniden yazar
- Edge TTS ile sese çevirir
- `assets/generated_videos/cache/` altına kaydeder
- Yarıda kesilirse kaldığı yerden devam eder (`resume` desteği)

---

## 🔌 API Endpoint'leri

| Method | Endpoint | Açıklama |
|--------|----------|----------|
| `GET` | `/` | Frontend uygulaması |
| `GET` | `/api/roles` | Mevcut pozisyon listesi |
| `POST` | `/api/start` | Yeni mülakat oturumu başlat |
| `GET` | `/api/status/{session_id}` | Oturum durumu sorgula |
| `POST` | `/api/message` | Kullanıcı cevabı gönder |
| `GET` | `/api/job/{job_key}` | Arka plan iş durumu |
| `POST` | `/api/transcribe` | Ses dosyasını metne çevir |
| `GET` | `/api/report/{session_id}` | JSON mülakat raporu |
| `GET` | `/api/report/{session_id}/pdf` | PDF rapor indir |

---

## 🛠️ Teknoloji Yığını

### Backend
| Bileşen | Teknoloji |
|---------|-----------|
| Web Framework | FastAPI + Uvicorn |
| LLM | Groq API (LLaMA 3.3 70B) |
| Konuşma Tanıma | OpenAI Whisper (medium) |
| Ses Sentezi | Microsoft Edge TTS (`tr-TR-EmelNeural`) |
| PDF Oluşturma | ReportLab (Platypus) |
| Veri İşleme | Pandas |

### Frontend
| Bileşen | Teknoloji |
|---------|-----------|
| Dil | Vanilla HTML / CSS / JavaScript |
| Tasarım | Koyu tema, glassmorphism, CSS animasyonlar |
| Fontlar | DM Sans, DM Mono, Syne (Google Fonts) |
| Avatar | Sprite tabanlı lip-sync animasyon |

---

## 📦 Bağımlılıklar

```
fastapi          – Web API çerçevesi
uvicorn          – ASGI sunucu
python-dotenv    – .env dosyası okuma
pandas           – CSV soru veri seti işleme
groq             – LLaMA 3.3 70B API istemcisi
edge-tts         – Microsoft nöral Türkçe TTS
openai-whisper   – Konuşma tanıma (STT)
reportlab        – PDF rapor oluşturma
soundfile        – WAV ses dosyası işleme
httpx            – Asenkron HTTP istemcisi
torch            – Whisper için PyTorch arka ucu
```

---

## 🔧 Sorun Giderme

### `ffmpeg not found` hatası
Whisper bazı ses formatlarını dönüştürmek için ffmpeg gerektirir:

```bash
# Windows (winget)
winget install ffmpeg

# Veya: https://ffmpeg.org/download.html adresinden indirin ve PATH'e ekleyin
```

### Türkçe karakterler PDF'de kare (■) çıkıyor
`C:\Windows\Fonts\arial.ttf` ve `arialbd.ttf` dosyalarının sistemde mevcut olduğundan emin olun. Kod bu dosyaları otomatik olarak kullanır.

### Groq API hatası
`.env` dosyasındaki `GROQ_API_KEY` değerinin doğru girildiğini kontrol edin. Ücretsiz kota için [console.groq.com](https://console.groq.com/) adresini ziyaret edin.

### GPU uyumsuzluğu uyarısı
`RTX 5070 is not compatible with current PyTorch` gibi uyarılar bilgisel mesajdır; sistem CPU modunda çalışmaya devam eder. Whisper yine de çalışır, sadece daha yavaş olur.

---

## 🗺️ Yol Haritası

- [x] Gerçek zamanlı sesli mülakat
- [x] LLM tabanlı anlık değerlendirme
- [x] Sprite lip-sync avatar animasyonu
- [x] Soru önbellekleme ve prefetch sistemi
- [x] Profesyonel PDF rapor (Türkçe karakter destekli)
- [x] Otomatik Türkçe teknik terim çevirisi
- [ ] Kullanıcı hesabı ve geçmiş mülakat takibi
- [ ] Çoklu dil desteği (İngilizce mülakat modu)
- [ ] Liveportrait entegrasyonu (gerçekçi avatar)
- [ ] Mobil uygulama

---

## 👩‍💻 Geliştirici

**Seval** — Bitirme Projesi 2026

---

## 📄 Lisans

Bu proje [MIT Lisansı](LICENSE) kapsamında lisanslanmıştır.

---

<div align="center">

⭐ Bu projeyi beğendiyseniz yıldız vermeyi unutmayın!

</div>