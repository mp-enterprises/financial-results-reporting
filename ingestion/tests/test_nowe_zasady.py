"""
Testy zasad rozliczeń wprowadzonych w 2026 M09/M10:
  - prowizja progowa w kanale MAIN (20% do 50 000 zł, 30% od nadwyżki),
  - rzeczywiste koszty Amazona i nowa etykieta opłaty w kanale MJ.

Wiersze kart są syntetyczne (układ jak w pliku 2026-M10), żeby nie trzymać
w repozytorium prawdziwych danych finansowych partnera.
"""
from __future__ import annotations

from decimal import Decimal

import pytest

from app.loader import oczekiwana_prowizja
from app.parser import parse_karta, parse_karta_mj, parse_prog_prowizji

D = Decimal


def _karta_main(stawka_opis: str | None) -> list[list]:
    stawka = ["Stawka prowizji NIKCORP (do progu)", 0.2]
    if stawka_opis:
        stawka.append(stawka_opis)
    return [
        ["KARTA ROZLICZENIA PARTNERA"],
        ["Partner:", "TEST1"],
        ["Okres:", "2026  M10"],
        ["Koszty ogólne", 10000],
        ["Koszty indywidualne (przypisane)", 40000],
        ["   w tym: platformy", 25000],
        ["   w tym: transport", 10000],
        ["Zysk partnera ze sprzedaży (po zwrotach)", 110000],
        ["Zysk partnera (po kosztach)", 60000],
        stawka,
        ["FV NI0 (prowizja = stawka × zysk do progu + stawka ponad progiem × nadwyżka; min 0)", 13000],
        ["FV z BX", 0],
        ["Usługa (koszty ogólne + indyw. + FV NI0)", 63000],
        ["Zwroty wartościowe", 0],
        ["FV usługowa NIKCORP (Usługa + Zwroty wart. + FV z BX)", 63000],
        ["FV partnera (wartość netto na FV)", 200000, 1500],
        ["KFV partnera (zwroty / korekty)", 10000, 100],
        ["Saldo FV i KFV (FV − KFV)", 190000],
        ["DO ZAPŁATY (Saldo − FV usługowa NIKCORP)", 127000],
    ]


def test_prog_z_opisu_przy_stawce():
    rows = _karta_main("ponad 50000 zł zysku po kosztach w miesiącu: 30% od nadwyżki (od 2026  M09)")
    assert parse_prog_prowizji(rows) == (D("50000"), D("0.30"))
    f = parse_karta(rows)
    assert f.stawka_prowizji == D("0.2")
    assert f.prog_prowizji == D("50000")
    assert f.stawka_ponad_progiem == D("0.30")
    assert f.prowizja_operatora == D("13000")


def test_prog_z_separatorem_tysiecy():
    rows = _karta_main("ponad 50 000 zł zysku: 30% od nadwyżki")
    assert parse_prog_prowizji(rows) == (D("50000"), D("0.30"))


def test_karta_bez_progu():
    f = parse_karta(_karta_main(None))
    assert f.prog_prowizji is None and f.stawka_ponad_progiem is None


@pytest.mark.parametrize("zysk,prog,ponad,oczekiwana", [
    (D("60000"), D("50000"), D("0.3"), D("13000")),     # 10 000 + 3 000
    (D("40000"), D("50000"), D("0.3"), D("8000")),      # poniżej progu
    (D("-5000"), D("50000"), D("0.3"), D("0")),         # strata -> 0
    (D("60000"), None, None, D("12000")),               # stara reguła
    (D("-5000"), None, None, D("0")),
])
def test_oczekiwana_prowizja(zysk, prog, ponad, oczekiwana):
    assert oczekiwana_prowizja(zysk, D("0.2"), prog, ponad) == oczekiwana


def test_karta_mj_m10_koszty_amazona_i_oplata():
    rows = [
        ["KARTA ROZLICZENIA — MJ / AMAZON"],
        ["Koszty ogólne", 0],
        ["Koszty przydzielone (transport)", 3000],
        ["Razem koszty", 9000],
        ["Zysk partnera ze sprzedaży", 8000],
        ["Zysk po kosztach", -1000],
        ["Stawka prowizji (zysk)", 0.2],
        ["Opłata od zysku: Maks 8% + NIKCORP 12% (poza NI0/NI1/MJ1/MJ2)", 0],
        ["Usługa MJ (koszty + prowizja)", 9000],
        ["FV partnera (wartość netto)", 12000, 60],
        ["KFV partnera (korekty)", 1000, 2],
        ["Saldo (FV − KFV)", 11000],
        ["DO ZAPŁATY (Saldo − Usługa)", 2000],
        ["Prowizja MP (Amazon przez MJ) %", 0],
        ["Koszty Amazona rzeczywiste (razem)", 6000],
    ]
    f = parse_karta_mj(rows)
    assert f.koszty_transport == D("3000")
    assert f.koszty_indywidualne == D("9000")       # transport + Amazon
    assert f.koszty_amazon == D("6000")
    assert f.prowizja_operatora == D("0")           # nie „Usługa MJ (… prowizja)”
    assert f.usluga_razem == D("9000")


def test_karta_mj_stary_uklad_bez_zmian():
    rows = [
        ["Koszty ogólne", 0],
        ["Koszty przydzielone (transport)", 441.07],
        ["Razem koszty", 441.07],
        ["Zysk partnera ze sprzedaży", 1322.3779],
        ["Zysk po kosztach", 881.3079],
        ["Stawka prowizji (zysk)", 0.2],
        ["Prowizja 20% (poza NI0/NI1)", 176.26158],
        ["Usługa MJ (koszty + prowizja)", 617.33158],
        ["FV partnera (wartość netto)", 2102.9379, 8],
        ["Saldo (FV − KFV)", 2102.9379],
        ["DO ZAPŁATY (Saldo − Usługa)", 1485.6063199999999],
    ]
    f = parse_karta_mj(rows)
    assert f.koszty_indywidualne == D("441.07")
    assert f.prowizja_operatora == D("176.26158")
    assert f.koszty_amazon is None
