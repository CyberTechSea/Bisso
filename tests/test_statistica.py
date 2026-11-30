import random

from bisso.statistica import benford, benjamini_hochberg, estrai_test, grim, ricalcolo_p


def p(s):
    return ricalcolo_p(estrai_test(s)[0])


def test_coerente():
    assert p("t(28) = 2.20, p = .036").coerente


def test_incoerente_non_decisivo():
    t = p("t(28) = 2.20, p = .01")
    assert not t.coerente and not t.errore_decisivo


def test_decisivo():
    t = p("t(28) = 1.20, p = .03")
    assert not t.coerente and t.errore_decisivo


def test_F_e_altri():
    assert not p("F(2, 45) = 3.12, p < .05").coerente
    assert p("F(2, 45) = 4.12, p < .05").coerente
    assert p("χ2(1, N = 100) = 3.84, p = .05").coerente
    assert p("r(48) = .32, p = .02").coerente
    assert p("z = 1.96, p = .05").coerente


def test_grim():
    assert grim("5.19", 28)["possibile"] is False
    assert grim("5.18", 28)["possibile"] is True
    assert grim("5.19", 280)["applicabile"] is False


def test_bh():
    assert benjamini_hochberg([0.001, 0.02, 0.04, 0.5]) == [True, True, False, False]


def test_benford():
    rng = random.Random(1)
    assert benford([10 ** rng.uniform(0, 5) for _ in range(5000)])["mad"] < 0.006
