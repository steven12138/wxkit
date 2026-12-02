# Changelog

All notable changes. Versions follow [Semantic Versioning](https://semver.org).

## Unreleased

- **Smileys** `wxkit.smileys`: the client's table of built-in `[捂脸]`-style smileys (147), with every
  language's code (`[Facepalm]`, `[掩面]`…) and what each picture shows; `GET /smileys`.

## 0.1.0

First release as its own project (split out of [FishCome](https://github.com/steven12138/FishCome) with its history).

- **Library** `wxkit`: Wechaty / itchat-style `Bot`, `Contact`, `Room`, `Message`, `FileBox`; sandboxes, QR
  login, database keys captured at login, media decoding, voice transcription.
- **@ mentions**: real mentions through the client's `InsertMention`; members found by group nickname,
  remark, nickname, wxid or pinyin (`Room.member`, `Room.member_all`).
- **Quote**: reply to a message through its own context menu (`Message.reply_quote`, `say(..., quote=)`);
  a pending quote is cancelled when a send fails.
- **Drafts**: a failed send removes what it wrote; a draft left by an earlier wxkit send is recognised and
  cleared instead of blocking every later send.
- A client package reinstalled under a running WeChat (same build) no longer stops native operations.
- **Service** `wxkit serve`: `/send` takes `mentions` and `quote`; `/rooms/{id}/members`;
  `/chats/{id}/quote/clear`; `--sticker-download`.
- **Clients**: `wxkit-client` for Python (same API as the library) and Node.js (Wechaty's API).
- **Docs** in English and Chinese.
