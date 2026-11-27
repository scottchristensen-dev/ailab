# Handoff — 🛠 Improve the Lab (2026-11-26)

**Ask:** an easy way to start a session that edits and builds the AI Lab itself, like a Cowork session. Scott picked option 1.

## Built (commits)
- ailab `98f8d3e`: `ailab/improve.py`, `/improve` page (`web/improve.html`), `/api/improve`, `/api/improve/start`, `/api/improve/wrap`,
  🛠 icon in the Lab header, `python3 -m ailab improve-prompt`, `tools/ailab-session.sh`, `tools/ai-lab-improve.desktop`, `tests/test_improve.py` (15).
- hermes `75f722df`: 🛠 Improve the Lab on the Hermes Remote tile and in Iris ☰ More (`openLab('improve')`).

## How it works
- **Who does the work:** 🧪 the Lab's own model (agent run in project "🛠 Improve the Lab"; code changes go to ✅ Review + 🛡 Guard) ·
  🖥 Claude Code on gandalf's screen (terminal in ~/ailab, starter typed in) · 🌙 Night Shift tonight (Module 0 audit order) · 📋 copy for Cowork.
- Starter prompt carries: the latest handoff and its continue line, the last 8 commits, uncommitted files, Craft Book counts and live build notes, and the house rules
  (outline + permission gate, `safe_restart.sh ailab`, named-path commits, finish with handoff + night + craft tails + `continue:` line).
- The live view shows done / doing / left. A Lab run uses its own plan. Claude / Night / Cowork sessions show the commits made since the start. A new `docs/HANDOFF_*` → continue line with a 📋 Copy button.
- Lab-model sessions: 🏁 Wrap up writes the handoff itself.

## Tests
- ailab full suite **753 OK** (unittest). hermes `dist/hermes-local/tests/test_remote_tab.py` **12 passed**.

## Not proven live
- The Lab wasn't restarted, so `/improve` is not served yet.
- The terminal launch from the Lab service hasn't run. It borrows DISPLAY from `systemctl --user show-environment`, falling back to `:0`. If 🖥 says "No desktop", that's why.
- Whether `claude` is on the helper's PATH (`~/.npm-global/bin`, `~/.local/bin`).
- Iris tile: needs an APK build + touch test on Argus.

## Gandalf steps (one line at a time)
1. `~/hermes/scripts/safe_restart.sh ailab` (it only knows ailab · hermes-mcp · hermes-comfy)
2. `cp ~/ailab/tools/ai-lab-improve.desktop ~/Desktop/ && chmod +x ~/Desktop/ai-lab-improve.desktop`
3. Tap the 🛠 icon in the Lab → pick 🖥 → ▶ Start. A terminal with Claude Code should open.
4. Iris: `cd ~/hermes/companion-app && bash build-apk.sh`, install, then ☰ More ▸ 🛠 Improve Lab. Touch test.

## Proven live (Scott, 06:57)
- 🖥 opened a terminal on gandalf from the Lab service: Claude Code in /home/gandalf/ailab with the starter loaded. The first run shows Claude's one-time "trust this folder" prompt.

## Round 2 (ee0038a)
- The 🛠 page is now visual: big icon tiles for who works (✔ glow), an animated 🗣→🗺→🔨→✅→🏁 road, icon stat tiles and chips. Words are kept small.
- Fix: the empty session panel was showing under the form, because `.card {display:grid}` beat `[hidden]`.
- Checked live in Chrome: the start screen, plus a 📋 Cowork session (road, starter, copy ✔). Phone width not checked (the window wouldn't resize).

## Round 3 — 💬 Lab chat (d9e1a23)
Scott: "use the AI Lab like I use Cowork now to edit and add features to the AI Lab; terminal only occasionally." Then: pick the model TYPE first (🔒 controlled: Claude/Grok/Llama · 🔓 uncontrolled: abliterated Qwen Coder/DeepSeek, Venice, Dolphin, abliterated Llama/Mistral), then the STRENGTH.
- `ailab/brains.py` (`/api/brains`): 6 slots (type × ⚡/💪/🧠). Candidates are matched by pattern against the LIVE model lists, with first-found wins and the rest offered as 🔄 swaps. Badges: 🏠/🌐 · 🔨✔/❔/✖ · 🆓/💲/📅. 🧪 probe sets the proof. Perchance has no API, so it's left out.
- `ailab/labchat.py` (`/api/lchat…`): a thread on disk at `~/.config/ailab/chats/<id>/`.
  - 🧠 Claude Code runs `claude -p --output-format stream-json --resume` in its own systemd scope, in ~/ailab, with acceptEdits plus an allow-list. Anything denied becomes a 🔓 Allow button. It never restarts the Lab itself.
  - Lab models talk the change through; 🔨 Build then starts an agent run, and its changes go to ✅ Review + 🛡 Guard.
  - Every message gets 📸 before | after of the 👀 page, commits with ↩ Undo (git revert), 🔄 restart (safe_restart.sh in its own scope) and 🏁 wrap with the continue line.
- `/improve` page: 🔒/🔓 tiles → ⚡💪🧠 tiles → 👀 page chips → 💬 thread (tap-choices, tool strip, todo chips, road). Terminal / tonight / Cowork moved under 🚀.
- **Proven live (07:35):** 🧠 Claude Code ran in the background from the Lab service on the plan login and answered with 3 ideas ($0.34). 📸 before-picture worked. Tap-choices showed after the fix.
- Fixed live (27bb4db): ↩ Undo lists only this chat's own commits (other sessions commit in the same repo), `--add-dir` ~/hermes + ~/hermes-forge, tap-choices, after-picture only on change, brains read the picker's list.
- Live lists right now: ollama only has qwen3.5 (no llama3 / dolphin3 pulled). Hermes's OpenRouter list has no Grok or Llama. Venice has the uncensored set.
- 08:30: Scott pulled llama3.1:8b + dolphin3:8b (6d0522a: the ollama list is always read fresh). The chat's 🔄 restart button proved live (safe_restart in its own scope). The live picker is 🔒 ⚡ Llama 3.1 · 💪 Qwen Max (swap DeepSeek v4) · 🧠 Claude Code and 🔓 ⚡ Dolphin 3 · 💪 DeepSeek v4.1 uncensored · 🧠 Qwen 3.6 Plus uncensored. 🧪 probes: Dolphin ✔ and Llama ✔ answered.
- Still not proven: a real code build through a 🔓 brain → 🔨 Build → ✅ Review, and ↩ Undo on a real chat commit. Then check: `claude -p` from the service on the plan login · systemd-run --user from the service · Playwright pictures · Venice/OpenRouter ids on the live lists.

## Round 4 (9bc60f1)
- Bug: 🧪 probe proofs never showed. The server saved `<id>:talk`; the tile read `<id>`. So Dolphin ✔ / Llama ✔ (08:30) still showed ❔.
- Fix: tiles show 🗣✔/✖ from the probe, repaint after 🧪, and hide 🧪 once proven. 🔨 stays the build proof (nothing writes it yet).
- Tests: test_labchat + test_improve 29 run; 1 fail is VM-only (`--add-dir` needs ~/hermes, absent in the Cowork VM).
- Needs `~/hermes/scripts/safe_restart.sh ailab` to serve.
- Left: a real 🔓 build → 🔨 Build → ✅ Review, ↩ Undo on a real chat commit, and writing the 🔨 proof when a Build's Review is accepted.

## Round 5 (5b19685) — 🔓 build path proven live (09:22)
- Live run 58e8e0b480 found 2 bugs: an unpriced Venice model was estimated at the $15/$75 fallback (~24× real), so it hit the $0.50 cap after $0.02; and a money-limit stop dropped a checked change.
- Fix: `ailab/seenprice.py` — unpriced models are estimated from what they really cost (×4 margin; no record yet = fallback). A money-limit stop after passing checks now finishes → ✅ Review (`Run._cap_finish`). `tests/test_seenprice.py`; full suite **795 OK**.
- **Proven live:** chat 4c6d1fbc9f (🔓 💪 DeepSeek v4.1 uncensored) → 🔨 Build → run d31ef7c5de passed 13 steps, $0.027, and the change is in ✅ Review with a plain what/where/risk card. A second held write is the run's own `docs/HANDOFF_2026-11-26_live-test-of-the-build.md` → reject it.
- Scott: ✅ the improve.html item (test change) or ✖ it; ✖ the handoff doc.
- Still left: ↩ Undo on a real 🧠 Claude Code chat commit · write the 🔨 proof when a Build's change is accepted · the restart script counts a run waiting on ✋ (62c8fb89f2) and the card hold as busy.

## Round 6 — ↩ Undo proven live (09:27)
- Chat 6196b9c7e9 (🧠 Claude Code): made + committed `docs/_undo_test.md` as 880d233 ($0.28). ↩ Undo → `7e2281d Revert`, file gone. Another session's commit (cc1544d) landed in between — Undo still picked only this chat's commit.
- Seen: 2 denials became 🔓 Allow offers (`Bash(test:*)`, `Bash(git -C:*)`); Claude worked around both. A one-line commit costs ~$0.28 on the plan — the starter prompt is heavy for tiny jobs.
- The 💬 Lab chat is now proven end to end: 🔒/🔓 picker, 🧪 probes, Lab-model 🔨 Build → ✅ Review, Claude Code commits, ↩ Undo, 🔄 restart.
- Left: 🔨 proof written when a Build's change is accepted · restart script treats a ✋-waiting run (62c8fb89f2) and the card hold as busy · lighter starter for small jobs.

## Round 7 — restart script stops waiting on idle things (ailab e5a70b6 · hermes 8d569e66)
- Cause seen live: run 62c8fb89f2 (Epochron reel capture) sat on its 🎞 "send to portfolio inbox?" question all morning; the script counted it as running. A run waiting on a card survives a restart (`Run.restore`), so waiting for it was pointless.
- `/api/state` runs now carry `question`. `safe_restart.sh` skips those and says once: "⏸ N Lab run(s) waiting on your answer — not counted".
- The card lock now only holds up hermes-comfy / hermes-mcp restarts (a Lab picture is a Lab run or a ComfyUI job, both still counted) and names its holder via fuser.
- Tests: hermes test_safe_restart 8 passed (2 new) · ailab test_server 11 OK (1 new).
- One last `--now` restart loads the Lab side; after that `safe_restart.sh --check` should show the ⏸ line.
- Left: 🔨 proof on an accepted Build · a lighter starter for small Claude Code jobs ($0.28 for one line) · answer or stop run 62c8fb89f2.

## Round 8 (2026-11-27, 8cddce7) — lean starter, 🔨 proof, page clarity
- 💬 Claude Code's first message is lean (`improve.chat_starter`): pointers, not pasted lists. ⚡ Quick job (one small change he spelled out) skips the task inbox/ledger reads and the handoff; 🛠 real work still does Module 0 + outline. Not measured live yet (the old one-line job: $0.28).
- ✅ Applying a change a model made writes that model's 🔨 proof (`agent._prove_builder` via `set_approval_state`) → the tile shows 🔨✔.
- 🚫 page chip = no 📸 (the 4:07 shot pictured the Lab home for Hermes work). `test` + `git -C` added to the allow-list.
- 🛠 page (from Scott's 4:06–4:07 phone shots): tiles read "last handoff · 📋" (tap copies the continue line) · "files not committed" (tap lists them) · "craft notes in use" / "notes to check" (tap → 📓 /craft); labels .62rem → .8rem.
- Full suite **844 OK**. Needs `~/hermes/scripts/safe_restart.sh ailab`.
- Cleanup: removed my .git/HEAD.lock and 226 orphan `.git/objects/*/tmp_obj_*` (left by sessions without delete permission).
- Left: measure a ⚡ quick job's cost live · touch test the tiles on Argus.

## Round 9 (944c955) — ⚡ quick job measured live (04:40)
- Chat 2c8c441ea7 (🧠, 🚫 page): one-line file + commit = **$0.21** (was $0.28 — −25%), 1 tool call, 0 denials, no picture.
- Bug: Claude used `git commit -q`, so the turn showed no commit and ↩ Undo had nothing. Fix: a new commit whose hash Claude names in its reply counts (tool output never does); rules say no `-q`. Test commit reverted by hand (c4693bc).
- Most of the $0.21 is Claude Code's own fixed start-up; the prompt can't cut much more.
- Needs `safe_restart.sh ailab` for the -q fix.

## Round 10 (2026-11-27 04:50, d5509f5) — Argus touch test of /improve
- Argus (Pixel 5, real Chrome, http://10.0.2.2:8850/improve, 393×722): found + fixed — tiles were 79×182 px (4 across) → 2×2 at ≤600 px (166×161);
  🚫 chip never showed (page list came from a hard-coded copy) → the server's list wins; 🔄/🧪 badges 40 → 44 px;
  "files not committed" tap showed "—" (/api/improve didn't send the list) → sends it. After: 0 controls under 44 px, 🚫 tap → C.page "none", 0 console errors.
- Scott's 04:42 shot: 9 🔓 buttons (cd ×5) buried the choices → one button per rule, folded under "🔓 N blocked"; cd/mkdir/pwd/echo allowed.
- Needs `safe_restart.sh ailab` (server + labchat); the page itself is live.

## Next — 🎙 voice for the Lab chat (Scott 04:44) — OUTLINE, waiting for his go
Ask: audio-playback style + live-call style (conversational, mic mutable, answers only his voice, wakes on "Hey Iris"), plus ⏸ pause/▶ resume and ⏹ halt.
Iris already has call mode, the "Hey Iris" wake model, voice lock (voice_id enforce 0.30) and talk-back — reuse, don't rebuild.
- V1 ⏸/▶/⏹ on the chat: pause = SIGSTOP/SIGCONT the Claude scope (UNVERIFIED: a long pause may drop Claude's connection → show ⚠️ after 5 min), Lab runs hold before their next step; ⏹ = existing stop.
- V2 🔊 playback: each finished reply read aloud (short spoken summary, not the code), ⏸/⏭ on the audio; voice from Hermes TTS, phone voice as fallback.
- V3 📞 live call: Iris call mode gets a "Lab" target — "Hey Iris, tell the Lab …" sends to the open Lab chat, Iris speaks the answer, choices by voice ("one", "the star one"), "Hey Iris, pause / resume / stop the Lab".
- V4 tests + Argus touch test + one real call.

## Round 11 (2026-11-27 05:20) — 🎙 voice V1–V3 built (ailab 35461ee · hermes 7409950e)
- V1 ⏸/▶ on the chat bar: Claude Code frozen (SIGSTOP/SIGCONT to its process group); a 🔨 Build run holds between steps (`Run.pause/resume_hold`, stage "⏸ Paused"). 🛑 also halts a Build run. Warning after 5 min paused (UNVERIFIED how long Claude's connection survives).
- V2 🔇/🔊 chip: a finished reply is read aloud by the phone's voice from the server's `spoken` summary (`labchat.spoken`: no code, paths → file names, icons dropped, choices as "Option 1: …", ≤700 chars keeping the choices). ⏸/⏭ bar while reading.
- V3 Iris call: "Hey Iris, talk to the Lab" → newest Lab chat (`forge/research_chat/labbridge.py`); his words go to `/api/lchat/say` (spoken picks "one", "option two", "the star one" → the digit); Iris reads the spoken summary back while the call keeps listening; "Hey Iris, pause / resume / stop the Lab", "back to chat". Owner-only (voice lock). Phone call screen shows 🧪 lines.
- Tests: ailab 848 OK · hermes test_call/test_wake/test_voice_id 35 passed (the known /tmp ws test excluded).
- Gandalf: `~/hermes/scripts/safe_restart.sh ailab` · `systemctl --user restart iris-receiver` · `cd ~/hermes/companion-app && IRIS_WAKEWORD=1 bash build-apk.sh` (phone 🧪 lines; voice works without it).
- Left (V4): Argus touch test of ⏸/🔊 · one real call: "Hey Iris, talk to the Lab" → a quick job → "the star one" → "pause the Lab".

## Round 12 (2026-11-27 05:15) — V4 live checks
- ⏸/▶ live on a real Claude Code turn (chat bcb59b0754): paused 24 s with no progress (1 tool call before and after), ▶ → finished normally ($0.26), no error.
- 🔊 spoken summary live: fixed "for 🔊 and 📞" → "for and ." and chat_starter → chatstarter (454d52f).
- Argus (real taps): 🔇 chip 46×44 → 🔊 starts reading; ⏸ did nothing on Android (Chrome ignores speechSynthesis.pause) → ⏸ now cancels and ▶️ carries on from the last word reported (the emulator reports none, so it starts the reply over there); ⏸/⏭ were stretched 305/340 px wide → 64/57. ⏸/🛑 hidden while idle. 0 console errors.
- iris-receiver restarted by Scott 05:04. Left: one real call — "Hey Iris, talk to the Lab" → a quick job → "the star one" → "Hey Iris, pause the Lab". APK rebuild only adds the 🧪 lines on the call screen.

## Round 13 (05:45) — first real call + headset mic (hermes 3080ed92 · 80b6423c)
- 05:28 call: "Hey Iris" fired (0.991) but the words came back "Epoch, Epoch, Epoch, Epoch," (Whisper stuck on the word list over a Bluetooth headset mic) → the chat answered it; the Lab never got the ask. Fix: a one-word-repeated transcript is dropped ("unclear audio — say it again").
- Scott: the headset mic does worse than yesterday's phone mic. Iris 1.21.1: 🎙 Phone mic (default, even with headphones) / 🎧 Headset mic pick on the call screen (headset → Iris's echo/noise cleanup off); Hermes measures each turn's band (`forge/research_chat/micquality.py`, share of energy above 4.3 kHz; THRESHOLD 0.004 UNVERIFIED) → "✅ full quality" / "📉 phone-call quality · <ratio>"; mic + quality in call_log.jsonl.
- versionName 1.21.1 / code 51 set in the (git-ignored) android/app/build.gradle on gandalf.
- UNVERIFIED: which mics Android's WebView lists, and whether picking the phone mic keeps Bluetooth sound in the headphones. Not touch-tested (APK UI).
- Gandalf: `systemctl --user restart iris-receiver` · `cd ~/hermes/companion-app && IRIS_WAKEWORD=1 bash build-apk.sh` → install → call again.

## Round 14 (06:25) — mic routing (hermes 0cd6c411 · 2222892c)
- 06:01 live: picking "Speakerphone" through the browser moved the SOUND to the speaker (Android pairs call input/output). Android lists "Speakerphone · Headset earpiece · Bluetooth headset". Yesterday's phone-mic "Hey Iris" clip measures 0.0011 vs today's headset 0.0012 → the band verdict was wrong; now a number only.
- Iris 1.22.0: native `CallMicPlugin` (android-overrides/java, registered in MainActivity): AudioRecord VOICE_RECOGNITION, built-in mic preferred, 100 ms PCM16 chunks as base64 "pcm" events → the call socket. No call mode → sound should stay on the headphones. Default when Earbud says earbuds are on; picks cycle 🎙📱+🎧 / 🎧 Auto / 📱 Phone speaker; falls back to Auto if it can't open. Wake listener released before the mic opens.
- NOT compiled here (no JDK in the Cowork VM) — gandalf's build-apk.sh is the compile check. UNVERIFIED: A2DP stays on while recording; no echo cancelling on this path (headphones only).

```craft
kind: build
when: page, screen, ui, layout
do: Show information as icons, symbols and small motion (pulse, bob, progress road); words only as a small extra.
why: Scott 2026-11-26 — "I like imagery/symbols/motion-animations for most information. Words are a bonus if needed."
```

```craft
kind: build
when: improve the lab, lab session
do: Start Lab self-improvement sessions from /improve so the starter carries the latest handoff, commits and finish rules.
why: 2026-11-26 Scott asked for a Cowork-like way into Lab self-builds; the starter prompt is generated from live repo state.
```

continue: continue improve-the-lab from the 2026-11-26 handoff
