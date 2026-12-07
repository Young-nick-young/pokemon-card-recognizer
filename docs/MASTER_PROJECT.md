# Pokémon Inventory Scanner — Master Project / Source of Truth

**Accepted checkpoint:** 7 December 2026 (Bahrain). **Status:** operational; explicit remaining verification gaps below.
**Purpose:** one canonical working reference across all project chats. Supersedes historical instructions where they disagree with current accepted production. Preserve historical evidence, not multiple competing baselines.

## 1. How to use this source
- Use one MASTER PROJECT control-centre chat and separate dedicated SET — <set name> chats inside the Pokémon Inventory Scanner project. The master chat is for status, selecting work, approvals/decisions and closure summaries; detailed implementation, code, logs and tests belong in the dedicated set chat. This replaces the earlier single-conversation-only recommendation.
- Canonical source: this same docs/MASTER_PROJECT.md file on branch baseline/2026-12-07-delta-reign. Always fetch its latest branch version via GitHub before starting/resuming work; do not rely on a copied chat summary, cached file, or historical commit alone. If inaccessible, disclose the blocker and do not guess production state.
- Start command: "Add <set name>" or "I am adding <set name>". In the master chat, identify the scope, check whether the set already exists or has unfinished work, and provide a short launch message for a new dedicated chat within the same project. The user creates/branches the chat; the assistant cannot silently create or switch conversations. Alternatively the user can type the same command directly into a new project chat and start there immediately. Use the actual set name, never treat the literal placeholder as a set.
- In a set chat, work on that set only; preserve all other production sets. Verify live configuration, read the latest mandatory V2 documentation, start discovery and proceed through safe staging without repeated approvals. Stop for explicit production promotion approval, necessary user deployment actions, unresolved safety gates or physical testing. Do not introduce paid services, keys or unrelated architecture changes.
- Closure: only classify a set as fully accepted after required release checks and user-confirmed live behavior; record any residual or incomplete tests honestly and use operational/pending status as applicable. In the dedicated chat, update this canonical master file using the latest blob SHA (refresh/reconcile any conflicting change); update affected production checkpoint, set register/counts, evidence, decisions and open items. Never rewrite unrelated accepted history. Read back the commit to verify the update. Keep documentation changes off runtime main to avoid unnecessary Render rebuilds.
- Handover: return a concise completion report with set identity/counts, deployment checkpoints, inventory destination, tests passed, exceptions, and canonical master update link/commit. User returns to the master chat if desired; it reloads the updated GitHub source and can summarize status. No copying the full set transcript or maintaining separate master documents. If the GitHub write is blocked, provide a clearly marked pending handover instead of claiming the master updated.
- The master source must stay current for the next set even if the user never revisits the master chat. All work remains within the same project; older set chats are historical evidence, not authoritative instructions.
- Priority: live production configuration > current GitHub main > live Sheets/Apps Script > accepted test evidence > old chats. Surface conflicts and their impact; do not silently reconcile or infer a PASS.
- Status labels: VERIFIED LIVE; VERIFIED SOURCE; ACCEPTED TEST EVIDENCE; PROPOSED/OPEN. A green staging CI is not a live production write test.
- Scope: free and lawful sources/services only, standard-sized English cards, no jumbo, no paid APIs/hosting, no device key. No unauthorized scraping. User prefers complete copy/paste replacement scripts, minimal manual steps, visible progress, and controlled change/rollback. Do not use ChatGPT Work for this project unless user changes that preference.
- No existing inventory reset, destructive rebuild, migration, broad merge, or production deployment without approval. Use one controlled change at a time. Keep working special-set behavior.

## 2. Production infrastructure — current accepted reference
| Component | Current checkpoint | Evidence |
|---|---|---|
| Frontend | https://young-nick-young.github.io/pokemon-card-scanner/ ; Young-nick-young/pokemon-card-scanner main at 9bc9e16b12948bef6055e0aee990d017d0e415f8 | Source verified; user phone acceptance |
| PWA cache | tcg-scanner-v24-dlr | Current source |
| Recognizer | Young-nick-young/pokemon-card-recognizer main at 89c7e7d8e8dbfff2a7510dea3d547a1ac1c52632 | Source/live deploy |
| Render | pokemon-card-recognizer, My Workspace, service srv-da9tpa1srm7s73dapk10, free, Oregon, 1 instance, main auto-deploy on commit | Live service config |
| Render build | pip install -r requirements.txt && python build_schema_v1_libraries.py | Live config; resolves October uncertainty |
| Render start | uvicorn main:app --host 0.0.0.0 --port $PORT | Live config |
| Render live | dep-dcb46h8ae00c73emic30, above recognizer commit | Live deployment |
| Shared Apps Script | v16, existing deployment URL unchanged, 7 Dec 2026 | User deployment screenshot + live read API |
| DRI Apps Script | separate deployment; current version not independently confirmed (historical v9 superseded/uncertain) | Frontend URL verified |
| Mega inventory | Pokémon Inventory - Mega Evolution | Live workbook metadata |
| DRI inventory | Pokémon Card Inventory | Live workbook metadata |
| Staging | private pokemon-scanner-rg2-test; isolated branches/workbooks | Historical accepted staging; never production |

Repositories: https://github.com/Young-nick-young/pokemon-card-scanner and https://github.com/Young-nick-young/pokemon-card-recognizer
Render: https://dashboard.render.com/web/srv-da9tpa1srm7s73dapk10
Mega workbook: https://docs.google.com/spreadsheets/d/1EsYzX-JqWqzksqaOBrvn6xu6RnIzWhqNJhcW2UQAKsE/edit
DRI workbook: https://docs.google.com/spreadsheets/d/1Fkgs9gtgrpeeyPkaIWOKHgPnv3Zyxryq288o7cWsVvY/edit
Shared and DRI script endpoints are defined in current frontend js/sets/*.js. Use existing deployments, not a new URL.

## 3. Set register (11 sets, 1,673 catalogue identities)
All listed sets are registered in live catalogue tests (11/11), current frontend and shared builder. Counts describe distinct card identities, not physical printings or cards owned. Last live shared read suite 10/10; DRI separate read/write API not covered.

| Set / code | setId | Cards | Live tab | Numeric gid | Rows | Qty / ID |
|---|---|---:|---|---:|---|---|
| Destined Rivals / DRI | destined-rivals | 244 | Destined Rivals (separate workbook) | 0 | 13–256 | F:I / Q |
| Mega Evolution Promos / MEP | mega-evolution-promos | 118 | ME: Promo | 2129390169 | 13–130 | custom 69-col / AO |
| Mega Evolution / MEG | mega-evolution | 188 | ME:1 | 790865927 | 13–200 | F:I / Q |
| Phantasmal Flames / PFL | phantasmal-flames | 130 | ME:2 | 283373234 | 13–142 | F:I / Q |
| Ascended Heroes / ASC | ascended-heroes | 295 | ME2.5 | 1126823581 | 13–307 | G:K / T |
| Perfect Order / POR | perfect-order | 124 | ME:3 | 568158894 | 13–136 | F:I / Q |
| Chaos Rising / CRI | chaos-rising | 122 | ME:4 | 2090388439 | 13–134 | F:I / Q |
| Pitch Black / PBL | pitch-black | 120 | ME:5 | 2025224166 | 13–132 | F:I / Q |
| Delta Reign / DLR | delta-reign | 141 | ME:6 | 1879649773 | 13–153 | F:I / Q |
| 30th Celebration / 30C | 30th-celebration | 161 | 30 C | 1786505309 | 13–173 | F:I / Q |
| 30th Classic Collection / 30CC | 30th-c | 30 | 30 CC | 202638074 | 13–42 | F:I / Q |

Mega Evolutions dashboard gid 2129390168, raw ASC_ascended-heroes gid 2012776070, hidden MEP Transaction Ledger gid 237150981. DRI raw DRI_destined-rivals gid 290670449. These are not extra inventory sets; preserve them. Standard layouts use header row 12, start row 13, 12 frozen rows, B number, C name, F normal, G reverse, H holo, I other, Q legacy ID; standard generated V2 plan defines dimensions, formulas and summary boxes. Unavailable quantity cells blank; allowed cells initialized zero only for new empty inventory. Never reinitialize quantities on existing sets.

### Set-specific accepted work and exceptions
- DRI: first set, migrated to shared Schema v1 engine/builder; separate workbook and deployment deliberately retained. Historical Stage B equivalence: 244 cards, 121865 descriptors, exact array/keypoint/recognition parity. Legacy unavailable-cell enforcement and current separate Apps Script revision need review; prior variant authority gaps not erased by public-package updates.
- ASC: first mature scanner baseline; recognition modern, frontend inventory deliberately legacy (row/variant/change/transactionId; blank setId on shared API). Five columns G–K: normal, energy/plain reverse, special reverse, holo, other. Source tab supplies image and pattern information. Do not force into generic F:I/Q. v16 corrected read/write destination and replaced document lock with script lock; legacy Add/Undo validation remains a targeted follow-up.
- POR: shared reference pattern and accepted physical Add/Undo; 124 identities / 229 choices in 6 Dec update. CRI and PBL adopted selectively, not wholesale RG2 merges. Historical libraries CRI 61040, PBL 60043 descriptors; PBL-001 Normal F13 0→1→0 accepted.
- MEG/PFL: standard set packages, accepted production; MEG base and MEP distinct. 6 Dec combined variant update supersedes earlier rarity-derived choices.
- 30C/30CC: distinct sets (161 vs 30). 30CC holo-only acceptance and Add/Undo evidence from earlier work; do not confuse IDs or tabs.
- MEP: living append-only set. 118 identities (1–117, 131; do not fill gaps speculatively), 147 approved printings, 23 variant categories. Four recognition-only identities in accepted 6 Dec evidence. Numeric gid and ledger identity checks; ledger formulas/notes reflect approved printing IDs. Existing quantities and ledger history immutable except through approved transactions. Read endpoint mepPreview (not cards); write endpoint changeQuantity, script release enabled per user test, no device key. Never rerun initialization; future promo updates require new card/printing review, append-only identities/rows, preserved history and equivalent tests.
- DLR: first complete V2 end-to-end onboarding. 141 cards/233 choices (85 normal,87 reverse,58 holo,3 other); 70552 descriptors, 36835658 serialized bytes. Magmortar 021 and Kommo-o 075 verified deck non-holos retained in addition to holo/reverse. User confirmed scanner + Add/Undo operational and existing-set working after repair. Live duplicate replay not independently evidenced.

## 4. Architecture and authority
Set selector → frontend registry/schema loader → camera → FastAPI recognizer → shared SIFT/OpenCV engine → selected-set library → card identity → per-card printing choices → canonical inventory request (except ASC legacy) → Apps Script validation/lock/transaction → exact Sheets quantity cell → response/Undo. Keep one active recognition library at a time; unload previous on switching. Shared library builder reads schema_v1_builds.json and rebuilds all 11 on a Render build. New standard set = package + evidence + plan + generated integration, not another shared-engine rewrite.
Current tools: tools/onboard_set.py, tools/create_set.py, schema_v1_library_builder.py, build_schema_v1_libraries.py, tools/NEW_SET_ONBOARDING.md. Public package is display authority only where reviewed inventory projection matches actual permitted cells. Do not equate generic recognition variants, rarity, or catalogue listings with inventory availability. UI filtering does not by itself prove backend enforcement. Preserve exact variant key mapping (older standard manifests use reverse, DLR uses reverse-holo; ASC custom; MEP printing-specific).
Historical architecture evolution: Aug first DRI; early Sep stable v12 frontend/ASC reference; Sep RG2 tooling adoption e62efd1eb101e2f48c39aaa5784be123c1ffadd4 and selective POR/CRI/PBL; DRI modernization; Oct locked Master Baseline and offline production validator Stages 1A/B/C + mock adapter 2A and authority review; Nov additions, technology audit, MEP living set; 6 Dec combined per-card variants + mandatory V2; 7 Dec DLR and renamed-tab repair. Historic commits are rollback/evidence only, not current production instructions.

## 5. Mandatory new set onboarding (V2 + accepted clarifications)
One set at a time. Each gate must produce evidence and stop on failure. Do not ask for repetitive approvals on read-only discovery; separate explicit production approval after staging.
1. Discovery: exact set name, stable setId, display/official code, language, printed denominator, collector list, identities/names/rarity, source links, reference images, standard vs special/living design.
2. Printing review: at least two reliable public/free source hosts; card-specific evidence for every category, including confirmed/not-listed/deferred decisions. Collectr is reconciliation reference, not final authority. Include independently verified standard English deck/stamped/product exclusives; exclude jumbo/unverified. Resolve distinct printing modeling before collapsing to Other; defer ambiguity. Do not derive availability from rarity.
3. Generate isolated V2 candidate with tools/onboard_set.py and reviewed variant_evidence.json; do not rerun scaffold over existing set files. Validate canonical IDs, collector sequence, unique identities/images, inventory metadata, public projection, deterministic plan, correct mapping.
4. Build/validate shared recognition library, decoded image uniqueness/failures, descriptor count/serialized size, load/unload, selected-set routing, full existing build regression. Preserve exact generated release files and allowlisted diffs; no new services.
5. Prepare isolated Sheet; actual native read-back including workbook ID, numeric gid, current title, frozen rows, header, logo reserve, widths/heights, summary ranges/formulas, row values/IDs and enabled cells. Compare against plan. Reject wrong destinations; never use staging gid for production writes.
6. Verify generated frontend adapter/selector, every allowed Add/Undo request pair and excluded choices. Simulated requests do not prove real writes. Verify production destination plan separately from staging. Prepare rollback checkpoint, request explicit approval; stop until granted.
7. Controlled promotion: create/copy only new tab, verify actual production read-back; register configuration/router using existing Apps Script deployment and correct API, preserve special cases; promote recognizer release after full regression, check live Render commit; verify all live catalogues and applicable inventory reads (shared legacy ASC, MEP mepPreview, separate DRI); publish minimal frontend changes and cache bump only once dependencies work. No unsafe direct merge.
8. Live acceptance: verify physical recognition, exact displayed choices, Add then Undo returning exact initial quantity, repeat same transaction ID to confirm duplicate protection, invalid variant rejection, representative existing set regression. Record exact coverage, not blanket claims. Check actual Pages/client release. If failing, stop and use rollback as appropriate.
9. Update this master source with date, set status, counts, tab gid/title, current commits/deploy/version, validation links, exceptions, open follow-up. Historical artifacts remain archived; no new parallel master notes.

### Typical user involvement
Approve a verified candidate; paste a complete Apps Script replacement and deploy existing URL if direct access unavailable; test representative cards/Add/Undo on phone; confirm results. Assistant handles source review, isolated code, validation, release diff, permitted deployment and documentation, not repetitive manual editing.

## 6. Free/legal technology audit decisions
Historical recommendations, not claims of implementation.
ADOPT: explicit card→printing→listing→inventory modeling, TCGCSV, TCGdex metadata as secondary, SixByFive exporter where allowed, reviewed evidence and regression corpus, concurrency/access-control hardening. Official Pokémon/Collectr/Pokémon TCG Data and reputable sources for reconciliation. SixByFive reference https://dev.sixbyfive.com/tools/tcgplayer-exporter ; Collectr MEP reference https://app.getcollectr.com/sets/category/3/mega-evolution-promos?cardType=cards&groupId=24451 . Check current terms and image rights; free access not blanket license.
INVESTIGATE: TCGdex printing coverage, OCR + SIFT/embedding hybrid benchmarks, Scrydex free/legal benchmark only, Supabase feasibility (no migration authorized).
DEFER: on-device recognition, vector DB, database migration, paid services, changing existing working recognition without comparative evidence.
REJECT: direct restricted TCGplayer/Cardmarket API access without authorization, OCR-only replacement, automatic unreviewed production merges, rarity-only variant assumptions, forcing special sets into standard schema.
Keep current SIFT until evidence supports improvement. Cold-start historical ~22 s; warm ~0.5–1.1 s (historical, not current benchmark).

## 7. Open work, ranked by impact (not an active deployment plan)
P1 — protect data and future releases:
- Rename-resistant numeric sheet-ID resolution and central destination registry; use numeric gid+workbook+header/card identity checks. Current v16 mapping works; old names remain in 9 manifests (ASC, MEP, 7 standard sets), some direct legacy maintenance functions may still use old names. Fix through separate controlled review, not blind rename. Verify exact mappings for all writes.
- Extend live validator coverage to separate DRI deployment and all relevant existing read/write paths; DLR and MEP live duplicate replay remain unverified. ASC legacy row/blank/transaction scope and no-key authorization risk need review. User rejects device key; evaluate compatible safeguards without introducing it. Do not claim idempotency is authentication.
- Preserve actual Apps Script v16 source snapshot and deployment details; currently user-provided scripts/screenshots + live read evidence, not independently exported complete deployed source.
P2 — consistency and scalability:
- Reconcile stale manifests/configs and variant-key aliases without changing stable identities. Update machine-readable baseline for all 11; older validator baseline may still be 5-set historical scope; verify before using as global gate.
- Selective/incremental recognition builds rather than rebuilding every set each deployment; protect one active library and existing free hosting.
- Verify distinct special printings vs generic Other, deferred printings, MEP future additions and prior per-card variant enforcement; controlled audits only.
- GitHub Actions deprecated Node20 actions; update and test separately.
P3 — later: pricing utility consolidation, cold-start profiling, benchmark hybrid recognition / on-device feasibility; no paid services or architecture rewrite.
No confirmed current critical outage; current user accepted operational release does not certify every card or transaction path. No new set actively in progress as of this checkpoint.

## 7A. Pre-Expansion Foundation Upgrade — tracked checklist

Created 7 December 2026 at user's request. Each item is individually tracked; unchecked means not accepted as completed, not necessarily that no prior work exists. Plan/audit/staging only until explicit production approval. This checklist is maintained in this same canonical document; each check requires evidence, date, accepted commit/deployment where applicable, and remaining exceptions. Keep all 11 operational sets, 1,673 catalogue identities, quantities, existing transaction history and free infrastructure. Do not use a device key. No set onboarding is started by this checklist.

### Required before expanding into Scarlet & Violet (unless explicitly deferred with evidence and user approval)
- [ ] F01 — Full read-only production audit and rollback checkpoint: current frontend, recognizer, Render, workbooks, all Apps Script routes; reconcile counts and capture evidence.
- [ ] F02 — Back up actual deployed shared Apps Script v16 and separate DRI source/version; establish versioned, redacted source and rollback procedure.
- [ ] F03 — Central multi-block destination registry: workbook ID, numeric sheet ID, stable set ID, layout, row/printing mapping; agree Scarlet & Violet workbook organization without moving DRI unnecessarily.
- [ ] F04 — Rename-resistant sheet routing: resolve by numeric ID; verify workbook, layout, card and printing destination; fail closed; test actual rename and wrong-target rejection in staging.
- [ ] F05 — Reconcile stale manifest/config titles and variant-key aliases, retain stable identities and backward compatibility.
- [ ] F09 — Inventory write protection: exact destination identity and per-printing eligibility, whole-number quantities, no negatives, scoped idempotency/duplicate replay, locking/concurrency, safe Undo and wrong-target rejection. Assess no-key access-control limitations separately; do not equate idempotency with authentication.
- [ ] F10 — Comprehensive production validator: all 11 sets including separate DRI and special ASC/MEP routes; read-only default, staged mutation/negative tests and separately approved live round-trip tests; automatically register future sets.
- [ ] F11 — Recognition build scalability assessment: measure full builds and resource usage; implement selective rebuild only if reliable artifact persistence/cache, input fingerprints and regression evidence justify it on existing free hosting; otherwise document explicit deferral.
- [ ] F12 — GitHub Actions dependency maintenance: verify compatible versions and successful isolated CI.
- [ ] F13 — Onboarding v3: integrate accepted foundations, regression suite, documentation and closure checklist into reusable tooling; retain special printing gates as requirements for the deferred Scarlet & Violet implementation, not as completed capabilities; do not label proposal implemented.
- [ ] F14 — Controlled release, only with explicit approval: exact allowlisted changes, complete existing-set regression, preserve all quantities/history, live acceptance, rollback readiness, and current master update/read-back.

### F01 audit evidence — 7 December 2026 (IN PROGRESS)

Read-only audit initiated with user authorization. Current accepted rollback identifiers independently rechecked: recognizer main 89c7e7d8e8dbfff2a7510dea3d547a1ac1c52632; frontend main 9bc9e16b12948bef6055e0aee990d017d0e415f8; PWA tcg-scanner-v24-dlr; Render live dep-dcb46h8ae00c73emic30, free instance, main commit auto-deploy. Current build command installs requirements and invokes build_schema_v1_libraries.py; shared source iterates all registered sets, Render build cache profile no-cache. Apps Script v16 checkpoint remains accepted from prior user deployment evidence; exact deployed source rollback backup is F02, not yet verified.

- Both live workbook metadata reads confirm all 11 intended inventory tab names, numeric gids and 12 frozen rows. All 1,673 expected Card IDs were read directly from the configured ID columns: 11/11 exact expected ordered sequences (including MEP's intentional 117→131 gap), no missing/duplicate IDs and no additional nonblank IDs in the next two rows of each checked range. This verifies identity ranges, not exhaustive whole-sheet/quantity/printing correctness.
- Current frontend index registers all 11 sets; shared builder registry totals 1,673 identities. Current recognizer source exposes all 11 package routes and uses a single active-set loader/unloader. Nine manifest inventory titles differ from actual tabs; DRI and DLR titles match. Confirms F03–F05, not a demonstrated current Mega Evolution outage. Standard manifest quantity column keys include reverse for all nine standard layouts; explicit printing metadata/request keys may use reverse-holo. Preserve compatibility rather than blindly renaming.
- Isolated audit-only branch audit/pre-expansion-f01: workflow .github/workflows/pre-expansion-f01-audit.yml. No main/runtime changes or inventory writes. First run https://github.com/Young-nick-young/pokemon-card-recognizer/actions/runs/47765668778 confirmed 11/11 live catalogue counts and unique IDs, 10/10 shared inventory read counts and exact catalogue identity order; separate DRI inventory response could not be parsed as plain JSON.
- Inspected actual current frontend js/schema-v1-inventory-loader.js and js/inventory.js: legacy reader uses callback=receiveCards and cache bust, DRI has no explicit setId flag. Retested actual JSONP request using strict parsing (no evaluation), run https://github.com/Young-nick-young/pokemon-card-recognizer/actions/runs/47765880139 ; again 11/11 catalogues and 10/10 shared inventory routes passed, with all 1,429 shared inventory IDs in exact order. DRI returned HTML instead of JSON/JSONP from independent CI. No response body or quantities were logged. Possible deployment/access/authentication issue; exact cause unverified. DRI workbook itself has 244 correct identities, so do not declare inventory loss or force migration.
- F01 remains unchecked: DRI live inventory route coverage is open. Next necessary check: select Destined Rivals in user's normal scanner/browser session and confirm inventory connection/owned quantities load (read-only; do not Add/Undo during F01). If connected, record user-session evidence and investigate external CI access difference; if disconnected, inspect existing DRI Apps Script deployment/access/URL and source with user. Do not bypass authentication or alter deployment settings without approval. Full source backup remains F02.
- No quantity modifications, production deployments, service changes, set onboarding or special variant UI changes. F06–F08 remain deferred to Scarlet & Violet.

### Deferred to Scarlet & Violet implementation (user decision, 7 December 2026)

The user approves the illustrative separate Poké Ball / Master Ball scanner choices as a design direction, but explicitly defers implementation to Scarlet & Violet Apps Script and its associated scanner/inventory integration. Do not modify Mega Evolution layouts, special-pattern UI, or scanner variant behavior for this purpose during the foundation upgrade. Preserve the shared interfaces and avoid architectural decisions that would preclude independent printing quantities. F06–F08 remain unchecked and are required before accepting an applicable Scarlet & Violet set, not before completing the current foundation work. Use one reusable Scarlet & Violet implementation rather than bespoke code per set; any necessary shared frontend adaptation must be backward-compatible and separately validated.

- [ ] F06 — Flexible printing data model: per-card verified printing IDs, independent quantities, standard and special layouts, append-only living promos. Reuse ASC dynamic variant approach where appropriate, not its single shared special-reverse quantity for multiple coexisting finishes.
- [ ] F07 — Spreadsheet presentation: user-requested ASC-style color-coded Special Pattern dropdown/chips; design and validate multiple coexisting variants without overwriting classification or combining counts. Dropdown is a view/selector, not sole inventory authority. Show each verified printing's independent quantity via suitable layout; preserve existing ASC layout unless separately approved.
- [ ] F08 — Scanner variant UI: display exact eligible printing labels from verified per-card metadata, e.g. Poké Ball Reverse Holo and Master Ball Reverse Holo as separate choices when both exist. User selects finish after card identity recognition; do not claim automatic finish detection without separately validated evidence. Reject absent/ambiguous printing choices; no generic Other fallback for an unknown variant.

### Separate deferred improvements (not a prerequisite unless audit uncovers a blocker)
- [ ] L01 — Pricing utility consolidation.
- [ ] L02 — Living promo discovery/update automation with reviewed append-only promotion.
- [ ] L03 — Cold-start/warm scanning benchmark and evidence-led performance improvements.
- [ ] L04 — OCR/hybrid/image-embedding recognition evaluation; no replacement without evidence.
- [ ] L05 — On-device feasibility research; retain current working recognition unless justified.

### User-facing printing behavior (design requirement, not implemented)
ASC's current frontend consumes card.variants dynamically, while its existing sheet uses a Special Pattern classification and one Special Reverse quantity column. An ASC-style dropdown is useful for appearance, not sufficient to track several versions of the same card independently. For new flexible sets, the approved per-card printing registry supplies each exact printing ID, label and inventory destination. Dropdown selection may filter/edit the selected printing quantity, but must never change which physical printings are allowed or transfer a shared quantity from one variant to another. Illustrative options: Normal, Reverse Holo, Poké Ball Reverse Holo, Master Ball Reverse Holo (only when independently verified for that card). Scanner exposes the same eligible labels and writes/undoes only the chosen printing's quantity. Preserve manual selection unless robust finish recognition is separately demonstrated. Validate multiple printings of one identity, single-printing cards, no-printing cases, unsupported requests, separate Add/Undo and duplicate protection. Do not assume these illustrative options exist for every Black Bolt/White Flare card.

## 8. Evidence map and change log
- Original locked 5 Oct Master Baseline v1 and 6 Dec addendum retained in project files. They document historical states; current section 2–3 supersedes old commit, counts and titles.
- 6 Dec accepted variant update recognizer 76846eded5cd0a2e951d813768b17717d3a2aa70: combined 965 identities/1642 choices across DRI, CRI, PBL, MEG, PFL, 30C; 109 cells enabled; POR separate 124/229, 6 enabled; existing quantities retained. V2 adopted 4890085dba81cefd7cbcc9e991a8d143b6d44c3c, CI https://github.com/Young-nick-young/pokemon-card-recognizer/actions/runs/47646916380 .
- 7 Dec DLR full shared regression https://github.com/Young-nick-young/pokemon-card-recognizer/actions/runs/47755355880 ; live API v16 https://github.com/Young-nick-young/pokemon-card-recognizer/actions/runs/47760099976 (11 catalogues, 10 inventory reads, DLR 141/233). Prior smoke failures: response shape assumption then confirmed renamed titles, wrong MEP read command; repaired in v16. Full DLR baseline detail: docs/MASTER_BASELINE_ADDENDUM_2026-12-07.md on this branch. Onboarding specification: tools/NEW_SET_ONBOARDING.md on this branch.
- Source consolidation covered available project conversations on initial scanner/ASC, DRI modernization, RG2, POR/CRI/PBL, validator and Master Baseline, 30th sets, Mega/PFL/MEP, tech audit, V2, DLR and tab repair. Chat retrieval is selective, not exhaustive full transcript access; historical detail not retrieved is not invented. Verified live metadata and main registry/manifests plus accepted tests are stronger than older summaries. No runtime modification for this consolidation.
- Canonical documentation branch baseline/2026-12-07-delta-reign; keep docs separate to avoid auto-deploy. Main remains the runtime source, not this docs branch. Maintain this file as the single operating reference; do not create a new competing master per set.
