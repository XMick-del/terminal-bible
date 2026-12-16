# The Terminal Bible — Edition 1.0
## Core Field Manual: CLI Execution, System Forensics & Incident Triage

**Edition:** 1.0 (Core Field Manual)
**Scope:** Linux / POSIX (Bash, Zsh) & Windows (PowerShell 5.1/7+, CMD)

---

### Why This Manual Exists
Most terminal guides teach memorized one-liners without explaining how the
shell or operating system actually executes them. When a command resolves to
the wrong binary, hangs on a locked file, silently drops `stderr`, or fails
inside `cron` or CI while working interactively, guesswork wastes hours.

This manual is built as a desktop reference for live diagnosis and safe
execution. Every section strips away filler and focuses on:
1. **What the OS and shell are actually doing** under the hood.
2. **Exact diagnostic commands** split cleanly by OS and shell.
3. **Operational risk before you press Enter.**

---

### Standardized Risk Badges
Every command, pattern, and technique in this book carries one of four risk
classifications:

| Badge | Operational Meaning | Execution Guidance |
| :--- | :--- | :--- |
| `[LOW]` | Read-only inspection or non-destructive lookup. | Safe to run in triage. |
| `[MODERATE]` | Mutates current shell session state only. | Resets when shell exits. |
| `[HIGH]` | Persists config changes or alters broad state. | Verify target before running. |
| `[CRITICAL]` | System-wide, elevated, or destructive action. | Double-check paths and flags. |

---

### OS & Shell Scope Rules
Never assume behavior transfers across shells or OS kernels. This manual
explicitly separates commands into:

- **Linux / POSIX (`bash`, `zsh`, `sh`):** Assumes standard GNU/Linux
  userland unless noted otherwise. Where `zsh` or POSIX `sh` diverges from
  `bash`, the difference is flagged explicitly.
- **Windows (`PowerShell` vs. `cmd.exe`):** Windows PowerShell 5.1,
  PowerShell 7+ (`pwsh`), and Command Prompt (`cmd.exe`) have different
  resolution pipelines, aliases, and exit-code semantics.
- **WSL1 / WSL2 Caveat:** Under WSL1, userland tools run against a Windows
  NT syscall translation layer rather than a native Linux kernel. Kernel
  forensics (`/proc`, socket inspection via `ss`, file locking, and native
  POSIX permissions on mounted Windows drives) behave differently on WSL1
  than on native Linux servers or WSL2.

---

### Empirical Honesty Standard
No terminal outputs, flags, or OS behaviors are fabricated in this manual.
Syntax examples show exact command patterns; documented exit codes and
behaviors reflect verified shell/OS specifications rather than simulated
logs. Where a command requires elevated privileges (`sudo` or Administrator)
or specific tool versions, it is stated directly.

---

### Edition 1.0 Blueprint
- **Chapter 1:** How Commands Actually Resolve & Execute
- **Chapter 2:** Process & Execution Forensics
- **Chapter 3:** Filesystem, Links & Permission Traps
- **Chapter 4:** Streams, Pipes & Quoting Rules
- **Chapter 5:** Network & Port Triage
- **Chapter 6:** 5 Live Incident Playbooks
