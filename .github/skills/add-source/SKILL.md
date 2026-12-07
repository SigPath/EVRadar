---
name: add-source
description: Dodaj nowe źródło ofert EV Radar (adapter + fixture + test) na podstawie URL serwisu.
argument-hint: URL serwisu, np. https://example.pl
disable-model-invocation: true
---
Dodaj nowe źródło dla URL podanego jako argument wywołania. Jeśli URL nie został podany, zapytaj o adres serwisu.

Pracę adaptera deleguj do agenta `scraper-builder` (specjalista od adapterów źródeł EV Radar), jeśli jest dostępny.

Wykonaj wg wzorca referencyjnego `src/evradar/scrapers/vwfs.py` i `tests/test_vwfs.py`:

1. Sprawdź `robots.txt` serwisu. Jeśli ścieżka listingu jest zabroniona — ustaw `enabled: false` z komentarzem i zakończ.
2. Zbadaj stronę: szukaj publicznego API JSON / `__NEXT_DATA__` / JSON-LD; HTML dopiero na końcu. Znajdź parametry URL filtrujące auta elektryczne i markę.
3. Zapisz realną odpowiedź do `tests/fixtures/<source_id>/listing_page.(html|json)`.
4. Utwórz `src/evradar/scrapers/<source_id>.py` (`BaseScraper`, `parse()` jako czysta funkcja bez sieci; docstring: źródło danych + użyte filtry).
5. Adapter jest wykrywany automatycznie po nazwie modułu (`get_scraper_class`); dodaj tylko wpis w `config/sources.yaml` (klucz = `source_id`).
6. Napisz `tests/test_<source_id>.py` (offline, ≥3 oferty: cena, rok, przebieg, URL, tytuł; ceny z flagą netto/brutto).
7. Uruchom scraper na żywo (`uv run evradar run --source <source_id> --dry-run --no-open`) i zweryfikuj, że zwraca oferty.
8. Uruchom `uv run pytest`, `uv run ruff check .`, `uv run mypy` i napraw błędy.
