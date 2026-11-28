<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
| 1 | 2026-11-28 | New document. Recorded the CSS-only free-font stack decision, the `l·l` measurements across weights, the Linux/Samsung fallback risks, and the deferred bundled-font option. | — |

# Font stacks and ela geminada

**Status:** Applied — CSS-only option B, 2026-11-28. The bundled option A is recorded but not implemented.
**Applies to:** `--sans`, `--serif`, and `--mono` in `frontend/src/styles/tokens.css`, the visual reference, and all inline monospace declarations.
**Related:** [Frontend style guide](frontend-style-guide.md) · [Visual reference](../design/frontend-style-reference.html) · [bugs-008 observation 10](../delivery/phase-2/bugs-008.md).

## 1. Decision

The application uses CSS-only stacks with free Noto faces placed ahead of the platform-only faces that Linux may resolve badly:

- **Sans:** `-apple-system`, `BlinkMacSystemFont`, **Noto Sans**, Inter, Segoe UI, `system-ui`, Roboto, DejaVu Sans, Liberation Sans, Arial, `sans-serif`.
- **Serif:** Iowan Old Style, **Source Serif 4**, **Noto Serif**, Palatino Linotype, Palatino, Book Antiqua, Georgia, DejaVu Serif, Liberation Serif, `serif`.
- **Mono:** **SFMono-Regular**, **Noto Sans Mono**, Consolas, Cascadia Mono, Roboto Mono, DejaVu Sans Mono, Liberation Mono, Menlo, `monospace`.

Apple keeps `-apple-system`, Iowan Old Style, and SFMono. Windows keeps Segoe UI, Palatino Linotype, and Consolas because the Noto and Source Serif faces are normally absent there. Linux gets Noto Sans, Source Serif 4 or Noto Serif, and Noto Sans Mono instead of Tinos, P052, or DejaVu.

This is a **fallback-only** improvement. It does not guarantee the `l·l` result on a Samsung device that has neither Noto nor Source Serif installed; that requires the deferred bundled option in §5.

## 2. Measurement method

The test used Chromium through Playwright with real font files and explicit `lang="ca"` and `lang="en"` runs. Measurements were taken at 100 px and scaled to the interface sizes.

Test strings:

- `ll` and `l·l`
- `L·L`
- `col·lecció`
- `novel·la`
- `sol·licitud` / `SOL·LICITUD`

Weights: 400, 600, 700, and 800 where the family provides them.

The reported value is:

```text
extra = width("l·l") - width("ll")
ratio = extra / width("·")
```

`0.00` means the middle dot adds no advance: the requested zero-width dot. A negative value means the dot is slightly tighter than `ll`. The ratio is dimensionless and scales to any font size.

The test covered installed Noto Sans, Noto Serif, Noto Sans Mono, Inter, Roboto, DejaVu, Liberation, Cantarell, Tinos, P052, and Source Serif 4; downloaded Public Sans, Open Sans, Fira Sans, Source Sans 3, IBM Plex Sans, and Lato; the Microsoft core-font Georgia; Selawik as a Segoe UI proxy; Gelasio as a Georgia proxy; and the SamsungOne 600/800 webfont published in Samsung Internet's `OneUI-Web` repository.

**Limitations.** Segoe UI, Palatino Linotype, Iowan Old Style, SFMono, Consolas, and the current SamsungOne device font could not be tested natively. The proxies and the SamsungOne webfont are indicative, not proof. The bundled option removes this dependency.

## 3. Measurements

Ratios are `extra / dot advance`; `0.00` is the target.

### Sans

| Face | 400 | 600 | 700 | 800 |
|---|---:|---:|---:|---:|
| Public Sans | **0.00** | **0.00** | **0.00** | **0.00** |
| Noto Sans | 0.04 | 0.18 | 0.25 | 0.31 |
| Inter | 0.41 | 0.50 | 0.55 | 0.60 |
| Cantarell | 0.00 | 0.00 | 0.00 | 0.00 |
| Roboto | 1.00 | — | — | — |
| SamsungOne 600/800 webfont | — | 0.88 | — | 0.89 |
| DejaVu Sans / Liberation Sans | 1.00 | — | — | — |

### Serif

| Face | 400 | 600 | 700 | 800 |
|---|---:|---:|---:|---:|
| Source Serif 4 | **−0.08** | **0.00** | **0.08** | **0.08** |
| Noto Serif | 0.24 | 0.32 | 0.41 | 0.45 |
| Gelasio (Georgia proxy) | 0.61 | 0.62 | 0.65 | 0.65 |
| Georgia (actual core font) | 1.00 | — | 1.00 | — |
| P052 (Palatino proxy) | 1.00 | — | 1.00 | — |
| Tinos (current Linux serif fallback) | 1.00 | — | 1.00 | — |
| DejaVu Serif / Liberation Serif | 1.00 | — | — | — |

### Mono

| Face | 400 | 600 | 700 | 800 |
|---|---:|---:|---:|---:|
| Noto Sans Mono | **0.00** | **0.00** | **0.00** | **0.00** |
| Roboto Mono / Inconsolata / DejaVu Sans Mono / Liberation Mono | 1.00 | — | — | — |

### Uppercase

`L·L` behaves differently from lowercase in some families:

- Public Sans, Noto Sans, Noto Sans Mono, and Source Serif 4 stay tight at all tested weights.
- Inter's uppercase form is already close to zero (`−0.03` to `0.03`), even though its lowercase form is loose.
- Georgia, P052, and Tinos use a full-width dot in both cases.

## 4. Interpretation

- **Public Sans** is the best sans for this feature: zero at 400, 600, 700, and 800, and zero for uppercase. Its metrics are close to Inter: at 16 px the test sentence is 905 px versus Inter's 926 px, the test table is 379 px versus 393 px, and uppercase `SOL·LICITUD` is 578 px versus 591 px. It is a strong candidate if the project later bundles a sans.
- **Noto Sans** is the best widely available sans. Its lowercase dot grows at semibold and bold weights, but uppercase is tight and the regular-weight result is nearly zero.
- **Inter** is acceptable at regular size but degrades at 600–800. The current stack names it first without delivering it, so most users do not actually get Inter.
- **Source Serif 4** is the best serif: it has the tightest dot at every tested weight and handles uppercase well. It is not installed by default, so it is only reached if present or bundled.
- **Noto Serif** is the best widely available serif fallback, but its bold dot is visibly looser than Source Serif 4.
- **Georgia, P052, Palatino, Tinos, DejaVu, and Liberation** render a full-width dot. They must not precede the Noto faces in the stack.
- **Gelasio** is a Georgia proxy with a partial Catalan adjustment (`0.61–0.65`), but actual Georgia is full-width. Proxy results are not proof.
- **Noto Sans Mono** is the only tested mono family with a zero-width dot at every weight. It makes `l·l` two mono cells wide; that is the requested behaviour, but it changes column alignment for any monospaced text that contains the trigraph.
- **SamsungOne** has a Catalan language system but the tested webfont still uses `0.88–0.89` of a dot. `system-ui` on Samsung is therefore not a safe fallback for this requirement.

The stack-order tests also showed that Linux Chromium renders the old serif stack with Tinos, not P052 or Georgia. Firefox may resolve `Palatino Linotype` to P052 through fontconfig. Both are full-width, which is why Noto Serif must precede Palatino and Georgia.

## 5. Deferred option A — bundled faces

If the owner requires the `l·l` result to be guaranteed on Samsung, or identical rendering across devices, bundle the three winners and put them first under unique family names:

| Role | Face | Latin variable WOFF2 | Licence |
|---|---|---|---|
| Sans | Public Sans | ~27 KB | SIL OFL 1.1 |
| Serif | Source Serif 4 | ~120 KB | SIL OFL 1.1 |
| Mono | Noto Sans Mono | ~32 KB | SIL OFL 1.1 |

Total: about **179 KB**. Use `font-display: swap`, preload the sans face, and ship the OFL licence files.

Because the bundled family is first, it wins on every platform. The trade-off is that Apple and Windows stop using Iowan, Palatino, and Segoe. Preserving those faces while also guaranteeing the free face on Linux/Samsung would require platform detection or accepting the Linux fontconfig alias risk; the CSS-only stack does not attempt that.

Trigger to revisit option A: a native Samsung device check shows the page falling back to SamsungOne or Roboto with a wide dot, and the owner treats that as unacceptable.

## 6. Maintenance

- Keep the Noto and Source Serif faces ahead of Palatino, Georgia, and Roboto in the relevant stacks.
- Use `var(--mono)` everywhere; do not reintroduce `ui-monospace, SFMono-Regular, Menlo, monospace` in component rules.
- The tight lowercase form depends on the document `lang="ca"` set by `I18nProvider`. Catalan content rendered under `lang="en"` needs its own language tag or the default dot form returns.
- The visual suite currently forces `tfemngr.locale` to `en`; add a Catalan-specific typography check rather than relying on the existing screenshots.
- If a stack or font version changes, repeat the measurement and update the tables in §3.

## 7. Verification

The CSS-only change was verified on 2026-11-28:

- `npm run test` — 51 test files, 310 tests passed.
- `npm run lint` — passed.
- `npm run typecheck` — passed.
- `npm run build` — passed.
- `npm run visual` — 37 passed, 3 skipped at 390 and 1440 px, with no horizontal overflow.
- `frontend/src/styles.test.ts` guards the Noto-before-platform order and the `var(--mono)` consolidation.

The Catalan `locl` measurements were taken in the temporary font harness. Native Samsung, Windows, and macOS device checks remain pending.
