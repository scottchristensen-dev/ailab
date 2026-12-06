# HANDOFF 2026-12-06 — 🎭 Desk buddy chip in the Make box

Scott 06:25 ("3"): the Lab turns brand-new words into a desk buddy. `ailab/web/make.html`: chip 🎭 Desk buddy (also picked
when the words say "desk buddy", and `/make?kind=buddy`) → opens Hermes ▸ Media ▸ 🎭 Desk buddy with `?words=` → Hermes
`from_words` makes a framed head-to-toe start picture on gandalf's local SDXL, then the buddy (hermes
`docs/HANDOFF_2026-12-06_buddy-clean.md`). Needs the Lab connected to Hermes (hermes_url) and pop-ups allowed.

Checks: tests/test_front_door 13 passed; script `node --check` ok. Owed: `python3 ~/hermes/scripts/wt.py drop ailab buddy-chip`;
touch test the chip on the Argus phone.

```craft
kind: buddy
when: someone asks the Lab for a desk buddy / screen buddy from words
do: send it to the 🎭 Desk buddy chip (Hermes from_words), not 🎨 Make an image — Hermes adds the head-to-toe framing, fills cut-off parts and checks every beat
why: 2026-12-06 Vixxxen — a picture or clip that cuts her off can't become a clean buddy afterwards
```
