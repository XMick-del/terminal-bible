# Chapter 2: Process & Execution Forensics

When CPU spikes, a file refuses to delete, or a service hangs silently,
you need to inspect what is actually running, who spawned it, what files
it holds open, and how to stop it without corrupting state.

---

## 2.1 Process Identity, Trees & States

A process name alone is unreliable. Always verify four attributes before
acting: **`PID`** (process ID), **`PPID`** (parent process ID), **owning
user**, and the **full executable path + command-line arguments**.

### Linux / POSIX Process States (`ps` `STAT` Column)

| State | Kernel Meaning | Termination Behavior |
| :--- | :--- | :--- |
| `R` | Running or runnable on CPU queue | Responds to `SIGTERM` / `SIGKILL`. |
| `S` | Interruptible sleep (waiting on event) | Responds to `SIGTERM` / `SIGKILL`. |
| `D` | Uninterruptible sleep (disk/NFS I/O) | Ignores `SIGKILL` until syscall returns. |
| `T`/`t` | Stopped by job control (`SIGSTOP`/trace) | Signals queue until resumed (`SIGCONT`). |
| `Z` | Zombie (exited; parent has not reaped) | Already dead; `kill -9` does nothing. |

- **The Zombie (`Z`) Trap:** A zombie consumes almost zero RAM (only a
  kernel process-table slot). You cannot kill a dead process. Either
  signal the **parent (`PPID`)** to reap its child (`SIGCHLD`) or fix/stop
  the parent process (orphaned zombies are adopted and reaped by PID 1).
- **The `D`-State Trap:** Processes stuck in `D` are waiting inside kernel
  I/O (failing disks, hung NFS mounts). Even `kill -9` waits until the
  underlying storage I/O completes or times out.

### Linux / POSIX Inspection Commands

- `[LOW]` **Tree view of parent-child relationships and full arguments:**
```bash
ps -eo pid,ppid,user,stat,%cpu,%mem,args --forest
```

- `[LOW]` **POSIX-portable full listing (works across minimal containers):**
```bash
ps -ef
```

- `[LOW]` **Top 15 CPU or memory consumers (GNU `ps`):**
```bash
ps aux --sort=-%cpu | head -n 16
ps aux --sort=-%mem | head -n 16
```

- `[LOW]` **Visual process tree with PIDs and arguments (`psmisc`):**
```bash
pstree -ap
```

- `[LOW]` **Search processes by full command line without `grep`:**
```bash
pgrep -fa "python3"
```
  *(Caveat: Avoid `ps aux | grep pattern`, which frequently matches the
  `grep` process itself. `pgrep` excludes itself by design.)*

### Windows Process Inspection Commands

- `[LOW]` **Quick list sorted by CPU (PowerShell):**
```powershell
Get-Process | Sort-Object CPU -Descending |
  Select-Object -First 15 Id, ProcessName, CPU, WS
```

- `[LOW]` **Inspect owning user (requires elevated PowerShell):**
```powershell
Get-Process -IncludeUserName |
  Select-Object Id, ProcessName, UserName
```

- `[LOW]` **Inspect `PPID`, `ExecutablePath`, and `CommandLine` (PS 5.1 & 7+):**
```powershell
Get-CimInstance Win32_Process |
  Select-Object ProcessId, ParentProcessId, Name,
    ExecutablePath, CommandLine |
  Format-Table -AutoSize
```
  - *PS 5.1 vs. PS 7+ Caveat:* `Get-Process` lacks a `.CommandLine`
    property in Windows PowerShell 5.1 (added in PowerShell 7+).
    `Get-CimInstance Win32_Process` works reliably on **both**.
  - *Privilege Caveat:* Without an elevated Administrator prompt,
    `CommandLine` and `ExecutablePath` silently return empty (`$null`)
    for elevated or system-owned processes.

- `[LOW]` **Inspect processes, owners, and hosted services (`cmd.exe`):**
```cmd
tasklist /v
tasklist /svc
```
  *(Use `tasklist /svc` to map generic `svchost.exe` PIDs back to the exact
  Windows services running inside each host process.)*

---

## 2.2 `/proc` Forensics (Linux Without Extra Tools)

On native Linux, `/proc` is a virtual kernel filesystem exposing live
process state without needing external packages.

*(WSL1 Caveat: WSL1 translates `/proc` over the Windows NT kernel. Basic
fields like `cmdline` and `status` work for WSL processes, while native
kernel socket tables, full file descriptors, and Windows-side processes
require Windows tools or a native Linux / WSL2 kernel.)*

- `[LOW]` **Read exact `argv` arguments (NUL-delimited in kernel):**
```bash
tr '\0' ' ' < /proc/<PID>/cmdline; echo
```

- `[LOW]` **Verify the real binary on disk vs. a spoofed process name:**
```bash
ls -l /proc/<PID>/exe
```
  *Forensic Signal:* If the symlink target ends with ` (deleted)`, the
  process is running a binary that was unlinked or upgraded on disk while
  still executing in memory.

- `[LOW]` **Check the process's current working directory:**
```bash
ls -l /proc/<PID>/cwd
```

- `[LOW]` **Inspect open file descriptors held by a PID:**
```bash
ls -l /proc/<PID>/fd
```
  *(Note: Inspecting `/proc/<PID>/exe`, `cwd`, `fd`, and `environ` for
  processes owned by another user requires `sudo`.)*

- `[LOW]` **Read process state, `PPid`, `Uid`, threads, and RSS memory:**
```bash
grep -E '^(Name|State|PPid|Uid|Threads|VmRSS):' /proc/<PID>/status
```

- `[LOW]` **Inspect inherited environment variables of a running PID:**
```bash
sudo tr '\0' '\n' < /proc/<PID>/environ
```
  *(Warning: Environment variables often contain secrets or API tokens.
  Avoid pasting raw `/proc/<PID>/environ` output into shared logs.)*

---

## 2.3 File Locks & Open Handles ("File In Use" / "Target Busy")

### Linux (`lsof` and `fuser`)
On Linux, deleting an open file removes its directory link, **not** its
disk blocks. The space stays allocated until the last holding process
closes its file descriptor or exits.

- `[LOW]` **List all files and sockets opened by a specific PID:**
```bash
sudo lsof -p <PID>
```

- `[LOW]` **Find what is holding files open inside a directory:**
```bash
sudo lsof +D /var/log
```
  *(Caveat: `+D` recursively walks the entire directory tree and can be
  slow on large filesystems. For mount points, prefer `sudo lsof +f --
  /mnt/data` or `fuser -vm`.)*

- `[LOW]` **Find deleted files still consuming disk space:**
```bash
sudo lsof +L1
```
  Matches open files with link count `< 1`. Look at the `SIZE/OFF`, `PID`,
  and `FD` (file descriptor) columns.

- `[HIGH]` **Reclaim disk space from a deleted open log without restart:**
```bash
sudo truncate -s 0 /proc/<PID>/fd/<FD_NUM>
```
  *Rule:* Use the numeric FD only (omit trailing access letters like `w` or
  `u` shown by `lsof`, e.g., use `4` if `lsof` shows `4w`). Only truncate
  append-only logs you understand; truncating active database files or
  memory-mapped binaries will corrupt data or crash the process.

- `[LOW]` **Identify processes blocking `umount` on a mount point:**
```bash
sudo fuser -vm /mnt/data
```

- `[CRITICAL]` **Kill every process holding a mount point open (`SIGKILL`):**
```bash
sudo fuser -km /mnt/data
```
  *Danger:* `-k` sends `SIGKILL` (`-9`) immediately by default unless you
  specify a gentler signal such as `-k -TERM`.

### Windows (Built-in Tools vs. Optional Sysinternals)

- `[LOW]` **Query open files via built-in `openfiles.exe` (Admin):**
```cmd
openfiles /query /v
```
  - *Critical Built-in Caveat:* Out of the box, `openfiles /query` only
    lists **remote files opened via Windows SMB shares**. It reports **no
    local file locks** unless local object tracking is enabled first.

- `[HIGH]` **Enable local handle tracking in `openfiles.exe` (needs reboot):**
```cmd
openfiles /local on
```
  *(Requires a full Windows reboot to take effect and adds global kernel
  tracking overhead. Disable afterward with `openfiles /local off` and
  reboot.)*

- `[LOW]` **Zero-install built-in handle search on Windows 10/11 (no reboot):**
  Run `resmon.exe` (Resource Monitor) -> open the **CPU** tab -> expand
  **Associated Handles** -> type the locked filename or folder into the
  search box to see the exact locking process and PID immediately.

- `[LOW]` **CLI handle search via Microsoft Sysinternals `handle.exe`:**
```cmd
handle.exe -a locked_file.log
```
  *(Note: `handle.exe` is an optional official Microsoft Sysinternals tool,
  not pre-installed in stock Windows.)*

---

## 2.4 Signals, Graceful Shutdown & Safe Termination

### Linux / POSIX Signals

| Signal | Number | Default Action | When To Use |
| :--- | :--- | :--- | :--- |
| `SIGHUP` | `1` | Terminate / Reload | Instruct daemons to reload config. |
| `SIGINT` | `2` | Terminate | Terminal interrupt (`Ctrl+C`). |
| `SIGTERM` | `15` | Terminate (catchable) | First choice; lets app flush/clean. |
| `SIGKILL` | `9` | Kernel kill (uncatchable) | Last resort; leaves temp/locks dirty. |

- `[HIGH]` **Request graceful shutdown first (`SIGTERM` is default):**
```bash
kill <PID>
```

- `[CRITICAL]` **Force immediate kernel termination (`SIGKILL`):**
```bash
kill -9 <PID>
```

- `[HIGH]` **Match and signal by pattern safely (`pgrep` first, then `pkill`):**
```bash
pgrep -fa "worker.py"
pkill -TERM -f "worker.py"
```
  *Self-Match Hazard:* Never run `pkill -f` blind, especially inside an
  SSH command or wrapper script whose own command line contains the
  pattern string. Always verify exact matching PIDs with `pgrep -fa`
  before running `pkill`.

### Windows Termination

- `[HIGH]` **Request graceful/standard termination by PID:**
```powershell
Stop-Process -Id <PID>
```
```cmd
taskkill /PID <PID>
```

- `[CRITICAL]` **Force-kill a process and its entire child tree:**
```cmd
taskkill /F /T /PID <PID>
```
  - `/F`: Forcefully terminates the process (no graceful save prompt).
  - `/T`: Terminates the target process **and** all child processes it
    spawned (essential when killing stuck build runners or browsers).

- `[CRITICAL]` **Force-stop by PID in PowerShell (skips confirmation):**
```powershell
Stop-Process -Id <PID> -Force
```

---

## 2.5 Field Triage Checklist: Stuck, Rogue, or Locking Process

1. **Identify by exact path and arguments, not name:**
   - Linux: `[LOW]` `ps -eo pid,ppid,user,stat,args --forest`
   - Windows: `[LOW]` `Get-CimInstance Win32_Process | Select ProcessId, ParentProcessId, CommandLine`
2. **Check Linux process state before killing:**
   - State `Z` -> inspect and address `PPID`, not the zombie.
   - State `D` -> check disk/NFS mount health; `kill -9` will block.
3. **Trace file or folder locks accurately:**
   - Linux: `[LOW]` `sudo lsof +L1` (deleted open files) or `sudo fuser -vm <path>`
   - Windows: `[LOW]` `resmon.exe` Associated Handles (immediate) or `openfiles /query /v` (SMB shares / post-reboot local tracking).
4. **Escalate termination cleanly:**
   - Linux: `kill <PID>` (`SIGTERM`) -> wait and verify -> `kill -9 <PID>` only if hung.
   - Windows: `taskkill /PID <PID>` -> `taskkill /F /T /PID <PID>` if children or hung UI block exit.
