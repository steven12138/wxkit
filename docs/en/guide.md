# Feature guide

[中文](../zh/guide.md) · [Docs home](README.md)

Everything wxkit can do, one feature at a time. Each section shows three ways to write it:

- **Python library**: `from wxkit import Bot`, in the same process, on the machine WeChat runs on.
- **Python client**: `from wxkit_client import Bot`, talking to `wxkit serve` from another process or machine.
- **Node.js client**: `import { WxkitBuilder } from 'wxkit-client'`, also talking to `wxkit serve`.

The two Python APIs are the same (designed after [Wechaty](https://wechaty.js.org), with [itchat](https://github.com/littlecodersh/ItChat)'s conveniences), so code moves between them almost unchanged; the Node client is Wechaty's API. The examples assume you followed [Getting started](getting-started.md): a sandboxed WeChat is logged in and, for the clients, `wxkit serve --instance sandbox:agent --port 8790` is running.

Contents:
[Receiving](#receiving-messages) · [Text](#sending-text) · [@ mentions](#-mentions) · [Quote](#quote-reply) · [Images](#images) · [Stickers](#stickers) · [Smileys](#built-in-smileys-facepalm) · [Voice](#voice) · [Video and files](#video-and-files) · [Chat records](#chat-records-merged-forwards) · [Links, mini programs, transfers…](#links-mini-programs-transfers-red-packets-recalls) · [Contacts and rooms](#contacts-and-rooms) · [History](#history) · [Login](#login) · [Several accounts](#several-accounts) · [Errors and receipts](#errors-and-receipts)

---

## Receiving messages

Messages arrive as `message` events. `msg.self()` is true for messages sent by this account; most bots skip those first.

```python
from wxkit import Bot                 # Python client: from wxkit_client import Bot

bot = Bot("sandbox:agent")            # client: Bot("http://127.0.0.1:8790")

@bot.on("message")
async def on_message(msg):
    if msg.self():
        return
    room = msg.room()                 # a Room in groups, None in private chats
    who = msg.talker()                # the sender (a Contact)
    print(room.topic() if room else "private", who.name(), msg.type().name, msg.text())

bot.run()
```

```js
import { WxkitBuilder } from 'wxkit-client';

const bot = WxkitBuilder.build({ endpoint: 'http://127.0.0.1:8790' });
bot.on('message', (msg) => {
  if (msg.self()) return;
  const room = msg.room();
  console.log(room ? room.topic() : 'private', msg.talker().name(), msg.type(), msg.text());
});
await bot.start();
```

**itchat style** (Python only): `msg_register` hands you only matching messages, and a returned string is sent back. Without an `is_*` flag it covers private chats, as in itchat.

```python
from wxkit import TEXT, PICTURE        # or MessageType.Text

@bot.msg_register(TEXT)
def echo(msg):
    return f"You said: {msg.text()}"

@bot.msg_register(TEXT, is_group_chat=True)
def group(msg):
    return "you called?" if msg.mention_self() else None
```

**Message types**: `msg.type()` is a `MessageType`, with Wechaty's names: `Text`, `Image`, `Emoticon` (sticker), `Audio` (voice), `Video`, `Attachment` (file), `ChatHistory` (chat record), `Url` (link), `MiniProgram`, `Location`, `Contact` (contact card), `Transfer`, `RedEnvelope`, `Recalled`, `Post` (Channels), `System` (pats, join notices…), `Unknown`. For non-text messages `msg.text()` is what a person sees in WeChat, e.g. `[图片]`, `[文件] report.pdf`, `[链接] title` (WeChat's own Chinese labels).

**Was I mentioned**: `msg.mention_self()` is true when someone @-ed this account (or @all) in a group.

---

## Sending text

```python
await msg.say("got it")                                # back into the message's chat
contact = await bot.Contact.find("Alice")              # remark, nickname or wxid
await contact.say("hi")
room = await bot.Room.find("Weekend hiking")           # topic or xxx@chatroom
await room.say("hello all")
await bot.say("filehelper", "a note to myself")        # by id / name directly
```

```js
await msg.say('got it');
const contact = await bot.Contact.find({ name: 'Alice' });
await contact?.say('hi');
const room = await bot.Room.find({ topic: 'Weekend hiking' });
await room?.say('hello all');
await bot.say('filehelper', 'a note to myself');
```

- A message goes out whole; only text over 2000 characters is split (at a paragraph or sentence end).
- Sending goes through WeChat's own input field and Send button and only succeeds once the message is read back; the returned `Message` carries its id in WeChat.
- While the WeChat window is in the foreground (someone is using the account), sending pauses with `DeliveryError(code="foreground")`.

---

## @ mentions

Real mentions: the member gets the "someone @-ed you" notification, exactly as when picking them from WeChat's @ list (the message carries an `atuserlist`). Not just `@name` typed in front of the text.

```python
room = await bot.Room.find("Weekend hiking")
await room.say("what time tomorrow?", "Alice")         # name, group nickname, remark or pinyin
await room.say("we're here", "alice_wxid", "Bob")      # several at once
member = await room.member("zs")                       # pinyin initials work too
await room.say("look", member)
```

```js
const room = await bot.Room.find({ topic: 'Weekend hiking' });
await room?.say('what time tomorrow?', 'Alice');
const member = await room?.member('zs');
if (member) await room!.say('look', member);
```

**Finding people by name** works like WeChat's @ list: group nickname, remark, nickname and wxid, then full pinyin and initials; an exact match wins over a prefix, which wins over a substring. A name that fits several people raises an error listing them instead of picking one.

```python
for m in await room.member_all("Al"):                  # members whose names contain "Al", best first
    print(m.id, m.display_name())
everyone = await room.member_all()
```

Answering whoever @-ed you:

```python
@bot.on("message")
async def on_message(msg):
    if msg.room() and msg.mention_self():
        await msg.say("here", msg.talker())             # @ them back
```

Mentions only work in groups; passing them in a private chat is an error.

---

## Quote reply

WeChat's quote: your message shows the one you are answering above it. Most useful when several people are talking at once.

```python
await msg.reply_quote("I know this one")               # quote msg and reply
await msg.reply_quote("you're right", msg.talker())     # quote + @ the sender
await bot.say(room_id, "one more thing", quote=msg.id)  # quote by message id
```

```js
await msg.replyQuote('I know this one');
await msg.replyQuote("you're right", msg.talker());
await bot.say(roomId, 'one more thing', { quote: msg.id });
```

- The quoted message must still be shown in WeChat's chat window (recent messages are). Older ones fail with "not in the visible part of the chat window".
- How: wxkit opens that message's own context menu, clicks "Quote", then sends the text, as a person would.
- If sending fails, the quote left on the input field is cancelled so the next message cannot carry it. By hand: `await bot.clear_quote(chat)` (Node: `bot.clearQuote(chat)`).

**Reading quotes**:

```python
q = msg.quote()
if q:
    print("quoting", q.talker_id, ":", q.text)          # "name: content"; images, voice… as [图片] …
```

---

## Images

**Receiving**:

```python
from wxkit import MessageType

@bot.on("message")
async def on_message(msg):
    if msg.type() == MessageType.Image:
        image = msg.to_image()
        hd = await image.hd()                          # the original (the large "view original" one first)
        thumb = await image.thumbnail()
        hd.to_file(f"/tmp/{hd.name}")                  # a FileBox: to_file / to_bytes
```

The Python client and Node get bytes:

```python
data = await msg.download()                            # original; download("thumb") for the thumbnail
open("/tmp/a.jpg", "wb").write(data)
```

```js
if (msg.type() === MessageType.Image) {
  const data = await msg.toFileBox();                  // a Buffer; toFileBox('thumb') for the thumbnail
  await fs.promises.writeFile('/tmp/a.jpg', data);
}
```

Images are decrypted from the client's data folder; when only a thumbnail is there yet, wxkit waits a few seconds for the client to download the original.

**Sending**:

```python
from wxkit import FileBox
await room.say(FileBox.from_file("/tmp/cat.jpg"))
await room.say(FileBox.from_url("https://example.com/cat.png"))
await contact.say(FileBox.from_bytes(png_bytes, "cat.png"))
```

```python
await bot.say_image(room_id, open("/tmp/cat.jpg", "rb").read(), "cat.jpg")   # Python client
```

```js
await bot.sayImage(roomId, await fs.promises.readFile('/tmp/cat.jpg'), 'cat.jpg');
```

The picture goes into the input field the way a paste does, then WeChat's Send button is clicked; it succeeds once the image message is read back.

---

## Stickers

**Receiving** (`MessageType.Emoticon`): `msg.text()` is `[表情]`; the file:

```python
box = await msg.to_file_box()        # GIF / PNG; Python client and Node: await msg.download() / msg.toFileBox()
```

Locally cached stickers are encrypted; wxkit uses ones already decoded first. When there are none, it can download them from the CDN address in the message (the same address the client uses, checked by md5):

```python
bot = Bot("sandbox:agent", sticker_download=True)
```

For the service: `wxkit serve --sticker-download`.

**Sending**: send the sticker file as an image (`FileBox`, `say_image`, `sayImage`); it arrives as a picture.

### Built-in smileys (`[Facepalm]`)

WeChat's small yellow faces are not stickers: they travel as text, the code in square brackets, and each client draws the picture. The code is in the sender's language: a Chinese client writes `[捂脸]`, an English one `[Facepalm]`, a Traditional Chinese one `[掩面]`, all drawn as the same face. So `msg.text()` may contain codes in any language.

To send one, put a code in the text: `await room.say("[旺柴] just kidding")`. Any language's code works; the Chinese one is what the client's own panel writes.

`wxkit.smileys` has the client's full table (147 smileys): every language's code, and what the current picture shows (`look` in Chinese, `look_en` in English), for a bot that cannot see it.

```python
from wxkit import smileys

smileys.smiley("[Facepalm]")        # Smiley(name='捂脸', aliases=('Facepalm', '掩面'), look='一只手捂着脸、咧嘴笑出了眼泪…', look_en='a hand over the face, grinning with tears…', common=True)
smileys.normalize("lol[Facepalm]")  # 'lol[捂脸]': every code in its Chinese form
smileys.find(msg.text())            # [(start, end, Smiley), …]
smileys.strip("[捂脸][Doge]")        # '': is the message only smileys?
[s.code for s in smileys.SMILEYS if s.common]   # the ones in today's emoji panel
```

Clients: `GET /smileys` returns the same table.

---

## Voice

Voice messages (`MessageType.Audio`) can be transcribed with WeChat's own "Convert to text":

```python
if msg.type() == MessageType.Audio:
    text = await msg.to_text()                         # clicks WeChat's "Convert to text", waits for it
    await msg.say(f"You said: {text}")
```

```js
if (msg.type() === MessageType.Audio) await msg.say(`You said: ${await msg.toText()}`);
```

The voice message must still be shown in the chat window. WeChat keeps the transcript, so a message is only transcribed once. wxkit does not send voice messages.

---

## Video and files

```python
if msg.type() == MessageType.Video:
    box = await msg.to_file_box()        # the mp4 if it is on disk, else the thumbnail
if msg.type() == MessageType.Attachment:
    print(msg.text())                    # "[文件] report.pdf"
    box = await msg.to_file_box()        # the file must have been downloaded in WeChat
    box.to_file("/tmp/" + box.name)
```

Python client / Node: `await msg.download()` / `await msg.toFileBox()`. A video or file not yet downloaded raises an error asking you to open it in WeChat first.

---

## Chat records (merged forwards)

A forwarded chat record (`MessageType.ChatHistory`) is unpacked into text: the title, then one line per item:

```
[聊天记录] Group chat history
Alice: where tomorrow
Bob: [图片]
Carol: [链接] hiking route
```

```python
if msg.type() == MessageType.ChatHistory:
    title, *lines = msg.text().splitlines()
    for line in lines:
        name, _, content = line.partition(": ")
```

Nested chat records, files, links and mini programs carry labels; images, voice and video show as `[图片]`, `[语音]`, `[视频]`.

---

## Links, mini programs, transfers, red packets, recalls

All of these arrive; `msg.text()` carries a label and the title, ready to show a person or a model:

| Kind | `msg.type()` | `msg.text()` example |
|---|---|---|
| Link, music | `Url` | `[链接] title` |
| Mini program | `MiniProgram` | `[小程序 source] title` |
| Channels post | `Post` | `[视频号] author: description` |
| Transfer | `Transfer` | `[转账] note` |
| Red packet | `RedEnvelope` | `[红包] 恭喜发财` |
| Location | `Location` | `[位置] place` |
| Contact card | `Contact` | `[名片] nickname` |
| Recall, pat, join | `Recalled` / `System` | the notice WeChat shows |

wxkit only reads them: it never opens links, takes red packets or accepts transfers.

---

## Contacts and rooms

```python
contacts = await bot.Contact.find_all()                 # all friends
c = await bot.Contact.find("Alice")                     # remark / nickname / wxid, unique match
print(c.id, c.name(), c.alias())                        # wxid, nickname, remark
rooms = await bot.Room.find_all("hiking")               # groups whose topic contains "hiking"
room = await bot.Room.find({"topic": "Weekend hiking"}) # Wechaty-style query
me = bot.user_self()                                    # this account; client: await bot.user_self()
```

```js
const all = await bot.Contact.findAll();
const c = await bot.Contact.find({ name: 'Alice' });
const rooms = await bot.Room.findAll({ topic: 'hiking' });
const me = await bot.currentUser();
```

`find` only returns a unique match; none or several give `None` / `undefined` rather than a guess.

---

## History

```python
chats = await bot.chats(50)                            # the chat list, most recent first, with unread counts
history = await bot.messages(room.id, limit=100)        # messages WeChat has loaded for this chat, oldest first
newer = await bot.messages(room.id, after=1234)         # only those with an id above 1234
```

```js
const chats = await bot.chats(50);
const history = await bot.messages(room.id, 100);
```

- `messages` reads what the client has loaded: the last few dozen to few hundred. Scrolling up in WeChat loads more.
- For the full history you need the keys of `message_N.db` (a sandbox captures them at login, see [Concepts](concepts.md)); then read the database with `wxkit.db.WeChatDB`:

```python
from wxkit.db import WeChatDB
db = WeChatDB("sandbox:agent")
rows = db.history("xxx@chatroom", db.self_id, limit=2000)   # rows: local_id, ts, kind, text, sender, outgoing
```

---

## Login

```python
@bot.on("scan")
def on_scan(qrcode, status, data):          # client: on_scan(qrcode, status)
    print(data.ascii())                     # the QR code in the terminal; data.png() for a PNG

@bot.on("login")
def on_login(user):
    print("logged in as", user.name())
```

```js
bot.on('scan', (qrcode, status) => console.log(status, qrcode));
bot.on('login', (user) => console.log('logged in as', user.name()));
```

- The QR code is read from the client's memory (no screenshots); the service's front page `http://127.0.0.1:8790/` shows it.
- With a remembered account the window shows "Enter Weixin": `POST /login/confirm` (or `wxkit login --click`) clicks it, then confirm on the phone; `POST /login/switch` switches to a QR code.
- In a terminal: `wxkit --instance sandbox:agent login --watch`.

---

## Several accounts

One sandbox per account, one `Bot` (or one `wxkit serve`, on its own port) per sandbox:

```sh
wxkit sandbox start work
wxkit sandbox start life
wxkit serve --instance sandbox:work --port 8790 &
wxkit serve --instance sandbox:life --port 8791 &
```

Only one process may drive a client at a time: never two `Bot`s or two services on the same sandbox.

---

## Errors and receipts

| Error | When | What to do |
|---|---|---|
| `DeliveryError(code="foreground")` | the WeChat window is in the foreground | send after the person is done |
| `DeliveryError(code="unconfirmed")` | Send was clicked but the message was not read back | check the chat before resending |
| `NativeError` | WeChat not running, not logged in, wrong version, quoted message off screen, an @ name that matches nobody | read the message |
| `WxkitError` (clients) | the service returned an error; `.status` is the HTTP status, `.code` as above | as above |

Leftover drafts: if a previous send failed halfway, wxkit recognises the draft it wrote itself and clears it before the next send; anything else in the input field (someone typing) is left alone and that send fails.
