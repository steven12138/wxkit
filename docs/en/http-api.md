# HTTP API

[中文](../zh/http-api.md) · [Docs home](README.md)

`wxkit serve` wraps one WeChat account as a local HTTP service that any language can call. The Python and Node clients are thin wrappers over these endpoints.

```sh
wxkit serve --instance sandbox:agent --port 8790 [--host 127.0.0.1] [--token SECRET] [--sticker-download]
```

- Listens on `127.0.0.1` by default. With `--token`, every request needs `Authorization: Bearer <token>` (or `?token=`).
- Responses are JSON (media endpoints return the file). Errors are `{"error": "..."}`; failed sends add `code` and `sent`.
- One service per WeChat instance; never run two services, or a service and another controller, on the same instance.

## Status and login

| Method | Path | Description |
|---|---|---|
| GET | `/` | login page: QR code and state, refreshes itself |
| GET | `/status` | `{instance, running, logged_in, user: {id, name} \| null, scan: {status, url}}` |
| GET | `/login/qr` | `{status, url}`; status is `Waiting` / `Scanned` / `Confirmed` / `Timeout` / `Cancel` / `Unknown` |
| GET | `/login/qr.png` | the QR code as PNG (404 when there is none) |
| POST | `/login/confirm` | remembered account: click "Enter Weixin", then confirm on the phone. `{clicked}` |
| POST | `/login/switch` | click "Switch Account": the window shows a QR code. `{clicked}` |

## Events

`GET /events` is a [Server-Sent Events](https://developer.mozilla.org/docs/Web/API/Server-sent_events) stream with a `: keepalive` line every 15 s:

```
event: message
data: {"id": "512", "chat": "45159260600@chatroom", "room": "45159260600@chatroom", "room_topic": "Weekend hiking",
       "talker": "wxid_abc", "talker_name": "Alice", "self": false, "type": "Text", "kind": "text",
       "text": "what time tomorrow", "mention_self": false, "quote": null, "quote_talker": null,
       "timestamp": 1796197119.0, "media_md5": null}
```

| Event | data |
|---|---|
| `scan` | `{status, url}`: QR state changes (the current state is sent first on connect) |
| `login` | `{id, name}` |
| `logout` | `{id}` |
| `ready` | `{}` |
| `message` | a message, fields below |
| `error` | `{error}` |

**Message fields**: `id` (the local message id, used to quote, transcribe and download), `chat` (the chat id: `xxx@chatroom` for groups, the other person's wxid in private chats), `room` / `room_topic` (null in private chats), `talker` / `talker_name`, `self` (sent by this account), `type` (`Text`, `Image`, `Emoticon`, `Audio`, `Video`, `Attachment`, `ChatHistory`, `Url`, `MiniProgram`, `Location`, `Contact`, `Transfer`, `RedEnvelope`, `Recalled`, `Post`, `System`, `Unknown`), `kind` (the finer raw category), `text` (what a person sees; non-text messages carry labels such as `[图片]`, chat records span several lines), `mention_self`, `quote` / `quote_talker` (the quoted content and its author), `timestamp` (seconds), `media_md5`.

## Contacts, rooms, chats

| Method | Path | Description |
|---|---|---|
| GET | `/contacts?q=` | `[{id, name, alias, type}]`; q matches part of the name, remark or wxid |
| GET | `/rooms?q=` | `[{id, topic}]` |
| GET | `/rooms/{room}/members?q=` | `[{id, name, group_nick, remark, nick}]`; with q, searches like WeChat's @ list (group nickname, remark, nickname, wxid, pinyin), best first |
| GET | `/smileys` | the built-in smileys: `[{code, name, aliases, look, look_en, common}]` (see [Smileys](guide.md#built-in-smileys-facepalm)) |
| GET | `/chats?limit=100` | the chat list: `[{id, name, unread, timestamp, summary, room}]`, most recent first |
| GET | `/chats/{chat}/messages?limit=50&after=` | messages WeChat has loaded, oldest first; `after`: only ids above it |

## Sending

**`POST /send`**

```json
{"to": "Weekend hiking", "text": "7am tomorrow", "mentions": ["Alice", "bob"], "quote": "512"}
```

- `to`: a chat id, remark or nickname (unique match).
- `mentions` (optional, groups only): members to @, by wxid or name (found as in `/rooms/{room}/members?q=`). A name that matches nobody or several people gives 400.
- `quote` (optional): the id of a message to reply to; it must still be shown in the chat window.
- Returns `{"ok": true, "message": {...the sent message...}}`.

**`POST /send/image`**: JSON `{"to": ..., "path": "/local/file.jpg"}` (a file on the service's machine), or a multipart form with `to` + `file`.

**`POST /chats/{chat}/quote/clear`**: cancel a quote left on the input field. `{cleared}`.

When sending fails:

| HTTP | Meaning |
|---|---|
| 400 | bad parameters, an @ name that does not match, the quoted message is off screen |
| 404 | no contact or group matches `to` |
| 409 | not logged in; or the send did not go through: `{"error", "code": "foreground" \| "unconfirmed" \| ..., "sent": messages already sent}` |
| 503 | native errors: WeChat not running, wrong version… |

## Message content

| Method | Path | Description |
|---|---|---|
| POST | `/chats/{chat}/messages/{id}/transcribe` | voice to text (WeChat's own "Convert to text"): `{id, text}` |
| GET | `/media/{chat}/{id}?quality=hd\|thumb` | the file of an image, video, sticker or attachment; `thumb` is for images |

## curl

```sh
curl -s localhost:8790/status
curl -s 'localhost:8790/rooms?q=hiking'
curl -s 'localhost:8790/rooms/45159260600@chatroom/members?q=al'
curl -s localhost:8790/send -H 'content-type: application/json' \
     -d '{"to": "Weekend hiking", "text": "7am tomorrow", "mentions": ["Alice"]}'
curl -sN localhost:8790/events                          # keeps printing events
curl -s localhost:8790/send/image -F to=filehelper -F file=@cat.jpg
```
