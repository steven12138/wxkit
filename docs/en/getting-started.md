# Getting started

[中文](../zh/getting-started.md) · [Docs home](README.md)

In about ten minutes: install wxkit, start a WeChat just for your bot (a sandbox), log in with a QR code, and run a first bot that answers.

## 1. Requirements

| Needed | Notes |
|---|---|
| Linux x86_64 | with a desktop (Wayland / X11) or without (a virtual screen) |
| WeChat for Linux **4.1.13.29** | Build ID `893653acb7746a5fc008abacf6aa380b7c26398d`; wxkit's native offsets are verified for this build only and it refuses others. Arch: `paru -S wechat-universal-bwrap`; elsewhere use [FishCome](https://github.com/steven12138/FishCome)'s container image or packing script |
| `gdb` | wxkit uses it to drive the client; needs `kernel.yama.ptrace_scope` ≤ 1 (`cat /proc/sys/kernel/yama/ptrace_scope`; if higher, `sudo sysctl kernel.yama.ptrace_scope=1`) |
| SQLCipher 4 | the `sqlcipher` command; Debian Bookworm's 3.x cannot read WeChat 4's databases |
| `bubblewrap` | for sandboxes |
| Python 3.12+ | for wxkit itself; the clients only need Python 3.10+ or Node 18+ |
| a **secondary WeChat account** | not your main one: driving the client is not a use WeChat endorses |

Check the WeChat build:

```sh
readelf -n /opt/wechat-universal/wechat | grep 'Build ID'
```

## 2. Install

wxkit itself (Python library + command line + local service):

```sh
pip install "wxkit @ git+https://github.com/steven12138/wxkit"
# or the wheel from a release: pip install wxkit-0.1.0-py3-none-any.whl
# for development: git clone https://github.com/steven12138/wxkit && cd wxkit && uv sync
```

The clients (only where your bot runs; no WeChat or gdb needed there):

```sh
pip install "wxkit-client @ git+https://github.com/steven12138/wxkit#subdirectory=clients/python"
npm install https://github.com/steven12138/wxkit/releases/download/v0.1.0/wxkit-client-0.1.0.tgz
```

## 3. Start a sandboxed WeChat

A sandbox is a second, separate instance of the installed WeChat: its own data folder, its own D-Bus, its own account. Your main account keeps working as usual.

```sh
wxkit sandbox start agent           # stays in the background; safe to repeat
wxkit sandbox status agent          # process, login, which database keys are missing
```

On a server without a desktop, draw it on a virtual screen (needs Xvfb; add noVNC to look at it remotely):

```sh
wxkit sandbox config agent --display virtual --novnc-port 6080
wxkit sandbox restart agent
```

## 4. Log in

```sh
wxkit --instance sandbox:agent login --watch
```

A QR code appears in the terminal; scan it with the **secondary** account's phone. On later starts the window shows an "Enter Weixin" button: `wxkit --instance sandbox:agent login --click` clicks it, then confirm on the phone.

At the first login wxkit captures the database keys (kept in the sandbox's own folder); reading messages and history depends on them. When `keys.missing` in `wxkit sandbox status agent` is empty, you have them all.

## 5. A first bot

Pick one.

**Python, as a library** (on the machine WeChat runs on):

```python
# ding.py
from wxkit import Bot

bot = Bot("sandbox:agent")

@bot.on("message")
async def on_message(msg):
    if not msg.self() and msg.text() == "ding":
        await msg.say("dong")

bot.run()
```

```sh
python ding.py
```

**The local service + any language**: start the service next to WeChat,

```sh
wxkit serve --instance sandbox:agent --port 8790
```

and <http://127.0.0.1:8790/> shows the login state and QR code. Then:

```python
# Python client
from wxkit_client import Bot

bot = Bot("http://127.0.0.1:8790")

@bot.on("message")
async def on_message(msg):
    if not msg.self() and msg.text() == "ding":
        await msg.say("dong")

bot.run()
```

```js
// Node.js client (ding.mjs)
import { WxkitBuilder } from 'wxkit-client';

const bot = WxkitBuilder.build({ endpoint: 'http://127.0.0.1:8790' });
bot.on('message', async (msg) => {
  if (!msg.self() && msg.text() === 'ding') await msg.say('dong');
});
await bot.start();
```

Send `ding` to the secondary account from another WeChat; it answers `dong`.

The service listens on `127.0.0.1` only. To reach it from another machine, use an SSH tunnel (`ssh -L 8790:127.0.0.1:8790 that-machine`), or `--host 0.0.0.0 --token a-secret` with `token=` in the client.

## Next

- [Feature guide](guide.md): @ mentions, quotes, images, stickers, voice, chat records, history…
- [HTTP API](http-api.md): call the service with curl or any language.
- [Concepts](concepts.md): sandboxes, keys, how wxkit drives WeChat.
- [FAQ](faq.md)
