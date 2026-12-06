# VersionSwap

**一个 26.1.2 客户端，进 1.8 ~ 26.3 任意版本的服务器。**

客户端版本固定不动，连接时按服务器版本自动逐级转换协议。不用装多个实例，不用来回切换启动器配置。

## 它做什么

Minecraft 的服务端和客户端协议版本必须对得上，差一个版本就进不去。VersionSwap 在客户端侧插了一层协议转换，把服务器发来的包翻译成 26.1.2 能懂的样子，把你发出的包翻译成服务器能懂的样子。

```
你的客户端 26.1.2  ←→  转换层  ←→  服务器（1.8 / 1.16.5 / 1.20.1 / 26.3 …）
```

支持范围：

| 服务器版本 | 说明 |
|---|---|
| 1.8 – 26.3 | 完整协议链，逐级转换 |
| 1.7.10 及更早（Beta / Alpha / Classic） | 由 legacy 模块处理 |

> 26.1.2 → 26.3 已实测长期在线；其余版本走同一套转换链，未逐一实测，遇到问题欢迎反馈。

## 怎么用

1. 把 jar 放进 `.minecraft/mods`
2. 启动游戏
3. 多人游戏 → 右上角版本按钮 → 选服务器对应的版本；或者保持「自动」，进服时按服务器实际版本自动匹配

想给单台服务器单独指定版本：**多人游戏 → 编辑服务器 → 版本**，不影响全局设置。

## 界面

- 卡片式版本网格，支持搜索、滚轮滚动、窄窗口自动换列
- 液态玻璃风格，适配 ReGlass 等玻璃化资源包
- 单服务器版本覆盖，首项为「自动（跟随全局）」
- 无联网功能、无遥测、无自动更新检查

## 环境要求

| 项目 | 版本 |
|---|---|
| Minecraft | 26.1.2（仅客户端） |
| Fabric Loader | ≥ 0.20.1 |
| Java | ≥ 25 |
| Fabric API | 需要 |

服务端不需要装任何东西，这是纯客户端模组。

## 已知限制

- 只支持 Fabric，不做 Forge / NeoForge
- 只支持 26.1.2 这一个客户端版本（不是「任意客户端进任意服务器」）
- 基岩版（Bedrock）连接不支持，已移除
- 极老的服务器（1.7 及更早）功能会按协议能力降级，例如没有副手、没有盾牌

## 许可与来源

GNU General Public License v3.0 or later。

本模组是开源衍生作品，协议引擎源自 [ViaVersion](https://github.com/ViaVersion/ViaVersion) 团队的项目（ViaFabricPlus / ViaVersion / ViaBackwards / ViaLegacy / ViaAprilFools），版权归原作者所有。

源码与构建脚本：<https://github.com/qwdafcrsaf/VersionSwap>

按 GPL-3.0 分发时须同时提供对应源码，详见仓库内 `NOTICE.md`。

---

# VersionSwap

**One 26.1.2 client, any server from 1.8 to 26.3.**

Your client version stays fixed. When you connect, the mod translates the protocol step by step to match whatever version the server runs — no second instance, no juggling launcher profiles.

## What it does

Minecraft requires the client and server protocol versions to match; one version off and you can't get in. VersionSwap inserts a translation layer on the client side: incoming packets are rewritten into something 26.1.2 understands, outgoing packets into something the server understands.

```
Your client 26.1.2  <->  translation layer  <->  server (1.8 / 1.16.5 / 1.20.1 / 26.3 ...)
```

Supported range:

| Server version | Notes |
|---|---|
| 1.8 - 26.3 | full protocol chain, converted step by step |
| 1.7.10 and older (Beta / Alpha / Classic) | handled by the legacy module |

> 26.1.2 -> 26.3 is the only combination tested over long sessions. Other versions use the same chain but have not been individually verified; bug reports are welcome.

## Usage

1. Drop the jar into `.minecraft/mods`
2. Launch the game
3. Multiplayer → version button in the top-right → pick the server's version, or leave it on "Auto" to match the server at join time

To override the version for a single server: **Multiplayer → Edit Server → Version**. Global settings are untouched.

## Interface

- Card-grid version picker with search, scroll wheel and responsive columns for narrow windows
- Liquid-glass styling, works with ReGlass and similar glass packs
- Per-server version override, first entry is "Auto (follow global)"
- No networking features, no telemetry, no update checker

## Requirements

| | |
|---|---|
| Minecraft | 26.1.2 (client only) |
| Fabric Loader | >= 0.20.1 |
| Java | >= 25 |
| Fabric API | required |

Nothing needs to be installed on the server — this is a client-side mod.

## Known limitations

- Fabric only, no Forge / NeoForge
- Only the 26.1.2 client is supported (this is not "any client to any server")
- Bedrock connections are not supported (removed)
- Very old servers degrade to their protocol capabilities — no offhand, no shields, etc.

## License & credits

GNU General Public License v3.0 or later.

This mod is an open-source derivative work. The protocol engine originates from the [ViaVersion](https://github.com/ViaVersion/ViaVersion) team's projects (ViaFabricPlus / ViaVersion / ViaBackwards / ViaLegacy / ViaAprilFools); copyright remains with the original authors.

Source and build scripts: <https://github.com/qwdafcrsaf/VersionSwap>

Distributing under GPL-3.0 requires making the corresponding source available — see `NOTICE.md` in the repository.
