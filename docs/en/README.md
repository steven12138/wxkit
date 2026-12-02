# wxkit documentation

[中文](../zh/README.md) · [Project home](../../README.md)

| | |
|---|---|
| [Getting started](getting-started.md) | install, start a sandboxed WeChat, log in, a first bot |
| [Feature guide](guide.md) | receiving and sending, @ mentions, quotes, images, stickers, voice, video and files, chat records, contacts and rooms, history, login, several accounts, errors |
| [HTTP API](http-api.md) | every endpoint, event and field of `wxkit serve` |
| [Concepts](concepts.md) | sandboxes, instances, login, database keys, how wxkit drives WeChat |
| [FAQ](faq.md) | errors and limits |

Three ways to use it, one API:

- **Python library** `wxkit`: in the same process, on the machine WeChat runs on.
- **Python client** `wxkit-client`: talks to `wxkit serve`.
- **Node.js client** `wxkit-client`: talks to `wxkit serve`, with Wechaty's API.
