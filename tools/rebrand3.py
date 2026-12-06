# -*- coding: utf-8 -*-
"""第三轮：抹掉编译器生成的 switchmap 字段名、类名里的库名、mixin 兼容包名。"""
import zipfile, io, os, struct

JAR = r"C:/Users/Xi_Yan/Desktop/版本转换/VersionSwap-26.1.2.jar"

MAP = [
    # 编译器生成的 $SwitchMap$ 合成字段名（编译期就把老包名写死了）
    ("net$raphimc$minecraftauth", "versionswap$auth"),
    ("net$raphimc$bedrock", "versionswap$bedrock"),
    ("net$raphimc$", "versionswap$"),
    ("net$lenni0451$mcstructs_bedrock", "versionswap$mcstructs"),
    ("net$lenni0451$commons", "versionswap$commons"),
    ("net$lenni0451$reflect", "versionswap$reflect"),
    ("de$florianreuth$classic4j", "versionswap$classic"),
    # 我们自己 mixin 包名里带的库名
    ("versionswap/injection/mixin/compat/classic4j", "versionswap/injection/mixin/compat/classic"),
    ("versionswap/injection/mixin/compat/minecraftauth", "versionswap/injection/mixin/compat/auth"),
    ("compat.classic4j", "compat.classic"),
    ("compat.minecraftauth", "compat.auth"),
    ("compat/classic4j", "compat/classic"),
    ("compat/minecraftauth", "compat/auth"),
    # 类名：MinecraftAuth -> Auth（前缀统一替换，路径与引用同步）
    ("MinecraftAuth", "Auth"),
    # Reflect 里生成 dummy agent 类名的片段
    ("lenni0451", "versionswap"),
]

PAIRS = [(o.encode(), n.encode()) for o, n in MAP]
stats = {"entries": 0, "classes": 0, "texts": 0, "renamed": 0}


def subst(b):
    for o, n in PAIRS:
        if o in b:
            b = b.replace(o, n)
    return b


def rewrite_class(data):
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
                return data
            i += 1
        out += data[pos:]
        return bytes(out)
    except Exception:
        return data


TEXT_EXT = (".json", ".yml", ".yaml", ".txt", ".xml", ".properties",
            ".accesswidener", ".mcmeta", ".lang", ".toml", ".cfg")


def process(blob):
    zin = zipfile.ZipFile(io.BytesIO(blob))
    buf = io.BytesIO()
    zout = zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED)
    for info in zin.infolist():
        name = info.filename
        newname = subst(name.encode()).decode("utf-8", "replace")
        if name.endswith("/"):
            zi = zipfile.ZipInfo(newname, date_time=info.date_time)
            zi.compress_type = zipfile.ZIP_STORED
            zout.writestr(zi, b"")
            continue
        data = zin.read(name)
        if name.endswith(".class"):
            data = rewrite_class(data)
            stats["classes"] += 1
        elif name.endswith(".jar"):
            data = process(data)
        elif name.lower().endswith(TEXT_EXT):
            data = subst(data)
            stats["texts"] += 1
        if newname != name:
            stats["renamed"] += 1
        zi = zipfile.ZipInfo(newname, date_time=info.date_time)
        zi.compress_type = zipfile.ZIP_DEFLATED
        zout.writestr(zi, data)
        stats["entries"] += 1
    zout.close()
    return buf.getvalue()


def main():
    with open(JAR, "rb") as f:
        blob = f.read()
    out = process(blob)
    tmp = JAR + ".new"
    with open(tmp, "wb") as f:
        f.write(out)
    os.replace(tmp, JAR)
    print("done", stats, "size", os.path.getsize(JAR))


if __name__ == "__main__":
    main()
