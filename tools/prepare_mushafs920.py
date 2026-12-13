#!/usr/bin/env python3
"""Prepare private Taj/Gaba assets from the two exact user-provided QUL bundles.
No network, no font redistribution, no changes to existing Qudratullah assets.
DOCX ayah lines are retained verbatim; DB supplies line and verse references.
"""
import collections, hashlib, io, json, pathlib, sqlite3, sys, tempfile, zipfile
from xml.etree import ElementTree as ET
ROOT=pathlib.Path(__file__).resolve().parents[1]
OUT=ROOT/'app/src/main/assets/mushafs920'
PIN=ROOT/'tools/mushafs920-hashes.json'
PIN_SHA='45dec485487bb8724046ab1d8f5f6484aaf3866d9555ea2177cf419c8603761e'
BUNDLES={'taj':'82d70532fd0d5bea55ff2699b758813b5717ec52f6c8409bf62f61930cfbcb1e','gaba':'89f752791342d950201226762001e70f59807f6b75c5c8631b68e989632705bc'}
SPECS={'taj':(847,13,27,10995),'gaba':(1890,9,2,17004)}
NS={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
def sha(b): return hashlib.sha256(b).hexdigest()
def require(x,msg):
    if not x: raise ValueError(msg)
def nested(z, suffix):
    names=[n for n in z.namelist() if n.endswith(suffix)]
    require(len(names)==1,'Missing or ambiguous '+suffix)
    return zipfile.ZipFile(io.BytesIO(z.read(names[0])))
def query(z,suffix,sql):
    with nested(z,suffix) as zz, tempfile.TemporaryDirectory() as tmp:
        names=zz.namelist(); require(len(names)==1,'Unexpected database archive')
        path=pathlib.Path(tmp)/'source.db'; path.write_bytes(zz.read(names[0]))
        with sqlite3.connect(path) as c:
            require(c.execute('pragma integrity_check').fetchone()[0]=='ok','SQLite integrity')
            return c.execute(sql).fetchall()
def compact(s): return ''.join(s.split())
def dump(obj): return json.dumps(obj,ensure_ascii=False,separators=(',',':'),sort_keys=True).encode('utf-8')
def generate(src):
    found={}
    for path in src.glob('qul-bundle*.zip'):
        digest=sha(path.read_bytes())
        for key,pin in BUNDLES.items():
            if digest==pin: found[key]=path
    require(set(found)==set(BUNDLES),'Keep both original QUL ZIPs in Downloads (qul-bundle*.zip).')
    files={}
    with zipfile.ZipFile(found['taj']) as taj, zipfile.ZipFile(found['gaba']) as gaba:
        for z in (taj,gaba): require(z.testzip() is None,'Corrupt QUL ZIP')
        words=query(taj,'word-by-word/indopak-nastaleeq.db.zip','select id,location,surah,ayah,word,text from words order by id')
        digital=query(gaba,'digital-khatt-indopak.db.zip','select id,location,surah,ayah,word,text from words order by id')
        ayahs=query(taj,'ayah-by-ayah/indopak-nastaleeq.db.zip','select id,verse_key,surah,ayah,text from verses order by id')
        require(len(words)==len(digital)==83668 and len(ayahs)==6236,'Unexpected text counts')
        require(all(a[:5]==b[:5] for a,b in zip(words,digital)),'Digital word mapping differs')
        refs={(s,a):i for i,k,s,a,t in ayahs}; require(len(refs)==6236,'Verse references')
        require(all(w[0]==i and w[5] and (w[2],w[3]) in refs for i,w in enumerate(words,1)),'Word sequence')
        with nested(taj,'/font.ttf.zip') as f:
            require(sha(f.read('font.ttf'))=='a6463e24e36651404e9eff52dae26e18e9ef0718eb620636a66a20026a75c563','Font mismatch')
        require(sha((ROOT/'app/src/main/assets/indopak/font.ttf').read_bytes())=='a6463e24e36651404e9eff52dae26e18e9ef0718eb620636a66a20026a75c563','Existing font missing or different')
        for edition,z,db in [('taj',taj,'indopak-13-lines-taj-company.db.zip'),('gaba',gaba,'indopak-9-lines-gaba.db.zip')]:
            total,limit,expected_diff,expected_rows=SPECS[edition]
            rows=query(z,db,'select page_number,line_number,line_type,is_centered,first_word_id,last_word_id,surah_number from pages order by page_number,line_number')
            require(len(rows)==expected_rows,'Layout record count')
            bypage=collections.defaultdict(list)
            for row in rows: bypage[row[0]].append(row)
            require(set(bypage)==set(range(1,total+1)),'Page coverage')
            idx={'pages':{},'verses':{},'differences':[]}; pos=1; headers=[]; bismillah=0
            with nested(z,'/pages.zip') as docs:
                require(set(docs.namelist())=={f'{p}.docx' for p in range(1,total+1)},'DOCX page coverage')
                for p in range(1,total+1):
                    rows=bypage[p]; require([r[1] for r in rows]==list(range(1,len(rows)+1)) and len(rows)<=limit,'Line numbering')
                    with zipfile.ZipFile(io.BytesIO(docs.read(f'{p}.docx'))) as doc:
                        root=ET.fromstring(doc.read('word/document.xml'))
                        texts=[''.join(t.text or '' for t in par.findall('.//w:t',NS)) for par in root.findall('.//w:p',NS)]
                    texts=[t for t in texts if t.strip()]
                    require(len(texts)==sum(r[2]=='ayah' for r in rows),f'{edition} {p}: DOCX line count')
                    it=iter(texts); lines={}; spans={}; first=None; last=None; differences=[]
                    for _,l,kind,center,a,b,s in rows:
                        line={'type':kind,'centered':bool(center)}
                        if kind=='surah_name':
                            require(isinstance(s,int) and 1<=s<=114,'Surah heading');headers.append(s);line['surah_number']=s
                        elif kind=='basmallah': bismillah+=1
                        elif kind=='ayah':
                            require(a==pos and a<=b<=len(words),'Non-contiguous word range');pos=b+1
                            chunk=words[a-1:b]; lo=refs[chunk[0][2:4]]; hi=refs[chunk[-1][2:4]]
                            txt=next(it); require(txt.strip(),'Empty DOCX line');line['data']=[txt];line['first_word_id']=a;line['last_word_id']=b
                            spans[str(l)]=[lo,hi];first=lo if first is None else first;last=hi
                            for g in range(lo,hi+1): idx['verses'].setdefault(ayahs[g-1][1],p)
                            dbtext=' '.join(w[5] for w in chunk)
                            if compact(txt)!=compact(dbtext):
                                differences.append(l);idx['differences'].append({'page':p,'line':l,'first':lo,'last':hi,'docx':txt,'word_db':dbtext})
                        else: raise ValueError('Unknown line type '+kind)
                        lines[str(l)]=line
                    require(first is not None and last is not None,'Empty page')
                    idx['pages'][str(p)]={'first':first,'last':last,'lines':spans,'differences':differences}
                    files[f'{edition}/pages/{p}.json']=dump({'page':p,'lines':lines})
            require(pos==83669 and headers==list(range(1,115)) and len(idx['verses'])==6236,'Incomplete Quran coverage')
            require(len(idx['differences'])==expected_diff,'Source differences changed')
            require(bismillah==(112 if edition=='taj' else 1),'Unexpected basmallah rows')
            files[f'{edition}/index.json']=dump(idx)
            print(f'{edition}: {total} pages, {len(headers)} surahs, 6236 ayahs, 83668 word IDs, {expected_diff} DOCX/DB differences, {bismillah} separate basmallah rows.')
        # Preserve source metadata, but not the Digital Khatt font or incompatible text in release assets.
        files['sources.txt']=(taj.read('README.md')+b'\n'+gaba.read('README.md'))
    hashes={k:sha(v) for k,v in sorted(files.items())}
    require(sha(PIN.read_bytes())==PIN_SHA,'Pinned manifest changed')
    require(json.loads(PIN.read_text())==hashes,'Generated asset hashes differ from pinned release')
    for name,data in files.items():
        path=OUT/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
    verify()
def verify():
    require(sha(PIN.read_bytes())==PIN_SHA,'Pinned manifest changed')
    hashes=json.loads(PIN.read_text()); actual={str(p.relative_to(OUT)):sha(p.read_bytes()) for p in OUT.rglob('*') if p.is_file()}
    require(actual==hashes,'New mushaf assets missing or changed; run tools/prepare_mushafs920.py with Downloads folder')
    print(f'Triple Mushaf: {len(hashes)} new assets verified against SHA-256 manifest.')
if __name__=='__main__':
    try:
        if '--verify' in sys.argv: verify()
        else: generate(pathlib.Path(sys.argv[1]).expanduser() if len(sys.argv)>1 else pathlib.Path.home()/'storage/downloads')
    except (OSError,ValueError,KeyError,sqlite3.Error,zipfile.BadZipFile,ET.ParseError) as e: sys.exit('Mushaf preparation FAILED: '+str(e))
