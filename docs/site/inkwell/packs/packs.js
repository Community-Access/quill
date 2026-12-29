/* The community libraries page's two small forms: Find a library, and Try it.
   Progressive enhancement only. Without this script the page is complete:
   every library, every sample and every link is in the markup, and both forms
   stay hidden so there is no control that does nothing.

   Rules this keeps, for the accessibility review:
   - Nothing moves focus. Results are said through a polite status region,
     after a pause in typing, never on every key.
   - Nothing is fetched. The Try it data is the JSON block at the end of the
     page, which scripts/build_inkwell_packs_page.py writes from the same pack
     data as the tables.
   - Nothing appears only on hover, and nothing animates. */
(function () {
  "use strict";

  function debounce(fn, ms) {
    var timer;
    return function () {
      clearTimeout(timer);
      timer = setTimeout(fn, ms);
    };
  }

  // -- Find a library ---------------------------------------------------------
  var findBox = document.getElementById("find-box");
  var findInput = document.getElementById("find-input");
  var findStatus = document.getElementById("find-status");
  var packs = Array.prototype.slice.call(document.querySelectorAll("article.pack"));
  var groups = Array.prototype.slice.call(document.querySelectorAll("section.pack-group"));
  var contentsLinks = Array.prototype.slice.call(document.querySelectorAll(".pack-contents a"));

  function libraries(n) {
    return n === 1 ? "1 library matches" : n + " libraries match";
  }

  function filter() {
    var words = findInput.value.toLowerCase().trim().split(/\s+/).filter(Boolean);
    var shown = 0;
    var visible = {};
    packs.forEach(function (pack) {
      var text = pack.getAttribute("data-search") || "";
      var match = words.every(function (w) { return text.indexOf(w) !== -1; });
      pack.hidden = !match;
      if (match) { shown++; visible[pack.id] = true; }
    });
    groups.forEach(function (group) {
      group.hidden = !group.querySelector("article.pack:not([hidden])");
      if (!group.hidden) { visible[group.id] = true; }
    });
    // The contents list follows the filter, so it never links to a hidden card.
    contentsLinks.forEach(function (link) {
      var id = link.getAttribute("href").slice(1);
      link.parentNode.hidden = !visible[id];
    });
    var message;
    if (!words.length) {
      message = "All " + packs.length + " libraries are shown.";
    } else if (shown === 0) {
      message = "No library matches “" + findInput.value.trim() + "”. Try a shorter word.";
    } else {
      message = libraries(shown) + ".";
    }
    if (findStatus.textContent !== message) { findStatus.textContent = message; }
  }

  if (findBox && findInput && findStatus && packs.length) {
    findBox.hidden = false;
    findBox.addEventListener("submit", function (e) { e.preventDefault(); filter(); });
    findInput.addEventListener("input", debounce(filter, 450));
  }

  // -- Try it -----------------------------------------------------------------
  var tryBox = document.getElementById("try-box");
  var tryInput = document.getElementById("try-input");
  var tryResult = document.getElementById("try-result");
  var dataNode = document.getElementById("try-data");
  var entries = [];
  try { entries = dataNode ? JSON.parse(dataNode.textContent) : []; } catch (err) { entries = []; }

  // Capitals follow your typing, as in Inkwell: ;Eacute gives a capital
  // letter; a capital first letter capitalizes each word; all capitals give
  // all capitals.
  function applyCase(typedTrigger, entry) {
    var word = typedTrigger.slice(1);
    var text = entry.x;
    if (word === word.toLowerCase()) { return text; }
    if (word.length > 1 && word === word.toUpperCase()) { return text.toUpperCase(); }
    if (entry.c) { return text.toUpperCase(); }
    return text.replace(/(^|\s)(\S)/g, function (m, space, ch) { return space + ch.toUpperCase(); });
  }

  function lookUp(value) {
    var typed = value.replace(/\s+$/, "");
    var lower = typed.toLowerCase();
    var best = null;
    entries.forEach(function (entry) {
      var t = entry.t.toLowerCase();
      var whole = lower === t;
      var inside = entry.w && lower.length > t.length && lower.slice(-t.length) === t;
      if ((whole || inside) && (!best || t.length > best.entry.t.length)) {
        best = { entry: entry, prefix: typed.slice(0, typed.length - t.length), trigger: typed.slice(typed.length - t.length) };
      }
    });
    return best;
  }

  function show(value) {
    tryResult.textContent = "";
    var text = value.trim();
    if (!text) { return; }
    var hit = lookUp(value);
    if (!hit) {
      tryResult.textContent = text.charAt(0) === ";" || text.indexOf(";") !== -1
        ? "That is not one of the abbreviations on this page. The community libraries reference lists every one."
        : "Community abbreviations start with a semicolon. Try ;eur.";
      return;
    }
    var typed = document.createElement("span");
    typed.className = "typed";
    if (hit.entry.l) { typed.lang = hit.entry.l; }
    typed.textContent = hit.prefix + applyCase(hit.trigger, hit.entry);
    var from = document.createElement("span");
    from.className = "from";
    from.textContent = hit.entry.n + " From " + hit.entry.p + ".";
    var lead = document.createTextNode("Inkwell types: ");
    tryResult.appendChild(lead);
    tryResult.appendChild(typed);
    tryResult.appendChild(from);
  }

  if (tryBox && tryInput && tryResult && entries.length) {
    tryBox.hidden = false;
    tryBox.addEventListener("submit", function (e) { e.preventDefault(); show(tryInput.value); });
    tryInput.addEventListener("input", debounce(function () { show(tryInput.value); }, 500));
  }
})();
