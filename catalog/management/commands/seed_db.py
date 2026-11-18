from django.core.management.base import BaseCommand, CommandError

from catalog.seed import BladSeedera, wypelnij_baze


class Command(BaseCommand):
    help = (
        "Tworzy albo aktualizuje stały zestaw danych testowych KinoManii (Faker). "
        "Ponowne uruchomienie nie tworzy duplikatów i nie zmienia rekordów spoza zestawu."
    )

    def handle(self, *args, **options):
        try:
            statystyki = wypelnij_baze()
        except BladSeedera as blad:
            raise CommandError(str(blad)) from blad
        self.stdout.write(statystyki.podsumowanie())
        self.stdout.write(self.style.SUCCESS("Zestaw danych testowych jest gotowy."))
