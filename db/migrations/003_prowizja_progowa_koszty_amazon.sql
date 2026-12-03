-- =============================================================================
-- 003_prowizja_progowa_koszty_amazon.sql — nowe zasady rozliczeń
--
-- 1. Kanał MAIN, od 2026 M09: prowizja progowa. Do progu (50 000 zł zysku po
--    kosztach w miesiącu) obowiązuje stawka podstawowa, od nadwyżki — wyższa
--    (30%). Plik podaje te parametry w opisie przy wierszu „Stawka prowizji
--    NIKCORP (do progu)”. Kolumny są NULL dla okresów bez progu — wtedy
--    prowizja = MAX(0; zysk × stawka), jak dotychczas.
--
-- 2. Kanał MJ (Amazon), od 2026 M10: koszty Amazona rozliczane rzeczywiście
--    (prowizje + Ads + etykiety), a nie ryczałtem. Wchodzą w „Razem koszty”,
--    więc są częścią koszty_indywidualne; tu zapisujemy je osobno do analiz.
-- =============================================================================

ALTER TABLE core.settlement
    ADD COLUMN IF NOT EXISTS prog_prowizji         NUMERIC(16,4),
    ADD COLUMN IF NOT EXISTS stawka_ponad_progiem  NUMERIC(6,4),
    ADD COLUMN IF NOT EXISTS koszty_amazon         NUMERIC(16,4);

COMMENT ON COLUMN core.settlement.prog_prowizji IS
    'Próg zysku po kosztach (PLN/mies.), ponad którym obowiązuje stawka_ponad_progiem. NULL = brak progu.';
COMMENT ON COLUMN core.settlement.stawka_ponad_progiem IS
    'Stawka prowizji od nadwyżki zysku ponad prog_prowizji (np. 0.30).';
COMMENT ON COLUMN core.settlement.koszty_amazon IS
    'Kanał MJ: rzeczywiste koszty Amazona (prowizje + Ads + etykiety), zawarte w koszty_indywidualne.';
