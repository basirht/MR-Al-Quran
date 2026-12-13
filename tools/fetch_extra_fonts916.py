#!/usr/bin/env python3
"""Build-time only: fetch fonts and their redistribution notices from upstream.
No runtime downloads, no credentials, and no changes to Indo-Pak assets.
"""
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import quote
import time, io, zipfile, hashlib

ASSETS=Path(__file__).resolve().parents[1]/'app/src/main/assets'
BASE='https://raw.githubusercontent.com/google/fonts/main/ofl/'
FONTS=[
 ('poppins','Poppins-Regular.ttf','english/1'),
 ('inter','Inter[opsz,wght].ttf','english/2'),
 ('lora','Lora[wght].ttf','english/3'),
 ('cinzel','Cinzel[wght].ttf','english/4'),
 ('playfairdisplay','PlayfairDisplay[wght].ttf','english/5'),
 ('amiri','Amiri-Regular.ttf','calligraphy/1'),
 ('reemkufi','ReemKufi[wght].ttf','calligraphy/2'),
 ('gulzar','Gulzar-Regular.ttf','calligraphy/3'),
 ('notonastaliqurdu','NotoNastaliqUrdu[wght].ttf','calligraphy/4'),
]

def get(url):
    for attempt in range(3):
        try:
            with urlopen(Request(url,headers={'User-Agent':'MR-Al-Quran-build'}),timeout=40) as response:
                data=response.read(20_000_001)
            if not data or len(data)>20_000_000: raise ValueError('Invalid download length: '+url)
            return data
        except Exception:
            if attempt==2: raise
            time.sleep(2**attempt)

def install(stem,font,license):
    if len(font)<1000 or font[:4] not in (b'\x00\x01\x00\x00',b'OTTO',b'true'):
        raise ValueError('Invalid font: '+stem)
    if b'OPEN FONT LICENSE' not in license.upper():
        raise ValueError('Expected OFL license: '+stem)
    path=ASSETS/stem
    path.parent.mkdir(parents=True,exist_ok=True)
    path.with_suffix('.ttf').write_bytes(font)
    path.with_name(path.name+'-OFL.txt').write_bytes(license)
    print('Installed '+stem+' with license')

def main():
    for family,filename,dest in FONTS:
        install(dest,get(BASE+family+'/'+quote(filename)),get(BASE+family+'/OFL.txt'))
    # Use the author's release directory, not an unverified third-party font mirror.
    with zipfile.ZipFile(io.BytesIO(get('https://codeload.github.com/potasiyam/Kalpurush/zip/refs/heads/master'))) as z:
        candidates=[n for n in z.namelist() if '/release/' in n and n.lower().endswith('.ttf')]
        preferred=[n for n in candidates if '0.258' in n and 'kalpurush' in n.lower()]
        candidates=preferred or candidates
        if len(candidates)!=1: raise ValueError('Ambiguous Kalpurush release font: '+repr(candidates))
        license=[n for n in z.namelist() if n.count('/')==1 and n.endswith('/LICENSE')]
        if len(license)!=1: raise ValueError('Kalpurush license not found')
        install('bangla/8',z.read(candidates[0]),z.read(license[0]))

def digital_khatt_preview():
    # Optional, preview only; never silently substitute the original Quran font.
    try:
        data=get('https://static-cdn.tarteel.ai/qul/fonts/dk/DigitalKhattIndoPak.otf')
        if hashlib.md5(data).hexdigest()!='748ab21a05917b46daafffa3e6b5d487':
            raise ValueError('QUL published file checksum mismatch')
        notice=get('https://raw.githubusercontent.com/DigitalKhatt/indopakfont/main/LICENSE')
        install('calligraphy/digital-khatt-preview',data,notice)
    except Exception as exc:
        print('Optional Digital Khatt preview unavailable: '+str(exc))

if __name__=='__main__':
    main()
    digital_khatt_preview()
    # Optional Bengali fonts. Never silently label a fallback as an installed font.
    try:
        base='https://raw.githubusercontent.com/qnabangla/font-solaimanlipi/main/'
        install('bangla/9',get(base+'SolaimanLipi.ttf'),get(base+'LICENSE'))
    except Exception as exc:
        print('Optional SolaimanLipi unavailable: '+str(exc))
    # Siyam Rupali 1.070 is GPL-3.0, but the author's published editable
    # source is named 1.064.vtp. Leave disabled pending matching source.
    print('Siyam Rupali deferred: corresponding GPL source not verified')
