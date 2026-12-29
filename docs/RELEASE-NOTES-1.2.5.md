# RCP/M 1.2.5 — RBBS 4.3 and starter discussions

This release advances the bundled CP/M bulletin board to RBBS 4.3.0:
up to 32 public forums plus PERSONAL, 1–9/A–X forum selection, and the V43
directory and READ2 per-account reading-position format.

The standard fresh distribution includes eight public forums, empty private
mail, and 48 original disclosed fictional example posts. The nine recurring
authors have matching locked accounts and zero reading positions. They
cannot log in; the actual caller log is initially empty. First startup
generates the only initially enabled account's unique SYSOP password.
The much larger HUMONGOUS hosted message history is not distributed.

The core CP/M environment, emulator, modem and library media are retained
from the verified 1.2.4 release, apart from the deliberate guest board/help
changes, native first-start launcher update, and a Windows emulator rebuild
that skips unavailable reserved listening ports within the bounded port search.
The optional administration supervisor now waits for its background readers
before closing their descriptors, preventing shutdown crashes and unwanted
launchd restarts. Standard downloads cover
Linux x64/ARM64, macOS ARM64 and Windows x64; optional administration
add-ons are independently versioned 0.1.2. See VALIDATION.json and SHA256SUMS
for qualification and artifact identities.

**Existing installations:** do not unpack fresh media over a live board.
Stop and back up the existing instance, preserve its real SYSOP, caller
history, accounts, messages and personal mail, and follow the [RBBS 4.3
upgrade instructions](RBBS-4.3-UPGRADE.md). The explicit private
`SYSUTLS:RBMIGR` command converts the old forum and reading-position
layouts; ordinary startup does not migrate old databases. The starter is
for fresh installations only. Do not remove the # status from fictional
accounts or automatically purge them during user compaction.

RBBS 4.3 source and qualification:
https://github.com/CPMArchives/rbbs/releases/tag/v4.3.0
