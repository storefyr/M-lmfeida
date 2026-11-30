#!/usr/bin/env python3
# merge-jars.py OUT.jar IN1.jar [IN2.jar ...]
# Pakker flere jar-filer sammen til én (første vinder ved dubletter).
# Bruges til at samle stabil Mindustry v160.8's tynde jar'er
# (Mindustry.jar + dependencies.jar + assets.jar) til én kørebar jar.
import sys
import zipfile

out = sys.argv[1]
seen = set()
count = 0
with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as zo:
    for path in sys.argv[2:]:
        with zipfile.ZipFile(path) as zi:
            for item in zi.infolist():
                if item.is_dir():
                    continue
                if item.filename in seen:
                    continue
                seen.add(item.filename)
                zo.writestr(item, zi.read(item.filename))
                count += 1
print('merged %d entries -> %s' % (count, out))
