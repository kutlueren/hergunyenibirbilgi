# Özel günlük video rehberi

Her gün Claude, sıradaki konu için **o konuya özel** bir video tasarlar ve render eder.
Bir adım başarısız olursa şablon video devreye girer (`python3 bespoke/gonder.py --sablon`).

## Akış
1. `git pull`; sıradaki konu: `python3 -c "import sys; sys.path.insert(0,'.'); from src import state as S; print(S.next_topic(S.load())[0])"`.
   `state.json` içinde `last_daily` bugünse (Berlin) veya bekleyen bir akış varsa **dur**, hiçbir şey yapma.
2. Ses modeli: `PIPER_MODEL` yoksa indir:
   `https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/vits-piper-tr_TR-fahrettin-medium.tar.bz2`
   (`.onnx` + `.onnx.json`). Paketler: `pip install -r requirements.txt`, ffmpeg.
3. Konuyu oku, bir **fikir** seç (aşağıya bak), `bespoke/gunluk/<YYYYMMDD>_<konu-id>.py` olarak yaz.
   `bespoke/kit.py` her şeyi hazır verir: `Timeline` (Fahrettin seslendirmesi + sahne zamanları),
   `F()` yazı tipleri, easing fonksiyonları, `mix_audio`, `ambient_bed`/`beat_bed`, `ping`/`whoosh`/`pop`,
   `stills`, `encode`, `check`. Örnek: `bespoke/ornekler/derin_goller.py`.
4. Önce `stills(...)` ile en kalabalık 5-6 anı tam boyutta çiz ve **bak**: yazılar okunuyor mu,
   bir şey taşıyor / üst üste biniyor mu, metin güvenli alanda mı. Düzelt. Sonra yerelde bir kez tam render
   (`encode`) yapıp hatasız bittiğini ve `check(video, topic)` boş liste döndüğünü doğrula.
5. Betiği commit edip main'e pushla (mesaj: "özel video betiği: <konu-id>"). Videoyu commit etme.
6. Teslim: `python3 bespoke/gonder.py --betik bespoke/gunluk/<dosya>.py <konu-id>`.
   **Videoyu GitHub render eder** (aynı betik, aynı Fahrettin sesi) ve Telegram'a gönderir; betik GitHub'da
   hata verirse ya da kontrolü geçmezse GitHub kendiliğinden şablon videoya düşer (Telegram notunda yazar).
   Betik `python3 <betik> <çıktı_klasörü>` ile çalışabilmeli ve `<çıktı_klasörü>/video.mp4` yazmalı
   (kit.encode + örnekteki gibi `OUT = sys.argv[1]`). Dosya adında konu id'si olmalı.
7. Herhangi bir adım çözülemezse (yerel render hatası, kontrol geçmiyor, süre yetmiyor):
   `python3 bespoke/gonder.py --sablon`. 12:30'u (Berlin) geçme; geçiyorsa şablona düş.

## Değişmez kurallar
- **#1 cevabı yalnızca #1 sahnesinde, videonun sonunda görünür ve söylenir.** Açılışta, ara sahnelerde,
  etiketlerde, eksen yazılarında, küçük resimlerde asla. (Konu metinleri zaten temiz; kendi eklediğin
  yazılarda da #1'in adını kullanma.)
- Ses: her zaman `Timeline` (Piper Fahrettin, telaffuz düzeltmeleri dahil). Konu dosyasındaki
  seslendirme metinlerini değiştirme; İngilizce adlar `{...}` ile zaten işaretli.
- Sıra: küçükten büyüğe, sonda #1. Her maddenin adı, değeri (birimiyle), yeri ve iki bilgi satırı ekranda.
- Format: 1080x1920, 30 fps, H.264 + AAC, 15-90 sn (genelde 35-50 sn). `encode` bunu sağlar.
- **Kompozisyon yatayda ORTALI: merkez `CX = 540` (kit.CX).** Sahneyi, başlıkları, kartları sola kaydırma.
  Güvenli alan için içeriği iki yandan **simetrik** daralt: önemli yazılar `SAFE_LEFT` (140) ile
  `SAFE_RIGHT` (940) arasında, `SAFE_TOP` (220) ile `SAFE_BOTTOM` (1540) arasında. Sola kaymış video
  telefonda yamuk görünür.
- Yazılar büyük ve kontrastlı (gövde ≥ 34 px, başlıklar ≥ 56 px, gerekiyorsa kontur/panel).
- Fotoğraf, logo, marka, gerçek kişi görseli yok; her şey kodla çizilir.
- Konu dosyasındaki `notlar` uyarısı varsa (ör. "yayından önce kontrol et") videoya dokunma, Telegram notu yeter.

## Fikir seçerken
Şablon kalıbı (her madde ayrı sahne + çubuk/daire) yerine konunun kendisinden bir **sahne/metafor** çıkar:
- derinlik → kesintisiz dalış (örnek), yükseklik → kameranın yükseldiği tırmanış / gökdelen silueti,
- uzunluk → harita üzerinde akan bir çizgi / yan yana uzanan şeritler, alan → üst üste bindirilen
  silüetler, nüfus → dolan kalabalık / ışıklanan şehir, sayı → yağan / dolan nesneler,
- uzay → yörüngeler, ölçekli küreler; hız → yarış pisti; zaman → saat / zaman çizgisi.
Kıyas için tanıdık bir ölçek ekle (Eyfel Kulesi, futbol sahası, Türkiye'nin yüzölçümü, İstanbul nüfusu...).
Her gün farklı bir renk dünyası ve kamera hareketi seç; son birkaç günün `bespoke/gunluk/` betiklerine bakıp tekrar etme.
Ses: arka planda **her zaman hafif bir müzik** olmalı: `soft_music(total)` (yumuşak piyano arpejleri, bas, hafif hi-hat;
istersen akorları/temposu konuya göre değiştir) ya da şablon müziği (`beat_bed`). İstersen altına çok kısık bir
`ambient_bed` ekle (×0,3). Sadece uğultu/drone yetmez. Üstüne sahneye uygun efektler (varışta `ping`, geçişte
`whoosh`, kart açılırken `pop`); hepsi konuşmanın altında kısılır.
Telaffuz: yerelde render'dan sonra seslendirmeyi kontrol et; espeak'in yanlış okuduğu kelimeler (yanlış vurgu,
yutulan son hece; ör. Ankara, Gaziantep) için `src/voice.py` içindeki `PHONEMES` sözlüğüne kalıcı düzeltme ekle.
