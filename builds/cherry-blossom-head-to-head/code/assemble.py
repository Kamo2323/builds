from pathlib import Path
import subprocess as sp, json, hashlib, shutil
import pipeline
work=Path('work')
out=Path('out')
pc=work/'pc_000_514.mp4'
parts=[pc,work/'astra_colab_515_549.mp4',work/'astra_colab_550_899.mp4']
final=out/'astra-cbc-final.mp4'
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def probe(p,n,ref=None):
    info=json.loads(sp.check_output(['ffprobe','-v','error','-select_streams','v','-show_streams','-show_packets','-show_data_hash','sha256','-of','json',str(p)]))
    v,=info['streams']
    fields='codec_name profile level codec_tag_string width height pix_fmt has_b_frames color_range color_space color_transfer color_primaries chroma_location field_order is_avc nal_length_size avg_frame_rate r_frame_rate time_base start_pts extradata_size extradata_hash'.split()
    spec={k:v[k] for k in fields}
    if ref:assert spec==ref, (spec,ref)
    assert v['codec_name']=='h264' and v['profile']=='High' and v['level']==41 and v['pix_fmt']=='yuv420p'
    assert v['color_range']=='tv' and all(v[k]=='bt709' for k in ('color_space','color_transfer','color_primaries'))
    assert v['time_base']=='1/30000' and v['duration_ts']==n*1000 and int(v['nb_frames'])==n
    pkts=info['packets']
    assert len(pkts)==n and 'K' in pkts[0]['flags']
    assert all(p['pts']==p['dts']==1000*i and p['duration']==1000 and 'C' not in p['flags'] for i,p in enumerate(pkts))
    print('headers and timeline pass',p,n,spec['extradata_hash'])
    return spec,[p['data_hash'] for p in pkts]
def scan(p,n):
    dest=work/(p.stem+'-black.txt')
    progress=work/(p.stem+'-decode.txt')
    sp.run(['ffmpeg','-nostdin','-v','error','-xerror','-hwaccel','none','-threads','5','-err_detect','explode','-i',str(p),'-vf',f'blackframe=amount=98:threshold=32,metadata=mode=print:key=lavfi.blackframe.pblack:file={dest.as_posix()}','-progress',str(progress),'-f','null','-'],check=True)
    stats=dict(line.split('=',1) for line in progress.read_text().splitlines())
    assert dest.stat().st_size==0 and int(stats['frame'])==n and stats['progress']=='end' and stats['drop_frames']==stats['dup_frames']=='0',stats
    print('strict decode pass',p,stats['frame'],'no black frames')
def assemble():
    ref,_=probe(work/'pc48_codec_test.mp4',3)
    packets=[]
    for p,size,n in zip(parts[1:],[4300679,48435145],[35,350]):
        src=Path.home()/'Downloads'/p.name
        assert src.stat().st_size==size
        shutil.copyfile(src,p)
        assert sha(src)==sha(p)
        print(p,sha(p))
        _,data=probe(p,n,ref)
        pipeline.verify_movie(p,n)
        scan(p,n)
        packets.extend(data)
    if not pc.exists():
        import time
        print('Waiting for validated PC clip')
        for _ in range(120):
            if pc.exists():break
            time.sleep(1)
    _,data=probe(pc,515,ref)
    packets=data+packets
    filelist=work/'join.txt'
    filelist.write_text(''.join(f"file '{p.name}'\n" for p in parts),encoding='ascii')
    tmp=work/'joined.mp4'
    sp.run(['ffmpeg','-v','error','-nostdin','-xerror','-y','-f','concat','-auto_convert','0','-i',str(filelist),'-i','out/astra-cbc-score.wav','-map','0:v:0','-map','1:a:0','-c:v','copy','-video_track_timescale','30000','-c:a','aac','-b:a','256k','-ar','48000','-ac','2','-movflags','+faststart',str(tmp)],check=True)
    _,actual=probe(tmp,900,ref)
    assert packets==actual
    info=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(tmp)]))
    v,a=info['streams']
    assert v['width']==1920 and v['height']==1080 and v['avg_frame_rate']=='30/1'
    assert a['codec_name']=='aac' and a['sample_rate']=='48000' and a['channels']==2
    assert all(float(s['duration'])==30 and float(s['start_time'])==0 for s in (v,a,info['format']))
    assert tmp.read_bytes().find(b'moov')<tmp.read_bytes().find(b'mdat')
    scan(tmp,900)
    tmp.replace(final)
    (work/'final_info.json').write_text(json.dumps(info,indent=2))
    print('Verified bit-exact video concatenation, bytes',final.stat().st_size,'AAC',a['bit_rate'],sha(final))
if __name__=='__main__':assemble()
