# 概念：沙盒、登录、密钥、原生控制

[English](../en/concepts.md) · [文档首页](README.md)

## wxkit：独立的微信模块和沙盒微信

微信的读取、发送、媒体解码和登录都在 `src/wxkit/` 里，不依赖任何上层项目。[FishCome](https://github.com/steven12138/FishCome) 的微信通道是它的一个使用者。

**沙盒微信**：用已装的 `wechat-universal`（bwrap）再开一个微信，登录另一个账号。主号照常自己用，沙盒完全交给 agent，窗口在前台也不会让 agent 暂停。

```sh
uv run wxkit sandbox start agent            # 常驻，bot 重启不会影响它；幂等
uv run wxkit --instance sandbox:agent login --watch   # 终端里显示二维码，用手机扫
uv run wxkit sandbox status agent           # 进程、登录账号、缺哪些密钥
uv run wxkit sandbox stop agent
```

- 二维码直接从沙盒进程内存里读（`http://weixin.qq.com/x/…`），用 `qrencode` 重新生成，不截屏。`wxkit serve` 的首页也会显示二维码。
- 再次启动时，窗口显示上次的账号和 “Log In” 按钮：`wxkit --instance sandbox:agent login --click` 会替你点（和发送按钮同一套原生点击），然后在手机上确认；`--switch` 点 “Switch Account” 换成二维码。HTTP 是 `POST /login/confirm`、`POST /login/switch`。
- 目录映射：`~/.local/share/wxkit/sandboxes/<名字>/data/home` 映射为沙盒内的 `$HOME`，`data/xwechat_files` 和 `share/` 映射到同一路径。只有用 `wxkit sandbox config <名字> --bind <路径>` 加的目录会额外映射进去。主机的 `~/.config/wechat-universal/binds.list` **不使用**，因为里面有 `~/Documents`，沙盒能借此读到主号数据。
- 沙盒默认用独立的 D-Bus：不出现托盘图标，桌面通知不会混进主机，也不会被读桌面通知的程序读到。要用输入法时，执行 `--dbus host --ime fcitx` 后重启沙盒。
- 实例的区分方式：沙盒进程带有 `WXKIT_INSTANCE=<名字>` 环境变量，主号进程没有；账号目录取自该进程实际打开的数据库，而且必须在这个实例自己的数据目录下。每个实例有自己的密钥文件，所以两个微信同时开着也不会连错账号。
- 数据库密钥只在登录时打开数据库的那一刻存在：微信把口令交给 SQLCipher，SQLCipher 在上下文里只存一份 XOR 遮蔽过的副本，第一次读页派生出页密钥后立刻 `memset` 清掉，所以扫内存（旧的 `x'…'` 办法）在 4.1.13 上抓不到。supervisor 从微信启动起就用 gdb 在 `sqlcipher_cipher_ctx_key_derive` 里下断点（读完 salt、还原口令之前），取出口令、去掉遮蔽，用该库第 1 页的 HMAC 验证通过才写进这个实例的密钥文件；所有库（session、contact、message_N、media…）都在登录时打开，一次全部拿到，然后自动脱开。断点挂着时别的 gdb 操作会排队给它（点击按钮由它代点），发送要等它脱开。`status` 里 `keys.missing` 不为空时，重启沙盒并重新登录一次。
- 不用 supervisor 时（比如主号）：先让微信停在登录界面，再 `uv run wxkit keys --instance host --trap 300 --click`。

**作为库用**（参考 Wechaty / itchat 的接口）：

```python
from wxkit import Bot, MessageType, FileBox

bot = Bot("sandbox:agent")                 # 或 "host"

@bot.on("scan")
def scan(qrcode, status, data): print(data.ascii())

@bot.on("message")
async def on_message(msg):
    if msg.self(): return
    if msg.type() == MessageType.Image:
        (await msg.to_image().hd()).to_file("/tmp/pics/")
    elif msg.text() == "ding":
        await msg.say("dong")

@bot.msg_register(MessageType.Text, is_group_chat=True)    # itchat 风格：返回值即回复
def group(msg): return "收到" if msg.mention_self() else None

bot.run()
```

- `Bot`：`on(scan|login|logout|ready|message|error|heartbeat)`、`start/stop/run`、`user_self()`、`Contact.find/find_all`、`Room.find(topic=)`、`find(名字或id)`、`say(to, 文字或 FileBox)`、`chats()`、`messages(chat)`；itchat 别名有 `search_friends`、`get_friends`、`get_chatrooms`、`get_mps`、`send`、`send_image`。
- `Message`：`talker() room() listener() text() type() self() mention_self() quote() date() age() say() to_image().hd()/thumbnail() to_file_box() download(path) to_dict()`。
- 发送：文字按 150 字自动拆条；图片会先放进该实例的 `xwechat_files/wxkit-outbox/`，再按粘贴的方式发出。名片和非图片文件暂不支持。

**HTTP API**（给其他语言的 bot）：`uv run wxkit serve --instance sandbox:agent --port 8790 --token 密钥`

| 接口 | 作用 |
|---|---|
| `GET /` | 登录页：二维码和状态，自动刷新 |
| `GET /status`、`GET /login/qr`、`GET /login/qr.png` | 登录状态和二维码 |
| `GET /events` | SSE：scan、login、logout、ready、message、error |
| `GET /contacts?q=`、`GET /rooms?q=`、`GET /chats` | 联系人、群、会话列表 |
| `GET /chats/{id}/messages?limit=&after=` | 微信已加载的消息 |
| `GET /media/{chat}/{msg_id}?quality=hd\|thumb` | 图片、视频、表情或文件原件 |
| `GET /rooms/{id}/members?q=` | 群成员；带 q 时像 @ 列表那样按群昵称、备注、昵称、拼音找人 |
| `POST /send` `{to, text, mentions?, quote?}` | 发文字；mentions 是真 @（wxid 或名字），quote 是要回复的消息 id |
| `POST /send/image` `{to, path}` 或 multipart | 发图片 |
| `POST /chats/{id}/quote/clear` | 取消输入框上挂着的引用 |
