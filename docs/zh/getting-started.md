# 快速开始

[English](../en/getting-started.md) · [文档首页](README.md)

十分钟内：装好 wxkit，开一个专给 bot 用的微信（沙盒），扫码登录，跑起第一个会回话的 bot。

## 1. 准备

| 需要 | 说明 |
|---|---|
| Linux x86_64 | 有桌面（Wayland / X11）或无桌面（用虚拟屏幕）都行 |
| 微信 Linux 版 **4.1.13.29** | Build ID `893653acb7746a5fc008abacf6aa380b7c26398d`；wxkit 的原生偏移只对这个版本验证过，其他版本会拒绝运行。Arch：`paru -S wechat-universal-bwrap`；其他发行版可用 [FishCome](https://github.com/steven12138/FishCome) 的容器镜像或打包脚本 |
| `gdb` | wxkit 用它读写微信进程；需要 `kernel.yama.ptrace_scope` ≤ 1（`cat /proc/sys/kernel/yama/ptrace_scope`；大于 1 时 `sudo sysctl kernel.yama.ptrace_scope=1`） |
| SQLCipher 4 | 命令行 `sqlcipher`；Debian Bookworm 自带的 3.x 读不了微信 4 的数据库 |
| `bubblewrap` | 沙盒用 |
| Python 3.12+ | 跑 wxkit 本身；客户端只需要 Python 3.10+ 或 Node 18+ |
| 一个**微信小号** | 不要用主号：驱动客户端不是微信认可的用法 |

核对微信版本：

```sh
readelf -n /opt/wechat-universal/wechat | grep 'Build ID'
```

## 2. 安装

wxkit 本身（Python 库 + 命令行 + 本地服务）：

```sh
pip install "wxkit @ git+https://github.com/steven12138/wxkit"
# 或者下载 Release 里的 wheel：pip install wxkit-0.1.0-py3-none-any.whl
# 开发：git clone https://github.com/steven12138/wxkit && cd wxkit && uv sync
```

客户端（只在你的 bot 那边装，不需要微信、gdb 这些）：

```sh
pip install "wxkit-client @ git+https://github.com/steven12138/wxkit#subdirectory=clients/python"
npm install https://github.com/steven12138/wxkit/releases/download/v0.1.0/wxkit-client-0.1.0.tgz
```

## 3. 开一个沙盒微信

沙盒是用已安装的微信再开一个独立实例：自己的数据目录、自己的 D-Bus、自己的账号。你的主号照常用，互不影响。

```sh
wxkit sandbox start agent           # 常驻后台；重复执行没关系
wxkit sandbox status agent          # 进程、登录状态、缺哪些数据库密钥
```

没有桌面的服务器上，让它画在虚拟屏幕上（需要 Xvfb；想远程看一眼就再开 noVNC）：

```sh
wxkit sandbox config agent --display virtual --novnc-port 6080
wxkit sandbox restart agent
```

## 4. 扫码登录

```sh
wxkit --instance sandbox:agent login --watch
```

终端里会画出二维码，用**小号**的手机微信扫。之后再启动时窗口上是“进入微信”按钮：`wxkit --instance sandbox:agent login --click` 替你点，然后在手机上确认。

第一次登录时 wxkit 会抓下数据库密钥（存在沙盒自己的目录里），之后读消息、读历史都靠它们。`wxkit sandbox status agent` 里 `keys.missing` 为空就说明齐了。

## 5. 第一个 bot

任选一种。

**Python，直接用库**（和微信在同一台机器）：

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

**本地服务 + 任意语言**：先在微信那台机器上起服务，

```sh
wxkit serve --instance sandbox:agent --port 8790
```

浏览器打开 <http://127.0.0.1:8790/> 能看到登录状态和二维码。然后：

```python
# Python 客户端
from wxkit_client import Bot

bot = Bot("http://127.0.0.1:8790")

@bot.on("message")
async def on_message(msg):
    if not msg.self() and msg.text() == "ding":
        await msg.say("dong")

bot.run()
```

```js
// Node.js 客户端（ding.mjs）
import { WxkitBuilder } from 'wxkit-client';

const bot = WxkitBuilder.build({ endpoint: 'http://127.0.0.1:8790' });
bot.on('message', async (msg) => {
  if (!msg.self() && msg.text() === 'ding') await msg.say('dong');
});
await bot.start();
```

用另一个微信给小号发 `ding`，它会回 `dong`。

服务只监听 `127.0.0.1`。要从别的机器连，用 SSH 隧道（`ssh -L 8790:127.0.0.1:8790 那台机器`），或者 `--host 0.0.0.0 --token 一串密码`，客户端传 `token=`。

## 下一步

- [功能教程](guide.md)：@、引用、图片、表情、语音、聊天记录、历史消息……
- [HTTP API](http-api.md)：直接用 curl 或其他语言调服务。
- [概念](concepts.md)：沙盒、密钥、wxkit 是怎么驱动微信的。
- [常见问题](faq.md)
