# UI freshness proposal

<div class="revision-legend">

<mark class="revision">New document.</mark> This proposal describes how the web application should learn about changes made by other users while a page stays open. It is a discussion document: no code has been written for it.

</div>

**Status:** <mark class="revision">Proposal for review · not scheduled</mark>
**Scope:** Frontend cache and refresh strategy, plus the read endpoints it depends on
**Related:** `frontend/src/app/queryClient.ts`, `docs/guides/frontend-style-guide.md`

## 1. Question

A teacher opens the request inbox and leaves it open. Another student sends a
request. A student opens their thesis workspace and the teacher accepts the
agreement. A clerk confirms an inscription. In every case the page that is
already open does not change until the user reloads.

Does the application need a refresh mechanism, and if so, which one, at what
interval, and at what cost to the data service?

## 2. Current behaviour

- The query client sets `staleTime: 30s`, `refetchOnWindowFocus: false`, and
  `retry: 0`.
- The only `refetchInterval` in the application is the admin outbox page, at
  5 seconds.
- There is no server-sent events channel, no WebSocket, and no cross-tab
  synchronisation.
- A query refreshes when:
  - its component mounts and the cached data is older than 30 seconds;
  - the same tab performs a mutation and invalidates `["tfe"]` or `["home"]`;
  - the browser reconnects;
  - the user reloads the page or signs in again.

`staleTime` is not a refresh timer. It only decides whether a future trigger
may refetch. So the answer to the question is: **there is revalidation, but no
trigger while a page stays open.**

## 3. Why this is a problem, and why it is limited

The server stays correct under stale reads. Every state change is checked
transactionally, and `version` columns reject conflicting writes with
`STALE_VERSION`. A teacher acting on stale data gets a refusal, not a corrupted
record.

What is missing is presentation:

- a new request is invisible until the teacher reloads;
- a resolved wait on the student side stays “waiting” on screen;
- two tabs of the same user can disagree;
- the rail count can show a request that was already decided.

<mark class="revision">`isStaleVersionError` is defined in `frontend/src/api/client.ts`
and never used, so the conflict is not explained to the user either.</mark>

## 4. The load question

Polling is cheap when it is scoped and expensive when it is blanket. The bigger
problem is the current **shape** of the read traffic, which any timer would
multiply:

| Surface | What it fetches today |
| --- | --- |
| Shell (`Layout`) | the full teacher request list, up to 100 rows, on every page, only to show a count |
| Home | the same request list again, under `["home","teacher-requests"]` |
| Request inbox | the same data again, under `["tfe","requests"]` |

Three cache keys, three fetches, no sharing. A Home poll today would fire six
queries, two of them the same list.

Rough scale for a scoped poll of one or two cheap endpoints on the visible page
every 30–60 seconds:

- about 2–4 requests per minute per active user;
- about 3–7 requests per second at 100 concurrent users;
- about 17–33 requests per second at 500 concurrent users.

Read-only, small result sets, SQLite in WAL mode. That is not an important load
for a workflow paced in hours and days.

Polling **every** query on **every** page at 5 seconds would be 6–12 times that,
and is not justified.

## 5. Proposed approach

Staged, so each step is useful on its own and none depends on new
infrastructure.

1. **Fix the data shape before adding timers.**
   - one count or summary endpoint for the rail;
   - one shared query key per resource, so the shell, Home and the inbox read
     the same cache entry;
   - one aggregate endpoint for Home, instead of six queries on mount.
2. **Fresh when you look.** Enable `refetchOnWindowFocus` with a short stale
   time on action pages. This covers the common case without any background
   load.
3. **Targeted intervals where waiting matters.** 30–60 seconds, visible tab
   only, on four surfaces: the request inbox and its rail count, My theses,
   Home, and the Registrar task list. React Query pauses intervals while the
   tab is in the background.
4. **Never silently reorder a decision queue.** A new request appearing above
   the row under the cursor causes misclicks. Show a non-intrusive “new
   requests” banner or a count, and refresh when the teacher asks. Silent
   refresh is fine for counts and detail pages.
5. **Do not replace good content when a background refresh fails.** Keep the
   data and show a muted “could not refresh” line. Reserve the full error state
   for the first load. On `409 STALE_VERSION`, refetch and explain that the
   item changed elsewhere.
6. **Cross-tab sync.** A `BroadcastChannel` that invalidates the same keys in
   other tabs costs almost nothing and fixes the “two tabs disagree” case. It
   does nothing across users.
7. **Server-sent events only if seconds-level freshness becomes a real
   requirement.** One connection per user and events only on change gives a
   lower steady-state load than polling. The API runs as a single uvicorn
   process today, so an in-process event bus would work; several workers would
   need Redis or a database-backed fan-out. Nginx needs buffering off and a
   long read timeout, and the client needs reconnection and missed-event
   handling. More work than it looks.

## 6. Freshness map for discussion

| Surface | Trigger | Reason |
| --- | --- | --- |
| Request inbox and rail count | focus + 30 s visible + new-items banner | decisions are time-sensitive during a campaign |
| My theses | focus + 60 s visible | state changes are minutes-paced |
| Home | focus + 60 s visible | tasks should not be stale |
| Thesis detail | focus + 60 s while draft or pending | waiting states resolve elsewhere |
| Student My thesis | focus + 30–60 s while waiting | teacher acceptance and inscription |
| Registrar tasks | focus + 30 s visible | clerks work in bursts |
| Catalogue and offer detail | focus + 5 min, or on mount | offers change rarely |
| Reference data and admin | on mount only | no need |

## 7. Rejected or deferred options

| Option | Why not now |
| --- | --- |
| Blanket polling of every query | multiplies the duplicate fetches in section 4 and fires while nobody is looking |
| WebSocket | bidirectional traffic is not needed; the server never pushes to a client that is not reading |
| Server-sent events in the first step | correct in principle, but needs stream infrastructure, proxy configuration and reconnection handling before the data shape is fixed |
| Removing `staleTime` altogether | trades one problem for repeated fetches on every navigation |
| Hiding refreshes entirely | the user loses the ability to tell whether a page is current |

## 8. Decisions needed

1. Is “fresh when I look” enough for the inbox, or must it update in front of a
   teacher who is staring at it?
2. If it updates in front of them, is a banner acceptable, or should rows
   appear silently?
3. Will the API stay a single process for the near future? This decides
   whether server-sent events are cheap or need infrastructure.
4. May the rail count lag by a minute, or should it be the most live element?
5. Do action pages need a visible “last updated” marker and a refresh control,
   or should refreshing stay invisible?

The recommendation is the staged approach in section 5: fix the data shape,
enable focus refresh, add targeted visible-only intervals, and reassess
server-sent events against measured needs rather than in advance.
