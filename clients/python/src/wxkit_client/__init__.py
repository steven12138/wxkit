"""Python client for the local wxkit service.

Start the service next to WeChat (``wxkit serve --instance sandbox:agent --port 8790``), then::

    from wxkit_client import Wxkit

    bot = Wxkit("http://127.0.0.1:8790")

    @bot.on("message")
    async def on_message(msg):
        if msg.room and msg.mention_self:
            await msg.reply_quote("在呢", msg.talker)        # quote it and @ the sender back
        elif msg.text == "ping":
            await msg.say("pong")

    bot.run()

Everything is async and talks HTTP + Server-Sent Events to the service; the only dependency is httpx.
"""

from __future__ import annotations

import asyncio
import inspect
import json
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any, Awaitable, Callable

import httpx

__all__ = ["Wxkit", "Message", "Contact", "Room", "Member", "WxkitError"]
__version__ = "0.1.0"


class WxkitError(Exception):
    """The service refused or failed a request (``status`` is the HTTP status, ``code`` the service's)."""

    def __init__(self, message: str, status: int = 0, code: str | None = None):
        super().__init__(message)
        self.status, self.code = status, code


@dataclass
class Contact:
    bot: "Wxkit" = field(repr=False)
    id: str
    name: str = ""
    alias: str = ""

    async def say(self, text: str) -> "Message | None":
        return await self.bot.say(self.id, text)


@dataclass
class Member:
    id: str
    name: str
    group_nick: str = ""
    remark: str = ""
    nick: str = ""


@dataclass
class Room:
    bot: "Wxkit" = field(repr=False)
    id: str
    topic: str = ""

    async def say(self, text: str, *mentions: "str | Member | Contact") -> "Message | None":
        """Send to the group; ``mentions`` are real @s (wxid, name/group nickname/pinyin, or a Member)."""
        return await self.bot.say(self.id, text, mentions=[getattr(m, "id", m) for m in mentions])

    async def members(self, query: str | None = None) -> list[Member]:
        """All members, or those matching ``query`` the way WeChat's @ list searches (best first)."""
        rows = await self.bot._get(f"/rooms/{self.id}/members", params={"q": query} if query else None)
        return [Member(r["id"], r["name"], r.get("group_nick", ""), r.get("remark", ""), r.get("nick", ""))
                for r in rows]

    async def member(self, query: str) -> Member | None:
        found = await self.members(query)
        return found[0] if len(found) == 1 else None


@dataclass
class Message:
    bot: "Wxkit" = field(repr=False)
    id: str
    chat: str
    room: str | None
    talker: str
    talker_name: str
    is_self: bool
    type: str
    kind: str
    text: str
    mention_self: bool = False
    quote: str | None = None
    quote_talker: str | None = None
    timestamp: float = 0.0
    media_md5: str | None = None

    @classmethod
    def from_dict(cls, bot: "Wxkit", data: dict) -> "Message":
        names = {f for f in cls.__dataclass_fields__ if f != "bot"}
        data = {("is_self" if k == "self" else k): v for k, v in data.items()}
        return cls(bot, **{k: v for k, v in data.items() if k in names})

    async def say(self, text: str, *mentions: str) -> "Message | None":
        """Reply in the same chat."""
        return await self.bot.say(self.chat, text, mentions=list(mentions))

    async def reply_quote(self, text: str, *mentions: str) -> "Message | None":
        """Reply with this message quoted above the text (it must still be on screen in WeChat)."""
        return await self.bot.say(self.chat, text, mentions=list(mentions), quote=self.id)

    async def to_text(self) -> str:
        """A voice message's transcript (WeChat's own speech-to-text)."""
        return (await self.bot._post(f"/chats/{self.chat}/messages/{self.id}/transcribe"))["text"]

    async def download(self, quality: str = "hd") -> bytes:
        """The file behind an image / video / sticker / file message (``quality``: hd or thumb)."""
        return await self.bot._bytes(f"/media/{self.chat}/{self.id}", params={"quality": quality})


Handler = Callable[..., Any]


class Wxkit:
    """One wxkit service. Events: scan, login, logout, ready, message, error."""

    def __init__(self, url: str = "http://127.0.0.1:8790", token: str | None = None, timeout: float = 60):
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        self.url = url.rstrip("/")
        self.http = httpx.AsyncClient(base_url=self.url, headers=headers, timeout=timeout)
        self.handlers: dict[str, list[Handler]] = defaultdict(list)
        self._task: asyncio.Task | None = None

    # -- events ------------------------------------------------------------------------------
    def on(self, event: str, handler: Handler | None = None):
        """``bot.on("message", fn)`` or as a decorator ``@bot.on("message")``; fn may be async."""
        if handler is None:
            def decorate(fn: Handler) -> Handler:
                self.handlers[event].append(fn)
                return fn
            return decorate
        self.handlers[event].append(handler)
        return handler

    async def _emit(self, event: str, data: Any):
        payload = Message.from_dict(self, data) if event == "message" else data
        for handler in self.handlers.get(event, []):
            try:
                result = handler(payload)
                if inspect.isawaitable(result):
                    await result
            except Exception as error:      # a handler's bug must not stop the stream
                if event != "error":
                    await self._emit("error", {"error": f"{event} handler: {error!r}"})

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
        self._task = asyncio.create_task(self.listen())

    async def stop(self):
        if self._task:
            self._task.cancel()
            await asyncio.gather(self._task, return_exceptions=True)
        await self.http.aclose()

    def run(self):
        """Blocking: follow events until Ctrl-C."""
        async def main():
            await self.start()
            try:
                await self._task
            finally:
                await self.stop()
        try:
            asyncio.run(main())
        except KeyboardInterrupt:
            pass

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

    async def status(self) -> dict:
        return await self._get("/status")

    async def say(self, to: str, text: str, *, mentions: list[str] | None = None,
                  quote: str | int | None = None) -> Message | None:
        """Send text to a contact or group (id, remark or name). In groups, ``mentions`` are real @s;
        ``quote`` is the id of a message in that chat to reply to."""
        body: dict = {"to": to, "text": text}
        if mentions:
            body["mentions"] = list(mentions)
        if quote is not None:
            body["quote"] = str(quote)
        sent = (await self._post("/send", body)).get("message")
        return Message.from_dict(self, sent) if sent else None

    async def say_image(self, to: str, data: bytes, filename: str = "image.jpg") -> Message | None:
        response = await self._request("POST", "/send/image", data={"to": to},
                                       files={"file": (filename, data)})
        sent = response.json().get("message")
        return Message.from_dict(self, sent) if sent else None

    async def contacts(self, query: str = "") -> list[Contact]:
        rows = await self._get("/contacts", params={"q": query} if query else None)
        return [Contact(self, r["id"], r.get("name", ""), r.get("alias", "")) for r in rows]

    async def rooms(self, query: str = "") -> list[Room]:
        rows = await self._get("/rooms", params={"q": query} if query else None)
        return [Room(self, r["id"], r.get("topic", "")) for r in rows]

    async def room(self, query: str) -> Room | None:
        """The one group whose id or topic matches ``query`` (None if none or several)."""
        found = [r for r in await self.rooms() if query in (r.id, r.topic)] or await self.rooms(query)
        return found[0] if len(found) == 1 else None

    async def chats(self, limit: int = 100) -> list[dict]:
        return await self._get("/chats", params={"limit": limit})

    async def messages(self, chat: str, limit: int = 50, after: int | None = None) -> list[Message]:
        params: dict = {"limit": limit}
        if after is not None:
            params["after"] = after
        return [Message.from_dict(self, m) for m in await self._get(f"/chats/{chat}/messages", params=params)]

    async def clear_quote(self, chat: str) -> bool:
        return (await self._post(f"/chats/{chat}/quote/clear"))["cleared"]
