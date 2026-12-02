    // Pasek filmów: snap, zapętlenie trzech zestawów, autoplay krokowy i panel na dotyku.
    (function () {
      var strip = document.querySelector(".film-strip");
      var scroller = document.querySelector(".film-scroller");
      var originalRow = scroller.querySelector(".film-row");
      // Drugi zestaw powstaje z oryginału i stoi przed nim, żeby pierwsza karta dała się wyśrodkować.
      var cloneRow = originalRow.cloneNode(true);
      cloneRow.classList.add("film-row-clone");
      cloneRow.setAttribute("aria-hidden", "true");
      var focusables = cloneRow.querySelectorAll("a, button");
      var focusIndex = 0;
      for (focusIndex = 0; focusIndex < focusables.length; focusIndex += 1) {
        focusables[focusIndex].setAttribute("tabindex", "-1");
      }
      originalRow.parentNode.insertBefore(cloneRow, originalRow);
      var reducedQuery = window.matchMedia("(prefers-reduced-motion: reduce)");
      var touchQuery = window.matchMedia("(hover: none), (pointer: coarse)");
      var quietUntil = 0;
      var flowFrame = 0;
      var flowing = false;
      var flowStamp = 0;
      var flowCarry = 0;
      var flowSpeed = 40;
      var stepTimer = null;
      var scrollEndTimer = null;
      var settling = false;

      // Autoplay jest wyłączony tylko przy ograniczeniu ruchu.
      // Czy system prosi o ograniczenie animacji.
      function reducedMotion() {
        return reducedQuery.matches;
      }

      // Czy pasek jest w trybie dotykowym.
      function touchMode() {
        return touchQuery.matches;
      }

      // Odstęp między krokami: 4 s na desktopie, 5 s na dotyku.
      function stepDelay() {
        return touchMode() ? 5000 : 4000;
      }

      // Cisza po geście: 8 s na dotyku, 6 s na desktopie.
      function gestureQuiet() {
        return touchMode() ? 8000 : 6000;
      }

      // Szerokość jednego zestawu: pierwsza karta zestawu po minus pierwsza karta oryginału.
      function setWidth() {
        var originalFirst = originalRow.querySelector(".film-card");
        var afterFirst = cloneRow.querySelector(".film-card");
        return originalFirst.offsetLeft - afterFirst.offsetLeft;
      }

      // Krok o jedną kartę: szerokość karty plus odstęp rzędu.
      function cardStep() {
        var card = originalRow.querySelector(".film-card");
        var gap = parseFloat(window.getComputedStyle(originalRow).columnGap);
        if (!gap) {
          gap = 0;
        }
        return card.offsetWidth + gap;
      }

      // Karta, której środek jest najbliżej środka paska.
      function centeredCard() {
        var cards = scroller.querySelectorAll(".film-card");
        var box = scroller.getBoundingClientRect();
        var mid = box.left + box.width / 2;
        var best = null;
        var bestDist = Infinity;
        var index = 0;
        for (index = 0; index < cards.length; index += 1) {
          var rect = cards[index].getBoundingClientRect();
          var dist = Math.abs(rect.left + rect.width / 2 - mid);
          if (dist < bestDist) {
            bestDist = dist;
            best = cards[index];
          }
        }
        return best;
      }

      // Pozycja scrollLeft, przy której karta jest na środku.
      function centerOf(card) {
        return card.offsetLeft - (scroller.clientWidth - card.offsetWidth) / 2;
      }

      // Przeskok o jeden zestaw, gdy wyśrodkowana karta jest w klonie.
      function jumpToOriginalIfNeeded() {
        if (settling) {
          return;
        }
        var width = setWidth();
        var view = scroller.clientWidth;
        if (!width || !view) {
          return;
        }
        var left = scroller.scrollLeft;
        var delta = 0;
        if (left < view) {
          delta = width;
        } else if (left >= width + view) {
          delta = -width;
        }
        if (!delta) {
          return;
        }
        settling = true;
        scroller.classList.add("is-jumping");
        scroller.scrollLeft += delta;
        window.requestAnimationFrame(function () {
          scroller.classList.remove("is-jumping");
          settling = false;
        });
      }

      // Po zakończeniu przewijania sprawdź, czy trzeba zapętlić.
      function onScrollEnd() {
        if (settling) {
          return;
        }
        jumpToOriginalIfNeeded();
        if (!touchMode()) {
          return;
        }
        // Panel zostaje tylko na karcie, która jest teraz na środku.
        var center = centeredCard();
        var openCards = scroller.querySelectorAll(".film-card.is-open");
        var index = 0;
        for (index = 0; index < openCards.length; index += 1) {
          if (openCards[index] !== center) {
            closePanel(openCards[index], false);
          }
        }
      }

      // Zatrzymaj zaplanowany krok autoplay.
      function stopTicks() {
        if (stepTimer !== null) {
          window.clearTimeout(stepTimer);
          stepTimer = null;
        }
      }

      // Twarda pauza: przycisk, ukryta karta, ograniczenie ruchu albo fokus z klawiatury.
      function hardPaused() {
        return reducedMotion() || document.hidden || strip.matches(":has(:focus-visible)");
      }

      // Zatrzymaj pętlę ruchu. Klasa is-flowing zostaje, żeby snap nie szarpnął pozycji.
      function haltFlow() {
        if (flowFrame) {
          window.cancelAnimationFrame(flowFrame);
          flowFrame = 0;
        }
        flowing = false;
        flowStamp = 0;
      }

      // Zatrzymaj ciągły ruch i oddaj przyciąganie na czas ręcznego gestu.
      function stopFlow() {
        haltFlow();
        scroller.classList.remove("is-flowing");
      }

      // Ciągły ruch około 40 px/s. Ułamek piksela zostaje w flowCarry, bo scrollLeft zaokrągla.
      function flowTick() {
        if (!flowing) {
          return;
        }
        var now = window.performance.now();
        if (hardPaused() || touchMode() || strip.matches(":hover") || Date.now() < quietUntil) {
          haltFlow();
          return;
        }
        if (!flowStamp) {
          flowStamp = now;
        } else {
          var elapsed = now - flowStamp;
          flowStamp = now;
          if (elapsed < 0) {
            elapsed = 0;
          }
          flowCarry += flowSpeed * elapsed / 1000;
          var whole = Math.floor(flowCarry);
          flowCarry -= whole;
          if (whole > 0) {
            scroller.scrollLeft += whole;
          }
        }
        jumpToOriginalIfNeeded();
        flowFrame = window.requestAnimationFrame(flowTick);
      }

      // Włącz ciągły ruch na desktopie, gdy nic go nie trzyma.
      function startFlow() {
        if (flowing || touchMode() || hardPaused()) {
          return;
        }
        if (strip.matches(":hover") || Date.now() < quietUntil) {
          return;
        }
        flowing = true;
        flowStamp = 0;
        scroller.classList.add("is-flowing");
        flowFrame = window.requestAnimationFrame(flowTick);
      }

      // Wznów autoplay. Kursor sprawdza się na żywo; przy następnym ticku stan jest liczony od nowa.
      function tryStart() {
        stopTicks();
        if (hardPaused()) {
          haltFlow();
          return;
        }
        var wait = quietUntil - Date.now();
        if (wait > 0) {
          haltFlow();
          stepTimer = window.setTimeout(tryStart, wait);
          return;
        }
        if (touchMode()) {
          stopFlow();
          if (touchPanelOpen()) {
            return;
          }
          stepTimer = window.setTimeout(runStep, stepDelay());
          return;
        }
        if (strip.matches(":hover")) {
          haltFlow();
          return;
        }
        startFlow();
      }

      // Ręczny gest wstrzymuje autoplay na podany czas.
      function noteQuiet(ms) {
        if (reducedMotion()) {
          return;
        }
        quietUntil = Date.now() + ms;
        stopFlow();
        tryStart();
      }

      // Krok o jedną kartę natywnym przewijaniem, ze snapem.
      function scrollByCard(direction) {
        var behavior = reducedMotion() ? "auto" : "smooth";
        scroller.scrollTo({
          left: scroller.scrollLeft + direction * cardStep(),
          behavior: behavior
        });
      }

      // Jeden krok autoplay do przodu.
      function runStep() {
        stepTimer = null;
        if (hardPaused() || touchPanelOpen()) {
          return;
        }
        if (Date.now() < quietUntil) {
          tryStart();
          return;
        }
        scrollByCard(1);
        tryStart();
      }

      // Przewiń o jedną kartę w podaną stronę.
      function scrollOne(direction) {
        noteQuiet(gestureQuiet());
        scrollByCard(direction);
      }

      // Czy na dotyku któryś panel jest otwarty.
      function touchPanelOpen() {
        return touchMode() && scroller.querySelector(".film-card.is-open");
      }

      // Otwórz panel na dotyku i wstrzymaj krok autoplay.
      function openPanel(card) {
        var toggle = card.querySelector(".film-panel-toggle");
        card.classList.add("is-open");
        if (toggle) {
          toggle.hidden = false;
          toggle.setAttribute("aria-expanded", "true");
        }
        stopTicks();
      }

      // Zamknij panel. Przycisk × dodaje 8 s ciszy przed kolejnym krokiem.
      function closePanel(card, withQuiet) {
        var toggle = card.querySelector(".film-panel-toggle");
        var wasOpen = card.classList.contains("is-open");
        card.classList.remove("is-open");
        if (toggle) {
          toggle.hidden = true;
          toggle.setAttribute("aria-expanded", "false");
        }
        if (!wasOpen) {
          return;
        }
        if (withQuiet) {
          noteQuiet(8000);
        } else {
          tryStart();
        }
      }

      // Reakcja na zmianę wskaźnika albo prefers-reduced-motion.
      function onMediaChange() {
        var cards = scroller.querySelectorAll(".film-card");
        var index = 0;
        if (reducedMotion()) {
          stopTicks();
          stopFlow();
        }
        if (!touchMode()) {
          for (index = 0; index < cards.length; index += 1) {
            closePanel(cards[index], false);
          }
        }
        tryStart();
      }

      // Start: pierwsza karta oryginału na środku, bez animacji.
      function centerOriginal() {
        var card = originalRow.querySelector(".film-card");
        scroller.classList.add("is-jumping");
        scroller.scrollLeft = centerOf(card);
        window.requestAnimationFrame(function () {
          scroller.classList.remove("is-jumping");
        });
      }

      // Klik w klon nie zostawia w nim fokusu.
      function blurCloneFocus(event) {
        var target = event.target;
        if (target && typeof target.blur === "function") {
          target.blur();
        }
      }

      var jumpFrame = 0;
      scroller.addEventListener("scroll", function () {
        window.clearTimeout(scrollEndTimer);
        scrollEndTimer = window.setTimeout(onScrollEnd, 120);
        // Skok pętli w następnej klatce, zanim widać przerwę. Zamknięcie panelu zostaje na debounce.
        if (jumpFrame) {
          return;
        }
        jumpFrame = window.requestAnimationFrame(function () {
          jumpFrame = 0;
          jumpToOriginalIfNeeded();
        });
      });

      strip.querySelector(".strip-arrow-prev").addEventListener("click", function () {
        scrollOne(-1);
      });
      strip.querySelector(".strip-arrow-next").addEventListener("click", function () {
        scrollOne(1);
      });

      strip.addEventListener("pointerleave", function (event) {
        if (event.pointerType && event.pointerType !== "mouse") {
          return;
        }
        tryStart();
      });

      strip.addEventListener("focusout", function () {
        window.setTimeout(tryStart, 0);
      });

      scroller.addEventListener("wheel", function () {
        noteQuiet(gestureQuiet());
      }, { passive: true });

      scroller.addEventListener("touchstart", function () {
        // Przerwanie płynnego kroku, zanim palec przejmie pas.
        scroller.scrollLeft = scroller.scrollLeft;
        noteQuiet(8000);
      }, { passive: true });

      scroller.addEventListener("click", function (event) {
        var toggle = event.target.closest(".film-panel-toggle");
        if (toggle && scroller.contains(toggle)) {
          event.preventDefault();
          event.stopPropagation();
          closePanel(toggle.closest(".film-card"), true);
          return;
        }
        if (!touchMode()) {
          return;
        }
        var card = event.target.closest(".film-card");
        if (!card || !scroller.contains(card)) {
          return;
        }
        var link = event.target.closest("a");
        if (link && link.classList.contains("film-showtimes")) {
          return;
        }
        if (link && link.classList.contains("film-title")) {
          return;
        }
        if (card !== centeredCard()) {
          if (link) {
            event.preventDefault();
          }
          noteQuiet(8000);
          scroller.scrollTo({
            left: centerOf(card),
            behavior: reducedMotion() ? "auto" : "smooth"
          });
          return;
        }
        if (link) {
          event.preventDefault();
        }
        if (!card.classList.contains("is-open")) {
          openPanel(card);
        }
      });

      strip.addEventListener("keydown", function (event) {
        if (event.key === "ArrowLeft" || event.key === "ArrowRight" || event.key === "PageUp" || event.key === "PageDown" || event.key === "Home" || event.key === "End") {
          noteQuiet(gestureQuiet());
        }
      });

      document.addEventListener("visibilitychange", function () {
        if (document.hidden) {
          stopTicks();
          stopFlow();
        } else {
          tryStart();
        }
      });

      cloneRow.addEventListener("focusin", blurCloneFocus);

      if (reducedQuery.addEventListener) {
        reducedQuery.addEventListener("change", onMediaChange);
        touchQuery.addEventListener("change", onMediaChange);
      }

      centerOriginal();
      tryStart();
    })();
