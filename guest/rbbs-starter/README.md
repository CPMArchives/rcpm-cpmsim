# HUMONGOUS RCP/M 1.2.5 - RBBS 4.3 starter message base

An independent, small starter base: eight public forums, empty PERSONAL,
48 fictional posts and nine recurring fictional authors. No portion of the
larger hosted message corpus is included.

MESSAGE-BASE contains the V43 forum directory, nine MSG files, and CP/M
text-format BULLETIN.CCC and WELCOME.CCC for fresh installations only.
ACCOUNT-SEED contains two native binary files with nine matching account
entries, each status # (native login denial), last login NEVER, site
FICTIONAL - NO LOGIN, and all READ2 reading positions zero. The password field
is a marker, not an active credential. Never remove #; retain the persona
records during the RBBS user compaction procedure, which may purge deleted/# accounts.

ACCOUNT-SEED IS NOT A REPLACEMENT FOR A REAL ACCOUNT DATABASE. It lacks SYSOP.
Merge with the fresh distribution's existing SYSOP and already migrated V43
READPOS.CCC before shipping; do not alter the real SYSOP password or any
existing account/position records. With the target guest stopped, extract
the two existing files to a staging directory and run:

    python3 SOURCE/accounts.py --existing existing --seed ACCOUNT-SEED --output merged

Use the resulting pair when constructing the release guest media. Do not
overwrite a server's existing forum layout, existing messages or personal mail
with this fresh fixture. CALLERS.CCC is intentionally absent: retain the
original empty/new or genuine live caller log. Do not synthesize calls.

Rebuild using SOURCE/build_starter.py with a new output directory.
This is staging material, not an installable RCP/M 1.2.5 release. Test native
RBBS logon (real SYSOP succeeds; each locked persona denied before password),
forum reading, new registration and persistence on disposable guest media.
The release launcher must support a seed containing multiple USERS records
while still generating a unique real SYSOP password on first start.
