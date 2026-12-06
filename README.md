# VersionSwap

用 **Minecraft 26.1.2** 客户端连接 **26.3** 服务器的 Fabric 模组。

协议链：`26.3 → 26.2 → 26.1.2`，并补上了降级路上几个原版转换器没覆盖的坑（登录包 UUID、区块光照数据、注册表格式）。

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
3. 多人游戏 → 版本选择界面里选 `26.3`（或保持“自动”让它自己识别）

服务器可以单独指定版本：多人游戏 → 编辑服务器 → 版本。

## 功能

- 版本选择界面：卡片式网格、搜索、滚轮滚动、窄窗口自适应
- 单服务器版本覆盖（不改全局设置）
- 26.3 → 26.1.2 的登录包、区块光照、注册表（biome / trim_material）修正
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
