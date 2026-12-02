<div align="center">

# wxkit

**Drive the WeChat Linux client from code: as a Python library, a local HTTP service, or from Python and Node.js clients.**

[English](README.md) · [简体中文](README.zh-CN.md)

![Python](https://img.shields.io/badge/python-3.12+-3776AB?logo=python&logoColor=white)
![Node](https://img.shields.io/badge/node-18+-339933?logo=node.js&logoColor=white)
![WeChat](https://img.shields.io/badge/WeChat%20Linux-4.1.13.29-07C160?logo=wechat&logoColor=white)
![License](https://img.shields.io/badge/license-MIT-blue)
[![CI](https://github.com/steven12138/wxkit/actions/workflows/ci.yml/badge.svg)](https://github.com/steven12138/wxkit/actions/workflows/ci.yml)

[Getting started](docs/en/getting-started.md) · [Feature guide](docs/en/guide.md) · [HTTP API](docs/en/http-api.md) · [Concepts](docs/en/concepts.md) · [FAQ](docs/en/faq.md)

</div>

---

wxkit drives the **official WeChat client for Linux** (4.1.13.29) itself, not a protocol emulation: messages are read from the client's databases and memory, and sending goes through its own input field and Send button. Its API follows [Wechaty](https://wechaty.js.org), with [itchat](https://github.com/littlecodersh/ItChat)'s conveniences.

```python
from wxkit import Bot

bot = Bot("sandbox:agent")

@bot.on("message")
async def on_message(msg):
    if msg.room() and msg.mention_self():
        await msg.reply_quote("here!", msg.talker())     # quote the message and @ its sender back

bot.run()
```

> [!WARNING]
> Use a **secondary account**. Driving the client is not a use WeChat endorses.

## Features

| | |
|---|---|
| 💬 **Messages** | receive everything (text, images, stickers, voice, video, files, chat records, links, transfers…), send text and images, with delivery receipts |
| 🏷️ **@ mentions** | real mentions that notify the member; find members by group nickname, remark, nickname or pinyin, like WeChat's @ list |
| ↩️ **Quote** | reply to a specific message, as WeChat's "Quote" does |
| 🖼️ **Media** | original images and thumbnails, stickers, videos and files decrypted from the client; voice through WeChat's own speech-to-text |
| 📜 **History** | the chat list, loaded messages, and the full history from the databases (keys captured at login) |
| 🔑 **Login** | QR code read from the client (terminal, PNG, or a web page), one-click login for remembered accounts |
| 📦 **Sandboxes** | run the bot's WeChat next to your own: separate data, D-Bus and account; headless with Xvfb + noVNC |
| 🌐 **Any language** | `wxkit serve`: HTTP + Server-Sent Events, with Python and Node.js clients that share the library's API |

## How it fits together

```
        WeChat 4.1.13.29 (a sandbox, or your own client)
                     │  gdb → the client's own Qt functions · SQLCipher databases
              ┌──────┴───────┐
              │    wxkit     │  Python library: Bot, Contact, Room, Message, FileBox
              └──────┬───────┘
                     │  wxkit serve → HTTP + Server-Sent Events
          ┌──────────┴──────────┐
   wxkit-client (Python)   wxkit-client (Node.js)
```

## Quick start

Requirements: Linux, WeChat for Linux 4.1.13.29, `gdb`, SQLCipher 4, `bubblewrap`, Python 3.12+. Details in [Getting started](docs/en/getting-started.md).

```sh
pip install "wxkit @ git+https://github.com/steven12138/wxkit"
wxkit sandbox start agent                          # a second WeChat for the bot
wxkit --instance sandbox:agent login --watch       # scan the QR code with the bot's account
```

**Python library**: the snippet at the top.

**Local service + Python client**:

```sh
wxkit serve --instance sandbox:agent --port 8790
pip install "wxkit-client @ git+https://github.com/steven12138/wxkit#subdirectory=clients/python"
```

```python
from wxkit_client import Bot

bot = Bot("http://127.0.0.1:8790")

@bot.on("message")
async def on_message(msg):
    if not msg.self() and msg.text() == "ding":
        await msg.say("dong")

bot.run()
```

**Local service + Node.js client**:

```sh
npm install https://github.com/steven12138/wxkit/releases/download/v0.1.0/wxkit-client-0.1.0.tgz
```

```js
import { WxkitBuilder } from 'wxkit-client';

const bot = WxkitBuilder.build({ endpoint: 'http://127.0.0.1:8790' });
bot.on('message', async (msg) => {
  if (!msg.self() && msg.text() === 'ding') await msg.say('dong');
});
await bot.start();
```

## Documentation

| | |
|---|---|
| [Getting started](docs/en/getting-started.md) | install, sandbox, login, a first bot |
| [Feature guide](docs/en/guide.md) | a tutorial per feature: @, quote, images, stickers, voice, chat records, history… |
| [HTTP API](docs/en/http-api.md) | every endpoint, event and field of `wxkit serve` |
| [Concepts](docs/en/concepts.md) | instances, sandboxes, login, database keys, how it drives WeChat |
| [FAQ](docs/en/faq.md) | errors and limits |

## Packages

| Package | Where | For |
|---|---|---|
| `wxkit` | repository root | the library, the `wxkit` command line and the service; runs next to WeChat |
| `wxkit-client` (Python) | [`clients/python`](clients/python) | bots in Python talking to a service; only needs httpx |
| `wxkit-client` (Node.js) | [`clients/node`](clients/node) | bots in Node.js talking to a service; no runtime dependencies |

Wheels and the npm tarball are attached to every [release](https://github.com/steven12138/wxkit/releases).

## Used by

- [FishCome](https://github.com/steven12138/FishCome): a WeChat agent that lives like a person.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Changes are listed in [CHANGELOG.md](CHANGELOG.md).

## Acknowledgements

The API follows [Wechaty](https://github.com/wechaty/wechaty) and [itchat](https://github.com/littlecodersh/ItChat). Sandboxes build on the AUR package [wechat-universal-bwrap](https://aur.archlinux.org/packages/wechat-universal-bwrap). Database access uses [SQLCipher](https://www.zetetic.net/sqlcipher/).

## License

[MIT](LICENSE). WeChat is a trademark of Tencent; this project is not affiliated with Tencent.
