# wxkit 文档

[English](../en/README.md) · [返回项目首页](../../README.zh-CN.md)

| | |
|---|---|
| [快速开始](getting-started.md) | 安装、开沙盒微信、扫码登录、第一个 bot |
| [功能教程](guide.md) | 收发消息、@、引用、图片、表情、语音、视频和文件、聊天记录、联系人和群、历史消息、登录、多账号、出错处理 |
| [HTTP API](http-api.md) | `wxkit serve` 的全部接口、事件和字段 |
| [概念](concepts.md) | 沙盒、实例、登录、数据库密钥、wxkit 怎么驱动微信 |
| [常见问题](faq.md) | 报错和限制 |

三种用法，接口相同：

- **Python 库** `wxkit`：和微信在同一台机器、同一个进程里。
- **Python 客户端** `wxkit-client`：连 `wxkit serve`。
- **Node.js 客户端** `wxkit-client`：连 `wxkit serve`，Wechaty 的写法。
