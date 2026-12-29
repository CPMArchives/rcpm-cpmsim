# RBBS 4.3 file formats

A CP/M record is 128 bytes. USERS.CCC account records, passwords, individual
.MSG files and message-body formats do not change. Forum ordering and account
identity are preserved. All conversion is explicit through RBMIGR.

## SUBJECTS.CCC

| Format | Recognized by migrator | Area limit | Records |
| --- | --- | --- | --- |
| Legacy 4.1 | Count at 0; bytes 3–7 are spaces | 8 total | 1 |
| 4.2 | V42 followed by NUL at bytes 3–6 | 17 total | 2 |
| 4.3 | V43 followed by NUL at bytes 3–6 | 33 total | 3 |

Bytes 0–2 hold the two-digit total count and NUL. Each area name is an eight-byte
space-padded slot at `8 * area_number`. PERSONAL is always area 1; GENERAL or
another public area is required, so valid counts are 2–33. Area 33 occupies
bytes 264–271. A V43 file is written as 384 bytes. Creation copies exactly eight
bytes without a ninth terminator overwriting another slot.

Runtime accepts V43 only. The migrator also validates the older formats against
their own bounds, loads their complete records, and pads the added space. All
readers check count, version, complete record reads, safe filenames, unique
names and PERSONAL before using an index. Missing or unsupported formats stop
the program. Ordinary startup never enlarges or converts a directory.

Keys 1–9 correspond to areas 1–9, and A–X to 10–33. The compact two-column
listing uses at most seventeen rows. No deletion or reordering is introduced;
a reading-position index keeps its original forum meaning.

## READPOS.CCC — READ2

Header record:

| Offset | Contents |
| --- | --- |
| 0–12 | `RBBS43 READ2` followed by NUL |
| 16 | Counter capacity: 32 |
| 17 | Encoding identifier: 1, little-endian binary |
| Other bytes | Zero; unsupported flags are rejected |

Each subsequent 128-byte record contains:

| Offset | Length | Contents |
| --- | --- | --- |
| 0 | 32 | Account name, NUL terminated and zero padded |
| 32 | 64 | Thirty-two explicitly encoded little-endian two-byte values |
| 96 | 32 | Reserved, zero |

Values stay in 0–32767, matching the existing signed message-number range.
Names remain the keys, independent of USERS.CCC slot numbers. Existing high-byte
account-name bytes are preserved; this does not introduce a new character set.
The capacity field is independent of the compiled active forum limit, but 4.3
accepts capacity 32 only. Future capacity/encoding/extension data is rejected
rather than silently overwritten. Single-record access is retained; the reserved
space could support sixteen additional counters in a future explicit revision.

Deletion, compaction and re-registration retain the 4.2 identity rules:
compaction does not move named tracking to another account, new registrations
explicitly overwrite any old same-name row with zeros, and deleted users cannot
log in. Explicit maintenance account reset creates a fresh READ2 header and a
zero-position SYSOP row. A missing row for an existing account is an error;
ordinary login never guesses positions from legacy mirrors.

All 32 positions are authoritative here. The original seven three-digit fields
in USERS.CCC remain capped mirrors at 999; full values are not truncated in
READPOS.CCC. Forum changes, completed read commands and normal logout save them.

## Explicit conversion

The old READ1 header is `RBBS42 READ1` followed by NUL. It has one 128-byte row
per name: 32 name bytes plus sixteen six-byte decimal fields. RBMIGR validates
and converts all rows, including rows no longer referenced by USERS.CCC. It then
adds any current users missing from that file, using their seven original
counters. If no reading file exists, all users are seeded from those counters.
Additional values start at zero. USERS.CCC is read without rewriting it.

## Staging, commit and recovery

`RBBS43.MIG` is a 128-byte migration journal. It starts with `RBBS43 MIG1` and
NUL at 0–11; byte 16 records whether READPOS.CCC existed before migration.

After validation and confirmation, RBMIGR creates the journal, writes
SUBJECTS.NEW and READPOS.NEW, checks write/readback equality and validates their
contents. Only then are originals renamed to SUBJECTS.BAK and, if present,
READPOS.BAK. The verified .NEW files are installed as .CCC; the journal is
removed last. Existing .NEW/.BAK files are never overwritten.

If interrupted, runtime refuses the journal. Explicit RBMIGR RECOVER restores
any originals already renamed to .BAK, leaves originals not yet renamed intact,
removes a newly installed READPOS.CCC if originally absent, then removes staging
files and the journal. It can be repeated across recovery interruptions.
A malformed journal or missing required source/backup stops recovery and requires
restoration of a complete backup. Successful migration retains .BAK files.
