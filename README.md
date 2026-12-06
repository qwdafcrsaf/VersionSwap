# VersionSwap

用 **Minecraft 26.1.2** 客户端连接 **1.8 ~ 26.3 全版本**服务器的 Fabric 模组。

客户端固定 26.1.2，连服务器时按对方版本自动转换协议，也可以手动指定。完整协议链覆盖 `1.8 → … → 26.1 → 26.2 → 26.3`；1.7.10 及更早（含 Beta / Alpha / Classic）由 legacy 模块处理。

降级方向（服务器比客户端新）补上了原版转换器没覆盖的几处：登录包 UUID、区块光照数据、注册表格式（biome / trim_material）。

## 支持的服务器版本

| 服务器版本 | 说明 |
|---|---|
| 1.8 – 26.3 | 完整协议链，逐级转换 |
| 1.7.10 及更早（Beta / Alpha / Classic） | 由 legacy 模块处理 |

26.1.2 → 26.3 已实测长期在线；其余版本走同一套转换链，未逐一实测。

## 环境

| 项目 | 版本 |
|---|---|
| Minecraft | 26.1.2 |
| Fabric Loader | ≥ 0.20.1 |
| Java | ≥ 25 |
| Fabric API | 需要 |

## 安装

1. 把 `dist/VersionSwap-26.1.2.jar` 放进 `.minecraft/mods`
2. 启动游戏
3. 多人游戏 → 版本选择界面里选服务器对应的版本（或保持“自动”让它自己识别）

服务器可以单独指定版本：多人游戏 → 编辑服务器 → 版本。

## 功能

- **1.8 ~ 26.3 全版本互转**：一个 26.1.2 客户端进任意版本的服务器；1.7.10 及更早走 legacy
- 版本选择界面：卡片式网格、搜索、滚轮滚动、窄窗口自适应
- 单服务器版本覆盖（不改全局设置）
- 新版服务器（26.3）降级时的登录包、区块光照、注册表（biome / trim_material）修正
- 无联网功能、无遥测、无自动更新检查

## 目录

```
dist/                        成品 jar
src/main/java/versionswap/   本仓库自己写的代码（界面 + 三个 mixin）
tools/                       构建与改造脚本（Python / Java）
LICENSE                      GPL-3.0
NOTICE.md                    上游归属声明
```

## 关于源码

**这个仓库不是从源码编译出来的。** 成品是在上游模组的编译产物上做字节码改造 + 注入自写类得到的，`tools/` 里是全部改造脚本，`src/` 是本仓库新增的 Java 代码。

因此“对应源码”由两部分组成：

1. 上游 [ViaFabricPlus](https://github.com/ViaVersion/ViaFabricPlus) 及其依赖（ViaVersion / ViaBackwards / ViaLegacy / ViaAprilFools）的源码，遵循 GPL-3.0；
2. 本仓库 `tools/` + `src/` 中的改造脚本与新增代码。

按 GPL-3.0 分发本模组时，上述两部分需一并提供。

## 许可

GNU General Public License v3.0 or later，见 [LICENSE](LICENSE)。

本模组是衍生作品，协议引擎源自 ViaVersion 团队的开源项目，版权归原作者所有，详见 [NOTICE.md](NOTICE.md)。

---

# VersionSwap (English)

A Fabric mod that lets a **Minecraft 26.1.2** client join servers running **any version from 1.8 to 26.3**.

The client stays on 26.1.2; the mod translates the protocol to match the server, automatically or by manual selection. The full chain covers `1.8 → … → 26.1 → 26.2 → 26.3`; 1.7.10 and older (including Beta / Alpha / Classic) are handled by the legacy module.

The downgrade direction (server newer than client) fixes several gaps the upstream converters don't cover: login packet UUIDs, chunk light data, and registry formats (biome / trim_material).

## Supported server versions

| Server version | Notes |
|---|---|
| 1.8 – 26.3 | full protocol chain, converted step by step |
| 1.7.10 and older (Beta / Alpha / Classic) | handled by the legacy module |

26.1.2 → 26.3 has been tested over long sessions; other versions use the same chain but have not been individually verified.

## Requirements

| | |
|---|---|
| Minecraft | 26.1.2 |
| Fabric Loader | >= 0.20.1 |
| Java | >= 25 |
| Fabric API | required |

## Installation

1. Drop `dist/VersionSwap-26.1.2.jar` into `.minecraft/mods`
2. Launch the game
3. Multiplayer → pick the server's version in the version picker (or leave it on "Auto")

Per-server override: Multiplayer → Edit Server → Version.

## Features

- **1.8 – 26.3 interoperability**: one 26.1.2 client, any server version; 1.7.10 and older via legacy
- Version picker: card grid, search, scroll wheel, responsive layout for narrow windows
- Per-server version override (global setting untouched)
- Fixes for joining newer servers (26.3): login packet, chunk light data, registry formats (biome / trim_material)
- No networking features, no telemetry, no update checker

## Layout

```
dist/                        built jar
src/main/java/versionswap/   code written for this repo (UI + three mixins)
tools/                       build and transformation scripts (Python / Java)
LICENSE                      GPL-3.0
NOTICE.md                    upstream attribution
```

## About the source

**This repository is not built from source.** The jar is produced by transforming the bytecode of the upstream artifacts and injecting hand-written classes. `tools/` holds every transformation script; `src/` holds the Java code added by this repo.

The "corresponding source" therefore consists of two parts:

1. the source of upstream [ViaFabricPlus](https://github.com/ViaVersion/ViaFabricPlus) and its dependencies (ViaVersion / ViaBackwards / ViaLegacy / ViaAprilFools), under GPL-3.0;
2. the transformation scripts and new code in `tools/` and `src/` of this repo.

Both must be provided when distributing this mod under GPL-3.0.

## License

GNU General Public License v3.0 or later, see [LICENSE](LICENSE).

This mod is a derivative work. The protocol engine originates from the ViaVersion team's open-source projects; copyright remains with the original authors. See [NOTICE.md](NOTICE.md).
