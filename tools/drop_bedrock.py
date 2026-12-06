# -*- coding: utf-8 -*-
"""去掉基岩版：合并内嵌 jar、删除 46 个 bedrock mixin、摘掉设置组、清语言键。"""
import zipfile, io, json, os, sys

JAR = r"C:/Users/Xi_Yan/Desktop/版本转换/VersionSwap-26.1.2.jar"
BED = "META-INF/jars/versionswap-bedrock-1.0.0.jar"
CFG = "versionswap-core.mixins.json"

z = zipfile.ZipFile(JAR)
items = []          # (name, data, date_time, is_dir)
for info in z.infolist():
    if info.filename.endswith("/"):
        items.append((info.filename, b"", info.date_time, True))
    else:
        items.append((info.filename, z.read(info.filename), info.date_time, False))

names = {n for n, *_ in items}

# ---------- 1. 合并 bedrock jar ----------
sub = zipfile.ZipFile(io.BytesIO(z.read(BED)))
merged = 0
for n in sub.namelist():
    if n.endswith("/") or n in ("META-INF/MANIFEST.MF", "fabric.mod.json"):
        continue
    if n in names:
        continue
    items.append((n, sub.read(n), (2026, 12, 6, 0, 0, 0), False))
    names.add(n)
    merged += 1
items = [it for it in items if it[0] != BED]
names.discard(BED)

# ---------- 2. 删除引用 bedrock 的 mixin ----------
cfg = json.loads(z.read(CFG))
pkg = cfg["package"].replace(".", "/")
drop = []
for key in ("mixins", "client", "server"):
    for name in (cfg.get(key) or []):
        p = pkg + "/" + name.replace(".", "/") + ".class"
        if p in names and b"bedrock" in z.read(p).lower():
            drop.append((key, name, p))
dropped_paths = {p for _, _, p in drop}
for key in ("mixins", "client", "server"):
    if cfg.get(key):
        cfg[key] = [n for n in cfg[key] if (pkg + "/" + n.replace(".", "/") + ".class") not in dropped_paths]
items = [it for it in items if it[0] not in dropped_paths]

# ---------- 3. 设置数组：4 组 -> 3 组（去掉 Bedrock） ----------
patched_settings = False
for i, (n, data, dt, isd) in enumerate(items):
    if n != "versionswap/settings/SettingsManager.class":
        continue
    b = bytearray(data)
    for i0 in range(len(b) - 28):
        if b[i0] == 0x07 and b[i0+1] == 0xBD and b[i0+4] == 0x59 and b[i0+5] == 0x03 \
           and b[i0+10] == 0x59 and b[i0+11] == 0x04 and b[i0+16] == 0x59 and b[i0+17] == 0x05 \
           and b[i0+22] == 0x59 and b[i0+23] == 0x06:
            b[i0] = 0x06                      # iconst_4 -> iconst_3
            b[i0+10:i0+16] = b"\x00" * 6      # dup/iconst_1/getstatic/aastore -> nop
            b[i0+17] = 0x04                   # iconst_2 -> iconst_1
            b[i0+23] = 0x05                   # iconst_3 -> iconst_2
            patched_settings = True
            break
    items[i] = (n, bytes(b), dt, isd)

# ---------- 4. 语言键 ----------
lang_removed = 0
for i, (n, data, dt, isd) in enumerate(items):
    if not (n.startswith("assets/versionswap/lang/") and n.endswith(".json")):
        continue
    try:
        m = json.loads(data)
    except Exception:
        continue
    before = len(m)
    m = {k: v for k, v in m.items() if "bedrock" not in k.lower()}
    lang_removed += before - len(m)
    items[i] = (n, json.dumps(m, ensure_ascii=False, indent=2).encode("utf-8"), dt, isd)

# ---------- 5. 主 mod 元数据 ----------
for i, (n, data, dt, isd) in enumerate(items):
    if n != "fabric.mod.json":
        continue
    m = json.loads(data)
    m["jars"] = [j for j in m.get("jars", []) if not j["file"].endswith("versionswap-bedrock-1.0.0.jar")]
    items[i] = (n, json.dumps(m, ensure_ascii=False, indent=2).encode("utf-8"), dt, isd)

# ---------- 6. 写回 ----------
buf = io.BytesIO()
zout = zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED)
for n, data, dt, isd in items:
    if n == CFG:
        continue
    zi = zipfile.ZipInfo(n, date_time=dt)
    zi.compress_type = zipfile.ZIP_STORED if isd else zipfile.ZIP_DEFLATED
    zout.writestr(zi, b"" if isd else data)
zout.writestr(zipfile.ZipInfo(CFG, date_time=(2026, 12, 6, 0, 0, 0)),
              json.dumps(cfg, ensure_ascii=False, indent=2).encode("utf-8"))
zout.close()

tmp = JAR + ".new"
open(tmp, "wb").write(buf.getvalue())
os.replace(tmp, JAR)
print("merged:", merged, "| mixins dropped:", len(drop), "| settings patched:", patched_settings,
      "| lang keys removed:", lang_removed, "| size:", os.path.getsize(JAR))
