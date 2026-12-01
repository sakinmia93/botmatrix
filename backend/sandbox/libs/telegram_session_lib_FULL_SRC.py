"""TelegramSession - functional implementation using Telethon.
Flexible signatures to match how BotMatrix calls the methods.
Includes sendCode / signIn for login flow.
"""
from __future__ import annotations
from typing import Any, Optional, List, Dict
import logging
import asyncio
log = logging.getLogger("TelegramSession")

try:
    from telethon import TelegramClient
    from telethon.sessions import StringSession
    from telethon.tl.functions.account import GetPasswordRequest, GetAuthorizationsRequest
    from telethon.tl.functions.messages import StartBotRequest
    HAS_TELETHON = True
except Exception as e:
    HAS_TELETHON = False
    _telethon_err = str(e)

class TelegramSession:
    def __init__(self, db=None, bot_id=None, api_id=None, api_hash=None, *args, **kwargs):
        self.db = db
        self.bot_id = str(bot_id) if bot_id is not None else None
        self.api_id = int(api_id or kwargs.get("api_id") or 35648548)
        self.api_hash = str(api_hash or kwargs.get("api_hash") or "7cb954d06d962e181fb1717fe1a486a8")
        self._clients = {}

    def _normalize_peer(self, peer):
        if peer is None: return None
        s = str(peer).strip()
        if s.startswith("@"): return s
        if "t.me/" in s: return s.rstrip("/").split("/")[-1].split("?")[0]
        if s.startswith("+"): return s
        try: return int(s)
        except Exception: return s

    def _get_session_string(self, session):
        if session and isinstance(session, str) and len(session) > 30 and not str(session).startswith("+"):
            return session
        if self.db is not None:
            try:
                keys = []
                if session is not None:
                    keys += [f"tg_session:{session}", f"session:{session}", str(session)]
                if self.bot_id:
                    keys += [f"tg:{self.bot_id}:{session}", f"userbot:{self.bot_id}", f"tg_session:{self.bot_id}"]
                for k in keys:
                    if hasattr(self.db, "get"):
                        val = self.db.get(k)
                        if val and isinstance(val, str) and len(val) > 30:
                            return val
            except Exception as e:
                log.warning("db session lookup: %s", e)
        return session

    def _run(self, coro):
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                import concurrent.futures
                with concurrent.futures.ThreadPoolExecutor() as pool:
                    return pool.submit(asyncio.run, coro).result(timeout=90)
            return loop.run_until_complete(coro)
        except Exception:
            return asyncio.run(coro)

    async def _client(self, session_str: str):
        if not HAS_TELETHON:
            raise RuntimeError(f"Telethon not available: {_telethon_err}")
        if not session_str or len(str(session_str)) < 20:
            raise RuntimeError("No valid session string found")
        client = TelegramClient(StringSession(str(session_str)), self.api_id, self.api_hash)
        await client.connect()
        if not await client.is_user_authorized():
            await client.disconnect()
            raise RuntimeError("Session is not authorized / logged out")
        return client

    def _err(self, msg):
        return {"ok": False, "error": str(msg)}

    def getStatus(self, *a, **k):
        return {"ok": True, "status": "functional", "has_telethon": HAS_TELETHON, "api_id": self.api_id, "message": "TelegramSession functional layer active"}

    def getMe(self, session=None, *a, **kw):
        if not HAS_TELETHON: return self._err(f"Telethon not available: {_telethon_err}")
        ss = self._get_session_string(session or (a[0] if a else None))
        async def _do():
            client = await self._client(ss)
            try:
                me = await client.get_me()
                return {"ok": True, "id": me.id, "first_name": me.first_name, "last_name": me.last_name, "username": me.username, "phone": me.phone, "premium": getattr(me, "premium", False)}
            finally:
                await client.disconnect()
        try: return self._run(_do())
        except Exception as e: return self._err(e)

    def getPasswordInfo(self, session=None, *a, **kw):
        if not HAS_TELETHON: return self._err(f"Telethon not available: {_telethon_err}")
        ss = self._get_session_string(session or (a[0] if a else None))
        async def _do():
            client = await self._client(ss)
            try:
                pwd = await client(GetPasswordRequest())
                return {"ok": True, "has_password": pwd.has_password, "hint": getattr(pwd, "hint", None), "email_unconfirmed_pattern": getattr(pwd, "email_unconfirmed_pattern", None), "has_recovery": getattr(pwd, "has_recovery", False)}
            finally:
                await client.disconnect()
        try: return self._run(_do())
        except Exception as e: return self._err(e)

    def list_authorizations(self, session=None, *a, **kw):
        if not HAS_TELETHON: return self._err(f"Telethon not available: {_telethon_err}")
        ss = self._get_session_string(session or (a[0] if a else None))
        async def _do():
            client = await self._client(ss)
            try:
                result = await client(GetAuthorizationsRequest())
                auths = []
                for auth in result.authorizations:
                    auths.append({"hash": auth.hash, "device_model": auth.device_model, "platform": auth.platform, "system_version": auth.system_version, "app_name": auth.app_name, "app_version": auth.app_version, "date_created": str(getattr(auth, "date_created", "")), "date_active": str(getattr(auth, "date_active", "")), "ip": auth.ip, "country": auth.country, "region": auth.region, "current": auth.current})
                return {"ok": True, "authorizations": auths}
            finally:
                await client.disconnect()
        try: return self._run(_do())
        except Exception as e: return self._err(e)

    def getAuths(self, session=None, *a, **kw):
        return self.list_authorizations(session, *a, **kw)

    def send_message(self, session=None, chat_id=None, text=None, *a, **kw):
        if chat_id is None and len(a) >= 1: chat_id = a[0]
        if text is None and len(a) >= 2: text = a[1]
        if not HAS_TELETHON: return self._err(f"Telethon not available: {_telethon_err}")
        ss = self._get_session_string(session)
        peer = self._normalize_peer(chat_id)
        async def _do():
            client = await self._client(ss)
            try:
                entity = await client.get_entity(peer)
                msg = await client.send_message(entity, text or "", reply_to=kw.get("reply_to"), parse_mode=kw.get("parse_mode"), link_preview=kw.get("link_preview", True))
                return {"ok": True, "id": msg.id, "date": str(msg.date)}
            finally:
                await client.disconnect()
        try: return self._run(_do())
        except Exception as e: return self._err(e)

    def get_messages(self, session=None, chat_id=None, limit=20, *a, **kw):
        if chat_id is None and len(a) >= 1: chat_id = a[0]
        if not HAS_TELETHON: return self._err(f"Telethon not available: {_telethon_err}")
        ss = self._get_session_string(session)
        peer = self._normalize_peer(chat_id)
        async def _do():
            client = await self._client(ss)
            try:
                entity = await client.get_entity(peer)
                msgs = await client.get_messages(entity, limit=int(limit or 20))
                out = [{"id": m.id, "text": m.message or "", "date": str(m.date), "out": m.out} for m in msgs]
                return {"ok": True, "messages": out}
            finally:
                await client.disconnect()
        try: return self._run(_do())
        except Exception as e: return self._err(e)

    def getHistory(self, session=None, chat_id=None, limit=20, *a, **kw):
        return self.get_messages(session, chat_id, limit, *a, **kw)

    def start_bot(self, session=None, bot=None, start_param=None, *a, **kw):
        if bot is None and len(a) >= 1: bot = a[0]
        if start_param is None and len(a) >= 2: start_param = a[1]
        if not HAS_TELETHON: return self._err(f"Telethon not available: {_telethon_err}")
        ss = self._get_session_string(session)
        bot_peer = self._normalize_peer(bot)
        async def _do():
            client = await self._client(ss)
            try:
                entity = await client.get_entity(bot_peer)
                if start_param:
                    await client(StartBotRequest(bot=entity, peer=entity, start_param=str(start_param)))
                else:
                    await client.send_message(entity, "/start")
                return {"ok": True, "bot": str(bot_peer), "param": start_param}
            finally:
                await client.disconnect()
        try: return self._run(_do())
        except Exception as e: return self._err(e)

    def create(self, *args, **kwargs):
        phone = None
        session = None
        if len(args) >= 2:
            session = args[0]; phone = args[1]
        elif len(args) == 1:
            phone = args[0]
        phone = kwargs.get("phone") or phone
        session = kwargs.get("session") or session
        if not phone:
            return self._err("Usage: provide phone number e.g. +8801XXXXXXXXX")
        return {"ok": False, "error": "create/login flow requires pending code state. Use sendCode then signIn. Phone received: " + str(phone), "phone": str(phone), "session_provided": bool(session)}

    def sendCode(self, session=None, phone=None, *a, **kw):
        if phone is None and len(a) >= 1: phone = a[0]
        if session and not phone and str(session).startswith("+"): phone = session
        phone = kw.get("phone") or phone
        if not phone: return self._err("phone required for sendCode")
        if not HAS_TELETHON: return self._err(f"Telethon not available: {_telethon_err}")
        async def _do():
            client = TelegramClient(StringSession(), self.api_id, self.api_hash)
            await client.connect()
            try:
                result = await client.send_code_request(str(phone))
                return {"ok": True, "phone": str(phone), "phone_code_hash": result.phone_code_hash, "type": str(getattr(result, "type", ""))}
            finally:
                await client.disconnect()
        try: return self._run(_do())
        except Exception as e: return self._err(e)

    def send_code(self, *a, **kw):
        return self.sendCode(*a, **kw)

    def signIn(self, session=None, phone=None, code=None, phone_code_hash=None, *a, **kw):
        phone = kw.get("phone") or phone or (a[0] if a else None)
        code = kw.get("code") or code or (a[1] if len(a) > 1 else None)
        phone_code_hash = kw.get("phone_code_hash") or phone_code_hash or (a[2] if len(a) > 2 else None)
        if not phone or not code: return self._err("phone and code required")
        if not HAS_TELETHON: return self._err(f"Telethon not available: {_telethon_err}")
        async def _do():
            client = TelegramClient(StringSession(), self.api_id, self.api_hash)
            await client.connect()
            try:
                if phone_code_hash:
                    await client.sign_in(phone=str(phone), code=str(code), phone_code_hash=str(phone_code_hash))
                else:
                    await client.sign_in(phone=str(phone), code=str(code))
                me = await client.get_me()
                session_str = client.session.save()
                return {"ok": True, "session": session_str, "id": me.id, "first_name": me.first_name, "username": me.username, "phone": me.phone}
            finally:
                await client.disconnect()
        try: return self._run(_do())
        except Exception as e: return self._err(e)

    def sign_in(self, *a, **kw):
        return self.signIn(*a, **kw)

    def enable2FA(self, session=None, password=None, *a, **kw):
        return self._err("enable2FA full flow coming next")
    def enable_2fa(self, *a, **kw): return self.enable2FA(*a, **kw)
    def disable2FA(self, *a, **kw): return self._err("disable2FA requires full password flow")
    def disable_2fa(self, *a, **kw): return self.disable2FA(*a, **kw)
    def set_password(self, *a, **kw): return self.enable2FA(*a, **kw)
    def add_email(self, *a, **kw): return self._err("add_email requires full pack")
    def remove_email(self, *a, **kw): return self._err("remove_email requires full pack")
    def pinChat(self, *a, **kw): return self._err("pinChat requires full pack")
    def pin_chat(self, *a, **kw): return self.pinChat(*a, **kw)
    def makePublic(self, *a, **kw): return self._err("makePublic requires full pack")
    def makePrivate(self, *a, **kw): return self._err("makePrivate requires full pack")
    def reportPeer(self, *a, **kw): return self._err("reportPeer requires full pack")
    def report_peer(self, *a, **kw): return self.reportPeer(*a, **kw)
    def listSessions(self, *a, **kw): return self._err("listSessions requires full pack")
    def listGifts(self, *a, **kw): return self._err("listGifts requires full pack / premium features")

    def __getattr__(self, name):
        def _missing(*a, **k):
            return self._err(f"method {name} requires full TelegramSession pack")
        return _missing

TelegramSessionLib = TelegramSession
