import subprocess, re, json, sys
B = json.load(open('/home/claude/pilots/s2_batches.json'))['batches']
def gaps(f, db=-40, d=0.35):
    r = subprocess.run(['ffmpeg','-i',f,'-af',f'silencedetect=noise={db}dB:d={d}','-f','null','-'],capture_output=True,text=True).stderr
    s = [float(x) for x in re.findall(r'silence_start: ([\d.]+)', r)]
    e = [float(x) for x in re.findall(r'silence_end: ([\d.]+)', r)]
    m = re.search(r'Duration: (\d+):(\d+):([\d.]+)', r)
    dur = int(m.group(1))*3600 + int(m.group(2))*60 + float(m.group(3))
    return list(zip(s, e)), dur
def split_file(f, keys, prefix, outdir):
    g, dur = gaps(f); n = len(keys)
    g = [x for x in g if x[0] > 0.5 and x[1] < dur - 0.3]
    L = sorted(g, key=lambda x: x[1]-x[0], reverse=True)
    top = sorted(L[:n-1])
    gap_ok = (L[n-2][1]-L[n-2][0], L[n-1][1]-L[n-1][0] if len(L) >= n else 0)
    cuts = [0] + [(a+c)/2 for a, c in top] + [dur]
    for k, key in enumerate(keys):
        subprocess.run(['ffmpeg','-v','error','-y','-i',f,'-ss',f'{cuts[k]:.3f}','-to',f'{cuts[k+1]:.3f}','-c:a','libmp3lame','-q:a','2',f'{outdir}/{prefix}{key}.mp3'],check=True)
    return gap_ok
if __name__ == '__main__':
    for i, b in enumerate(B):
        print(i, b['series'], split_file(f'/home/claude/pilots/s2aud/raw/s2_{i:02d}.mp3', b['keys'], b['series']+'_', '/home/claude/pilots/s2aud/seg'))
