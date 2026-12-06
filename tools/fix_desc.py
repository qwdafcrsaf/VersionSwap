# -*- coding: utf-8 -*-
"""修 Protocol26_3To26_2 里 cancelClientbound 的错误返回类型描述符 LV; -> V"""
import zipfile, io, struct, os, sys

JAR = r"C:/Users/Xi_Yan/Desktop/版本转换/VersionSwap-26.1.2.jar"
INNER = "META-INF/jars/backwards-common-5.12.0-SNAPSHOT.jar"
CLS = "versionswap/backwards/protocol/v26_3to26_2/Protocol26_3To26_2.class"
BAD = b"(Lversionswap/protocol/api/protocol/packet/ClientboundPacketType;)LV;"
GOOD = b"(Lversionswap/protocol/api/protocol/packet/ClientboundPacketType;)V"


def rewrite_cp(data):
    pos = 8
    count = struct.unpack_from(">H", data, pos)[0]
    pos += 2
    out = bytearray(data[:pos])
    i = 1
    hits = 0
    while i < count:
        tag = data[pos]
        if tag == 1:
            ln = struct.unpack_from(">H", data, pos + 1)[0]
            s = data[pos + 3:pos + 3 + ln]
            if s == BAD:
                s = GOOD
                hits += 1
            out += b"\x01" + struct.pack(">H", len(s)) + s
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
            raise ValueError("tag %d" % tag)
        i += 1
    out += data[pos:]
    return bytes(out), hits


def rebuild(blob, replace_map):
    zin = zipfile.ZipFile(io.BytesIO(blob))
    buf = io.BytesIO()
    zout = zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED)
    for info in zin.infolist():
        name = info.filename
        if name.endswith("/"):
            zi = zipfile.ZipInfo(name, date_time=info.date_time)
            zi.compress_type = zipfile.ZIP_STORED
            zout.writestr(zi, b"")
            continue
        data = replace_map.get(name, zin.read(name))
        zi = zipfile.ZipInfo(name, date_time=info.date_time)
        zi.compress_type = zipfile.ZIP_DEFLATED
        zout.writestr(zi, data)
    zout.close()
    return buf.getvalue()


def main():
    with open(JAR, "rb") as f:
        outer = f.read()
    z = zipfile.ZipFile(io.BytesIO(outer))
    inner = z.read(INNER)
    iz = zipfile.ZipFile(io.BytesIO(inner))
    cls = iz.read(CLS)
    newcls, hits = rewrite_cp(cls)
    print("descriptor hits:", hits, "| old len", len(cls), "-> new", len(newcls))
    if hits != 1:
        print("ABORT: expected exactly 1")
        return
    newinner = rebuild(inner, {CLS: newcls})
    newouter = rebuild(outer, {INNER: newinner})
    tmp = JAR + ".fix"
    with open(tmp, "wb") as f:
        f.write(newouter)
    os.replace(tmp, JAR)
    print("written", JAR, os.path.getsize(JAR))


if __name__ == "__main__":
    main()
