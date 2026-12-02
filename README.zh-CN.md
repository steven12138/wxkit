<div align="center">

# wxkit

**用代码驱动 Linux 版微信：Python 库、本地 HTTP 服务，以及 Python / Node.js 客户端。**

[English](README.md) · [简体中文](README.zh-CN.md)

![Python](https://img.shields.io/badge/python-3.12+-3776AB?logo=python&logoColor=white)
![Node](https://img.shields.io/badge/node-18+-339933?logo=node.js&logoColor=white)
![WeChat](https://img.shields.io/badge/WeChat%20Linux-4.1.13.29-07C160?logo=wechat&logoColor=white)
![License](https://img.shields.io/badge/license-MIT-blue)
[![CI](https://github.com/steven12138/wxkit/actions/workflows/ci.yml/badge.svg)](https://github.com/steven12138/wxkit/actions/workflows/ci.yml)

[快速开始](docs/zh/getting-started.md) · [功能教程](docs/zh/guide.md) · [HTTP API](docs/zh/http-api.md) · [概念](docs/zh/concepts.md) · [常见问题](docs/zh/faq.md)

</div>

---

wxkit 驱动的是**官方 Linux 版微信**（4.1.13.29）本身，不是协议模拟：消息从客户端的数据库和内存里读，发送走它自己的输入框和发送按钮。接口照着 [Wechaty](https://wechaty.js.org) 设计，带 [itchat](https://github.com/littlecodersh/ItChat) 的习惯写法。

```python
from wxkit import Bot

bot = Bot("sandbox:agent")

@bot.on("message")
async def on_message(msg):
    if msg.room() and msg.mention_self():
        await msg.reply_quote("在呢", msg.talker())      # 引用这条消息，并 @ 回发消息的人

bot.run()
```

> [!WARNING]
> 请用**小号**。驱动客户端不是微信认可的用法。

## 功能

| | |
|---|---|
| 💬 **消息** | 收所有类型（文字、图片、表情、语音、视频、文件、聊天记录、链接、转账……），发文字和图片，带发送回执 |
| 🏷️ **@ 群成员** | 真正的 @（对方收到提醒）；像微信 @ 列表一样按群昵称、备注、昵称、拼音找人 |
| ↩️ **引用回复** | 回复指定的那条消息，和微信的“引用”一样 |
| 🖼️ **媒体** | 从客户端解密原图和缩略图、表情、视频、文件；语音用微信自带的转文字 |
| 📜 **历史** | 会话列表、已加载的消息，以及从数据库读完整历史（登录时抓密钥） |
| 🔑 **登录** | 从客户端读出二维码（终端、PNG、网页），记住的账号一键登录 |
| 📦 **沙盒** | bot 的微信和你自己的微信并排运行：独立的数据、D-Bus、账号；可以用 Xvfb + noVNC 无桌面运行 |
| 🌐 **任意语言** | `wxkit serve`：HTTP + Server-Sent Events，Python 和 Node.js 客户端的接口和库一致 |

## 结构

```
        微信 4.1.13.29（沙盒，或你自己的客户端）
                     │  gdb → 客户端自己的 Qt 函数 · SQLCipher 数据库
              ┌──────┴───────┐
              │    wxkit     │  Python 库：Bot、Contact、Room、Message、FileBox
              └──────┬───────┘
                     │  wxkit serve → HTTP + Server-Sent Events
          ┌──────────┴──────────┐
   wxkit-client（Python）   wxkit-client（Node.js）
```

## 快速开始

需要：Linux、Linux 版微信 4.1.13.29、`gdb`、SQLCipher 4、`bubblewrap`、Python 3.12+。详见 [快速开始](docs/zh/getting-started.md)。

```sh
pip install "wxkit @ git+https://github.com/steven12138/wxkit"
wxkit sandbox start agent                          # 给 bot 开一个微信
wxkit --instance sandbox:agent login --watch       # 用 bot 的账号扫码
```

**Python 库**：就是最上面那段。

**本地服务 + Python 客户端**：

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

**本地服务 + Node.js 客户端**：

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

## 文档

| | |
|---|---|
| [快速开始](docs/zh/getting-started.md) | 安装、沙盒、登录、第一个 bot |
| [功能教程](docs/zh/guide.md) | 每个功能一节：@、引用、图片、表情、语音、聊天记录、历史消息…… |
| [HTTP API](docs/zh/http-api.md) | `wxkit serve` 的全部接口、事件和字段 |
| [概念](docs/zh/concepts.md) | 实例、沙盒、登录、数据库密钥、怎么驱动微信 |
| [常见问题](docs/zh/faq.md) | 报错和限制 |

## 包

| 包 | 位置 | 用途 |
|---|---|---|
| `wxkit` | 仓库根目录 | 库、`wxkit` 命令行和服务；跑在微信那台机器上 |
| `wxkit-client`（Python） | [`clients/python`](clients/python) | 用 Python 写 bot，连服务；只依赖 httpx |
| `wxkit-client`（Node.js） | [`clients/node`](clients/node) | 用 Node.js 写 bot，连服务；没有运行时依赖 |

每个 [Release](https://github.com/steven12138/wxkit/releases) 都附带 wheel 和 npm 包。

## 谁在用

- [FishCome](https://github.com/steven12138/FishCome)：一个像人一样生活的微信 agent。

## 参与

见 [CONTRIBUTING.md](CONTRIBUTING.md)。更新记录在 [CHANGELOG.md](CHANGELOG.md)。

## 致谢

接口参考了 [Wechaty](https://github.com/wechaty/wechaty) 和 [itchat](https://github.com/littlecodersh/ItChat)。沙盒基于 AUR 的 [wechat-universal-bwrap](https://aur.archlinux.org/packages/wechat-universal-bwrap)。数据库读取用 [SQLCipher](https://www.zetetic.net/sqlcipher/)。

## 许可

[MIT](LICENSE)。微信是腾讯的商标，本项目与腾讯无关。
