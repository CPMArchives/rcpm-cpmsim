# RCP/M 1.2.6 — Windows listening ports and administration shutdown

Windows automatic port selection now continues when Windows reports an
unavailable reserved or exclusively owned endpoint as access denied. Strict
port selection and exclusive socket ownership are preserved. The Windows
emulator is rebuilt with the reviewed host-adapter fix.

Optional administration add-ons 0.1.3 include the corrected Linux/macOS
supervisor: reader threads finish before their descriptors close, including
cleanup after partial thread startup. This prevents shutdown exceptions and
unwanted launchd restarts. All add-ons accept the matching 1.2.6 base package.

RBBS 4.3.0, its eight starter public forums, 48 disclosed fictional sample
messages and nine locked author accounts are unchanged from 1.2.5. Guest disk
images and all native tools other than the Windows emulator are retained
byte-for-byte. Existing board data must be preserved when upgrading; stop and
back up an installation before replacing its software.

Basic macOS and Windows smoke tests cover launch, caller login, RBBS, starter
forums, sample-message reading and clean shutdown. See VALIDATION.json and
SHA256SUMS for results and artifact identities.

Docker runtime behavior is unchanged; continue using the published 1.2.5
Docker images. This release does not update any hosted installation.
