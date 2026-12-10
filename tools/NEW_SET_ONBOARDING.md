# New Set Onboarding — v2 generation with mandatory v3 foundation gate

This is the single entrypoint for adding or regression-checking a modern standard-layout Schema v1 set. The accepted production architecture is unchanged. No paid APIs, new services, device keys, or deployment actions are introduced.

## Required discovery and review

Before scaffolding a new set, review its English standard-size catalogue using at least two reliable public/free sources. Reconcile collector numbers, names, count, identities and reference images. Exclude jumbo cards. Review all four inventory categories for every card: Normal, Reverse Holo, Holo, Other. Research standard booster printings and non-holo deck versions, stamped promos, Prize Packs, retailer and regional exclusives, where relevant. Other groups distinct special printings; ordinary non-holo deck editions go in Normal, ordinary reverse holos in Reverse Holo.

Use official sources and reputable secondary catalogues or public exporters where available. Respect terms of use, image rights, access rules and rate limits; do not assume that free access confers a license. Never infer physical availability from rarity alone. A rare/ex card can have a verified Other version. Unverified or future editions are deferred, not enabled.

### Reviewed evidence input (mandatory)

Create a `variant_evidence.json` review alongside the normalized definition. Its structure is:

- `evidenceVersion: 1`, `setId`, `reviewedOn` (ISO date), `reviewer`, `scope: "english-standard-size"`.
- `catalogueSources`: at least two distinct source hosts, each with `url` (HTTPS), `locator` (specific checklist/record location), `access: "public-free"`.
- `cards`: one exact record per canonical card ID, each with `cardId`, `number` (full printed collector display), `name`, `language: "en"`, `size: "standard"`, and `variants` containing exactly the keys `normal`, `reverse-holo`, `holo`, `other`.
- Each variant decision has `status` ("confirmed", "not-listed", or "deferred"), `note` explaining the result, and `sources` with the source structure above. Confirmed and not-listed require source evidence. Deferred requires a reason and may have sources. Not-listed means not found in the reviewed sources, not proof of permanent nonexistence.

Every definition card must explicitly supply `inventory_variants` in standard category order, exactly the confirmed choices. Do not provide rarity-default rules as evidence. Omit recognition `variants` to derive its mirror automatically, or provide the same reviewed list. The generator copies the reviewed evidence into the candidate, checks it before writing, and refuses missing or contradictory evidence.

The validator enforces evidence structure, coverage and consistency. It cannot authenticate claims on remote sites, verify legal rights, or establish an exhaustive printing catalogue. Human/agent source review and accurate read-back remain required. Review and disclose deferred entries before approving release.

### Collecting scope and independent reconciliation (approved 7 December 2026)

Collectr is a useful reference, not the exclusive catalogue authority. Include all independently verified English standard-sized printings, including deck-exclusive non-holos, stamped promos and product-exclusive versions. Exclude jumbo and unverified printings. Corroborate additional printings with independent sources, record disagreements at exact card/printing level, and do not enable speculative choices. If two distinct printings cannot be tracked separately in the standard layout, require an explicit reviewed modeling decision instead of silently grouping them. Apply retrospective review of accepted sets only through a separate controlled audit.

## New-set candidate

Run in an isolated recognizer branch/worktree (not production main):

```bash
python tools/onboard_set.py \
  --definition path/to/set_definition.json \
  --variant-evidence path/to/variant_evidence.json \
  --frontend-root /path/to/frontend-candidate \
  --apps-script-root /path/to/apps-script-candidate
```

If no integration roots are supplied, generated frontend and Apps Script artifacts remain in the isolated generated tree. This is staging only; promotion is blocked. Do not rerun the scaffold over existing files. The generated package includes explicit inventory metadata, a mirrored recognition variant list, the reviewed evidence, and deterministic Inventory Sheet Plan v2. The public projection reads the explicit inventory metadata, not generic recognition availability.

## Finish and validate the candidate

After generating the candidate, create/render the new inventory tab with the existing Sheet automation, register the candidate Apps Script route using existing shared architecture, and obtain a fresh actual Google Sheet read-back. Do not create a new service or deployment just for validation. Ensure the workbook and tab are the intended destination.

```bash
python tools/onboard_set.py \
  --set new-set-id \
  --frontend-root /path/to/frontend-candidate \
  --apps-script-root /path/to/apps-script-candidate \
  --build-library \
  --sheet-snapshot /path/to/google-sheet-readback.json
```

The snapshot must be captured from the actual new inventory tab, not copied from the generated plan. Include `source: "live-readback"`, `spreadsheetId`, `sheetName`, numeric `sheetId`, `capturedAt` (ISO datetime with timezone), frozen rows, logo reserve, headers, column widths, row heights, summary boxes and the actual rows/values. Include literal quantity values, formulas, collector number, names, rarity, card type and compatibility IDs. New-set quantity cells are 0 only for confirmed variants and otherwise blank. This validation must never reset an existing collection; snapshot validation is for new empty staging tabs, not inventory migration.

## Mandatory release gates

1. Full reviewed printing evidence for every identity and every category (including deferred decisions).
2. Schema v1 identity/package validation; exact inventory IDs, names, row order and F:I variant-column keys. The explicit inventory metadata, recognition mirror, actual public package and deterministic plan must agree per card.
3. Shared recognition library build and existing serialized library validation.
4. Frontend candidate and Apps Script configuration validation using existing tools.
5. Execute the actual candidate frontend schema adapter, selector, and canonical inventory request contract against the real public projection: each allowed Add/Undo pair must resolve to its exact set/card/variant; every excluded choice must be rejected. Node is required. These are offline request tests, not live inventory writes.
6. Actual Sheet read-back must match workbook ID from candidate configuration, exact tab title, captured tab ID, plan, literal quantity cells, identities and formulas.

If any required evidence is missing, the tool blocks promotion; invalid evidence or disagreement fails validation. Exit codes: 0 = all pre-release gates passed, 1 = validation/runtime failure, 2 = invalid CLI configuration, 3 = missing required promotion evidence.

Existing accepted sets without v2 evidence can still be regression-checked, e.g. `python tools/onboard_set.py --set perfect-order`; this does not overwrite them and cannot produce a promotion PASS. No retroactive migration is implied.

## Special and living sets

The standard scaffold supports English standard-size contiguous identities and the existing four-category F:I/Q layout. A genuinely different set (e.g. Ascended Heroes-style variants, lettered identities or living Mega Evolution Promos) requires a reviewed custom design with equivalent evidence and compatibility gates; do not force it into the standard scaffold. Living sets are append-only: keep existing canonical IDs, collector identity, row destinations and quantities fixed; validate each addition and prohibit destructive rewrites. Exclude jumbo and unresolved printings. This standard tool deliberately blocks nonstandard layouts rather than claiming to implement their custom append-only flows.

## Renamed-tab compatibility and release regression (mandatory operational gate)

Before promotion, resolve the actual production workbook and numeric tab ID, confirm the current title, header schema, collector sequence and exact card-ID/quantity destination, and verify the same identity after deployment. A staging tab ID never authorizes a production write. Do not assume tab titles are permanent or rewrite inventory to repair routing. For standard sets, verify current route mappings; use the appropriate custom read API for special sets (MEP uses mepPreview; ASC uses explicit ascended-heroes setId). Verify all applicable existing live read routes as well as the new one. Separately test representative Add/Undo and duplicate replay with exact quantity round-trip and record actual coverage; do not treat offline request tests as live write proof. Preserve MEP ledger, ASC raw source and nonstandard layouts. Numeric-ID-first runtime routing is deployed for the eight standard shared sets and ASC; MEP retains its custom contract. DRI remains separate and is not covered by the shared write protection.

## Production promotion and acceptance

Separate explicit approval is required after the pre-release gate passes. Recheck the candidate commit, current production baseline and rollback point; deploy through the existing services only. Verify live catalogue, scanner choices, representative physical/manual recognition, Add/Undo and exact destination quantity round-trip; record the accepted commit, set, counts, validation evidence, remaining exceptions and date in the Master Baseline. These post-release steps cannot be certified by offline pre-release tests.

The onboarding tool never deploys Render, Apps Script, production Sheets or frontend. A PASS is a necessary release condition, not an automatic deployment. Direct GitHub writes outside this workflow are not technically prevented by this tool; use the agreed approval procedure.


## V3 foundation companion — accepted standard-layout tooling, 9 December 2026

For all future standard-layout sets, retain the existing v2 discovery/evidence/scaffold stages. In the isolated candidate, use the accepted V21/v33 shared runtime as the reference, not historical v16 templates alone. The v2 generator does not automatically integrate the hardened registry or journal.

- Capture the actual workbook and numeric tab ID; extend the reviewed InventoryDestinations registry and ScannerAPI route. Verify the actual production destination separately at cutover, including distinct dashboard, raw-source and journal gids.
- Regenerate the reviewed F10 eligibility entry from exact catalogue bytes and per-card inventory metadata; pin the catalogue Git blob and physical-column masks. No new legacy-zero exceptions.
- Register the new standard set in the F09 frontend protocol; retain canonical identity, durable transaction ID and linked Undo. For a new block, review the destination registry and journal scope before enabling writes; do not route it to the Mega Evolution workbook by default.
- Bring the exact tested `tools/foundation_onboarding_gate.py` from the canonical branch into the isolated recognizer candidate. After creating the candidate and actual new-tab snapshot, run:

```bash
python tools/foundation_onboarding_gate.py --set new-set-id \
  --frontend-root /path/to/frontend-candidate \
  --apps-script-root /path/to/apps-script-candidate \
  --sheet-snapshot /path/to/google-sheet-readback.json
```

The companion checks actual source literals for numeric destination/layout/identity, catalogue blob and eligibility masks, F09 set registration and router presence. It then runs the unchanged v2 gate (including build, evidence, actual adapter requests and native snapshot validation), followed by the shared offline catalogue validator on the candidate registry. It blocks on missing/disagreeing input or failed subprocesses. Keep candidate roots explicit; never run the new-tab scaffold on an existing collection. The companion does not deploy, independently authenticate a snapshot, execute real Apps Script or verify a route simply from its presence in source. Its source parser targets the currently accepted standard registry format and deliberately blocks special layouts; revise/review it when introducing a new block format.

Before approval, run the staged numeric rename/wrong-target fixture and transaction suite on the actual new configuration: eligibility, replay, conflicting payload, Undo linkage, repeat Undo, unavailable variant, lock and ambiguous-response handling; verify existing set routes and unchanged quantities. Record native readback and exact release allowlist, rollback versions and workbook backup. No live mutation tests without approved scope. At cutover preserve the same deployment URL, journal history, no-device-key decision and free services. Verify public catalogues, deployed asset hashes and all applicable read routes; physically test the new set's representative Add/Undo with exact journal and quantity readback, plus changed existing paths. Document actual coverage of replay/rejection/crash tests; never claim those passed live from mock evidence. Stop on ambiguous transaction and reconcile its exact ID with the journal; no blanket storage clearing or automatic retry with a new ID. The historical v31 incident-specific recovery is superseded by the accepted V21/v33 general standard-set recovery; ambiguous server-side PENDING remains fail-closed.

Special/living layouts and Scarlet & Violet multi-printing gates remain separately reviewed, not implemented by this companion. Poké Ball/Master Ball and other independently verified finishes require independent quantities and exact display labels; no merging distinct printings into Other. Preserve DRI until its dedicated workstream.

Closure: write the set register, counts, accepted commits/version, evidence links, exceptions and outstanding work to the canonical Master Project; read back the committed update. Isolated companion regression: run 48270726660 at d2a2e751aec4e07cde4ec0a6d06f2908b51cef07, 10/10 tests with reviewed DLR catalogue and synthetic destination fixtures, 11/1673 offline catalogue pass. This establishes tested standard companion tooling, not a newly onboarded V3 production set. No runtime main change required.


## Mandatory V21/v33 recovery integration gate (accepted 10 December 2026)

Standard candidates must retain the exact V21 read-only transactionStatus route and same-ID recovery contract, and the v33 startup ordering (initial control rendering after app.js declares ACTIVE_SET, pageshow listener registered before startup). Preserve original transaction identity, selected set's exact endpoint, reviewed printing eligibility and Undo link. COMMITTED can be acknowledged without a write; NOT_RECORDED is not proof the original request cannot arrive. A retry needs explicit confirmation and the same ID, followed by verified committed status. Never auto-discard pending records or repair ambiguous server-side PENDING rows by guessing.

Use the updated foundation companion structural checks and actual staged transaction tests. Include a real browser test of the candidate in actual index.html classic-script order (not only isolated helper mocks), with clean browser storage, seeded synthetic or previously verified exact committed receipt, absent/cancel case, expected dialogs and preserved unrelated storage. Block all inventory mutation requests during this browser recovery check. Verify zero startup errors, actual original-set status parameters, and correct pending retention/removal. A separate approved exact replay/conflict test and native read-only status checks may validate deployed behavior without creating a new valid Add/Undo. Do not repeat accepted physical tests unnecessarily. Any changed runtime path needs targeted user/device acceptance, exact publication hashes and rollback readiness. Preserve ASC/MEP custom contracts and deferred DRI scope; do not imply universal crash repair or cross-tab atomicity.

The V21/V33 changes are release-specific foundation requirements for future standard sets; special-layout and new-block design gates remain outstanding. A structural gate pass alone does not establish production acceptance.

Acceptance evidence: updated companion 12/12 tests and 11/1673 offline validator, run 48464080741; actual published browser recovery run 48467246173, live read-only run 48465871746, exact committed replay/conflict run 48466344791; user confirmed representative 30th Classic Collection 001 holo Add/Undo 10 December, verified linked committed pair 0→1→0. All ten prior representative phone tests retained. This does not establish a new set's end-to-end onboarding or unimplemented special-layout capability.
