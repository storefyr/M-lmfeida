#!/usr/bin/env python3
# merge-jars.py OUT.jar IN1.jar [IN2.jar ...]
#   --exclude NAVN     spring entry med dette navn over (første match vinder i øvrigt)
#   --add FIL=ENTRY    læg en ekstra fil ind i jar'en under ENTRY-navnet
# Pakker flere jar-filer sammen til én. Bruges til at samle stabil Mindustry
# v160.8's tynde jar'er (Mindustry.jar + dependencies.jar + assets.jar) plus
# vores egenbyggede libsdl-arcarm64.so.
import sys
import zipfile

args = sys.argv[1:]
out = args[0]
inputs = []
excludes = set()
adds = []
i = 1
while i < len(args):
    a = args[i]
    if a == '--exclude' and i + 1 < len(args):
        excludes.add(args[i + 1]); i += 2
    elif a == '--add' and i + 1 < len(args):
        f, e = args[i + 1].split('=', 1)
        adds.append((f, e)); i += 2
    else:
        inputs.append(a); i += 1

seen = set()
count = 0
with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as zo:
    for path in inputs:
        with zipfile.ZipFile(path) as zi:
            for item in zi.infolist():
                if item.is_dir() or item.filename in excludes:
                    continue
                if item.filename in seen:
                    continue
                seen.add(item.filename)
                zo.writestr(item, zi.read(item.filename))
                count += 1
    for f, e in adds:
        if e in seen:
            continue
        seen.add(e)
        zo.write(f, e)
        count += 1
print('merged %d entries -> %s' % (count, out))
