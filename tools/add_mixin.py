# -*- coding: utf-8 -*-
"""往成品 jar 里追加 mixin 类并登记到 mixin 配置（支持多个）"""
import zipfile, io, json, os

JAR = r"C:/Users/Xi_Yan/Desktop/版本转换/VersionSwap-26.1.2.jar"
OUT3 = r"C:/Users/Xi_Yan/AppData/Local/Temp/csl/build/out3"
CFG = "versionswap.mixins.json"

ITEMS = [
    ("versionswap/mixin/MixinBackwardsRegistryRewriter.class", "MixinBackwardsRegistryRewriter"),
    ("versionswap/mixin/MixinProtocol26_3To26_2.class", "MixinProtocol26_3To26_2"),
]

blobs = {}
for path, name in ITEMS:
    with open(os.path.join(OUT3, path), "rb") as f:
        blobs[path] = f.read()

with open(JAR, "rb") as f:
    blob = f.read()

zin = zipfile.ZipFile(io.BytesIO(blob))
buf = io.BytesIO()
zout = zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED)
present = set(zin.namelist())

for info in zin.infolist():
    name = info.filename
    if name.endswith("/"):
        zi = zipfile.ZipInfo(name, date_time=info.date_time)
        zi.compress_type = zipfile.ZIP_STORED
        zout.writestr(zi, b"")
        continue
    if name in blobs:
        data = blobs[name]
    elif name == CFG:
        cfg = json.loads(zin.read(name))
        client = cfg.get("client") or []
        for _, cname in ITEMS:
            if cname not in client:
                client.append(cname)
        cfg["client"] = client
        data = json.dumps(cfg, ensure_ascii=False, indent=2).encode("utf-8")
    else:
        data = zin.read(name)
    zi = zipfile.ZipInfo(name, date_time=info.date_time)
    zi.compress_type = zipfile.ZIP_DEFLATED
    zout.writestr(zi, data)

for path, _ in ITEMS:
    if path not in present:
        zi = zipfile.ZipInfo(path)
        zi.compress_type = zipfile.ZIP_DEFLATED
        zout.writestr(zi, blobs[path])

zout.close()
tmp = JAR + ".mix"
with open(tmp, "wb") as f:
    f.write(buf.getvalue())
os.replace(tmp, JAR)
print("done, size", os.path.getsize(JAR))
