# RCP/M 1.2.4 qualification and publication handoff

Qualified on 3 December 2026 and published on 4 December 2026 with maintainer
authorization. The published assets match the qualified file identities.
See [RCP/M 1.2.4](https://github.com/CPMArchives/rcpm-cpmsim/releases/tag/v1.2.4).
The validation receipt below preserves its original pre-publication status.

Application source: `d69654e1d6cf54c286d0d75f0d8346588a15e6e0`.
Qualification harness: `f605f1b31b31b62376173a384aeff5078455cc44`.
Development branch: `feature/automatic-ports-and-cleanup`.

## Qualification results

| Environment | Result |
| --- | --- |
| macOS ARM64, native | Passed ports, direct/IP232, all 120 HELP topics, archive/restart regression and full user-agent administration checks |
| Linux x64, native | Passed ports, direct/IP232, all 120 HELP topics, archive/restart regression and service administration checks |
| Linux ARM64, native | Passed the same native and service checks |
| Windows x64, native | Passed ports, direct/IP232, all 120 HELP topics, archive/restart regression and administration checks |
| Windows ARM64 | Passed port policy, direct/IP232 and administration using the exact Windows x64 package through emulation; not a native ARM64 build |
| Docker x64 and ARM64 | Both passed direct/IP232 caller login through published host ports and container replacement with preserved credentials |

The [original native run](https://github.com/CPMArchives/rcpm-cpmsim/actions/runs/47115309973)
passed Windows x64 and both Linux architectures. macOS passed port policy,
both transports and every HELP topic, then exceeded the old 45-second archive
command allowance. The
[baseline comparison](https://github.com/CPMArchives/rcpm-cpmsim/actions/runs/47120738744)
measured the same listing at 68.283 seconds in published 1.2.3 and 72.434 seconds
in frozen 1.2.4. The bounded allowance was corrected to 180 seconds.

The [completion run](https://github.com/CPMArchives/rcpm-cpmsim/actions/runs/47123620391)
passed macOS regression and administration, Windows ARM64 emulation and final
bundle verification. It retained the exact original application archives and
verified their manifests, source receipts and native binary hashes before use.
The timeout correction changed qualification code only. Guest media and drivers
retain their exact pinned 1.2.3 identities, and every release package records the
same frozen clean application source. Matching optional administration add-ons
are version 0.1.1.

## Ready files and publication boundary

The completion run provides `v1.2.4-release-ready` (artifact 15734037981),
containing five standard packages, two saved Docker images, four optional
administration packages, both manuals, release notes, qualification notes,
`VALIDATION.json` and `SHA256SUMS`. The adjacent
`release-1.2.4-evidence/VALIDATION.json` and `SHA256SUMS` preserve the final report
and file identities in this repository.

The release uses these exact verified files at `v1.2.4`, targeting the frozen
application commit above. For future publication or recovery: Do not rebuild or overwrite any
existing release. Retain the administration add-ons as separate optional
packages; existing 0.1.0 assets remain unchanged. The Docker publisher consumes
the release's saved image archives and checksums and may be triggered by release
publication; verify that result before updating public registry references.
Update website and README download references only after the assets exist and
verify the links. Existing installations require a stopped backup and the
separate upgrade procedure; fresh packages must not be unpacked over a board.

The main checkout cleanup retained useful packaging tests and corrected the
historical service reference to the separate add-on workflow. Superseded service
experiments and unfinished soak scripts were backed up, and the original checkout
is clean. Other roadmap features remain future work.

## Publication verification

All 18 uploaded assets, including SHA256SUMS, match the verified local file
identities. Docker publication [run 47205956515](https://github.com/CPMArchives/rcpm-cpmsim/actions/runs/47205956515)
passed. Registry tags `1.2.4` and `latest` resolve to the same multi-platform
index with linux/amd64 and linux/arm64. Exact public asset identities and registry
digests are recorded in [PUBLICATION.json](release-1.2.4-evidence/PUBLICATION.json).

Website deployment [run 47206487150](https://github.com/CPMArchives/rcpm-cpmsim/actions/runs/47206487150)
passed after adding a bounded wait for Pages artifact metadata visibility.
The live website displays 1.2.4 and all six platform/container download links
return HTTP 200.
