# HANDOFF 2026-11-27 — Guided chat 📎 attachments (paste screenshot, image/video/text/any file)

**Scott's ask:** AI Lab Guided chat must take attachments (video/image/txt/file) and pasted screenshots, and the AI must
read them. **Scott's pick:** 1 — gandalf reads every file locally, for every tier ($0, nothing leaves gandalf).

## Done (code + tests green)
- **hermes `1a04e4df`** — `forge/chat/attach.py` + `/iris/chat/attach`, `/iris/chat/attach/remove`.
  image → local vision model (`mcp_vision`, qwen3.5:4b) describes it + copies the visible text · video → 5 frames + Whisper
  · text/code as text · PDF `pdftotext` · docx text · other → ⚠ chip. Finished files ride on the next message as a fenced
  "📎 Scott attached…" block. Send waits while reading; files can be sent alone. 52/52 `forge/chat/tests` pass.
- **ailab `b894bf8`** — Guided page: 📎 (multi), Ctrl+V paste anywhere, drag-and-drop, chips ⏳→✅ with "what Hermes read"
  peek + ✕, files listed under the sent message. Lab body cap 64 MB for `/api/guided/attach`. 12/12 `tests/test_guided.py`.

## Not done — needs gandalf (Cowork shell has no host/network/adb)
1. Restart: `systemctl --user restart iris-receiver` and the AI Lab service.
2. Live check: `python3 ~/ailab/tools/guided_attach_smoke.py` → expect `PASS` (picture text "ERROR 42" copied).
3. Argus touch test (TOUCH_TEST_STANDARD): 📎 opens the phone picker, chip shows ⏳→✅, ✕ removes, Send with a photo.
4. Check on gandalf: `which pdftotext ffmpeg ffprobe` (apt: poppler-utils, ffmpeg) — unconfirmed from here.

## Limits / notes
- 45 MB per file, 8 files per message, ~40k characters per file to the model (80k per message).
- Picture reading waits for the 6 GB card if ComfyUI is busy.
- Only plain talk turns carry attachments — not 🔀 Ask-all or the build-prompt writer.
- Another session had uncommitted 🎯 G6 focus work in `ailab/server.py`, `guided.py`, `labchat.py` at commit time — left
  unstaged; only the attachment hunks went in.

Continue: `continue guided attachments from the 2026-11-27 handoff`
