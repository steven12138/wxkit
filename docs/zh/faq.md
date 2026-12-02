# 常见问题

[English](../en/faq.md) · [文档首页](README.md)

### 会被封号吗？

有风险。wxkit 驱动的是官方 Linux 客户端（不是协议模拟），发送走客户端自己的输入框和发送按钮，节奏也由你控制；但这仍然不是微信认可的用法。**请用小号**，别在上面放重要的东西，也别拿它群发。

### 为什么只支持 4.1.13.29？

wxkit 直接调用客户端里的函数、读它内存里的对象，这些地址只对一个具体版本有效。启动时会核对 Build ID，不对就拒绝运行，免得调错地址把客户端弄崩。新版本需要重新逆向这些地址。

### `微信可执行文件与已验证版本不一致`

正在运行的微信不是 4.1.13.29，或者软件包被换成了别的版本。如果只是用同一个版本重新安装过（比如打包版本号变了），新版 wxkit 会认出来照常工作；旧版需要重启一次沙盒微信。

### `需要恰好一个运行中的沙盒微信 … 进程，当前找到 2 个`

同一个沙盒开了两个微信（比如手动又启动了一次）。`wxkit sandbox stop <名字>` 后再 `start`。

### `微信在前台；请先切到其他窗口` / `code: foreground`

微信窗口正在被人用时，wxkit 不会去抢输入框。切走以后再发。沙盒微信一般不会在前台。

### `A draft or other sendable content is already present`

输入框里有别的内容。wxkit 自己上次没发完留下的草稿会自动清掉；这条错误说明里面是别人打的字（或者别的程序留的），它不会去删。去微信里看一眼清掉就行。

### 引用报“不在聊天窗口的可见范围内”

引用要用到那条消息在屏幕上的气泡。只能引用聊天窗口里还显示着的消息（最近的那些）。更早的消息可以直接回复，不带引用。

### @ 报“对应好几个人”

名字太短，群里有几个人都对得上。换更完整的名字、群昵称，或者直接传 wxid（`/rooms/{room}/members` 能查到）。

### 图片 / 视频 / 文件报“还没下载到本地”

wxkit 读的是客户端已经下载到本地的文件。原图、视频、文件要客户端下载过（图片 wxkit 会等几秒；文件需要在微信里点开）。

### 表情读不出来

本地缓存的表情是加密格式。用 `Bot(..., sticker_download=True)` 或 `wxkit serve --sticker-download`，让 wxkit 按消息里的地址从微信 CDN 下载（按 md5 校验）。

### 读不到完整历史

`messages` 只读客户端已经加载的消息。完整历史需要 `message_N.db` 的密钥：沙盒登录时会自动抓；`wxkit sandbox status` 里 `keys.missing` 不为空就重启沙盒、重新登录一次。主号（host）可以用 `wxkit keys --trap 300 --click` 在登录时抓。

### gdb 报 ptrace 相关的错误

`cat /proc/sys/kernel/yama/ptrace_scope` 大于 1 时 gdb 附不上去：`sudo sysctl kernel.yama.ptrace_scope=1`。容器里需要 `--cap-add SYS_PTRACE`。

### 能在容器里跑吗？

可以，[FishCome](https://github.com/steven12138/FishCome) 的 `deploy/` 就是一个把微信、虚拟屏幕、wxkit 装进一个容器的例子。

### 能同时用库和服务吗？

一个微信实例同一时间只能有一个控制者。要么在一个进程里用 `wxkit.Bot`，要么开 `wxkit serve` 让所有 bot 都通过它。
