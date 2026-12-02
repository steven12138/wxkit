# wxkit-client (Node.js)

[English](#english) · [中文](#中文)

## English

A Node.js client for a [wxkit](https://github.com/steven12138/wxkit) service (`wxkit serve`), with
[Wechaty](https://wechaty.js.org)'s API. TypeScript types included, no runtime dependencies (Node 18+).

```sh
npm install https://github.com/steven12138/wxkit/releases/download/v0.1.0/wxkit-client-0.1.0.tgz
```

```js
import { WxkitBuilder, MessageType } from 'wxkit-client';

const bot = WxkitBuilder.build({ endpoint: 'http://127.0.0.1:8790' }); // token: '...' with --token
bot.on('scan', (qrcode, status) => console.log(status, qrcode));
bot.on('login', (user) => console.log('logged in as', user.name()));
bot.on('message', async (msg) => {
  if (msg.self()) return;
  if (msg.room() && msg.mentionSelf()) await msg.replyQuote('here!', msg.talker());
  else if (msg.type() === MessageType.Image) await fs.promises.writeFile(`/tmp/${msg.id}.jpg`, await msg.toFileBox());
});
await bot.start();
```

`WechatyBuilder` and `Wechaty` are exported as aliases. Docs:
[feature guide](https://github.com/steven12138/wxkit/blob/main/docs/en/guide.md) ·
[HTTP API](https://github.com/steven12138/wxkit/blob/main/docs/en/http-api.md).

## 中文

[wxkit](https://github.com/steven12138/wxkit) 服务（`wxkit serve`）的 Node.js 客户端，用
[Wechaty](https://wechaty.js.org) 的写法。自带 TypeScript 类型，没有运行时依赖（Node 18+）。安装和例子同上；
也导出了 `WechatyBuilder`、`Wechaty` 两个别名。

文档：[功能教程](https://github.com/steven12138/wxkit/blob/main/docs/zh/guide.md) ·
[HTTP API](https://github.com/steven12138/wxkit/blob/main/docs/zh/http-api.md)。
