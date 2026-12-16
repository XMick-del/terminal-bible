# 12 Terminal Traps That Break Production (And Safe Fixes)

A quick-reference excerpt from **The Terminal Bible — Edition 1.0**.
Every command carries an operational risk badge before you press Enter.

---

## 1. Command Resolution & `PATH` Traps

- `[LOW]` **Stop trusting `which` in Bash:** External `/usr/bin/which`
  misses aliases, functions, built-ins, and Bash's hash cache.
~~~bash
type -a python3
hash -r          # [MODERATE] Clear stale cache after installing tools
~~~

- `[LOW]` **PowerShell 5.1 `curl` & `where` Alias Trap:** In Windows
  PowerShell 5.1, `curl` aliases `Invoke-WebRequest` and `where` aliases
  `Where-Object`. Always check resolution first:
~~~powershell
Get-Command -All curl
where.exe python
~~~

- `[CRITICAL]` **NEVER use `setx.exe` to modify Windows `PATH`:**
  `setx PATH "%PATH%;C:\bin"` silently truncates at **1024 characters**
  and wipes entries beyond 1024. Use `[Environment]::SetEnvironmentVariable`
  in PowerShell instead.

---

## 2. Processes, Disk Locks & Pipelines

- `[LOW]` **Find deleted files still eating disk space (Linux):**
~~~bash
sudo lsof +L1
~~~
  Deleting an open log removes its filename, not its disk blocks. Restart
  the holding service or truncate `/proc/<PID>/fd/<FD>`.

- `[LOW]` **Check inode exhaustion when `df -h` still shows free space:**
~~~bash
df -ih
~~~

- `[MODERATE]` **Fix redirection order (`>` before `2>&1`) and self-wipe:**
~~~sh
my_cmd > run.log 2>&1
sort -o data.txt data.txt
~~~
  Running `cat data.txt | sort > data.txt` truncates `data.txt` to 0
  bytes before `cat` reads it.

- `[HIGH]` **Write privileged files with `sudo tee` (never `sudo echo >`):**
~~~bash
printf '%s\n' "127.0.0.1 dev.local" | sudo tee -a /etc/hosts >/dev/null
~~~

- `[HIGH]` **Null-safe file pipelines (`find` + `xargs`):**
~~~bash
find /tmp/cache -type f -name "*.tmp" -print0 | xargs -0 -r rm --
~~~

---

## 3. Permissions, Sockets & Live Triage

- `[CRITICAL]` **Guard destructive `rm -rf` paths against empty variables:**
~~~bash
rm -rf -- "${TARGET:?TARGET is unset}/"*
~~~

- `[LOW]` **Find Windows Excluded Port Ranges (`WSAEACCES` with empty `netstat`):**
~~~cmd
netsh interface ipv4 show excludedportrange protocol=tcp
~~~

- `[LOW]` **Trace DNS vs. `/etc/hosts` vs. raw HTTP/TLS cleanly:**
~~~bash
getent ahosts example.com
curl -v --max-time 10 https://example.com -o /dev/null
~~~

---

### Want the Full 6-Chapter Field Manual?
Get **The Terminal Bible — Edition 1.0** (Commands, Process & `/proc`
Forensics, NTFS `icacls` vs. POSIX Permissions, Streams & Quoting,
Network Triage, and 5 Live Incident Playbooks) at:
**https://michaelverse381.gumroad.com**
