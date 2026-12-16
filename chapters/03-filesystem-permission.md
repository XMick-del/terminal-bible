# Chapter 3: Filesystem, Links & Permission Traps

Filesystem bugs rarely happen because a tool is broken. They happen
because you checked permissions on a file instead of its parent directory,
followed a symlink across a boundary, missed an immutable flag or NTFS
`DENY` entry, or triggered a destructive wildcard expansion.

---

## 3.1 Metadata & Inode Inspection

### Linux / POSIX (`stat` & `df`)
On POSIX filesystems, a filename is just a directory entry pointing to an
**inode** (which stores size, ownership, permissions, timestamps, and disk
block pointers—but **not** the filename).

- `[LOW]` **Inspect full inode metadata (`GNU stat`):**
```bash
stat /path/to/file
```
  *(Caveat: `stat` flags differ on BSD/macOS. On GNU/Linux, `stat -c`
  formats inode output while `stat -f` reports **filesystem** block/inode
  capacity.)*

- `[LOW]` **Extract exact octal mode, owner, link count, and inode:**
```bash
stat -c '%i %a %h %U:%G %n' /path/to/file
```

- `[LOW]` **Check disk space AND free inodes (the "disk full" trap):**
```bash
df -hT
df -ih
```
  *The `ENOSPC` Inode Trap:* A volume showing 40% free space in `df -hT`
  still throws `No space left on device` if `df -ih` shows `100%` `IUse%`
  (millions of tiny files exhausting the inode table).

### Windows (`Get-Item` & `fsutil`)

- `[LOW]` **Inspect attributes, timestamps, and ReparsePoint status:**
```powershell
Get-Item -Force "C:\path\to\target" |
  Select-Object Name, Attributes, LinkType, Target
```
  *(Use `-Force` so Hidden and System items are not silently skipped.)*

- `[LOW]` **Inspect NTFS file attributes (`R`=ReadOnly, `S`=System, `H`=Hidden):**
```cmd
attrib "C:\path\to\file"
```

---

## 3.2 Symlinks, Hardlinks & Junctions

| Link Type | Target Scope | Target Deleted Behavior | Risk Notes |
| :--- | :--- | :--- | :--- |
| POSIX Hardlink | Same filesystem, files | Data stays until links = `0` | Editing one edits all. |
| POSIX Symlink | Cross-FS, files or dirs | Dangling (broken) link | Resolves from link dir. |
| NTFS Hardlink | Same NTFS volume, files | Data stays until links = `0` | Same MFT record. |
| NTFS Symlink | Cross-volume, files/dirs | Dangling (broken) link | Needs Admin or Dev Mode. |
| NTFS Junction | Local volumes, dirs only | Dangling (broken) link | Works without Admin. |

### Linux / POSIX Link Mechanics

- `[MODERATE]` **Create a hardlink (same mount point, files only):**
```bash
ln /path/to/original.txt /path/to/hardlink.txt
```

- `[MODERATE]` **Create a symbolic link:**
```bash
ln -s /abs/path/to/target /path/to/symlink
```
  *Relative Symlink Trap:* Relative targets in `ln -s` resolve relative to
  the **directory containing the symlink**, **not** your current working
  directory when creating it. Unless both live in the same folder, prefer
  absolute paths or inspect with `readlink`.

- `[LOW]` **Resolve canonical target path (following chained symlinks):**
```bash
readlink -f /path/to/symlink
```

### Windows NTFS Link Mechanics

- `[MODERATE]` **Create a Directory Junction (works without Admin):**
```cmd
mklink /J "C:\links\data" "D:\real\data"
```

- `[HIGH]` **Create an NTFS Symlink (`cmd.exe` / PowerShell):**
```cmd
mklink "C:\links\app.exe" "D:\bin\app.exe"
mklink /D "C:\links\appdir" "D:\appdir"
```
```powershell
New-Item -ItemType SymbolicLink -Path "C:\links\app.exe" `
  -Target "D:\bin\app.exe"
```
  *(Requires an elevated Administrator shell unless Windows Developer Mode
  is enabled.)*

- `[LOW]` **Inspect NTFS reparse targets and link counts (`cmd.exe`):**
```cmd
dir /AL "C:\links"
fsutil hardlink list "C:\path\to\file.txt"
```

---

## 3.3 Linux Permission Traps & Special Bits

### Directory vs. File Bits (The #1 Misunderstanding)

| Bit | On a Regular File | On a Directory |
| :--- | :--- | :--- |
| `r` (`4`) | Read file contents | List entry filenames (`ls` names only) |
| `w` (`2`) | Modify file contents | Create, rename, or delete entries inside |
| `x` (`1`) | Execute file (`execve`) | Traverse / enter (`cd`) and read inodes |

- **Deletion Trap:** Deleting a file does **not** require write permission
  on the file itself—it requires **`w` + `x` on the parent directory**.
- **Directory `r` Without `x`:** Allows listing filenames inside, while
  blocking access to file sizes, permissions (`stat`), and contents.
- **Directory `x` Without `r`:** Blocks `ls` listing, while allowing direct
  reads of known filenames inside.

### Special Bits (`SUID`, `SGID`, `Sticky`) & `umask`

- **SUID (`4xxx` / `u+s`):** Runs an executable binary with the file
  owner's effective UID. *(Linux ignores SUID on `#!` interpreted scripts
  for security.)*
- **SGID (`2xxx` / `g+s`):** On a binary, runs with the file's group ID. On
  a **directory**, forces newly created files and subdirectories to inherit
  the directory's group instead of the creator's primary group.
- **Sticky Bit (`1xxx` / `+t`):** On shared directories (`/tmp` = `1777`),
  users can create files, yet only the file owner, directory owner, or
  `root` can delete or rename them.

- `[LOW]` **Check current session default permission mask:**
```bash
umask
umask -S
```
  *(New directories mask against `777`; new files mask against `666`. A
  standard `umask 0022` produces `755` directories and `644` files.)*

- `[HIGH]` **Set explicit octal permissions or group inheritance:**
```bash
chmod 640 secrets.env
chmod 2775 /srv/shared_project
```

- `[CRITICAL]` **NEVER blindly run `chmod -R 777` to "fix" errors:**
  World-writable executables and configs break SSH key checks (`sshd`
  refuses `chmod 644`+ private keys), expose secrets, and bypass privilege
  boundaries. Fix ownership (`chown user:group`) or targeted bits instead.

### The Immutable Flag (`Operation not permitted` Even as `root`)
If even `sudo rm` or `root` fails with `Operation not permitted` on a
local ext4/XFS/Btrfs file, inspect extended filesystem attributes:

- `[LOW]` **Check immutable (`i`) or append-only (`a`) flags:**
```bash
lsattr /path/to/file
```

- `[HIGH]` **Clear the immutable flag before editing or deleting:**
```bash
sudo chattr -i /path/to/file
```

*(WSL1 Caveat: Under WSL1, Windows drives mounted at `/mnt/c` translate
through DrvFs. Linux `chmod`/`chown` may silently have no effect unless
`metadata` is enabled in `/etc/wsl.conf`, and `chattr` is unsupported on
DrvFs.)*

---

## 3.4 Windows NTFS ACLs (`icacls`) & Ownership

Windows separates **POSIX-like read-only attributes** (`attrib`) from real
**NTFS Access Control Lists (ACLs)**. An explicit `DENY` ACE in an ACL
always overrides an `ALLOW` ACE—even for Administrators.

### Reading `icacls` Output Codes
- `(F)` Full Control | `(M)` Modify | `(RX)` Read & Execute | `(R)` Read
- `(OI)` Object Inherit (files) | `(CI)` Container Inherit (subfolders)
- `(I)` Inherited from parent folder

- `[LOW]` **Inspect NTFS ACLs on a file or folder:**
```cmd
icacls "C:\path\to\target"
```

- `[MODERATE]` **Clear blocking Read-Only / Hidden / System attributes:**
```cmd
attrib -R -S -H "C:\path\to\file"
```

- `[HIGH]` **Take ownership and grant explicit Full Control (Admin):**
```cmd
takeown /F "C:\path\to\target"
icacls "C:\path\to\target" /grant "%USERNAME%:F"
```

- `[HIGH]` **Restore clean inherited permissions from parent folder:**
```cmd
icacls "C:\path\to\target" /reset
```

- `[CRITICAL]` **Recursive ownership/ACL reset across an entire tree:**
```cmd
takeown /F "C:\path\to\dir" /R /D Y
icacls "C:\path\to\dir" /reset /T
```
  *Warning:* Never run `/reset /T` or `/grant ... /T` against `C:\Windows`,
  `C:\Program Files`, or `%USERPROFILE%` root—it overwrites carefully
  scoped Windows service and store app ACLs.

---

## 3.5 Destructive vs. Safe Operations

1. **The Empty-Variable `rm` Catastrophe (`Linux`):**
   If `$TARGET` is unset or empty, `rm -rf $TARGET/*` expands to
   `rm -rf /*`. Always guard destructive paths with non-empty parameter
   checks (`:?`) and double quotes:
   - `[CRITICAL]` **Guarded pattern (aborts if variable is unset/empty):**
```bash
rm -rf -- "${TARGET:?TARGET is unset or empty}/"*
```
   *(The `--` stops filenames starting with `-` from being parsed as CLI
   flags.)*

2. **The Symlink Trailing-Slash Trap (`Linux` & `Windows`):**
   - Linux: Removing a symlink with `rm link` or `unlink link` removes the
     link only (`[HIGH]`). Appending a trailing slash (`rm -rf link/`)
     crosses into the target directory and deletes its contents.
   - Windows: Removing a directory junction safely in `cmd.exe` uses
     `rmdir "C:\links\data"` (`[HIGH]`), which removes only the junction.
     Running `del "C:\links\data\*"` deletes files **inside** the target.

3. **Dry-Run Before Deleting (`[LOW]` Pre-Flight):**
   Always verify what a wildcard or recursive delete matches first:
```bash
find /path/to/clean -type f -name "*.tmp" -print
```
```powershell
Get-ChildItem "C:\path\to\clean" -Filter "*.tmp" -Recurse
Remove-Item "C:\path\to\clean\*.tmp" -WhatIf
```

---

## 3.6 Field Triage Checklist: "Permission Denied" or Link Failure

1. **Check the target AND its parent directory:**
   - Linux: `[LOW]` `stat -c '%a %U:%G %n' /dir /dir/file`
   - Windows: `[LOW]` `icacls "C:\dir"` and `icacls "C:\dir\file"`
2. **Check hidden blockers when permissions look open:**
   - Linux: `[LOW]` `lsattr /dir/file` (look for `i` or `a`), `mount`
     (check for `ro` or `noexec`), `df -ih` (inode exhaustion).
   - Windows: `[LOW]` `attrib "C:\dir\file"` (look for `R`/`S`), check for
     explicit `DENY` ACEs in `icacls`, and check Chapter 2 locks.
3. **Verify symlinks before modifying or deleting:**
   - Linux: `[LOW]` `readlink -f <path>` and avoid trailing `/` when unlinking.
   - Windows: `[LOW]` `Get-Item -Force <path> | Select LinkType, Target`
4. **Preview before every recursive delete or ACL reset:**
   - Use `find ... -print` or PowerShell `-WhatIf` before committing.
