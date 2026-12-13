#!/usr/bin/env python3
"""Read-only cumulative release checks. Does not sign, build or edit assets."""
from pathlib import Path
import hashlib, json, re, sys
from xml.etree import ElementTree as ET
from verify_indopak import verify
from prepare_mushafs920 import verify as verify_mushafs920
ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / 'app'
def require(ok, message):
    if not ok: raise ValueError(message)
def main():
    verify()
    verify_mushafs920()
    source = json.loads((ROOT/'tools/indopak-asset-hashes.json').read_text())
    raw = (APP/'src/main/res/raw/quran_hashes90.txt').read_bytes()
    expected = ''.join(f'{k}\t{v}\n' for k,v in sorted(source.items())).encode('ascii')
    require(raw == expected, 'Runtime manifest differs from pinned build manifest')
    java = (APP/'src/main/java/com/mrvisiontech/quran/QuranAssetAudit.java').read_text()
    require('"'+hashlib.sha256(raw).hexdigest()+'"' in java, 'Runtime manifest pin mismatch')
    gradle = (APP/'build.gradle').read_text()
    require("applicationId 'com.mrvisiontech.quran'" in gradle and "versionCode 87; versionName '9.2.0'" in gradle, 'Release metadata mismatch')
    ns = '{http://schemas.android.com/apk/res/android}'
    manifest = ET.parse(APP/'src/main/AndroidManifest.xml').getroot()
    application = manifest.find('application')
    require(application.get(ns+'usesCleartextTraffic') == 'false', 'Cleartext traffic not disabled')
    for tag in ('service','provider'):
        require(all(x.get(ns+'exported')=='false' for x in application.findall(tag)), 'Unexpected exported '+tag)
    xml = list((APP/'src/main').rglob('*.xml'))
    for path in xml: ET.parse(path)
    print(f'Release preflight passed: runtime hash manifest, package/version, manifest restrictions and {len(xml)} XML files.')
if __name__ == '__main__':
    try: main()
    except (OSError, ValueError, KeyError, TypeError, ET.ParseError) as exc: sys.exit('Release preflight FAILED: '+str(exc))
