# Upgrade to RBBS 4.3.0

4.3.0 passed local functional, migration/recovery, installer and hosted Linux
direct TCP BYE/AUTH qualification. Qualify an upgrade on a disposable copy of
your installation before applying it.

1. Stop RCP/M and back up the complete installation, including A:/I: images,
   SYSOP.DOC and state/. Retain the old executables with that backup.
2. Build all three 4.3 programs. The macOS/Linux installer accepts a build or
   extracted package containing BUILD.json, RBBS4.COM, UTIL.COM, MIGRATE.COM and
   the configured help files:

   ```sh
   python3 install_rcpm.py --instance /path/to/RCPM \
     --board /path/to/build --tools /path/to/cpmtools
   ```

   It refuses a running console lock, checks hashes, stages both disk images,
   reads back replacements, verifies existing board-data hashes, makes private
   backups, and records RBBS43-UPGRADE.json. It installs A15:RBBS41.COM,
   I13:RBUTIL41.COM and I13:RBMIGR.COM, retaining the BYE/AUTH admission rules.
   Password initialization and existing state are not reset. The installer
   requires POSIX locking; Windows stopped-image staging needs equivalent tools.
3. Before opening the board to callers, use the private local sysop CP/M console
   and run **SYSUTLS:RBMIGR**. The command asks for confirmation. This must be
   a maintenance operation with the board stopped. Do not run it as a caller or
   edit a disk image while cpmsim has it mounted.
4. RBMIGR accepts 4.1 or 4.2 inputs. It preserves all old counters, accounts,
   passwords, names, ordering and message bytes; new counters start at zero.
   It writes and verifies complete staged files before replacing the originals.
   Keep SUBJECTS.BAK and READPOS.BAK (if one was created). Running RBMIGR again
   on consistent 4.3 files reports that no conversion is needed.
5. Only after migration succeeds, open the board and use maintenance option 5
   to add more public forums. Keys I–X select the additional areas 18–33.
   No forum names or generated community content are supplied by this upgrade.

Normal board and maintenance startup never migrate. They stop with an instruction
to run RBMIGR if files are older or missing, and refuse an incomplete journal.
New release seeds must also run the explicit maintenance command during media
preparation, before first caller use. Their USERS.CCC layout and first-start
password initialization remain unchanged; do not ship a qualification message base.

## Interrupted conversion

With the board stopped, run **SYSUTLS:RBMIGR RECOVER** and confirm recovery. This
restores the pre-migration files at every replacement boundary, including a legacy
installation that had no READPOS.CCC. Then run RBMIGR again. Do not delete the
journal or initialize a missing reading file to bypass this check.

If recovery detects an invalid journal or a missing required backup, restore the
complete stopped-image backup. Existing .NEW/.BAK files are never overwritten;
archive them deliberately before starting a new conversion. The host installer's
separate prepared-but-unfinished RBBS43-UPGRADE.json likewise requires restoration
of its original A:/I: image pair before startup after a host interruption.

## Rollback

After a successful migration, use the complete pre-upgrade A:/I: backup to return
to 4.1/4.2. Replacing only executables is not a downgrade: earlier programs cannot
interpret V43/READ2 files. Continue backing up READPOS.CCC with USERS.CCC and the
forum/message files. New messages written after upgrade are not in old snapshots.
