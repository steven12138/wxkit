# Contributing · 参与贡献

[English](#english) · [中文](#中文)

## English

Issues and pull requests are welcome.

**Layout**: `src/wxkit` is the library, command line and service; `clients/python` and `clients/node`
are the service clients; `docs/en` and `docs/zh` are the docs (keep both in step).

**Setup**:

```sh
uv sync                                   # the library + dev tools
(cd clients/node && npm install && npm run build)
```

**Rules of the road**:

- The native layer (`native.py`, `_gdb_ops.py`) only works on WeChat 4.1.13.29. New offsets need a
  comment saying what they are and how they were checked; anything that writes to the client must run
  while its main thread is idle (`wait_for_idle`) and verify its result.
- Test against a **secondary account** in a sandbox, never a real person's chats.
- A change to the service's API changes three places: `server.py`, both clients, and `docs/*/http-api.md`.
- User-facing changes go into `CHANGELOG.md`.

**Releases**: bump the version in `pyproject.toml`, `clients/python/pyproject.toml`,
`clients/node/package.json` and `src/wxkit/__init__.py`, then push a `vX.Y.Z` tag: CI builds the two
wheels and the npm tarball and attaches them to a GitHub release.

## 中文

欢迎 issue 和 PR。

**目录**：`src/wxkit` 是库、命令行和服务；`clients/python`、`clients/node` 是服务的客户端；`docs/en`、
`docs/zh` 是文档（两边一起改）。

**注意**：

- 原生层（`native.py`、`_gdb_ops.py`）只对微信 4.1.13.29 有效。新的偏移要注释清楚是什么、怎么核实的；
  所有写客户端的操作都要在主线程空闲时进行（`wait_for_idle`）并核对结果。
- 用沙盒里的**小号**测试，别拿真人的聊天试。
- 改服务接口要同时改三处：`server.py`、两个客户端、`docs/*/http-api.md`。
- 用户能感觉到的改动写进 `CHANGELOG.md`。

**发版**：同时改 `pyproject.toml`、`clients/python/pyproject.toml`、`clients/node/package.json`、
`src/wxkit/__init__.py` 里的版本号，推一个 `vX.Y.Z` 标签：CI 会构建两个 wheel 和 npm 包，挂到 GitHub Release 上。
