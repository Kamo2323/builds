"""Cuts the three long field recordings to the pieces that mix.py uses. Needs ffmpeg. python sound/cut.py"""
import subprocess
from pathlib import Path
R=Path('downloads/sound'); A=Path('assets_sound'); A.mkdir(exist_ok=True)
def ff(*a): subprocess.run(['ffmpeg','-v','error','-y',*map(str,a)],check=True)
def main():
    g=';'.join(f'[0]atrim={a}:{a+10},asetpts=PTS-STARTPTS[p{i}]' for i,a in enumerate((23,132,263,52)))+';[p0][p1][p2][p3]concat=n=4:v=0:a=1'
    ff('-i',R/'prostoriTisineNUK17april201316051.flac','-filter_complex',g,'-c:a','flac',A/'reading_room_ljubljana_parts.flac')
    ff('-ss',20,'-t',20,'-i',R/'nightingaleflooredit.mp3','-c:a','flac','-sample_fmt','s16',A/'creaky_floor_potsdam_20s_to_40s.flac')
    ff('-ss',5,'-t',40,'-i',R/'CAPSValleyTraoueroBlackbirdsong.wav','-c:a','flac',A/'blackbird_tregastel_5s_to_45s.flac')
    for p in R.glob('R1*.wav'): (A/p.name).write_bytes(p.read_bytes())
if __name__=='__main__': main()
