# -*- coding: utf-8 -*-
"""把 Protocol26_3To26_2.registerPackets 里注入的
   aload_0 / getstatic SHOW_DIALOG / invokevirtual cancelClientbound
   三条指令（7 字节）替换成 7 个 nop，改用 mixin 的 replaceClientbound。"""
import zipfile, io, struct, os

JAR = r"C:/Users/Xi_Yan/Desktop/版本转换/VersionSwap-26.1.2.jar"
INNER = "META-INF/jars/backwards-common-5.12.0-SNAPSHOT.jar"
CLS = "versionswap/backwards/protocol/v26_3to26_2/Protocol26_3To26_2.class"


def parse_cp(data):
    """返回 (常量池条目列表, 常量池结束偏移)。条目: (tag, start, end, value)"""
    pos = 8
    count = struct.unpack_from(">H", data, pos)[0]
    pos += 2
    entries = [None] * count
    i = 1
    while i < count:
        tag = data[pos]
        start = pos
        if tag == 1:
            ln = struct.unpack_from(">H", data, pos + 1)[0]
            entries[i] = (tag, start, pos + 3 + ln, data[pos + 3:pos + 3 + ln])
            pos += 3 + ln
        elif tag in (3, 4):
            entries[i] = (tag, start, pos + 5, None); pos += 5
        elif tag in (5, 6):
            entries[i] = (tag, start, pos + 9, None); pos += 9; i += 1
        elif tag in (7, 8, 16, 19, 20):
            entries[i] = (tag, start, pos + 3, struct.unpack_from(">H", data, pos + 1)[0]); pos += 3
        elif tag in (9, 10, 11, 12, 17, 18):
            entries[i] = (tag, start, pos + 5, struct.unpack_from(">HH", data, pos + 1)); pos += 5
        elif tag == 15:
            entries[i] = (tag, start, pos + 4, None); pos += 4
        else:
            raise ValueError("tag %d" % tag)
        i += 1
    return entries, pos


def main():
    with open(JAR, "rb") as f:
        outer = f.read()
    z = zipfile.ZipFile(io.BytesIO(outer))
    inner = z.read(INNER)
    iz = zipfile.ZipFile(io.BytesIO(inner))
    cls = iz.read(CLS)

    entries, _ = parse_cp(cls)

    # 找 SHOW_DIALOG 的 Fieldref 索引
    name_idx = None
    for idx, e in enumerate(entries):
        if e and e[0] == 1 and e[3] == b"SHOW_DIALOG":
            name_idx = idx
            break
    fieldrefs = []
    for idx, e in enumerate(entries):
        if e and e[0] == 9:  # Fieldref
            cls_idx, nt_idx = e[3]
            nt = entries[nt_idx]
            if nt and nt[0] == 12:
                n_i = nt[3][0]
                if n_i == name_idx:
                    fieldrefs.append(idx)
    # 找 cancelClientbound 的 Methodref 索引
    cname_idx = None
    for idx, e in enumerate(entries):
        if e and e[0] == 1 and e[3] == b"cancelClientbound":
            cname_idx = idx
            break
    methodrefs = []
    for idx, e in enumerate(entries):
        if e and e[0] == 10:  # Methodref
            cls_idx, nt_idx = e[3]
            nt = entries[nt_idx]
            if nt and nt[0] == 12:
                n_i = nt[3][0]
                if n_i == cname_idx:
                    methodrefs.append(idx)

    print("SHOW_DIALOG fieldrefs:", fieldrefs, "| cancelClientbound methodrefs:", methodrefs)

    patched = 0
    for fref in fieldrefs:
        for mref in methodrefs:
            pattern = bytes([0x2A, 0xB2, fref >> 8, fref & 0xFF, 0xB6, mref >> 8, mref & 0xFF])
            pos = cls.find(pattern)
            if pos >= 0:
                print("found pattern at", pos, pattern.hex(" "))
                cls = cls[:pos] + b"\x00" * 7 + cls[pos + 7:]
                patched += 1
    if patched != 1:
        print("ABORT: patched", patched)
        return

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

    newinner = rebuild(inner, {CLS: cls})
    newouter = rebuild(outer, {INNER: newinner})
    tmp = JAR + ".nop"
    with open(tmp, "wb") as f:
        f.write(newouter)
    os.replace(tmp, JAR)
    print("written", os.path.getsize(JAR))


if __name__ == "__main__":
    main()
