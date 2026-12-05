# 功能教程

[English](../en/guide.md) · [文档首页](README.md)

这一页按功能讲 wxkit 能做的每件事。每节给三种写法：

- **Python 库**：`from wxkit import Bot`，和微信在同一台机器、同一个进程里。
- **Python 客户端**：`from wxkit_client import Bot`，连 `wxkit serve`，可以在别的进程甚至别的机器上。
- **Node.js 客户端**：`import { WxkitBuilder } from 'wxkit-client'`，同样连 `wxkit serve`。

两个 Python 的接口是同一套（照着 [Wechaty](https://wechaty.js.org) 设计，带 [itchat](https://github.com/littlecodersh/ItChat) 的习惯写法），代码基本可以原样搬；Node 客户端就是 Wechaty 的写法。下面的例子默认你已经按 [快速开始](getting-started.md) 登录了一个沙盒微信，并且（用客户端时）跑着 `wxkit serve --instance sandbox:agent --port 8790`。

目录：
[收消息](#收消息) · [发文字](#发文字) · [@ 群成员](#-群成员) · [引用回复](#引用回复) · [图片](#图片) · [表情](#表情) · [小黄脸](#小黄脸捂脸) · [语音](#语音) · [视频和文件](#视频和文件) · [聊天记录](#聊天记录合并转发) · [链接、小程序、转账等](#链接小程序转账红包撤回) · [联系人和群](#联系人和群) · [历史消息](#历史消息) · [登录](#登录) · [多个账号](#多个账号) · [出错和回执](#出错和回执)

---

## 收消息

消息通过 `message` 事件到达。`msg.self()` 是自己（这个账号）发的消息，大多数 bot 第一件事就是跳过它们。

```python
from wxkit import Bot                 # Python 客户端：from wxkit_client import Bot

bot = Bot("sandbox:agent")            # 客户端：Bot("http://127.0.0.1:8790")

@bot.on("message")
async def on_message(msg):
    if msg.self():
        return
    room = msg.room()                 # 群消息才有；私聊是 None
    who = msg.talker()                # 发消息的人（Contact）
    print(room.topic() if room else "私聊", who.name(), msg.type().name, msg.text())

bot.run()
```

```js
import { WxkitBuilder } from 'wxkit-client';

const bot = WxkitBuilder.build({ endpoint: 'http://127.0.0.1:8790' });
bot.on('message', (msg) => {
  if (msg.self()) return;
  const room = msg.room();
  console.log(room ? room.topic() : '私聊', msg.talker().name(), msg.type(), msg.text());
});
await bot.start();
```

**itchat 写法**（只在 Python 里）：`msg_register` 只把符合条件的消息交给你，返回字符串就会自动回复。不带 `is_*` 参数时只管私聊，和 itchat 一样。

```python
from wxkit import TEXT, PICTURE        # 也可以直接写 MessageType.Text

@bot.msg_register(TEXT)
def echo(msg):
    return f"你说了：{msg.text()}"

@bot.msg_register(TEXT, is_group_chat=True)
def group(msg):
    return "叫我干嘛" if msg.mention_self() else None
```

**消息类型**：`msg.type()` 是 `MessageType` 枚举，名字和 Wechaty 一致：`Text`、`Image`、`Emoticon`（表情）、`Audio`（语音）、`Video`、`Attachment`（文件）、`ChatHistory`（聊天记录）、`Url`（链接）、`MiniProgram`、`Location`、`Contact`（名片）、`Transfer`、`RedEnvelope`、`Recalled`、`Post`（视频号）、`System`（拍一拍、入群提示等）、`Unknown`。非文字消息的 `msg.text()` 是人在微信里看到的样子，比如 `[图片]`、`[文件] 报告.pdf`、`[链接] 标题`。

**谁在叫我**：`msg.mention_self()` 在群里有人 @ 了这个账号（或 @所有人）时为真。

---

## 发文字

```python
await msg.say("收到")                                  # 回到消息所在的聊天
contact = await bot.Contact.find("张三")               # 备注、昵称或 wxid
await contact.say("在吗")
room = await bot.Room.find("周末爬山群")               # 群名或 xxx@chatroom
await room.say("大家好")
await bot.say("filehelper", "发给自己")                # 直接用 id / 名字
```

```js
await msg.say('收到');
const contact = await bot.Contact.find({ name: '张三' });
await contact?.say('在吗');
const room = await bot.Room.find({ topic: '周末爬山群' });
await room?.say('大家好');
await bot.say('filehelper', '发给自己');
```

- 一条消息整条发出；超过 2000 字才拆成几条（在段落或句末断开）。
- 发送走微信自己的输入框和发送按钮，发完回读到这条消息才算成功；返回的 `Message` 带着它在微信里的 id。
- 微信窗口在前台（有人正在用这个号）时会暂停发送，抛 `DeliveryError(code="foreground")`。

---

## @ 群成员

真正的 @：对方会收到“有人@我”的提醒，和在微信里从 @ 列表选人一样（消息带 `atuserlist`）。不是在文字前面加个 `@名字`。

```python
room = await bot.Room.find("周末爬山群")
await room.say("明天几点出发？", "张三")               # 名字、群昵称、备注、拼音都行
await room.say("集合了", "zhangsan", "李四")           # 一次 @ 多个
member = await room.member("zs")                       # 拼音首字母也能找
await room.say("看这里", member)
```

```js
const room = await bot.Room.find({ topic: '周末爬山群' });
await room?.say('明天几点出发？', '张三');
const member = await room?.member('zs');
if (member) await room!.say('看这里', member);
```

**按名字找人**和微信的 @ 列表一样：先比群昵称、备注、昵称、wxid，再比拼音全拼和首字母；完全相等的优先，其次是开头相同，最后是包含。一个名字对上好几个人时会报错并列出候选，不会随便挑一个。

```python
for m in await room.member_all("张"):                  # 所有名字里带“张”的成员，最像的在前
    print(m.id, m.display_name())
everyone = await room.member_all()                      # 全部成员
```

回 @ 你的人：

```python
@bot.on("message")
async def on_message(msg):
    if msg.room() and msg.mention_self():
        await msg.say("在的", msg.talker())             # @ 回去
```

只有群里能 @；私聊里传 mentions 会报错。

---

## 引用回复

微信的“引用”：你的消息上方带着被回复的那条。群里好几个人同时在说、要指明回的是哪句时最有用。

```python
await msg.reply_quote("这个我知道")                    # 引用 msg 回复
await msg.reply_quote("你说的对", msg.talker())        # 引用 + @ 对方
await bot.say(room_id, "补充一下", quote=msg.id)        # 按消息 id 引用
```

```js
await msg.replyQuote('这个我知道');
await msg.replyQuote('你说的对', msg.talker());
await bot.say(roomId, '补充一下', { quote: msg.id });
```

- 被引用的消息必须还显示在微信的聊天窗口里（最近的消息都可以）。太早的消息会报“不在聊天窗口的可见范围内”。
- 原理：打开那条消息自己的右键菜单，点“引用”，再发文字，和人手动操作一样。
- 发送失败时会自动取消挂在输入框上的引用，免得下一条消息误带上。手动取消：`await bot.clear_quote(chat)`（Node：`bot.clearQuote(chat)`）。

**读别人的引用**：

```python
q = msg.quote()
if q:
    print("引用了", q.talker_id, "说的：", q.text)       # "名字: 内容"，图片/语音等显示成 [图片] …
```

---

## 图片

**收图片**：

```python
from wxkit import MessageType

@bot.on("message")
async def on_message(msg):
    if msg.type() == MessageType.Image:
        image = msg.to_image()
        hd = await image.hd()                          # 原图（有“查看原图”的大图优先）
        thumb = await image.thumbnail()                # 缩略图
        hd.to_file(f"/tmp/{hd.name}")                  # FileBox：to_file / to_bytes
```

Python 客户端和 Node 拿到的是字节：

```python
data = await msg.download()                            # 原图；download("thumb") 缩略图
open("/tmp/a.jpg", "wb").write(data)
```

```js
if (msg.type() === MessageType.Image) {
  const data = await msg.toFileBox();                  // Buffer；toFileBox('thumb') 缩略图
  await fs.promises.writeFile('/tmp/a.jpg', data);
}
```

图片是从本机微信的数据目录里解密出来的；只有缩略图时，wxkit 会等客户端把原图下载下来（几秒）。

**发图片**：

```python
from wxkit import FileBox
await room.say(FileBox.from_file("/tmp/cat.jpg"))
await room.say(FileBox.from_url("https://example.com/cat.png"))
await contact.say(FileBox.from_bytes(png_bytes, "cat.png"))
```

```python
await bot.say_image(room_id, open("/tmp/cat.jpg", "rb").read(), "cat.jpg")   # Python 客户端
```

```js
await bot.sayImage(roomId, await fs.promises.readFile('/tmp/cat.jpg'), 'cat.jpg');
```

图片像粘贴文件一样放进输入框，再点微信的发送按钮，回读到图片消息才算成功。

---

## 表情

**收表情**（`MessageType.Emoticon`）：`msg.text()` 是 `[表情]`，文件这样取：

```python
box = await msg.to_file_box()        # GIF / PNG；Python 客户端和 Node：await msg.download() / msg.toFileBox()
```

本地缓存的表情是加密格式，wxkit 优先用已经解出来的；都没有时可以让它按消息里的 CDN 地址下载（和微信客户端用的同一个地址，按 md5 校验）：

```python
bot = Bot("sandbox:agent", sticker_download=True)
```

服务端：`wxkit serve --sticker-download`（同样的开关）。

**发表情**：把表情文件当图片发（`FileBox`、`say_image`、`sayImage`），对方看到的是图片。

### 小黄脸（`[捂脸]`）

微信自带的小黄脸不是表情包：它就是文字，方括号里一个代码，由每个客户端自己画出来。代码随发送者的语言：中文客户端写 `[捂脸]`，英文的写 `[Facepalm]`，繁体的写 `[掩面]`，画出来是同一张脸。所以 `msg.text()` 里可能出现任何一种语言的代码。

发一个：直接写进文字里，`await room.say("[旺柴] 开玩笑的")`。哪种语言的代码都行；客户端自己的面板写的是中文代码。

`wxkit.smileys` 里是客户端完整的表（147 个）：每种语言的代码，以及现在这张图画的是什么（`look` 中文、`look_en` 英文，给看不见图的 bot 用）。

```python
from wxkit import smileys

smileys.smiley("[Facepalm]")        # Smiley(name='捂脸', aliases=('Facepalm', '掩面'), look='一只手捂着脸、咧嘴笑出了眼泪…', look_en='a hand over the face, grinning with tears…', common=True)
smileys.normalize("笑死[Facepalm]")  # '笑死[捂脸]'：所有代码换成中文
smileys.find(msg.text())            # [(start, end, Smiley), …]
smileys.strip("[捂脸][Doge]")        # ''：这条是不是只有小黄脸
[s.code for s in smileys.SMILEYS if s.common]   # 现在表情面板里有的
```

客户端：`GET /smileys` 返回同一张表。

---

## 语音

收到的语音（`MessageType.Audio`）可以用微信自带的“转文字”：

```python
if msg.type() == MessageType.Audio:
    text = await msg.to_text()                         # 点微信的“转文字”，等结果回来
    await msg.say(f"你说的是：{text}")
```

```js
if (msg.type() === MessageType.Audio) await msg.say(`你说的是：${await msg.toText()}`);
```

转写要求这条语音还显示在聊天窗口里；结果按消息缓存，同一条只转一次。wxkit 目前不发送语音。

---

## 视频和文件

```python
if msg.type() == MessageType.Video:
    box = await msg.to_file_box()        # 本地有 mp4 就给 mp4，否则给缩略图
if msg.type() == MessageType.Attachment:
    print(msg.text())                    # "[文件] 报告.pdf"
    box = await msg.to_file_box()        # 需要先在微信里点开下载过
    box.to_file("/tmp/" + box.name)
```

Python 客户端 / Node：`await msg.download()` / `await msg.toFileBox()`。还没下载到本地的视频或文件会报错，提示先在微信里点开。

---

## 聊天记录（合并转发）

合并转发的聊天记录（`MessageType.ChatHistory`）直接展开成文字，第一行是标题，后面每行一条：

```
[聊天记录] 群聊的聊天记录
张三: 明天去哪
李四: [图片]
王五: [链接] 爬山路线
```

```python
if msg.type() == MessageType.ChatHistory:
    title, *lines = msg.text().splitlines()
    for line in lines:
        name, _, content = line.partition(": ")
```

记录里套着的聊天记录、文件、链接、小程序都带标签；图片、语音、视频显示成 `[图片]`、`[语音]`、`[视频]`。

---

## 链接、小程序、转账、红包、撤回

这些消息都能收到，`msg.text()` 带着标签和标题，适合直接给人或模型看：

| 类型 | `msg.type()` | `msg.text()` 例子 |
|---|---|---|
| 链接、音乐 | `Url` | `[链接] 标题` |
| 小程序 | `MiniProgram` | `[小程序 来源] 标题` |
| 视频号 | `Post` | `[视频号] 作者: 描述` |
| 转账 | `Transfer` | `[转账] 说明` |
| 红包 | `RedEnvelope` | `[红包] 恭喜发财` |
| 位置 | `Location` | `[位置] 地点` |
| 名片 | `Contact` | `[名片] 昵称` |
| 撤回、拍一拍、入群 | `Recalled` / `System` | 微信显示的提示文字 |

wxkit 只读这些消息，不会点开链接、领红包或收转账。

---

## 联系人和群

```python
contacts = await bot.Contact.find_all()                 # 全部好友
c = await bot.Contact.find("张三")                      # 备注 / 昵称 / wxid，唯一匹配
print(c.id, c.name(), c.alias())                        # wxid、昵称、备注
rooms = await bot.Room.find_all("爬山")                 # 名字里带“爬山”的群
room = await bot.Room.find({"topic": "周末爬山群"})     # Wechaty 风格的查询
me = bot.user_self()                                    # 当前账号；客户端：await bot.user_self()
```

```js
const all = await bot.Contact.findAll();
const c = await bot.Contact.find({ name: '张三' });
const rooms = await bot.Room.findAll({ topic: '爬山' });
const me = await bot.currentUser();
```

`find` 只在唯一匹配时返回结果，找不到或有好几个都返回空（`None` / `undefined`），不会随便挑一个。

---

## 历史消息

```python
chats = await bot.chats(50)                            # 会话列表：最近的在前，带未读数和摘要
history = await bot.messages(room.id, limit=100)        # 这个聊天里微信已经加载的消息，旧的在前
newer = await bot.messages(room.id, after=1234)         # 只要 id 比 1234 新的
```

```js
const chats = await bot.chats(50);
const history = await bot.messages(room.id, 100);
```

- `messages` 读的是客户端已经加载的部分：最近的几十到几百条。在微信里往上翻会加载更多。
- 要读完整历史，需要登录时抓到 `message_N.db` 的密钥（沙盒默认自动抓，见 [概念](concepts.md)），然后用 `wxkit.db.WeChatDB` 直接读数据库：

```python
from wxkit.db import WeChatDB
db = WeChatDB("sandbox:agent")
rows = db.history("xxx@chatroom", db.self_id, limit=2000)   # 每行：local_id、ts、kind、text、sender、outgoing
```

---

## 登录

```python
@bot.on("scan")
def on_scan(qrcode, status, data):          # 客户端：on_scan(qrcode, status)
    print(data.ascii())                     # 终端里画二维码；data.png() 是 PNG

@bot.on("login")
def on_login(user):
    print("登录了", user.name())
```

```js
bot.on('scan', (qrcode, status) => console.log(status, qrcode));
bot.on('login', (user) => console.log('登录了', user.name()));
```

- 二维码是从微信进程内存里读出来的（不截屏），`wxkit serve` 的首页 `http://127.0.0.1:8790/` 直接显示它。
- 记住了账号时窗口上是“进入微信”按钮：`POST /login/confirm`（或命令行 `wxkit login --click`）替你点，然后在手机上确认；`POST /login/switch` 切到扫码。
- 终端登录：`wxkit --instance sandbox:agent login --watch`。

---

## 多个账号

每个账号一个沙盒，每个沙盒一个 `Bot`（或一个 `wxkit serve`，用不同端口）：

```sh
wxkit sandbox start work
wxkit sandbox start life
wxkit serve --instance sandbox:work --port 8790 &
wxkit serve --instance sandbox:life --port 8791 &
```

同一个微信同一时间只能由一个进程控制：不要同时开两个 `Bot` 或两个 `serve` 连同一个沙盒。

---

## 出错和回执

| 异常 | 什么时候 | 怎么办 |
|---|---|---|
| `DeliveryError(code="foreground")` | 微信窗口在前台 | 等人用完再发 |
| `DeliveryError(code="unconfirmed")` | 点了发送但没回读到这条消息 | 去聊天记录里核对，别直接重发 |
| `NativeError` | 微信没在运行、没登录、版本不对、要引用的消息不在屏幕上、@ 的名字对不上 | 看错误信息 |
| `WxkitError`（客户端） | 服务返回了错误；`.status` 是 HTTP 状态，`.code` 同上 | 同上 |

输入框里残留的草稿：如果上一次发送中途出错，wxkit 认得出是它自己写的草稿，下次发送前会清掉；不是它写的（比如有人正在打字）就不碰，那次发送会报错。
