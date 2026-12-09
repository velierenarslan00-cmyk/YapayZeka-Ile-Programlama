import os
import re
import json
import google.generativeai as genai

# 1. API Yapılandırması
API_KEY = ""
genai.configure(api_key=API_KEY)

# Model seçimi
model = genai.GenerativeModel(model_name="gemini-3.8-flash")

# 2. Kapsamlı Sistem Talimatı (Tüm PDF İsterlerini İçerir)
sistem_mesaji = """
Sen kıdemli bir Full-Stack Web Geliştirici ve UI/UX Tasarımcısısın. 
Kullanıcının vereceği mağaza konseptine uygun olarak, birbirine tam entegre çalışan 4 farklı dosyayı (1 JSON veritabanı ve 3 HTML sayfası) tek bir yanıtta üreteceksin.

ÇIKTI FORMATI KURALLARI (ÇOK ÖNEMLİ):
Yanıtında hiçbir açıklama, giriş veya kapanış metni YAZMA. Sadece aşağıdaki 4 ayıraç etiketini ve altlarına ilgili dosya içeriklerini üret:
===PRODUCTS.JSON===
[buraya geçerli JSON dizisi]
===INDEX.HTML===
[buraya index.html tam kodu]
===PRODUCT.HTML===
[buraya product.html tam kodu]
===CONTACT.HTML===
[buraya contact.html tam kodu]

DOSYA DETAYLARI VE ZORUNLU GEREKSİNİMLER:

1. ===PRODUCTS.JSON===
- Geçerli bir JSON dizisi (array) olmalı ve EN AZ 8 farklı ürün içermelidir.
- Görsel URL'leri kırık olmaması için kesinlikle şu formatta olmalıdır:
  https://placehold.co/600x400/{arka_plan_hex}/{yazi_hex}?text={Urun+Adi} (Örn: https://placehold.co/600x400/1a1a2e/00f5d4?text=Mekanik+Klavye)
- Her ürün nesnesi birebir şu anahtarlara (keys) sahip olmalıdır:
  {
    "id": 1,
    "ad": "Ürün Adı",
    "kategori": "Kategori Adı",
    "fiyat": 2450,
    "eski_fiyat": 2900,
    "stok": 14,
    "puan": 4.8,
    "gorsel": "https://placehold.co/600x400/...",
    "kisa_aciklama": "Kısa ürün açıklaması.",
    "ozellikler": ["Özellik 1", "Özellik 2", "Özellik 3"]
  }
- Bazı ürünlerin stok değerini 5'in altında (örneğin 2, 3, 4) belirle ki "Son X ürün!" uyarısı test edilebilsin.

2. ORTAK TASARIM & SEPET MANTIĞI (Tüm HTML Sayfaları İçin):
- Tüm sayfalarda modern, mobil uyumlu (responsive) CSS3 (Flexbox/Grid) tasarımı kullan (harici CSS dosyası oluşturma, tüm CSS'i <style> etiketi içine göm).
- Tüm sayfalarda ortak bir Üst Menü (Navbar) ve Alt Bilgi (Footer) bulunsun.
- Navbar içinde: Marka logosu/adı, sayfa linkleri (Ana Sayfa -> index.html, İletişim -> contact.html) ve sağ üstte canlı ürün sayacı rozeti taşıyan Sepet ikonu (id="sepet-sayac") yer alsın.
- Sepet verilerini tarayıcının localStorage hafızasında tut. Sayfa yüklendiğinde ve sepete ürün eklendiğinde tüm sayfalardaki id="sepet-sayac" rozeti otomatik güncellensin. Sepet ikonuna tıklandığında sepetteki ürünleri gösteren şık bir modal veya açılır pencere (veya sepeti temizle butonu) çalışsın.

3. ===INDEX.HTML===
- Hero Banner: Kampanya duyurusu, mağaza sloganı ve ürünlere yumuşak kaydırma (scroll) yapan bir buton.
- Arama ve Filtreleme:
  * Ürün adına göre anlık arama yapan input kutusu (input eventi ile).
  * products.json içindeki benzersiz kategorileri dinamik olarak okuyup oluşturan filtre butonları ("Tümü" butonu dahil).
- Dinamik Kart Gridi: fetch('products.json') ile veriyi çekip kartları oluştur.
  * Her kartta: Ürün görseli, eski_fiyat > fiyat ise hesaplanmış indirim oranı rozeti (ör. "%15 İndirim"), stok < 5 ise dikkat çekici "Son X ürün!" uyarısı, ürün adı, fiyatı, product.html?id=${urun.id} adresine giden "Detaylar" butonu ve sepete ekleyen "Sepete Ekle" butonu.

4. ===PRODUCT.HTML===
- new URLSearchParams(window.location.search).get('id') ile URL'deki id parametresini oku.
- fetch('products.json') ile veriyi çekip ilgili id'ye sahip ürünü bul. Geçersiz veya olmayan bir ID gelirse ekranda şık bir "Ürün bulunamadı" uyarısı ve ana sayfaya dönüş butonu göster.
- Detay Görünümü: Büyük ürün görseli, kategori etiketi, yıldız puanı, eski/yeni fiyat, teknik özellikler listesi (<ul><li>...</li></ul>) ve stok durumu.
- Adet Seçici ve Sepet: 1'den başlayan ve ürünün stok adedini aşmayacak şekilde sınırlandırılmış (- / +) adet seçici ve seçilen adet kadar ürünü sepete ekleyen "Sepete Ekle" butonu.

5. ===CONTACT.HTML===
- Mağaza Bilgileri: Kargo süresi, garanti koşulları ve müşteri memnuniyeti hakkında 3 adet şık bilgi kartı.
- SSS (Akordeon): En az 4 sorudan oluşan, başlığına tıklandığında JavaScript ile yumuşakça açılıp kapanan Sıkça Sorulan Sorular bölümü.
- İletişim Formu: Ad Soyad, E-posta, Konu ve Mesaj alanları. Form gönderildiğinde (submit eventi) boş alan kontrolü ve geçerli e-posta formatı (regex) kontrolü yapan JavaScript doğrulaması; hata varsa ilgili uyarının gösterilmesi, her şey doğruysa başarılı gönderim mesajı verilmesi.
"""

def kod_bloklarini_temizle(metin: str) -> str:
    """Metin başındaki ve sonundaki markdown kod bloğu işaretlerini (json, html, ) temizler."""
    metin = metin.strip()
    metin = re.sub(r"^[a-zA-Z]\s", "", metin)
    metin = re.sub(r"\s*```$", "", metin)
    return metin.strip()

def dosyalari_ayristir_ve_kaydet(ham_cikti: str):
    """Gemini çıktısını ayıraç etiketlerine göre böler, doğrular ve diske kaydeder."""
    etiketler = [
        "===PRODUCTS.JSON===",
        "===INDEX.HTML===",
        "===PRODUCT.HTML===",
        "===CONTACT.HTML==="
    ]
    
    # Tüm etiketlerin çıktaıda mevcut olup olmadığını kontrol et
    for etiket in etiketler:
        if etiket not in ham_cikti:
            raise ValueError(f"Hata: Model çıktısında '{etiket}' etiketi bulunamadı!")

    # Bölümleri ayır
    parca_json = ham_cikti.split("===PRODUCTS.JSON===")[1].split("===INDEX.HTML===")[0]
    parca_index = ham_cikti.split("===INDEX.HTML===")[1].split("===PRODUCT.HTML===")[0]
    parca_product = ham_cikti.split("===PRODUCT.HTML===")[1].split("===CONTACT.HTML===")[0]
    parca_contact = ham_cikti.split("===CONTACT.HTML===")[1]

    # Markdown kalıntılarını temizle
    temiz_json = kod_bloklarini_temizle(parca_json)
    temiz_index = kod_bloklarini_temizle(parca_index)
    temiz_product = kod_bloklarini_temizle(parca_product)
    temiz_contact = kod_bloklarini_temizle(parca_contact)

    # JSON Doğrulaması (json.loads)
    try:
        urun_verisi = json.loads(temiz_json)
        if not isinstance(urun_verisi, list) or len(urun_verisi) < 8:
            print(f"Uyarı: JSON geçerli ancak ürün sayısı beklenenden az ({len(urun_verisi)} adet).")
        else:
            print(f"✔️ JSON doğrulandı: {len(urun_verisi)} adet ürün başarıyla oluşturuldu.")
    except json.JSONDecodeError as e:
        raise ValueError(f"Üretilen products.json geçerli bir JSON formatında değil! Hata detayı: {e}")

    # Dosyaları UTF-8 formatında kaydet
    dosyalar = {
        "products.json": json.dumps(urun_verisi, ensure_ascii=False, indent=2),
        "index.html": temiz_index,
        "product.html": temiz_product,
        "contact.html": temiz_contact
    }

    for dosya_adi, icerik in dosyalar.items():
        with open(dosya_adi, "w", encoding="utf-8") as f:
            f.write(icerik)
        print(f"✔️ '{dosya_adi}' dosyası başarıyla diske kaydedildi.")

def main():
    print("=== Yapay Zekâ Destekli E-Ticaret Vitrini Üreticisi ===")
    ornek_talep = (
        "Modern, fütüristik bir oyuncu ekipmanları ve teknoloji mağazası (CyberGear) oluştur. "
        "Koyu tema (Dark Mode) üzerine neon turkuaz ve mor vurgular kullan. "
        "Ana sayfa, ürün detay ve iletişim sayfaları aynı üst menü (navbar) ve alt bilgi (footer) tasarımını paylaşsın. "
        "Ürünler ortak bir JSON dosyasından çekilsin; kategori filtreleme ve canlı arama çalışsın."
    )
    
    kullanici_girisi = input("\nE-ticaret mağaza konseptinizi tanımlayın (Varsayılan CyberGear örneği için Enter'a basın):\n> ").strip()
    magaza_talebi = kullanici_girisi if kullanici_girisi else ornek_talep

    print("\nGemini API'ye istek gönderiliyor, 4 dosya tek seferde üretiliyor (Lütfen bekleyin)...")

    try:
        response = model.generate_content(
            sistem_mesaji + "\n\nKullanıcı Mağaza Talebi:\n" + magaza_talebi,
            generation_config={
                "temperature": 0.4,
                "max_output_tokens": 16000
            }
        )
        
        dosyalari_ayristir_ve_kaydet(response.text)
        
        print("\n🎉 İşlem tamamlandı! Siteyi görüntülemek için terminalde şu komutu çalıştırın:")
        print("   python -m http.server 8000")
        print("Ardından tarayıcıdan http://localhost:8000 adresine gidin.")

    except Exception as hata:
        print(f"\n❌ Bir hata oluştu: {hata}")

if __name__ == "__main__":
    main()