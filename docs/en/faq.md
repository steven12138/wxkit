# FAQ

[中文](../zh/faq.md) · [Docs home](README.md)

### Can the account get banned?

There is a risk. wxkit drives the official Linux client (it does not emulate the protocol), sends through the client's own input field and Send button, and you control the pace; it is still not a use WeChat endorses. **Use a secondary account**, keep nothing important on it, and do not mass-message with it.

### Why only 4.1.13.29?

wxkit calls functions inside the client and reads objects in its memory; those addresses are only valid for one exact build. It checks the Build ID at start and refuses other builds rather than calling wrong addresses and crashing the client. A new version needs those addresses found again.

### `微信可执行文件与已验证版本不一致` (the executable is not the verified build)

The running WeChat is not 4.1.13.29, or the package was replaced by another version. A reinstall of the same version (say, a packaging bump) is recognised by current wxkit; older versions need the sandboxed WeChat restarted once.

### `需要恰好一个运行中的沙盒微信 … 进程，当前找到 2 个` (expected exactly one process, found 2)

Two WeChats run in the same sandbox (for example one started by hand). `wxkit sandbox stop <name>`, then `start`.

### `微信在前台` / `code: foreground`

wxkit does not take over the input field while someone uses the WeChat window. Send after it is in the background again. Sandboxed WeChats are rarely in the foreground.

### `A draft or other sendable content is already present`

The input field holds something else. A draft wxkit itself left behind is cleared automatically; this error means someone else typed it (or another program left it), and wxkit will not delete it. Clear it in WeChat.

### Quoting fails with "not in the visible part of the chat window"

Quoting uses the message's bubble on screen, so only messages still shown in the chat window (the recent ones) can be quoted. Older ones can be answered without a quote.

### An @ fails with "matches several people"

The name is too short and fits several members. Use a fuller name, the group nickname, or the wxid (`/rooms/{room}/members` lists them).

### Images / video / files: "not downloaded yet"

wxkit reads files the client has downloaded. Originals, videos and files must have been downloaded by the client (wxkit waits a few seconds for images; files need to be opened in WeChat).

### Stickers cannot be read

Locally cached stickers are encrypted. With `Bot(..., sticker_download=True)` or `wxkit serve --sticker-download`, wxkit downloads them from WeChat's CDN using the address in the message (checked by md5).

### No full history

`messages` only reads what the client has loaded. The full history needs the keys of `message_N.db`: a sandbox captures them at login; if `keys.missing` in `wxkit sandbox status` is not empty, restart the sandbox and log in again. For the main account (host), capture them at login with `wxkit keys --trap 300 --click`.

### gdb fails with ptrace errors

With `/proc/sys/kernel/yama/ptrace_scope` above 1, gdb cannot attach: `sudo sysctl kernel.yama.ptrace_scope=1`. In a container, add `--cap-add SYS_PTRACE`.

### Does it run in a container?

Yes; [FishCome](https://github.com/steven12138/FishCome)'s `deploy/` puts WeChat, a virtual screen and wxkit in one container.

### Can I use the library and the service at the same time?

A WeChat instance has one controller at a time. Either use `wxkit.Bot` in one process, or run `wxkit serve` and let every bot go through it.
