# HTTP API

[English](../en/http-api.md) · [文档首页](README.md)

`wxkit serve` 把一个微信账号包成本地 HTTP 服务，任何语言都能调。Python 和 Node 客户端就是对这些接口的封装。

```sh
wxkit serve --instance sandbox:agent --port 8790 [--host 127.0.0.1] [--token 密码] [--sticker-download]
```

- 默认只监听 `127.0.0.1`。设了 `--token` 时，每个请求带 `Authorization: Bearer <token>`（或 `?token=`）。
- 返回都是 JSON（媒体接口返回文件本身）。出错时是 `{"error": "说明"}`，发送失败还带 `code` 和 `sent`。
- 一个服务对应一个微信实例；同一个实例不要同时开两个服务或别的控制程序。

## 状态和登录

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/` | 登录页：二维码和状态，自己刷新 |
| GET | `/status` | `{instance, running, logged_in, user: {id, name} \| null, scan: {status, url}}` |
| GET | `/login/qr` | `{status, url}`；status 是 `Waiting` / `Scanned` / `Confirmed` / `Timeout` / `Cancel` / `Unknown` |
| GET | `/login/qr.png` | 二维码图片（没有二维码时 404） |
| POST | `/login/confirm` | 记住的账号：点“进入微信”，然后在手机上确认。`{clicked}` |
| POST | `/login/switch` | 点“切换账号”，窗口换成二维码。`{clicked}` |

## 事件

`GET /events` 是 [Server-Sent Events](https://developer.mozilla.org/docs/Web/API/Server-sent_events) 流，每 15 秒一行 `: keepalive`：

```
event: message
data: {"id": "512", "chat": "45159260600@chatroom", "room": "45159260600@chatroom", "room_topic": "周末爬山群",
       "talker": "wxid_abc", "talker_name": "张三", "self": false, "type": "Text", "kind": "text",
       "text": "明天几点", "mention_self": false, "quote": null, "quote_talker": null,
       "timestamp": 1796197119.0, "media_md5": null}
```

| 事件 | data |
|---|---|
| `scan` | `{status, url}`：二维码状态变化（连上时会先推一次当前状态） |
| `login` | `{id, name}` |
| `logout` | `{id}` |
| `ready` | `{}` |
| `message` | 一条消息，字段见下 |
| `error` | `{error}` |

**消息字段**：`id`（本地消息 id，引用、转写、下载都用它）、`chat`（会话 id：群是 `xxx@chatroom`，私聊是对方 wxid）、`room` / `room_topic`（私聊为 null）、`talker` / `talker_name`、`self`（这个账号自己发的）、`type`（`Text`、`Image`、`Emoticon`、`Audio`、`Video`、`Attachment`、`ChatHistory`、`Url`、`MiniProgram`、`Location`、`Contact`、`Transfer`、`RedEnvelope`、`Recalled`、`Post`、`System`、`Unknown`）、`kind`（更细的原始类别）、`text`（人看到的文字，非文字消息带 `[图片]` 之类的标签，聊天记录展开成多行）、`mention_self`、`quote` / `quote_talker`（引用的内容和原作者）、`timestamp`（秒）、`media_md5`。

## 联系人、群、会话

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/contacts?q=` | `[{id, name, alias, type}]`；q 匹配名字、备注或 wxid 的一部分 |
| GET | `/rooms?q=` | `[{id, topic}]` |
| GET | `/rooms/{room}/members?q=` | `[{id, name, group_nick, remark, nick}]`；带 q 时像 @ 列表那样找人（群昵称、备注、昵称、wxid、拼音），最像的在前 |
| GET | `/smileys` | 小黄脸表：`[{code, name, aliases, look, look_en, common}]`（见 [小黄脸](guide.md#小黄脸捂脸)） |
| GET | `/chats?limit=100` | 会话列表：`[{id, name, unread, timestamp, summary, room}]`，最近的在前 |
| GET | `/chats/{chat}/messages?limit=50&after=` | 微信已加载的消息，旧的在前；`after` 只要比这个 id 新的 |

## 发送

**`POST /send`**

```json
{"to": "周末爬山群", "text": "明天七点集合", "mentions": ["张三", "lisi"], "quote": "512"}
```

- `to`：会话 id、备注或昵称（唯一匹配）。
- `mentions`（可选，只限群）：要 @ 的人，wxid 或名字（同 `/rooms/{room}/members?q=` 的找法）。名字对不上或对上好几个人时返回 400。
- `quote`（可选）：要引用回复的消息 id，那条消息必须还显示在聊天窗口里。
- 返回 `{"ok": true, "message": {...刚发出的消息...}}`。

**`POST /send/image`**：JSON `{"to": ..., "path": "/本机/图片.jpg"}`（文件在服务那台机器上），或 multipart 表单 `to` + `file`。

**`POST /chats/{chat}/quote/clear`**：取消输入框上挂着的引用。`{cleared}`。

发送失败时：

| HTTP | 含义 |
|---|---|
| 400 | 参数不对、@ 的名字对不上、要引用的消息不在屏幕上 |
| 404 | 找不到 `to` 指的联系人或群 |
| 409 | 还没登录；或发送没成功：`{"error", "code": "foreground" \| "unconfirmed" \| ..., "sent": 已发出的条数}` |
| 503 | 微信没在运行、版本不对等原生错误 |

## 消息内容

| 方法 | 路径 | 说明 |
|---|---|---|
| POST | `/chats/{chat}/messages/{id}/transcribe` | 语音转文字（微信自带的“转文字”）：`{id, text}` |
| GET | `/media/{chat}/{id}?quality=hd\|thumb` | 图片、视频、表情、文件的原件；`thumb` 只对图片有效 |

## curl 例子

```sh
curl -s localhost:8790/status
curl -s 'localhost:8790/rooms?q=爬山'
curl -s 'localhost:8790/rooms/45159260600@chatroom/members?q=zs'
curl -s localhost:8790/send -H 'content-type: application/json' \
     -d '{"to": "周末爬山群", "text": "明天七点", "mentions": ["张三"]}'
curl -sN localhost:8790/events                          # 一直输出事件
curl -s localhost:8790/send/image -F to=filehelper -F file=@cat.jpg
```
