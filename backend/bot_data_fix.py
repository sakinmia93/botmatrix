"""Harden Bot.saveData / User.saveData commits + sendmessage alias."""
from __future__ import annotations
import logging

log = logging.getLogger("botmatrix.bot_data_fix")


def install() -> None:
    try:
        from backend.sandbox import context_objects as co
    except Exception as e:
        log.warning("context_objects import: %s", e)
        return

    BDO = getattr(co, "BotDataObject", None)
    if BDO is not None and not getattr(BDO, "_bm_save_patched", False):
        _orig_set = BDO.set

        def set(self, key, value):
            try:
                return _orig_set(self, key, value)
            except Exception as e:
                log.exception("BotDataObject.set failed key=%s: %s", key, e)
                try:
                    self._db.rollback()
                except Exception:
                    pass
                return _orig_set(self, key, value)

        BDO.set = set
        BDO._bm_save_patched = True

    UO = getattr(co, "UserObject", None)
    if UO is not None and not getattr(UO, "_bm_save_patched", False):
        _orig_uset = UO.set

        def uset(self, key, value, user=None):
            try:
                return _orig_uset(self, key, value, user=user)
            except Exception as e:
                log.exception("UserObject.set failed key=%s: %s", key, e)
                try:
                    self._db.rollback()
                except Exception:
                    pass
                return _orig_uset(self, key, value, user=user)

        UO.set = uset
        UO._bm_save_patched = True

    if BDO is not None:
        _orig_ga = getattr(BDO, "__getattr__", None)

        def __getattr__(self, name):
            low = (name or "").lower()
            if low == "sendmessage" and hasattr(self, "sendMessage"):
                return getattr(self, "sendMessage")
            if low == "sendphoto" and hasattr(self, "sendPhoto"):
                return getattr(self, "sendPhoto")
            if callable(_orig_ga):
                return _orig_ga(self, name)
            raise AttributeError(name)

        BDO.__getattr__ = __getattr__

    log.info("bot_data_fix installed")
