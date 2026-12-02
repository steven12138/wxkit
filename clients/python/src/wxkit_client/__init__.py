"""Python client for the wxkit service, with the same API as the in-process ``wxkit.Bot``.

The API follows Wechaty (events, Contact / Room / Message, finders) with itchat conveniences
(``msg_register``, ``send``), so a bot written against ``wxkit`` runs unchanged against a
``wxkit serve`` on this machine or another one::

    from wxkit_client import Bot, MessageType

    bot = Bot("http://127.0.0.1:8790")              # wxkit serve --instance sandbox:agent

    @bot.on("message")
    async def on_message(msg):
        if msg.self():
            return
        if msg.text() == "ding":
            await msg.say("dong")
        room = msg.room()
        if room and msg.mention_self():
            await msg.reply_quote("在呢", msg.talker())   # quote it and @ the sender back

    @bot.msg_register(MessageType.Text, is_group_chat=True)   # itchat: return a reply
    def group(msg):
        return "收到" if msg.mention_self() else None

    bot.run()

Everything is async and talks HTTP + Server-Sent Events; the only dependency is httpx.
"""

from __future__ import annotations

import asyncio
import inspect
import json
from collections import defaultdict
from datetime import datetime
from enum import Enum
from typing import Any, Callable

import httpx

__all__ = ["Bot", "Wechaty", "Contact", "Room", "Message", "Member", "MessageType", "ContactType",
           "Quote", "WxkitError"]
__version__ = "0.1.0"


class WxkitError(Exception):
    """The service refused or failed a request (``status``: HTTP status; ``code``: the service's)."""

    def __init__(self, message: str, status: int = 0, code: str | None = None):
        super().__init__(message)
        self.status, self.code = status, code


class MessageType(str, Enum):
    """Same names as ``wxkit.MessageType`` (Wechaty's message types)."""
    Unknown = "Unknown"
    Attachment = "Attachment"
    Audio = "Audio"
    Contact = "Contact"
    ChatHistory = "ChatHistory"
    Emoticon = "Emoticon"
    Image = "Image"
    Text = "Text"
    Location = "Location"
    MiniProgram = "MiniProgram"
    GroupNote = "GroupNote"
    Transfer = "Transfer"
    RedEnvelope = "RedEnvelope"
    Recalled = "Recalled"
    Url = "Url"
    Video = "Video"
    Post = "Post"
    System = "System"

    @classmethod
    def of(cls, name: str) -> "MessageType":
        try:
            return cls(name)
        except ValueError:
            return cls.Unknown


class ContactType(str, Enum):
    Unknown = "Unknown"
    Personal = "Personal"
    Official = "Official"
    Corporation = "Corporation"


class Contact:
    def __init__(self, bot: "Bot", id: str, name: str = "", alias: str = "", type: str = "Personal"):
        self.bot, self.id, self._name, self._alias = bot, id, name, alias
        self._type = ContactType(type) if type in ContactType.__members__ else ContactType.Unknown

    def name(self) -> str:
        return self._name or self.id

    def alias(self) -> str:
        """Your remark for this contact ("" if none)."""
        return self._alias

    def display_name(self) -> str:
        return self._alias or self.name()

    def type(self) -> ContactType:
        return self._type

    def self(self) -> bool:
        return bool(self.bot._me) and self.id == self.bot._me

    async def say(self, text: str) -> "Message | None":
        return await self.bot.say(self.id, text)

    def __eq__(self, other):
        return isinstance(other, Contact) and other.id == self.id

    def __hash__(self):
        return hash(self.id)

    def __repr__(self):
        return f"Contact({self.id!r}, {self.display_name()!r})"


class Member(Contact):
    """A group member, with how they appear in that group."""

    def __init__(self, bot: "Bot", data: dict):
        super().__init__(bot, data["id"], data.get("nick", ""), data.get("remark", ""))
        self.group_nick = data.get("group_nick", "")
        self.room_alias = self.group_nick            # Wechaty: room.alias(member)

    def display_name(self) -> str:
        return self.group_nick or super().display_name()


class Room(Contact):
    def __init__(self, bot: "Bot", id: str, topic: str = ""):
        super().__init__(bot, id, topic, type="Unknown")

    def topic(self) -> str:
        return self._name or self.id

    async def say(self, text: str, *mentions: "Contact | str") -> "Message | None":
        """Wechaty's ``room.say(text, ...mentionList)``: real @ mentions (members are notified).
        A mention is a Contact / Member, a wxid, or a name as WeChat's @ list finds it."""
        return await self.bot.say(self.id, text, mentions=[getattr(m, "id", m) for m in mentions])

    async def member_all(self, query: str | None = None) -> list[Member]:
        """Wechaty's ``room.memberAll(query)``: all members, or those matching a name (best first)."""
        rows = await self.bot._get(f"/rooms/{self.id}/members", params={"q": query} if query else None)
        return [Member(self.bot, r) for r in rows]

    async def member(self, query: str) -> Member | None:
        """Wechaty's ``room.member(query)``: the one member a name points to (None if none or several)."""
        found = await self.member_all(query)
        return found[0] if len(found) == 1 else None

    memberAll = member_all

    def __repr__(self):
        return f"Room({self.id!r}, {self.topic()!r})"


class Quote:
    """The message a message quotes."""

    def __init__(self, talker_id: str, text: str):
        self.talker_id, self.text = talker_id, text

    def __repr__(self):
        return f"Quote({self.talker_id!r}, {self.text[:30]!r})"


class Message:
    def __init__(self, bot: "Bot", data: dict):
        self.bot, self.data = bot, data
        self.id = str(data.get("id", ""))

    def talker(self) -> Contact:
        return Contact(self.bot, self.data.get("talker", ""), self.data.get("talker_name", ""))

    def room(self) -> Room | None:
        room = self.data.get("room")
        return Room(self.bot, room, self.data.get("room_topic", "")) if room else None

    def conversation(self) -> Contact:
        """The chat this message is in: the room, or the other person."""
        return self.room() or Contact(self.bot, self.data.get("chat", ""))

    def text(self) -> str:
        return self.data.get("text", "") or ""

    def type(self) -> MessageType:
        return MessageType.of(self.data.get("type", "Unknown"))

    def self(self) -> bool:
        return bool(self.data.get("self"))

    def mention_self(self) -> bool:
        return bool(self.data.get("mention_self"))

    def quote(self) -> Quote | None:
        text = self.data.get("quote")
        return Quote(self.data.get("quote_talker") or "", text) if text else None

    def date(self) -> datetime:
        return datetime.fromtimestamp(self.data.get("timestamp") or 0)

    def age(self) -> float:
        return max(0.0, datetime.now().timestamp() - (self.data.get("timestamp") or 0))

    async def say(self, text: str, *mentions: "Contact | str") -> "Message | None":
        """Reply in the same chat (Wechaty ``message.say``)."""
        return await self.bot.say(self.data["chat"], text, mentions=[getattr(m, "id", m) for m in mentions])

    reply = say

    async def reply_quote(self, text: str, *mentions: "Contact | str") -> "Message | None":
        """Reply with this message quoted above the text (it must still be on screen in WeChat)."""
        return await self.bot.say(self.data["chat"], text, mentions=[getattr(m, "id", m) for m in mentions],
                                  quote=self.id)

    async def to_text(self) -> str:
        """A voice message's transcript (WeChat's own speech-to-text)."""
        return (await self.bot._post(f"/chats/{self.data['chat']}/messages/{self.id}/transcribe"))["text"]

    async def download(self, quality: str = "hd") -> bytes:
        """The file behind an image / video / sticker / file message (``quality``: hd or thumb)."""
        return await self.bot._bytes(f"/media/{self.data['chat']}/{self.id}", params={"quality": quality})

    def to_dict(self) -> dict:
        return dict(self.data)

    def __repr__(self):
        return f"Message({self.id}, {self.data.get('chat')}, {self.type().value}, {self.text()[:30]!r})"


class _Finder:
    """``bot.Contact`` / ``bot.Room``: Wechaty-style ``find`` / ``find_all``."""

    def __init__(self, bot: "Bot", rooms: bool):
        self.bot, self.rooms = bot, rooms

    async def find_all(self, query: str | dict | None = None) -> list:
        text = query.get("topic" if self.rooms else "name", "") if isinstance(query, dict) else (query or "")
        rows = await self.bot._get("/rooms" if self.rooms else "/contacts", params={"q": text} if text else None)
        if self.rooms:
            return [Room(self.bot, r["id"], r.get("topic", "")) for r in rows]
        return [Contact(self.bot, r["id"], r.get("name", ""), r.get("alias", ""), r.get("type", "Personal"))
                for r in rows]

    async def find(self, query: str | dict | None = None):
        """The one match: an exact id / name / topic first, else the only partial match."""
        found = await self.find_all(query)
        text = query.get("topic" if self.rooms else "name", "") if isinstance(query, dict) else (query or "")
        exact = [c for c in found if text in (c.id, c.name(), c.alias())]
        if len(exact) == 1:
            return exact[0]
        return found[0] if len(found) == 1 else None

    findAll = find_all


Handler = Callable[..., Any]


class Bot:
    """A wxkit service. Events: ``scan`` (url, status), ``login`` (user), ``logout``, ``ready``,
    ``message`` (Message), ``error`` (str)."""

    def __init__(self, url: str = "http://127.0.0.1:8790", token: str | None = None, timeout: float = 60):
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        self.url = url.rstrip("/")
        self.http = httpx.AsyncClient(base_url=self.url, headers=headers, timeout=timeout)
        self.handlers: dict[str, list[Handler]] = defaultdict(list)
        self._registered: list[tuple] = []
        self._task: asyncio.Task | None = None
        self._me = ""
        self.Contact = _Finder(self, rooms=False)
        self.Room = _Finder(self, rooms=True)

    # -- events ------------------------------------------------------------------------------
    def on(self, event: str, handler: Handler | None = None):
        """``bot.on("message", fn)`` or ``@bot.on("message")``; handlers may be async."""
        if handler is None:
            def decorate(fn: Handler) -> Handler:
                self.handlers[event].append(fn)
                return fn
            return decorate
        self.handlers[event].append(handler)
        return handler

    def msg_register(self, msg_type=None, is_friend_chat: bool = False, is_group_chat: bool = False):
        """itchat-style: the handler gets matching messages; a returned str is sent back. Without a
        flag it covers private chats, as in itchat. The first matching registration handles a message."""
        types = None if msg_type is None else {
            MessageType.of(t.value if isinstance(t, Enum) else str(t))
            for t in (msg_type if isinstance(msg_type, (list, tuple, set)) else [msg_type])}
        if not (is_friend_chat or is_group_chat):
            is_friend_chat = True

        def decorate(fn):
            self._registered.insert(0, (types, is_friend_chat, is_group_chat, fn))
            return fn
        return decorate

    async def _call(self, handler: Handler, *args):
        result = handler(*args)
        return await result if inspect.isawaitable(result) else result

    async def _emit(self, event: str, data: Any):
        if event == "login":
            self._me = data.get("id", "")
        args = {"message": lambda: (Message(self, data),),
                "scan": lambda: (data.get("url"), data.get("status")),
                "login": lambda: (Contact(self, data.get("id", ""), data.get("name", "")),),
                "logout": lambda: (Contact(self, data.get("id", "")),),
                "error": lambda: (data.get("error", data),)}.get(event, lambda: (data,))()
        for handler in self.handlers.get(event, []):
            try:
                await self._call(handler, *args)
            except Exception as error:      # a handler's bug must not stop the stream
                if event != "error":
                    await self._emit("error", {"error": f"{event} handler: {error!r}"})
        if event == "message":
            await self._dispatch_registered(args[0])

    async def _dispatch_registered(self, msg: Message):
        if msg.self():
            return
        for types, friend, group, fn in self._registered:
            in_group = msg.room() is not None
            if (types is None or msg.type() in types) and ((group and in_group) or (friend and not in_group)):
                try:
                    reply = await self._call(fn, msg)
                    if isinstance(reply, str) and reply:
                        await msg.say(reply)
                except Exception as error:
                    await self._emit("error", {"error": f"msg_register handler: {error!r}"})
                return

    async def listen(self):
        """Follow /events forever, reconnecting with backoff."""
        delay = 1.0
        while True:
            try:
                async with self.http.stream("GET", "/events", timeout=None) as response:
                    if response.status_code >= 400:
                        raise WxkitError(f"/events: HTTP {response.status_code}", response.status_code)
                    delay = 1.0
                    event, data = "message", []
                    async for line in response.aiter_lines():
                        if line.startswith("event:"):
                            event = line[6:].strip()
                        elif line.startswith("data:"):
                            data.append(line[5:].strip())
                        elif not line and data:
                            await self._emit(event, json.loads("\n".join(data)))
                            event, data = "message", []
            except (httpx.HTTPError, WxkitError) as error:
                await self._emit("error", {"error": f"event stream: {error}"})
            await asyncio.sleep(delay)
            delay = min(delay * 2, 30)

    async def start(self):
        status = await self.status()
        self._me = (status.get("user") or {}).get("id", "")
        self._task = asyncio.create_task(self.listen())

    async def stop(self):
        if self._task:
            self._task.cancel()
            await asyncio.gather(self._task, return_exceptions=True)
        await self.http.aclose()

    async def wait(self):
        if self._task:
            await self._task

    def run(self):
        """Blocking: follow events until Ctrl-C (itchat's ``run``)."""
        async def main():
            await self.start()
            try:
                await self.wait()
            finally:
                await self.stop()
        try:
            asyncio.run(main())
        except KeyboardInterrupt:
            pass

    # -- state -------------------------------------------------------------------------------
    async def status(self) -> dict:
        return await self._get("/status")

    async def is_logged_in(self) -> bool:
        return bool((await self.status()).get("logged_in"))

    async def user_self(self) -> Contact | None:
        user = (await self.status()).get("user")
        return Contact(self, user["id"], user.get("name", "")) if user else None

    # -- requests ----------------------------------------------------------------------------
    async def _request(self, method: str, path: str, **kwargs) -> httpx.Response:
        response = await self.http.request(method, path, **kwargs)
        if response.status_code >= 400:
            try:
                body = response.json()
            except ValueError:
                body = {}
            raise WxkitError(body.get("error") or body.get("detail") or response.text,
                             response.status_code, body.get("code"))
        return response

    async def _get(self, path: str, params: dict | None = None):
        return (await self._request("GET", path, params=params)).json()

    async def _post(self, path: str, json_body: dict | None = None):
        return (await self._request("POST", path, json=json_body or {})).json()

    async def _bytes(self, path: str, params: dict | None = None) -> bytes:
        return (await self._request("GET", path, params=params)).content

    async def say(self, to: "str | Contact", text: str, *, mentions: list[str] | None = None,
                  quote: str | int | None = None) -> Message | None:
        """Send text to a contact or group (a Contact, an id, a remark or a name). In groups,
        ``mentions`` are real @s; ``quote`` is the id of a message in that chat to reply to."""
        body: dict = {"to": getattr(to, "id", to), "text": text}
        if mentions:
            body["mentions"] = [getattr(m, "id", m) for m in mentions]
        if quote is not None:
            body["quote"] = str(quote)
        sent = (await self._post("/send", body)).get("message")
        return Message(self, sent) if sent else None

    async def say_image(self, to: "str | Contact", data: bytes, filename: str = "image.jpg") -> Message | None:
        response = await self._request("POST", "/send/image", data={"to": getattr(to, "id", to)},
                                       files={"file": (filename, data)})
        sent = response.json().get("message")
        return Message(self, sent) if sent else None

    async def send(self, msg: str, to_user_name: str = "filehelper") -> Message | None:
        """itchat's ``send(msg, toUserName)``."""
        return await self.say(to_user_name, msg)

    async def chats(self, limit: int = 100) -> list[dict]:
        return await self._get("/chats", params={"limit": limit})

    async def messages(self, chat: "str | Contact", limit: int = 50, after: int | None = None) -> list[Message]:
        params: dict = {"limit": limit}
        if after is not None:
            params["after"] = after
        rows = await self._get(f"/chats/{getattr(chat, 'id', chat)}/messages", params=params)
        return [Message(self, m) for m in rows]

    async def clear_quote(self, chat: "str | Contact") -> bool:
        return (await self._post(f"/chats/{getattr(chat, 'id', chat)}/quote/clear"))["cleared"]


Wechaty = Bot       # familiar name
