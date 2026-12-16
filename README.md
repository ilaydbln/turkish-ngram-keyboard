# Turkish n-gram Keyboard — next-word prediction that learns from you

[![tests](https://github.com/ilaydbln/turkish-ngram-keyboard/actions/workflows/tests.yml/badge.svg)](https://github.com/ilaydbln/turkish-ngram-keyboard/actions/workflows/tests.yml)
[![Live demo](https://img.shields.io/badge/live_demo-open-ff5a1f)](https://ilaydbln.github.io/turkish-ngram-keyboard/)
![Python](https://img.shields.io/badge/python-3.10%2B-3776ab)
![No dependencies in the browser](https://img.shields.io/badge/browser-offline%2C_no_server-2457d6)

**[Türkçe README](README.tr.md)** · **[Live demo](https://ilaydbln.github.io/turkish-ngram-keyboard/)** · **[Final report (TR, PDF)](report/final_report_tr.pdf)**

A phone-style keyboard that suggests the next Turkish word. The language model is an **interpolated trigram model written from scratch in Python** (no NLTK/KenLM), trained on Turkish news and Wikipedia, and shipped to the browser as a single offline HTML file. On top of it sits a **cache model that learns the words you type**, so names and topic words that were never in the training data start being suggested after you use them.

<p align="center"><img src="docs/assets/demo.gif" alt="Typing 'zeynep' three times: when the user later types 'ze', the keyboard suggests 'zeynep' from its cache, although the word is not in the model's vocabulary" width="820"></p>

<sub>The interface is in Turkish. “zeynep” (a name) is not in the model's vocabulary. After the user types it a few times, typing “ze” brings it to the top: the orange bar under a suggestion is the part of its probability that comes from the cache.</sub>

## Highlights

- **From-scratch language modelling**: counting, MLE, Laplace / add-k and linear interpolation, perplexity, and λ / k tuned on a validation set ([`ngram.py`](ngram.py), 109 lines).
- **Personalisation**: a sliding-window cache model (Kuhn & De Mori, 1990) mixed with the trigram model. On news text it cuts perplexity by **19.5 %** (542.7 → 437.0) and raises 2-letter word completion top-3 accuracy from **39.1 % to 43.9 %** ([`onbellek.py`](onbellek.py)).
- **Explainable**: for every suggestion the app shows the trigram/bigram counts, MLE and interpolated probabilities, and how much came from the cache. A chain-rule panel shows why one unseen n-gram makes an MLE sentence probability 0.
- **Live self-evaluation**: while you type, the app measures its own top-3 hit rate and the keystrokes saved by accepting suggestions.
- **Runs anywhere, offline**: every n-gram count of both models (trained on ~370k and ~250k tokens) is gzip-compressed and embedded in one HTML file. Installable as a PWA and works on phones. Probabilities match the Python model exactly (checked on eight inputs).
- **Tested**: unit tests check hand-calculated probabilities, that every smoothed distribution sums to 1, and that the cache keeps the mixture normalised ([`tests/`](tests), run in CI).

## Results

Three research questions, answered on held-out test sets (full tables in the [report](report/final_report_tr.pdf)):

| Question | Finding |
| --- | --- |
| Bigram or trigram? | Without smoothing both are unusable (test perplexity ∞; 74 % of test trigrams never seen). With interpolation the trigram wins by a hair: **542.7 vs 551.0**. Laplace makes the trigram 3× *worse* than the bigram. |
| Does the training genre matter? | Much more than the n-gram order. A model tested on the other genre has **3.1–3.3× higher perplexity** and loses 4–7.5 points of top-3 accuracy. |
| What do unseen sequences do? | Without smoothing **96 %** of test sentences get probability 0. Turkish produces **1.9× more distinct word forms** than English (Brown corpus) for the same amount of text, which is why data stays sparse. |
| Does the cache help? (added) | Yes when the topic continues: **−19.5 %** perplexity on news, **−2.2 %** on shuffled Wikipedia sentences. |

<p align="center"><img src="sonuclar/onbellek.png" alt="Validation perplexity as a function of the cache weight" width="420"> <img src="sonuclar/as3_ogrenme_egrisi.png" alt="Unseen n-gram rate and perplexity versus training size" width="420"></p>

## How it works

```
raw text ─► onisleme.py ─► veri/*.txt ─► ngram.py ◄─ deneyler.py   (research questions, tables, plots)
 (news,       sentence split,             counts,  ◄─ onbellek.py   (cache model, λc/K search, results)
  Wikipedia)  Turkish lowercase,          smoothing,
              <SAYI>, train/val/test      suggestions ─► demo_disa_aktar.py ─► build_demo.py ─► docs/index.html
```

The suggestion score is

```
P(w | a b) = (1 − λc) · [ λ1·P_Laplace(w) + λ2·P_MLE(w | b) + λ3·P_MLE(w | a b) ] + λc · C_lastK(w) / K
```

with λ = (0.5, 0.4, 0.1) and, for news, λc = 0.1 and K = 100, all chosen on the validation set.

<p align="center"><img src="docs/assets/mobile.png" alt="The keyboard on a phone" width="260"></p>

## Run it

**Just the demo:** open [`demo/klavye_demo.html`](demo/klavye_demo.html) in a browser (no server, no internet), or use the [live demo](https://ilaydbln.github.io/turkish-ngram-keyboard/).

**Tests:**

```bash
pip install -r requirements-dev.txt
pytest
```

**Reproduce the experiments.** The corpora are not redistributed here; download them into `data/`:

| Folder | Source |
| --- | --- |
| `data/sozcu/` | [Sözcü News Corpus 2014](https://github.com/BilkentInformationRetrievalGroup/TUBITAK113E249) (extract `SozcuNewsCollection2014.rar`) |
| `data/Turkish-Wiki-NER-Dataset/` | [Turkish-WikiNER](https://github.com/turkish-nlp-suite/Turkish-Wiki-NER-Dataset) |
| `data/brown/` | [Brown corpus (NLTK data)](https://raw.githubusercontent.com/nltk/nltk_data/gh-pages/packages/corpora/brown.zip) |

```bash
pip install -r requirements.txt
python onisleme.py          # preprocess → veri/
python deneyler.py          # research questions 1–3 → sonuclar/
python onbellek.py          # cache model → sonuclar/onbellek.json
python demo_disa_aktar.py   # export counts → demo/modeller.json.gz.b64
python build_demo.py        # → demo/klavye_demo.html and docs/index.html
```

> With Python 3.12+, `zemberek-python`'s dependency `antlr4` needs one line changed: `from typing.io import TextIO` → `from typing import TextIO`.

## Repository layout

| Path | What it is |
| --- | --- |
| `ngram.py` | n-gram model: counting, MLE, add-k, interpolation, perplexity, suggestions |
| `onisleme.py` | preprocessing: Zemberek sentence splitting, Turkish lowercasing (I→ı, İ→i), `<SAYI>`, split by article |
| `deneyler.py` | experiments for the three research questions |
| `onbellek.py` | cache model, λc/K grid search, evaluation |
| `demo/sablon.html` | keyboard app source (HTML/CSS/JS, ~450 lines) |
| `docs/` | built app for GitHub Pages + PWA manifest and service worker |
| `sonuclar/` | result tables (JSON) and figures |
| `report/` | final project report (Turkish) |

Source code and comments are in Turkish (course project); function names map as `egit` = train, `oner` = suggest, `olasilik` = probability, `onbellek` = cache.

## Authors

**Emine Şule Yılmaz** and **İlayda Bilen** — Introduction to Natural Language Processing (instructor: Zeynep Altan), Software Engineering, Beykent University, Fall 2026.

## License

Code: [MIT](LICENSE). The built demo embeds aggregated n-gram counts derived from the Sözcü News Corpus 2014 (Toraman & Can, 2017; CC BY-NC-SA 4.0) and Turkish-WikiNER (Altinok, 2023); those counts follow the licenses of their sources and are for non-commercial use.
