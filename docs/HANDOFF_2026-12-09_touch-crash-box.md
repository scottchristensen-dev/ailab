# Handoff 2026-12-09 — a phone crash box no longer ends a touch test

**Branch:** `cowork/iris-m8` · the ailab half of `~/hermes/docs/HANDOFF_2026-12-09_iris-menus-m8.md` (read that for
the whole picture). Shared helper, so this lands in `ailab`, not `hermes`.

## What happened
The Iris menus Argus run quit with `ui-dump-no-webview.xml`. The dump showed an Android crash box over the page:
**"Speech Services by Google keeps stopping"**. Google's speech service had died; the app under test was fine
underneath. `webview_bottom()` only knew how to close *Chrome's* own prompts (`POPUP_NO`), so it looked four times,
saw no WebView, and ended the run.

## `tools/guided_focus_touch.py`
- **`crash_dialog(xml)`** — the box's title, read off `android:id/alertTitle` only. Page text inside the WebView
  can say "has stopped" with nothing wrong, so a looser match would invent crashes.
- **`dismiss_crash(xml)`** — taps *Close app* (then *Close*, *OK*). The box belongs to the app that died, so
  closing it brings the page back. `True` closed · `False` no box · `None` the box is **ours**.
- **`OURS`** — `""` by default, so the Guided Focus test behaves exactly as before. `iris_app_touch.py` sets
  `GF.OURS = "Iris"`; when the dead app is ours the run stops and says so rather than tapping itself away.
- **`_xml_only(xml)`** — trims to `</hierarchy>`; see the craft note below.
- **`_text_bounds`** now parses the dump instead of running two attribute-order regexes over it.

`tests/test_touch_crash_box.py` — 14 checks, no phone, no adb, no emulator.

```craft
kind: touch-test
when: reading an Android `adb shell uiautomator dump` with a real XML parser
do: trim the text to the last `</hierarchy>` before parsing — never hand the raw capture to ElementTree
why: adb appends its own line after the document ("UI hierchary dumped to: /dev/tty", its typo). The first cut of
     this fix passed 11 hand-built tests and still found nothing in the real 2026-12-09 Argus dump: ET.fromstring
     raised "junk after document element: line 1, column 4168" and the except-branch returned "no crash box", so
     the run would have died exactly as before. The old regexes never noticed because a regex ignores trailing
     junk. Verified against the real file once _xml_only() was in: title found, Close app at [71,1302][1009,1434].
```

Continue: `continue Iris menus from the 2026-12-09 M8 handoff`
