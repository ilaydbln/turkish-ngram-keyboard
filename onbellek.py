"""Kişiselleşen klavye — önbellek (cache) modeli.
Kullanıcının son yazdığı K kelime bir önbellekte tutulur; yakın zamanda geçen kelimeler yeniden gelmeye eğilimlidir:
    P(w | h) = (1 − λc) · P_interp(w | h) + λc · P_önbellek(w),   P_önbellek(w) = C_önbellek(w) / K
λc ve K doğrulama kümesinde seçilir; sonuç test kümesinde önbelleksiz trigram modeliyle karşılaştırılır."""
import json, math
from collections import Counter, deque
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from ngram import NGramModel

oku = lambda ad, kume: [s.split() for s in open(f"veri/{ad}_{kume}.txt", encoding="utf-8") if s.strip()]
DISARIDA = {"<s>", "</s>", "<SAYI>", "<UNK>"}          # önbelleğe girmeyen belirteçler


class Onbellek:  # son K kelime ve sayıları (kayan pencere)
    def __init__(self, K):
        self.K, self.sira, self.say = K, deque(), Counter()

    def ekle(self, w):
        if w in DISARIDA: return
        self.sira.append(w); self.say[w] += 1
        if len(self.sira) > self.K:
            eski = self.sira.popleft(); self.say[eski] -= 1
            if not self.say[eski]: del self.say[eski]

    def p(self, w):
        return self.say[w] / len(self.sira) if self.sira else 0.0


def olasilik(m, ob, lc, w, a, b):
    # Önbellek boşken λc = 0 alınır (yoksa olasılıkların toplamı 1 − λc olurdu)
    lc = lc if ob.sira else 0.0
    return (1 - lc) * (m.interp(w, a, b) if w in m.sozluk or w == "<UNK>" else 0.0) + lc * ob.p(w)


def perplexity(m, cumleler, lc, K):
    # Sözlük sabit: sözlük dışı hedef <UNK> olarak tahmin edilir; önbellekte <UNK> tutulmaz
    ob, log, N = Onbellek(K), 0.0, 0
    for c in cumleler:
        d = m.dolgu(c)
        for i in range(2, len(d)):
            log += math.log(olasilik(m, ob, lc, d[i], d[i - 2], d[i - 1])); N += 1
            ob.ekle(d[i])
    return math.exp(-log / N)


def oner(m, onceki, ob, lc, k=3):
    # ngram.py'deki oner ile aynı adaylar + önbellekteki en sık 20 kelime (sözlük dışı olanlar dahil)
    a, b = (["<s>", "<s>"] + [w if w in m.sozluk else "<UNK>" for w in onceki])[-2:]
    adaylar = {w for w, _ in m.uni.most_common(20)}
    adaylar |= {w for w, _ in m.devam[b].most_common(50)} | {w for w, _ in m.devam[a, b].most_common(50)}
    adaylar |= {w for w, _ in ob.say.most_common(20)}
    adaylar -= {"</s>", "<UNK>"}
    return [w for _, w in sorted(((olasilik(m, ob, lc, w, a, b), w) for w in adaylar), reverse=True)[:k]]


def tamamlama_basarimi(m, cumleler, lc, K, harf=2, k=3):
    # Önek tamamlama (demodaki gibi): kelimenin ilk `harf` harfi yazılmışken hedef ilk-1 / ilk-3 içinde mi?
    # Adaylar: sözlükte bu önekle başlayan tüm kelimeler (+ lc > 0 ise önbellekte bu önekle başlayanlar)
    if not hasattr(m, "onekler"):
        m.onekler = {}
        for w in m.sozluk:
            if w not in DISARIDA and w != "</s>": m.onekler.setdefault(w[:harf], []).append(w)
    ob, top1, topk, toplam, yeni = Onbellek(K), 0, 0, 0, 0
    for c in cumleler:
        for i, hedef in enumerate(c):
            if len(hedef) > harf and hedef not in DISARIDA:
                a, b = (["<s>", "<s>"] + [w if w in m.sozluk else "<UNK>" for w in c[:i]])[-2:]
                adaylar = set(m.onekler.get(hedef[:harf], []))
                if lc: adaylar |= {w for w in ob.say if w.startswith(hedef[:harf])}
                oneriler = [w for _, w in sorted(((olasilik(m, ob, lc, w, a, b), w) for w in adaylar), reverse=True)[:k]]
                toplam += 1
                top1 += bool(oneriler) and oneriler[0] == hedef
                topk += hedef in oneriler
                yeni += hedef in oneriler and hedef not in m.sozluk
            ob.ekle(hedef)
    return top1 / toplam, topk / toplam, yeni / toplam


def oneri_basarimi(m, cumleler, lc, K, k=3):
    # Önbellekte ham kelimeler tutulur: daha önce yazılmış yeni (sözlük dışı) bir kelime de önerilebilir
    ob, top1, topk, toplam, yeni = Onbellek(K), 0, 0, 0, 0
    for c in cumleler:
        for i, hedef in enumerate(c):
            oneriler = oner(m, c[:i], ob, lc, k)
            toplam += 1
            top1 += bool(oneriler) and oneriler[0] == hedef
            topk += hedef in oneriler
            yeni += hedef in oneriler and hedef not in m.sozluk
            ob.ekle(hedef)
    return top1 / toplam, topk / toplam, yeni / toplam


if __name__ == "__main__":
    LC = (0.0, 0.01, 0.02, 0.05, 0.1, 0.15, 0.2, 0.3)
    KLER = (25, 50, 100, 200, 500, 1000, 2000)
    sonuc, egri = {}, {}
    for ad in ("haber", "vikipedi"):
        m = NGramModel(3).egit(oku(ad, "egitim"))          # demodaki model: tam eğitim kümesi, kendi sözlüğü
        dv, ts = oku(ad, "dogrulama"), oku(ad, "test")
        m.lambda_ayarla(dv)
        # Izgara araması: doğrulama perplexity'sini en küçük yapan (λc, K)
        izgara = {(lc, K): perplexity(m, dv, lc, K) for lc in LC for K in KLER}
        lc, K = min(izgara, key=izgara.get)
        egri[ad] = [izgara[(l, K)] for l in LC]
        t1, t3, _ = m.oneri_basarimi(ts[:800])
        o1, o3, yeni = oneri_basarimi(m, ts[:800], lc, K)
        c1, c3, _ = tamamlama_basarimi(m, ts[:800], 0.0, K)
        d1, d3, dyeni = tamamlama_basarimi(m, ts[:800], lc, K)
        sonuc[ad] = {"lambda_c": lc, "K": K, "pp_once": m.perplexity(ts, "interpolasyon")[0], "pp_sonra": perplexity(m, ts, lc, K),
                     "ilk1_once": t1, "ilk3_once": t3, "ilk1_sonra": o1, "ilk3_sonra": o3, "yeni_kelime_isabeti": yeni,
                     "tamamlama_ilk1_once": c1, "tamamlama_ilk3_once": c3, "tamamlama_ilk1_sonra": d1, "tamamlama_ilk3_sonra": d3,
                     "tamamlama_yeni_kelime": dyeni}
        r = sonuc[ad]
        print(f"{ad:9s} λc={lc:<5} K={K:<5} PP {r['pp_once']:7.1f} → {r['pp_sonra']:7.1f} ({100 * (r['pp_sonra'] / r['pp_once'] - 1):+.1f}%)  "
              f"ilk-1 %{100 * t1:.1f} → %{100 * o1:.1f}  ilk-3 %{100 * t3:.1f} → %{100 * o3:.1f}")
        print(f"{'':9s} önek tamamlama (2 harf): ilk-1 %{100 * c1:.1f} → %{100 * d1:.1f}  ilk-3 %{100 * c3:.1f} → %{100 * d3:.1f}"
              f"  (sözlük dışı yeni kelimelerden gelen isabet %{100 * dyeni:.2f})")
    json.dump(sonuc, open("sonuclar/onbellek.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    # Grafik: doğrulama perplexity'si λc'ye göre (λc = 0 önbelleksiz model)
    fig, ax = plt.subplots(figsize=(6.4, 3.6))
    for ad, renk in (("haber", "#2457d6"), ("vikipedi", "#e8833a")):
        ax.plot(LC, [100 * (p / egri[ad][0] - 1) for p in egri[ad]], "o-", color=renk,
                label=f"{ad.capitalize()} (K = {sonuc[ad]['K']})")
    ax.axhline(0, color="#888", lw=0.8)
    ax.set_xlabel("Önbellek ağırlığı λc"); ax.set_ylabel("Doğrulama perplexity değişimi (%)")
    ax.set_title("Önbellek modeli: λc arttıkça perplexity"); ax.legend(frameon=False)
    plt.savefig("sonuclar/onbellek.png", dpi=150, bbox_inches="tight")
