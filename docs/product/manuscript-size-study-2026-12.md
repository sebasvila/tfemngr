<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
| 5 | 2026-12-23 | Added the student-name length distribution (full display names and surname/given-name components) for all author entries and the 2023–2026 subset, with headroom under the current and proposed name limits. | — |
| 4 | 2026-12-23 | Added the distribution of TFE title lengths for all records and the 2023–2026 subset, with candidate title limits and the longest titles, and linked the study to the text-length amendment. | — |
| 3 | 2026-12-20 | Recorded the owner decision to adopt 200 MB manuscript and 1 GB auxiliary limits and aligned the nginx request-body guidance. | — |
| 2 | 2026-12-20 | Added the auxiliary-material size distribution for items having auxiliary files, corrected the archive-only over-100 MB count, and recorded the auxiliary limit assessment. | — |
| 1 | 2026-12-20 | New document. Measured EPSEM open-access TFE PDF sizes from UPCommons and evaluated candidate manuscript per-file limits. | — |

# UPCommons TFE manuscript-size study (December 2026)

- **Status:** Historical — point-in-time evidence for the Phase 3 manuscript-limit, title-length, and <mark class="revision">name-length</mark> decisions (snapshot 2026-12-20)
- **Scope:** Open-access TFE records in the EPSEM community on UPCommons; manuscript and auxiliary file size distributions, candidate per-file limits, and the TFE title-length distribution<mark class="revision">, plus the student-name length distribution</mark>
- **Source:** [EPSEM community search, open access](https://upcommons.upc.edu/communities/5925b917-f1c3-4f1e-96b2-ab7802a0e1e5/search?spc.page=1&f.rights=Acc%C3%A9s%20obert)
- **Related:** [spec-002 §5.3](../delivery/phase-3/spec-002-submission-storage-files.md#53-limits-budgets-and-configuration), [detail register Q-105](../delivery/phase-3/detail-register.md), [runbook §1.1](../operations/runbook.md#11-host-sizing-hint-order-of-magnitude), [architecture storage budgets](../architecture.md), [amend-001](../delivery/phase-3/amend-001.md)

## 1. Question

Phase 3 configures a per-file manuscript limit inside the advisory 40 GB manuscript budget. The initial default is 250,000,000 bytes. The question is what actual EPSEM TFE manuscripts look like in size, which candidate limits cover almost all real submissions, and how the limit relates to the storage-budget and reverse-proxy settings. The same snapshot also measures TFE title lengths for the pending thesis-title length decision in [amend-001](../delivery/phase-3/amend-001.md). <mark class="revision">It also measures student-name lengths for the pending name-component and full-name snapshot decisions.</mark>

## 2. Method

- **Source and scope:** the query matches the link above: community `5925b917-f1c3-4f1e-96b2-ab7802a0e1e5` (Escola Politècnica Superior d'Enginyeria de Manresa) and `f.rights=Accés obert,equals`.
- **API:** the rendered search page is behind a bot challenge, so the data was collected from the DSpace REST API on 2026-12-20 using `/server/api/discover/search/objects` for the community-scoped, open-access result set and `/server/api/core/items/{uuid}?embed=bundles/bitstreams` for the `ORIGINAL` bitstream sizes. No file contents were downloaded.
- **Result set:** 1,092 records, all in the EPSEM community: 945 `Bachelor thesis` and 147 `Master thesis (pre-Bologna period)`, issued 2002–2026.
- **PDF selection:** 1,066 items (97.6%) contain at least one PDF in `ORIGINAL`; 26 items (2.4%) are archive-only (`.zip`, `.rar`, `.tar.xz`, or similar) and are excluded from PDF size statistics.
  - 835 items have a single PDF, so the manuscript size is exact.
  - 231 items have multiple PDFs. For those, the main manuscript PDF was selected by description/name (`Memòria`, `Projecte`, `Document principal`, etc.). Sensitivity checks use the largest PDF, the sum of all PDFs, and the sum of every `ORIGINAL` bitstream.
- **Units:** sizes are decimal MB (1 MB = 1,000,000 bytes); MiB values use 1 MiB = 1,048,576 bytes.
- **Title length:** titles are the DSpace `dc.title` values (`name`) from the same metadata snapshot. Lengths are Unicode code-point counts after trimming and collapsing internal whitespace runs (including line breaks) to one space; accents and punctuation are preserved. All 1,092 records have a title. Eight metadata values contained extra internal whitespace or line breaks; normalization changes individual lengths by at most two characters and leaves the threshold counts unchanged.
- **Student names:** <mark class="revision">student authors are the DSpace `dc.contributor.author` values from the same records, re-read on 2026-12-23; all 1,092 UUIDs, titles, handles, and dates match the 2026-12-20 snapshot. All 1,101 author entries use the catalogue `Surname(s), Given name(s)` form; nine records list two authors and the other 1,083 list one.</mark>
- **Name parts and units:** <mark class="revision">the surname part before the comma maps to `last_name`, the given-name part after it maps to `first_name`, and the natural-order display name is `given + " " + surname`, matching `Person.display_name`. Lengths are Unicode code-point counts after trimming and collapsing whitespace to one space; one author value had a double space.</mark>

## 3. Dataset overview

| Item | Count | Share |
|---|---:|---:|
| Open-access EPSEM records | 1,092 | 100% |
| Bachelor thesis | 945 | 86.5% |
| Master thesis (pre-Bologna period) | 147 | 13.5% |
| With at least one PDF | 1,066 | 97.6% |
| Single-PDF items | 835 | 76.5% |
| Multi-PDF items | 231 | 21.1% |
| Archive-only items | 26 | 2.4% |

The 26 archive-only deposits range from 0.9 MB to 140.8 MB; two exceed 100 MB. Their `ORIGINAL` sizes are included only in the all-bundle sensitivity check.

## 4. <mark class="revision">Manuscript and auxiliary sizes, and title and student-name lengths</mark>

All PDF items (n=1,066) and the recent 2023–2026 subset (n=485; 498 recent records, 13 archive-only):

| Measure | All PDFs (n=1,066) | 2023–2026 (n=485) |
|---|---:|---:|
| Mean | 9.1 MB | 11.5 MB |
| Median (p50) | 4.6 MB | 6.2 MB |
| p75 | 9.4 MB | 13.5 MB |
| p90 | 21.0 MB | 24.0 MB |
| p95 | 32.5 MB | 39.0 MB |
| p99 | 71.0 MB | 72.8 MB |
| p99.5 | 82.4 MB | 92.0 MB |
| p99.9 | 126.7 MB | 164.6 MB |
| Max | 198.7 MB | 198.7 MB |

Histogram of the main manuscript PDF (all PDF items):

| Range | Items | Share |
|---|---:|---:|
| 0–2 MB | 175 | 16.4% |
| 2–5 MB | 393 | 36.9% |
| 5–10 MB | 248 | 23.3% |
| 10–20 MB | 135 | 12.7% |
| 20–30 MB | 54 | 5.1% |
| 30–50 MB | 38 | 3.6% |
| 50–75 MB | 15 | 1.4% |
| 75–100 MB | 5 | 0.5% |
| 100–150 MB | 2 | 0.2% |
| 150–200 MB | 1 | 0.1% |
| Over 200 MB | 0 | 0.0% |

The three main manuscript PDFs over 100 MB are:

| Size | Year | Handle | Title |
|---:|---:|---|---|
| 198.7 MB | 2026 | `2117/473497` | Design and manufacture of a carbon fibre reinforced polymer (CFRP) rim for a formula student prototype |
| 128.2 MB | 2026 | `2117/452740` | Millora de l’admissió d'aire d'una motocicleta |
| 105.2 MB | 2013 | `2099.1/23963` | Sistema de generació elèctrica híbrida integrada per aconseguir un consum més eficient |

Sensitivity to the multi-PDF classification does not change the conclusion:

| Definition | n | p99 | Over 100 MB |
|---|---:|---:|---:|
| Main manuscript PDF | 1,066 | 71.0 MB | 3 (0.28%) |
| Largest PDF per item | 1,066 | 71.8 MB | 4 (0.38%) |
| Sum of all PDFs per item | 1,066 | 79.2 MB | 7 (0.66%) |
| Sum of all `ORIGINAL` files | 1,092 | 131.2 MB | 17 (1.56%) |

For 2023–2026, counting all `ORIGINAL` files gives 6 of 498 items (1.20%) over 100 MB. Thus 100 MB covers at least 98.4% of all records even when every deposited bundle file is counted as a single body.

### 4.1 Auxiliary-material size distribution

For the 1,066 PDF-bearing items, every `ORIGINAL` bitstream other than the selected main manuscript PDF is counted as auxiliary material. This includes additional PDFs (annexes, plans, budgets, split chapters), archives, CAD files, spreadsheets, media, and source or executable files. The 26 archive-only deposits are not counted as auxiliary because they have no main PDF; their single-archive sizes are reported in §3.

| Item | All PDF items (1,066) | 2023–2026 (485) |
|---|---:|---:|
| Items with auxiliary material | 336 (31.5%) | 70 (14.4%) |
| Items without auxiliary material | 730 (68.5%) | 415 (85.6%) |
| Total auxiliary bytes, items with auxiliary | 4,996 MB | 1,104 MB |

Auxiliary file counts and composition among the items that have auxiliary material:

- **File count:** 155 of 336 items (46.1%) have one auxiliary file; 239 of 336 (71.1%) have at most three; the maximum is 58. Recent items are simpler: 58 of 70 (82.9%) have one auxiliary file.
- **Composition:** archive-only 93 items (2.25 GB), PDF-only 164 (1.66 GB), mixed archive + PDF 49 (0.68 GB), PDF + other 18 (0.31 GB), other-only 12 (0.09 GB). In 2023–2026, archive-only dominates with 39 of 70 items, PDF-only has 25, and the remaining 6 are mixed or other.
- **Extensions by bytes (all PDF items):** `.zip` 2.09 GB, `.pdf` 1.99 GB, `.rar` 0.39 GB, `.dwg` 0.10 GB, `.xz` 0.04 GB, `.gz` 0.03 GB; other extensions are below 0.03 GB each.

Size distribution of **total auxiliary bytes per item**, conditional on having auxiliary material:

| Measure | All with auxiliary (n=336) | 2023–2026 (n=70) |
|---|---:|---:|
| Mean | 14.9 MB | 15.8 MB |
| Median (p50) | 2.8 MB | 3.4 MB |
| p75 | 10.8 MB | 16.2 MB |
| p90 | 32.6 MB | 44.1 MB |
| p95 | 58.8 MB | 58.9 MB |
| p97.5 | 110.9 MB | 97.1 MB |
| p99 | 212.5 MB | 142.3 MB |
| p99.5 | 251.7 MB | 163.7 MB |
| Max | 491.5 MB | 185.0 MB |

The largest single auxiliary file is smaller than the largest item total: median 1.7 MB, p95 47.8 MB, p99 145.2 MB, maximum 212.2 MB (a 2015 ZIP annex). Sums exceed 250 MB only when an item carries several large annex files. The two historical auxiliary payloads over 250 MB are:

| Size | Year | Handle | Auxiliary material |
|---:|---:|---|---|
| 491.5 MB | 2016 | `2117/90887` | Five annex PDF parts (91–105 MB each) |
| 274.4 MB | 2020 | `2117/344234` | AppImage/EXE tooling and ZIP firmware/client archives |

The largest recent auxiliary payloads are mostly project archives rather than multiple PDFs:

| Size | Year | Handle | Auxiliary material |
|---:|---:|---|---|
| 185.0 MB | 2024 | `2117/412762` | Single `.zip` project archive |
| 123.1 MB | 2026 | `2117/472998` | `.rar` archive (123.0 MB) plus a small link PDF |
| 87.2 MB | 2023 | `2117/395826` | `src.zip` source archive |
| 62.9 MB | 2026 | `2117/473042` | `.zap19` project file (60.7 MB) plus electrical-schematics PDF |
| 53.9 MB | 2023 | `2117/394375` | Single `.zip` project archive |

Candidate auxiliary per-file limits, conditional on having auxiliary material:

| Limit | Accepted, all with auxiliary (336) | Accepted, 2023–2026 (70) | Rejected all / recent |
|---|---:|---:|---:|
| 50 MB | 93.45% | 91.43% | 22 / 6 |
| 100 MB | 96.73% | 97.14% | 11 / 2 |
| 250 MB | 99.40% | 100% | 2 / 0 |
| 500 MB | 100% | 100% | 0 / 0 |
| 1 GB (current default) | 100% | 100% | 0 / 0 |

The 26 archive-only deposits have a median size of 10.2 MB, p90 of 57.1 MB and maximum of 140.8 MB (two over 100 MB).

### 4.2 TFE title-length distribution

All 1,092 records have a title, including the 26 archive-only deposits, so title statistics use the full result set; the recent subset is the 498 records issued 2023–2026. Lengths range from 9 to 222 characters (19 to 171 in 2023–2026). Recent titles are longer on average: the 2023–2026 median is 75 characters versus 68 across all records, and the mean is 78.7 versus 72.0.

Title length statistics (characters):

| Measure | All records (n=1,092) | 2023–2026 (n=498) |
|---|---:|---:|
| Mean | 72.0 | 78.7 |
| Median (p50) | 68.0 | 75.0 |
| p75 | 88.0 | 96.8 |
| p90 | 110.0 | 118.3 |
| p95 | 125.0 | 130.2 |
| p99 | 157.2 | 151.0 |
| p99.5 | 176.5 | 155.1 |
| p99.9 | 201.5 | 170.5 |
| Max | 222 | 171 |

Histogram of TFE title length (all records):

| Range | Items | Share |
|---|---:|---:|
| 0–39 chars | 124 | 11.4% |
| 40–59 chars | 272 | 24.9% |
| 60–79 chars | 317 | 29.0% |
| 80–99 chars | 199 | 18.2% |
| 100–119 chars | 109 | 10.0% |
| 120–139 chars | 46 | 4.2% |
| 140–159 chars | 16 | 1.5% |
| 160–179 chars | 3 | 0.3% |
| 180–199 chars | 4 | 0.4% |
| 200–254 chars | 2 | 0.2% |
| 255–300 chars | 0 | 0.0% |
| Over 300 chars | 0 | 0.0% |

Candidate title limits:

| Limit | Accepted, all (1,092) | Accepted, 2023–2026 (498) | Rejected all / recent |
|---|---:|---:|---:|
| 80 chars (`reference`) | 66.30% | 57.83% | 368 / 210 |
| 100 chars | 84.34% | 77.91% | 171 / 110 |
| 140 chars (`line`) | 97.80% | 97.19% | 24 / 14 |
| 160 chars | 99.18% | 99.60% | 9 / 2 |
| 200 chars | 99.82% | 100% | 2 / 0 |
| 255 chars (`file`) | 100% | 100% | 0 / 0 |
| 300 chars (existing cap) | 100% | 100% | 0 / 0 |

A 140-character `line` cap would exceed 24 observed titles (2.20%) and 14 recent titles (2.81%). The 255-character `file` cap covers every observed title, with the longest at 222 characters; the existing 300-character cap also covers every observed title. The two titles over 200 characters are both pre-Bologna master's theses from 2004 and 2010; the longest recent title is 171 characters (2023).

The five longest titles are:

| Length | Year | Handle | Title |
|---:|---:|---|---|
| 222 | 2004 | `2099.1/3877` | Estudio para tratar de identificar posibles aplicaciones industriales para los residuos generados en el proceso de corte y elaboración de piedra natural, en concreto del mármol, analizando su viabilidad técnica y ecomómica |
| 202 | 2010 | `2099.1/9539` | Disseny i construcció d'un equip experimental basat en el conformat per moldeig mitjançant un sistema d'injecció a fi de validar un conjunt de simulacions realitzades amb un programari d'elements finits |
| 196 | 2014 | `2099.1/21236` | Climatización y ACS del edificio del SSEI del aeropuerto de Girona, mediante la instalación de un sistema de energía geotérmica y mejora de la eficiencia energética y sostenibilidad medioambiental |
| 189 | 2011 | `2099.1/13960` | Approfondissement de notions de mécanique des roches: Confrontation de modèles mécaniques et géologiques à la réalité d’un chantier du creusement d’un tunnel dans un massif rocheux fracturé |
| 188 | 2015 | `2099.1/26159` | Estudi i projecte de la renovació d’una instal·lació solar fotovoltaica en un refugi de muntanya de Saldes (Berguedà), mitjançant energia solar fotovoltaica o connexió a la xarxa elèctrica |

<div class="revision">

### 4.3 Student-name length distribution

The 1,092 records yield 1,101 student-author entries because nine records list two authors; the 2023–2026 subset has 498 entries, one per record. All entries use the `Surname(s), Given name(s)` catalogue form. Surnames include compound surnames and particles; given names include multi-part names. Lengths range from 8 to 36 characters for the natural-order display name, 2 to 26 for the surname part, and 3 to 18 for the given-name part.

| Component | Scope | Mean | Median | p75 | p90 | p95 | p99 | Max |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Full display name (`given + " " + surname`) | All entries (n=1,101) | 20.5 | 20.0 | 22.0 | 25.0 | 27.0 | 32.0 | 36 |
| Full display name (`given + " " + surname`) | 2023–2026 (n=498) | 20.5 | 20.0 | 22.0 | 25.0 | 27.0 | 30.0 | 35 |
| Surname part (`last_name`) | All entries (n=1,101) | 13.8 | 14.0 | 15.0 | 17.0 | 18.0 | 20.0 | 26 |
| Surname part (`last_name`) | 2023–2026 (n=498) | 13.9 | 14.0 | 16.0 | 17.0 | 18.0 | 20.0 | 25 |
| Given-name part (`first_name`) | All entries (n=1,101) | 5.8 | 5.0 | 6.0 | 8.0 | 11.0 | 15.0 | 18 |
| Given-name part (`first_name`) | 2023–2026 (n=498) | 5.6 | 5.0 | 6.0 | 8.0 | 12.0 | 14.0 | 18 |

Histogram of the full display name (all entries):

| Range | Entries | Share |
|---|---:|---:|
| 0–9 chars | 2 | 0.2% |
| 10–14 chars | 21 | 1.9% |
| 15–19 chars | 418 | 38.0% |
| 20–24 chars | 529 | 48.0% |
| 25–29 chars | 110 | 10.0% |
| 30–34 chars | 19 | 1.7% |
| 35–39 chars | 2 | 0.2% |

The full display name is 8 to 36 characters; the longest surname is 26 characters and the longest given name is 18. Every observed name and component is well below both the current caps (`first_name` 100, `last_name` 150, `registrar_task.student_name` 250) and the proposed ones: the longest surname leaves 54 characters of headroom under the 80-character `reference` cap, the longest given name leaves 62, and the longest display name leaves 104 under the 140-character combined limit (125 under the 161-character maximum composed from two 80-character parts, and 214 under the 250-character snapshot cap).

</div>

## 5. Candidate limits

| Limit | Accepted, all (1,066) | Accepted, 2023–2026 (485) | Rejected all / recent |
|---|---:|---:|---:|
| 50 MB | 97.84% | 97.11% | 23 / 14 |
| 75 MB | 99.25% | 98.97% | 8 / 5 |
| 100 MB | 99.72% | 99.59% | 3 / 2 |
| 128 MiB (134.2 MB) | 99.91% | 99.79% | 1 / 1 |
| 150 MB | 99.91% | 99.79% | 1 / 1 |
| 200 MB | 100% | 100% | 0 / 0 |
| 250 MB (current default) | 100% | 100% | 0 / 0 |

A 100 MiB limit (104,857,600 bytes) has the same rejected counts as a 100 MB limit because the 105.2 MB case is above both thresholds.

## 6. Capacity context

- Recent manuscripts average 11.5 MB and have a median of 6.2 MB. At 320 theses per year, the recent mean implies roughly **3.7 GB/year** of manuscript bytes before retained versions.
- The manuscript budget is 40 GB and the capacity-warning threshold is 80%, or **32 GB**.
- A 100 MB limit gives a theoretical worst case of **32 GB** for 320 theses — exactly the warning threshold — while the current 250 MB limit implies a theoretical worst case of **80 GB**, twice the manuscript budget. The budget remains advisory and uploads are not rejected for exceeding it.
- The maximum observed main manuscript is 198.7 MB; 250 MB leaves 51.3 MB above that observed maximum and no observed thesis needs it.
- For auxiliary files, the maximum observed `ORIGINAL` bundle total is 499.2 MB and the p99 is 131.2 MB, so the existing 1 GB auxiliary limit covers every observed bundle.

- Across all 1,066 PDF items, the 336 items with auxiliary material carry 5.0 GB of auxiliary bytes; the 2023–2026 subset has 70 such items carrying 1.10 GB. At 320 theses/year, the recent 14.4% auxiliary share and 15.8 MB conditional mean imply about 46 auxiliary uploads/year totaling roughly 0.73 GB/year.
- Auxiliary bytes are dominated by archives and annex PDFs: `.zip` 2.09 GB, `.pdf` 1.99 GB, `.rar` 0.39 GB, and `.dwg` 0.10 GB across all PDF items.

## 7. Recommendation

**Use 100,000,000 bytes (100 MB; approximately 95.4 MiB) as the default manuscript per-file limit.**

- It covers **99.72%** of historical manuscripts and **99.59%** of 2023–2026 manuscripts.
- 50 MB is too tight for the recent tail (about 3% rejected); 250 MB is well above observed need and doubles the theoretical worst-case storage footprint relative to the 40 GB budget.
- The three rejected historical cases are 0.28% of PDF items; two are 2026 image-heavy projects (128.2 MB and 198.7 MB) and one is a 2013 project (105.2 MB). Those authors would need to optimize the PDF or use another allowed form of delivery.
- If accepting the 128.2 MB case is important, **128 MiB** (134,217,728 bytes) leaves only the 198.7 MB outlier rejected (99.91% coverage), but a 320-thesis worst case becomes about 42.9 GB, slightly above the 40 GB budget. **200 MB** covers every observed item (100%) but gives no budget-driven reason to prefer it over 128 MiB or 100 MB.

**Keep the 1 GB auxiliary per-file limit.** It covers every observed auxiliary payload (336 of 336 items; maximum 491.5 MB) with roughly 2× headroom. A 500 MB limit would also cover 100% of observed payloads but leaves only 8.5 MB above the largest multi-PDF annex bundle; 250 MB covers 99.40% of auxiliary-bearing items and 100% of recent ones but would reject two historical bundles (491.5 MB and 274.4 MB).

## 8. Required operational alignment

**Owner decision (2026-12-20):** adopt **200,000,000 bytes (200 MB)** as the default manuscript per-file limit and keep **1,000,000,000 bytes (1 GB)** as the auxiliary per-file limit. This covers every observed manuscript and auxiliary payload; the advisory 40 GB manuscript budget remains unchanged and is not a hard upload rejection threshold.

Because a submission is one multipart request that may contain both files, `deploy/nginx.conf` sets `client_max_body_size 1200m;` (1,200 MiB = 1,258,291,200 bytes). That exceeds the combined 1.2 GB decimal payload by roughly 58 MB for multipart framing overhead, so the API per-file limits remain reachable through the proxy. The defaults were aligned across `backend/config.py`, `.env.example`, `deploy/compose.yaml`, `deploy/nginx.conf`, and [spec-002 §5.3](../delivery/phase-3/spec-002-submission-storage-files.md#53-limits-budgets-and-configuration), with [bugs-001](../delivery/phase-3/bugs-001.md) tracking the fix and verification. Existing deployments that override `TFEM_SUBMISSION_MANUSCRIPT_MAX_BYTES` in a host environment file must update that override; Compose defaults apply only when it is unset. The storage sizing text in [runbook §1.1](../operations/runbook.md#11-host-sizing-hint-order-of-magnitude) remains based on the advisory 40 GB/60 GB budgets.

## 9. Limitations

- The measurement is a snapshot of public UPCommons metadata on 2026-12-20; later deposits or withdrawals are not reflected.
- It covers the EPSEM open-access community only, not confidential or embargoed theses, other UPC schools, or final official master's theses outside this community.
- Item metadata does not distinguish a single-file upload from a bundle of separately deposited project files; the sensitivity table bounds this uncertainty.
- Archive-only deposits (26 items) have no PDF manuscript to measure; their archive sizes are reported separately and in the all-bundle sensitivity row.

- Auxiliary statistics are conditional on having at least one non-manuscript `ORIGINAL` file and exclude the 26 archive-only deposits; the same main-PDF heuristic determines the manuscript/auxiliary split for multi-PDF items. UPCommons often stores annexes as several separate files whereas the application accepts at most one ZIP/TAR.GZ auxiliary file, so the per-item auxiliary sum is the appropriate proxy for a single consolidated auxiliary archive.
- Title lengths use the catalogue `dc.title` metadata rather than titles entered directly in TFEM; cataloguing punctuation, accents, alternative-language titles, or Unicode composition can shift a count by a few characters. Whitespace-normalized lengths are reported, and no other normalization or transliteration is applied.
- <mark class="revision">Student-name lengths use the catalogue `dc.contributor.author` metadata in `Surname, Given` order; they reflect the student authors recorded by UPCommons and exclude advisors, directors, and committee members. Compound surnames and multi-part given names are kept whole in their respective components; the split relies on the catalogue comma and does not normalize Unicode composition.</mark>
