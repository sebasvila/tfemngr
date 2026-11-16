<script>
(function () {
  "use strict";

  var root = document.documentElement;
  var storageKey = "architecture-theme";
  var media = window.matchMedia("(prefers-color-scheme: dark)");

  function resolvedTheme() {
    if (root.dataset.theme === "dark") return "dark";
    if (root.dataset.theme === "light") return "light";
    return media.matches ? "dark" : "light";
  }

  function applyThemeButton() {
    var button = document.getElementById("theme-toggle");
    if (!button) return;
    var dark = resolvedTheme() === "dark";
    button.textContent = dark ? "☀" : "☾";
    button.title = dark ? "Switch to light theme" : "Switch to dark theme";
    button.setAttribute("aria-label", button.title);
  }

  var stored = "auto";
  var urlTheme = null;
  try {
    urlTheme = new URLSearchParams(window.location.search).get("theme");
  } catch (error) {
    urlTheme = null;
  }
  if (urlTheme === "dark" || urlTheme === "light") {
    stored = urlTheme;
  } else {
    try {
      stored = localStorage.getItem(storageKey) || "auto";
    } catch (error) {
      stored = "auto";
    }
  }
  root.dataset.theme = stored;
  applyThemeButton();

  var themeButton = document.getElementById("theme-toggle");
  if (themeButton) {
    themeButton.addEventListener("click", function () {
      var next = resolvedTheme() === "dark" ? "light" : "dark";
      try {
        localStorage.setItem(storageKey, next);
      } catch (error) {
        /* ignore storage errors; the query parameter below still works */
      }
      /* Diagrams were rendered with the previous theme; reload for consistency. */
      window.location.replace(
        window.location.pathname + "?theme=" + encodeURIComponent(next) + window.location.hash
      );
    });
  }

  if (media.addEventListener) {
    media.addEventListener("change", function () {
      if (root.dataset.theme === "auto") applyThemeButton();
    });
  }

  var firstParagraph = document.querySelector("main.content > p");
  if (firstParagraph && /Status:/.test(firstParagraph.textContent || "")) {
    firstParagraph.classList.add("doc-meta");
  }

  Array.prototype.forEach.call(document.querySelectorAll("main.content table"), function (table) {
    var wrapper = document.createElement("div");
    wrapper.className = "table-wrap";
    table.parentNode.insertBefore(wrapper, table);
    wrapper.appendChild(table);
  });

  Array.prototype.forEach.call(document.querySelectorAll("main.content h2[id], main.content h3[id]"), function (heading) {
    var anchor = document.createElement("a");
    anchor.className = "heading-anchor";
    anchor.href = "#" + heading.id;
    anchor.setAttribute("aria-label", "Link to this section");
    anchor.textContent = "#";
    heading.appendChild(anchor);
  });

  var tocLinks = Array.prototype.slice.call(document.querySelectorAll("#TOC a"));
  var linksById = {};
  tocLinks.forEach(function (link) {
    var href = link.getAttribute("href") || "";
    if (href.charAt(0) !== "#") return;
    var id = href.slice(1);
    try {
      id = decodeURIComponent(id);
    } catch (error) {
      /* keep raw id */
    }
    linksById[id] = link;
  });

  var headings = Array.prototype.slice.call(
    document.querySelectorAll("main.content h2[id], main.content h3[id]")
  );
  if ("IntersectionObserver" in window && headings.length) {
    var observer = new IntersectionObserver(
      function (entries) {
        entries.forEach(function (entry) {
          if (!entry.isIntersecting) return;
          tocLinks.forEach(function (link) {
            link.classList.remove("active");
          });
          var active = linksById[entry.target.id];
          if (active) active.classList.add("active");
        });
      },
      { rootMargin: "-72px 0px -72% 0px", threshold: 0 }
    );
    headings.forEach(function (heading) {
      observer.observe(heading);
    });
  }

  function renderMermaid() {
    if (!window.mermaid) return;
    window.mermaid.initialize({
      startOnLoad: false,
      securityLevel: "loose",
      theme: resolvedTheme() === "dark" ? "dark" : "neutral",
      fontFamily: '"IBM Plex Sans", "DejaVu Sans", sans-serif',
      themeVariables: {
        fontFamily: '"IBM Plex Sans", "DejaVu Sans", sans-serif'
      },
      flowchart: { useMaxWidth: true, htmlLabels: true },
      sequence: { useMaxWidth: true },
      er: { useMaxWidth: true },
      state: { useMaxWidth: true }
    });
    window.mermaid.run().catch(function (error) {
      console.error("Mermaid rendering failed", error);
    });
  }

  function ensureMermaid(callback) {
    if (window.mermaid) {
      callback();
      return;
    }
    var script = document.createElement("script");
    script.src = "https://cdn.jsdelivr.net/npm/mermaid@11.17.2/dist/mermaid.min.js";
    script.onload = callback;
    script.onerror = function () {
      console.error("Mermaid could not be loaded from the local file or the CDN");
    };
    document.head.appendChild(script);
  }

  ensureMermaid(renderMermaid);
})();
</script>
