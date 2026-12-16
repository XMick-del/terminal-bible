# Zero-OpenCut Faceless Launch Kit (Low Data)

## 1. Channel & Clickable Link Setup
Use one consistent handle across **YouTube**, **TikTok**, **Instagram**,
and **Facebook** (e.g., `@TerminalFieldManual`).

- **YouTube Shorts Funnel Fix:** URLs in Shorts descriptions/comments are
  NOT clickable.
  1. Add `https://michaelverse381.gumroad.com/l/traps` and `/l/terminal-bible`
     to **YouTube Channel Links** (verify Intermediate Features in Studio).
  2. Upload **1 standard 16:9 YouTube video** (45s walkthrough of the book)
     with clickable Gumroad links in its description.
  3. Attach that standard video as the **"Related video"** on EVERY Short.
- **Instagram Reels Funnel:** Bio link is clickable from day 1 (0 followers).
  Put `https://michaelverse381.gumroad.com/l/traps` in your IG bio.
- **TikTok (<1,000 followers):** Bio website field unlocks at 1,000
  followers. Link your **YouTube** and **Instagram** icons on your TikTok
  profile, and put `michaelverse381.gumroad.com/l/traps` in your bio text.

## 2. How To Film In 3 Minutes With 0 MB Extra Software
1. Open **PowerShell** or **WSL1** with large zoom (`Ctrl + Mouse Wheel`).
2. Record a **15-22 second** cropped clip using Windows **Snipping Tool**
   (`Win + Shift + S` -> Video icon) OR generate a dark 9:16 tech loop on
   `flow.google`.
3. Upload the tiny raw MP4 directly to TikTok / IG Reels / YT Shorts and add
   the **Hook Text & Captions natively inside each app's upload screen**
   (zero browser-editor crashes, zero extra WebAssembly data).

---

## 3. Anchor 16:9 YouTube Video (45s — Attach As "Related Video")
- **Visual:** Scroll slowly through `The-Terminal-Bible-Edition-1.0.pdf`
  cover -> Chapter 1 -> Chapter 6 playbooks -> `Terminal-Traps-Cheat-Sheet-Free.pdf`.
- **Voiceover / On-Screen Text:**
  "Most developers memorize CLI commands without knowing how the shell
  actually resolves them—until `setx` wipes their Windows PATH, `lsof`
  hides 20GB in deleted logs, or a cron job crashes with exit 127. I built
  *The Terminal Bible — Edition 1.0*: 6 chapters covering Linux/POSIX and
  Windows PowerShell/CMD, every command risk-badged `[LOW]` to `[CRITICAL]`,
  plus 5 live incident playbooks. Grab the free 12-Traps Cheat Sheet or
  full Edition 1.0 using the clickable links right in the description below."

---

## 4. Five 20-Second Faceless Short Scripts

### Short 1: The Windows `setx` Destroyer (Ch. 1)
- **On-Screen Hook (0-3s):** `STOP running setx PATH on Windows`
- **Terminal Demo (3-16s):** Type `# DO NOT RUN: setx PATH "%PATH%;C:\bin"`
  then show the safe `[Environment]::SetEnvironmentVariable` pattern.
- **Overlay Text:** `setx silently chops your PATH at 1024 characters and
  wipes everything after it. Use .NET [Environment] instead.`
- **CTA (16-22s):** `Free 12-Traps Cheat Sheet -> Related Video / Bio`
- **Caption:** `Never use setx on Windows PATH. Free CLI Traps Cheat Sheet in
  profile / Related Video. #windows #powershell #coding #devops`

### Short 2: Why `sudo echo >` Fails Even With Root (Ch. 4)
- **On-Screen Hook (0-3s):** `Why sudo echo > /etc/hosts fails`
- **Terminal Demo (3-16s):** Show `sudo echo "127.0.0.1 dev" > /etc/hosts`
  (Permission denied) -> `printf '%s\n' "127.0.0.1 dev" | sudo tee -a /etc/hosts >/dev/null`
- **Overlay Text:** `Your unprivileged shell opens > BEFORE sudo starts.
  Pipe into sudo tee instead.`
- **CTA (16-22s):** `Full Linux & Windows Field Manual -> Profile / Related Video`

### Short 3: Why `cat | sort > samefile` Wipes Everything (Ch. 4)
- **On-Screen Hook (0-3s):** `How 1 redirect deletes your entire file`
- **Terminal Demo (3-16s):** Run in a temp folder:
  `printf "b\na\n" > d.txt && cat d.txt | sort > d.txt && wc -c d.txt`
  (outputs 0 bytes!) -> show `sort -o d.txt d.txt`.
- **Overlay Text:** `The shell truncates > d.txt to 0 bytes BEFORE cat
  starts reading. Always use -o or a temp file.`
- **CTA (16-22s):** `Grab the free 12 Terminal Traps PDF -> Profile / Related Video`

### Short 4: Deleted 20GB Log Still Eating Disk (Ch. 2)
- **On-Screen Hook (0-3s):** `Deleted a huge log, disk STILL 100% full?`
- **Terminal Demo (3-16s):** Show `df -h` vs `sudo lsof +L1` ->
  `sudo truncate -s 0 /proc/<PID>/fd/<FD>`
- **Overlay Text:** `rm unlinks the name, NOT the disk blocks while a PID
  holds it open. Find it fast with lsof +L1.`
- **CTA (16-22s):** `All 6 chapters + 5 incident playbooks -> Related Video / Bio`

### Short 5: Why `which` Lies On Linux (Ch. 1)
- **On-Screen Hook (0-3s):** `Stop trusting "which" in Bash`
- **Terminal Demo (3-16s):** Create a quick alias or check `which ls` vs
  `type -a ls` and `command -v grep`.
- **Overlay Text:** `External which cannot see aliases, functions, built-ins,
  or Bash's hash table. Use type -a instead.`
- **CTA (16-22s):** `Free 12 Terminal Traps Cheat Sheet -> Profile / Related Video`
