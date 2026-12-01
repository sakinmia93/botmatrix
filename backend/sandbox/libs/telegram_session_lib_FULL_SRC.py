"""Minimal working TelegramSession for BotMatrix (placeholder until full pack is fully pushed)."""
from __future__ import annotations
import asyncio
from typing import Any, Optional, List, Dict

class TelegramSession:
    def __init__(self, db=None, bot_id=None, **kwargs):
        self.db = db
        self.bot_id = bot_id
        self._clients = {}

    def _normalize_peer(self, peer):
        if peer is None:
            return None
        s = str(peer).strip()
        if s.startswith("@"):
            return s
        if s.startswith("https://t.me/") or s.startswith("t.me/"):
            return s.split("/")[-1].split("?")[0]
        if s.startswith("+"):
            return s
        try:
            return int(s)
        except Exception:
            return s

    async def _with_client(self, session, coro_factory):
        raise RuntimeError("Full TelegramSession pack not yet loaded on server. Redeploy after complete pack push.")

    def send_message(self, session, chat_id, text, reply_to=None, parse_mode=None, link_preview=True, **kw):
        peer = self._normalize_peer(chat_id)
        return {"ok": False, "error": "full pack not loaded", "peer": peer, "text": text}

    def get_messages(self, session, chat_id, limit=20, **kw):
        return {"ok": False, "error": "full pack not loaded", "peer": self._normalize_peer(chat_id)}

    def getHistory(self, session, chat_id, limit=20, **kw):
        return self.get_messages(session, chat_id, limit=limit, **kw)

    def list_authorizations(self, session):
        return {"ok": False, "error": "full pack not loaded"}

    def getAuths(self, session):
        return self.list_authorizations(session)

    def start_bot(self, session, bot, start_param=None):
        return {"ok": False, "error": "full pack not loaded", "bot": bot, "param": start_param}

    def enable2FA(self, session, password, hint=None, email=None):
        return {"ok": False, "error": "full pack not loaded"}

    def enable_2fa(self, session, password, hint=None, email=None):
        return self.enable2FA(session, password, hint, email)

    def disable2FA(self, session, current_password):
        return {"ok": False, "error": "full pack not loaded"}

    def disable_2fa(self, session, current_password):
        return self.disable2FA(session, current_password)

    def set_password(self, session, new_password, hint=None, email=None):
        return self.enable2FA(session, new_password, hint, email)

    def add_email(self, session, email):
        return {"ok": False, "error": "full pack not loaded"}

    def remove_email(self, session, password=None):
        return {"ok": False, "error": "full pack not loaded"}

    def pinChat(self, session, chat_id):
        return {"ok": False, "error": "full pack not loaded"}

    def pin_chat(self, session, chat_id):
        return self.pinChat(session, chat_id)

    def makePublic(self, session, chat_id, username):
        return {"ok": False, "error": "full pack not loaded"}

    def makePrivate(self, session, chat_id):
        return {"ok": False, "error": "full pack not loaded"}

    def reportPeer(self, session, peer, reason="spam", message=""):
        return {"ok": False, "error": "full pack not loaded"}

    def report_peer(self, session, peer, reason="spam", message=""):
        return self.reportPeer(session, peer, reason, message)

    def listSessions(self, *a, **k):
        return {"ok": False, "error": "full pack not loaded"}

    def __getattr__(self, name):
        def _missing(*a, **k):
            return {"ok": False, "error": f"method {name} requires full TelegramSession pack"}
        return _missing

TelegramSessionLib = TelegramSession
