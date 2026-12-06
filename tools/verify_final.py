import zipfile, io, hashlib

jar = r"C:/Users/Xi_Yan/Desktop/版本转换/VersionSwap-26.1.2.jar"
mods = r"F:/PCL 正式版 2.12.6.2/.minecraft/versions/26.1.2服务器/mods/VersionSwap-26.1.2.jar"
out = r"C:/Users/Xi_Yan/AppData/Local/Temp/csl/build/out3/versionswap/screen/impl/ProtocolSelectionScreen.class"

z = zipfile.ZipFile(jar)
cls = z.read("versionswap/screen/impl/ProtocolSelectionScreen.class")
ref = open(out, "rb").read()
print("ui_equal:", cls == ref, "major:", int.from_bytes(cls[6:8], "big"))

hint = "\u6eda\u8f6e\u6d4f\u89c8".encode("utf-8")
hint2 = "\u5171 ".encode("utf-8")
print("has_scroll_hint:", hint in cls, "has_count_hint:", hint2 in cls)

hits = {}
def scan(blob, p):
    zz = zipfile.ZipFile(io.BytesIO(blob))
    for n in zz.namelist():
        if n.endswith("/"):
            continue
        raw = zz.read(n)
        b = raw.lower()
        for bad in (b"viaversion", b"viafabricplus"):
            if bad in b:
                hits.setdefault(bad.decode(), []).append(p + n)
        if n.endswith(".jar"):
            scan(raw, p + n + "!")
scan(open(jar, "rb").read(), "")
print("bad_hits:", {k: len(v) for k, v in hits.items()})
print("integrity:", z.testzip())

with open(jar, "rb") as f:
    h1 = hashlib.md5(f.read()).hexdigest()
with open(mods, "wb") as f:
    f.write(open(jar, "rb").read())
with open(mods, "rb") as f:
    h2 = hashlib.md5(f.read()).hexdigest()
print("md5_desktop:", h1)
print("md5_mods:", h2)
print("match:", h1 == h2)
