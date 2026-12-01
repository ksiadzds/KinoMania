(function () {
  // Filtry repertuaru (dni i film) przeładowują stronę, więc zapamiętujemy
  // pozycję przewinięcia przed kliknięciem i przywracamy ją po załadowaniu.
  var storageKey = "kinomania-scroll-y";
  var links = document.querySelectorAll("#repertuar .day-tabs a, #repertuar .km-film-filter a");
  var index;

  for (index = 0; index < links.length; index += 1) {
    links[index].addEventListener("click", function () {
      try {
        sessionStorage.setItem(storageKey, String(window.scrollY));
      } catch (error) {
        // sessionStorage może rzucać wyjątek.
      }
    });
  }

  try {
    var saved = sessionStorage.getItem(storageKey);
    if (saved !== null) {
      sessionStorage.removeItem(storageKey);
      // Bootstrap włącza płynne przewijanie, a tu ma być natychmiast,
      // żeby strona nie jechała od góry do zapamiętanego miejsca.
      window.scrollTo({ top: Number(saved), left: 0, behavior: "instant" });
    }
  } catch (error) {
    // sessionStorage może rzucać wyjątek.
  }
})();
