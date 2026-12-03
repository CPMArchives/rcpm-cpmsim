# RCP/M documentation

New to the project? Start with the [RCP/M introduction and downloads](../README.md).

## Running the released system

- [HUMONGOUS RCP/M User's Guide](USER-GUIDE.md) — the standalone manual for callers.
- [HUMONGOUS RCP/M Sysop's Guide](SYSOP-GUIDE.md) — the standalone manual for operating your board.

The platform downloads include [INSTALLATION.DOC](../packaging/INSTALLATION.DOC)
for startup and networking, [SYSOP-GUIDE.DOC](../packaging/SYSOP-GUIDE.DOC)
for daily administration, and [DISK-IMAGES.DOC](../packaging/DISK-IMAGES.DOC)
for the supplied disks. These are the user manuals; the source documents below cover
specific features and engineering details.

- [Current release notes and supported platforms](RELEASE-NOTES-1.2.4.md)
- [Caller permissions and program approval](caller-execution.md)
- [System utilities and named directories](zsystem-utilities.md)
- [Online games](online-games.md)
- [Sysop and caller chat](chat46.md)
- [Swappable volumes and NDSCAN](swappable-volumes.md)
- [System disk layout](system-disk-layout.md)
- [Security boundary](security-boundary.md)
- [Component notices and release decisions](distribution-review.md)

## Building and understanding RCP/M

- [Release packaging](release-packaging.md)
- [Source baseline and reproducible inputs](source-baseline.md)
- [Windows host build](windows-host-build.md)
- [Linux host build status](linux-host-build.md)
- [Modem interface](modem-interface.md)
- [Swappable P: investigation](swappable-p-investigation.md)
- [BYE510 build](bye5-build.md)
- [Post-1.0 roadmap](roadmap.md)

## Optional host administration

These tools are separate from the standard unpack-and-launch package.

- [Linux administration add-on](hosting-addon.md)
- [Add-on installation and administration](INSTALLATION-NATIVE-SERVICE.md)
- [Local monitoring](operational-monitoring.md)

## Development workflows and history

These documents also describe local development tools and earlier prototypes;
they are separate from the released foreground launcher workflow.

- [Shared development system operations and backup](shared-operations.md)
- [Shared services](shared-services.md)
- [Development history and prototype setup](development-history.md)
- [1.0 release plan and qualification record](release-1.0-plan.md)

- [Installed directory layout and migration](installation-layout.md)

- [RCP/M 1.1 release notes](RELEASE-NOTES-1.1.md)

- [RCP/M 1.1.1 release notes](RELEASE-NOTES-1.1.1.md)

- [RCP/M 1.2 release notes](RELEASE-NOTES-1.2.md)

- [Native Debian service kit, tcpser, stopped backups and qualification](native-service.md)

- [Debian VM installer, systemd and recovery qualification](debian-vm-validation.md)

- [v1.2.2-rc1 native Debian service prerelease](RELEASE-NOTES-1.2.2-rc1.md)
- [Native service prerelease installation](INSTALLATION-NATIVE-SERVICE.md)

## 1.2.4 automatic port selection

See [port selection](automatic-port-selection.md) and the
[1.2.4 release notes](RELEASE-NOTES-1.2.4.md). Native, Docker and matching optional administration add-on qualification passed;
see the [qualification record](QUALIFICATION-1.2.4.md).
