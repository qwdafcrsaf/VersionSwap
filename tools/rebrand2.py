# -*- coding: utf-8 -*-
"""VersionSwap 二次去品牌：抹掉第三方库作者痕迹、模块版本号、构建指纹。

处理对象：成品 jar 及全部内嵌 jar。
  1) 包名 net/raphimc/minecraftauth、net/lenni0451/*、de/florianreuth/classic4j -> versionswap/*
  2) 内嵌 mod id / 版本号 / 名字统一成 VersionSwap 家族
  3) 内嵌 jar 文件名重命名，父 jar 的 jars 列表同步
  4) class 常量池 UTF8 变长重写 + 文本文件替换（含 git 构建指纹）
"""
import zipfile, io, json, os, struct, sys

SRC = r"C:/Users/Xi_Yan/Desktop/版本转换/VersionSwap-26.1.2.jar"
OUT = r"C:/Users/Xi_Yan/Desktop/版本转换/VersionSwap-26.1.2.jar"

# 全局替换（顺序敏感，长串在前）
GLOBAL = [
    # 包名（内部形式）
    ("net/raphimc/minecraftauth", "versionswap/auth"),
    ("net/lenni0451/mcstructs_bedrock", "versionswap/mcstructs"),
    ("net/lenni0451/reflect", "versionswap/reflect"),
    ("net/lenni0451/commons", "versionswap/commons"),
    ("de/florianreuth/classic4j", "versionswap/classic"),
    # 点号形式（字符串常量里可能出现）
    ("net.raphimc.minecraftauth", "versionswap.auth"),
    ("net.lenni0451.mcstructs_bedrock", "versionswap.mcstructs"),
    ("net.lenni0451.reflect", "versionswap.reflect"),
    ("net.lenni0451.commons", "versionswap.commons"),
    ("de.florianreuth.classic4j", "versionswap.classic"),
    # mod id
    ("net_raphimc_minecraftauth", "versionswap-auth"),
    ("de_florianreuth_classic4j", "versionswap-classic"),
    ("net_lenni0451_reflect", "versionswap-reflect"),
    ("net_lenni0451_mcstructs-bedrock_", "versionswap-"),
    ("net_lenni0451_commons_", "versionswap-"),
    ("com_github_oryxel1_cubeconverter", "versionswap-cubeconverter"),
    ("versionswap_mcstructs_registry", "versionswap-registry"),
    ("versionswap_mcstructs_dialog", "versionswap-dialog"),
    ("versionswap_backwards-common", "versionswap-backwards"),
    ("versionswap_protocol-common", "versionswap-protocol"),
    ("versionswap_aprilfools-common", "versionswap-aprilfools"),
    ("versionswap_bedrock", "versionswap-bedrock"),
    ("versionswap_legacy", "versionswap-legacy"),
    # 主 mod 版本号
    ("4.5.6+versionswap", "1.0.0"),
]

# 内嵌 jar 文件名重命名
JAR_RENAME = {
    "CubeConverter-abecffaaea.jar": "versionswap-cubeconverter-1.0.0.jar",
    "MinecraftAuth-5.0.1.jar": "versionswap-auth-1.0.0.jar",
    "Reflect-1.6.3.jar": "versionswap-reflect-1.0.0.jar",
    "bedrock-0.0.29-SNAPSHOT.jar": "versionswap-bedrock-1.0.0.jar",
    "legacy-3.1.0-SNAPSHOT.jar": "versionswap-legacy-1.0.0.jar",
    "classic4j-2.3.0.jar": "versionswap-classic-1.0.0.jar",
    "dialog-5-3.2.2-20251210.004302-1.jar": "versionswap-dialog-1.0.0.jar",
    "gson-1.9.2.jar": "versionswap-gson-1.0.0.jar",
    "httpclient-1.9.2.jar": "versionswap-httpclient-1.0.0.jar",
    "unchecked-1.9.2.jar": "versionswap-unchecked-1.0.0.jar",
    "text-2.0.1.jar": "versionswap-text-1.0.0.jar",
    "forms-2.0.1.jar": "versionswap-forms-1.0.0.jar",
    "registry-5-3.2.2-SNAPSHOT.jar": "versionswap-registry-1.0.0.jar",
    "aprilfools-common-4.2.3-SNAPSHOT.jar": "versionswap-aprilfools-1.0.0.jar",
    "backwards-common-5.12.0-SNAPSHOT.jar": "versionswap-backwards-1.0.0.jar",
    "protocol-common-5.12.0-SNAPSHOT.jar": "versionswap-protocol-1.0.0.jar",
    "versionswap-api-4.5.6.jar": "versionswap-api-1.0.0.jar",
    "versionswap-visuals-4.5.6.jar": "versionswap-visuals-1.0.0.jar",
}

# 内嵌 mod 显示名
NAME_MAP = {
    "MinecraftAuth": "VersionSwap Auth",
    "classic4j": "VersionSwap Classic",
    "Bedrock": "VersionSwap Bedrock",
    "Legacy": "VersionSwap Legacy",
    "backwards-common": "VersionSwap Backwards",
    "protocol-common": "VersionSwap Protocol",
    "aprilfools-common": "VersionSwap AprilFools",
}

# 每个内嵌 jar 内部额外的版本字面量替换（长串在前）
EXTRA = {
    "MinecraftAuth-5.0.1.jar": [("5.0.1", "1.0.0")],
    "bedrock-0.0.29-SNAPSHOT.jar": [("0.0.29-SNAPSHOT", "1.0.0"), ("0.0.29", "1.0.0")],
    "legacy-3.1.0-SNAPSHOT.jar": [("3.1.1-SNAPSHOT", "1.0.0"), ("3.1.1", "1.0.0")],
    "aprilfools-common-4.2.3-SNAPSHOT.jar": [("4.2.4-SNAPSHOT", "1.0.0"), ("4.2.4", "1.0.0")],
    "backwards-common-5.12.0-SNAPSHOT.jar": [("5.12.4-SNAPSHOT", "1.0.0"), ("5.12.4", "1.0.0")],
    "protocol-common-5.12.0-SNAPSHOT.jar": [("5.12.4-SNAPSHOT", "1.0.0"), ("5.12.4", "1.0.0")],
    "versionswap-api-4.5.6.jar": [("4.5.6", "1.0.0")],
    "versionswap-visuals-4.5.6.jar": [("4.5.6", "1.0.0")],
    "CubeConverter-abecffaaea.jar": [("abecffaaea", "1.0.0")],
    "Reflect-1.6.3.jar": [("1.6.3", "1.0.0")],
    "gson-1.9.2.jar": [("1.9.2", "1.0.0")],
    "httpclient-1.9.2.jar": [("1.9.2", "1.0.0")],
    "unchecked-1.9.2.jar": [("1.9.2", "1.0.0")],
    "text-2.0.1.jar": [("2.0.1", "1.0.0")],
    "forms-2.0.1.jar": [("2.0.1", "1.0.0")],
    "classic4j-2.3.0.jar": [("2.3.0", "1.0.0")],
    "registry-5-3.2.2-SNAPSHOT.jar": [("5-3.2.2-SNAPSHOT", "1.0.0")],
    "dialog-5-3.2.2-20251210.004302-1.jar": [("5-3.2.2-20251210.004302-1", "1.0.0")],
}

TEXT_EXT = (".json", ".yml", ".yaml", ".txt", ".xml", ".properties",
            ".accesswidener", ".mcmeta", ".lang", ".toml", ".cfg", ".mf")

stats = {"entries": 0, "classes": 0, "texts": 0, "jars": 0, "renamed": 0}


def make_subst(extras):
    pairs = [(o.encode(), n.encode()) for o, n in extras]
    gpairs = [(o.encode(), n.encode()) for o, n in GLOBAL]

    def subst(b):
        for o, n in pairs:
            if o in b:
                b = b.replace(o, n)
        for o, n in gpairs:
            if o in b:
                b = b.replace(o, n)
        return b

    return subst


def rewrite_class(data, subst):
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


def patch_mod_json(data, is_root, orig_jar=None):
    try:
        m = json.loads(data)
    except Exception:
        return data
    if is_root:
        m["version"] = "1.0.0"
        custom = m.get("custom") or {}
        for k in list(custom.keys()):
            if k.endswith(":implVersion"):
                custom[k] = "versionswap-1.0.0-local"
        m["custom"] = custom
        m.pop("provides", None)
        jars = m.get("jars")
        if isinstance(jars, list):
            newjars = []
            for it in jars:
                f = it.get("file", "")
                base = f.split("/")[-1]
                if base in JAR_RENAME:
                    newjars.append({"file": "META-INF/jars/" + JAR_RENAME[base]})
                else:
                    newjars.append(it)
            m["jars"] = newjars
    else:
        # 只改自家模块；Fabric API / gson / jjwt 等第三方依赖的版本号必须原样保留，
        # 否则主 mod 的 depends（>=1.0.2 之类）会解析失败
        if orig_jar not in JAR_RENAME:
            return data
        m["version"] = "1.0.0"
        nm = NAME_MAP.get(m.get("name"))
        if nm:
            m["name"] = nm
        for key in ("depends", "recommends"):
            d = m.get(key)
            if isinstance(d, dict):
                for k, v in list(d.items()):
                    if isinstance(v, str) and v.startswith(">=4.5"):
                        d[k] = ">=1.0.0"
    return json.dumps(m, ensure_ascii=False, indent=2).encode("utf-8")


def process_zip(blob, extras, is_root=False, orig_jar=None):
    zin = zipfile.ZipFile(io.BytesIO(blob))
    subst = make_subst(extras)
    buf = io.BytesIO()
    zout = zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED)
    for info in zin.infolist():
        name = info.filename
        if name.endswith("/"):
            newname = subst(name.encode()).decode("utf-8", "replace")
            zi = zipfile.ZipInfo(newname, date_time=info.date_time)
            zi.compress_type = zipfile.ZIP_STORED
            zout.writestr(zi, b"")
            continue

        data = zin.read(name)
        base = name.split("/")[-1]
        newname = name
        if name.startswith("META-INF/jars/") and base in JAR_RENAME:
            newname = "META-INF/jars/" + JAR_RENAME[base]
        else:
            newname = subst(name.encode()).decode("utf-8", "replace")

        if name.endswith(".class"):
            data = rewrite_class(data, subst)
            stats["classes"] += 1
        elif name.endswith(".jar"):
            data = process_zip(data, EXTRA.get(base, []), False, base)
            stats["jars"] += 1
        elif name == "fabric.mod.json":
            data = patch_mod_json(data, is_root, orig_jar)
            data = subst(data)
            stats["texts"] += 1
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
    src = OUT
    if "--from-backup" in sys.argv:
        src = SRC.replace(".jar", "-二次去品牌前备份.jar")
    with open(src, "rb") as f:
        blob = f.read()
    result = process_zip(blob, [], True, None)
    tmp = OUT + ".new"
    with open(tmp, "wb") as f:
        f.write(result)
    os.replace(tmp, OUT)
    print("done", stats)
    print("out", OUT, os.path.getsize(OUT))


if __name__ == "__main__":
    main()
