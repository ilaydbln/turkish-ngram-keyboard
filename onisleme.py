"""Ön işleme: cümlelere ayır → küçük harf → noktalama temizliği → <SAYI> → %80/%10/%10 böl."""
import glob, os, random, re
from zemberek import TurkishSentenceExtractor

HARF = r"[^\W\d_]"
KELIME = re.compile(rf"{HARF}+(?:'{HARF}+)*|[0-9]+(?:[.,:][0-9]+)*(?:'{HARF}+)?")
os.makedirs("veri", exist_ok=True)


def belirtecle(cumle):
    cumle = cumle.replace("I", "ı").replace("İ", "i").lower().replace("’", "'")  # Türkçe küçük harf
    return ["<SAYI>" if any(c.isdigit() for c in t) else t for t in KELIME.findall(cumle)]


def haber():  # Sözcü haberleri: her dosya bir haber; "Başlık. Özet ... Gövde" → gövde alınır
    ayirici = TurkishSentenceExtractor()
    for yol in sorted(glob.glob("data/sozcu/*/*.txt")):
        metin = open(yol, encoding="utf-8").read().strip().split(" ... ", 1)[-1]
        yield [c for c in map(belirtecle, ayirici.from_paragraph(metin)) if len(c) >= 3]


def vikipedi():  # Turkish-WikiNER: satır başına bir kelime, cümleler boş satırla ayrılmış
    for parca in ("train", "dev", "test"):
        dosya = open(f"data/Turkish-Wiki-NER-Dataset/Turkish-Wiki-NER-Dataset/{parca}.conll", encoding="utf-8")
        for blok in dosya.read().split("\n\n"):
            c = belirtecle(" ".join(s.split("\t")[0] for s in blok.splitlines() if s.strip()))
            if len(c) >= 3:
                yield [c]


def kaydet(ad, belgeler):
    gorulen, temiz = set(), []
    for b in belgeler:  # tekrarlanan cümleleri at
        b = [c for c in b if " ".join(c) not in gorulen and not gorulen.add(" ".join(c))]
        if b:
            temiz.append(b)
    random.Random(42).shuffle(temiz)
    n = len(temiz)
    for kume, parca in (("egitim", temiz[:int(n * .8)]), ("dogrulama", temiz[int(n * .8):int(n * .9)]), ("test", temiz[int(n * .9):])):
        with open(f"veri/{ad}_{kume}.txt", "w", encoding="utf-8") as f:
            f.writelines(" ".join(c) + "\n" for b in parca for c in b)


kaydet("haber", haber())
kaydet("vikipedi", vikipedi())
