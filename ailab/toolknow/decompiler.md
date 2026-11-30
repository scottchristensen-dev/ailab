---
tool: Decompiler
page: /decompiler
words: decompiler decompile "my software" "where are my apks" "where is my apk" decompiling reverse engineer reverse-engineer apk dex jar exe dll elf binary firmware wasm pyinstaller unity il2cpp ghidra jadx apktool ilspy binwalk "how does this program work" "look inside" "rebuild it" "port it"
---
# 🔬 Hermes Decompiler — what it is and how to use it (for the AI Lab, 2026-11-30)

**What it is.** A Hermes studio at `/decompiler` (Hermes dashboard, gandalf port 8780) that READS programs Scott has the
right to study and explains how they work. It **never runs** the program: every tool (jadx, apktool, ilspycmd,
wasm2wat, pyinstxtractor + pycdc, binwalk, Ghidra headless) runs inside the P2.4 bwrap sandbox — no network, no access
to the rest of his home folder, only its own output folder. Finance projects (`~/btc_ai`, ERASMUS) are behind the
finance wall and are never opened here.

**Start here (top of the page, 2026-11-30).**
1. `📂 I have a program — show me how it works` → the add wizard: **Pick** (Choose a file · From my drop folder for
   big files · From my phone · On this computer) → **Where is it from?** (Mine / Free & open source / Free to use /
   Paid — licence lets me study it / Not sure) → **Check** (Hermes checks it's safe and allowed) → **Open** (`✓ Yes, open it`).
   Then it reads the program; "Working now" shows progress; results land in "Lately" and "What Hermes learned".
2. `🧭 I need a program that does something` → path 2 "Find a program for a need".
3. `🪶 Rebuild a program my way` → path 4 "Rebuild it in my style" (port / rewrite plans, `decompiler-port.js`).
4. `🗂️ What's on my devices?` → path 3 inventory of phone + computer programs.
5. `📚 My software — apps I built and programs I kept` → one list in four tabs: **🛠 Built by me** (every app Hermes
   built: `~/hermes-data/apps/<app>/latest`, older versions under "Older versions"), **📚 Kept** (`~/hermes-data/software/
   <android|windows|linux|apple|any>/` — his own software library), **⬇ Downloads** (`~/Downloads`), **📥 Drop folder**.
   Search by name; `🔬 Decompile this` (built apps light up "Mine — I made it"); `📚 Keep in My software` copies a program
   into the library sorted by kind (never moves or deletes). The same list is the first choice in the add wizard.
`More ways ▾` shows all 5 path cards (5 = "Keep a part for reuse"). `✦ Ask me how` opens Ask with a how-to question.

**Kinds it understands.** Android APK/AAB (jadx Java source + apktool resources/manifest), .NET exe/dll (ilspycmd C#),
WebAssembly (WAT + C-like), PyInstaller exes (pyc → Python), firmware images (binwalk carve), native exe/ELF and game
packs through Ghidra / special adapters (Unity, Godot .pck). Obfuscated .NET is only characterised, never deobfuscated.

**Rules.** Only programs Scott made, open source, free-to-use, or paid with a licence that allows study. "Not sure"
asks him to check. Nothing is uploaded anywhere; outputs stay under `~/hermes-data/decompiler/`.

**Where results are.** Each run has a page `#run-<id>`: source tree, notes, "What Hermes learned" (Knowledge), the
capability cards (what the program can do), and a Port/Rewrite plan for path 4.

**How the Lab helps.** Explain a run's findings in plain words; turn "how does X do Y" into a search of the run's source;
draft a rebuild plan. To START a decompile the Lab sends Scott to `/decompiler` → `▶ Start here` (it never starts one
by itself).
