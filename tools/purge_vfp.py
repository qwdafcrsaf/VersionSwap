# -*- coding: utf-8 -*-
"""把 VersionSwap jar 里所有 ViaFabricPlus 痕迹彻底换成 VersionSwap 自有命名。

从「改名前备份」(原始 VFP 4.5.6 + vfppatch) 重建：
  - class 常量池里所有 UTF8 字符串做前缀/字面替换（长度可变，重建常量池）
  - 资源/配置文本做同样的字节替换
  - 嵌套 jar 递归处理
  - zip 条目路径重命名
  - 外层/内层 fabric.mod.json 定制：去掉原作者署名、contact、contributors
"""
import zipfile, io, json, os, struct, re

SRC = r"C:/Users/Xi_Yan/Desktop/版本转换/VersionSwap-26.1.2-改名前备份.jar"
OUT = r"C:/Users/Xi_Yan/Desktop/版本转换/VersionSwap-26.1.2.jar"
BUILD = r"C:/Users/Xi_Yan/AppData/Local/Temp/csl/build"

# 顺序敏感：先长后短，避免级联误替换
REPL = [
    # --- ViaFabricPlus 痕迹 ---
    (b"com/viaversion/viafabricplus", b"versionswap"),
    (b"com.viaversion.viafabricplus", b"versionswap"),
    (b"ViaFabricPlus", b"VersionSwapCore"),
    (b"viafabricplus", b"versionswap"),
    (b"vfppatch", b"versionswap"),
    (b"VFP", b"VersionSwap"),
    (b"vfp:", b"versionswap:"),
    (b"vfp", b"versionswap"),
    # --- ViaVersion 痕迹：具体包名 -> 通用组织前缀 -> 独立字面 ---
    (b"com/viaversion/viaversion", b"versionswap/protocol"),
    (b"com.viaversion.viaversion", b"versionswap.protocol"),
    (b"com_viaversion_viaversion", b"versionswap_protocol"),
    (b"com/viaversion", b"versionswap"),
    (b"com.viaversion", b"versionswap"),
    (b"com_viaversion", b"versionswap"),
    (b"ViaVersion", b"VersionSwap"),
    (b"VIAVERSION", b"VERSIONSWAP"),
    (b"viaversion", b"protocol"),
]

# 文件名特判：避免 viafabricplus.mixins.json 与 vfppatch.mixins.json 撞同一个名字
SPECIAL_NAMES = {
    "viafabricplus.mixins.json": "versionswap-core.mixins.json",
    "viafabricplus.accesswidener": "versionswap.accesswidener",
    "LICENSE_viafabricplus": "LICENSE_versionswap",
}

TEXT_EXT = {".json", ".mf", ".accesswidener", ".txt", ".properties", ".cfg", ".toml", ".lang"}
BINARY_EXT = {".png", ".jpg", ".jpeg", ".ogg", ".wav", ".nbt", ".zip"}

OVERRIDE = {
    "versionswap/VersionSwap.class": os.path.join(BUILD, "out2/versionswap/VersionSwap.class"),
    "versionswap/mixin/MixinProtocol26_2To26_1.class": os.path.join(BUILD, "out2/versionswap/mixin/MixinProtocol26_2To26_1.class"),
    "versionswap/mixin/MixinChunkDiag.class": os.path.join(BUILD, "out2/versionswap/mixin/MixinChunkDiag.class"),
}


def repl_bytes(b: bytes) -> bytes:
    for a, c in REPL:
        b = b.replace(a, c)
    # 兜底：任何大小写变体都不残留（Viaversion / VIAVERSION / viaVersion ...）
    b = re.sub(rb"(?i)viaversion", b"versionswap", b)
    b = re.sub(rb"(?i)viafabricplus", b"versionswap", b)
    return b


def rename(name: str) -> str:
    if name in SPECIAL_NAMES:
        return SPECIAL_NAMES[name]
    return repl_bytes(name.encode("utf-8")).decode("utf-8")


CP_SIZES = {
    7: 3, 8: 3, 16: 3, 19: 3, 20: 3,
    15: 4,
    3: 5, 4: 5, 9: 5, 10: 5, 11: 5, 12: 5, 17: 5, 18: 5,
    5: 9, 6: 9,
}


def rewrite_class(data: bytes) -> bytes:
    """重建常量池，只替换 UTF8 项内容；常量池之后的字节原样保留。"""
    assert data[:4] == b"\xca\xfe\xba\xbe", "not a class"
    count = struct.unpack(">H", data[8:10])[0]
    out = bytearray(data[:10])
    i, idx, changed = 10, 1, 0
    while idx < count:
        tag = data[i]
        if tag == 1:
            ln = struct.unpack(">H", data[i + 1:i + 3])[0]
            val = data[i + 3:i + 3 + ln]
            new = repl_bytes(val)
            if new != val:
                changed += 1
            out += b"\x01" + struct.pack(">H", len(new)) + new
            i += 3 + ln
        else:
            sz = CP_SIZES.get(tag)
            if sz is None:
                raise ValueError("bad cp tag %d at %d" % (tag, i))
            out += data[i:i + sz]
            i += sz
            if tag in (5, 6):
                idx += 1
        idx += 1
    out += data[i:]
    return bytes(out), changed


def verify_class(data: bytes) -> bool:
    """重写后再解析一遍常量池，确保没写坏。"""
    count = struct.unpack(">H", data[8:10])[0]
    i, idx = 10, 1
    while idx < count:
        tag = data[i]
        if tag == 1:
            ln = struct.unpack(">H", data[i + 1:i + 3])[0]
            i += 3 + ln
        else:
            i += CP_SIZES[tag]
            if tag in (5, 6):
                idx += 1
        idx += 1
    return idx == count


def tidy_mod_json(data: bytes, outer: bool) -> bytes:
    # 先做字面替换（内层 id / depends / mixins 名都要跟着改），再定制
    m = json.loads(repl_bytes(data).decode("utf-8"))
    m.pop("authors", None)
    m.pop("contributors", None)
    m.pop("contact", None)
    m.pop("custom", None)
    m["authors"] = [{"name": "栖岩"}]
    m["license"] = "GPL-v3"
    if outer:
        # 启动时会 getCustomValue(...).getAsString()，缺了会 NPE；键名已被全局替换
        m["custom"] = {"versionswap:implVersion": "git-versionswap-4.5.6:21007446"}
        m["id"] = "versionswap"
        m["version"] = "4.5.6+versionswap"
        m["name"] = "VersionSwap"
        m["description"] = "用 26.1.2 客户端连上 26.3 服务器。协议链 26.3 -> 26.2 -> 26.1.2，并修复降级路上的登录包 UUID 与区块光照数据。"
        m["icon"] = "assets/versionswap/icon.png"
        m["environment"] = "client"
        m["entrypoints"] = {
            "main": ["versionswap.VersionSwap"],
            "modmenu": ["versionswap.util.ModMenuScreenFactory"],
        }
        m["mixins"] = ["versionswap-core.mixins.json", "versionswap.mixins.json"]
        m["accessWidener"] = "versionswap.accesswidener"
        m["provides"] = ["versionswap-protocol", "versionswap-backwards"]
        m["jars"] = [{"file": rename(j["file"])} for j in m.get("jars", [])]
    return json.dumps(m, ensure_ascii=False, indent=2).encode("utf-8")


stats = {"class": 0, "class_changed": 0, "text": 0, "inner_jar": 0, "renamed": 0}


def process_entry(name: str, data: bytes, outer: bool) -> bytes:
    low = name.lower()
    ext = os.path.splitext(name)[1].lower()
    if name.endswith("/"):
        return b""
    if name == "fabric.mod.json":
        return tidy_mod_json(data, outer)
    if ext == ".class":
        new, ch = rewrite_class(data)
        if not verify_class(new):
            raise ValueError("class 常量池校验失败: " + name)
        stats["class"] += 1
        stats["class_changed"] += (1 if ch else 0)
        return new
    if ext == ".jar":
        stats["inner_jar"] += 1
        return process_zip(data, False)
    if ext in BINARY_EXT:
        return data
    if ext in TEXT_EXT or ext == "" or ext == ".mixins":
        stats["text"] += 1
        return repl_bytes(data)
    # 其它未知类型：安全起见做文本替换（ASCII 片段，命中概率低）
    stats["text"] += 1
    return repl_bytes(data)


def process_zip(blob: bytes, outer: bool) -> bytes:
    zin = zipfile.ZipFile(io.BytesIO(blob))
    buf = io.BytesIO()
    zout = zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED)
    seen_dirs = set()
    for info in zin.infolist():
        old = info.filename
        new = rename(old)
        if new != old:
            stats["renamed"] += 1
        if new.endswith("/"):
            if new in seen_dirs:
                continue
            seen_dirs.add(new)
            zi = zipfile.ZipInfo(new, date_time=info.date_time)
            zi.compress_type = zipfile.ZIP_DEFLATED
            zout.writestr(zi, b"")
            continue
        data = process_entry(new, zin.read(old), outer)
        zi = zipfile.ZipInfo(new, date_time=info.date_time)
        zi.compress_type = zipfile.ZIP_DEFLATED
        zout.writestr(zi, data)
    zout.close()
    zin.close()
    return buf.getvalue()


with open(SRC, "rb") as f:
    base = f.read()
result = process_zip(base, True)

def override_data(n):
    with open(OVERRIDE[n], "rb") as f:
        raw = f.read()
    if raw[:4] == b"\xca\xfe\xba\xbe":
        new, _ = rewrite_class(raw)
        if not verify_class(new):
            raise ValueError("override class 常量池校验失败: " + n)
        return new
    return raw


# 用 class 69 的自有类覆盖（备份里 vfppatch 是 class 65），并加入入口类
z = zipfile.ZipFile(io.BytesIO(result))
buf = io.BytesIO()
zout = zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED)
for info in z.infolist():
    n = info.filename
    data = override_data(n) if n in OVERRIDE else z.read(n)
    zi = zipfile.ZipInfo(n, date_time=info.date_time)
    zi.compress_type = zipfile.ZIP_DEFLATED
    zout.writestr(zi, data)
for d in ("versionswap/", "versionswap/mixin/"):
    if d not in z.namelist():
        zi = zipfile.ZipInfo(d, date_time=(2026, 12, 5, 17, 40, 0))
        zi.compress_type = zipfile.ZIP_DEFLATED
        zout.writestr(zi, b"")
for n in OVERRIDE:
    if n not in z.namelist():
        data = override_data(n)
        zi = zipfile.ZipInfo(n, date_time=(2026, 12, 5, 17, 40, 0))
        zi.compress_type = zipfile.ZIP_DEFLATED
        zout.writestr(zi, data)
zout.close()
z.close()

tmp = OUT + ".new"
with open(tmp, "wb") as f:
    f.write(buf.getvalue())
os.replace(tmp, OUT)

print("统计:", stats)
print("输出:", OUT, os.path.getsize(OUT), "bytes")

chk = zipfile.ZipFile(OUT)
print("完整性:", chk.testzip(), "| 条目数:", len(chk.namelist()))
m = json.loads(chk.read("fabric.mod.json").decode("utf-8"))
print("id:", m["id"], "| ver:", m["version"], "| authors:", m["authors"])
print("mixins:", m["mixins"], "| provides:", m["provides"], "| icon:", m["icon"])
print("entrypoints:", m["entrypoints"])
# 大小写不敏感 + 递归（只看条目名、class 常量池明文、文本资源；跳过二进制）
BAD = (b"viaversion", b"viafabricplus", b"vfppatch", b"vfp")
TEXT_OK_EXT = {".json", ".txt", ".mf", ".accesswidener", ".properties", ".cfg", ".toml", ".lang", ""}


def bad_hit(b: bytes) -> bool:
    low = b.lower()
    return any(p in low for p in BAD)


def cp_utf8(data):
    count = struct.unpack(">H", data[8:10])[0]
    i, idx, out = 10, 1, []
    while idx < count:
        tag = data[i]
        if tag == 1:
            ln = struct.unpack(">H", data[i + 1:i + 3])[0]
            out.append(data[i + 3:i + 3 + ln])
            i += 3 + ln
        else:
            i += CP_SIZES[tag]
            if tag in (5, 6):
                idx += 1
        idx += 1
    return out


bad = []


def scan_residual(blob, label):
    zz = zipfile.ZipFile(io.BytesIO(blob))
    for n in zz.namelist():
        full = label + "/" + n
        if bad_hit(n.encode("utf-8")):
            bad.append((full, "NAME"))
        if n.endswith("/"):
            continue
        d = zz.read(n)
        ext = os.path.splitext(n)[1].lower()
        if n.endswith(".class"):
            if any(bad_hit(s) for s in cp_utf8(d)):
                bad.append((full, "UTF8"))
        elif n.endswith(".jar"):
            scan_residual(d, full)
        elif ext in TEXT_OK_EXT and bad_hit(d):
            bad.append((full, "DATA"))


scan_residual(open(OUT, "rb").read(), "ROOT")
print("递归残留命中数:", len(bad))
for x in bad[:20]:
    print("  ", x)
