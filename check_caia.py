# -*- coding: utf-8 -*-
"""
Jednorazowe sprawdzenie dostępności CAIA ADVENT CALENDAR 2026.
Wersja dla GitHub Actions: GitHub uruchamia ten plik co ~10 minut,
skrypt sprawdza stronę RAZ i kończy działanie (bez pętli, bez dźwięku,
bez otwierania przeglądarki - w chmurze nie ma ekranu ani głośników).

Alert idzie na telefon przez ntfy. Nazwa tematu NIE jest wpisana w kod,
tylko pobierana z sekretu GitHuba o nazwie NTFY_TOPIC (repozytorium jest
publiczne, więc nie chcemy, żeby każdy widział nazwę tematu).
"""

import html
import json
import os
import sys
import urllib.request

URL = "https://caiacosmetics.pl/pl/nowosci/caia-beauty-advent-calendar-2026"

SOLD_OUT_MARKER = "powiadomimy cię, gdy caia advent calendar będzie dostępny"
IN_STOCK_MARKER = "dodaj do koszyka"

# Nazwa tematu ntfy - z sekretu GitHuba (zmienna środowiskowa).
NTFY_TOPIC = os.environ.get("NTFY_TOPIC", "").strip()

# GitHub sam ustawia tę zmienną: "schedule" = uruchomienie z harmonogramu,
# "workflow_dispatch" = uruchomienie ręczne przyciskiem "Run workflow".
MANUAL_RUN = os.environ.get("GITHUB_EVENT_NAME") == "workflow_dispatch"


def fetch_page(url):
    """Pobiera stronę i zwraca jej treść jako tekst (małymi literami)."""
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                          "AppleWebKit/537.36 (KHTML, like Gecko) "
                          "Chrome/131.0 Safari/537.36",
            "Accept-Language": "pl-PL,pl;q=0.9",
        },
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        raw = response.read().decode("utf-8", errors="replace")
    return html.unescape(raw).lower()


def notify(title, message, priority=5):
    """Wysyła powiadomienie na telefon przez ntfy.sh."""
    if not NTFY_TOPIC:
        print("UWAGA: brak sekretu NTFY_TOPIC - nie wysyłam powiadomienia.")
        return
    payload = {
        "topic": NTFY_TOPIC,
        "title": title,
        "message": message,
        "priority": priority,          # 5 = najgłośniej, 3 = normalnie
        "tags": ["gift"],
        "click": URL,                  # kliknięcie otwiera stronę produktu
    }
    request = urllib.request.Request(
        "https://ntfy.sh/",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    urllib.request.urlopen(request, timeout=15)
    print("Wysłano powiadomienie:", title)


def main():
    page = fetch_page(URL)

    if SOLD_OUT_MARKER in page:
        status = "sold_out"
    elif IN_STOCK_MARKER in page:
        status = "available"
    else:
        status = "unknown"

    print("Status:", status)

    if status == "available":
        # Przyjdzie przy każdym sprawdzeniu (co ~10 min), dopóki produkt jest
        # dostępny. Gdy już kupisz - wyłącz workflow w zakładce Actions.
        notify("CAIA kalendarz DOSTĘPNY!",
               "Kalendarz adwentowy CAIA wygląda na dostępny - kupuj!", 5)
    elif status == "unknown":
        notify("CAIA - strona wygląda inaczej",
               "Nie widzę ani 'wyprzedane', ani 'dodaj do koszyka'. Zajrzyj ręcznie.", 3)
    elif MANUAL_RUN:
        # Przy ręcznym uruchomieniu wysyłamy test, żeby było widać, że działa.
        notify("Test monitora CAIA",
               "Działa! Kalendarz nadal wyprzedany - dam znać, gdy wróci.", 3)


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        # Błąd (np. sklep zablokował GitHuba) -> workflow kończy się na
        # czerwono, a GitHub wysyła Ci o tym e-mail.
        print("BŁĄD:", error)
        sys.exit(1)
