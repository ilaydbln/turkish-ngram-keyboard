"""Deneyler — AS1: bigram mı trigram mı?  AS2: derlem türünün etkisi.  AS3: sıfır olasılık / seyreklik."""
import glob, random, re
from collections import Counter
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from ngram import NGramModel

oku = lambda ad, kume: [s.split() for s in open(f"veri/{ad}_{kume}.txt", encoding="utf-8") if s.strip()]
D = {ad: {k: oku(ad, k) for k in ("egitim", "dogrulama", "test")} for ad in ("haber", "vikipedi")}
plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "savefig.dpi": 150, "savefig.bbox": "tight"})


def kes(cumleler, kelime):  # ilk `kelime` kadar kelimeyi al (eşit boyutlu eğitim için)
    out, t = [], 0
    for c in cumleler:
        if t >= kelime: break
        out.append(c); t += len(c)
    return out


# Adil karşılaştırma için haber eğitim kümesi Vikipedi ile aynı boyuta indirilir
esit = min(sum(map(len, D[a]["egitim"])) for a in D)
for a in D:
    D[a]["esit"] = kes(D[a]["egitim"], esit)
tr, dv, ts = D["haber"]["egitim"], D["haber"]["dogrulama"], D["haber"]["test"]

# ---------------- AS1: n × yumuşatma yöntemi (haber derlemi)
print("=== AS1 ===")
as1 = {}
for n in (1, 2, 3):
    m = NGramModel(n).egit(tr)
    r = {"egitim_mle": m.perplexity(tr)[0]}
    r["test_mle"], sifir, N = m.perplexity(ts)
    r["laplace"] = m.perplexity(ts, "laplace")[0]
    m.k_ayarla(dv); r["addk"] = m.perplexity(ts, "addk")[0]
    r["interp"] = r["addk"]
    if n > 1:
        m.lambda_ayarla(dv); r["interp"], r["lam"] = m.perplexity(ts, "interpolasyon")[0], m.lambdalar
        r["top1"], r["top3"], _ = m.oneri_basarimi(ts[:800])
    as1[n] = r
    print(f"n={n} eğitim-MLE {r['egitim_mle']:.1f} | test-MLE {r['test_mle']:.1f} (sıfır olasılık %{100*sifir/N:.1f}) | "
          f"Laplace {r['laplace']:.1f} | add-k (k={m.k}) {r['addk']:.1f}"
          + (f" | interpolasyon {r['interp']:.1f} λ={m.lambdalar} | ilk-1 %{100*r['top1']:.1f} ilk-3 %{100*r['top3']:.1f}" if n > 1 else ""))

fig, ax = plt.subplots(figsize=(7.5, 4))
for j, (k, ad, renk) in enumerate([("laplace", "Laplace (add-1)", "#888"), ("addk", "Add-k", "#d9822b"), ("interp", "İnterpolasyon", "#2a6fb0")]):
    xs, ys = [i + (j - 1) * .26 for i in range(3)], [as1[n][k] for n in (1, 2, 3)]
    ax.bar(xs, ys, .25, label=ad, color=renk)
    for x, y in zip(xs, ys): ax.text(x, y, f"{y:,.0f}", ha="center", va="bottom", fontsize=8)
ax.set_xticks(range(3), ["Unigram", "Bigram", "Trigram"]); ax.set_ylabel("Test perplexity (düşük = iyi)")
ax.set_title("Haber derlemi: model sırası ve yumuşatma yöntemine göre perplexity"); ax.legend(frameon=False)
fig.savefig("sonuclar/as1_perplexity.png")

# ---------------- AS2: eğitim derlemi × test derlemi (eşit boyut, ortak sözlük)
print("\n=== AS2 ===")
sayim = Counter(w for a in D for c in D[a]["esit"] for w in c)
ORTAK = {w for w, s in sayim.items() if s >= 2}  # perplexity ancak aynı sözlükle karşılaştırılabilir
as2 = {}
for egt in D:
    m = NGramModel(3).egit(D[egt]["esit"], sozluk=ORTAK)
    m.lambda_ayarla(D[egt]["dogrulama"])
    for tst in D:
        toks = [w for c in D[tst]["test"] for w in c]
        pp = m.perplexity(D[tst]["test"], "interpolasyon")[0]
        oov = sum(w not in m.sozluk for w in toks) / len(toks)
        t1, t3, _ = m.oneri_basarimi(D[tst]["test"][:800])
        as2[egt, tst] = (pp, t3)
        print(f"eğitim={egt:8s} test={tst:8s} PP={pp:7.1f} OOV=%{100*oov:.1f} ilk-1=%{100*t1:.1f} ilk-3=%{100*t3:.1f}")

fig, axs = plt.subplots(1, 2, figsize=(9, 3.6))
sira = [("haber", "haber"), ("haber", "vikipedi"), ("vikipedi", "vikipedi"), ("vikipedi", "haber")]
etiket, renk = ["Haber→Haber", "Haber→Viki", "Viki→Viki", "Viki→Haber"], ["#2a6fb0", "#9cc0e3", "#d9822b", "#f0c08f"]
for ax, i, baslik, f in ((axs[0], 0, "Test perplexity", "{:,.0f}"), (axs[1], 1, "İlk-3 öneri isabeti (%)", "%{:.1f}")):
    ys = [as2[s][i] * (100 if i else 1) for s in sira]
    ax.bar(etiket, ys, color=renk); ax.set_title(baslik); ax.tick_params(axis="x", labelsize=8.5)
    for x, y in enumerate(ys): ax.text(x, y, f.format(y), ha="center", va="bottom", fontsize=8)
fig.suptitle("Eğitim derlemi → test derlemi (trigram, interpolasyon, eşit eğitim boyutu, ortak sözlük)", fontsize=10.5)
fig.tight_layout(); fig.savefig("sonuclar/as2_derlem.png")

# ---------------- AS3: sıfır olasılık ve seyreklik
print("\n=== AS3 ===")


def gorulmemis(m, cumleler):  # testte eğitimde hiç görülmemiş bigram/trigram oranı + olasılığı 0 olan cümle oranı
    bi = tri = top = cb = ct = 0
    for c in cumleler:
        d = m.dolgu(c)
        yb = [m.bi[d[i-1], d[i]] == 0 for i in range(2, len(d))]
        yt = [m.tri[d[i-2], d[i-1], d[i]] == 0 for i in range(2, len(d))]
        bi, tri, top, cb, ct = bi + sum(yb), tri + sum(yt), top + len(yb), cb + any(yb), ct + any(yt)
    return bi / top, tri / top, cb / len(cumleler), ct / len(cumleler)


m3 = NGramModel(3).egit(tr)
print("Görülmemiş bigram %{:.1f}, trigram %{:.1f} | P(cümle)=0: bigram %{:.1f}, trigram %{:.1f}".format(*[100 * x for x in gorulmemis(m3, ts)]))
print(f"Yalnızca bir kez görülmüş trigram bağlamı: %{100 * sum(v == 1 for v in m3.bag2.values()) / len(m3.bag2):.1f}")

# Öğrenme eğrisi — sözlük sabit tutulur
SABIT = m3.sozluk - {"</s>", "<UNK>"}
egri = []
for oran in (.05, .1, .2, .4, .6, .8, 1):
    alt = tr[:int(len(tr) * oran)]
    m2, m3_ = NGramModel(2).egit(alt, SABIT), NGramModel(3).egit(alt, SABIT)
    m2.lambdalar, m3_.lambdalar = as1[2]["lam"], as1[3]["lam"]  # AS1'de doğrulama ile bulunan λ'lar
    g = gorulmemis(m3_, ts)
    egri.append((sum(map(len, alt)), g[0], g[1], m2.perplexity(ts, "interpolasyon")[0], m3_.perplexity(ts, "interpolasyon")[0]))
    print(f"  {egri[-1][0]:>7,} kelime: görülmemiş bigram %{100*g[0]:.1f} trigram %{100*g[1]:.1f} | PP bigram {egri[-1][3]:.1f} trigram {egri[-1][4]:.1f}")

fig, axs = plt.subplots(1, 2, figsize=(9.5, 3.6))
xs = [e[0] / 1000 for e in egri]
for ax, (ib, it), ylab, baslik in ((axs[0], (1, 2), "Testte görülmemiş n-gram (%)", "Seyreklik"),
                                   (axs[1], (3, 4), "Test perplexity (interpolasyon)", "Perplexity")):
    k = 100 if ib == 1 else 1
    ax.plot(xs, [e[ib] * k for e in egri], "o-", color="#d9822b", label="Bigram")
    ax.plot(xs, [e[it] * k for e in egri], "o-", color="#2a6fb0", label="Trigram")
    ax.set(xlabel="Eğitim boyutu (bin kelime)", ylabel=ylab, title=baslik); ax.legend(frameon=False)
axs[0].set_ylim(0, 100)
fig.tight_layout(); fig.savefig("sonuclar/as3_ogrenme_egrisi.png")

# Sözlük büyümesi: Türkçe ve İngilizce (Brown)
brown = [[k for t in satir.split() if re.fullmatch(r"[a-z]+(?:'[a-z]+)?", k := t.rsplit("/", 1)[0].lower())]
         for f in sorted(glob.glob("data/brown/brown/c[a-r][0-9][0-9]")) for satir in open(f, encoding="utf-8")]
brown = [c for c in brown if c]
random.Random(1).shuffle(brown)
kaynak = {"Türkçe haber": [w for c in tr for w in c], "Türkçe Vikipedi": [w for c in D["vikipedi"]["egitim"] for w in c],
          "İngilizce (Brown)": [w for c in brown for w in c]}
fig, ax = plt.subplots(figsize=(6.5, 3.8))
for (ad, toks), renk in zip(kaynak.items(), ["#2a6fb0", "#d9822b", "#888"]):
    toks, gor, nokta = [w for w in toks if w != "<SAYI>"][:230_000], set(), []
    for i, w in enumerate(toks, 1):
        gor.add(w)
        if i % 10_000 == 0: nokta.append((i / 1000, len(gor) / 1000))
    tek = sum(s == 1 for s in Counter(toks).values())
    print(f"  {ad:18s}: {len(toks):,} kelimede {len(gor):,} farklı biçim, tek kez geçen %{100*tek/len(gor):.1f}")
    ax.plot(*zip(*nokta), lw=2, color=renk, label=ad)
ax.set(xlabel="Okunan kelime sayısı (bin)", ylabel="Farklı kelime biçimi (bin)", title="Sözlük büyümesi: Türkçe ve İngilizce")
ax.legend(frameon=False); fig.savefig("sonuclar/as3_heaps.png")
