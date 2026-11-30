"""Shared steps for Hermes page touch tests (2026-11-29): the 🔒 privacy fold and the nav bar's ⋯ More theme.

Pages mark personal blocks `data-private`; hermes-nav.js puts a "🔒 Private · tap to show" face (button.hx-priv-face)
right before each one, so a test must tap that face before it can tap anything inside. On a phone the nav bar also
folds the page's own #theme button away (data-hn-theme) — the theme lives in ⋯ More › Settings › Theme."""
from __future__ import annotations

import json

import guided_touch as GT
import guided_focus_touch as GF

ev, check, wait_for, tap = GT.ev, GT.check, GT.wait_for, GF.tap


def open_private(el_id: str, label: str) -> bool:
    """Real tap on the 🔒 face in front of #<el_id>. True when the block shows (or was never folded)."""
    q = f"document.getElementById({json.dumps(el_id)})"
    state = ev(f"(()=>{{const e={q}; if(!e) return 'missing'; if(!e.hasAttribute('data-private')||e.classList.contains('hx-priv-open')) return 'open';"
               f" const f=e.previousElementSibling; if(!f||!f.classList.contains('hx-priv-face')) return 'noface'; f.id='pf-'+e.id; return 'face'}})()")
    if state == "open":
        return True
    if state != "face":
        return check(f"🔒 {label}: face found", False, state)
    tap(f"#pf-{el_id}", 0, f"🔒 {label}")
    return check(f"🔒 {label} shows", wait_for(f"{q}.classList.contains('hx-priv-open')", 5))


def _visible(sel: str) -> bool:
    return bool(ev(f"(()=>{{const e=document.querySelector({json.dumps(sel)}); return !!e && e.getClientRects().length>0 && e.getBoundingClientRect().width>0}})()"))


def flip_theme(label: str = "theme") -> bool:
    """Flip light/dark the way a phone user can: the page's own #theme if it shows, else ⋯ More › Theme.
    The native <select> picker can't be driven by adb taps, so after the real ⋯ More tap the choice is set by script."""
    was = ev("document.documentElement.getAttribute('data-theme')")
    cond = f"document.documentElement.getAttribute('data-theme')!=={'null' if was is None else json.dumps(was)}"
    if _visible("#theme"):
        tap("#theme", 0, label)
    else:
        tap("#hnav-more", 0, f"⋯ More ({label})")
        if not check(f"⋯ More opens ({label})", wait_for("!!document.querySelector('#hn-menu.hn-open #hn-th')", 5)):
            return False
        ev("(()=>{const s=document.getElementById('hn-th'); s.value=(document.documentElement.getAttribute('data-theme')==='dark')?'light':'dark';"
           " s.dispatchEvent(new Event('change',{bubbles:true})); return 1})()")
        # close it the way the bar does (its own toggle) — pulling the class off left the bar thinking it was open,
        # so the next ⋯ More tap closed it instead (selfbuild touch test 2026-11-30)
        ev("(()=>{const m=document.getElementById('hn-menu'), b=document.getElementById('hnav-more');"
           " if(m && m.classList.contains('hn-open') && b) b.click(); if(m) m.classList.remove('hn-open'); return 1})()")
    return check(f"{label} flips", wait_for(cond, 5))

def tap_slot(text: str, page_sel: str, label: str) -> None:
    """Tap a page button that hermes-nav lifted into its bar (2026-11-30): the page's own copy is hidden, the bar copy
    shows on wide screens, and on a phone it sits in ⋯ More — tap it where a person would find it."""
    find = "[...document.querySelectorAll('{0}')].findIndex(b=>b.offsetParent&&b.textContent.includes(" + json.dumps(text) + "))"
    i = ev(find.format("#hnav button,#hnav a"))
    if isinstance(i, int) and i >= 0:
        return tap("#hnav button,#hnav a", i, label)
    if _visible(page_sel):
        return tap(page_sel, 0, label)
    tap("#hnav-more", 0, f"⋯ More (for {label})")
    wait_for("!!document.querySelector('#hn-menu.hn-open')", 5)
    j = ev(find.format("#hn-menu button,#hn-menu a"))
    tap("#hn-menu button,#hn-menu a", j if isinstance(j, int) and j >= 0 else 0, f"{label} (in ⋯ More)")
