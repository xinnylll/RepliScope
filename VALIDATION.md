# Validation record

The live backend, the original comparison and the two synthetic batches were exercised on 17 December 2026 UTC. Records are produced by the software itself. The event hashes and this document do not constitute third-party attestation.

## What was validated

- Installed all seven pinned dependencies into a fresh 64-bit CPython 3.12.14 virtual environment.
- Rebuilt the 24,174,022-row array from the 93 locally cached, hashed archive ranges. Confirmed the full array hash. Separately re-fetched the paper, author notebook, publisher workbook, and first and last archive ranges from their public URLs and confirmed the pinned digests.
- Ran 23 automated tests, including changed formula, tampered response, altered request, ledger truncation, early workbook access, unapproved program expression, matching of evidence IDs, finite-row equivalence and long report text.
- Started the final CLI in the clean environment. A fresh provider context completed selection, audit, review, resolution, specification, locked execution, benchmark comparison, reference-draw check and a paginated English PDF. The release record spans 13:59:10 to 14:01:54 UTC. The recorded material hashes can be verified separately from the PDF.
- Reran the complete study verifier in a separate copy with no provider key, no local request bodies and no synthetic input packets. The verifier regenerated the pre-comparison request hashes from pinned records, replayed every completed numerical study, reconstructed the two challenge batches, checked all 123 synthetic-request digests, and recomputed both sets of scores. This took roughly seven minutes on the validation machine. Historical incomplete attempts have no locked point estimates.
- Exercised the evidence guide in Chromium at 390, 820, 1170, 1366 and 1600 pixels wide. Checked the audit instructions, stage and metric switches, click-throughs to challenge evidence and layout overflow. Reviewed the primary four-page report and five-page evaluation. The video decoded with a 1920 × 1080 H.264 stream, an English AAC audio stream and 55 embedded English subtitle entries matching the supplied SRT. Running time is approximately 3 minutes 25 seconds.

## Provider usage

The saved study contains **190 unique response IDs** from qwen3.8-flash and **944,656 provider-reported total tokens** across development, controls, trials and release checks. Seven receipts were copied when preserving the failed parent of the recovered execution. Counts are deduplicated by response ID. These are usage measures, not a bill. No monetary cost is inferred. The first completed unattended comparison arm alone has 9 responses and 38,831 tokens. The final clean CLI execution has 12 responses.

## Local anchors

| Evidence | Canonical SHA-256 |
|---|---|
| Frozen scientific runtime declaration | `8500707340a16688517ac9422e421db26214e2b93047994e783598be9d381348` |
| First complete unattended study event chain | `6077c77bb29477e458ec6df8cc8c3e0878143cdb90e4126fd143bb593c1a818c` |
| Primary challenge registration | `866fd33f1b863b5470a759a44f55e840f94a079df34cfc16958332e02b0b5657` |
| Primary challenge closure | `00a780c43a866bab6003c332ea52a3dba6c3c7f68cfa682f0c55cbc6cdecac6e` |
| Wording repeat registration | `d70461ccd11e606af78fade1481d7a3edb90cb4d7aa11c9646f1e224f2e88316` |
| Wording repeat closure | `d83d0ef9d3e0d73b26509282568afd06b118bb4d1c7bda5354771065fae29104` |
| Fresh release CLI event chain | `3f925b97a7f1f4613509b95290127f73392283aad454847877463c234c460b43` |

These anchors use canonical JSON or the last event digest. The separate SHA256SUMS inventory hashes raw file bytes, so the values have different purposes. Run `python verify_package.py` before regenerating any deliverable.

