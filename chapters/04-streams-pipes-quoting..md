# Chapter 4: Streams, Pipes & Quoting Rules

Most broken one-liners fail before the target program ever executes: the
shell opens a redirect in the wrong order, truncates an input file before
reading it, buffers a pipe into silence, or strips/expands quotes across
shell boundaries.

---

## 4.1 File Descriptors (`0`, `1`, `2`) & Redirection Order

### Linux / POSIX Standard File Descriptors
- **`0` (`stdin`):** Standard input stream.
- **`1` (`stdout`):** Normal output stream (`>` is shorthand for `1>`).
- **`2` (`stderr`):** Diagnostic and error stream (`2>`).

### The Order-of-Redirection Trap (Left-to-Right Evaluation)
POSIX shells evaluate redirections strictly **left to right**. Changing the
order changes where `stderr` goes.

- `[MODERATE]` **Redirect both `stdout` and `stderr` to a file (portable):**
```sh
my_cmd > run.log 2>&1
```
  Step 1 points FD `1` to `run.log`. Step 2 points FD `2` to FD `1`'s
  current destination (`run.log`). Both streams land in `run.log`.

- `[MODERATE]` **Discard `stdout` while piping ONLY `stderr` into `grep`:**
```sh
my_cmd 2>&1 >/dev/null | grep -i "error"
```
  Step 1 points FD `2` to the pipe (FD `1`'s target before redirection).
  Step 2 redirects FD `1` to `/dev/null`, leaving FD `2` attached to the
  pipe.

- `[MODERATE]` **Avoid Bash `&>` inside `/bin/sh`, `cron`, or `Makefile`:**
  In Bash and Zsh, `cmd &> out.log` redirects both `1` and `2`. In POSIX
  `sh` (`dash`), `&` means **run in background**, causing `cmd` to detach
  silently while `> out.log` is parsed separately. Always write
  `> out.log 2>&1` in portable scripts.

### The Truncate-Before-Read Trap
The shell opens `>` output targets and truncates them to `0` bytes **before**
spawning any command in the pipeline.

- `[HIGH]` **BROKEN pattern (wipes `data.txt` empty before reading):**
```sh
sort data.txt > data.txt
cat data.txt | grep "ok" > data.txt
```

- `[MODERATE]` **Safe in-place pattern (explicit `-o` or atomic temp):**
```sh
sort -o data.txt data.txt
grep "ok" data.txt > data.txt.tmp && mv data.txt.tmp data.txt
```

### Here-Documents (`<<`) & Literal vs. Expanded Blocks
- `[LOW]` **Expanded vs. literal here-document (`bash`, `zsh`, `sh`):**
```sh
cat <<'EOF'
Literal $USER and $(date) are NOT expanded here.
EOF
```
  Omitting single quotes (`<<EOF`) expands `$VAR` and `$(cmd)` inside the
  body. Use `<<'EOF'` whenever generating config files or remote scripts.
  *(Note: Here-strings `cmd <<< "text"` work in Bash/Zsh, not POSIX `sh`.)*

---

## 4.2 Buffering Traps, `tee` & Null-Safe Pipelines

### Why Long Pipelines Appear Frozen (Block Buffering)
Programs using C `stdio` or Python I/O automatically switch from
**line-buffered** mode (flushes every newline when writing to a terminal)
to **block-buffered** mode (holds 4 KB–8 KB before flushing when writing to
a pipe or file).

- `[LOW]` **Force immediate line flushing across piped filters:**
```bash
tail -f app.log | grep --line-buffered "ERROR" | tee hits.log
stdbuf -oL ./custom_c_tool | grep --line-buffered "WARN"
python3 -u worker.py | tee worker.log
```
  *(Caveat: `stdbuf` is GNU coreutils and works only on dynamically linked
  binaries using `libc` `stdio`, not Go/static binaries.)*

### The `sudo` Redirection Trap & `tee`
Running `sudo echo "127.0.0.1 dev" > /etc/hosts` fails with `Permission
denied` because your **unprivileged** parent shell opens `> /etc/hosts`
before `sudo` even launches.

- `[HIGH]` **Write or append privileged files cleanly via `sudo tee`:**
```bash
printf '%s\n' "127.0.0.1 dev.local" | sudo tee -a /etc/hosts >/dev/null
```

### Null-Safe Pipelines (`find` + `xargs`)
Standard `find . | xargs rm` breaks on filenames with spaces, quotes, or
newlines—potentially passing partial words as separate filenames.

- `[HIGH]` **Safe null-delimited pipeline (GNU `find` & `xargs`):**
```bash
find /tmp/cache -type f -name "*.tmp" -print0 | xargs -0 -r rm --
```
  (`-r` / `--no-run-if-empty` skips running `rm` if zero files match.)

- `[HIGH]` **POSIX-portable alternative (no `xargs` needed):**
```sh
find /tmp/cache -type f -name "*.tmp" -exec rm -- {} +
```

---

## 4.3 Unix Byte Streams vs. PowerShell Object Pipelines

| Dimension | Linux / POSIX Shells | PowerShell (`5.1` & `7+`) |
| :--- | :--- | :--- |
| Pipe payload | Raw byte / text lines | Live .NET objects |
| Parsing model | `awk`/`cut`/`sed`/`jq` | Property access (`$_.Name`) |
| Redirect default | Raw bytes as emitted | PS 5.1: UTF-16LE! PS 7+: UTF-8 |
| Formatting rule | Format any time | `Format-*` strictly last |

### PowerShell's 6 Streams (`1`–`6`)
PowerShell separates output across six numbered streams:
- `1` **Success** (pipeline output) | `2` **Error** | `3` **Warning**
- `4` **Verbose** | `5` **Debug** | `6` **Information** (`Write-Host`)

- `[LOW]` **Capture all PowerShell streams into a variable or log:**
```powershell
$all = Invoke-MyTask *>&1
```

- `[LOW]` **Filter and project objects before display:**
```powershell
Get-Process | Where-Object CPU -gt 10 |
  Select-Object Id, ProcessName, CPU
```

- **The `Format-Table` Pipeline Trap:** Running `Format-Table` (`ft`) or
  `Format-List` (`fl`) destroys the original .NET objects and emits
  internal formatting objects. Never pipe `Format-*` into `Export-Csv`,
  `ConvertTo-Json`, or `Where-Object`.
- **The Windows PowerShell 5.1 UTF-16LE File Trap:** In Windows PowerShell
  5.1, `>` and `Out-File` default to **UTF-16LE with BOM**, which breaks
  Linux parsers, WSL tools, Dockerfiles, and JSON/YAML tools expecting
  UTF-8. PowerShell 7+ changed the default to UTF-8 without BOM.

- `[MODERATE]` **Force UTF-8 explicitly when writing files in PS 5.1:**
```powershell
$text | Set-Content -Path "config.txt" -Encoding utf8
```
  *(Note: In PS 5.1, `-Encoding utf8` writes UTF-8 with BOM; for strict
  UTF-8 without BOM in PS 5.1, use `[System.IO.File]::WriteAllText`.)*

---

## 4.4 Quoting & Escaping Rules Across Shells

### Linux / POSIX (`bash`, `zsh`, `sh`)
1. **Single Quotes `'...'`:** Everything inside is **100% literal**. No
   variable expansion, no command substitution, and backslashes do **not**
   escape single quotes inside `'...'`.
2. **Double Quotes `"..."`:** Expands `$VAR`, `$(cmd)`, and `$((math))`,
   while suppressing word splitting and wildcard globbing (`*`, `?`).
3. **ANSI-C Quoting `$'...'` (`bash`/`zsh`):** Interprets escapes such as
   `\n`, `\t`, `\'`, and `\x1b`.

- `[LOW]` **Always double-quote variable expansions:**
```sh
target="/tmp/my folder/report.txt"
ls -l -- "$target"
```
  Leaving `$target` unquoted splits it into `/tmp/my` and
  `folder/report.txt` and expands any `*` characters inside the value.

### PowerShell (`5.1` & `7+`)
- **Escape Character:** Backtick `` ` `` (NOT backslash `\`, which is a
  Windows path separator). Common escapes: `` `n ``, `` `t ``, `` `$ ``.
- **Single Quotes `'...'`:** Literal string. Escape a literal `'` by
  doubling it (`'Don''t stop'`).
- **Double Quotes `"..."`:** Expands `$var` and subexpressions `$($p.Id)`.

- `[LOW]` **Interpolate object properties cleanly inside double quotes:**
```powershell
$p = Get-Process -Id $PID
Write-Output "Shell PID is $($p.Id) ($($p.ProcessName))"
```
  *(Without `$()` around `$p.Id`, PowerShell expands `$p` to its type name
  followed by literal `.Id`.)*

- `[LOW]` **Pass complex native flags bypassing PowerShell parser (`--%`):**
```powershell
cmd.exe --% /c echo %PATH% & whoami
```
  *(Caveat: `--%` stops all PowerShell parsing—including `$env:` and PS
  variables—for the remainder of that line.)*

### Command Prompt (`cmd.exe`)
- `cmd.exe` has **no single-quote string literal**; `'hello'` passes the
  literal apostrophes to the program. Only `"..."` groups spaces.
- Outside double quotes, the escape character is caret `^` (`^&`, `^|`,
  `^>`, `^<`, `^^`). Inside `"..."`, `^` is treated as a literal caret.
- In batch scripts (`.bat`/`.cmd`), double `%` for loop variables
  (`%%i` in scripts vs. `%i` interactively) and use `setlocal
  EnableDelayedExpansion` with `!VAR!` inside `for` or `if (...)` blocks.

---

## 4.5 Field Triage Checklist: Broken Pipes & Mangled Arguments

1. **Stream seems missing when redirecting?**
   - Linux: Check redirection order (`> file 2>&1`, never `2>&1 > file`).
   - Avoid `&>` inside `/bin/sh` or `cron`.
2. **Output file became 0 bytes after running command?**
   - You redirected (`>`) to the same file you were reading; write to a
     temp file first (`&& mv`) or use native in-place flags (`sort -o`).
3. **Piped log filter outputs nothing in real time?**
   - Enable line buffering (`grep --line-buffered`, `stdbuf -oL`, `python3 -u`).
4. **Script breaks only on filenames with spaces or lines?**
   - Linux: Quote `"$var"` and switch to `find -print0 | xargs -0`.
   - PowerShell: Keep objects intact (remove `Format-*` mid-pipeline) and
     verify UTF-8 encoding if passing text from PS 5.1 to Linux/WSL.
