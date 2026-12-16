# The Terminal Bible — Edition 1.0 (Private Source)

**Product Type:** High-density CLI & OS Execution Field Manual ($15–$19 on Gumroad)
**Store:** michaelverse381.gumroad.com
**Target:** Developers, automation builders, and operators debugging real systems.

## Non-Negotiable Writing & Formatting Rules
1. **Zero fluff:** Direct field-manual tone. Every sentence must earn its space.
2. **OS Separation:** Always separate Linux/POSIX (Bash/Zsh) vs. Windows (PowerShell/CMD).
3. **Risk Badges:** Every command/technique must carry one exact tag:
   - `[LOW]` (read-only / non-destructive)
   - `[MODERATE]` (mutates current shell session only)
   - `[HIGH]` (persists config changes or alters broader state)
   - `[CRITICAL]` (system-wide, elevated, or destructive/truncation hazard)
4. **Empirical Honesty:** Never fabricate terminal outputs, flags, or OS behavior. Mark version/OS caveats explicitly.
5. **PDF-Safe Markdown (for fpdf2):**
   - Max 76 characters per line inside fenced code blocks (`bash`, `zsh`, `powershell`, `cmd`, `text`).
   - Max 3–4 columns per table.
   - No emojis or decorative Unicode symbols (ASCII/standard punctuation only).

## Chapter Tracker
- [x] `chapters/00-frontmatter.md` — Title, Scope, Risk Key, How to Use This Manual
- [x] `chapters/01-command-resolution.md` — Command Resolution & Execution
- [x] `chapters/02-process-forensics.md` — Process & Execution Forensics
- [x] `chapters/03-filesystem-permissions.md` — Filesystem, Links & Permission Traps
- [ ] `chapters/04-streams-pipes-quoting.md` — Streams, Pipes & Quoting Rules
- [ ] `chapters/05-network-port-triage.md` — Network & Port Triage
- [ ] `chapters/06-incident-playbooks.md` — 5 Live Incident Playbooks

## Production Pipeline Tracker
- [ ] `verify/` — Safe read-only verification scripts (Linux `ubuntu-latest` / Windows)
- [ ] `build/build_pdf.py` — Markdown -> styled PDF (`fpdf2`)
- [ ] `assets/` — `1280x720` Gumroad cover + typography
- [ ] `promos/` — Gumroad sales copy + Google Flow / OpenCut 9:16 video scripts
