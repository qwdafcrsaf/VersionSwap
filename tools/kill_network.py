# -*- coding: utf-8 -*-
"""删掉 VersionSwap 里所有对外联网功能。

保留：
  - 连游戏服务器本身（netty / RakNet / NetherNet / Bedrock 资源包 HTTP 服务）
  - 正版账号认证端点（Microsoft / Xbox / minecraftservices / Realms）——删了就进不了服
  - 第三方库里的纯文档字符串（jwt / gson / snakeyaml 等），不发起任何请求

删除：
  - 启动时连更新服务器检查新版本（UpdateUtil / check-for-updates）
  - 上传诊断信息到外部 paste 服务（dump.protocol.com）
  - 所有 GitHub / Discord / CI / 项目主页外链按钮
  - classic4j 的 BetaCraft / ClassiCube 服务器列表 API 与公网 IP 查询
  - 界面按钮：报告问题、上传 dump、GitHub 反馈 ×2、ClassiCube / BetaCraft 入口、
    标题项目主页链接、以及主界面的「服务器列表」入口
"""
import zipfile, io, json, os, struct, re

SRC = r"C:/Users/Xi_Yan/Desktop/版本转换/VersionSwap-26.1.2-含联网功能备份.jar"
OUT = r"C:/Users/Xi_Yan/Desktop/版本转换/VersionSwap-26.1.2.jar"

LOCAL = b"http://127.0.0.1:1/"

# 命中即把该 URL 整体替换成本地死地址（合法 URL、连接立即被拒、绝不外发数据）
BAD_HOSTS = (
    b"update.protocol.com",
    b"dump.protocol.com",
    b"ci.protocol.com",
    b"protocol.com/discord",
    b"protocol.com/setup",
    b"github.com/versionswap",
    b"discord.gg/protocol",
    b"betacraft.uk",
    b"classicube.net",
    b"checkip.amazonaws.com",
    b"ipv4bot.whatismyipaddress.com",
)
URL_RX = re.compile(rb'https?://[^\s"\'<>,;)\\]+')

CP_SIZES = {
    7: 3, 8: 3, 16: 3, 19: 3, 20: 3,
    15: 4,
    3: 5, 4: 5, 9: 5, 10: 5, 11: 5, 12: 5, 17: 5, 18: 5,
    5: 9, 6: 9,
}

# 需要把方法体整体替换成 return 的 void 方法
SHORT_CIRCUIT = {
    "versionswap/protocol/update/UpdateUtil.class": {
        ("sendUpdateMessage", "()V"),
        ("sendUpdateMessage", "(Lversionswap/protocol/api/connection/UserConnection;)V"),
    },
    # 报告页三个联网按钮：打开 GitHub issues ×2、上传诊断 dump ×1
    # lambda$new$4 只是打开本地 logs 文件夹，保留
    "versionswap/screen/impl/ReportIssuesScreen.class": {
        ("lambda$new$0", "()V"),
        ("lambda$new$1", "()V"),
        ("lambda$new$2", "()V"),
    },
    # 标题副原本是可点击打开项目主页的「按钮」，去掉点击动作
    "versionswap/screen/VersionSwapScreen.class": {
        ("setupDefaultSubtitle", "()V"),
    },
}

# 按钮本体删除（在 short_circuit / disable_default 之后执行）
PUT_BLOCK_KEYS = {
    b"report.versionswap.bug_report",
    b"report.versionswap.feature_request",
    b"report.versionswap.create_via_dump",
}

# 需要把 getBoolean(..., true) 的默认值改成 false 的类
DEFAULT_FALSE = {"versionswap/protocol/configuration/AbstractViaConfig.class": b"check-for-updates"}

stats = {"class": 0, "url": 0, "short": 0, "default_false": 0,
         "buttons": 0, "order": 0, "inner_jar": 0, "text": 0, "new_ui": 0, "packet_fix": 0}


def clean_urls(s: bytes) -> bytes:
    def sub(m):
        u = m.group()
        low = u.lower()
        return LOCAL if any(h in low for h in BAD_HOSTS) else u
    return URL_RX.sub(sub, s)


def parse_cp(data: bytes):
    """返回 (utf8 字典, 常量池结束偏移)。"""
    count = struct.unpack(">H", data[8:10])[0]
    i, idx, utf8 = 10, 1, {}
    while idx < count:
        tag = data[i]
        if tag == 1:
            ln = struct.unpack(">H", data[i + 1:i + 3])[0]
            utf8[idx] = data[i + 3:i + 3 + ln]
            i += 3 + ln
        else:
            i += CP_SIZES[tag]
            if tag in (5, 6):
                idx += 1
        idx += 1
    return utf8, i


def verify_cp(data: bytes) -> bool:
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


def cp_info(data: bytes):
    """返回 (utf8, strref, addRefs)。addRefs 是所有指向 addRenderableWidget 的常量池索引。"""
    count = struct.unpack(">H", data[8:10])[0]
    i, idx = 10, 1
    utf8, cls, nat, strref, mref = {}, {}, {}, {}, {}
    while idx < count:
        tag = data[i]
        if tag == 1:
            ln = struct.unpack(">H", data[i + 1:i + 3])[0]
            utf8[idx] = data[i + 3:i + 3 + ln]
            i += 3 + ln
        elif tag == 7:
            cls[idx] = struct.unpack(">H", data[i + 1:i + 3])[0]
            i += 3
        elif tag == 8:
            strref[idx] = struct.unpack(">H", data[i + 1:i + 3])[0]
            i += 3
        elif tag == 12:
            nat[idx] = (struct.unpack(">H", data[i + 1:i + 3])[0],
                        struct.unpack(">H", data[i + 3:i + 5])[0])
            i += 5
        elif tag in (10, 11):
            mref[idx] = (struct.unpack(">H", data[i + 1:i + 3])[0],
                         struct.unpack(">H", data[i + 3:i + 5])[0])
            i += 5
        else:
            i += CP_SIZES[tag]
            if tag in (5, 6):
                idx += 1
        idx += 1
    add_refs = set()
    for mi, (ci, ni) in mref.items():
        mname = utf8.get(nat.get(ni, (0, 0))[0], b"")
        if mname == b"addRenderableWidget":
            add_refs.add(mi)
    return utf8, strref, add_refs


def code_ranges(data: bytes):
    """返回 {(方法名, 描述符): (code 起始绝对偏移, code 结束绝对偏移)}。"""
    utf8, p = parse_cp(data)
    p += 6  # access, this, super
    ic = struct.unpack(">H", data[p:p + 2])[0]
    p += 2 + 2 * ic
    fc = struct.unpack(">H", data[p:p + 2])[0]
    p += 2
    for _ in range(fc):
        ac = struct.unpack(">H", data[p + 6:p + 8])[0]
        p += 8
        for _ in range(ac):
            ln = struct.unpack(">I", data[p + 2:p + 6])[0]
            p += 6 + ln
    mc = struct.unpack(">H", data[p:p + 2])[0]
    p += 2
    out = {}
    for _ in range(mc):
        name = utf8.get(struct.unpack(">H", data[p + 2:p + 4])[0], b"").decode("utf-8", "replace")
        desc = utf8.get(struct.unpack(">H", data[p + 4:p + 6])[0], b"").decode("utf-8", "replace")
        ac = struct.unpack(">H", data[p + 6:p + 8])[0]
        p += 8
        for _ in range(ac):
            astart = p
            aname = utf8.get(struct.unpack(">H", data[p:p + 2])[0], b"")
            alen = struct.unpack(">I", data[p + 2:p + 6])[0]
            p += 6 + alen
            if aname == b"Code":
                clen = struct.unpack(">I", data[astart + 10:astart + 14])[0]
                out[(name, desc)] = (astart + 14, astart + 14 + clen)
    return out


def hide_widget_calls(data: bytes, method_key, indices) -> bytes:
    """把指定方法里第 N 次 addRenderableWidget 调用 + 随后的 pop 换成 pop + nop×3。

    按钮仍会被 build，但不会加入界面；栈平衡、指令数与长度不变，
    分支目标和 StackMapTable 全部保持有效。
    """
    _, _, add_refs = cp_info(data)
    cs, ce = code_ranges(data)[method_key]
    out = bytearray(data)
    hits = []
    for ref in add_refs:
        pat = b"\xb6" + struct.pack(">H", ref) + b"\x57"
        start = cs
        while True:
            j = out.find(pat, start, ce)
            if j < 0:
                break
            hits.append(j)
            start = j + 1
    hits.sort()
    targets = [hits[k] if k >= 0 else hits[len(hits) + k] for k in indices]
    for j in targets:
        # invokevirtual 消耗 [this, Button] 并返回 [Object]；随后 pop 弹掉 Object。
        # 改成 pop(this) + pop(Button) + 两个 nop，栈同样回到空，且长度/偏移不变。
        out[j:j + 4] = b"\x57\x57\x00\x00"
    return bytes(out), len(hits), len(targets)


def hide_widget_with_result(data: bytes, method_key, expect: int = 1) -> tuple:
    """删掉「返回值还要被继续使用」的 addRenderableWidget 调用。

    主界面的「服务器列表」按钮，调用后紧跟 checkcast + astore_1（拿返回的
    Button 设置 active），不能像 hide_widget_calls 那样把栈清空。
    改成 swap; pop; nop：
        [this, Button] --swap--> [Button, this] --pop--> [Button]
    后续 checkcast / astore / 设置 active 全部照常执行，按钮对象照常创建，
    只是不再注册进界面 -> 不可见、不可点击。3 字节等长，分支与栈映射表不动。
    """
    _, _, add_refs = cp_info(data)
    cs, ce = code_ranges(data)[method_key]
    out = bytearray(data)
    n = 0
    for ref in add_refs:
        pat = b"\xb6" + struct.pack(">H", ref) + b"\xc0"  # invokevirtual + checkcast
        start = cs
        while True:
            j = out.find(pat, start, ce)
            if j < 0:
                break
            out[j:j + 3] = b"\x5f\x57\x00"  # swap; pop; nop
            n += 1
            start = j + 3
    if n != expect:
        raise ValueError("期望删 %d 个带返回值的按钮，实际 %d" % (expect, n))
    return bytes(out), n


def nop_put_blocks(data: bytes, method_key, keys) -> tuple:
    """把构造器里往 actions map put 指定 key 的整段（18 字节）替换成 nop。"""
    utf8, strref, _ = cp_info(data)
    cs, ce = code_ranges(data)[method_key]
    target_u = {i for i, v in utf8.items() if v in keys}
    target_s = {si for si, ui in strref.items() if ui in target_u}
    out = bytearray(data)
    n = 0
    for si in target_s:
        pats = []
        if si < 256:
            pats.append(b"\x12" + bytes([si]))
        pats.append(b"\x13" + struct.pack(">H", si))
        for pat in pats:
            start = cs
            while True:
                j = out.find(pat, start, ce)
                if j < 0:
                    break
                seg = j - 4
                if (seg >= cs and out[seg] == 0x2a and out[seg + 1] == 0xb4
                        and out[seg + 17] == 0x57):
                    out[seg:seg + 18] = b"\x00" * 18
                    n += 1
                start = j + 1
    return bytes(out), n


def apply_button_patches(data: bytes, path: str) -> bytes:
    if path == "versionswap/screen/impl/ReportIssuesScreen.class":
        d, n = nop_put_blocks(data, ("<init>", "()V"), PUT_BLOCK_KEYS)
        if n != 3:
            raise ValueError("ReportIssuesScreen: 期望删 3 个按钮，实际 %d" % n)
        return d
    if path == "versionswap/screen/impl/ProtocolSelectionScreen.class":
        d, total, n = hide_widget_calls(data, ("init", "()V"), [-1])
        if total != 3 or n != 1:
            raise ValueError("ProtocolSelectionScreen: addRenderableWidget 数 %d，删除 %d" % (total, n))
        # 再删「服务器列表」入口按钮（其返回值被 checkcast/astore 使用）
        d, m = hide_widget_with_result(d, ("init", "()V"), 1)
        if m != 1:
            raise ValueError("ProtocolSelectionScreen: 服务器列表按钮删除 %d 个" % m)
        return d
    if path == "versionswap/screen/impl/ServerListScreen.class":
        d, total, n = hide_widget_calls(data, ("init", "()V"), [0, 1])
        if total != 3 or n != 2:
            raise ValueError("ServerListScreen: addRenderableWidget 数 %d，删除 %d" % (total, n))
        return d
    return data


BUTTON_PATHS = {
    "versionswap/screen/impl/ReportIssuesScreen.class",
    "versionswap/screen/impl/ProtocolSelectionScreen.class",
    "versionswap/screen/impl/ServerListScreen.class",
}

BEDROCK_ORDER_PATH = "net/raphimc/viabedrock/api/BedrockProtocolVersion.class"


def redirect_bedrock_delegate(data: bytes) -> tuple:
    """把 Bedrock 特殊版本的「委托版本」从 v26_2 改成 v26_3，修正界面列表排序。

    BedrockProtocolVersion.<clinit> 里 getstatic ProtocolConstants.JAVA_VERSION
    （其值 = ProtocolVersion.v26_2）作为 SpecialProtocolVersion 的 delegate。
    delegate 决定该 SPECIAL 版本在 VERSION_LIST 里的排序位置：与 26.2 等价，
    稳定排序后落在 26.2 之后、26.3 之前；界面用 getReversedProtocols()
    反转显示，就变成 26.3 / Bedrock 1.26.30 / 26.2 —— 用户看到的「隔着一个 Bedrock」。

    改成 v26_3 后 Bedrock 与 26.3 等价并排在其后，反转后置顶，
    26.3 紧跟 26.2。delegate 仅用于排序比较器（Bedrock 的
    getBaseProtocolVersion() 被 $1 重写为返回 null），不影响协议栈。

    实现：常量池末尾追加 UTF8 "v26_3"；把目标 Fieldref 的 class_index
    指向已有的 ProtocolVersion Class 项，其 NameAndType 的 name_index
    指向新 UTF8。getstatic 指令与操作数索引完全不变；常量池追加不改动
    任何属性长度、字节码偏移或 StackMapTable。
    """
    count = struct.unpack(">H", data[8:10])[0]
    i, idx = 10, 1
    items = {}  # idx -> (tag, payload, offset, size)
    while idx < count:
        tag = data[i]
        if tag == 1:
            ln = struct.unpack(">H", data[i + 1:i + 3])[0]
            items[idx] = (1, data[i + 3:i + 3 + ln], i, 3 + ln)
            i += 3 + ln
        else:
            sz = CP_SIZES[tag]
            items[idx] = (tag, data[i + 1:i + sz], i, sz)
            i += sz
            if tag in (5, 6):
                idx += 1
        idx += 1
    cpend = i

    def utf(k):
        it = items.get(k)
        return it[1] if it and it[0] == 1 else None

    def class_name(ci):
        it = items.get(ci)
        if not it or it[0] != 7:
            return None
        return utf(struct.unpack(">H", it[1])[0])

    target = None
    for k, (tag, payload, off, sz) in items.items():
        if tag != 9:  # CONSTANT_Fieldref
            continue
        ci, nti = struct.unpack(">HH", payload[:4])
        nat = items.get(nti)
        if not nat or nat[0] != 12:
            continue
        ni, _di = struct.unpack(">HH", nat[1][:4])
        if (class_name(ci) == b"net/raphimc/viabedrock/protocol/data/ProtocolConstants"
                and utf(ni) == b"JAVA_VERSION"):
            target = (k, off, nti)
    if target is None:
        raise ValueError("未找到 ProtocolConstants.JAVA_VERSION 的 Fieldref")
    fref_idx, fref_off, nti = target

    users = [k for k, (t, p, o, s) in items.items()
             if t in (9, 10, 11, 17, 18) and struct.unpack(">HH", p[:4])[1] == nti]
    if users != [fref_idx]:
        raise ValueError("NameAndType 被多项共用，不能安全重定向: %r" % users)

    pv = [k for k, (t, p, o, s) in items.items()
          if t == 7 and utf(struct.unpack(">H", p)[0])
          == b"versionswap/protocol/api/protocol/version/ProtocolVersion"]
    if not pv:
        raise ValueError("未找到 ProtocolVersion 的 Class 常量")
    pv_idx = pv[0]

    new_idx = count
    entry = b"\x01" + struct.pack(">H", len(b"v26_3")) + b"v26_3"
    out = bytearray(data)
    struct.pack_into(">H", out, fref_off + 1, pv_idx)        # Fieldref.class_index
    struct.pack_into(">H", out, items[nti][2] + 1, new_idx)  # NameAndType.name_index
    struct.pack_into(">H", out, 8, count + 1)                # constant_pool_count
    out[cpend:cpend] = entry
    return bytes(out), 1


def rewrite_class(data: bytes, path: str) -> bytes:
    assert data[:4] == b"\xca\xfe\xba\xbe", "not a class: " + path
    count = struct.unpack(">H", data[8:10])[0]
    out = bytearray(data[:10])
    i, idx, nurl = 10, 1, 0
    while idx < count:
        tag = data[i]
        if tag == 1:
            ln = struct.unpack(">H", data[i + 1:i + 3])[0]
            val = data[i + 3:i + 3 + ln]
            new = clean_urls(val)
            if new != val:
                nurl += 1
            out += b"\x01" + struct.pack(">H", len(new)) + new
            i += 3 + ln
        else:
            sz = CP_SIZES.get(tag)
            if sz is None:
                raise ValueError("bad cp tag %d at %d in %s" % (tag, i, path))
            out += data[i:i + sz]
            i += sz
            if tag in (5, 6):
                idx += 1
        idx += 1
    out += data[i:]
    data = bytes(out)
    stats["class"] += 1
    stats["url"] += nurl

    if not verify_cp(data):
        raise ValueError("常量池重写后校验失败: " + path)

    if path in SHORT_CIRCUIT:
        data, n = short_circuit(data, path, SHORT_CIRCUIT[path])
        stats["short"] += n
        if n != len(SHORT_CIRCUIT[path]):
            raise ValueError("%s: 期望短路 %d 个方法，实际 %d" % (path, len(SHORT_CIRCUIT[path]), n))

    if path in DEFAULT_FALSE:
        data, n = disable_default(data, DEFAULT_FALSE[path])
        stats["default_false"] += n
        if n == 0:
            raise ValueError("%s: 未找到 check-for-updates 默认值" % path)

    if path in BUTTON_PATHS:
        data = apply_button_patches(data, path)
        stats["buttons"] += 1

    if path == BEDROCK_ORDER_PATH:
        data, n = redirect_bedrock_delegate(data)
        stats["order"] += n
        if n != 1:
            raise ValueError("Bedrock 委托版本重定向失败")
        if not verify_cp(data):
            raise ValueError("Bedrock: 重定向后常量池校验失败")

    return data


def short_circuit(data: bytes, path: str, targets) -> tuple:
    """把指定 void 方法的 Code 属性整体换成单条 return。"""
    utf8, p = parse_cp(data)
    p += 6  # access_flags, this_class, super_class
    ic = struct.unpack(">H", data[p:p + 2])[0]
    p += 2 + 2 * ic
    fc = struct.unpack(">H", data[p:p + 2])[0]
    p += 2
    for _ in range(fc):
        ac = struct.unpack(">H", data[p + 6:p + 8])[0]
        p += 8
        for _ in range(ac):
            ln = struct.unpack(">I", data[p + 2:p + 6])[0]
            p += 6 + ln
    mc = struct.unpack(">H", data[p:p + 2])[0]
    p += 2
    edits = []
    for _ in range(mc):
        name = utf8.get(struct.unpack(">H", data[p + 2:p + 4])[0], b"").decode("utf-8", "replace")
        desc = utf8.get(struct.unpack(">H", data[p + 4:p + 6])[0], b"").decode("utf-8", "replace")
        ac = struct.unpack(">H", data[p + 6:p + 8])[0]
        p += 8
        key = (name, desc)
        for _ in range(ac):
            astart = p
            aname = utf8.get(struct.unpack(">H", data[p:p + 2])[0], b"")
            alen = struct.unpack(">I", data[p + 2:p + 6])[0]
            p += 6 + alen
            if key in targets and aname == b"Code":
                # 保留原 max_stack / max_locals，去掉异常表与所有子属性（含 StackMapTable）
                ms = data[astart + 6:astart + 8]
                ml = data[astart + 8:astart + 10]
                info = (ms + ml + struct.pack(">I", 1) + b"\xb1"
                        + struct.pack(">H", 0) + struct.pack(">H", 0))
                new_attr = data[astart:astart + 2] + struct.pack(">I", len(info)) + info
                edits.append((astart, p, new_attr))
    out = data
    for s, e, nb in reversed(edits):
        out = out[:s] + nb + out[e:]
    return out, len(edits)


def disable_default(data: bytes, key: bytes) -> tuple:
    """把 getBoolean("check-for-updates", true) 的 iconst_1 改成 iconst_0。

    ldc 引用的是 CONSTANT_String 项，该项再指向 UTF8 项，需要两层解析。
    """
    count = struct.unpack(">H", data[8:10])[0]
    i, idx, utf8, strref = 10, 1, {}, {}
    while idx < count:
        tag = data[i]
        if tag == 1:
            ln = struct.unpack(">H", data[i + 1:i + 3])[0]
            utf8[idx] = data[i + 3:i + 3 + ln]
            i += 3 + ln
        elif tag == 8:
            strref[idx] = struct.unpack(">H", data[i + 1:i + 3])[0]
            i += 3
        else:
            i += CP_SIZES[tag]
            if tag in (5, 6):
                idx += 1
        idx += 1

    out = bytearray(data)
    n = 0
    for si, uidx in strref.items():
        if utf8.get(uidx) != key:
            continue
        pats = []
        if si < 256:
            pats.append(b"\x12" + bytes([si]))  # ldc
        pats.append(b"\x13" + struct.pack(">H", si))  # ldc_w
        for pat in pats:
            start = 0
            while True:
                j = out.find(pat, start)
                if j < 0:
                    break
                k = j + len(pat)
                if k < len(out) and out[k] == 0x04:  # iconst_1
                    out[k] = 0x03  # iconst_0
                    n += 1
                start = j + 1
    return bytes(out), n


def tidy_mod_json(data: bytes, outer: bool) -> bytes:
    m = json.loads(data.decode("utf-8"))
    if outer:
        c = m.get("custom", {})
        for k in list(c):
            if "implVersion" in k:
                c[k] = "versionswap-4.5.6-local"  # 去掉 git 字样
        m["custom"] = c
    return json.dumps(m, ensure_ascii=False, indent=2).encode("utf-8")


def tidy_lang_json(data: bytes) -> bytes:
    """功能已禁用，语言文件里描述「会向 xxx 发送 API 请求」的提示文案也要改掉。"""
    try:
        m = json.loads(data.decode("utf-8"))
    except Exception:
        return data.replace(b"betacraft.uk/serverlist", b"disabled")
    if not isinstance(m, dict):
        return data
    changed = False
    for k in list(m):
        if isinstance(k, str) and "betacraft" in k.lower() and "warning" in k.lower():
            m[k] = "This feature has been disabled."
            changed = True
    if changed:
        return json.dumps(m, ensure_ascii=False, indent=2).encode("utf-8")
    return data


NEW_UI_PATH = r"C:/Users/Xi_Yan/AppData/Local/Temp/csl/build/out3/versionswap/screen/impl/ProtocolSelectionScreen.class"
with open(NEW_UI_PATH, "rb") as _f:
    NEW_UI_CLASS = _f.read()

PATCHED_UNHANDLED_PATH = r"C:/Users/Xi_Yan/AppData/Local/Temp/csl/build/patched_UnhandledPackets.class"
with open(PATCHED_UNHANDLED_PATH, "rb") as _f:
    PATCHED_UNHANDLED = _f.read()

PATCHED_DIALOG_PATH = r"C:/Users/Xi_Yan/AppData/Local/Temp/csl/p263_final.class"
with open(PATCHED_DIALOG_PATH, "rb") as _f:
    PATCHED_DIALOG = _f.read()

LIGHT_DIAG_PATH = r"C:/Users/Xi_Yan/AppData/Local/Temp/csl/build/out3/versionswap/mixin/MixinLightDiag.class"
with open(LIGHT_DIAG_PATH, "rb") as _f:
    LIGHT_DIAG = _f.read()

SETTINGS_UI_PATH = r"C:/Users/Xi_Yan/AppData/Local/Temp/csl/build/out3/versionswap/screen/impl/SettingsScreenNew.class"
with open(SETTINGS_UI_PATH, "rb") as _f:
    SETTINGS_UI_CLASS = _f.read()

LIGHT_MIXIN_JSON = b'''{
  "required": true,
  "minVersion": "0.8",
  "package": "versionswap.mixin",
  "compatibilityLevel": "JAVA_21",
  "mixins": ["MixinProtocol26_2To26_1"],
  "client": ["MixinChunkDiag", "MixinLightDiag"],
  "injectors": { "defaultRequire": 1 }
}'''


def process_entry(name: str, data: bytes, outer: bool) -> bytes:
    if name.endswith("/"):
        return b""
    if outer and name == "versionswap/screen/impl/ProtocolSelectionScreen.class":
        stats["new_ui"] += 1
        return NEW_UI_CLASS
    if outer and name == "versionswap/mixin/MixinLightDiag.class":
        stats["light_diag"] = stats.get("light_diag", 0) + 1
        return LIGHT_DIAG
    if outer and name == "versionswap.mixins.json":
        stats["light_mixin_cfg"] = stats.get("light_mixin_cfg", 0) + 1
        return LIGHT_MIXIN_JSON
    if not outer and name == "net/raphimc/viabedrock/protocol/packet/UnhandledPackets.class":
        stats["packet_fix"] += 1
        return PATCHED_UNHANDLED
    if not outer and name == "versionswap/viabackwards/protocol/v26_3to26_2/Protocol26_3To26_2.class":
        stats["dialog_fix"] = stats.get("dialog_fix", 0) + 1
        return PATCHED_DIALOG
    if name == "fabric.mod.json":
        return tidy_mod_json(data, outer)
    if name.endswith(".class"):
        return rewrite_class(data, name)
    if name.endswith(".jar"):
        stats["inner_jar"] += 1
        return process_zip(data, False)
    ext = os.path.splitext(name)[1].lower()
    if ext in {".png", ".jpg", ".jpeg", ".ogg", ".wav", ".nbt", ".zip"}:
        return data
    if ext == ".json" and "/lang/" in name:
        data = tidy_lang_json(data)
    # 文本资源也清一遍 URL
    new = clean_urls(data)
    stats["text"] += 1
    return new


def process_zip(blob: bytes, outer: bool) -> bytes:
    zin = zipfile.ZipFile(io.BytesIO(blob))
    buf = io.BytesIO()
    zout = zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED)
    for info in zin.infolist():
        name = info.filename
        data = process_entry(name, zin.read(name), outer) if not name.endswith("/") else b""
        zi = zipfile.ZipInfo(name, date_time=info.date_time)
        zi.compress_type = zipfile.ZIP_DEFLATED
        zout.writestr(zi, data)
    if outer and "versionswap/mixin/MixinLightDiag.class" not in zin.namelist():
        zi = zipfile.ZipInfo("versionswap/mixin/MixinLightDiag.class")
        zi.compress_type = zipfile.ZIP_DEFLATED
        zout.writestr(zi, LIGHT_DIAG)
        stats["light_diag_added"] = 1
    if outer:
        zi = zipfile.ZipInfo("versionswap/screen/impl/SettingsScreenNew.class")
        zi.compress_type = zipfile.ZIP_DEFLATED
        zout.writestr(zi, SETTINGS_UI_CLASS)
        stats["settings_ui"] = 1
    zout.close()
    zin.close()
    return buf.getvalue()


with open(SRC, "rb") as f:
    result = process_zip(f.read(), True)

tmp = OUT + ".new"
with open(tmp, "wb") as f:
    f.write(result)
os.replace(tmp, OUT)

print("统计:", stats)
print("输出:", OUT, os.path.getsize(OUT), "bytes")
chk = zipfile.ZipFile(OUT)
print("完整性:", chk.testzip(), "| 条目数:", len(chk.namelist()))
m = json.loads(chk.read("fabric.mod.json").decode("utf-8"))
print("custom:", m.get("custom"))

# 重建后自动做去 Via 命名（幂等）
import subprocess, sys
subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "rename_via.py"), "--inplace"], check=True)
