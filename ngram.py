"""Türkçe n-gram dil modeli: sayım, MLE, add-k (Laplace), interpolasyon, perplexity, öneri."""
import math
from collections import Counter, defaultdict


class NGramModel:
    def __init__(self, n=3, min_frekans=2):
        self.n, self.min_frekans = n, min_frekans
        self.k, self.lambdalar = 1.0, (0.1, 0.3, 0.6)

    # Cümle → <s> <s> w1 ... wn </s>; sözlükte olmayan kelime <UNK> olur
    def dolgu(self, c):
        return ["<s>", "<s>"] + [w if w in self.sozluk else "<UNK>" for w in c] + ["</s>"]

    def egit(self, cumleler, sozluk=None):
        sayim = Counter(w for c in cumleler for w in c)
        self.sozluk = set(sozluk) if sozluk else {w for w, s in sayim.items() if s >= self.min_frekans}
        self.sozluk |= {"</s>", "<UNK>"}
        self.V = len(self.sozluk)
        self.uni, self.bi, self.tri, self.bag1, self.bag2 = Counter(), Counter(), Counter(), Counter(), Counter()
        self.devam = defaultdict(Counter)  # öneri için: bağlam → sonraki kelimeler
        for c in cumleler:
            d = self.dolgu(c)
            for i in range(2, len(d)):
                a, b, w = d[i - 2], d[i - 1], d[i]
                self.uni[w] += 1
                self.bi[b, w] += 1; self.bag1[b] += 1
                self.tri[a, b, w] += 1; self.bag2[a, b] += 1
                self.devam[b][w] += 1; self.devam[a, b][w] += 1
        self.N = sum(self.uni.values())
        return self

    # P(w | a b) — MLE: C(bağlam, w) / C(bağlam)
    def mle(self, w, a, b, n):
        if n == 1: return self.uni[w] / self.N
        if n == 2: return self.bi[b, w] / self.bag1[b] if self.bag1[b] else 0
        return self.tri[a, b, w] / self.bag2[a, b] if self.bag2[a, b] else 0

    # Add-k: (C + k) / (C(bağlam) + k·V); k = 1 ise Laplace
    def addk(self, w, a, b, n, k):
        pay, payda = {1: (self.uni[w], self.N), 2: (self.bi[b, w], self.bag1[b]), 3: (self.tri[a, b, w], self.bag2[a, b])}[n]
        return (pay + k) / (payda + k * self.V)

    # İnterpolasyon: λ1·P(w) + λ2·P(w|b) + λ3·P(w|a b)
    def interp(self, w, a, b):
        l1, l2, l3 = self.lambdalar
        p1, p2 = self.addk(w, a, b, 1, 1), self.mle(w, a, b, 2)
        if self.n == 1: return p1
        if self.n == 2: return (l1 * p1 + l2 * p2) / (l1 + l2)
        return l1 * p1 + l2 * p2 + l3 * self.mle(w, a, b, 3)

    def olasilik(self, w, a, b, yontem):
        return {"mle": lambda: self.mle(w, a, b, self.n), "laplace": lambda: self.addk(w, a, b, self.n, 1),
                "addk": lambda: self.addk(w, a, b, self.n, self.k), "interpolasyon": lambda: self.interp(w, a, b)}[yontem]()

    # PP = exp(-1/N Σ log P); tek bir sıfır olasılık varsa PP = ∞
    def perplexity(self, cumleler, yontem="mle"):
        log, N, sifir = 0.0, 0, 0
        for c in cumleler:
            d = self.dolgu(c)
            for i in range(2, len(d)):
                p = self.olasilik(d[i], d[i - 2], d[i - 1], yontem)
                N += 1
                if p > 0: log += math.log(p)
                else: sifir += 1
        return (math.inf if sifir else math.exp(-log / N)), sifir, N

    # λ ve k, doğrulama kümesinde perplexity'yi en küçük yapan değerler seçilerek ayarlanır
    def lambda_ayarla(self, dogrulama):
        en_iyi = (math.inf, None)
        for l1 in [i / 10 for i in range(1, 10)]:
            for l2 in [i / 10 for i in range(1, 10)]:
                l3 = round(1 - l1 - l2, 2) if self.n == 3 else 0.0
                if (self.n == 3 and l3 <= 0) or (self.n == 2 and abs(l1 + l2 - 1) > 1e-9):
                    continue
                self.lambdalar = (l1, l2, l3)
                pp = self.perplexity(dogrulama, "interpolasyon")[0]
                if pp < en_iyi[0]: en_iyi = (pp, self.lambdalar)
        self.lambdalar = en_iyi[1]
        return en_iyi

    def k_ayarla(self, dogrulama):
        en_iyi = (math.inf, 1)
        for self.k in (1, .5, .1, .05, .01, .005, .001):
            pp = self.perplexity(dogrulama, "addk")[0]
            if pp < en_iyi[0]: en_iyi = (pp, self.k)
        self.k = en_iyi[1]
        return en_iyi

    # Öneri: son iki kelimeye bak, adayları interpolasyonlu olasılığa göre sırala, ilk k'yı ver
    def oner(self, onceki, k=3):
        a, b = (["<s>", "<s>"] + [w if w in self.sozluk else "<UNK>" for w in onceki])[-2:]
        adaylar = {w for w, _ in self.uni.most_common(20)}
        if self.n >= 2: adaylar |= {w for w, _ in self.devam[b].most_common(50)}
        if self.n >= 3: adaylar |= {w for w, _ in self.devam[a, b].most_common(50)}
        adaylar -= {"</s>", "<UNK>"}
        en_iyiler = sorted(((self.interp(w, a, b), w) for w in adaylar), reverse=True)[:k]
        return [(w, p) for p, w in en_iyiler]

    # İlk-1 / ilk-k isabeti: gerçek sonraki kelime önerilerin arasında mı?
    def oneri_basarimi(self, cumleler, k=3):
        top1 = topk = toplam = 0
        for c in cumleler:
            for i, hedef in enumerate(c):
                oneriler = [w for w, _ in self.oner(c[:i], k)]
                toplam += 1
                top1 += bool(oneriler) and oneriler[0] == hedef
                topk += hedef in oneriler
        return top1 / toplam, topk / toplam, toplam
