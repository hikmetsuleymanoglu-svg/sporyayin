# SporYayın — Kendi Kendine Güncellenen Ücretsiz Mobil Web Uygulaması

Bu paket **0 TL maliyetle** ve **Gemini kullanım kotanı hiç harcamadan** günde 2 kez (TSİ 07:00 ve 18:00) çoklu ücretsiz kaynaklardan (ESPN API, Jolpica F1 API, Spor Ekranı) 10 günlük veriyi toplayıp kendi kendini güncelleyen tam kurulumdur.

## 3 Dakikada Ücretsiz ve Kalıcı Link Alma (GitHub Pages)

1. [github.com](https://github.com/) üzerinde ücretsiz bir hesap aç (veya giriş yap) ve **New Repository** diyerek `sporyayin` adında **Public** bir depo oluştur.
2. Bu ZIP dosyasını klasöre çıkar ve içindeki tüm dosya/klasörleri (`.github` klasörü dahil) depoya yükle (**Add file → Upload files**).
3. Depoda **Settings → Pages** menüsüne gir, **Source** kısmını **GitHub Actions** olarak seç.
4. **Actions** sekmesine geçip `Otomatik Spor Yayın Güncelleme & Yayınlama` akışını çalıştır (ilk yüklemede de otomatik başlar).
5. ~1 dakika içinde `https://<kullanici-adin>.github.io/sporyayin/` adresin açılır ve her gün otomatik güncellenir.

*(Aynı depoyu istersen Cloudflare Pages'e de bağlayabilirsin; `functions/api/schedule.js` hazırdır.)*

## Telefona Uygulama Gibi Ekleme
- **iPhone (Safari):** Linki aç → **Paylaş** → **Ana Ekrana Ekle**.
- **Android (Chrome):** Linki aç → Sağ üst menü (**⋮**) → **Uygulamayı yükle / Ana ekrana ekle**.
