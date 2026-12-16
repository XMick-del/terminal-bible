# Chapter 6: 5 Live Incident Playbooks

Theory only matters under time pressure. Each playbook below ties
Chapters 1 through 5 into an ordered triage sequence: confirm the
symptom, rule out false causes, isolate safely, and fix cleanly.

---

## 6.1 Playbook 1: Port Already In Use (`EADDRINUSE` / `WSAEACCES`)

**Symptom:** Service crashes on startup with `Address already in use` or
Windows `An attempt was made to access a socket in a way forbidden by its
access permissions`.

**Likely Root Causes:**
1. An earlier instance or orphaned child process is still bound.
2. A reverse proxy, container runtime, or system service owns the port.
3. *(Windows)* Hyper-V / WinNAT / WSL2 reserved the port range, or
   `HTTP.sys` (`PID 4`) owns it.

### Linux Triage & Resolution
1. `[LOW]` **Identify exact listening socket and PID:**
```bash
sudo ss -tulpn | grep ':8000'
sudo lsof -nP -iTCP:8000 -sTCP:LISTEN
```
2. `[LOW]` **Inspect the owning process and parent before acting:**
```bash
ps -fp <PID>
```
3. `[HIGH]` **Stop cleanly via service manager or `SIGTERM`:**
```bash
sudo systemctl stop <service_name>
kill <PID>
```
4. `[CRITICAL]` **Force stop only if hung after verifying no active writes:**
```bash
kill -9 <PID>
```
5. `[LOW]` **Verify the port is free before restarting:**
```bash
sudo ss -tulpn | grep ':8000'
```

### Windows Triage & Resolution
1. `[LOW]` **Check active TCP listeners and map PID to process:**
```cmd
netstat -ano | findstr ":8000"
tasklist /FI "PID eq <PID>"
```
2. `[LOW]` **If `netstat` shows NOTHING yet bind fails, check exclusions:**
```cmd
netsh interface ipv4 show excludedportrange protocol=tcp
```
   - If your port sits inside an excluded block, move your app to an
     unreserved port rather than fighting Windows dynamic reservations.
   - If `netstat` shows **PID 4 (`System`)**, inspect `HTTP.sys` bindings
     with `[LOW]` `netsh http show servicestate`.
3. `[HIGH]` **Stop an unintended user/dev process cleanly:**
```powershell
Stop-Process -Id <PID>
```
```cmd
taskkill /F /T /PID <PID>
```
   *(Treat `taskkill /F /T` as `[CRITICAL]` when killing service trees.)*

---

## 6.2 Playbook 2: The "Disk Full" Mystery (`ENOSPC` With Free Space)

**Symptom:** Writes fail with `No space left on device`, yet `df -h` (or
File Explorer) still appears to show gigabytes available.

**Likely Root Causes:**
1. Deleted-but-open files whose disk blocks stay pinned by a running PID.
2. Inode exhaustion (`100%` `IUse%`) from millions of tiny files.
3. *(Linux)* Files hidden underneath an active mount point.
4. *(Windows)* Unbounded WSL2/Docker `.vhdx` virtual disks or shadow copies.

### Linux Triage & Resolution
1. `[LOW]` **Check BOTH block capacity and inode exhaustion:**
```bash
df -hT
df -ih
```
2. `[LOW]` **Find deleted files still pinned open by running processes:**
```bash
sudo lsof +L1
```
3. `[LOW]` **Find top space consumers on a single filesystem (`-x`):**
```bash
sudo du -xhd 1 /var | sort -h
```
   *(Passing `-x` prevents `du` from crossing into mounted volumes or
   virtual filesystems like `/proc`.)*
4. **Resolve by root cause:**
   - **Deleted open file (`lsof +L1`):** `[HIGH]` Restart the holding
     service (`sudo systemctl restart <svc>`) so it releases the FD—or,
     for append-only logs only, truncate via proc FD:
```bash
sudo truncate -s 0 /proc/<PID>/fd/<FD_NUM>
```
   - **Inode exhaustion (`df -ih` near 100%):** Preview first `[LOW]`, then
     delete safely `[HIGH]`:
```bash
find /tmp/spool -type f -name "*.tmp" -print | head -n 20
find /tmp/spool -type f -name "*.tmp" -print0 | xargs -0 -r rm --
```

### Windows Triage & Resolution
1. `[LOW]` **Check volume free space and Volume Shadow Copy usage:**
```powershell
Get-PSDrive -PSProvider FileSystem
```
```cmd
vssadmin list shadowstorage
```
2. `[LOW]` **Locate largest folders or bloated `.vhdx` disk images:**
```powershell
Get-ChildItem "$env:LOCALAPPDATA" -Recurse -Filter "*.vhdx" -EA 0 |
  Select-Object FullName, @{N='GB';E={[math]::Round($_.Length/1GB,2)}}
```
3. `[LOW]` **Dry-run cleanup before deleting temp/artifact directories:**
```powershell
Remove-Item "C:\Temp\old_builds\*" -Recurse -WhatIf
```

---

## 6.3 Playbook 3: Runaway High-CPU or Hung Process

**Symptom:** System fans roar, SSH or UI lags, or a background worker
freezes indefinitely.

**Likely Root Causes:**
1. Tight CPU loop (`R` state) or forked child-worker storm.
2. Uninterruptible I/O hang (`D` state—high load average, low `%CPU`).
3. Unreaped zombie (`Z` state) left by a broken parent process.

### Linux Triage & Resolution
1. `[LOW]` **Rank top CPU consumers and inspect `STAT` + `PPID`:**
```bash
ps -eo pid,ppid,user,stat,%cpu,%mem,args --sort=-%cpu | head -n 16
```
2. `[LOW]` **Verify the real binary and working directory of the offender:**
```bash
ls -l /proc/<PID>/exe /proc/<PID>/cwd
```
3. **Act according to `STAT`:**
   - **State `R` / `S`:** `[HIGH]` Send `SIGTERM` first (`kill <PID>`).
     Wait and re-check `ps`. Use `[CRITICAL]` `kill -9 <PID>` only if it
     refuses to exit.
   - **State `Z` (Zombie):** Do not kill `<PID>` (already dead). Inspect
     and address `<PPID>` instead.
   - **State `D` (I/O Sleep):** `kill -9` will block until storage recovers.
     Check disk/NFS mount health (`dmesg -T | tail -n 30` `[LOW]`).

### Windows Triage & Resolution
1. `[LOW]` **Rank top processes by cumulative CPU and working set:**
```powershell
Get-Process | Sort-Object CPU -Descending |
  Select-Object -First 12 Id, ProcessName, CPU, WS
```
2. `[LOW]` **Inspect parent PID, binary path, and full command line:**
```powershell
Get-CimInstance Win32_Process -Filter "ProcessId=<PID>" |
  Select-Object ProcessId, ParentProcessId, ExecutablePath, CommandLine
```
   *(Run elevated as Administrator when inspecting system/elevated PIDs.)*
3. `[HIGH]` **Terminate gracefully, escalating to tree-kill if stuck:**
```powershell
Stop-Process -Id <PID>
```
```cmd
taskkill /F /T /PID <PID>
```

---

## 6.4 Playbook 4: Suspicious Outbound Connection

**Symptom:** An unexpected remote IP/port appears in firewall alerts,
bandwidth monitors, or routine socket checks.

**Likely Root Causes:**
1. Compromised package, post-install script, or unauthorized binary.
2. Legitimate background updater, telemetry agent, or misconfigured sync.

### Linux Triage & Containment
1. `[LOW]` **List all established outbound TCP sockets with owning PIDs:**
```bash
sudo ss -tanp state established
```
2. `[LOW]` **Fingerprint the binary BEFORE killing (do not erase clues):**
```bash
ls -l /proc/<PID>/exe /proc/<PID>/cwd
sha256sum /proc/<PID>/exe
ps -fp <PID>
```
3. `[HIGH]` **Freeze the process in memory to halt traffic safely:**
```bash
sudo kill -STOP <PID>
```
   *(Unlike `kill -9`, `SIGSTOP` pauses execution immediately while
   keeping `/proc/<PID>/` open for inspection.)*
4. `[HIGH]` **Terminate after collecting binary path, hash, and `PPID`:**
```bash
sudo kill <PID>
```
5. `[CRITICAL]` **Block outbound traffic if malicious & rotate secrets:**
   Add an outbound firewall rule (`sudo ufw deny out to <REMOTE_IP>`),
   remove persistence (`crontab -l`, `systemctl list-unit-files`), and
   rotate any API keys or SSH keys accessible to that user account.

### Windows Triage & Containment
1. `[LOW]` **List established connections and owning processes:**
```powershell
Get-NetTCPConnection -State Established |
  Select-Object LocalPort, RemoteAddress, RemotePort, OwningProcess |
  Sort-Object RemoteAddress
```
2. `[LOW]` **Inspect binary path, command line, and SHA-256 hash:**
```powershell
$p = Get-CimInstance Win32_Process -Filter "ProcessId=<PID>"
$p | Select-Object ProcessId, ParentProcessId, ExecutablePath, CommandLine
Get-FileHash $p.ExecutablePath -Algorithm SHA256
```
3. `[CRITICAL]` **Kill process tree and block outbound IP in Firewall:**
```cmd
taskkill /F /T /PID <PID>
```
```powershell
New-NetFirewallRule -DisplayName "Block-Suspicious-Out" `
  -Direction Outbound -RemoteAddress "<REMOTE_IP>" -Action Block
```
   *(Requires elevated Administrator PowerShell. Rotate any exposed
   credentials immediately after containment.)*

---

## 6.5 Playbook 5: "Works Interactively, Fails In Cron / CI / Sudo"

**Symptom:** A command executes cleanly in your terminal, then fails with
`exit 127` (`command not found`) or missing modules inside `cron`, `sudo`,
CI runners, or Windows Task Scheduler.

**Likely Root Causes:**
1. Non-interactive shells skip `~/.bashrc` and `~/.profile`.
2. `sudo` resets `$PATH` to `secure_path`.
3. Windows Task Scheduler / Services (`SYSTEM`) read `Machine PATH` only,
   ignoring your `User PATH`.

### Linux Triage & Fix
1. `[LOW]` **Verify where the working binary actually lives:**
```bash
type -a python3
```
2. `[LOW]` **Inspect the exact `PATH` inside the failing context:**
```bash
sudo env | grep '^PATH='
```
   *(For `cron`, log `env > /tmp/cron_env.txt` once inside the job.)*
3. `[MODERATE]` **Fix deterministically (never rely on `~/.bashrc`):**
   - Call absolute paths (`/usr/local/bin/tool` or `/opt/venv/bin/python`).
   - Declare an explicit `PATH=...` line at the top of the crontab or
     systemd `Environment="PATH=..."` unit directive.

### Windows Triage & Fix
1. `[LOW]` **Compare `Machine` vs. `User` `PATH` scopes (PowerShell):**
```powershell
[Environment]::GetEnvironmentVariable("Path", "Machine") -split ';'
[Environment]::GetEnvironmentVariable("Path", "User") -split ';'
```
2. `[HIGH]` **Fix scheduled tasks / services cleanly:**
   - Use full quoted executable paths (`"C:\tools\bin\app.exe"`) in Task
     Scheduler actions, OR add shared system tools to `Machine PATH` via
     `.NET` (never `setx.exe`). Restart services/terminals afterward so
     they reload the updated registry environment.

---

## 6.6 Edition 1.0 Instant Desk Reference

| Incident Symptom | First Linux Command (`[LOW]`) | First Windows Command (`[LOW]`) |
| :--- | :--- | :--- |
| Wrong binary runs | `type -a <cmd>` | `Get-Command -All <cmd>` |
| Port already in use | `sudo ss -tulpn` | `netstat -ano` |
| File locked / busy | `sudo lsof +L1` | `resmon.exe` (Handles) |
| Permission denied | `stat -c '%a %U:%G' <p>` | `icacls "<path>"` |
| Connection failed | `nc -vz -w 3 <h> <p>` | `Test-NetConnection <h> -Port <p>` |
| Cron / task `not found` | `sudo env \| grep PATH` | `[Environment]::GetEnvironmentVariable` |
