/* WordRepo — small progressive enhancements. The site works without JS;
   this adds the theme toggle, recent searches, "/" shortcut, speech and sharing. */
(function () {
  "use strict";

  var THEME_KEY = "wordrepo:theme";
  var RECENT_KEY = "lexis:recent"; // kept from the original app so saved history carries over
  var RECENT_MAX = 8;

  var $ = function (sel, root) { return (root || document).querySelector(sel); };
  var $$ = function (sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); };

  /* ---------- Toast ---------- */
  var toastEl = $("[data-toast]");
  var toastTimer;
  function toast(message) {
    if (!toastEl) return;
    toastEl.textContent = message;
    toastEl.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { toastEl.hidden = true; }, 2500);
  }

  /* ---------- Theme ---------- */
  var themeBtn = $("[data-theme-toggle]");
  if (themeBtn) {
    themeBtn.addEventListener("click", function () {
      var root = document.documentElement;
      var next = root.classList.contains("dark") ? "light" : "dark";
      root.classList.toggle("dark", next === "dark");
      try { localStorage.setItem(THEME_KEY, next); } catch (e) { /* ignore */ }
    });
  }

  /* ---------- Recent searches ---------- */
  function readRecent() {
    try {
      var stored = JSON.parse(localStorage.getItem(RECENT_KEY) || "[]");
      return Array.isArray(stored) ? stored.filter(function (w) { return typeof w === "string"; }) : [];
    } catch (e) { return []; }
  }
  function writeRecent(list) {
    try { localStorage.setItem(RECENT_KEY, JSON.stringify(list)); } catch (e) { /* ignore */ }
  }
  function addRecent(word) {
    var next = [word].concat(readRecent().filter(function (w) { return w.toLowerCase() !== word.toLowerCase(); }));
    writeRecent(next.slice(0, RECENT_MAX));
  }
  function makeChip(word) {
    var a = document.createElement("a");
    a.className = "btn btn-chip";
    a.href = "/?q=" + encodeURIComponent(word);
    a.textContent = word;
    return a;
  }
  function fillChips(container, words) {
    container.textContent = "";
    words.forEach(function (w) { container.appendChild(makeChip(w)); });
  }

  var article = $("[data-entry-word]");
  var currentWord = article ? article.getAttribute("data-entry-word") : null;
  if (currentWord) addRecent(currentWord);

  function renderRecent() {
    var recent = readRecent();

    var home = $("[data-recent-home]");
    if (home) {
      home.hidden = recent.length === 0;
      fillChips($("[data-recent-list]", home), recent);
    }

    var aside = $("[data-recent-aside]");
    if (aside) {
      var others = recent.filter(function (w) { return !currentWord || w.toLowerCase() !== currentWord.toLowerCase(); });
      aside.hidden = others.length === 0;
      fillChips($("[data-recent-list]", aside), others);
    }
  }
  renderRecent();

  var clearBtn = $("[data-recent-clear]");
  if (clearBtn) {
    clearBtn.addEventListener("click", function () {
      try { localStorage.removeItem(RECENT_KEY); } catch (e) { /* ignore */ }
      renderRecent();
    });
  }

  /* ---------- Search form ---------- */
  var skeleton = $("#skeleton-template");
  var results = $("#results");
  function showLoading() {
    if (results && skeleton) {
      results.textContent = "";
      results.appendChild(skeleton.content.cloneNode(true));
    }
  }

  $$("[data-search-form]").forEach(function (form) {
    var input = $("input[name=q]", form);
    var clear = $("[data-clear]", form);
    var suggestions = $("[data-suggestions]", form);
    var suggestionTimer;
    var suggestionRequest;
    var activeSuggestion = -1;
    var suggestionWords = [];

    function hideSuggestions() {
      if (!suggestions) return;
      suggestions.hidden = true;
      suggestions.textContent = "";
      input.setAttribute("aria-expanded", "false");
      input.removeAttribute("aria-activedescendant");
      activeSuggestion = -1;
      suggestionWords = [];
    }

    function showSuggestionMessage(message) {
      suggestions.textContent = "";
      var item = document.createElement("div");
      item.className = "search-suggestion-message";
      item.textContent = message;
      suggestions.appendChild(item);
      suggestions.hidden = false;
      input.setAttribute("aria-expanded", "true");
      input.removeAttribute("aria-activedescendant");
      activeSuggestion = -1;
      suggestionWords = [];
    }

    function updateActiveSuggestion() {
      var options = $$("[role=option]", suggestions);
      options.forEach(function (option, index) {
        var active = index === activeSuggestion;
        option.setAttribute("aria-selected", active ? "true" : "false");
        option.classList.toggle("is-active", active);
      });
      if (activeSuggestion >= 0) {
        input.setAttribute("aria-activedescendant", options[activeSuggestion].id);
      } else {
        input.removeAttribute("aria-activedescendant");
      }
    }

    function selectSuggestion(word) {
      input.value = word;
      syncClear();
      hideSuggestions();
      form.requestSubmit();
    }

    function renderSuggestions(words) {
      suggestions.textContent = "";
      suggestionWords = words;
      activeSuggestion = -1;
      words.forEach(function (word, index) {
        var option = document.createElement("button");
        option.type = "button";
        option.id = "word-suggestion-" + index;
        option.className = "search-suggestion";
        option.setAttribute("role", "option");
        option.setAttribute("aria-selected", "false");
        option.textContent = word;
        option.addEventListener("mousedown", function (event) { event.preventDefault(); });
        option.addEventListener("click", function () { selectSuggestion(word); });
        suggestions.appendChild(option);
      });
      suggestions.hidden = words.length === 0;
      input.setAttribute("aria-expanded", words.length ? "true" : "false");
    }

    function fetchSuggestions() {
      var query = input.value.trim();
      if (suggestionRequest) {
        suggestionRequest.abort();
        suggestionRequest = null;
      }
      if (query.length < 2 || !suggestions) {
        hideSuggestions();
        return;
      }

      suggestionRequest = new AbortController();
      fetch(form.getAttribute("data-suggest-url") + "?q=" + encodeURIComponent(query), {
        signal: suggestionRequest.signal,
        headers: { "Accept": "application/json" }
      }).then(function (response) {
        return response.json().then(function (data) {
          if (!response.ok) throw new Error(data.message || "Suggestions are unavailable.");
          return data;
        });
      }).then(function (data) {
        if (input.value.trim() !== query) return;
        if (!Array.isArray(data.suggestions)) throw new Error("Suggestions are unavailable.");
        renderSuggestions(data.suggestions);
      }).catch(function (error) {
        if (error.name === "AbortError" || input.value.trim() !== query) return;
        showSuggestionMessage("Suggestions are unavailable right now.");
      });
    }

    function syncClear() { if (clear) clear.hidden = !input.value; }
    input.addEventListener("input", function () {
      syncClear();
      if (suggestionRequest) {
        suggestionRequest.abort();
        suggestionRequest = null;
      }
      clearTimeout(suggestionTimer);
      suggestionTimer = setTimeout(fetchSuggestions, 250);
    });
    input.addEventListener("keydown", function (event) {
      if (suggestions.hidden) return;
      if (event.key === "ArrowDown" || event.key === "ArrowUp") {
        if (!suggestionWords.length) return;
        event.preventDefault();
        var direction = event.key === "ArrowDown" ? 1 : -1;
        activeSuggestion = activeSuggestion < 0
          ? (direction === 1 ? 0 : suggestionWords.length - 1)
          : (activeSuggestion + direction + suggestionWords.length) % suggestionWords.length;
        updateActiveSuggestion();
      } else if (event.key === "Enter" && activeSuggestion >= 0) {
        event.preventDefault();
        selectSuggestion(suggestionWords[activeSuggestion]);
      } else if (event.key === "Escape") {
        hideSuggestions();
      }
    });
    input.addEventListener("blur", function () {
      window.setTimeout(hideSuggestions, 120);
    });
    if (clear) {
      clear.addEventListener("click", function () {
        input.value = "";
        syncClear();
        hideSuggestions();
        input.focus();
      });
    }

    form.addEventListener("submit", function (e) {
      hideSuggestions();
      if (!input.value.trim()) {
        e.preventDefault();
        input.focus();
        return;
      }
      input.value = input.value.trim();
      form.classList.add("is-busy");
      $("[data-submit]", form).disabled = true;
      showLoading();
    });
  });

  // Chip links also show the loading skeleton while the next page loads.
  document.addEventListener("click", function (e) {
    var link = e.target.closest && e.target.closest("a.btn-chip");
    if (link && results && !e.metaKey && !e.ctrlKey && !e.shiftKey && e.button === 0) showLoading();
  });

  // Back/forward cache can restore a page stuck in the loading state.
  window.addEventListener("pageshow", function (e) {
    if (!e.persisted) return;
    $$("[data-search-form].is-busy").forEach(function (f) {
      f.classList.remove("is-busy");
      $("[data-submit]", f).disabled = false;
    });
    renderRecent();
  });

  // "/" focuses the search box from anywhere.
  window.addEventListener("keydown", function (e) {
    var t = e.target;
    var tag = t && t.tagName;
    if (e.key === "/" && tag !== "INPUT" && tag !== "TEXTAREA" && !e.metaKey && !e.ctrlKey && !e.altKey) {
      var input = $("#word-search");
      if (input) {
        e.preventDefault();
        input.focus();
      }
    }
  });

  /* ---------- Pronunciation (browser speech synthesis) ---------- */
  $$("[data-speak]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      if (!("speechSynthesis" in window)) {
        toast("Audio isn't supported in this browser.");
        return;
      }
      var lang = (btn.getAttribute("data-region") || "").toUpperCase() === "UK" ? "en-GB" : "en-US";
      var utterance = new SpeechSynthesisUtterance(btn.getAttribute("data-speak"));
      utterance.lang = lang;
      utterance.rate = 0.85;
      var voice = window.speechSynthesis.getVoices().filter(function (v) {
        return v.lang.replace("_", "-") === lang;
      })[0];
      if (voice) utterance.voice = voice;
      var done = function () { btn.classList.remove("is-speaking"); };
      utterance.onend = done;
      utterance.onerror = done;
      window.speechSynthesis.cancel();
      btn.classList.add("is-speaking");
      window.speechSynthesis.speak(utterance);
    });
  });

  /* ---------- Share ---------- */
  var shareBtn = $("[data-share]");
  if (shareBtn) {
    shareBtn.addEventListener("click", function () {
      var done = function () { toast("Link copied"); };
      var fail = function () { toast("Couldn't copy the link"); };
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(window.location.href).then(done, fail);
      } else {
        fail();
      }
    });
  }
})();
