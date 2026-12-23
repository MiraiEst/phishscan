import os
import json
import requests
from bs4 import BeautifulSoup

# Model utama lalu cadangan (keduanya tier gratis); bisa diganti lewat .env. Harus mendukung thinkingLevel.
def gemini_models():
    return [
        os.getenv("GEMINI_MODEL", "gemini-helium"),
        os.getenv("GEMINI_FALLBACK_MODEL", "gemini-3.5-flash-lite"),
    ]

def call_gemini(api_key, prompt):
    """Coba model utama; jika server penuh (503), kuota habis (429) atau timeout, pakai model cadangan."""
    for i, model in enumerate(gemini_models()):
        last = i == len(gemini_models()) - 1
        try:
            response = requests.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                headers={"x-goog-api-key": api_key},  # bukan ?key=, agar key tidak bocor di pesan error
                json={
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {"thinkingConfig": {"thinkingLevel": "low"}},
                },
                timeout=25,
            )
        except requests.Timeout:
            if last:
                raise
            continue
        if response.status_code in (429, 503) and not last:
            continue
        response.raise_for_status()
        return response.json()

def get_page_content(url):
    try:
        headers = {"User-Agent": "Mozilla/5.0"}
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, 'html.parser')
        html_content = soup.prettify()
        js_scripts = "\n".join([script.string for script in soup.find_all('script') if script.string])

        return {
            "html": html_content[:5000],  # batasi agar tidak terlalu panjang
            "javascript": js_scripts[:3000]
        }
    except Exception as e:
        return {"error": f"Gagal mengambil halaman: {str(e)}"}


def analyze_phishing_url_gemini(api_key: str, url: str) -> dict:
    """
    Menganalisis URL phishing menggunakan Gemini API berdasarkan struktur URL.
    Memanggil Gemini REST API langsung menggunakan api_key yang sudah dikonfigurasi (dari app.py).
    """
    if not url.startswith("http://") and not url.startswith("https://"):
        url = "http://" + url

    content = get_page_content(url)

    html_snippet = content.get("html", "")[:3000]
    js_snippet = content.get("javascript", "")[:2000]

    prompt = f"""
    Tugas Anda adalah menganalisis apakah URL berikut merupakan URL phishing atau bukan, hanya berdasarkan strukturnya (tanpa mengakses kontennya).
    Analisislah URL berikut:
    URL: {url}

    Gunakan indikator berikut sebagai referensi:
    1. **Simbol '@'** dalam URL, yang dapat menyembunyikan domain asli.
    2. **Jumlah subdomain berlebih**, misalnya 'secure.login.bank.com.phishing.tk'.
    3. **Penggunaan karakter non-standar atau menyerupai** (seperti ħ, ĸ, і, l vs 1).
    4. **TLD (Top-Level Domain)** yang umum dipakai phishing: .tk, .xyz, .buzz, .gq, .ml.
    5. **Panjang URL tidak wajar** (di atas 75 karakter bisa mencurigakan).
    6. **Banyaknya angka** dalam URL (digit count sangat tinggi bisa mencurigakan).
    7. **Penggunaan kata kunci umum phishing**, seperti: 'login', 'verify', 'secure', 'account', 'update', 'signin', 'webscr', 'authentication'.
    8. **Entropy tinggi**, yaitu kompleksitas karakter URL yang tidak biasa.
    9. **Domain baru didaftarkan (<7 hari)** menurut WHOIS info.
    10. **Tidak menggunakan HTTPS atau sertifikat SSL tidak valid.**
    11. **Hosting publik** yang dimana biasa digunakan untuk url phishing seperti Firebase, GitHub Pages, Heroku, Glitch, dll.

    Dan berdasarkan script html dan javascript yang ada pada halaman tersebut
    Script untuk html: 
    {html_snippet}

    Script untuk javascript:
    {js_snippet}

    Analisislah apakah terdapat bagian mencurigakan dari script yang memungkinkan web mengandung phishing, malware atau hal berbahaya lainnya. 
    Kemudian tentukan apakah URL tersebut mencurigakan sebagai phishing berdasarkan indikator dan script di atas serta analisislah kemungkinan lain yang mencurigakan.

    jika sebesar 60% tanda-tanda mencurigakan simpulkan link tersebut berbahaya Berikan hasil dalam format JSON yang valid dan lengkap seperti berikut:
    {{
    "is_phishing": true/false yang dimana true menunjukkan bahwa URL tersebut mencurigakan sebagai phishing dan false menunjukkan bahwa URL tersebut tidak mencurigakan sebagai phishing,
    "confidence": "tinggi/sedang/rendah",
    "indicators": ["indikator1", "indikator2", "..."],
    "advice": "saran keamanan atau rekomendasi"
    }}
    Pastikan output adalah JSON murni, tanpa teks tambahan atau format lain di luar blok JSON.
    """
    
    try:
        response_json = call_gemini(api_key, prompt)
        response_text = response_json["candidates"][0]["content"]["parts"][0]["text"].strip()

        if response_text.startswith("```json"):
            response_text = response_text[len("```json"):].strip()
        if response_text.endswith("```"):
            response_text = response_text[:-len("```")].strip()

        try:
            parsed_json = json.loads(response_text)
            return parsed_json
        except json.JSONDecodeError as e:
            return {
                "is_phishing": False,
                "confidence": "gagal_parse",
                "indicators": [],
                "advice": f"Gemini mengembalikan teks yang tidak bisa di-parse sebagai JSON: {response_text[:200]}... Error: {str(e)}"
            }
    except Exception as e:
        return {
            "is_phishing": False,
            "confidence": "error",
            "indicators": [],
            "advice": f"Terjadi error saat berkomunikasi dengan Gemini API: {str(e)}"
        }
    

if __name__ == "__main__":
    import os
    print("--- Detektor URL Phishing dengan Gemini AI (Modul Tes Mandiri) ---")
    print("Modul ini dirancang untuk diimpor oleh app.py.")

    api_key_test = os.environ.get("GOOGLE_API_KEY")

    if not api_key_test:
        print("\nERROR: Variabel lingkungan 'GOOGLE_API_KEY' tidak ditemukan.")
        print("Silakan atur variabel ini untuk menjalankan tes mandiri.")
        exit()

    while True:
        user_input_url = input("\nMasukkan URL untuk dianalisis (ketik 'exit' untuk keluar): ")

        if user_input_url.lower() == 'exit':
            print("Selesai tes mandiri.")
            break

        if not user_input_url:
            print("URL tidak boleh kosong. Silakan masukkan URL yang valid.")
            continue

        print(f"\nMenganalisis URL: {user_input_url}")
        
        analysis_result = analyze_phishing_url_gemini(api_key_test, user_input_url)
        
        print("\n--- Hasil Analisis ---")
        if analysis_result["is_phishing"]:
            print("Status: KEMUNGKINAN PHISHING")
        else:
            print("Status: MUNGKIN AMAN (atau Tidak Terdeteksi Phishing)")
        
        print(f"Tingkat Keyakinan: {analysis_result['confidence'].upper()}")
        
        if analysis_result["indicators"]:
            print("Indikator Ditemukan:")
            for indicator in analysis_result["indicators"]:
                print(f"- {indicator}")
        else:
            print("Tidak ada indikator spesifik yang ditemukan.")

        print(f"\nSaran Keamanan: {analysis_result['advice']}")
        print("-" * 50)