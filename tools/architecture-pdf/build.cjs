#!/usr/bin/env node
"use strict";

/*
 * Render the architecture HTML as a print-quality PDF.
 *
 * The script performs two related jobs:
 *   1. It rearranges the browser-facing HTML into a printable report: a
 *      generated table of contents, figure captions, wide-table classes, and
 *      print-only CSS.
 *   2. It asks Chromium to produce the PDF using CSS Paged Media. Chromium
 *      supplies the running header and footer via the @page margin boxes in
 *      print.css.
 *
 * Page numbers in the table of contents are supplied by page-map.json, which
 * is produced by page_map.py in a second pass. A first pass is rendered with
 * empty page-number fields; the layout reserves their width so the pagination
 * does not change when the numbers are filled in.
 */

const fs = require("node:fs");
const path = require("node:path");
const { pathToFileURL } = require("node:url");

let chromium;
try {
  ({ chromium } = require("playwright"));
} catch (error) {
  console.error(
    "error: Playwright is required for the PDF build.\n" +
      "Install it with `npm install --global playwright` (or use a local install)\n" +
      "and make sure a Chromium binary is available."
  );
  process.exit(1);
}

function parseArgs(argv) {
  const result = {
    html: null,
    cover: null,
    content: null,
    headings: null,
    pageMap: null,
  };

  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i];
    const next = () => {
      i += 1;
      if (i >= argv.length) throw new Error(`missing value for ${arg}`);
      return argv[i];
    };
    switch (arg) {
      case "--html":
        result.html = path.resolve(next());
        break;
      case "--cover":
        result.cover = path.resolve(next());
        break;
      case "--content":
        result.content = path.resolve(next());
        break;
      case "--headings":
        result.headings = path.resolve(next());
        break;
      case "--page-map":
        result.pageMap = path.resolve(next());
        break;
      case "--help":
        console.log(
          "Usage: node build.cjs --html FILE --cover FILE --content FILE " +
            "--headings FILE [--page-map FILE]"
        );
        process.exit(0);
        break;
      default:
        throw new Error(`unknown option: ${arg}`);
    }
  }

  for (const key of ["html", "cover", "content", "headings"]) {
    if (!result[key]) throw new Error(`missing required option: --${key}`);
  }
  return result;
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function formatDate(isoDate) {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(isoDate || "")) return "";
  const date = new Date(`${isoDate}T00:00:00Z`);
  if (Number.isNaN(date.getTime())) return "";
  return new Intl.DateTimeFormat("en-GB", {
    day: "numeric",
    month: "long",
    year: "numeric",
    timeZone: "UTC",
  }).format(date);
}

function parseDocumentMeta(text) {
  const status =
    /Status:\s*([\s\S]*?)(?=\s*(?:Date:|Requirements:|Revision notes:|$))/i
      .exec(text || "")?.[1]?.trim() || "Proposed";
  const isoDate = /Date:\s*(\d{4}-\d{2}-\d{2})/i.exec(text || "")?.[1] || "";
  return { status, isoDate, date: formatDate(isoDate) };
}

async function waitForMermaid(page) {
  await page.waitForFunction(
    () => {
      const blocks = Array.from(document.querySelectorAll(".mermaid"));
      if (!blocks.length) return false;
      return blocks.every((block) => Boolean(block.querySelector("svg")));
    },
    null,
    { timeout: 60000 }
  );
}

async function renderContent(page, pageMap, css) {
  await page.emulateMedia({ media: "print", colorScheme: "light", reducedMotion: "reduce" });
  await page.goto(pathToFileURL(process.env.ARCHITECTURE_HTML).href, {
    waitUntil: "load",
  });

  await waitForMermaid(page);
  await page.evaluate(() => document.fonts.ready);
  await page.waitForTimeout(150);

  const data = await page.evaluate((suppliedPageMap) => {
    const escapeHtml = (value) =>
      String(value)
        .replaceAll("&", "&amp;")
        .replaceAll("<", "&lt;")
        .replaceAll(">", "&gt;")
        .replaceAll('"', "&quot;")
        .replaceAll("'", "&#39;");

    const main = document.querySelector("main.content");
    if (!main) throw new Error("main.content was not found in the generated HTML");

    const clean = (value) =>
      String(value || "")
        .replace(/\s+/g, " ")
        .trim();

    const headingText = (heading) => {
      const clone = heading.cloneNode(true);
      clone.querySelectorAll(".heading-anchor").forEach((node) => node.remove());
      return clean(clone.textContent);
    };

    const h1 = main.querySelector("h1");
    const h1Text = h1 ? clean(h1.textContent) : "Architecture Proposal";

    const metaElement =
      main.querySelector("p.doc-meta") ||
      Array.from(main.querySelectorAll("p")).find((paragraph) =>
        /Status:/.test(paragraph.textContent || "")
      );
    const metaText = metaElement ? metaElement.textContent : "";
    const status =
      /Status:\s*([\s\S]*?)(?=\s*(?:Date:|Requirements:|Revision notes:|$))/i
        .exec(metaText)?.[1]?.trim() || "Proposed";
    const isoDate =
      /Date:\s*(\d{4}-\d{2}-\d{2})/i.exec(metaText)?.[1] || "";
    const statusShort = status.split(/;\s*/)[0].trim() || status;
    const date = isoDate
      ? new Intl.DateTimeFormat("en-GB", {
          day: "numeric",
          month: "long",
          year: "numeric",
          timeZone: "UTC",
        }).format(new Date(`${isoDate}T00:00:00Z`))
      : "";

    const titleParts = h1Text.split(/\s+[—–]\s+/);
    const eyebrow = titleParts.length > 1 ? titleParts[0] : "Architecture Proposal";
    const title =
      titleParts.length > 1 ? titleParts.slice(1).join(" — ") : h1Text;

    const headings = Array.from(
      main.querySelectorAll("h2[id], h3[id]")
    ).map((heading) => ({
      id: heading.id,
      level: Number(heading.tagName.slice(1)),
      text: headingText(heading),
    }));

    const firstSection = main.querySelector("h2[id]");
    const firstParagraph =
      firstSection && firstSection.nextElementSibling?.matches("p")
        ? firstSection.nextElementSibling
        : null;
    const contentFingerprint = clean(
      `${firstSection ? headingText(firstSection) : ""} ${
        firstParagraph ? firstParagraph.textContent : ""
      }`
    ).slice(0, 120);

    const pages =
      suppliedPageMap && suppliedPageMap.pages ? suppliedPageMap.pages : {};
    const entryHtml = (heading) => {
      const pageNumber = Number(pages[heading.id]);
      const pageLabel = Number.isFinite(pageNumber) ? String(pageNumber) : "";
      return (
        `<a class="pdf-toc-entry level-${heading.level}" ` +
        `href="#${escapeHtml(heading.id)}">` +
        `<span class="pdf-toc-title-text">${escapeHtml(heading.text)}</span>` +
        `<span class="pdf-toc-page">${escapeHtml(pageLabel)}</span>` +
        `</a>`
      );
    };
    const groups = [];
    for (const heading of headings) {
      if (heading.level === 2 || groups.length === 0) {
        groups.push({ heading, children: [] });
      } else {
        groups[groups.length - 1].children.push(heading);
      }
    }
    const entries = groups
      .map(
        (group) =>
          `<div class="pdf-toc-group">${entryHtml(group.heading)}` +
          `${group.children.map(entryHtml).join("")}</div>`
      )
      .join("");

    const sectionCount = headings.filter((heading) => heading.level === 2).length;
    const diagramCount = main.querySelectorAll(".mermaid").length;

    const toc = document.createElement("section");
    toc.className = "pdf-toc";
    toc.setAttribute("aria-label", "Table of contents");
    toc.innerHTML =
      `<p class="pdf-toc-kicker">Document map</p>` +
      `<h2 class="pdf-toc-title">Contents</h2>` +
      `<p class="pdf-toc-meta"><strong>${escapeHtml(
        title
      )}</strong> &middot; ${escapeHtml(statusShort)}${
        date ? ` &middot; ${escapeHtml(date)}` : ""
      }</p>` +
      `<div class="pdf-toc-grid">${entries}</div>`;

    const layout = document.querySelector(".layout");
    if (!layout) throw new Error(".layout was not found in the generated HTML");
    layout.insertBefore(toc, main);

    document.querySelector(".topbar")?.remove();
    document.querySelector(".sidebar")?.remove();
    document.querySelector(".page-footer")?.remove();
    document.querySelector(".skip-link")?.remove();

    h1?.remove();
    metaElement?.remove();

    // Add descriptive captions to the Mermaid figures. The section heading is
    // the best default; the two lifecycle diagrams under "State machines" have
    // a more specific bold lead-in immediately before them.
    const figureBlocks = Array.from(main.querySelectorAll(".mermaid"));
    figureBlocks.forEach((block, index) => {
      let heading = "";
      let strongLead = "";
      let cursor = block.previousElementSibling;
      while (cursor) {
        if (!heading && cursor.matches("h2, h3")) heading = headingText(cursor);
        if (!strongLead && cursor.matches("p")) {
          const strong = cursor.querySelector("strong");
          if (strong) strongLead = clean(strong.textContent);
        }
        if (heading && strongLead) break;
        cursor = cursor.previousElementSibling;
      }

      const shortHeading = heading.replace(/^\d+(?:\.\d+)*\.?\s+/, "");
      let label = shortHeading || "Overview";
      if (/state machines/i.test(heading) && strongLead) {
        label = `${strongLead} lifecycle`;
      }

      const figure = document.createElement("figure");
      figure.className = "pdf-figure";
      block.parentNode.insertBefore(figure, block);
      figure.appendChild(block);

      const caption = document.createElement("figcaption");
      caption.innerHTML =
        `<span>Figure ${index + 1}</span>${escapeHtml(label)}`;
      figure.appendChild(caption);
    });

    // Keep a figure's lead-in sentence on the same page as the figure.
    for (const figure of main.querySelectorAll(".pdf-figure")) {
      const previous = figure.previousElementSibling;
      if (previous && previous.matches("p")) {
        previous.classList.add("pdf-figure-lead");
      }
    }

    // Keep short bold lead-ins such as "Rules of thumb:" with the list or table
    // that follows them instead of leaving them stranded at the page bottom.
    for (const paragraph of main.querySelectorAll("p")) {
      const text = clean(paragraph.textContent);
      const next = paragraph.nextElementSibling;
      if (
        text.length <= 80 &&
        text.endsWith(":") &&
        next &&
        next.matches("ul, ol, table, .table-wrap")
      ) {
        paragraph.classList.add("pdf-lead");
      }
    }

    // Tables with many columns need a smaller type size and tighter padding.
    for (const table of main.querySelectorAll("table")) {
      const firstRow = table.rows?.[0];
      const columns = firstRow ? firstRow.cells.length : 0;
      const bodyRows = table.tBodies?.[0]?.rows.length || 0;
      const headerText = firstRow
        ? Array.from(firstRow.cells).map((cell) => clean(cell.textContent))
        : [];
      if (
        headerText[0] === "#" &&
        headerText.includes("Change set") &&
        headerText.includes("Commit")
      ) {
        table.classList.add("pdf-history");
      }
      if (columns >= 7) table.classList.add("pdf-wide");
      if (bodyRows >= 15) table.classList.add("pdf-compact");
      if (
        bodyRows > 0 &&
        (bodyRows <= 10 || (columns <= 2 && bodyRows <= 20))
      ) {
        table.classList.add("pdf-keep");
        table.closest(".table-wrap")?.classList.add("pdf-keep-wrap");
      }
    }

    document.querySelectorAll(".heading-anchor").forEach((anchor) => anchor.remove());
    document.documentElement.dataset.theme = "light";
    document.body.classList.add("pdf-body");
    document.title = title;
    main.classList.add("pdf-main");

    return {
      title,
      fullTitle: h1Text,
      eyebrow,
      status,
      statusShort,
      isoDate,
      date,
      contentFingerprint,
      headings,
      sectionCount,
      diagramCount,
    };
  }, pageMap);

  await page.addStyleTag({ content: css });
  await page.waitForTimeout(250);

  await page.pdf({
    path: process.env.ARCHITECTURE_CONTENT,
    printBackground: true,
    preferCSSPageSize: true,
  });

  return data;
}

async function renderCover(page, template, values) {
  const coverHtml = template.replace(/\{\{([A-Z_]+)\}\}/g, (_, key) => {
    return Object.prototype.hasOwnProperty.call(values, key)
      ? escapeHtml(values[key])
      : "";
  });

  await page.emulateMedia({ media: "print", colorScheme: "light" });
  await page.setContent(coverHtml, { waitUntil: "load" });
  await page.evaluate(() => document.fonts.ready);
  await page.waitForTimeout(100);

  await page.pdf({
    path: process.env.ARCHITECTURE_COVER,
    printBackground: true,
    preferCSSPageSize: true,
    margin: { top: "0", right: "0", bottom: "0", left: "0" },
  });
}

async function main() {
  const args = parseArgs(process.argv.slice(2));
  process.env.ARCHITECTURE_HTML = args.html;
  process.env.ARCHITECTURE_CONTENT = args.content;
  process.env.ARCHITECTURE_COVER = args.cover;

  const css = fs.readFileSync(path.join(__dirname, "print.css"), "utf8");
  const coverTemplate = fs.readFileSync(path.join(__dirname, "cover.html"), "utf8");
  const pageMap = args.pageMap
    ? JSON.parse(fs.readFileSync(args.pageMap, "utf8"))
    : null;

  const executablePath =
    process.env.CHROMIUM_PATH || (fs.existsSync("/usr/bin/chromium") ? "/usr/bin/chromium" : undefined);

  const browser = await chromium.launch({
    headless: true,
    executablePath,
    args: [
      "--no-sandbox",
      "--disable-dev-shm-usage",
      "--allow-file-access-from-files",
    ],
  });

  let data;
  try {
    const context = await browser.newContext({
      viewport: { width: 1280, height: 1800 },
      deviceScaleFactor: 1,
      colorScheme: "light",
      locale: "en-GB",
    });

    const contentPage = await context.newPage();
    data = await renderContent(contentPage, pageMap, css);

    const headingsPayload = {
      title: data.title,
      fullTitle: data.fullTitle,
      eyebrow: data.eyebrow,
      status: data.status,
      isoDate: data.isoDate,
      date: data.date,
      contentFingerprint: data.contentFingerprint,
      headings: data.headings,
    };
    fs.writeFileSync(args.headings, `${JSON.stringify(headingsPayload, null, 2)}\n`);

    const coverPage = await context.newPage();
    await renderCover(coverPage, coverTemplate, {
      EYEBROW: "System design · 2026",
      TITLE: data.title,
      STATUS: data.status,
      STATUS_SHORT: data.statusShort,
      DATE: data.date || data.isoDate,
      SOURCE: "docs/architecture.md",
      REQUIREMENTS: "docs/product/source/application.orig.md",
      SECTIONS: String(data.sectionCount),
      DIAGRAMS: String(data.diagramCount),
    });
  } catch (error) {
    // Do not leave Chromium running if rendering fails.
    console.error(`error during render: ${error.stack || error}`);
    process.exit(1);
  }

  console.log(
    `Rendered ${data.headings.length} TOC entries and ${data.diagramCount} diagrams.`
  );

  // Closing Playwright's browser triggers a cleanup bug in the system
  // Playwright package on this image (rimraf is called without a callback).
  // Both PDFs have been written and flushed at this point, so exit directly
  // and let the operating system reap the headless Chromium process.
  process.exit(0);
}

main().catch((error) => {
  console.error(`error: ${error.stack || error.message}`);
  process.exit(1);
});
