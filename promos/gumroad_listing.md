# Gumroad Launch Listings (Copy-Paste Ready)

## Product 1 (Lead-Magnet Wedge): Free Cheat Sheet
- **Name:** 12 Terminal Traps That Break Production (Linux & Windows)
- **URL Slug:** `traps` -> `https://michaelverse381.gumroad.com/l/traps`
- **Pricing:** `$0+` (Pay What You Want — allow customers to pay what they want, minimum `$0`, suggested `$3`)
- **Cover:** `cheat-sheet-cover-1280x720.png`
- **File:** `Terminal-Traps-Cheat-Sheet-Free.pdf`
- **Category / Tags:** `Education` / `Software Development` (`linux`, `windows`, `powershell`, `bash`, `cli`, `devops`)

### Product 1 Description (Paste Into Gumroad):
Most CLI mistakes do not happen because you forgot syntax. They happen
because the shell quietly resolved the wrong binary, truncated an
environment variable, or buffered/wiped a stream before reading it.

This free quick-reference excerpt from **The Terminal Bible — Edition 1.0**
gives you 12 high-frequency traps across **Linux/POSIX (`bash`, `zsh`, `sh`)**
and **Windows (`PowerShell 5.1/7+`, `cmd.exe`)**—every command tagged with an
operational risk badge (`[LOW]`, `[MODERATE]`, `[HIGH]`, `[CRITICAL]`).

**Inside this cheat sheet:**
- Why `which` misses aliases, functions, and Bash's hash cache (`type -a`)
- Why `setx PATH` silently deletes Windows PATH entries past 1024 chars
- How deleted files keep eating gigabytes of disk (`lsof +L1`)
- Why `cat file | sort > file` wipes your file to 0 bytes
- Why `sudo echo > /etc/hosts` fails (and the `sudo tee` fix)
- Windows Excluded Port Ranges (`WSAEACCES` when `netstat` shows nothing)

Want all 6 chapters + 5 Live Incident Playbooks? Grab **The Terminal Bible — Edition 1.0** at `https://michaelverse381.gumroad.com/l/terminal-bible`.

---

## Product 2 (Flagship): The Terminal Bible — Edition 1.0
- **Name:** The Terminal Bible — Edition 1.0
- **URL Slug:** `terminal-bible` -> `https://michaelverse381.gumroad.com/l/terminal-bible`
- **Pricing (2 Versions):**
  - **Version 1 — Edition 1.0 Manual (`$17`):** `The-Terminal-Bible-Edition-1.0.pdf`
  - **Version 2 — Field Bundle (`$19`):** `The-Terminal-Bible-Edition-1.0.pdf` + `Terminal-Traps-Cheat-Sheet-Free.pdf` + all Edition 1.x updates
- **Cover:** `gumroad-cover-1280x720.png`
- **Call to Action Button:** `I want this!` (or `Buy this`)
- **Tags:** `linux`, `powershell`, `bash`, `devops`, `sysadmin`, `terminal`

### Product 2 Description (Paste Into Gumroad):
**Stop guessing when the terminal breaks.**

*The Terminal Bible — Edition 1.0* is a zero-fluff desktop field manual
built for developers, automation builders, and operators who are tired of
blindly copy-pasting stack-overflow snippets without knowing what the shell
or operating system is actually doing underneath.

Every single command and technique is split cleanly between **Linux / POSIX
(`bash`, `zsh`, `sh`)** and **Windows (`PowerShell 5.1/7+`, `cmd.exe`)**,
carries an explicit risk badge (**`[LOW]`**, **`[MODERATE]`**, **`[HIGH]`**,
**`[CRITICAL]`**), and adheres to a strict empirical honesty standard—zero
fabricated outputs, zero filler chapters.

**What Is Inside (6 Chapters + Instant Desk Reference):**
- **Chapter 1: How Commands Actually Resolve & Execute** — `PATH`/`PATHEXT`,
  hash cache traps, `type -a` vs. `which`, PowerShell 5.1 vs. 7+ `curl`
  alias differences, exit codes (`$?`, `$LASTEXITCODE`, `PIPESTATUS`), and
  why `setx PATH` silently destroys Windows environments.
- **Chapter 2: Process & Execution Forensics** — `ps`, `Get-CimInstance`,
  `/proc/<PID>/` inspection, zombie (`Z`) vs. uninterruptible sleep (`D`),
  reclaiming deleted-but-open disk space (`lsof +L1`), Windows `resmon` /
  `openfiles` caveats, and safe signal escalation.
- **Chapter 3: Filesystem, Links & Permission Traps** — `stat` & inode
  exhaustion (`df -ih`), symlinks vs. hardlinks vs. NTFS junctions,
  directory `r`/`w`/`x` traps, `SUID`/`SGID`/`Sticky`, `chattr +i`,
  Windows `icacls` `DENY` precedence, and guarded destructive deletes.
- **Chapter 4: Streams, Pipes & Quoting Rules** — FD `0`/`1`/`2` order
  (`> file 2>&1` vs. `2>&1 > file`), block-buffering fixes, null-safe
  `find -print0 | xargs -0`, Unix byte streams vs. PowerShell `.NET`
  objects, PS 5.1 UTF-16LE traps, and quoting across Bash/PS/CMD.
- **Chapter 5: Network & Port Triage** — `ss`, `lsof -nP`,
  `Get-NetTCPConnection`, Windows Excluded Port Ranges (`WSAEACCES`),
  `dig` vs. `getent` vs. `Resolve-DnsName`, TCP refusal vs. timeout, and
  `curl -v` / OpenSSL SNI inspection.
- **Chapter 6: 5 Live Incident Playbooks** — Step-by-step triage for:
  1. Port Already In Use
  2. Disk Full With Free Space (`ENOSPC`)
  3. Runaway High-CPU / Hung Process
  4. Suspicious Outbound Connection
  5. "Works Interactively, Fails In Cron / CI / Sudo / Task Scheduler"

Instant PDF download. Keep it open beside your terminal.
