#!/usr/bin/env bash
# Jedno polecenie: ustawia ALLOWED_HOSTS w .env pod adres tego komputera,
# buduje i uruchamia Dockera, czeka aż strona odpowie i podaje adresy w sieci domowej.
#
# Użycie:  ./start_docker.sh           (uruchom projekt)
#          ./start_docker.sh --seed    (dodatkowo seed_db + update_from_tmdb dla pustej bazy)
# 
# [TODO]
# Skrypt start_docker.sh jest w katalogu głównym projektu. Składnia się zgadza, ale nie uruchamiałem go, bo nie mam Dockera.

# Użycie

# ./start_docker.sh uruchamia projekt.
# ./start_docker.sh --seed uruchamia też seed_db i update_from_tmdb. Przyda się przy pustej bazie, np. na innym komputerze.

# Co robi

# Sprawdza, czy Docker działa i czy istnieje .env.
# Ustala IP komputera i nazwę *.local. Zapisuje ALLOWED_HOSTS=localhost,127.0.0.1,<IP>,<nazwa>.local w .env, usuwając stare wpisy tego klucza. Reszta pliku zostaje bez zmian, a kopia leży w .env.bak.
# Buduje i startuje kontenery. Jeśli ALLOWED_HOSTS się zmieniło, odtwarza kontener web, bo samo up nie wczytuje nowego .env.
# Czeka, aż strona odpowie (do 60 s), i wypisuje adresy dla komputera i sieci domowej.

# Co sprawdzić

# Uruchom ./start_docker.sh. Przy pierwszym razie może poprosić o prawa wykonywania. Wtedy chmod +x start_docker.sh.
# Otwórz podany adres z telefonu.
# Uruchom skrypt drugi raz. Nic się nie powinno zepsuć, a kontener web nie powinien się odtwarzać, jeśli IP się nie zmieniło.

# Uwagi: nie używaj --seed na bazie, która już ma dane z seed_db, bo mogą się zdublować. Skrypt zakłada macOS (Wi-Fi na en0 lub en1), a na Linuksie użyje hostname -I. Pliki .env i .env.bak są ignorowane przez git.

# Zostaje atrybucja TMDB w stopce (zadanie na Groka). Czy mam napisać prompt?
set -euo pipefail

cd "$(dirname "$0")"

if ! docker info > /dev/null 2>&1; then
    echo "Docker nie działa. Uruchom Docker Desktop i spróbuj ponownie."
    exit 1
fi

if [ ! -f .env ]; then
    echo "Brak pliku .env. Skopiuj .env.example do .env i uzupełnij dane (cp .env.example .env)."
    exit 1
fi

# Adres IP komputera w sieci lokalnej (macOS: Wi-Fi en0 albo en1, Linux: hostname -I).
IP="$(ipconfig getifaddr en0 2> /dev/null || ipconfig getifaddr en1 2> /dev/null || hostname -I 2> /dev/null | awk '{print $1}' || true)"
if [ -z "$IP" ]; then
    echo "Nie udało się ustalić adresu IP w sieci lokalnej. Czy komputer jest w sieci?"
    exit 1
fi

HOSTS="localhost,127.0.0.1,$IP"
LOCAL_NAME="$(scutil --get LocalHostName 2> /dev/null || true)"
if [ -n "$LOCAL_NAME" ]; then
    HOSTS="$HOSTS,$LOCAL_NAME.local"
fi

# Podmiana ALLOWED_HOSTS w .env (kopia zapasowa w .env.bak, reszta pliku bez zmian).
OLD_HOSTS="$(grep -E '^ALLOWED_HOSTS=' .env | tail -n 1 || true)"
cp .env .env.bak
{ grep -v -E '^ALLOWED_HOSTS=' .env.bak || true; echo "ALLOWED_HOSTS=$HOSTS"; } > .env
echo "ALLOWED_HOSTS=$HOSTS"

# Budowanie i start. Zmiana .env wymaga odtworzenia kontenera web.
docker compose up -d --build
if [ "$OLD_HOSTS" != "ALLOWED_HOSTS=$HOSTS" ]; then
    docker compose up -d --force-recreate web
fi

echo "Czekam na start aplikacji..."
for _ in $(seq 1 60); do
    if curl -s -o /dev/null http://localhost:8000/; then
        break
    fi
    sleep 1
done

if [ "${1:-}" = "--seed" ]; then
    docker compose exec web python manage.py seed_db
    docker compose exec web python manage.py update_from_tmdb
fi

echo
echo "Gotowe. Projekt działa pod adresami:"
echo "  na tym komputerze:  http://localhost:8000"
echo "  w sieci domowej:    http://$IP:8000"
if [ -n "$LOCAL_NAME" ]; then
    echo "                      http://$LOCAL_NAME.local:8000"
fi
echo "Zatrzymanie: docker compose down"
