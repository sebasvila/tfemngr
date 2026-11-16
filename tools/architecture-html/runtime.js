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

  var diagramFont = '"IBM Plex Sans", "DejaVu Sans", sans-serif';

  var lightDiagramTheme = {
    fontFamily: diagramFont,
    fontSize: "14px",
    background: "#ffffff",
    primaryColor: "#eef4fb",
    primaryTextColor: "#102a43",
    primaryBorderColor: "#7b9fc4",
    secondaryColor: "#f7fafc",
    tertiaryColor: "#ffffff",
    lineColor: "#486581",
    mainBkg: "#eef4fb",
    nodeBorder: "#7b9fc4",
    clusterBkg: "#f7fafc",
    clusterBorder: "#cbd5e1",
    defaultLinkColor: "#486581",
    titleColor: "#0b2a4a",
    edgeLabelBackground: "#ffffff",
    actorBkg: "#eef4fb",
    actorBorder: "#7b9fc4",
    actorTextColor: "#102a43",
    actorLineColor: "#94a3b8",
    signalColor: "#486581",
    signalTextColor: "#102a43",
    labelBoxBkgColor: "#eef4fb",
    labelBoxBorderColor: "#7b9fc4",
    labelTextColor: "#102a43",
    loopTextColor: "#102a43",
    noteBkgColor: "#fff7e6",
    noteBorderColor: "#d9a441",
    noteTextColor: "#5c3d00",
    activationBkgColor: "#d9e7f7",
    activationBorderColor: "#7b9fc4",
    sequenceNumberColor: "#ffffff",
    attributeBackgroundColorOdd: "#ffffff",
    attributeBackgroundColorEven: "#f7fafc",
    errorBkgColor: "#fdecec",
    errorTextColor: "#9b1c1c"
  };

  var darkDiagramTheme = {
    fontFamily: diagramFont,
    fontSize: "14px",
    background: "#0e1116",
    primaryColor: "#17283c",
    primaryTextColor: "#e6edf3",
    primaryBorderColor: "#4a6b8a",
    secondaryColor: "#151a21",
    tertiaryColor: "#1b222c",
    lineColor: "#9aa6b5",
    mainBkg: "#17283c",
    nodeBorder: "#4a6b8a",
    clusterBkg: "#151a21",
    clusterBorder: "#2c3541",
    defaultLinkColor: "#9aa6b5",
    titleColor: "#e6edf3",
    edgeLabelBackground: "#151a21",
    actorBkg: "#17283c",
    actorBorder: "#4a6b8a",
    actorTextColor: "#e6edf3",
    actorLineColor: "#2c3541",
    signalColor: "#9aa6b5",
    signalTextColor: "#e6edf3",
    labelBoxBkgColor: "#17283c",
    labelBoxBorderColor: "#4a6b8a",
    labelTextColor: "#e6edf3",
    loopTextColor: "#e6edf3",
    noteBkgColor: "#3b3118",
    noteBorderColor: "#e0a43a",
    noteTextColor: "#f5e6c8",
    activationBkgColor: "#1b2d44",
    activationBorderColor: "#4a6b8a",
    sequenceNumberColor: "#0e1116",
    attributeBackgroundColorOdd: "#151a21",
    attributeBackgroundColorEven: "#1b222c",
    errorBkgColor: "#3a1d1d",
    errorTextColor: "#fca5a5"
  };

  function renderMermaid() {
    if (!window.mermaid) return;
    var dark = resolvedTheme() === "dark";
    window.mermaid.initialize({
      startOnLoad: false,
      securityLevel: "loose",
      theme: "base",
      fontFamily: diagramFont,
      themeVariables: dark ? darkDiagramTheme : lightDiagramTheme,
      flowchart: {
        useMaxWidth: true,
        htmlLabels: true,
        curve: "basis",
        nodeSpacing: 36,
        rankSpacing: 48,
        padding: 10,
        subGraphTitleMargin: { top: 8, bottom: 12 }
      },
      sequence: {
        useMaxWidth: true,
        wrap: true,
        actorMargin: 50,
        boxMargin: 8,
        mirrorActors: false,
        showSequenceNumbers: false
      },
      er: {
        useMaxWidth: true,
        layoutDirection: "TB",
        minEntityWidth: 90,
        minEntityHeight: 60,
        entityPadding: 12
      },
      state: {
        useMaxWidth: true,
        nodeSpacing: 40,
        rankSpacing: 50
      }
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
