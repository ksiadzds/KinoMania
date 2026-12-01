"""Kody błędów rezerwacji (po angielsku) i ich teksty widoczne dla użytkownika."""

# Seans już się rozpoczął (albo skończył), więc nie można na niego rezerwować.
ERROR_SCREENING_STARTED = "screening_started"
# Użytkownik chce więcej miejsc, niż zostało wolnych w sali.
ERROR_NOT_ENOUGH_SEATS = "not_enough_seats"

ERROR_MESSAGES = {
    ERROR_SCREENING_STARTED: "Ten seans już się rozpoczął, nie można na niego zarezerwować miejsc.",
    ERROR_NOT_ENOUGH_SEATS: "Brak wystarczającej liczby wolnych miejsc na ten seans.",
}
