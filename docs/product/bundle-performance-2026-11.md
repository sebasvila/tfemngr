# Bundle performance: route splitting

<div class="revision-legend">

<mark class="revision">New document.</mark> This document records the bundle measurement, the chosen route-splitting design and the deferred caching work. It is the reference for the performance item in the November UI review.

</div>

**Status:** <mark class="revision">Phase 1 route splitting, phase 2 asset caching and HTTP/2 implemented; Markdown rendering and large drawers load on demand; vendor chunk groups evaluated but not yet implemented</mark>
**Scope:** The production JavaScript entry bundle, route chunks and the timing of page-module loading
**Related:** `docs/product/ui-review-2026-11.md`, `frontend/src/app/routes.tsx`, `frontend/src/components/Layout.tsx`, `frontend/vite.config.ts`, `deploy/nginx.conf`

## 1. Question

The production entry bundle is 857 kB minified. Only one route is visible at a
time, but every page module is imported by `routes.tsx`, so every visitor
downloads and parses the whole administrative and TFE application before the
first screen appears. Can route-level code splitting remove that cost without
making ordinary navigation noticeably slower?

## 2. Baseline

The measurement is the production build at the start of this work:

```sh
cd frontend
npm run build
```

| Asset | Raw | Gzip | Brotli |
|---|---:|---:|---:|
| Entry JavaScript | 857.3 kB | 236.3 kB | 193.4 kB |
| Entry CSS | 62.5 kB | 12.0 kB | 10.4 kB |
| `MathMarkdownText` | 274.8 kB | 83.5 kB | 83.5 kB |

`MathMarkdownText` is already a lazy chunk and is requested only when an abstract
contains inline math. KaTeX fonts are already emitted as separate assets. They
are not part of the first-load problem.

The entry still triggers Vite's 500 kB chunk warning.

## 3. Why the entry is large

All 24 page modules are imported eagerly by `routes.tsx`. The entry therefore
contains the React runtime, the router, TanStack Query, both translation
resources, the application shell, every shared component and every page.

A disposable vendor-group build shows the approximate composition of the
current entry:

| Part | Raw |
|---|---:|
| React and React DOM | ~219 kB |
| Translation resources | ~141 kB |
| React Router | ~92 kB |
| TanStack Query | ~23 kB |
| Shell and shared components | ~49 kB |
| Page modules | the remainder |

The translation resource is about 36 kB gzip and is required at startup. Route
splitting cannot remove it. It can remove the page code from the first load.

## 4. Prototype

A disposable copy of the frontend converted the page imports to `React.lazy`
and added a `Suspense` boundary around the route content inside `Layout`. Only
the lazy routes were changed; the API and backend were untouched.

### 4.1 Recommended shape

Keep these modules eager:

- `Layout`, the route guards and the router
- `HomePage`, because `/` is the first destination for both authenticated and
  anonymous visitors
- `LoginPage`, because it is the first screen of the sign-in flow
- `NotFoundPage`, because it is tiny and avoids a chunk for unknown addresses
- `RouteErrorPage`, because it renders outside the layout's `Suspense` boundary

Lazy-load the other 20 page modules: the account and MFA flows, the TFE pages,
and the foundation and administration pages.

### 4.2 Prototype result

The prototype lazily loaded every page except Home and Login. Keeping the 404 and
route-error modules eager will add roughly 1.5 kB raw to the entry and remove
their two tiny chunks; the final measurement will record the exact result.

| Metric | Baseline | Prototype | Change |
|---|---:|---:|---:|
| Initial JavaScript raw | 857.3 kB | 544.9 kB | −36% |
| Initial JavaScript gzip | 236.3 kB | 161.2 kB | −32% |
| Initial JavaScript brotli | 193.4 kB | 135.1 kB | −30% |

The initial module graph becomes three JavaScript files: the entry, the shared
i18n chunk and the JSX runtime. Home and Login are inside the entry, so `/` and
`/login` do not need an extra page request.

The largest page chunks in the prototype were:

| Page | Raw | Gzip |
|---|---:|---:|
| Directory | 46.3 kB | 9.6 kB |
| Topics | 25.8 kB | 6.1 kB |
| Reference data | 22.7 kB | 5.8 kB |
| MFA setup | 22.5 kB | 7.8 kB |
| Requests | 9.1 kB | 2.8 kB |
| My thesis workspace | 9.4 kB | 2.6 kB |
| Registrar's Office | 7.7 kB | 2.3 kB |
| Thesis detail | 6.8 kB | 2.2 kB |

`MarkdownText` becomes a shared lazy chunk of 118.7 kB raw / 36.1 kB gzip. It is
requested only by pages that render Markdown, not by Home or the shell.

If Home is made lazy as well, the initial gzip falls to 157.8 kB, but `/` needs
one extra request. That is not the chosen shape: the first screen and the
sign-in form should not wait for a second round trip.

### 4.3 Implemented result

The implementation keeps Home, Login, the not-found page and the route error
page eager. The actual production build is:

| Metric | Baseline | Implemented | Change |
|---|---:|---:|---:|
| Initial JavaScript raw | 857.3 kB | 545.7 kB | −36% |
| Initial JavaScript gzip | 236.3 kB | 159.9 kB | −32% |
| Initial JavaScript brotli | 193.4 kB | 135.2 kB | −30% |

The initial graph is the entry (385.5 kB raw / 116.4 kB gzip), the shared i18n
chunk (151.3 kB raw / 40.1 kB gzip) and the JSX runtime (8.9 kB raw / 3.4 kB
gzip). No initial chunk exceeds the 500 kB warning threshold.

The largest route chunks remain Directory (46.3 kB raw / 9.6 kB gzip), Topics
(25.8 kB / 6.1 kB gzip), Reference data (22.7 kB / 5.8 kB gzip) and MFA setup
(22.5 kB / 7.8 kB gzip). `MarkdownText` and `MathMarkdownText` remain lazy.

<mark class="revision">See §4.4 for the later deferred-renderer and on-demand-drawer measurements.</mark>

<div class="revision">

### 4.4 Deferred renderer and drawers

The later frontend refactor kept the Markdown renderer out of `MarkdownText`
until a Markdown view renders, and moved the largest Directory and Topics
drawers behind `React.lazy`. Values are kB raw / gzip from the production build
at `8bc45b0`; “on open” assets are requested only when the user opens the
drawer.

| Asset | Before | After | Loading |
|---|---:|---:|---|
| Directory route | 46.13 / 10.28 | 21.30 / 5.96 | route |
| Directory create drawer | — | 8.98 / 2.43 | on open |
| Directory edit drawer | — | 17.76 / 4.37 | on open |
| Topics route | 22.31 / 5.69 | 14.88 / 4.03 | route |
| Topic form drawer | — | 6.70 / 1.94 | on open |
| Confidentiality drawer | — | 1.89 / 0.90 | on open |
| Abstract drawer | — | 0.76 / 0.43 | on open |
| `MarkdownText` | 118.74 / 36.09 | 1.13 / 0.52 | when imported |
| `MarkdownRenderer` | — | 118.14 / 35.82 | when Markdown renders |
| `MathMarkdownText` | 274.87 / 83.53 | 274.89 / 83.53 | inline math |
| Initial entry | 369.43 / 112.87 | 369.60 / 112.93 | startup |

The Directory and Topics route chunks shrink by roughly 25 kB and 7 kB raw
respectively. The 118 kB renderer is no longer requested by pages that only
show topic tables or a closed drawer, and the initial entry is effectively
unchanged. Thesis detail and My thesis stay within 0.1 kB of their previous
route chunks.

</div>

## 5. Decision

1. Keep the shell, Home, Login, the not-found page and the route error page
   eager.
2. Convert the other 20 page modules to named `React.lazy` imports in
   `routes.tsx`.
3. Put a `Suspense` boundary around `<Outlet />` in every `Layout` branch, with
   a localized `role="status"` loading line. The shell remains visible while a
   route chunk loads.
4. Do not add route prefetching or vendor chunk groups in this change. The largest
   page chunk is under 10 kB gzip, so an ordinary first navigation should be
   acceptable.
5. Update the two tests that assert synchronously before a lazy page resolves.

## 6. Verification

- Rebuild and compare the initial entry and the route chunks using the same
  method as §2.
- Confirm that no initial chunk exceeds the 500 kB warning threshold.
- Confirm that `/`, `/login`, `/topics`, `/admin/people` and a thesis detail
  render the shell immediately and then the page content.
- Run `make check`: frontend lint, types, tests, backend tests, OpenAPI drift and
  the production build.
- <mark class="revision">The actual before-and-after numbers are recorded in §4.3
  and in the UI review resolution record. The production build passes without
  the 500 kB chunk warning.</mark>
- <mark class="revision">The nginx cache policy is verified in a container: the
  shell is `no-cache`, hashed assets are immutable, security headers survive on
  both, and a missing asset returns 404. The delivery smoke asserts the same
  headers.</mark>

## 7. Asset caching

<mark class="revision">The deployed nginx configuration now separates the app
shell from content-hashed assets:</mark>

| Path | Cache-Control | Notes |
|---|---|---|
| `/assets/*` | `public, max-age=31536000, immutable` | JavaScript, CSS, fonts; missing files return 404 |
| `/` and `/index.html` | `no-cache` | The shell is revalidated so a deploy is picked up |
| `/upc-logo.svg` | `no-cache` | Public asset without a content hash |
| `/api/*`, `/health/*` | unchanged | No static cache policy |

<mark class="revision">`gzip_vary on` keeps compressed and uncompressed copies
distinct. The six security headers moved into `deploy/security-headers.conf`
because an `add_header` inside a location stops nginx inheriting server-level
headers. The snippet is included at server level and in every cache-bearing
location, so HSTS, CSP, `nosniff`, frame, referrer and permissions policies stay
on the asset response. `frontend/Dockerfile` copies the snippet into the image.</mark>

<mark class="revision">The delivery smoke checks the shell `no-cache`, the asset
immutable header, the security headers on the asset, the 404 for a missing asset,
and the lack of immutable caching on API responses. The Caddy alternative is not
the deployed image and keeps its current behaviour; it is a later parity item.</mark>

## 8. HTTP/2

<mark class="revision">The TLS listener now enables HTTP/2 with `http2 on;` on
nginx 1.31.7. A TLS connection offers `h2` and `http/1.1` through ALPN; HTTP/2
is selected by modern clients and HTTP/1.1 remains the automatic fallback. The
cleartext port 8080 stays HTTP/1.1 for health checks; `h2c` and server push are
not enabled.</mark>

<mark class="revision">This removes the HTTP/1.1 connection limit from the later
vendor-chunk decision. The delivery smoke opens a TLS socket with both ALPN
protocols and asserts that nginx selects `h2`; the nginx security test asserts
that `http2 on;` stays in the configuration.</mark>

## 9. Vendor chunking evaluation

<mark class="revision">With HTTP/2 enabled, the request-count penalty of vendor
splitting is small. The measured variants are:</mark>

| Variant | Initial gzip | App entry gzip | Initial requests | Largest chunk |
|---|---:|---:|---:|---:|
| Current | 159.9 kB | 116.4 kB | 3 | 385.5 kB |
| React only | 160.0 kB | 52.0 kB | 4 | 218.8 kB |
| React + router + query, automatic translations | 161.5 kB | 15.8 kB | 6 | 218.8 kB |
| React + router + query + explicit translations | 161.2 kB | 15.8 kB | 7 | 218.8 kB |
| Single initial-vendor chunk + translations | 160.3 kB | 15.8 kB | 5 | 334.0 kB |

All variants have effectively the same first-load transfer. Vendor splitting is
therefore a deploy-time cache optimisation: an app-only deployment re-downloads
the 15.8 kB entry instead of 116.4 kB, saving about 100 kB gzip while the stable
vendor chunks remain cached.

<mark class="revision">The recommended shape is **React + router + query groups,
leaving translations in the automatic i18n chunk**. It has six initial requests,
which HTTP/2 multiplexes comfortably, keeps the largest chunk at 218.8 kB, and
avoids the awkward extra translation chunk produced by an explicit i18n group.
The single-vendor variant has one fewer request but makes every dependency
update invalidate the whole 334 kB vendor chunk.</mark>

<mark class="revision">This evaluation does not change the current build. The
vendor groups remain deferred until the next performance change.</mark>

## 10. Deferred work

The following work is deliberately outside this change:

- **Vendor chunk groups.** The evaluated React / router / query split is
  recommended in §9 and still needs its own implementation and production
  measurement.
- **Caddy parity.** The alternative proxy configuration still needs the same
  cache policy if it remains supported.
- **Locale-specific translation chunks.** Loading only the active locale could
  remove roughly half of the 36 kB gzip translation payload, but it adds
  complexity to the provider and the translation parity checks.
- **Route prefetching.** Prefetch on rail hover or focus can be added later if
  measurements show a navigation delay.
