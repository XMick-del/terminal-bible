# Chapter 5: Network & Port Triage

Network errors look identical in a browser or app log—"connection
failed"—yet each failure layer leaves a distinct fingerprint. Effective
triage separates local socket binding, DNS resolution, firewall drops,
TCP reachability, and TLS/HTTP errors in under two minutes.

---

## 5.1 Local Sockets & Listening Ports ("Address Already in Use")

Before debugging firewalls, verify **what process is listening** and **which
address it bound**:
- **`127.0.0.1` (`localhost`):** Loopback only. Unreachable from LAN,
  external clients, or remote containers.
- **`0.0.0.0`:** All IPv4 interfaces on the host.
- **`[::]`:** IPv6 wildcard. On Linux with default dual-stack sockets,
  `[::]:8000` often accepts IPv4 connections too; on Windows they bind
  independently.

### Linux (`ss` & `lsof`)

*(WSL1 Caveat: WSL1 shares the Windows host network stack. Linux `ss` can
show incomplete socket/PID ownership across Windows-side processes; run
Windows `Get-NetTCPConnection` or `netstat -ano` to inspect host ports.)*

- `[LOW]` **List all listening TCP/UDP ports numerically with PIDs:**
```bash
sudo ss -tulpn
```
  - `-t` TCP | `-u` UDP | `-l` listening | `-p` process | `-n` numeric.
  - *Privilege Caveat:* Without `sudo`, `ss -p` hides PID/program names for
    sockets owned by other users or `root`.

- `[LOW]` **List active outbound and established TCP connections:**
```bash
ss -tanp state established
```

- `[LOW]` **Inspect listening TCP sockets with `lsof` (no DNS stalls):**
```bash
sudo lsof -nP -iTCP -sTCP:LISTEN
```
  *(Always pass `-nP` to disable slow reverse DNS and `/etc/services`
  port-name lookups.)*

### Windows (`Get-NetTCPConnection`, `netstat`, & Port Exclusions)

- `[LOW]` **List listening TCP ports mapped to process names (PowerShell):**
```powershell
Get-NetTCPConnection -State Listen |
  Select-Object LocalAddress, LocalPort, OwningProcess,
    @{N='Proc';E={(Get-Process -Id $_.OwningProcess).ProcessName}} |
  Sort-Object LocalPort
```

- `[LOW]` **Find which PID owns a specific port (`cmd.exe`):**
```cmd
netstat -ano | findstr ":8000"
tasklist /FI "PID eq <PID>"
```

- `[LOW]` **Check Windows Excluded Port Ranges (`WSAEACCES` / `PID 4` trap):**
```cmd
netsh interface ipv4 show excludedportrange protocol=tcp
```
  *Windows Developer Trap:* If binding a local dev server fails with
  `permission denied` even when `netstat -ano` shows **nothing** on that
  port, Hyper-V / WinNAT / WSL2 often reserved that dynamic port block.
  If `netstat` shows **PID 4 (`System`)**, Windows `HTTP.sys` owns the
  port (IIS, SQL Reporting, or a URL reservation).

---

## 5.2 DNS Resolution Forensics (Why `ping` Lies)

Never treat `ping` as a pure DNS test: `ping` mixes `/etc/hosts`, local
mDNS, OS caching, and ICMP (which firewalls frequently block). Compare
the **raw DNS server response** against the **OS stub resolver**.

### Linux (`dig`, `getent`, `resolvectl`)

- `[LOW]` **Query DNS directly (bypasses `/etc/hosts` and nsswitch):**
```bash
dig +short example.com A
dig @1.1.1.1 +short example.com A
```
  Comparing default `dig` vs. `dig @1.1.1.1` separates local resolver
  failures from domain/upstream DNS failures.

- `[LOW]` **Test the actual OS resolution path (`/etc/hosts` + DNS):**
```bash
getent ahosts example.com
```
  *(This matches what `curl`, browsers, and Python actually resolve via
  `/etc/nsswitch.conf`.)*

- `[LOW]` **Inspect `systemd-resolved` per-interface DNS servers:**
```bash
resolvectl status
```

### Windows (`Resolve-DnsName`, `nslookup`, DNS Cache)

- `[LOW]` **Query DNS cleanly in PowerShell (supports specific servers):**
```powershell
Resolve-DnsName example.com -Type A
Resolve-DnsName example.com -Server 1.1.1.1 -Type A
```

- `[LOW]` **Quick CMD DNS lookup (`nslookup` ignores `hosts` file!):**
```cmd
nslookup example.com
```
  *(Caveat: `nslookup` bypasses `C:\Windows\System32\drivers\etc\hosts`
  and the Windows DNS client cache—use `Resolve-DnsName` or check
  the `hosts` file directly when local overrides seem ignored.)*

- `[LOW]` **Inspect local Windows DNS cache:**
```cmd
ipconfig /displaydns
```

- `[MODERATE]` **Flush stale Windows DNS client cache:**
```cmd
ipconfig /flushdns
```

---

## 5.3 TCP Reachability: Refused vs. Timeout vs. TLS

| Symptom | Wire Meaning | Most Likely Cause |
| :--- | :--- | :--- |
| `Connection refused` | Host sent TCP `RST` | Port reachable; nothing listening (or bound `127.0.0.1`). |
| `Timed out` | No packet returned | Firewall dropping packets, dead host, or bad route. |
| `TLS / Cert error` | TCP handshake succeeded | Wrong SNI hostname, expired cert, or proxy MITM. |

### Linux (`nc` & Bash `/dev/tcp`)

- `[LOW]` **Test raw TCP port reachability with 3-second timeout:**
```bash
nc -vz -w 3 127.0.0.1 8000
```
  *(Caveat: `-z` works in OpenBSD `netcat` and `nmap-ncat` (`-z` scan),
  while minimal BusyBox/Alpine `nc` variants use different flags.)*

- `[LOW]` **Zero-dependency TCP port test in Bash (no `nc` needed):**
```bash
timeout 3 bash -c '</dev/tcp/127.0.0.1/8000' && echo "OPEN"
```
  *(Bash-specific virtual device; unavailable in POSIX `sh` / `dash`.)*

### Windows (`Test-NetConnection`)

- `[LOW]` **Test TCP port connectivity and see resolved route:**
```powershell
Test-NetConnection -ComputerName example.com -Port 443
```
  *Output Trap:* `Test-NetConnection` sends an ICMP ping alongside the TCP
  handshake. Seeing `PingSucceeded : False` with `TcpTestSucceeded : True`
  means ICMP is blocked while the target TCP port is **open**.

---

## 5.4 HTTP, Redirect & TLS Inspection (`curl -v`)

*(PowerShell 5.1 Reminder: Always type `curl.exe` in Windows PowerShell
5.1 so you run native `curl.exe` instead of the `Invoke-WebRequest`
alias.)*

- `[LOW]` **Trace DNS, TCP connect, TLS handshake, and HTTP headers:**
```bash
curl -v --max-time 10 https://example.com -o /dev/null
```
```powershell
curl.exe -v --max-time 10 https://example.com -o NUL
```
  Sending body output to `/dev/null` (`NUL` on Windows) keeps headers,
  redirect `Location:` lines, TLS SAN/SNI details, and HTTP status codes
  readable on one screen.

- `[LOW]` **Follow redirects cleanly without dumping HTML:**
```bash
curl -ILsS --max-time 10 https://example.com
```
  *(Caveat: `-I` sends `HEAD`; if an API rejects `HEAD` with `405`, switch
  to `curl -v -L -o /dev/null <url>`.)*

- `[LOW]` **Inspect raw TLS certificate chain and expiry (`OpenSSL`):**
```bash
openssl s_client -connect example.com:443 -servername example.com \
  </dev/null 2>/dev/null | openssl x509 -noout -subject -issuer -dates
```
  *SNI Trap:* Omitting `-servername` on multi-tenant HTTPS servers causes
  the server to return a default/wrong certificate.

---

## 5.5 Local Routing & Firewall Checks

### Linux (`ip` & `ufw` / `nft`)

- `[LOW]` **Show active interface IPs and exact kernel route for a target:**
```bash
ip -br addr
ip route get 1.1.1.1
```

- `[LOW]` **Inspect active local firewall rules (requires `sudo`):**
```bash
sudo ufw status verbose
sudo nft list ruleset
```

### Windows (`Get-NetIPAddress`, `Find-NetRoute`, Firewall)

- `[LOW]` **Inspect IPv4 addresses and active route to a remote IP:**
```powershell
Get-NetIPAddress -AddressFamily IPv4 |
  Select-Object InterfaceAlias, IPAddress
Find-NetRoute -RemoteIPAddress 1.1.1.1
```

- `[LOW]` **Check Windows Defender Firewall profile states:**
```powershell
Get-NetFirewallProfile | Select-Object Name, Enabled
```
```cmd
netsh advfirewall show allprofiles state
```
  - `[CRITICAL]` **Firewall Exposure Rule:** Never open inbound rules on
    the `Public` profile (`Any` source IP) for admin or database ports
    (`22`, `3389`, `5432`, `3306`, `6379`). Scope rules to specific IPs
    or private tunnels.

---

## 5.6 Field Triage Checklist: "Connection Refused" or "Unreachable"

1. **Confirm the target service is listening on the expected IP:**
   - Linux: `[LOW]` `sudo ss -tulpn` (`127.0.0.1` vs `0.0.0.0`).
   - Windows: `[LOW]` `netstat -ano` + `netsh interface ipv4 show excludedportrange protocol=tcp`.
2. **Separate DNS failure from host failure:**
   - Linux: `[LOW]` `getent ahosts <host>` vs. `dig @1.1.1.1 <host>`.
   - Windows: `[LOW]` `Resolve-DnsName <host>` vs. `Resolve-DnsName <host> -Server 1.1.1.1`.
3. **Test raw TCP reachability before blaming HTTP/TLS:**
   - Linux: `[LOW]` `nc -vz -w 3 <host> <port>`.
   - Windows: `[LOW]` `Test-NetConnection -ComputerName <host> -Port <port>`.
4. **Trace HTTP/TLS headers with `curl -v` (`curl.exe -v`):**
   - Look for `301`/`302` redirect loops, expired certs, or SNI mismatches.
