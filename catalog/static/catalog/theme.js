    // [POZA MATERIAŁAMI] Przełącznik motywu: mały JS spoza lekcji 13-15 i 19-33, dodany świadomie.
    (function () {
      var toggle = document.getElementById("theme-toggle");
      var root = document.documentElement;

      function themeName() {
        return root.getAttribute("data-bs-theme") === "dark" ? "dark" : "light";
      }

      function refreshLabel() {
        toggle.setAttribute("aria-label", themeName() === "dark" ? "Włącz jasny motyw" : "Włącz ciemny motyw");
      }

      refreshLabel();

      toggle.addEventListener("click", function () {
        var next = themeName() === "dark" ? "light" : "dark";
        root.setAttribute("data-bs-theme", next);
        try {
          localStorage.setItem("kinomania-theme", next);
        } catch (error) {
          // localStorage może rzucać wyjątek.
        }
        refreshLabel();
      });
    })();
