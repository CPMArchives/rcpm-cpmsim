# RCP/M 1.2.4 — automatic caller port selection

Released 4 December 2026. All required platform qualification passed.

PORT is now the starting caller port. STRICT_PORT=NO is the default, including
when omitted. The actual listener tries up to 100 consecutive ports on
address-in-use only, stopping at 65535 without wraparound. STRICT_PORT=YES
requires exactly PORT. Other bind/listen failures abort. Configuration is never
rewritten. Startup and runtime/admin status report the actual listening port.

Direct TCP and bundled tcpser/IP232 both support this behavior on macOS,
Linux and Windows. Private modem endpoints are kept separate from the public
scan. Docker defaults to strict selection so container port publication remains
predictable; retained older runtimes in initialized volumes stay exact-port.
A host port collision must be resolved in Docker's host mapping.

The emulator, launcher and bundled modem are rebuilt. Guest disks, BYE drivers,
AUTH policy, RBBS 4.1 accounts seed, HELPC 1.5r and the 120 HELP topics retain
exact 1.2.3 identities. Sysop and user manuals are reviewed and regenerated;
the user manual directs callers to the port supplied by their sysop. Online
HELP describes guest commands and requires no content changes for host allocation.
Historical service-candidate references now point to the separate optional
administration workflow. Matching optional administration add-ons are versioned
0.1.1 and pin the exact 1.2.4 runtime/media. Existing 0.1.0 downloads remain
unchanged and target their original 1.2.2 bases. Standard packages still need
no service installation. The administration health check now opens and closes
interactive HELP menus correctly before checking carrier cleanup. The Linux
probe default is aligned with the bounded 120-second macOS/Windows default
for the retained modem pacing; explicit operator settings are honored.

Qualification evidence identifies each tested OS/architecture, exact binary
hashes and any limitations. Windows ARM64 runs the x64 package through emulation;
this is not a native Windows ARM64 build. Existing installations and published
1.2.3 assets are not modified. Fresh packages are new boards: do not unpack over
an operator installation. Read docs/automatic-port-selection.md before changing
firewall rules, router forwarding or container mappings.

Qualification: https://github.com/CPMArchives/rcpm-cpmsim/actions/runs/47123620391

The attached packages and checksums are the exact qualified artifacts. Windows ARM64 support uses x64 emulation. The release validation receipt records their frozen application source revision and full qualification evidence.
