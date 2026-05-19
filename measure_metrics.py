import asyncio
import time

try:
    import httpx
except ImportError:
    print("Lütfen httpx kütüphanesini kurun: pip install httpx")
    exit(1)

BASE_URL = "http://127.0.0.1:8000"

async def test_concurrent_sessions(n=10):
    print(f"\n--- Yük Testi: {n} Paralel Oturum Başlatma ---")
    async with httpx.AsyncClient() as client:
        start_time = time.perf_counter()
        
        payload = {
            "role": "Frontend",
            "difficulty": "easy",
            "question_count": 2
        }
        
        tasks = [client.post(f"{BASE_URL}/api/start", json=payload) for _ in range(n)]
        responses = await asyncio.gather(*tasks, return_exceptions=True)
        
        elapsed = time.perf_counter() - start_time
        
        success = 0
        errors = 0
        for r in responses:
            if isinstance(r, Exception):
                errors += 1
            elif r.status_code == 200:
                success += 1
            else:
                errors += 1
                
        print(f"Toplam Süre: {elapsed:.2f}s")
        print(f"Başarılı İstek: {success}/{n}")
        print(f"Hatalı İstek: {errors}/{n}")

async def get_metrics():
    print("\n--- Sistem Metrikleri ---")
    async with httpx.AsyncClient() as client:
        try:
            resp = await client.get(f"{BASE_URL}/api/metrics")
            if resp.status_code == 200:
                data = resp.json()
                print(f"Aktif Oturum Sayısı: {data.get('active_sessions')}")
                print(f"Toplam Soru Sayısı: {data.get('total_questions')}")
                print(f"Desteklenen Pozisyon Sayısı: {data.get('supported_roles')}")
                print(f"Giriş Türleri: {', '.join(data.get('supported_inputs', []))}")
                print(f"Gerçek Zamanlı Değerlendirme: {'Evet' if data.get('real_time_eval') else 'Hayır'}")
                print(f"LLM Analiz Desteği: {'Evet' if data.get('llm_analysis_enabled') else 'Hayır (Fallback aktif)'}")
            else:
                print(f"API hatası: {resp.status_code}")
        except Exception as e:
            print(f"Bağlantı hatası (Sunucu çalışıyor mu?): {e}")

        print("\n--- Rol ve Zorluk Kırılımı ---")
        try:
            resp = await client.get(f"{BASE_URL}/api/roles")
            if resp.status_code == 200:
                data = resp.json()
                for b in data.get("breakdown", []):
                    print(f"- {b['role']} / {b['difficulty']}: {b['count']} soru")
            else:
                print(f"API hatası: {resp.status_code}")
        except Exception as e:
            print(f"Bağlantı hatası: {e}")

def measure_whisper_accuracy(references: list[str], hypotheses: list[str]):
    print("\n--- Ses Tanıma Doğruluğu (WER) ---")
    try:
        import jiwer
        wer = jiwer.wer(references, hypotheses)
        print(f"Hesaplanan WER: %{wer * 100:.1f}")
        return wer
    except ImportError:
        print("jiwer kütüphanesi kurulu değil. Kurmak için: pip install jiwer")

if __name__ == "__main__":
    print("Mülakat AI Metrik Ölçüm Aracı")
    print("================================")
    
    # 1. API metriklerini çek
    asyncio.run(get_metrics())
    
    # 2. Yük testi yap
    # Not: Sunucunun localhost:8000 portunda çalıştığından emin olun
    asyncio.run(test_concurrent_sessions(10))
    
    # 3. Manuel Whisper testi örneği
    refs = ["merhaba ben aylin", "react bir javascript kütüphanesidir"]
    hyps = ["merhaba ben aylin", "react bir javascrip kütüphanesidir"] # 1 hata
    measure_whisper_accuracy(refs, hyps)
