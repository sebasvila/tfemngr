// Diagnostic browser baseline for the realistic-volume stack.
// Usage: node tools/volume/baseline_ui.mjs --base-url http://localhost:8082 --output build/volume/ui-baseline.json

import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname } from "node:path";

import { chromium } from "../../frontend/node_modules/playwright/index.mjs";

const args = process.argv.slice(2);
function option(name, fallback) {
  const index = args.indexOf(`--${name}`);
  return index >= 0 && index + 1 < args.length ? args[index + 1] : fallback;
}

const baseUrl = option("base-url", "http://localhost:8082").replace(/\/$/, "");
const output = option("output", "build/volume/ui-baseline.json");
const password = "test-0000-ppp";
const manifestPath = option("manifest", "");
const manifest = manifestPath ? JSON.parse(readFileSync(manifestPath, "utf8")) : null;
const manifestIds = manifest?.ids ?? {};

const ROUTE_MS_BUDGET = 2000;
const LONG_TASK_TOTAL_BUDGET = 500;
const LONG_TASK_MAX_BUDGET = 300;
const HEAP_BUDGET_BYTES = 100 * 1024 * 1024;

const measurements = [
  {
    name: "vice.overview",
    login: "volvice",
    path: "/overview",
    waitFor: ".overview-table-topics tbody tr",
    actions: ["loadMore", "filterTopics", "thesesTab"],
  },
  {
    name: "vice.committee-defence",
    login: "volvice",
    path: "/committee-defence",
    waitFor: ".committee-defence-table tbody tr",
    actions: ["historyDrawer"],
  },
  {
    name: "clerk.committees",
    login: "volclerk",
    path: "/committees",
    waitFor: "table tbody tr",
    actions: [],
  },
  {
    name: "clerk.scheduling",
    login: "volclerk",
    path: "/scheduling",
    waitFor: "table tbody tr",
    actions: [],
  },
  {
    name: "teacher.requests",
    login: "volteacher",
    path: "/requests",
    waitFor: "table tbody tr",
    actions: [],
  },
  {
    name: "teacher.theses-in-progress",
    login: "volteacher",
    path: "/theses-in-progress",
    waitFor: "table tbody tr",
    actions: [],
  },
  {
    name: "teacher.my-defence",
    login: "volteacher",
    path: "/my-defence",
    waitFor: "table tbody tr",
    actions: [],
  },
  {
    name: "student.catalogue",
    login: "volstud3",
    path: "/topics",
    waitFor: "table tbody tr",
    actions: [],
  },
  {
    name: "student.my-thesis",
    login: "volstud1",
    path: "/my-thesis",
    waitFor: "main",
    actions: [],
  },
  ...(manifest
    ? [
        {
          name: "teacher.approver-queue",
          login: "volteacher",
          path: "/approver/submissions",
          waitFor: ".approver-queue-page tbody tr",
          actions: [],
        },
        {
          name: "teacher.approver-review",
          login: "volteacher",
          path: `/approver/submissions/${manifestIds["submission.review_version_id"]}`,
          waitFor: ".approver-review-page #review-checks-title",
          actions: [],
        },
        {
          name: "teacher.dossier",
          login: manifestIds["submission.dossier_login"] ?? "volteacher2",
          path: `/my-defence/dossier/${manifestIds["submission.approved_attempt_id"]}`,
          waitFor: ".dossier-page .submission-file-list",
          actions: [],
        },
        {
          name: "vice.access-log",
          login: "volvice",
          path: `/submission-versions/${manifestIds["submission.approved_version_id"]}/access-log`,
          waitFor: ".access-log-page .panel-heading h2",
          actions: [],
        },
      ]
    : []),
];

async function login(page, loginId) {
  await page.goto(`${baseUrl}/login`, { waitUntil: "domcontentloaded" });
  await page.locator('input[name="login_id"]').fill(loginId);
  await page.locator('input[name="password"]').fill(password);
  await Promise.all([
    page.waitForURL((url) => !url.pathname.startsWith("/login"), { timeout: 30000 }),
    page.locator('button[type="submit"]').click(),
  ]);
}

async function waitForVisible(page, selector) {
  await page.waitForFunction(
    (target) => {
      const element = document.querySelector(target);
      if (!element) return false;
      const rect = element.getBoundingClientRect();
      const style = getComputedStyle(element);
      return (
        rect.width > 0 &&
        rect.height > 0 &&
        style.display !== "none" &&
        style.visibility !== "hidden" &&
        style.opacity !== "0"
      );
    },
    selector,
    { timeout: 30000 },
  );
}

async function snapshot(page) {
  return page.evaluate(() => {
    const tasks = Array.isArray(window.__volumeLongTasks) ? window.__volumeLongTasks : [];
    const navigation = performance.getEntriesByType("navigation")[0];
    const memory = performance.memory
      ? {
          used_js_heap_size: performance.memory.usedJSHeapSize,
          total_js_heap_size: performance.memory.totalJSHeapSize,
        }
      : null;
    return {
      document_ready_ms: navigation
        ? Math.round(navigation.domContentLoadedEventEnd * 10) / 10
        : null,
      table_rows: document.querySelectorAll("table tbody tr").length,
      long_tasks: tasks.length,
      long_task_ms: Math.round(tasks.reduce((sum, item) => sum + item, 0) * 10) / 10,
      max_long_task_ms: tasks.length
        ? Math.round(Math.max(...tasks) * 10) / 10
        : 0,
      memory,
    };
  });
}

async function measureAction(page, action, name) {
  const started = Date.now();
  if (action === "loadMore") {
    if ((await page.locator(".load-more-controls button").count()) === 0) {
      return { action, skipped: true };
    }
    const before = await page.locator(".overview-table-topics tbody tr").count();
    await Promise.all([
      page.waitForResponse(
        (response) =>
          response.url().includes("/api/v1/tfe-overview/topics") &&
          response.status() === 200,
        { timeout: 30000 },
      ),
      page.locator(".load-more-controls button").first().click(),
    ]);
    await page.waitForFunction(
      (count) =>
        document.querySelectorAll(".overview-table-topics tbody tr").length >
        count,
      before,
      { timeout: 30000 },
    );
    const after = await page.locator(".overview-table-topics tbody tr").count();
    return { action, elapsed_ms: Date.now() - started, rows_before: before, rows_after: after };
  }
  if (action === "filterTopics") {
    const input = page.locator(".overview-filter-search input").first();
    await Promise.all([
      page.waitForResponse(
        (response) =>
          response.url().includes("/api/v1/tfe-overview/topics") &&
          response.status() === 200,
        { timeout: 30000 },
      ),
      input.fill("sistemes"),
    ]);
    await page.waitForTimeout(250);
    const rows = await page.locator(".overview-table-topics tbody tr").count();
    await input.fill("");
    await page.waitForTimeout(250);
    return { action, elapsed_ms: Date.now() - started, rows };
  }
  if (action === "thesesTab") {
    await page.locator(".overview-tabs [role='tab']").last().click();
    await waitForVisible(page, ".overview-table-theses tbody tr");
    const rows = await page.locator(".overview-table-theses tbody tr").count();
    return { action, elapsed_ms: Date.now() - started, rows };
  }
  if (action === "historyDrawer") {
    await page.locator(".committee-defence-actions button").first().click();
    await waitForVisible(page, "[role='dialog']");
    await waitForVisible(page, "[role='dialog'] h3");
    return { action, elapsed_ms: Date.now() - started };
  }
  return { action, skipped: true, name };
}

const browser = await chromium.launch();
const results = [];
let failed = false;
try {
  for (const item of measurements) {
    const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
    await context.addInitScript(() => {
      window.__volumeLongTasks = [];
      try {
        new PerformanceObserver((list) => {
          for (const entry of list.getEntries()) {
            window.__volumeLongTasks.push(entry.duration);
          }
        }).observe({ entryTypes: ["longtask"] });
      } catch {
        // longtask is Chromium-only; leave the list empty elsewhere.
      }
    });
    const page = await context.newPage();
    const errors = [];
    page.on("pageerror", (error) => errors.push(String(error)));
    page.on("response", (response) => {
      if (
        response.status() >= 400 &&
        !(
          response.status() === 401 &&
          response.url().endsWith("/api/v1/auth/session") &&
          page.url().includes("/login")
        )
      ) {
        errors.push(`${response.status()} ${response.url()}`);
      }
    });
    try {
      await login(page, item.login);
      const started = Date.now();
      await page.goto(`${baseUrl}${item.path}`, { waitUntil: "domcontentloaded" });
      await waitForVisible(page, item.waitFor);
      const routeMs = Date.now() - started;
      const baseSnapshot = await snapshot(page);
      const actions = [];
      for (const action of item.actions) {
        actions.push(await measureAction(page, action, item.name));
      }
      const budgetViolations = [];
      if (routeMs > ROUTE_MS_BUDGET) {
        budgetViolations.push(`route ${routeMs}ms > ${ROUTE_MS_BUDGET}ms`);
      }
      if ((baseSnapshot.long_task_ms ?? 0) > LONG_TASK_TOTAL_BUDGET) {
        budgetViolations.push(
          `long tasks ${baseSnapshot.long_task_ms}ms > ${LONG_TASK_TOTAL_BUDGET}ms`,
        );
      }
      if ((baseSnapshot.max_long_task_ms ?? 0) > LONG_TASK_MAX_BUDGET) {
        budgetViolations.push(
          `max long task ${baseSnapshot.max_long_task_ms}ms > ${LONG_TASK_MAX_BUDGET}ms`,
        );
      }
      if ((baseSnapshot.memory?.used_js_heap_size ?? 0) > HEAP_BUDGET_BYTES) {
        budgetViolations.push("JS heap observation exceeds 100 MiB");
      }
      if (errors.length > 0) {
        budgetViolations.push(`${errors.length} page/HTTP error(s)`);
      }
      results.push({
        ...item,
        route_ms: routeMs,
        ...baseSnapshot,
        actions,
        errors,
        budget_violations: budgetViolations,
      });
      if (budgetViolations.length > 0) {
        failed = true;
      }
    } catch (error) {
      failed = true;
      results.push({
        ...item,
        error: error instanceof Error ? error.message : String(error),
        errors,
      });
    } finally {
      await context.close();
    }
  }
} finally {
  await browser.close();
}

const record = {
  profile: "volume",
  diagnostic: true,
  generated_at: new Date().toISOString(),
  base_url: baseUrl,
  viewport: { width: 1440, height: 900 },
  thresholds: {
    route_ms: ROUTE_MS_BUDGET,
    long_task_ms: LONG_TASK_TOTAL_BUDGET,
    max_long_task_ms: LONG_TASK_MAX_BUDGET,
    js_heap_bytes: HEAP_BUDGET_BYTES,
  },
  routes: results,
};
mkdirSync(dirname(output), { recursive: true });
writeFileSync(output, `${JSON.stringify(record, null, 2)}\n`, "utf8");
console.log(`Wrote volume UI baseline to ${output}`);
if (failed) {
  for (const row of results) {
    if (row.error) console.error(`${row.name}: ${row.error}`);
    for (const error of row.errors ?? []) console.error(`${row.name}: ${error}`);
    for (const violation of row.budget_violations ?? []) {
      console.error(`${row.name}: ${violation}`);
    }
  }
  process.exitCode = 1;
}
