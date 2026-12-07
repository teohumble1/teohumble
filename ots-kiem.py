#!/usr/bin/env python3
"""Kiểm .ots (OpenTimestamps) tự viết, chỉ stdlib. Dùng: python3 -I ots-kiem.py <file.manifest.ots> <file.manifest>
In ra các xác nhận Bitcoin: chiều cao block + merkle root mong đợi (hex, thứ tự header).
Với --header <height>=<80-byte-hex> (lặp được) thì so với merkle root của header đó."""
import sys, hashlib
HDR = b'\x00OpenTimestamps\x00\x00Proof\x00\xbf\x89\xe2\xe8\x84\xe8\x92\x94'
BTC = bytes.fromhex('0588960d73d71901')
def vu(d, i):
    r = s = 0
    while True:
        c = d[i]; i += 1; r |= (c & 0x7f) << s; s += 7
        if not c & 0x80: return r, i
def vb(d, i):
    n, i = vu(d, i); return d[i:i+n], i+n
def walk(d, i, msg, out):
    while True:
        t = d[i]; i += 1
        if t == 0xff:
            i = walk(d, i, msg, out); continue   # nhánh phụ, rồi tiếp mục cuối
        if t == 0x00:
            tag = d[i:i+8]; i += 8; pl, i = vb(d, i)
            if tag == BTC: out.append((vu(pl, 0)[0], msg))
            return i
        if t == 0x08: msg = hashlib.sha256(msg).digest()
        elif t == 0xf0: a, i = vb(d, i); msg = msg + a
        elif t == 0xf1: a, i = vb(d, i); msg = a + msg
        else: raise ValueError('op la %02x' % t)
        # tiếp tục chuỗi cùng nhánh
def main():
    a = sys.argv[1:]; hdrs = {}
    while '--header' in a:
        k = a.index('--header'); h, x = a[k+1].split('='); hdrs.setdefault(int(h), []).append(bytes.fromhex(x)); del a[k:k+2]
    ots, man = a
    d = open(ots, 'rb').read(); assert d.startswith(HDR), 'sai header'
    assert d[31] == 1 and d[32] == 8, 'phien ban/op'
    dig = d[33:65]; assert hashlib.sha256(open(man, 'rb').read()).digest() == dig, 'manifest KHONG khop digest'
    out = []; walk(d, 65, dig, out)
    if not out: print('CHUA co xac nhan Bitcoin (pending)'); return 2
    rc = 0
    for h, root in out:
        print('block', h, 'merkle_root(header-order)=', root.hex())
        for hx in hdrs.get(h, []):
            ok = len(hx) == 80 and hx[36:68] == root
            print('  header', hashlib.sha256(hashlib.sha256(hx).digest()).digest()[::-1].hex(), 'KHOP' if ok else 'LECH'); rc |= (not ok)
    return rc
sys.exit(main())
