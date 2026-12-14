#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Models for the observed E38 lookup helper *numeric* behavior.

Only the observed power-of-two-plus-one dimensions and normalized uint16
inputs are accepted. These functions do not encode physical units, activation,
safety limits, or proposed calibration changes.
"""
from struct import unpack_from
from ppc_flow import signed, MASK, mask_ppc


def _trunc(n, shift):
    return (abs(n) >> shift) * (-1 if n < 0 else 1)


def _shift(count):
    if count not in (9,17,33,65):
        raise ValueError("unsupported lookup count")
    return 16 - (count-1).bit_length() + 1


def signed_curve(image, header, axis):
    if not 0<=axis<=65535 or header<0:
        raise ValueError("invalid axis or header")
    count=unpack_from(">H",image,header)[0]
    sh=_shift(count)
    i,frac=divmod(axis,1<<sh)
    a,b=unpack_from(">hh",image,header+2+2*i)
    return a+_trunc((b-a)*frac,sh)


def signed_byte_map(image, header, x, y):
    if not 0<=x<=65535 or not 0<=y<=65535 or header<0:
        raise ValueError("invalid axis or header")
    nx,ny,f=unpack_from(">BBB",image,header)
    sx,sy=_shift(nx),_shift(ny)
    scale=8-f
    if not 0<=scale<=sx:
        raise ValueError("unsupported cell scale")
    ix,fx=divmod(x,1<<sx); iy,fy=divmod(y,1<<sy)
    a,b=unpack_from(">bb",image,header+3+iy*nx+ix)
    c,d=unpack_from(">bb",image,header+3+(iy+1)*nx+ix)
    lo=(a<<scale)+_trunc((b-a)*fx,sx-scale)
    hi=(c<<scale)+_trunc((d-c)*fx,sx-scale)
    product=(hi-lo)*fy
    if not -(1<<31)<=product<(1<<31):
        raise ValueError("model excludes overflow outside observed context")
    return lo+_trunc(product,sy)


def emulate_raw(image, entry, args, step_limit=100):
    """Independent tiny raw-word interpreter of the *observed helper subset*.

    Unsupported instructions, invalid memory and overflow fallback outside the
    validated input domain fail closed. No host/vehicle hardware access.
    """
    r=[0]*32
    r[3:3+len(args)]=[v&MASK for v in args]
    ca=so=0
    cr=[0]*32
    def compare(a,b,field=0):
        cr[4*field:4*field+4]=[int(a<b),int(a>b),int(a==b),so]
    pc=entry
    for _ in range(step_limit):
        w=unpack_from(">I",image,pc)[0]
        op=w>>26; rt,ra,rb=(w>>21)&31,(w>>16)&31,(w>>11)&31
        xo=(w>>1)&1023
        disp=signed(w,16)
        nextpc=pc+4
        def put(i,x): r[i]=x&MASK
        if w==0x4e800020:
            return signed(r[3],32)
        elif w==0x7c000400:
            ca=so=0  # mcrxr cr0 clears XER status; CR0 overwritten by mullwo.
        elif op in (14,15):
            put(rt,(r[ra] if ra else 0)+disp*(65536 if op==15 else 1))
        elif op==8:
            put(rt,disp-r[ra])
        elif op==13:
            n=r[ra]+(disp&MASK); ca=int(n>MASK)
            put(rt,n); compare(signed(r[rt],32),0)
        elif op==21:
            sh=rb
            v=r[rt]
            put(ra,((v<<sh)|(v>>(32-sh)))&mask_ppc((w>>6)&31,(w>>1)&31))
        elif op in (10,11):
            b=w&65535 if op==10 else disp
            compare(r[ra] if op==10 else signed(r[ra],32),b,(w>>23)&7)
        elif op in (34,40,41,42):
            address=(r[ra] if ra else 0)+disp
            fmt={34:">B",40:">H",41:">H",42:">h"}[op]
            if address<0: raise ValueError("negative address")
            put(rt,unpack_from(fmt,image,address)[0])
            if op==41: put(ra,address)
        elif op in (24,25):
            put(ra,r[rt]|((w&65535)<<(16 if op==25 else 0)))
        elif op in (26,27):
            put(ra,r[rt]^((w&65535)<<(16 if op==27 else 0)))
        elif op==18 and not w&3:
            nextpc=pc+signed(w&0x03fffffc,26)
        elif op==16 and not w&3:
            bo,bi=(w>>21)&31,(w>>16)&31
            if bo not in (4,12):
                raise ValueError(f"unsupported branch BO {bo}")
            if bool(cr[bi])==(bo==12):
                nextpc=pc+signed(w&0xfffc,16)
        elif op==31:
            if xo==0:
                compare(signed(r[ra],32),signed(r[rb],32),(w>>23)&7)
            elif xo in (279,311):
                addr=(r[ra] if ra else 0)+r[rb]
                put(rt,unpack_from(">H",image,addr)[0])
                if xo==311: put(ra,addr)
            elif xo==459:
                if not r[rb]: raise ValueError("divide by zero")
                put(rt,r[ra]//r[rb])
            elif xo==26: put(ra,32-r[rt].bit_length())
            elif xo==24:
                sh=r[rb]&63
                put(ra,0 if sh>=32 else r[rt]<<sh)
            elif xo==536:
                sh=r[rb]&63
                put(ra,0 if sh>=32 else r[rt]>>sh)
            elif xo in (792,824):
                sh=rb if xo==824 else min(r[rb]&63,32)
                n=signed(r[rt],32)
                ca=int(n<0 and bool(n&((1<<sh)-1)))
                put(ra,n>>sh)
            elif xo==40: put(rt,r[rb]-r[ra])
            elif xo==266: put(rt,r[ra]+r[rb])
            elif xo==138:
                n=r[ra]+r[rb]+ca
                put(rt,n); ca=int(n>MASK)
            elif xo in (235,747):
                n=signed(r[ra],32)*signed(r[rb],32)
                put(rt,n)
                if xo==747:
                    so=int(not -(1<<31)<=n<(1<<31))
                    compare(signed(r[rt],32),0)
            elif xo in (954,922): put(ra,signed(r[rt],8 if xo==954 else 16))
            else: raise ValueError(f"unsupported XO {xo} at {pc:#x}")
        else: raise ValueError(f"unsupported word {w:08x} at {pc:#x}")
        pc=nextpc
    raise ValueError("instruction budget exceeded")

def linear_u16(value, low, high):
    """Clamp then floor a normalized unsigned input to the 16-bit fraction."""
    if not 0<=value<=65535 or not 0<=low<high<=65535:
        raise ValueError("invalid normalization inputs")
    if value<=low: return 0
    if value>=high: return 65535
    return ((value-low)<<16)//(high-low)


def signed_blend(a, b, fraction):
    """Observed signed-word blend with unsigned 16-bit fraction, raw units."""
    if not -32768<=a<=32767 or not -32768<=b<=32767 or not 0<=fraction<=65535:
        raise ValueError("invalid blend inputs")
    return a+_trunc((b-a)*fraction,16)
