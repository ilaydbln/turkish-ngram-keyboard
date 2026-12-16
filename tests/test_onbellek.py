"""Unit tests for the cache (personalisation) model."""
import pytest

from ngram import NGramModel
from onbellek import DISARIDA, Onbellek, olasilik

CORPUS = [
    "bugün hava çok güzel".split(),
    "bugün okula gittim".split(),
    "hava çok soğuk".split(),
]


@pytest.fixture
def model():
    m = NGramModel(3, min_frekans=1).egit(CORPUS)
    m.lambdalar = (0.5, 0.4, 0.1)
    return m


def test_sliding_window_keeps_last_k_words():
    ob = Onbellek(K=3)
    for w in "a b c d".split():
        ob.ekle(w)
    assert list(ob.sira) == ["b", "c", "d"]
    assert "a" not in ob.say                               # dropped word is removed from the counts
    assert ob.p("b") == pytest.approx(1 / 3)


def test_special_tokens_never_enter_the_cache():
    ob = Onbellek(K=10)
    for w in DISARIDA:
        ob.ekle(w)
    assert len(ob.sira) == 0


def test_empty_cache_gives_zero():
    assert Onbellek(K=5).p("zeynep") == 0.0


def test_empty_cache_keeps_distribution_normalised(model):
    # λc is switched off while the cache is empty, otherwise probabilities would sum to 1 − λc
    ob = Onbellek(K=5)
    total = sum(olasilik(model, ob, 0.1, w, "<s>", "bugün") for w in model.sozluk)
    assert total == pytest.approx(1.0, abs=1e-9)


def test_cache_mixture_sums_to_one_over_vocab_plus_new_words(model):
    ob = Onbellek(K=5)
    for w in "zeynep ile hava zeynep".split():               # "zeynep" and "ile" are not in the vocabulary
        ob.ekle(w)
    words = model.sozluk | set(ob.say)
    total = sum(olasilik(model, ob, 0.1, w, "<s>", "bugün") for w in words)
    assert total == pytest.approx(1.0, abs=1e-9)


def test_out_of_vocabulary_word_becomes_predictable(model):
    ob = Onbellek(K=5)
    assert olasilik(model, ob, 0.1, "zeynep", "<s>", "bugün") == 0
    ob.ekle("zeynep")
    assert olasilik(model, ob, 0.1, "zeynep", "<s>", "bugün") == pytest.approx(0.1)
