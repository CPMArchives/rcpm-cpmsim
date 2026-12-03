# Standard package and optional administration scope

Revised with the owner on 27 November 2026. The product is a self-contained,
movable RCP/M directory: unpack, launch, edit minimal host/board configuration,
shut down and restart. The same operating model applies across platforms.

Service installation, scheduled backups and monitoring are a separate optional
hosting add-on with separate documentation. They are not standard installation
steps. A 72-hour soak, remote notification framework and automated backups are
not mandatory deployment or standard-package release prerequisites.

Keep all existing test evidence. Verify the packaging split, manifests, unchanged
native/media identities and add-on installation boundary. Repeat only checks
that a relevant change affects. Actual host access configuration and a caller
connection are deployment steps when the owner chooses a server.

No new hosting features, VPS deployment or CPMNet work is authorized by this
packaging separation. Previously published assets remain unchanged.

## Cleanup of superseded local work — 3 December 2026

The separate administration add-on builder (`build_admin_addon.py`) and its
[guide](hosting-addon.md) define the current Linux hosting workflow. The combined
service kit and rc2 rebuild scripts remain historical tools; this cleanup does
not convert them into stable release publishers or regenerate released assets.

The [27 November split report](performance/hosting-package-split-2026-11-27.json)
is retained as historical evidence for the exact unpublished artifacts it names.
It does not establish fresh installation or qualification of the current add-on.
`test_hosting_split.py` exercises both the older split and the separate add-on
builder, including compatibility, architecture and tampering rejection.

The unfinished local Debian monitor, release acceptance and 72-hour soak scripts,
and all original edits, were preserved in a local recovery backup before being
removed from the main checkout. They have not been run or promoted into the
current release workflow. Existing committed qualification reports remain intact.
