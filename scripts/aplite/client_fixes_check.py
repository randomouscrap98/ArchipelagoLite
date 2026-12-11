"""Client fixes (aplite/client_fixes.py) against the real custom apworlds, with fake contexts calling the exact lines that
crashed. Usage: SKIP_REQUIREMENTS_UPDATE=1 PYTHONPATH=. <aplite venv python> scripts/aplite/client_fixes_check.py"""
import asyncio, sys, types
sys.modules.setdefault("dolphin_memory_engine", types.ModuleType("dolphin_memory_engine"))  # not installable here
import CommonClient
from aplite import client_fixes
from aplite.client_fixes import NullUI
client_fixes.install()
ok = True
def check(label, cond):
    global ok; ok &= bool(cond); print("ok  " if cond else "FAIL", label)

async def main():
    # Warioworld: client module loads with the kvui stand-in, which is gone afterwards
    from worlds.WarioworldAP import WwClient
    check("ww: client imports without kivy", True)
    check("ww: kvui stand-in not left in sys.modules", "kvui" not in sys.modules)
    check("ww: module got the stand-in", isinstance(WwClient.kvui, types.ModuleType))
    ctx = WwClient.WwContext(None, None)
    check("ww: ctx.ui is NullUI", isinstance(ctx.ui, NullUI) and not ctx.ui)
    ctx.spritelings = 3; ctx.slotdata = {"spriteling requirement": 40}
    ctx.ui.spritelingcountupdate(ctx.spritelings, ctx.slotdata["spriteling requirement"])  # WwClient.py:456/500/540
    check("ww: unguarded spritelingcountupdate is harmless", True)
    # Luigi's Mansion
    from worlds.luigismansion import LMClient
    lm = LMClient.LMContext(None, None)
    check("lm: ctx.ui is NullUI", isinstance(lm.ui, NullUI))
    lm.ui.important_labels["Boos"].text = "Caught Boos"  # LMClient.py:311-317
    lm.ui.update_king_boo_label(1); lm.ui.update_balcony_boo_label(2)
    check("lm: connect-path ui lines are harmless", True)
    # DKC
    from worlds.AutoSNIClient import AutoSNIClientRegister
    handler = AutoSNIClientRegister.game_handlers["Donkey Kong Country"]
    await handler.handle_barrel_label(types.SimpleNamespace(ui=None), None)
    check("dkc: handle_barrel_label is a no-op (no kvui import)", "kvui" not in sys.modules)
    check("dkc: class method untouched", "handle_barrel_label" in type(handler).__dict__)
    # Banjo-Tooie: tab_items stand-in, item tracker refresh is harmless
    from worlds.banjo_tooie import BTClient
    started = []
    async def fake_patch_and_run(show_path): started.append(show_path)
    real_patch_and_run, BTClient.patch_and_run = BTClient.patch_and_run, fake_patch_and_run
    bt = BTClient.BanjoTooieContext(None, None)
    check("bt: no stand-in before the next tick (game unset during super().__init__)", not hasattr(bt, "tab_items"))
    await asyncio.sleep(0)
    check("bt: tab_items is NullUI", isinstance(bt.tab_items, NullUI))
    check("bt: ui stays None", bt.ui is None)
    BTClient.BanjoTooieItemTracker(bt)  # BTClient.py:557 -> 290
    check("bt: item tracker refresh is harmless", True)
    await asyncio.sleep(0)
    check("bt: patch_and_run(True) started once", started == [True])
    from aplite.client_fixes import apply; apply(bt); await asyncio.sleep(0)
    check("bt: not started again on a later apply", started == [True])
    BTClient.patch_and_run = real_patch_and_run
    # others untouched
    # others untouched
    plain = CommonClient.CommonContext(None, None)
    check("plain ctx: ui stays None", plain.ui is None)
    from worlds.tracker.TrackerClient import TrackerGameContext
    ut = TrackerGameContext(None, None)
    check("UT ctx: ui stays None", ut.ui is None)
    # messages still go to the log, not to the stand-in
    check("on_print_json skips the falsy stand-in", not ctx.ui)
    try:
        import kvui
        check("kvui import elsewhere still fails (no global stub)", False)
    except ImportError:
        check("kvui import elsewhere still fails (no global stub)", True)

asyncio.run(main())
print("ALL OK" if ok else "FAILED")
