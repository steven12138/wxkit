# wxkit-client (Python)

[English](#english) · [中文](#中文)

## English

A Python client for a [wxkit](https://github.com/steven12138/wxkit) service (`wxkit serve`). Same API
as the in-process `wxkit.Bot` (Wechaty-style, with itchat's `msg_register`), so bots move between them
unchanged. Async, only depends on httpx, runs anywhere that can reach the service.

```sh
pip install "wxkit-client @ git+https://github.com/steven12138/wxkit#subdirectory=clients/python"
```

```python
from wxkit_client import Bot, MessageType

bot = Bot("http://127.0.0.1:8790")          # Bot(url, token=...) if the service uses --token

@bot.on("message")
async def on_message(msg):
    if msg.self():
        return
    if msg.room() and msg.mention_self():
        await msg.reply_quote("here!", msg.talker())     # quote it, @ the sender back
    elif msg.type() == MessageType.Image:
        open(f"/tmp/{msg.id}.jpg", "wb").write(await msg.download())

bot.run()
```

Docs: [feature guide](https://github.com/steven12138/wxkit/blob/main/docs/en/guide.md) ·
[HTTP API](https://github.com/steven12138/wxkit/blob/main/docs/en/http-api.md).

## 中文

[wxkit](https://github.com/steven12138/wxkit) 服务（`wxkit serve`）的 Python 客户端。接口和进程内的
`wxkit.Bot` 一样（Wechaty 风格，带 itchat 的 `msg_register`），bot 代码可以原样搬过来。异步，只依赖
httpx，能连到服务的地方都能跑。安装和例子同上。

文档：[功能教程](https://github.com/steven12138/wxkit/blob/main/docs/zh/guide.md) ·
[HTTP API](https://github.com/steven12138/wxkit/blob/main/docs/zh/http-api.md)。
