# Türkçe n-gram Klavye — sizden öğrenen sonraki kelime tahmini

**[English README](README.md)** · **[Canlı demo](https://ilaydbln.github.io/turkish-ngram-keyboard/)** · **[Final raporu (PDF)](report/final_report_tr.pdf)**

Telefon klavyesi gibi sıradaki Türkçe kelimeyi öneren bir uygulama. Dil modeli, **Python ile sıfırdan yazılmış interpolasyonlu bir trigram modeli** (hazır n-gram kütüphanesi yok). Sözcü haberleri ve Türkçe Vikipedi ile eğitildi ve tarayıcıda internetsiz çalışan tek bir HTML dosyasına dönüştürüldü. Üstünde, **kullanıcının yazdığı kelimeleri öğrenen bir önbellek modeli** var: eğitimde hiç geçmeyen isimler ve konu kelimeleri, kullanıldıktan sonra önerilmeye başlıyor.

<p align="center"><img src="docs/assets/demo.gif" alt="Klavye, sözlükte olmayan 'zeynep' kelimesini önbellekten öğrenip öneriyor" width="820"></p>

## Öne çıkanlar

- **Sıfırdan dil modeli:** sayım, MLE, Laplace / add-k ve doğrusal interpolasyon, perplexity; λ ve k doğrulama kümesinde seçildi ([`ngram.py`](ngram.py)).
- **Kişiselleşme:** kayan pencereli önbellek modeli (Kuhn ve De Mori, 1990). Haberde perplexity'yi **%19,5** düşürdü (542,7 → 437,0), 2 harfle kelime tamamlamada ilk-3 isabeti **%39,1'den %43,9'a** çıkardı ([`onbellek.py`](onbellek.py)).
- **Açıklanabilir:** her önerinin trigram/bigram sayımları, MLE ve interpolasyonlu olasılığı ve önbellekten gelen payı görünüyor. Zincir kuralı paneli, tek bir görülmemiş n-gram'ın MLE'de cümle olasılığını nasıl sıfırladığını gösteriyor.
- **Canlı ölçüm:** siz yazarken klavye kendi ilk-3 isabetini ve önerileri kabul ederek kurtarılan tuş vuruşlarını ölçüyor.
- **Her yerde, internetsiz:** iki modelin bütün sayımları sıkıştırılıp tek HTML dosyasına gömüldü. Telefona uygulama olarak eklenebilir (PWA). Olasılıklar Python modeliyle birebir aynı.
- **Testli:** birim testleri elle hesaplanan olasılıkları, her yumuşatılmış dağılımın toplamının 1 olduğunu ve önbelleğin karışımı bozmadığını kontrol ediyor; GitHub Actions'ta otomatik çalışıyor.

## Sonuçlar

| Soru | Bulgu |
| --- | --- |
| Bigram mı trigram mı? | Yumuşatmasız ikisi de kullanılamaz (testteki trigramların %74'ü hiç görülmemiş, PP = ∞). İnterpolasyonla trigram kıl payı kazanıyor: **542,7'ye karşı 551,0**. |
| Derlem türü ne kadar önemli? | n-gram sırasından çok daha önemli: başka türde metinde perplexity **3,1–3,3 kat** artıyor. |
| Görülmemiş diziler ne yapıyor? | Yumuşatma olmadan test cümlelerinin **%96'sı** sıfır olasılık alıyor. Türkçe, aynı uzunlukta metinde İngilizceden **1,9 kat** fazla kelime biçimi içeriyor. |
| Önbellek işe yarıyor mu? (ek) | Konu devam ettiğinde evet: haberde **−%19,5**, karışık Vikipedi cümlelerinde **−%2,2** perplexity. |

## Çalıştırma

**Sadece demo:** [`demo/klavye_demo.html`](demo/klavye_demo.html) dosyasını tarayıcıda açın (sunucu ve internet gerekmez) ya da [canlı demoyu](https://ilaydbln.github.io/turkish-ngram-keyboard/) kullanın.

**Testler:**

```bash
pip install -r requirements-dev.txt
pytest
```

**Deneyleri yeniden üretmek:** derlemler bu repoda yok; `data/` klasörüne indirin (bağlantılar [İngilizce README](README.md#run-it)'de).

```bash
pip install -r requirements.txt
python onisleme.py          # ön işleme → veri/
python deneyler.py          # 3 araştırma sorusu → sonuclar/
python onbellek.py          # önbellek modeli → sonuclar/onbellek.json
python demo_disa_aktar.py   # sayımları dışa aktar → demo/modeller.json.gz.b64
python build_demo.py        # → demo/klavye_demo.html ve docs/index.html
```

> Python 3.12+ ile zemberek-python'un bağımlılığı antlr4'te `from typing.io import TextIO` satırı `from typing import TextIO` olarak düzeltilmelidir.

## Hazırlayanlar

**Emine Şule Yılmaz** ve **İlayda Bilen** — Doğal Dil İşlemeye Giriş (ders sorumlusu: Zeynep Altan), Yazılım Mühendisliği, Beykent Üniversitesi, 2026–2027 Güz.

## Lisans

Kod: [MIT](LICENSE). Demo, Sözcü Haber Derlemi 2014 (Toraman ve Can, 2017; CC BY-NC-SA 4.0) ve Turkish-WikiNER'den (Altinok, 2023) türetilmiş toplu n-gram sayımları içerir; bu sayımlar kaynaklarının lisanslarına tabidir ve ticari olmayan kullanım içindir.
