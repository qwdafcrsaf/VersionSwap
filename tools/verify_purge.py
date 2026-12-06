# -*- coding: utf-8 -*-
"""深度校验 purge 后的 jar：递归扫嵌套 jar + 常量池残留 + 引用一致性。"""
import zipfile, io, json, struct, collections

P = r"C:/Users/Xi_Yan/Desktop/版本转换/VersionSwap-26.1.2.jar"
PAT = (b"viafabricplus", b"ViaFabricPlus", b"VFP", b"vfppatch", b"vfp:")
SIZES = {7:3,8:3,16:3,19:3,20:3,15:4,3:5,4:5,9:5,10:5,11:5,12:5,17:5,18:5,5:9,6:9}


def utf8s(d):
    count = struct.unpack(">H", d[8:10])[0]
    i, idx = 10, 1
    out = []
    while idx < count:
        tag = d[i]
        if tag == 1:
            ln = struct.unpack(">H", d[i+1:i+3])[0]
            out.append(d[i+3:i+3+ln]); i += 3 + ln
        else:
            i += SIZES[tag]
            if tag in (5, 6): idx += 1
        idx += 1
    return out


def scan(blob, label, hits, classes):
    z = zipfile.ZipFile(io.BytesIO(blob))
    for n in z.namelist():
        if n.endswith("/"): continue
        d = z.read(n)
        full = label + "/" + n
        for p in PAT:
            if p in n.encode("utf-8"): hits.append((full, "NAME", p.decode()))
        if n.endswith(".class"):
            classes += 1
            for s in utf8s(d):
                for p in PAT:
                    if p in s: hits.append((full, "UTF8", p.decode())); break
        elif n.endswith(".jar"):
            scan(d, full, hits, classes)
        else:
            for p in PAT:
                if p in d: hits.append((full, "DATA", p.decode()))


z = zipfile.ZipFile(P)
hits, cls = [], 0
scan(open(P, "rb").read(), "ROOT", hits, cls)
print("递归扫描 class 数:", cls, "| 残留命中:", len(hits))
for h in hits[:20]: print("   ", h)

names = z.namelist()
dup = [n for n, c in collections.Counter(names).items() if c > 1 and not n.endswith("/")]
print("重复条目:", dup[:10])

m = json.loads(z.read("fabric.mod.json").decode("utf-8"))
print("\n-- fabric.mod.json --")
for k in ("id","version","name","authors","license","icon","accessWidener","mixins","entrypoints","provides","breaks","custom"):
    print(" ", k, "=", m.get(k))

print("icon 存在:", m["icon"] in names)
print("accessWidener 存在:", m["accessWidener"] in names)
print("jars 列表全部存在:", all(j["file"] in names for j in m["jars"]))
print("entrypoint 类存在:", all(c.replace(".", "/") + ".class" in names for v in m["entrypoints"].values() for c in v))

for cfg in m["mixins"]:
    print("\n--", cfg, "存在:", cfg in names)
    c = json.loads(z.read(cfg).decode("utf-8"))
    pkg = c.get("package", "").replace(".", "/")
    print("  package:", c.get("package"), "| plugin:", c.get("plugin"))
    lst = c.get("mixins", []) + c.get("client", []) + c.get("server", [])
    miss = [x for x in lst if pkg + "/" + x.replace(".", "/") + ".class" not in names]
    print("  列出 mixin:", len(lst), "| 缺失:", miss[:10])
    if c.get("plugin"):
        pc = c["plugin"].replace(".", "/") + ".class"
        print("  plugin 类存在:", pc in names)

# 抽查 lang 键与代码常量池对齐
lang = json.loads(z.read("assets/versionswap/lang/en_us.json").decode("utf-8"))
keys = [k for k in lang if k.startswith("base.versionswap")]
print("\nlang 键样例:", keys[:3], "| 总数", len(keys))
allutf = []
for n in names:
    if n.endswith(".class") and n.startswith("versionswap/"):
        allutf += utf8s(z.read(n))
print("代码里含 base.versionswap 的常量:", sum(1 for s in allutf if b"base.versionswap" in s))
print("代码里残留 base.viafabricplus:", sum(1 for s in allutf if b"base.viafabricplus" in s))

# 内层子模块 id
for jn in ("META-INF/jars/versionswap-api-4.5.6.jar", "META-INF/jars/versionswap-visuals-4.5.6.jar"):
    if jn in names:
        inner = zipfile.ZipFile(io.BytesIO(z.read(jn)))
        im = json.loads(inner.read("fabric.mod.json").decode("utf-8"))
        print("\n", jn.split("/")[-1], "id=", im.get("id"), "name=", im.get("name"),
              "depends=", im.get("depends"), "authors=", im.get("authors"))
