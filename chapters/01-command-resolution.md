# Chapter 1: How Commands Actually Resolve & Execute

When you type a bare command such as `python`, `curl`, or `ls` and press
Enter, the shell does not immediately scan your disk. It runs an internal
resolution pipeline. The first match wins and stops all further lookup.

---

## 1.1 The Command Resolution Pipeline

### Linux / POSIX (`bash`, `zsh`, `sh`)
In standard interactive **Bash**, a simple command resolves in this order:

1. **Slash Bypass:** If the command contains any `/` (such as `./run.sh` or
   `/usr/bin/curl`), the shell skips aliases, functions, built-ins, and
   `PATH` scans, passing the path directly to the kernel (`execve`).
2. **Alias Expansion:** Applies only to the first word of a simple command.
   Enabled by default in interactive shells; disabled in non-interactive
   scripts unless forced (`shopt -s expand_aliases` in Bash).
3. **Shell Function:** Functions defined in the current shell memory.
4. **Shell Built-in:** Commands compiled into the shell binary (`cd`,
   `echo`, `export`, `pwd`, `test`).
   - *POSIX Mode Caveat:* When Bash runs in POSIX mode (`set -o posix` or
     invoked as `sh`), POSIX special built-ins (`:`, `.`, `break`,
     `continue`, `eval`, `exec`, `exit`, `export`, `readonly`, `return`,
     `set`, `shift`, `trap`, `unset`) resolve **before** shell functions.
5. **Hash Table Cache:** Bash and Zsh cache resolved disk paths of external
   binaries in memory to avoid repeated `PATH` scans.
   - *Stale Cache Trap:* If `/usr/bin/python` is cached and you later
     install a binary into `/usr/local/bin/python` (earlier in `PATH`),
     the shell keeps running the cached path until the hash is cleared.
6. **`$PATH` Scan:** Directories are scanned strictly left-to-right. The
   first matching file with execute permission (`+x`) runs in a child
   process.
7. **Failure / Handler:** If `command_not_found_handle` (Bash) or
   `command_not_found_handler` (Zsh) exists, it runs; otherwise the shell
   returns exit code `127`.

### Windows (`PowerShell` vs. `cmd.exe`)
Windows ships two shells with opposite resolution and security rules.

**PowerShell (`Windows PowerShell 5.1` and `PowerShell 7+ / pwsh`):**
1. **Explicit Path:** Paths containing `\` or `/` run directly. PowerShell
   refuses to execute binaries or `.ps1` scripts in the current directory
   by bare name; you must prefix `.\tool.exe` unless `.` is in `$env:PATH`.
2. **Alias:** Session aliases (`ls` -> `Get-ChildItem`, `where` ->
   `Where-Object`). PowerShell aliases map names only and cannot bundle
   flags or arguments.
   - *Version Caveat:* Windows PowerShell 5.1 maps `curl` and `wget` as
     aliases for `Invoke-WebRequest`. PowerShell 7+ removed those aliases
     so `curl` resolves directly to `curl.exe` on `$env:PATH`.
3. **Function:** Functions loaded in the `Function:` provider drive.
4. **Cmdlet:** Compiled .NET commands (such as `Get-Process`).
5. **External Executable / Script:** Scanned left-to-right across
   `$env:PATH`, matching extensions in `$env:PATHEXT` order (default:
   `.COM;.EXE;.BAT;.CMD;.VBS;.VBE;.JS;.JSE;.WSF;.WSH;.MSC`).

**Command Prompt (`cmd.exe`):**
1. **Internal Built-in:** Hardcoded commands (`dir`, `echo`, `cd`, `set`,
   `copy`, `type`) always run first and cannot be overridden via `%PATH%`.
2. **Current Working Directory (CWD) First:** `cmd.exe` searches the
   current folder **before** `%PATH%`.
   - *Hijacking Hazard:* An unexpected `git.exe` or `curl.bat` sitting in
     your current directory executes instead of the system binary when
     invoked from `cmd.exe`.
3. **`%PATH%` + `%PATHEXT%` Scan:** Searches directories left-to-right,
   testing `%PATHEXT%` extensions in order.

*(Note: GUI launchers and `Win+R` also consult the Windows Registry
`App Paths` key under `HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\
App Paths`, which CLI shells ignore unless invoked via `Start-Process` or
`start`.)*

---

## 1.2 Diagnostic Resolution Tools (Stop Trusting `which`)

### Why `which` Lies on Linux
In Bash on most Linux distributions, `which` is an external binary
(`/usr/bin/which`), not a built-in. A child process cannot read its parent
shell's memory, so external `which` is blind to aliases, shell functions,
built-ins, and the shell's hash cache.
- *Zsh Exception:* In **Zsh**, `which` is a shell built-in (equivalent to
  `whence -c`) and does see aliases and functions, creating misleading
  habits when moving between Zsh and Bash.

### Linux / POSIX Resolution Commands

- `[LOW]` **Show every matching target in exact Bash resolution order:**
```bash
type -a python3
```

- `[LOW]` **Print resolution category only in Bash** (`alias`, `keyword`,
  `function`, `builtin`, or `file`):
```bash
type -t ls
```

- `[LOW]` **POSIX-portable resolution check** (`sh`, `dash`, `bash`, `zsh`):
```bash
command -v grep
command -V grep
```

- `[LOW]` **Zsh native inspection (`whence`):**
```zsh
whence -ca grep   # All matches + function definitions
whence -w grep    # Category only (alias, builtin, function, command)
whence -p grep    # Forces $PATH scan, skipping aliases and functions
```

- `[LOW]` **Inspect Bash hash table cache:**
```bash
hash -t python3   # Prints cached path for python3
hash              # Lists all cached commands and hit counts
```

- `[MODERATE]` **Clear stale hash table cache after installing tools:**
```bash
hash -r           # Bash: clears entire hash table
hash -d python3   # Bash: drops a single cached entry
rehash            # Zsh: rebuilds command hash table
```

### Windows Resolution Commands

- `[LOW]` **Inspect all matching commands in PowerShell precedence order:**
```powershell
Get-Command -All python
```
  The top entry in the output is the target that executes.

- `[LOW]` **Inspect resolved command type and source cleanly:**
```powershell
Get-Command curl | Select-Object CommandType, Name, Source
```

- `[LOW]` **Inspect active PowerShell aliases:**
```powershell
Get-Alias ls, where
```

- `[LOW]` **Locate binaries via `%PATH%` and `%PATHEXT%`:**
```cmd
where.exe python
```
  - *PowerShell Trap:* Typing bare `where` inside PowerShell invokes the
    `Where-Object` alias. Always include `.exe` (`where.exe`).
  - *CWD Behavior:* `where.exe` checks the current working directory
    first, then `%PATH%`, and ignores PowerShell aliases and cmdlets.

### Bypassing Shadows Without Breaking Your Session

| Goal | Linux / POSIX | Windows PowerShell | Risk |
| :--- | :--- | :--- | :--- |
| Bypass alias only | `\ls` or `'ls'` | Use real cmdlet/exe name | `[LOW]` |
| Bypass alias & function | `command ls` | `ModuleName\CmdletName` | `[LOW]` |
| Force shell built-in | `builtin cd` | `ModuleName\CmdletName` | `[LOW]` |
| Force binary on disk | `/bin/ls` or `env ls` | `& "C:\Path\tool.exe"` | `[LOW]` |
| Drop alias in session | `unalias ls` | `Remove-Item Alias:curl` | `[MODERATE]` |

---

## 1.3 `PATH`, `PATHEXT`, and Resolution Traps

### Inspecting `PATH` Cleanly

- `[LOW]` **Print one `PATH` entry per line (Bash/Zsh):**
```bash
printf '%s\n' "$PATH" | tr ':' '\n'
```

- `[LOW]` **Print one `PATH` entry per line (PowerShell):**
```powershell
$env:PATH -split ';'
```

- `[LOW]` **Inspect `PATH` and `PATHEXT` (CMD):**
```cmd
echo %PATH%
echo %PATHEXT%
```

### Five High-Frequency `PATH` Traps

1. **POSIX Empty Segment (`::`):** A leading colon (`:/usr/bin`), trailing
   colon (`/usr/bin:`), or double colon (`/usr/bin::/bin`) in `$PATH` is
   interpreted by POSIX shells as `.` (current working directory). Never
   leave empty segments when appending to `$PATH`.
2. **`sudo` `PATH` Reset (`secure_path`):** On most Linux distributions,
   `sudo` replaces your user `$PATH` with a hardened `secure_path` from
   `/etc/sudoers`. Tools in `~/.local/bin` or a language virtualenv work
   under your user account and fail with exit `127` under `sudo`.
3. **Windows `Machine` + `User` Merge Order:** Windows constructs process
   `PATH` by concatenating `Machine PATH` + `;` + `User PATH`. System
   directories always win over User directories. Installing a newer tool
   into your User profile will not override an older copy in
   `C:\Windows\System32` or system-wide `Program Files`.
4. **Windows `WindowsApps` Stubs:** `%LOCALAPPDATA%\Microsoft\WindowsApps`
   contains zero-byte execution-alias reparse points (such as `python.exe`
   and `python3.exe`) that launch the Microsoft Store unless disabled in
   Windows App Execution Aliases or shadowed by an earlier `PATH` entry.
5. **WSL `PATH` Interoperability:** By default, WSL appends Windows
   `PATH` directories to the Linux `$PATH`. This lets you run `cmd.exe`
   or `powershell.exe` from WSL, but it also slows failed lookups and can
   expose unexpected `.exe` targets across OS boundaries.

---

## 1.4 Exit Codes & Pipeline Status Semantics

Every process returns an integer exit status to its parent on exit. `0`
indicates success; any non-zero status signals failure or termination.

### Linux / POSIX Exit Codes
POSIX exit statuses are 8-bit unsigned integers (`0` to `255`). Return
values above `255` wrap modulo `256`.

| Code | Standard Meaning | Primary Triage Action |
| :--- | :--- | :--- |
| `0` | Success | Proceed. |
| `1` | General failure | Inspect `stderr` or logs. |
| `2` | Invalid syntax / built-in misuse | Check flags, quoting, arg count. |
| `126` | Found on disk, cannot execute | Check `+x`, `noexec`, `#!`, arch. |
| `127` | Command not found | Check `$PATH`, hash, shared libs. |
| `128+N` | Terminated by signal `N` | `130`=SIGINT, `137`=SIGKILL, `143`=SIGTERM. |

- `[LOW]` **Read last exit status (Bash/Zsh):**
```bash
echo $?
```
  *Trap:* Running `echo $?` overwrites `$?` with `0` (echo's own exit code).
  Capture it immediately (`rc=$?`) before testing or printing.

- `[LOW]` **Inspect every stage of a pipeline:**
  By default, `cmd1 | cmd2` sets `$?` to `cmd2`'s status only. If `cmd1`
  fails and `cmd2` exits `0`, `$?` reports `0`.
```bash
# Bash (0-indexed array)
printf '%s\n' "${PIPESTATUS[@]}"
```
```zsh
# Zsh (1-indexed array)
printf '%s\n' $pipestatus
```

- `[MODERATE]` **Make pipelines fail on the rightmost non-zero stage:**
```bash
set -o pipefail
```

### Windows Status Semantics (`$?`, `$LASTEXITCODE`, `%ERRORLEVEL%`)

| Variable | Scope / Type | Tracks | Primary Trap |
| :--- | :--- | :--- | :--- |
| `$?` | PS Boolean | Last PS operation | Reading `$LASTEXITCODE` resets `$?` to `$true`. |
| `$LASTEXITCODE` | PS Int32 | Last native `.exe`/`.cmd` | PS cmdlets do not reset it; stays stale. |
| `%ERRORLEVEL%` | CMD Int32 | Last CMD op or `exit /b` | `set ERRORLEVEL=0` permanently shadows it. |

- `[LOW]` **Check native executable status reliably in PowerShell:**
```powershell
where.exe cmd.exe
$LASTEXITCODE
```
  *(Caveat: Redirecting native `stderr` via `2>&1` in Windows PowerShell
  5.1 can flip `$?` to `$false` even when `$LASTEXITCODE` is `0`.)*

- `[LOW]` **Check exit status in CMD:**
```cmd
echo %ERRORLEVEL%
```
  *(Caveat: Inside `cmd.exe` `for` loops or parenthesized `if (...)`
  blocks, `%ERRORLEVEL%` expands at parse time. Use `setlocal
  EnableDelayedExpansion` and `!ERRORLEVEL!` inside blocks.)*

---

## 1.5 Environment Precedence, Scope & Startup Files

### Inheritance Law (Both OS Families)
Environment variables flow **downward only**. Child processes receive a
copy of the parent's exported environment and cannot mutate the parent's
`PWD` or `PATH`. That is why `cd`, `export`, and virtual-environment
activators must run inside the active shell via built-ins, `source` / `.`
(POSIX), or dot-sourcing `. .\script.ps1` (PowerShell).

### Linux / POSIX Variable & Startup Precedence
1. **Inline prefix (`VAR=val cmd`):** Applies to `cmd`'s child process
   only. *(POSIX mode caveat: prefixing a POSIX special built-in leaks
   the variable into the current shell.)*
2. **Shell-local (`VAR=val`):** Current shell only; invisible to children.
3. **Exported (`export VAR=val`):** Current shell and future children.

**Startup File Precedence (Why Cron & CI Differ From Interactive Shells):**
- **Interactive Login** (SSH, `su -`, `bash -l`): Reads `/etc/profile`,
  then the first existing file of `~/.bash_profile`, `~/.bash_login`, or
  `~/.profile`.
- **Interactive Non-Login** (desktop terminal windows): Skips profile
  files and reads `/etc/bash.bashrc` (distro-dependent) and `~/.bashrc`.
- **Non-Interactive** (scripts, `cron`, CI runners, `ssh host cmd`):
  Reads **neither** `~/.profile` nor `~/.bashrc`. It reads only `$BASH_ENV`
  if explicitly set.

### Windows Scope Hierarchy & The `setx` Truncation Hazard
Windows stores environment variables across three scopes:
1. **`Process`** (active shell memory; highest precedence while open)
2. **`User`** (`HKCU\Environment`)
3. **`Machine`** (`HKLM\SYSTEM\CurrentControlSet\Control\Session Manager\
   Environment`)

- `[MODERATE]` **Update `PATH` for the current PowerShell session only:**
```powershell
$env:PATH = "C:\tools\bin;$env:PATH"
```

- `[MODERATE]` **Update `PATH` for the current CMD session only:**
```cmd
set "PATH=C:\tools\bin;%PATH%"
```
  *(Quoting the full `VAR=VAL` pair prevents trailing spaces from entering
  the variable value.)*

- `[CRITICAL]` **NEVER run `setx.exe` to update `PATH`:**
```cmd
:: HAZARDOUS PATTERN - DO NOT USE
setx PATH "%PATH%;C:\tools\bin"
```
  `setx.exe` silently truncates values at **1024 characters** and writes
  the combined `Machine+User` string back into `User PATH`, permanently
  destroying entries beyond character 1024.

- `[HIGH]` **Persist a `User` `PATH` addition safely in PowerShell:**
```powershell
$target = "C:\tools\bin"
$user = [Environment]::GetEnvironmentVariable("Path", "User")
$parts = if ($user) { $user -split ';' } else { @() }
if ($parts -notcontains $target) {
  $next = ($parts + $target) -join ';'
  [Environment]::SetEnvironmentVariable("Path", $next, "User")
}
```
  *(Registry writes do not refresh already-open terminals. Open a new
  shell or also update `$env:PATH` in the active session.)*

---

## 1.6 Field Triage Checklist: "Wrong Binary" or "Not Found"

Run these checks in order before reinstalling anything:

1. **Check what the shell actually resolves right now:**
   - Bash: `[LOW]` `type -a <cmd>`
   - Zsh: `[LOW]` `whence -ca <cmd>`
   - PowerShell: `[LOW]` `Get-Command -All <cmd>`
   - CMD: `[LOW]` `where.exe <cmd>`
2. **Rule out stale path cache (Linux/POSIX):**
   - `[LOW]` `hash -t <cmd>` -> if stale, run `[MODERATE]` `hash -r`
     (Bash) or `rehash` (Zsh).
3. **Rule out CWD hijacking (Windows CMD):**
   - `[LOW]` Run `dir` in the active folder for stray `.exe`/`.bat`/`.cmd`
     files matching your command name.
4. **Separate lookup failure from execution failure (Linux):**
   - Exit `127` means missing binary or missing dynamic linker; exit `126`
     means found on disk but blocked by `+x`, `noexec`, `#!`, or arch.
5. **Verify non-interactive `PATH`:**
   - If a tool works interactively but fails in `cron`, `sudo`, or CI,
     inspect `PATH` directly inside that execution context.
