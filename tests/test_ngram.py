"""Unit tests for the n-gram model on a tiny hand-checkable corpus."""
import math

import pytest

from ngram import NGramModel

CORPUS = [
    "kredi kartı limiti arttı".split(),
    "kredi kartı taksit yaptı".split(),
    "kredi kartı numarası çalındı".split(),
    "banka kartı limiti düştü".split(),
]


@pytest.fixture
def model():
    # min_frekans=1 keeps every word, so the counts below are easy to verify by hand
    return NGramModel(3, min_frekans=1).egit(CORPUS)


def test_counts(model):
    assert model.bag2["kredi", "kartı"] == 3
    assert model.tri["kredi", "kartı", "limiti"] == 1
    assert model.bag1["kartı"] == 4
    assert model.bi["kartı", "limiti"] == 2
    # every sentence contributes its words plus </s>
    assert model.N == sum(len(c) + 1 for c in CORPUS)


def test_mle_matches_hand_calculation(model):
    assert model.mle("limiti", "kredi", "kartı", 3) == pytest.approx(1 / 3)
    assert model.mle("limiti", "kredi", "kartı", 2) == pytest.approx(2 / 4)
    assert model.mle("arttı", "x", "kartı", 2) == 0          # unseen bigram → 0
    assert model.mle("arttı", "yok", "yok", 3) == 0          # unseen context → 0, no division by zero


def test_laplace_formula(model):
    # (C + 1) / (C(context) + V)
    assert model.addk("limiti", "kredi", "kartı", 3, 1) == pytest.approx((1 + 1) / (3 + model.V))


@pytest.mark.parametrize("n,method", [(2, "laplace"), (3, "laplace"), (3, "interpolasyon")])
def test_distributions_sum_to_one(model, n, method):
    model.n = n
    model.lambdalar = (0.5, 0.4, 0.1)
    total = sum(model.olasilik(w, "kredi", "kartı", method) for w in model.sozluk)
    assert total == pytest.approx(1.0, abs=1e-9)


def test_interpolation_never_zero(model):
    model.lambdalar = (0.5, 0.4, 0.1)
    for w in model.sozluk:
        assert model.interp(w, "hiç", "görülmedi") > 0


def test_perplexity_infinite_for_mle_on_unseen_and_finite_with_smoothing(model):
    test = ["banka kartı taksit yaptı".split()]          # "banka kartı taksit" never seen
    pp_mle, zeros, n = model.perplexity(test, "mle")
    assert math.isinf(pp_mle) and zeros >= 1 and n == 5
    model.lambdalar = (0.5, 0.4, 0.1)
    pp_interp, zeros, _ = model.perplexity(test, "interpolasyon")
    assert math.isfinite(pp_interp) and zeros == 0


def test_unknown_words_map_to_unk():
    m = NGramModel(3, min_frekans=2).egit(CORPUS)            # words seen once fall out of the vocabulary
    assert "arttı" not in m.sozluk
    assert m.dolgu(["arttı"]) == ["<s>", "<s>", "<UNK>", "</s>"]


def test_suggestions_rank_seen_continuations_first(model):
    model.lambdalar = (0.5, 0.4, 0.1)
    words = [w for w, _ in model.oner(["kredi", "kartı"], k=3)]
    assert set(words) == {"limiti", "taksit", "numarası"}
    assert "</s>" not in words and "<UNK>" not in words


def test_lambda_tuning_returns_valid_weights(model):
    pp, lambdas = model.lambda_ayarla(["kredi kartı limiti düştü".split()])
    assert math.isfinite(pp)
    assert sum(lambdas) == pytest.approx(1.0)
    assert all(l > 0 for l in lambdas)
