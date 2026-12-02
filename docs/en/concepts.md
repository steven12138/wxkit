# Concepts: instances, sandboxes, login, keys, native control

[中文](../zh/concepts.md) · [Docs home](README.md)

## How wxkit drives WeChat

wxkit does not emulate WeChat's protocol; it drives the official Linux client itself:

- **Reading**: messages come from the client's SQLCipher databases (`session.db`, `message_N.db`, `contact.db`…) and the native message model in its memory. Polling only looks at the session database's cursors and reads a chat's messages when that chat has new ones.
- **Writing**: through gdb, wxkit calls the client's own Qt functions while its main thread is idle: put text into the input field, click its Send button, open a message's own context menu and click "Quote", call the `InsertMention` that the @ list uses… Every send succeeds only once the message is read back.
- **Media**: images, videos and stickers are decrypted from the local data folder; voice uses the client's own "Convert to text".

All addresses are valid for one client build (4.1.13.29); the Build ID is checked at start. Native operations only happen while WeChat is not in the foreground; if selecting a chat briefly raises the window, focus is handed straight back.

## Instances

An **instance** is a running WeChat client and the account logged into it:

- `host`: the WeChat you use yourself (your main account).
- `sandbox:<name>`: a sandboxed WeChat started by wxkit.

In the library it is `Bot("sandbox:agent")`, on the command line `--instance sandbox:agent`. Instances are told apart by the process environment variable `WXKIT_INSTANCE=<name>` (the main account's process has none); the account folder is taken from the databases that process actually opened and must be inside that instance's own data folder; each instance has its own key file. So two WeChats running side by side never get mixed up.

**An instance has one controller at a time**: one `Bot`, or one `wxkit serve`.

## Sandboxes

A second WeChat from the installed `wechat-universal` (bubblewrap), logged into another account. Your main account works as usual; the sandbox belongs to the bot, and its window being in front never pauses the bot.

```sh
wxkit sandbox start agent            # stays running across bot restarts; safe to repeat
wxkit sandbox status agent           # process, account, missing keys
wxkit sandbox restart agent
wxkit sandbox stop agent
wxkit sandbox screenshot agent --out screen.png      # what the virtual screen shows
```

- **Folders**: `~/.local/share/wxkit/sandboxes/<name>/data/home` is `$HOME` inside the sandbox; `data/xwechat_files` and `share/` are mapped to the same paths. Only folders added with `wxkit sandbox config <name> --bind <path>` are mapped in as well. The host's `~/.config/wechat-universal/binds.list` is **not** used: it includes `~/Documents`, through which the sandbox could read the main account's data.
- **D-Bus**: a private bus by default: no tray icon, no desktop notifications mixed into the host's. For an input method: `wxkit sandbox config <name> --dbus host --ime fcitx`, then restart.
- **Headless**: `wxkit sandbox config <name> --display virtual --novnc-port 6080` draws on a private Xvfb, viewable in a browser through noVNC when needed.
- **Supervision**: the supervisor restarts WeChat after a crash (with backoff, at most 5 times an hour) and clicks "Enter Weixin" when the remembered-account window appears.

## Login

- The QR code is read from the client's memory (`http://weixin.qq.com/x/…`) and redrawn with `qrencode`, no screenshots. `wxkit login --watch` shows it in the terminal; `wxkit serve`'s front page shows it too.
- On later starts the window shows the last account and an "Enter Weixin" button: `wxkit login --click` (HTTP: `POST /login/confirm`) clicks it, then confirm on the phone; `--switch` (`POST /login/switch`) clicks "Switch Account" for a QR code.
- In the library: the `scan`, `login`, `logout` events.

## Database keys

WeChat's databases are encrypted with SQLCipher. The passphrase only exists at login, while the databases are opened: SQLCipher keeps a single XOR-masked copy in its context and wipes it right after deriving the page key on the first page read, so scanning memory (the old trick) does not work on 4.1.13.

From the moment WeChat starts, wxkit's supervisor holds a gdb breakpoint inside `sqlcipher_cipher_ctx_key_derive` (after the salt is read, before the passphrase is unmasked), takes the passphrase, removes the mask, and writes it to the instance's key file only after it verifies against page 1's HMAC of that database. All databases are opened at login, so all keys come at once; then it detaches. While the breakpoint is set, other gdb operations queue behind it, and sending waits until it detaches.

- `keys.missing` not empty in `wxkit sandbox status`: restart the sandbox and log in again.
- Main account (no supervisor): leave WeChat at the login screen, then `wxkit keys --instance host --trap 300 --click`.

## Safety checks when sending

Before and after every send wxkit checks:

1. the selected chat is the target, and the input field and Send button belong to that chat's window;
2. the input field is empty (a draft wxkit itself left is recognised and cleared; someone else's typing is never touched);
3. the draft it wrote matches the text exactly, and Send is enabled;
4. after clicking Send, the message is read back (from the native message model first, then the session database).

If any step fails the send is abandoned and what wxkit wrote is cleared.
