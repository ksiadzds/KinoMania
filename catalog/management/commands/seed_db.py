from django.core.management.base import BaseCommand, CommandError
from django.db import connection

from catalog import seed

KOMUNIKAT_BEZ_YES = (
    "Reset usunąłby dane domenowe KinoManii: rezerwacje, seanse, filmy, "
    "aktorów i reżyserów, także rekordy dodane ręcznie. "
    "Konta użytkowników i słownik gatunków zostałyby zachowane. "
    "Nic nie zostało usunięte. Aby wykonać reset, dodaj flagę --yes. "
    "Ten tryb jest przeznaczony wyłącznie do lokalnego środowiska developerskiego."
)
KOMUNIKAT_YES_BEZ_RESET = (
    "Flaga --yes działa tylko razem z --reset i bez niego nic nie zmienia."
)


class Command(BaseCommand):
    help = (
        "Tworzy albo aktualizuje stały zestaw danych testowych KinoManii (Faker). "
        "Ponowne uruchomienie nie tworzy duplikatów i nie zmienia rekordów spoza zestawu."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--reset",
            action="store_true",
            help=(
                "Usuwa dane domenowe KinoManii (rezerwacje, seanse, filmy, aktorów "
                "i reżyserów), także dodane ręcznie, i odtwarza stały zestaw. "
                "Kasuje dane. Tylko lokalne środowisko developerskie. Wymaga --yes."
            ),
        )
        parser.add_argument(
            "--yes",
            action="store_true",
            help=(
                "Potwierdza --reset. Bez --reset kończy się błędem i nic nie zmienia. "
                "Reset kasuje dane domenowe i jest tylko dla lokalnego środowiska "
                "developerskiego."
            ),
        )

    def handle(self, *args, **options):
        reset = options["reset"]
        potwierdzenie = options["yes"]
        if reset and not potwierdzenie:
            raise CommandError(KOMUNIKAT_BEZ_YES)
        if potwierdzenie and not reset:
            raise CommandError(KOMUNIKAT_YES_BEZ_RESET)
        try:
            if reset:
                statystyki = seed.zresetuj_baze()
            else:
                statystyki = seed.wypelnij_baze()
        except seed.BladSeedera as blad:
            raise CommandError(str(blad)) from blad
        self.stdout.write(statystyki.podsumowanie())
        if reset:
            # Nazwa bazy w wyniku, żeby pomyłka była widoczna. Bez straży DEBUG.
            nazwa = connection.settings_dict["NAME"]
            self.stdout.write(f"Reset wykonano na bazie: {nazwa}.")
        self.stdout.write(self.style.SUCCESS("Zestaw danych testowych jest gotowy."))
