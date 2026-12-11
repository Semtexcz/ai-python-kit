# Source provenance

Every file in the export is either original kit material (MIT, see
[LICENSE](LICENSE)) or an upstream file whose terms are recorded here and in
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). The export manifest holds the
exported digest of each file; this page holds source identity and the upstream
digest for distributed copies.

An `unmodified` copy must have an exported digest equal to its upstream digest.
`adapted` files must not; their changes are described below.

## Distributed upstream files

| Exported path | Source and pinned revision | Upstream file | Upstream SHA-256 | Disposition |
| --- | --- | --- | --- | --- |
| `skills/reviewing-code-modularity-skill/SKILL.md` | `github.com/tyshkovskii/reviewing-code-modularity-skill` @ `c95306f1dc3a57211a9a23b7bca2a758819f5ca8` | `SKILL.md` | `6e64468734de113a8843c2bc9e575d872e9de8aa207e9cc0540ab76dd14047ba` | unmodified |
| `skills/reviewing-code-modularity-skill/LICENSE` | same source | `LICENSE` | `6a4003a362a8a2690b4be012644eaacfa20c37292a25d7985dbb4cc03641fda0` | unmodified |
| `skills/reviewing-code-modularity-skill/references/decision-records.md` | same source | `references/decision-records.md` | `05418e1b055d18d34a8425dc91a3a70df76bebb4e1fb70a510024a1666ffcd6f` | unmodified |
| `skills/reviewing-code-modularity-skill/references/examples.md` | same source | `references/examples.md` | `78add7b56d0759975987b4fc52038f8d3fb4749597886e6d0eb6d09513e42a36` | unmodified |
| `skills/reviewing-code-modularity-skill/references/interface-design.md` | same source | `references/interface-design.md` | `771c3473f0c80ee32390f8ff84c5889b432f5cc7c480a3fddb8ddfa181d12109` | unmodified |
| `skills/reviewing-code-modularity-skill/references/language.md` | same source | `references/language.md` | `811794a037fffc8179001e67d68656ebb5aa598c88a35c9f569c6813f76d557f` | unmodified |
| `skills/reviewing-code-modularity-skill/references/principles.md` | same source | `references/principles.md` | `95f7854e11ec10cd8a9bb3a3d82781f652a99f2b8b51698b50f9c0ce5e7d4cfd` | unmodified |
| `skills/reviewing-code-modularity-skill/references/red-flags.md` | same source | `references/red-flags.md` | `60b520ff810aea983a441ca48b45882bd33d16d6db52743e1fba889c0dae5488` | unmodified |
| `skills/reviewing-code-modularity-skill/references/review-report.md` | same source | `references/review-report.md` | `f8bc58cfbbdfbad5a5561311ac7b6a2cad6158fae1f69b96a328e9df329b4a63` | unmodified |
| `skills/systematic-debugging/LICENSE` | `github.com/obra/superpowers` @ `22f0b463e7a5e579904dd6211a520321035526f7` | `LICENSE` | `a37e0e9697144819e1d965176ac4ae5bc3fa02d11e7812036bbcadf6dafe2400` | unmodified |
| `skills/systematic-debugging/SKILL.md` | same source | `skills/systematic-debugging/SKILL.md` | `51c6435d98c83c42c96ba7c35725a0b2c376cd487fb1a4e6bd0ddbe7e33ef202` | adapted |
| `skills/engineering-review/references/review-criteria.md` | `github.com/google/eng-practices` @ `3bb3ec25b3b0199f4940b1aa75f0ac5c5753301c` | `review/reviewer/looking-for.md` | `0a6643fc4ce2bc73e4d7a4ac01df694085adf9bd70cb499c5e8645dfd8c1f839` | adapted |
| `skills/engineering-review/references/review-criteria.md` | same source | `review/reviewer/standard.md` | `c37144f9f8880092c3d48cd22a4e4ce30dbdefa4f4b2612a3c37b2a4bd838ae2` | adapted |

## Adaptation records

### `skills/systematic-debugging/SKILL.md`

Source: Superpowers v7.0.2, `skills/systematic-debugging/SKILL.md`, MIT,
© 2025 Jesse Vincent. Change record for a narrow refresh:

- Removed harness-specific cross-skill calls (`superpowers:*`), the unconditional
  `defense-in-depth` directive, the Bash helper reference, the polluter script
  and the TypeScript example.
- Inlined the backward-tracing and condition-based-waiting techniques so the
  skill has no required resources and no script.
- Rewrote instructions language-neutrally and added redaction, logging-boundary,
  bounded-wait, evidence and authority rules.
- Added local links to `ENG-TEST-01`, `ENG-GUARD-01` and `ENG-EVID-01`.
- Preserved the four-phase method, reproduction and comparison discipline,
  single-hypothesis testing, regression proof and the three-failure stop rule.

### `skills/engineering-review/references/review-criteria.md`

Source: Google Engineering Practices, `review/reviewer/looking-for.md` and
`review/reviewer/standard.md`, CC BY 3.0, © Google. The file itself carries the
attribution and change notice required by the license. Changes: reduced to
technical criteria; removed Google workflow, style-guide authority, emergency
routing, reviewer-speed and mentoring-process material; `CL` replaced by
`change`; internal links replaced by standalone text; sections condensed and
reordered.

## Reference-only sources

These are cited for context. No text, figure or table from them is
redistributed, so no local copy is required. They are not needed to apply any
obligation in this export.

| Source | Pinned revision or edition | License and handling |
| --- | --- | --- |
| Microsoft Engineering Fundamentals Playbook | `0bf3f2ca72e4524238958a0c325bb4170642acad` | CC BY 4.0. Linked from the test-design card; no local copy. |
| IEEE SWEBOK Guide v4.0a, September 2025 | Edition as published | IEEE download terms restrict reproduction; citation only. |
| NIST SP 800-218 (SSDF) v1.1 final, February 2022 | Final edition | US Government material, reuse with credit; citation only. |
| OWASP Cheat Sheet Series | `48077f69f5a2b5d623a8720aeb39a7ad95b03aa1` | CC BY-SA 4.0; specific sheets cited, not adapted. |
| ADR organization | `ce80f5338cb535c4cd417cf33308730fe9d189a9` | Site MIT; templates and articles have their own terms. Cited only. |
| Cockburn, "Ports and Adapters" (HaT 2005.02 v0.9) | Dated paper | Redistribution terms not confirmed; cited only. |
| Google Testing Blog (2013, 2015); martinfowler.com; refactoring.com | Dated articles | No reusable text license established; cited only. |
| The Twelve-Factor App | `5d2c4da9b8886d5284000c273fac40cacc4f31a1` | MIT; deferred to service profiles, not shipped. |
| Superpowers `test-driven-development`, `requesting-code-review`, `brainstorming` | `22f0b463e7a5e579904dd6211a520321035526f7` | MIT; not shipped. See the reuse analysis in the milestone report. |
| Trail of Bits `property-based-testing`, `differential-review` | `149d7b21f4067765b82e67029730b42d228ef4b4` | CC BY-SA 4.0; optional reading, not shipped. |
| wshobson `architecture-patterns`, `dependency-upgrade` | `31c8c6b062bfdd68486c5af0792d050ea0157213` | MIT; evaluated and excluded. |
| Qodo `qodo-review` | `dd09cd656ae933393909a63563c683ae1629c574` | MIT; requires Qodo infrastructure, not shipped. |
| Safe Refactor Engine | `e206bbedc28bd1baeefeed8cb59cbcd4de8faf12` | Terms unresolved; reference-only comparison. |

## Limitations

- Upstream URLs can change; the pinned revision and digest identify what was
  reviewed. Refresh requires a new review of delta, license, paths and context
  cost.
- The Google criteria are an adaptation, not the original document. Consult the
  canonical page for the full original.
- The modularity skill's examples emphasize services and web stacks. Its
  reasoning is language-neutral but not exhaustive for every paradigm.
- No upstream reference-only material has been verified as redistributable, so
  none is included.
