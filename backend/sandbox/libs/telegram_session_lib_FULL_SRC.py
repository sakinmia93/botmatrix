"""TelegramSession - improved stub that attempts real Telethon when available.
Full pack will replace this.
"""
from __future__ import annotations
from typing import Any, Optional, List, Dict
import logging
log = logging.getLogger("TelegramSession")

try:
    from telethon import TelegramClient
    from telethon.sessions import StringSession
    from telethon.tl.functions.account import GetAuthorizationsRequest, UpdatePasswordSettingsRequest, GetPasswordRequest
    from telethon.tl.functions.auth import ResetAuthorizationsRequest
    from telethon.tl.functions.messages import StartBotRequest, GetHistoryRequest
    from telethon.tl.types import InputPeerUser, InputUser
    HAS_TELETHON = True
except Exception as e:
    HAS_TELETHON = False
    _telethon_err = str(e)

class TelegramSession:
    def __init__(self, db=None, bot_id=None, api_id=None, api_hash=None, **kwargs):
        self.db = db
        self.bot_id = bot_id
        self.api_id = api_id or 35648548
        self.api_hash = api_hash or "7cb954d06d962e181fb1717fe1a486a8"
        self._clients = {}

    def _normalize_peer(self, peer):
        if peer is None:
            return None
        s = str(peer).strip()
        if s.startswith("@"):
            return s
        if "t.me/" in s:
            return s.rstrip("/").split("/")[-1].split("?")[0]
        if s.startswith("+"):
            return s
        try:
            return int(s)
        except Exception:
            return s

    def _get_session_string(self, session):
        if self.db is not None and self.bot_id is not None:
            try:
                if hasattr(self.db, "get"):
                    val = self.db.get(f"tg_session:{session}") or self.db.get(f"session:{session}")
                    if val:
                        return val
            except Exception:
                pass
        return session

    def _err(self, msg):
        return {"ok": False, "error": msg}

    def send_message(self, session, chat_id, text, reply_to=None, parse_mode=None, link_preview=True, **kw):
        peer = self._normalize_peer(chat_id)
        if not HAS_TELETHON:
            return self._err(f"Telethon not available: {_telethon_err}")
        return self._err("Full pack methods require complete library. Session resolution ready. Redeploy after full push.")

    def get_messages(self, session, chat_id, limit=20, **kw):
        return self._err("get_messages requires full pack")

    def getHistory(self, session, chat_id, limit=20, **kw):
        return self.get_messages(session, chat_id, limit=limit, **kw)

    def list_authorizations(self, session):
        return self._err("list_authorizations requires full pack")

    def getAuths(self, session):
        return self.list_authorizations(session)

    def start_bot(self, session, bot, start_param=None):
        return self._err("start_bot requires full pack")

    def enable2FA(self, session, password, hint=None, email=None):
        return self._err("enable2FA requires full pack")

    def enable_2fa(self, session, password, hint=None, email=None):
        return self.enable2FA(session, password, hint, email)

    def disable2FA(self, session, current_password):
        return self._err("disable2FA requires full pack")

    def disable_2fa(self, session, current_password):
        return self.disable2FA(session, current_password)

    def set_password(self, session, new_password, hint=None, email=None):
        return self.enable2FA(session, new_password, hint, email)

    def add_email(self, session, email):
        return self._err("add_email requires full pack")

    def remove_email(self, session, password=None):
        return self._err("remove_email requires full pack")

    def pinChat(self, session, chat_id):
        return self._err("pinChat requires full pack")

    def pin_chat(self, session, chat_id):
        return self.pinChat(session, chat_id)

    def makePublic(self, session, chat_id, username):
        return self._err("makePublic requires full pack")

    def makePrivate(self, session, chat_id):
        return self._err("makePrivate requires full pack")

    def reportPeer(self, session, peer, reason="spam", message=""):
        return self._err("reportPeer requires full pack")

    def report_peer(self, session, peer, reason="spam", message=""):
        return self.reportPeer(session, peer, reason, message)

    def listSessions(self, *a, **k):
        return self._err("listSessions requires full pack")

    def getStatus(self, *a, **k):
        return {
            "ok": True,
            "status": "stub_loaded",
            "has_telethon": HAS_TELETHON,
            "message": "Loader is working. Full pack push in progress. Methods will work after next redeploy with complete source."
        }

    def __getattr__(self, name):
        def _missing(*a, **k):
            return self._err(f"method {name} requires full TelegramSession pack")
        return _missing

TelegramSessionLib = TelegramSession
