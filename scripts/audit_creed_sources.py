"""Index only transcripts whose audio is in creed; retrieve comparison passages.

Lexical scores are a navigation aid, never a semantic completeness percentage.
"""
from pathlib import Path
from collections import Counter, defaultdict
import argparse, csv, hashlib, json, math, re, subprocess, unicodedata

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--external-speech-root', type=Path,
                    help='Optionally match creed/*.mp3 against output/*.txt in an external archive.')
args = parser.parse_args()
SPEECH = args.external_speech_root
DEST = ROOT / 'brochures/symbol/build/source-audit'
DEST.mkdir(parents=True, exist_ok=True)
norm = lambda s: unicodedata.normalize('NFC', s).casefold()
stop = set('который которая которые этого потому когда чтобы просто только очень такой такая такие наши ваше если даже будет было быть есть этом того себя меня него они она оно или как это что для так вот там тут уже еще всё все как его при над под без про нам вам нас вас кто где чем нет них ему мне мой мои сам раз тоже более надо него этой эти этих почему поэтому тогда теперь значит вообще именно конечно действительно говорится говорить сказал давайте'.split())

def tokens(t):
    words = re.findall('[а-яё]{4,}',norm(t).replace('ё','е'))
    return [w[:6] if len(w)>6 else w for w in words if w not in stop]

raw = subprocess.run(['pdftotext','-layout','-enc','UTF-8',str(ROOT/'brochures/symbol/original/symbol.pdf'),'-'],capture_output=True,check=True).stdout.decode('utf-8').replace('\r','')
pages = raw.split('\f')[:126]
windows=[]
for pno, text in enumerate(pages,1):
    words=text.split()
    for start in range(0,len(words),75):
        t=' '.join(words[start:start+150])
        if t: windows.append(dict(page=pno,text=t,tf=Counter(tokens(t))))
df=Counter()
for w in windows:df.update(w['tf'].keys())
idf={t:math.log(1+(len(windows)-n+0.5)/(n+0.5)) for t,n in df.items()}
inv=defaultdict(list)
for i,w in enumerate(windows):
    for t in w['tf']:inv[t].append(i)
selected_inputs=[]
if SPEECH:
    transcripts=list((SPEECH/'output').glob('*.txt'))
    for audio in (SPEECH/'creed').glob('*.mp3'):
        matched=[p for p in transcripts if norm(p.stem)==norm(audio.stem)]
        assert len(matched)==1,(audio,matched)
        p=matched[0]
        n=re.search(r'(?:№\s*|беседа\s+)(\d+)',p.stem,re.I)
        number=int(n[1]) if n else (14 if 'Иерусалим' in p.stem else 0)
        selected_inputs.append((number,str(audio),p))
else:
    corpus=ROOT/'brochures/symbol/transcripts'
    with (corpus/'index.csv').open(encoding='utf-8-sig',newline='') as index:
        for row in csv.DictReader(index):
            p=corpus/row['file']
            assert hashlib.sha256(p.read_bytes()).hexdigest()==row['sha256'],p
            selected_inputs.append((int(row['meeting']),row['original_audio'],p))
    transcripts=[item[2] for item in selected_inputs]
assert selected_inputs, 'No source transcripts found'
records=[]
for number,audio,p in selected_inputs:
    lines=p.read_text(encoding='utf-8-sig').splitlines()
    chunks=[];buffer=[];start=1
    for lineno,line in enumerate(lines,1):
        if not buffer:start=lineno
        buffer.append(re.sub(r'^\[SPEAKER_\d+\]\s*','',line))
        if len(' '.join(buffer).split())>=130 or lineno==len(lines):
            text=' '.join(buffer);query=Counter(tokens(text));scores=Counter()
            for t in query:
                for i in inv.get(t,[]):scores[i]+=idf[t]*min(query[t],2)
            top=scores.most_common(3)
            total=sum(idf.get(t,3.5)*min(f,2) for t,f in query.items())
            chunks.append(dict(lines=[start,lineno],text=text,lexical_score=top[0][1]/total if top and total else 0,
                               brochure=[dict(page=windows[i]['page'],text=windows[i]['text'],score=round(score/total,4)) for i,score in top]))
            buffer=[]
    records.append(dict(number=number,audio=str(audio),transcript=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest(),lines=len(lines),words=len(re.sub(r'\[SPEAKER_\d+\]','', '\n'.join(lines)).split()),chunks=chunks))
records.sort(key=lambda r:r['number'])
selected={r['transcript'] for r in records}
duplicates=[]
for p in transcripts:
    if str(p) not in selected:
        h=hashlib.sha256(p.read_bytes()).hexdigest()
        for r in records:
            if h==r['sha256']:duplicates.append(dict(path=str(p),same_as=r['transcript']))
report=dict(audio_count=len(records),transcript_count=len(transcripts),matched_count=len(records),duplicates=duplicates,
            excluded_from_primary_corpus=[str(p) for p in transcripts if str(p) not in selected],records=records,
            caution='Lexical matching cannot establish semantic presence or absence; manual review required.')
(DEST/'retrieval.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
for r in records:
    print(f"{r['number']:02d} | {r['words']} words | {len(r['chunks'])} chunks | {Path(r['transcript']).name}")
print('Matched',len(records),'duplicate transcripts',len(duplicates))
