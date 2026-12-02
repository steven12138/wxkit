# 概念：实例、沙盒、登录、密钥、原生控制

[English](../en/concepts.md) · [文档首页](README.md)

## wxkit 怎么驱动微信

wxkit 不模拟微信协议，而是驱动官方 Linux 客户端本身：

- **读**：消息从客户端的 SQLCipher 数据库（`session.db`、`message_N.db`、`contact.db`…）和内存里的原生消息模型读出来。轮询只看会话库的游标，某个会话有新消息时才去读那个会话的原文。
- **写**：用 gdb 在客户端的主线程空闲时调用它自己的 Qt 函数：把文字放进输入框、点它的发送按钮、打开某条消息自己的右键菜单点“引用”、调用 @ 列表选人时用的 `InsertMention`……每次发送都回读到这条消息才算成功。
- **媒体**：图片、视频、表情从本地数据目录解密；语音用客户端自带的“转文字”。

所有地址只对一个客户端版本（4.1.13.29）有效，启动时核对 Build ID。原生操作只在微信不在前台时进行，选会话时如果把窗口短暂带到前台，会马上把焦点还回去。

## 实例

一个**实例**就是一个正在运行的微信客户端和它登录的账号：

- `host`：你自己在用的微信（主号）。
- `sandbox:<名字>`：wxkit 开的沙盒微信。

库里是 `Bot("sandbox:agent")`，命令行是 `--instance sandbox:agent`。实例靠进程环境变量 `WXKIT_INSTANCE=<名字>` 区分（主号进程没有），账号目录取自那个进程实际打开的数据库，并且必须在这个实例自己的数据目录下；每个实例有自己的密钥文件。所以两个微信同时开着也不会连错账号。

**一个实例同一时间只能有一个控制者**：一个 `Bot`，或者一个 `wxkit serve`。

## 沙盒

用已安装的 `wechat-universal`（bubblewrap）再开一个微信，登录另一个账号。主号照常自己用，沙盒完全交给 bot，窗口在前台也不会让 bot 暂停。

```sh
wxkit sandbox start agent            # 常驻，bot 重启不影响它；重复执行没关系
wxkit sandbox status agent           # 进程、登录账号、缺哪些密钥
wxkit sandbox restart agent
wxkit sandbox stop agent
wxkit sandbox screenshot agent --out screen.png      # 虚拟屏幕上显示的内容
```

- **目录**：`~/.local/share/wxkit/sandboxes/<名字>/data/home` 是沙盒里的 `$HOME`，`data/xwechat_files` 和 `share/` 映射到同一路径。只有 `wxkit sandbox config <名字> --bind <路径>` 加的目录会额外映射进去。主机的 `~/.config/wechat-universal/binds.list` **不用**：里面有 `~/Documents`，沙盒能借此读到主号数据。
- **D-Bus**：默认独立的总线，不出托盘图标，桌面通知不混进主机。要用输入法：`wxkit sandbox config <名字> --dbus host --ime fcitx` 后重启。
- **无桌面**：`wxkit sandbox config <名字> --display virtual --novnc-port 6080` 画在私有的 Xvfb 上，需要时用 noVNC 在浏览器里看。
- **守护**：supervisor 会在微信崩溃后自动重启它（有退避，每小时最多 5 次），并在“进入微信”窗口出现时替你点登录。

## 登录

- 二维码直接从客户端内存里读出来（`http://weixin.qq.com/x/…`），用 `qrencode` 重新画，不截屏。`wxkit login --watch` 在终端里显示，`wxkit serve` 的首页也显示。
- 再次启动时窗口上是上次的账号和“进入微信”按钮：`wxkit login --click`（HTTP：`POST /login/confirm`）替你点，然后在手机上确认；`--switch`（`POST /login/switch`）点“切换账号”换成二维码。
- 库里：`scan`、`login`、`logout` 事件。

## 数据库密钥

微信的数据库用 SQLCipher 加密。口令只在登录、打开数据库的那一刻出现：SQLCipher 在上下文里只存一份 XOR 遮蔽过的副本，第一次读页派生出页密钥后立刻清掉，所以扫内存的老办法在 4.1.13 上抓不到。

wxkit 的 supervisor 从微信启动起就用 gdb 在 `sqlcipher_cipher_ctx_key_derive` 里下断点（读完 salt、还原口令之前），取出口令、去掉遮蔽，用该库第 1 页的 HMAC 验证通过才写进这个实例的密钥文件。所有库都在登录时打开，一次全部拿到，然后自动脱开。断点挂着时别的 gdb 操作会排队给它，发送要等它脱开。

- `wxkit sandbox status` 里 `keys.missing` 不为空：重启沙盒、重新登录一次。
- 主号（不用 supervisor）：先让微信停在登录界面，再 `wxkit keys --instance host --trap 300 --click`。

## 发送的安全检查

每次发送前后都会核对：

1. 选中的会话就是目标会话，输入框和发送按钮属于这个会话的窗口；
2. 输入框是空的（wxkit 自己上次留下的草稿会被认出来并清掉，别人打的字不碰）；
3. 写进去的草稿和要发的内容一字不差，发送按钮可用；
4. 点了发送之后，回读到这条消息（先看原生消息模型，再看会话库）。

任何一步不对都会放弃这次发送，并清掉自己写进去的东西。
