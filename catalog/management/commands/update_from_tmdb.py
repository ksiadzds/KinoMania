import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from catalog.models import Actor, Director, Film, Genre

API_URL = "https://api.themoviedb.org/3"
IMAGE_URL = "https://image.tmdb.org/t/p"

# Ile filmów nadpisujemy (tyle, ile tworzy seed_db) i ilu aktorów/reżyserów bierzemy na film.
FILMS_COUNT = 10
ACTORS_PER_FILM = 5
DIRECTORS_PER_FILM = 2

# Rozmiary obrazów TMDB: plakat i zdjęcie osoby.
POSTER_SIZE = "w500"
PERSON_SIZE = "w185"

TIMEOUT_SECONDS = 15


class Command(BaseCommand):
    help = "Nadpisuje filmy, aktorów i reżyserów z Fakera danymi z TMDB (repertuar zostaje)"

    def handle(self, *args, **kwargs):
        self.token = os.environ.get("TMDB_ACCESS_TOKEN", "").strip()
        self.api_key = os.environ.get("TMDB_API_KEY", "").strip()
        if not self.token and not self.api_key:
            raise CommandError("Brak TMDB_ACCESS_TOKEN i TMDB_API_KEY w .env.")

        films = list(Film.objects.order_by("id")[:FILMS_COUNT])
        if not films:
            raise CommandError("Brak filmów w bazie. Najpierw uruchom seed_db.")

        self.stdout.write("Pobieram popularne filmy z TMDB...")
        popular = self.get_json("/movie/popular", {"language": "pl-PL", "page": 1})
        results = popular.get("results", [])[: len(films)]
        if len(results) < len(films):
            self.stdout.write(
                self.style.WARNING(
                    f"TMDB zwróciło {len(results)} filmów, aktualizuję tyle samo."
                )
            )

        # Nasze gatunki po nazwie (małe litery), żeby dopasować „Science Fiction” do „Science fiction”.
        genres_by_name = {genre.name.lower(): genre for genre in Genre.objects.all()}

        summary = {"filmy": 0, "plakaty": 0, "aktorzy": 0, "reżyserzy": 0, "zdjęcia osób": 0}

        for film, item in zip(films, results):
            self.update_film(film, item["id"], genres_by_name, summary)

        # Aktorzy i reżyserzy z Fakera, którzy nie grają już w żadnym filmie, są zbędni.
        removed_actors = Actor.objects.filter(films__isnull=True).delete()[0]
        removed_directors = Director.objects.filter(films__isnull=True).delete()[0]

        self.stdout.write(self.style.SUCCESS("Gotowe."))
        for name, count in summary.items():
            self.stdout.write(f"  {name}: {count}")
        self.stdout.write(f"  usunięci aktorzy z Fakera: {removed_actors}")
        self.stdout.write(f"  usunięci reżyserzy z Fakera: {removed_directors}")

    def update_film(self, film, tmdb_id, genres_by_name, summary):
        """Nadpisuje jeden film danymi z TMDB (szczegóły, obsada i zwiastuny jednym zapytaniem)."""
        data = self.get_json(
            f"/movie/{tmdb_id}",
            {
                "language": "pl-PL",
                "append_to_response": "credits,videos",
                "include_video_language": "pl,en,null",
            },
        )

        overview = (data.get("overview") or "").strip()
        title = (data.get("title") or "").strip()

        # Gdy brakuje polskiego opisu albo tytuł nie ma liter łacińskich (np. telugu),
        # bierzemy wersję angielską.
        if not overview or not self.has_latin_letters(title):
            english = self.get_json(f"/movie/{tmdb_id}", {"language": "en-US"})
            if not overview:
                overview = (english.get("overview") or "").strip()
            if not self.has_latin_letters(title):
                title = (english.get("title") or "").strip()

        poster_bytes = self.download_image(POSTER_SIZE, data.get("poster_path"))

        genres = []
        for item in data.get("genres", []):
            genre = genres_by_name.get((item.get("name") or "").lower())
            if genre is not None:
                genres.append(genre)

        cast = sorted(data.get("credits", {}).get("cast", []), key=lambda p: p.get("order", 999))
        actors_data = cast[:ACTORS_PER_FILM]
        crew = data.get("credits", {}).get("crew", [])
        directors_data = [p for p in crew if p.get("job") == "Director"][:DIRECTORS_PER_FILM]

        # Zdjęcia osób pobieramy przed transakcją, żeby nie trzymać jej otwartej na czas sieci.
        actors_photos = {
            person["name"]: self.download_image(PERSON_SIZE, person.get("profile_path"))
            for person in actors_data
        }
        directors_photos = {
            person["name"]: self.download_image(PERSON_SIZE, person.get("profile_path"))
            for person in directors_data
        }

        with transaction.atomic():
            if title:
                film.title = title[:200]
            if overview:
                film.description = overview
            if data.get("release_date"):
                film.release_date = date.fromisoformat(data["release_date"])
            if (data.get("runtime") or 0) >= 1:
                film.duration_minutes = data["runtime"]
            film.trailer_url = self.trailer_url(data.get("videos", {}).get("results", []))

            if poster_bytes:
                if film.poster:
                    film.poster.delete(save=False)
                film.poster.save(f"tmdb_{tmdb_id}.jpg", ContentFile(poster_bytes), save=False)
                summary["plakaty"] += 1
            film.save()

            if genres:
                film.genres.set(genres)
            else:
                self.stdout.write(
                    self.style.WARNING(f"{film.title}: brak pasujących gatunków, zostają dotychczasowe.")
                )

            film.actors.set(
                [self.get_person(Actor, person, actors_photos, summary, "aktorzy") for person in actors_data]
            )
            film.directors.set(
                [
                    self.get_person(Director, person, directors_photos, summary, "reżyserzy")
                    for person in directors_data
                ]
            )

        summary["filmy"] += 1
        self.stdout.write(f"  {film.title}")

    def get_person(self, model, person, photos, summary, summary_key):
        """Zwraca aktora lub reżysera o tym imieniu i nazwisku; dodaje zdjęcie, gdy go brakuje."""
        name = person["name"][:200]
        obj, created = model.objects.get_or_create(full_name=name)
        if created:
            summary[summary_key] += 1
        photo_bytes = photos.get(person["name"])
        if photo_bytes and not obj.photo:
            obj.photo.save(f"tmdb_{person['id']}.jpg", ContentFile(photo_bytes), save=True)
            summary["zdjęcia osób"] += 1
        return obj

    def has_latin_letters(self, text):
        """Czy tytuł zawiera choć jedną literę alfabetu łacińskiego (także z polskimi znakami)."""
        return any(char.isalpha() and ord(char) < 0x250 for char in text)

    def trailer_url(self, videos):
        """Adres zwiastuna z YouTube (oficjalne i polskie najpierw) albo pusty tekst."""
        trailers = [v for v in videos if v.get("site") == "YouTube" and v.get("type") == "Trailer"]
        trailers.sort(key=lambda v: (not v.get("official", False), v.get("iso_639_1") != "pl"))
        if not trailers:
            return ""
        return f"https://www.youtube.com/watch?v={trailers[0]['key']}"

    def get_json(self, path, params):
        """GET do API TMDB z tokenem w nagłówku (albo kluczem w adresie). Jedna ponowna próba po 429."""
        query = dict(params)
        headers = {"Accept": "application/json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        else:
            query["api_key"] = self.api_key
        url = f"{API_URL}{path}?{urllib.parse.urlencode(query)}"
        request = urllib.request.Request(url, headers=headers)

        for attempt in range(2):
            try:
                with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
                    return json.loads(response.read().decode("utf-8"))
            except urllib.error.HTTPError as error:
                if error.code == 429 and attempt == 0:
                    time.sleep(int(error.headers.get("Retry-After", "2")))
                    continue
                raise CommandError(f"TMDB zwróciło błąd {error.code} dla {path}.") from error
            except urllib.error.URLError as error:
                raise CommandError(f"Brak połączenia z TMDB: {error.reason}") from error

    def download_image(self, size, image_path):
        """Pobiera obraz z serwera obrazów TMDB (do 3 prób). Zwraca bajty albo None."""
        if not image_path:
            return None
        request = urllib.request.Request(
            f"{IMAGE_URL}/{size}{image_path}", headers={"User-Agent": "KinoMania/1.0"}
        )
        reason = ""
        for attempt in range(3):
            try:
                with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
                    return response.read()
            except urllib.error.HTTPError as error:
                reason = f"błąd {error.code}"
            except (urllib.error.URLError, TimeoutError) as error:
                reason = str(getattr(error, "reason", error))
            time.sleep(1)
        self.stdout.write(self.style.WARNING(f"Nie pobrano obrazu {image_path} ({reason})."))
        return None
