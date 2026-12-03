# Automatic caller port selection — 1.2.4

This behavior is included in the **1.2.4 release candidate**. The
previous stable release is v1.2.3. No existing release, image tag, download
or operator configuration is changed by this branch.

`PORT` is the starting caller port in both direct and bundled tcpser/IP232
foreground modes. `STRICT_PORT=NO` is the default, including for configuration
files that omit it. On an address-in-use bind error, try the next higher port.
Try at most 100 consecutive ports, including PORT, and never exceed 65535.
There is no wraparound. `STRICT_PORT=YES` requires PORT exactly; a collision
aborts startup. Other bind errors, socket creation errors, listen errors and
status-write failures abort immediately. Invalid values are rejected.

The actual listener retains the successfully bound socket through listen and
serving calls. No availability probe chooses a public port. RCPM.CONF is never
rewritten. Startup displays the actual listening address and port, and callers,
firewall rules and router forwarding must use that port. A later restart can
choose a different port if the occupancy changes.

## Foreground launchers

macOS, Linux and Windows use the shared native launcher. For a temporary
setting, use `--port NUMBER --strict-port YES|NO`; command-line values override
RCPM.CONF. `--check` validates requested configuration without opening a port.
`--status` reports the actual listener from `state/listening-port`, provided its
owner is still active; it returns failure when no active listener is recorded.
The file is runtime state, not configuration. Remove stale state only while
holding the installation lock. Rebuild both the emulator and bundled tcpser for
this feature; the launcher rejects an old tcpser that cannot report readiness.

Only tcpser's public caller listener scans; the reserved private endpoint is
excluded from the public range. The foreground launcher selects that private
endpoint outside all 100 public candidates, so it cannot consume an otherwise
free requested port. Its private IP232 endpoint remains
exact. The foreground launcher waits for a post-listen receipt before displaying
the selected caller port. External-modem integration still connects to the exact
supplied endpoint; it does not allocate a caller port or claim its status.

## Service and administration add-ons

The Linux service and macOS administration supervisor own the public listener;
tcpser remains on exact private loopback endpoints. The supervisor accepts
`--strict-port YES|NO`; the Linux service reads `STRICT_PORT` from service.conf,
defaulting to NO if omitted. macOS administration uses optional `strict_port`
in its existing administration settings. Windows administration uses the same
optional `strict_port` setting, default NO. These settings do not rewrite the
base package's RCPM.CONF or administration settings.

Service/admin `status` reports `address`, `port` (actual), `requested_port` and
`strict_port`. The supervisor prints the selected public address at startup.
Internal endpoint numbers are excluded from public selection; they are not
reassigned. Existing validation still requires three distinct configured ports.

The shared tmux development launcher supports `--strict-port`, records the
actual listener separately as `@rcpm_listening_port`, and reads the emulator's
runtime receipt for readiness and status. The older per-caller development
launcher uses `RCPM_STRICT_PORT` and reports its own selected port. These are
development tools, not extra steps for standard foreground installations.

## Docker host mapping

The container entry point defaults to `--strict-port YES`, overriding the
foreground configuration default. A Docker mapping such as
`127.0.0.1:5000:4000` exposes host port 5000 and requires container port 4000.
The board reports its **container** listening port; it cannot discover or change
Docker's host mapping. A host port collision is rejected by Docker before the
board starts. Choose another host port in the Docker run/Compose settings.

An explicit trailing `--strict-port NO` can enable scanning inside a container,
but Docker does not adjust published ports when the board selects another port.
Only opt in when the selected container ports are deliberately exposed (for
example, by publishing the corresponding range). Keep the exact-port default
for ordinary single-port mappings. Persistent data volumes and existing
published images are unchanged. Initialized volumes containing an older exact-port
launcher retain that behavior; the entry point detects its capabilities and
does not pass it the new flag or rewrite the stored runtime.

## Verification

`python3 -m unittest test_port_selection` tests real C/Python socket ownership,
free starts, collisions, strict collisions, bounded exhaustion and noncollision
failures, plus Python error injection for permission/socket/listen failures.

For the disposable native foreground suite, first build `build/port-tests/cpmsim`
and a patched `build/port-tests/tcpser/tcpser` using `build_tcpser_ports.py`
with the pinned upstream source archive, then set `RCPM_PORT_TEST_BASE` to an
unpacked native macOS package and run `test_port_selection.ForegroundPorts`.
Tests copy the board, exercise direct and tcpser startup, inspect actual-port
status, and verify configuration is unchanged. They never use an operator board.
Native Windows/Linux and Docker runtime results must be recorded separately;
a macOS run is not evidence of qualification on those hosts.

Version-specific 1.2.2 release recipes are retained unchanged. A future release
must rebuild the emulator using `build_modem_runtime.py` (POSIX) or
`build_windows_runtime.py` (Windows), rebuild the shared launcher, and build
patched tcpser with `build_tcpser_ports.py` (POSIX/Cygwin). Retaining an old
emulator binary does not implement direct-mode selection. These development
changes are not permission to regenerate or replace an existing release.
