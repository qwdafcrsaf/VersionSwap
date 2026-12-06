# 改动说明

相对上游（ViaFabricPlus 4.5.6 / Via 5.12 系列）做了以下改动。

## 命名与结构

- 模组 id、名称、包名统一为 `versionswap`；内嵌模块改名为 `versionswap-protocol` / `versionswap-backwards` / `versionswap-legacy` / `versionswap-aprilfools` 等
- 第三方库包名同步调整：`net/raphimc/minecraftauth` → `versionswap/auth`，`net/lenni0451/*` → `versionswap/{reflect,commons,mcstructs}`，`de/florianreuth/classic4j` → `versionswap/classic`
- 版本号统一为 `1.0.0`，移除构建指纹（git hash）
- 作者信息改为「栖岩」，保留 GPL-3.0 与上游归属声明

## 功能取舍

- **移除基岩版支持**：连接流程、方块形状、液体、聊天长度等 46 个相关 mixin 删除；基岩版协议版本不再注册到版本表，所有界面均不出现
- 移除联网功能：更新检查、模组列表拉取、GitHub 跳转
- 移除 Bedrock Realms、ClassiCube、BetaCraft 等入口（ClassiCube / BetaCraft 界面代码保留但不再暴露）

## 界面

- 版本选择界面重写：卡片网格、搜索框、自绘顶部栏、窄窗口自动换列，适配 ReGlass 液态玻璃
- 单服务器版本选择重写：与主界面同风格，首卡为「自动（跟随全局）」
- 设置界面重写：复用原有设置项，改为自绘遮罩 + 标题栏

## 26.3 兼容修复

| 问题 | 处理 |
|---|---|
| CONFIG 阶段包 ID 整体后移（26.3 新增 `POST_EFFECTS`） | 在 `Protocol26_3To26_2.registerPackets` 注入 10 条 ID 映射 |
| `SHOW_DIALOG`（id 143）26.1 不存在 | 反射调用 `replaceClientbound` 丢弃该包 |
| biome 的 `visual/ambient_particles` 变成 `{argument, modifier}` 包装 | `MixinBackwardsRegistryRewriter` 解包 |
| `trim_material` 字段改名 | 保留 `palette_id` 交给协议层转换，缺失时用 `asset_name` 反推兜底 |
| `light_update` 在 bundle 内长度错位导致断线 | `MixinLightDiag` 校验失败时原地改写为合法空光照包 |
| 登录包 UUID 可选字段解析异常 | `Protocol26_2To26_1` 中读取失败返回 null |
| 注册表同步时同一 key 注册两次（如 `minecraft:badlands`）导致断线 | `MixinMappedRegistry` 在注册前查重，已绑定值的重复项跳过 |

## 已知问题

- 不支持基岩版服务器
- 仅验证过 26.1.2 → 26.3 这一条链路
