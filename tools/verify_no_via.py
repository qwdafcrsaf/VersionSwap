# -*- coding: utf-8 -*-
"""去 ViaVersion 后的引用一致性校验。"""
import zipfile, io, json, struct, collections, re

P = r"C:/Users/Xi_Yan/Desktop/版本转换/VersionSwap-26.1.2.jar"
SIZES={7:3,8:3,16:3,19:3,20:3,15:4,3:5,4:5,9:5,10:5,11:5,12:5,17:5,18:5,5:9,6:9}
def utf8s(d):
    c=struct.unpack('>H',d[8:10])[0]; i=10; idx=1; o=[]
    while idx<c:
        t=d[i]
        if t==1:
            l=struct.unpack('>H',d[i+1:i+3])[0]; o.append(d[i+3:i+3+l]); i+=3+l
        else:
            i+=SIZES[t]
            if t in (5,6): idx+=1
        idx+=1
    return o

z=zipfile.ZipFile(P); names=z.namelist(); nset=set(names)
m=json.loads(z.read('fabric.mod.json').decode('utf-8'))
print('== 基本 ==')
print('id/ver:', m['id'], m['version'], '| custom:', m.get('custom'))
print('provides:', m['provides'], '| breaks:', m['breaks'])
print('icon:', m['icon'] in nset, '| accessWidener:', m['accessWidener'] in nset)
print('jars 全部存在:', all(j['file'] in nset for j in m['jars']))
print('entrypoint 类:', [(c, c.replace('.','/')+'.class' in nset) for v in m['entrypoints'].values() for c in v])

print('\n== mixin 配置 ==')
for cfg in m['mixins']:
    c=json.loads(z.read(cfg).decode('utf-8'))
    pkg=c.get('package','').replace('.','/')
    lst=c.get('mixins',[])+c.get('client',[])+c.get('server',[])
    miss=[x for x in lst if pkg+'/'+x.replace('.','/')+'.class' not in nset]
    print(cfg, '| package:', c.get('package'), '| 条目:', len(lst), '| 缺失:', len(miss), miss[:5])
    if c.get('plugin'):
        print('  plugin:', c['plugin'], '存在:', c['plugin'].replace('.','/')+'.class' in nset)

print('\n== 补丁 mixin 的 target 与 ViaBackwards 类 ==')
d=z.read('versionswap/mixin/MixinProtocol26_2To26_1.class')
u=[s.decode('utf-8','replace') for s in utf8s(d)]
for s in u:
    if 'v26_2to26_1' in s or 'PacketWrapper' in s or 'api/type/Type' in s:
        print('  ', s)
print('  目标类存在:', any('Protocol26_2To26_1.class' in n for n in names))
print('  PacketWrapper 类存在:', any(n.endswith('/api/protocol/packet/PacketWrapper.class') for n in names))
print('  Type 类存在:', any(n.endswith('/api/type/Type.class') for n in names))

print('\n== getCustomValue 键 ==')
cv=[s.decode('utf-8','replace') for n in names if n.endswith('.class') and n.startswith('versionswap/')
    for s in utf8s(z.read(n)) if b'implVersion' in s]
print('  代码里的键:', sorted(set(cv)))
print('  fabric.mod.json custom 键:', list(m.get('custom',{})))

print('\n== 内嵌 mod id 与依赖 ==')
ids=set(); deps=collections.defaultdict(list)
for n in names:
    if not (n.startswith('META-INF/jars/') and n.endswith('.jar')): continue
    try:
        inner=zipfile.ZipFile(io.BytesIO(z.read(n)))
        im=json.loads(inner.read('fabric.mod.json').decode('utf-8'))
    except Exception: continue
    mid=im.get('id'); ids.add(mid)
    for k in im.get('depends',{}): deps[mid].append(k)
ids.add(m['id'])
for k in m.get('depends',{}): deps[m['id']].append(k)
external={'minecraft','java','fabricloader'}
unresolved=[]
for owner,ks in deps.items():
    for k in ks:
        if k in external or k.startswith('fabric-'): continue
        if k not in ids: unresolved.append((owner,k))
print('  内嵌 mod 数:', len(ids)-1, '| 未解析依赖:', unresolved[:15])
print('  含 viaversion 字样的 id:', [i for i in ids if 'viaversion' in i.lower()])
