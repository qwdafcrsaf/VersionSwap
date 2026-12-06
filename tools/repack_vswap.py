import zipfile, json, io, os, struct, shutil

SRC = r"C:/Users/Xi_Yan/Desktop/版本转换/VersionSwap-26.1.2-改名前备份.jar"
OUT = r"C:/Users/Xi_Yan/Desktop/版本转换/VersionSwap-26.1.2.jar"
BUILD = r"C:/Users/Xi_Yan/AppData/Local/Temp/csl/build"

NEW_CLASSES = {
    "versionswap/VersionSwap.class": os.path.join(BUILD, "out2/versionswap/VersionSwap.class"),
    "versionswap/mixin/MixinProtocol26_2To26_1.class": os.path.join(BUILD, "out2/versionswap/mixin/MixinProtocol26_2To26_1.class"),
    "versionswap/mixin/MixinChunkDiag.class": os.path.join(BUILD, "out2/versionswap/mixin/MixinChunkDiag.class"),
    "versionswap.mixins.json": os.path.join(BUILD, "versionswap.mixins.json"),
}


def patch_utf8_constant(data: bytes, old: bytes, new: bytes) -> bytes:
    """把常量池里精确等于 old 的 UTF8 项替换成 new（长度可变）。"""
    assert data[:4] == b"\xca\xfe\xba\xbe"
    count = struct.unpack(">H", data[8:10])[0]
    i, idx = 10, 1
    while idx < count:
        tag = data[i]
        if tag == 1:
            ln = struct.unpack(">H", data[i + 1:i + 3])[0]
            val = data[i + 3:i + 3 + ln]
            if val == old:
                # tag(1) + len(2) + old(len) -> tag(1) + len(2) + new(len)
                body = (data[:i + 1] + struct.pack(">H", len(new)) + new
                        + data[i + 3 + ln:])
                return body, 1
            i += 3 + ln
        elif tag in (7, 8, 16, 19, 20):
            i += 3
        elif tag == 15:
            i += 4
        elif tag in (3, 4, 9, 10, 11, 12, 17, 18):
            i += 5
        elif tag in (5, 6):
            i += 9
            idx += 1
        else:
            raise ValueError("bad tag %d at %d" % (tag, i))
        idx += 1
    return data, 0


z = zipfile.ZipFile(SRC)
old_names = set(z.namelist())


def rewrite_inner_mod(data: bytes) -> bytes:
    """内嵌 API/visuals 子模块原本 depends: viafabricplus，改成 versionswap。"""
    zin = zipfile.ZipFile(io.BytesIO(data))
    buf = io.BytesIO()
    zout = zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED)
    for i in zin.infolist():
        d = zin.read(i.filename)
        if i.filename == "fabric.mod.json":
            m = json.loads(d.decode("utf-8"))
            dep = m.get("depends", {})
            if "viafabricplus" in dep:
                dep["versionswap"] = dep.pop("viafabricplus")
                m["depends"] = dep
                d = json.dumps(m, ensure_ascii=False, indent=2).encode("utf-8")
        zi = zipfile.ZipInfo(i.filename, date_time=i.date_time)
        zi.compress_type = zipfile.ZIP_DEFLATED
        zout.writestr(zi, d)
    zout.close()
    zin.close()
    return buf.getvalue()


INNER_REWRITE = {
    "META-INF/jars/viafabricplus-api-4.5.6.jar",
    "META-INF/jars/viafabricplus-visuals-4.5.6.jar",
}

mod = json.loads(z.read("fabric.mod.json").decode("utf-8"))
mod["id"] = "versionswap"
mod["version"] = "4.5.6+versionswap"
mod["name"] = "VersionSwap"
mod["description"] = ("用 26.1.2 客户端连上 26.3 服务器。基于 ViaFabricPlus 4.5.6（GPLv3），"
                      "协议链 26.3 -> 26.2 -> 26.1.2，并修复降级路上的登录包 UUID 与区块光照数据。")
ep = mod.get("entrypoints", {})
ep["main"] = ["versionswap.VersionSwap"]
mod["entrypoints"] = ep
mod["mixins"] = ["viafabricplus.mixins.json", "versionswap.mixins.json"]
prov = mod.get("provides", [])
for p in ("viaversion", "viabackwards", "viafabricplus"):
    if p not in prov:
        prov.append(p)
mod["provides"] = prov
mod["custom"] = mod.get("custom", {})
mod["custom"]["versionswap:pinned"] = "26.1.2 client / 26.3 server"

new_mod_json = json.dumps(mod, ensure_ascii=False, indent=2).encode("utf-8")

tmp = OUT + ".new"
zo = zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED)
dropped = 0
patched_id = 0
for info in z.infolist():
    name = info.filename
    if name.startswith("vfppatch/") or name == "vfppatch.mixins.json":
        dropped += 1
        continue
    if name.endswith("/"):
        zi = zipfile.ZipInfo(name, date_time=info.date_time)
        zi.compress_type = zipfile.ZIP_DEFLATED
        zo.writestr(zi, b"")
        continue
    if name == "fabric.mod.json":
        data = new_mod_json
    elif name == "com/viaversion/viafabricplus/ViaFabricPlusImpl.class":
        raw = z.read(name)
        data, cnt = patch_utf8_constant(raw, b"viafabricplus", b"versionswap")
        patched_id += cnt
        if cnt != 1:
            raise SystemExit("常量池修补数量异常: %d" % cnt)
        # 校验能正常解析
        assert data[:4] == b"\xca\xfe\xba\xbe"
    elif name in INNER_REWRITE:
        data = rewrite_inner_mod(z.read(name))
    else:
        if name in NEW_CLASSES:
            continue
        data = z.read(name)
    zi = zipfile.ZipInfo(name, date_time=info.date_time)
    zi.compress_type = zipfile.ZIP_DEFLATED
    zo.writestr(zi, data)

for dirname in ("versionswap/", "versionswap/mixin/"):
    zi = zipfile.ZipInfo(dirname, date_time=(2026, 12, 5, 17, 30, 0))
    zi.compress_type = zipfile.ZIP_DEFLATED
    zo.writestr(zi, b"")

for name, path in NEW_CLASSES.items():
    with open(path, "rb") as f:
        data = f.read()
    zi = zipfile.ZipInfo(name, date_time=(2026, 12, 5, 17, 30, 0))
    zi.compress_type = zipfile.ZIP_DEFLATED
    zo.writestr(zi, data)

zo.close()
z.close()
os.replace(tmp, OUT)

print("旧 vfppatch 条目移除:", dropped)
print("mod id 常量修补:", patched_id)
print("输出:", OUT, os.path.getsize(OUT), "bytes")

chk = zipfile.ZipFile(OUT)
print("完整性:", chk.testzip())
print("条目数:", len(chk.namelist()))
m = json.loads(chk.read("fabric.mod.json").decode("utf-8"))
print("id:", m["id"], "| name:", m["name"], "| ver:", m["version"])
print("mixins:", m["mixins"], "| provides:", m["provides"])
print("entrypoints:", m["entrypoints"])
print("residual vfppatch:", [n for n in chk.namelist() if "vfppatch" in n])
