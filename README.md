# wxkit

Drive the WeChat Linux client (4.1.13.29) natively: read messages, send text and images, quote a
message, real @ mentions, media decoding, voice transcription, QR login and a sandboxed second client.
Use it as a Python library, or run it as a local service and talk to it from any language.

```
            WeChat 4.1.13.29 (sandboxed)
                      │  gdb / Qt, SQLCipher databases
               ┌──────┴──────┐
               │ wxkit (core) │  Python library: wxkit.Bot, WeChatNative
               └──────┬──────┘
                      │  wxkit serve  → HTTP + Server-Sent Events
          ┌───────────┴───────────┐
   clients/python            clients/node
   (wxkit-client)            (wxkit-client)
```

## Quick start

```sh
uv sync                                         # or: pip install -e .
uv run wxkit sandbox start agent                # a second WeChat for the bot
uv run wxkit --instance sandbox:agent login --watch
uv run wxkit serve --instance sandbox:agent --port 8790
```

Python (`clients/python`):

```python
from wxkit_client import Wxkit
bot = Wxkit("http://127.0.0.1:8790")

@bot.on("message")
async def on_message(msg):
    if msg.room and msg.mention_self:
        await msg.reply_quote("在呢", msg.talker)    # quote it and @ the sender back

bot.run()
```

Node.js (`clients/node`):

```js
import { Wxkit } from 'wxkit-client';
const bot = new Wxkit('http://127.0.0.1:8790');
bot.on('message', async (msg) => {
  if (msg.room && msg.mentionSelf) await msg.replyQuote('在呢', msg.talker);
});
await bot.start();
```

## Docs

- [Reference](docs/reference.md): sandbox, login, database keys, the library API, the HTTP API.

Requires Linux, `gdb` with ptrace allowed, SQLCipher 4, and exactly WeChat 4.1.13.29
(Build ID `893653acb7746a5fc008abacf6aa380b7c26398d`): native offsets are verified for that build only.

Use a secondary account: driving the client is not a use WeChat endorses.

MIT License. Used by [FishCome](https://github.com/steven12138/FishCome).
