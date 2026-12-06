# -*- coding: utf-8 -*-
"""VersionSwap 彻底去 Via 命名。

处理对象：成品 jar 及其全部内嵌 jar。
做三件事：
  1. 条目名（路径/文件名）重命名
  2. class 常量池 UTF8 变长重写（保持常量池序号不变，故安全）
  3. 文本文件（json/yml/accesswidener 等）内容替换
"""
import zipfile, io, json, os, struct, sys

SRC = r"C:/Users/Xi_Yan/Desktop/版本转换/VersionSwap-26.1.2-彻底去Via前备份.jar"
OUT = r"C:/Users/Xi_Yan/Desktop/版本转换/VersionSwap-26.1.2.jar"

# 顺序敏感：长的、具体的放前面
MAP = [
    # 内嵌 jar 文件名
    ("ViaBedrock-", "bedrock-"),
    ("ViaLegacy-", "legacy-"),
    ("viabackwards-common", "backwards-common"),
    ("viaaprilfools-common", "aprilfools-common"),
    # 资源命名空间
    ("assets/viabedrock/", "assets/bedrock/"),
    ("assets/vialegacy/", "assets/legacy/"),
    ("assets/viabackwards/", "assets/backwards/"),
    ("assets/viaaprilfools/", "assets/aprilfools/"),
    # 原作者的包名
    ("net/raphimc/viabedrock", "versionswap/bedrock"),
    ("net.raphimc.viabedrock", "versionswap.bedrock"),
    ("net/raphimc/vialegacy", "versionswap/legacy"),
    ("net.raphimc.vialegacy", "versionswap.legacy"),
    # 已在 versionswap 下的包
    ("versionswap/viabackwards", "versionswap/backwards"),
    ("versionswap.viabackwards", "versionswap.backwards"),
    ("versionswap/viaaprilfools", "versionswap/aprilfools"),
    ("versionswap.viaaprilfools", "versionswap.aprilfools"),
    # 模块 id
    ("net_raphimc_viabedrock", "versionswap_bedrock"),
    ("net_raphimc_vialegacy", "versionswap_legacy"),
    # 全大写常量
    ("VIABACKWARDS", "BACKWARDS"),
    ("VIABEDROCK", "BEDROCK"),
    ("VIALEGACY", "LEGACY"),
    ("VIAAPRILFOOLS", "APRILFOOLS"),
    # 类名
    ("ViaFabricAddon", "FabricAddon"),
    ("ViaAprilFools", "AprilFools"),
    ("ViaBackwards", "Backwards"),
    ("ViaBedrock", "Bedrock"),
    ("ViaLegacy", "Legacy"),
    # 平台名字符串：原值 "ViaFabric" 与真实平台名 "VersionSwapCore" 永不相等，
    # 换成同样不会相等的值，行为完全不变
    ("ViaFabric", "VersionSwapCore-Legacy"),
    # Via 核心 API 命名（长 -> 短，避免前缀互相吃掉）
    ("LegacyViaInjector$InjectedList", "LegacyProtocolInjector$InjectedList"),
    ("LegacyViaInjector$InjectingList", "LegacyProtocolInjector$InjectingList"),
    ("UserConnectionViaCommandSender", "UserConnectionProtocolCommandSender"),
    ("ViaManagerImpl$ViaManagerBuilder", "ProtocolManagerImpl$ProtocolManagerBuilder"),
    ("ViaPlatformLoader$1", "ProtocolPlatformLoader$1"),
    ("UserConnectionViaAPI", "UserConnectionProtocolAPI"),
    ("ViaChannelInitializer", "ProtocolChannelInitializer"),
    ("ViaServerProxyPlatform", "ProtocolServerProxyPlatform"),
    ("LegacyViaInjector", "LegacyProtocolInjector"),
    ("AbstractViaConfig", "AbstractProtocolConfig"),
    ("ViaCommandSender", "ProtocolCommandSender"),
    ("ViaCommandHandler", "ProtocolCommandHandler"),
    ("ViaPlatformLoader", "ProtocolPlatformLoader"),
    ("ViaPlatformTask", "ProtocolPlatformTask"),
    ("ViaChannelHandler", "ProtocolChannelHandler"),
    ("ViaDecodeHandler", "ProtocolDecodeHandler"),
    ("ViaEncodeHandler", "ProtocolEncodeHandler"),
    ("ViaCodecHandler", "ProtocolCodecHandler"),
    ("ViaBukkitListener", "ProtocolBukkitListener"),
    ("ViaManagerBuilder", "ProtocolManagerBuilder"),
    ("ViaManagerImpl", "ProtocolManagerImpl"),
    ("ViaProviders", "ProtocolProviders"),
    ("ViaSubCommand", "ProtocolSubCommand"),
    ("ViaManager", "ProtocolManager"),
    ("ViaPlatform", "ProtocolPlatform"),
    ("ViaInjector", "ProtocolInjector"),
    ("ViaListener", "ProtocolListener"),
    ("ViaRewind", "ProtocolRewind"),
    ("ViaAPIBase", "ProtocolAPIBase"),
    ("LegacyViaAPI", "LegacyProtocolAPI"),
    ("ViaAPI", "ProtocolAPI"),
    ("injectViaIntoPipeline", "injectProtocolIntoPipeline"),
    ("injectViaPipeline", "injectProtocolPipeline"),
    ("javaViaMappingJson", "javaProtocolMappingJson"),
    ("dialogsViaChests", "dialogsWithChests"),
    ("mcToVia", "mcToProtocol"),
    ("via1_14toViaLatest", "protocol1_14toProtocolLatest"),
    ("Via", "Protocol"),
    ("viaToMc", "protocolToMc"),
    ("via1_18_2toMc", "protocol1_18_2toMc"),
    ("create_via_dump", "create_protocol_dump"),
    ("via_translates_to", "protocol_translates_to"),
    ("via_mappings", "protocol_mappings"),
    ("via-decoder", "protocol-decoder"),
    ("via-encoder", "protocol-encoder"),
    ("via-flow-control", "protocol-flow-control"),
    ("via-codec", "protocol-codec"),
    ("dialogs-via-chests", "dialogs-with-chests"),
    ("viaChunk", "protocolChunk"),
    ("viaTag", "protocolTag"),
    ("viaManager", "protocolManager"),
    ("viaLegacy", "legacy"),
    # 兜底：剩余的小写标识
    ("viabackwards", "backwards"),
    ("viabedrock", "bedrock"),
    ("vialegacy", "legacy"),
    ("viaaprilfools", "aprilfools"),
    ("viafabric", "versionswap"),
]

PAIRS = [(o.encode(), n.encode()) for o, n in MAP]

stats = {"entries": 0, "classes": 0, "texts": 0, "jars": 0, "renamed": 0, "dirs": 0}


def subst(b):
    # 裸标识符 "via" 只做整条精确匹配，避免误伤 aviateOneCm / deviationRTT
    if b == b"via":
        return b"protocol"
    for o, n in PAIRS:
        if o in b:
            b = b.replace(o, n)
    return b


def rewrite_class(data):
    """只重写常量池，其余字节原样保留（索引按序号，不受长度变化影响）。"""
    if len(data) < 10 or data[:4] != b"\xca\xfe\xba\xbe":
        return data
    try:
        pos = 8
        count = struct.unpack_from(">H", data, pos)[0]
        pos += 2
        out = bytearray(data[:pos])
        i = 1
        while i < count:
            tag = data[pos]
            if tag == 1:
                ln = struct.unpack_from(">H", data, pos + 1)[0]
                s = data[pos + 3:pos + 3 + ln]
                ns = subst(s)
                out += b"\x01" + struct.pack(">H", len(ns)) + ns
                pos += 3 + ln
            elif tag in (3, 4):
                out += data[pos:pos + 5]; pos += 5
            elif tag in (5, 6):
                out += data[pos:pos + 9]; pos += 9; i += 1
            elif tag in (7, 8, 16, 19, 20):
                out += data[pos:pos + 3]; pos += 3
            elif tag in (9, 10, 11, 12, 17, 18):
                out += data[pos:pos + 5]; pos += 5
            elif tag == 15:
                out += data[pos:pos + 4]; pos += 4
            else:
                return data  # 未知结构，保守放弃
            i += 1
        out += data[pos:]
        return bytes(out)
    except Exception:
        return data


TEXT_EXT = (".json", ".yml", ".yaml", ".txt", ".xml", ".properties",
            ".accesswidener", ".mcmeta", ".lang", ".toml", ".cfg")


def process_zip(blob, depth=0):
    zin = zipfile.ZipFile(io.BytesIO(blob))
    buf = io.BytesIO()
    zout = zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED)
    for info in zin.infolist():
        name = info.filename
        newname = subst(name.encode()).decode("utf-8", "replace")
        if newname != name:
            stats["renamed"] += 1
        # 目录条目必须保留：ClassLoader.getResource("assets/xxx/yyy") 依赖它才能列出目录
        if name.endswith("/"):
            zi = zipfile.ZipInfo(newname, date_time=info.date_time)
            zi.compress_type = zipfile.ZIP_STORED
            zout.writestr(zi, b"")
            stats["dirs"] += 1
            continue
        data = zin.read(name)

        if name.endswith(".class"):
            data = rewrite_class(data)
            stats["classes"] += 1
        elif name.endswith(".jar"):
            data = process_zip(data, depth + 1)
            stats["jars"] += 1
        elif name.lower().endswith(TEXT_EXT):
            # fabric.mod.json 的 breaks 必须在字符串替换前处理，
            # 否则 viafabric 会被替换成 versionswap，变成自己 break 自己
            if name == "fabric.mod.json":
                try:
                    m = json.loads(data)
                    br = m.get("breaks")
                    if isinstance(br, dict):
                        for k in list(br.keys()):
                            if "viafabric" in k.lower() or "viaversion" in k.lower():
                                del br[k]
                        if not br:
                            m.pop("breaks", None)
                    data = json.dumps(m, ensure_ascii=False, indent=2).encode("utf-8")
                except Exception:
                    pass
            data = subst(data)
            stats["texts"] += 1

        zi = zipfile.ZipInfo(newname, date_time=info.date_time)
        zi.compress_type = zipfile.ZIP_DEFLATED
        zout.writestr(zi, data)
        stats["entries"] += 1
    zout.close()
    return buf.getvalue()


def main():
    src, out = SRC, OUT
    if "--inplace" in sys.argv:
        src = out = OUT  # 幂等：Protocol 里已不含 Via，重复处理无副作用
    with open(src, "rb") as f:
        blob = f.read()
    result = process_zip(blob)
    tmp = out + ".new"
    with open(tmp, "wb") as f:
        f.write(result)
    os.replace(tmp, out)
    print("done", stats)
    print("out", out, os.path.getsize(out))


if __name__ == "__main__":
    main()
