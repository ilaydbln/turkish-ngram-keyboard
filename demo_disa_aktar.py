"""Haber ve Vikipedi modellerinin tüm sayımlarını demo için gzip'li JSON'a aktarır."""
import base64, gzip, json
from ngram import NGramModel

oku = lambda ad, kume: [s.split() for s in open(f"veri/{ad}_{kume}.txt", encoding="utf-8") if s.strip()]
cikti = {}
for ad in ("haber", "vikipedi"):
    m = NGramModel(3).egit(oku(ad, "egitim"))
    m.lambda_ayarla(oku(ad, "dogrulama"))
    kelimeler = [w for w, _ in m.uni.most_common()] + sorted(w for w in m.sozluk if w not in m.uni)
    idx = {"<s>": -1, **{w: i for i, w in enumerate(kelimeler)}}
    # bağlam → [toplam sayım, kelime, sayı, kelime, sayı, ...]
    liste = lambda bag, toplam: [toplam] + [x for w, s in m.devam[bag].most_common() for x in (idx[w], s)]
    cikti[ad] = {"kelimeler": kelimeler, "uni": [m.uni[w] for w in kelimeler], "N": m.N, "V": m.V,
                 "bi": {idx[b]: liste(b, m.bag1[b]) for b in m.bag1},
                 "tri": {f"{idx[a]} {idx[b]}": liste((a, b), m.bag2[a, b]) for a, b in m.bag2},
                 "lambdalar": m.lambdalar, "egitim_kelime": m.N}
    print(ad, "λ =", m.lambdalar)

veri = json.dumps(cikti, ensure_ascii=False, separators=(",", ":")).encode()
open("demo/modeller.json.gz.b64", "w").write(base64.b64encode(gzip.compress(veri, 9)).decode())
