#!/usr/bin/env python3
# clone_badge.py - clone MIFARE Classic 1K vers une carte gen2/CUID via ACR122U (PC/SC)
# Pre-requis : pcscd lance + pilote ACS, et  pip install pyscard
# Le dump badge_original.mfd doit etre dans le meme dossier.

from smartcard.System import readers

with open('badge_original.mfd', 'rb') as f:
    data = f.read()
assert len(data) == 1024, f'dump = {len(data)} octets, attendu 1024'

rlist = readers()
if not rlist:
    raise SystemExit('Aucun lecteur PC/SC. Lance  sudo systemctl start pcscd  et verifie avec  pcsc_scan')
conn = rlist[0].createConnection()
conn.connect()
print('Lecteur :', rlist[0])

def t(apdu):
    _, s1, s2 = conn.transmit(list(apdu))
    return (s1, s2)

def load_key(k):                      # charge une cle en slot 0
    return t([0xFF, 0x82, 0x00, 0x00, 0x06] + list(k)) == (0x90, 0x00)

def auth(block, keytype):             # keytype 0x60 = cle A, 0x61 = cle B
    return t([0xFF, 0x86, 0x00, 0x00, 0x05, 0x01, 0x00, block, keytype, 0x00]) == (0x90, 0x00)

def wr(block, d16):                   # ecrit 16 octets dans un bloc
    return t([0xFF, 0xD6, 0x00, block, 0x10] + list(d16)) == (0x90, 0x00)

DEF = [0xFF] * 6                      # cle par defaut (etat carte propre)
KB  = [0x53, 0x66, 0x53, 0x64, 0x4c, 0x65]   # cle B custom du badge (secteur 0)

print('== Passe 1 : donnees + cles (auth cle par defaut), bloc 0 saute ==')
load_key(DEF)
echecs = []
for s in range(16):
    base = s * 4
    if not auth(base, 0x60):
        print(f'  secteur {s:2d} : auth defaut ECHOUE (secteur pas propre ?)')
        echecs.append(base)
        continue
    for b in range(base, base + 4):
        if b == 0:                    # UID -> passe 2
            continue
        blk = data[b*16:(b+1)*16]
        ok = wr(b, blk)
        if not ok:                    # un retry avec re-auth
            auth(base, 0x60)
            ok = wr(b, blk)
        print(f'  bloc {b:2d} : {"OK" if ok else "ECHEC"}')
        if not ok:
            echecs.append(b)

print('== Passe 2 : bloc 0 / UID ==')
load_key(KB)
if auth(0, 0x61):
    ok = wr(0, data[0:16]) or wr(0, data[0:16])
    print('  bloc 0 :', 'OK -> UID 21ec7e19' if ok
          else 'ECHEC -> bloc 0 verrouille (pas une CUID), il faut une gen1a')
    if not ok:
        echecs.append(0)
else:
    print('  bloc 0 : auth cle B ECHOUE')
    echecs.append(0)

print('---')
print('Termine.' if not echecs else f'Blocs en echec : {sorted(set(echecs))}')
