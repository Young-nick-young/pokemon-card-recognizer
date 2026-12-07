# Master Baseline addendum — 7 December 2026

Status: accepted operational production checkpoint, supplement to locked Master Baseline v1 and 6 December addendum. Runtime main is unchanged by this documentation checkpoint.

## Accepted production
- Recognizer main: 89c7e7d8e8dbfff2a7510dea3d547a1ac1c52632. Render service pokemon-card-recognizer, free plan, existing main auto-deploy, live deploy dep-dcb46h8ae00c73emic30.
- Frontend main: 9bc9e16b12948bef6055e0aee990d017d0e415f8; PWA cache tcg-scanner-v24-dlr. User confirmed operational on phone; publication not separately independently fetched.
- Apps Script version 16, existing deployment URL unchanged (user screenshot).
- Delta Reign (DLR, ME06, dataset me6): 141 cards, 233 inventory choices (85 normal, 87 reverse-holo, 58 holo, 3 other); 70,552 descriptors; serialized library 36,835,658 bytes. Inventory rows 13–153, Card ID column Q, quantity columns F:I. Existing Mega Evolution workbook, ME:6 tab numeric ID 1879649773. Staging remains separate.
- User approved promotion and confirmed working scanning, Add/Undo and an existing set after repairs on 7 December. Specific existing set and number of physical samples not recorded.

## Validation evidence and limitations
- Candidate V2/full shared build and 11 package handler regressions: https://github.com/Young-nick-young/pokemon-card-recognizer/actions/runs/47755355880
- All 141 unique decoded reference images; 233 simulated Add/Undo request pairs; 331 excluded requests rejected; complete staging and production layout read-backs, zero structural/content differences, wrong-target rejection 3/3.
- Live API run https://github.com/Young-nick-young/pokemon-card-recognizer/actions/runs/47760099976: 11/11 recognition catalogues; 10/10 applicable inventory reads including MEP mepPreview, legacy ASC blank set ID, and 141 Delta Reign names/numbers; 233 live catalogue variant choices.
- Destined Rivals recognition catalogue verified; its separate inventory write route is outside that 10-route test. Do not claim exhaustive physical recognition or all existing write paths tested. Live duplicate replay specifically for DLR not separately evidenced; simulated request validation is not proof of live idempotency.
- User-confirmed Add/Undo acceptance is distinct from independent automated production write evidence. No automated live quantity mutations conducted in this release. Existing quantities not reset.
- GitHub Actions Node 20 deprecation warning: maintenance item; no observed release failure from it.
- No additional services or device key introduced. Existing no-key write authorization and legacy transaction safety limitations remain security/maintenance follow-ups; duplicate protection does not replace access control.

## Renamed-tab repair
Seven standard routes returned sheet-not-found after manual renames. ASC read/write paths also used old title; MEP read probe initially used unsupported cards command; MEP actual preview and commit looked up old title. Corrected in Apps Script v16: central mapping for standard sets, ASC inventory title and explicit workbook for writes, script lock instead of document lock, MEP name updated while retaining numeric sheet and ledger identity checks.
Verified current tab identities: ME:1 (790865927), ME:2 (283373234), ME2.5 (1126823581), ME:3 (568158894), ME:4 (2090388439), ME:5 (2025224166), ME:6 (1879649773), 30 C (1786505309), 30 CC (202638074), ME: Promo (2129390169). ASC_ascended-heroes remains raw source, not inventory. MEP ledger 237150981 unchanged; 147 approved cell notes match uploaded printing registry.
Prevent recurrence: validate actual workbook ID, numeric tab ID, title, expected header/identity/row mapping preflight and postdeploy. Numeric-ID-based runtime resolution is a proposed controlled improvement, not implemented globally. Keep nonstandard ASC/MEP logic intact. Never reinitialize the MEP ledger or rebuild existing inventory to repair a tab rename.

## Collecting scope (approved)
All independently verified English standard-sized printings, including deck, stamped and product-exclusive variants; exclude jumbo and unverified variants. Collectr is a reconciliation reference, not exclusive authority. Magmortar 021 and Kommo-o 075 retain verified non-holo deck printings alongside holo/reverse holo. Distinct printings that cannot be represented uniquely require modeling review; do not silently conflate them in Other. No retrospective compliance claim for existing sets.

## Documentation status
This addendum and onboarding clarifications are stored on a dedicated documentation branch to avoid triggering Render auto-deploy for a documentation-only change. They are accepted operating guidance, not a new runtime commit; main documentation synchronization can be bundled into the next controlled recognizer release.
