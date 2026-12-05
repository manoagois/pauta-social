import csv
from datetime import date

from pauta.calendario import COLUNAS, dias_de_post, escrever_calendario


def test_dezembro():
    d = dias_de_post(date(2026, 12, 2), date(2026, 12, 31), [date(2026, 12, 15)])
    assert d[:7] == [date(2026, 12, x) for x in (2, 4, 6, 8, 10, 12, 14)]
    assert date(2026, 12, 15) in d and d[d.index(date(2026, 12, 15)) + 1] == date(2026, 12, 17)
    assert d[-1] <= date(2026, 12, 31) and d == sorted(set(d))


def test_especial_em_dia_de_post_nao_duplica():
    d = dias_de_post(date(2026, 12, 2), date(2026, 12, 10), [date(2026, 12, 4)])
    assert d == [date(2026, 12, x) for x in (2, 4, 6, 8, 10)]


def test_especial_fora_do_periodo_ignorada():
    assert date(2027, 1, 1) not in dias_de_post(date(2026, 12, 2), date(2026, 12, 31), [date(2027, 1, 1)])


def test_escrever(tmp_path):
    posts = [{"data": "2026-12-02", "formato": "story", "tema": "Mole"}]
    md, cs = escrever_calendario(posts, tmp_path)
    linhas = list(csv.DictReader(cs.open()))
    assert linhas[0]["tema"] == "Mole" and list(linhas[0]) == COLUNAS and "Mole" in md.read_text()
