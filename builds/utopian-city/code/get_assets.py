"""Download every outside file the film uses, and record source, licence and MD5 in assets/sources.json.
Then run python tools/ringmaps.py and python src/sand.py, which make the small pictures for the beach on the ring."""
import urllib.request, json, os, hashlib, io, zipfile, concurrent.futures as cf
from pathlib import Path
from PIL import Image
R = Path(__file__).parent / 'assets'
UA = {'User-Agent': 'blender-build'}
RB = 'https://raw.githubusercontent.com/microsoft/Microsoft-Rocketbox/master/'
MODELS = {  # Poly Haven, CC0
 'jacaranda_tree': '1k', 'tree_small_02': '1k', 'pachira_aquatica_01': '1k', 'shrub_01': '1k', 'shrub_04': '1k',
 'periwinkle_plant': '1k', 'fern_02': '2k', 'searsia_lucida': '1k', 'othonna_cerarioides': '1k', 'flower_gazania': '1k',
 'anthurium_botany_01': '2k', 'calathea_orbifolia_01': '2k', 'potted_plant_02': '1k', 'outdoor_table_chair_set_01': '1k',
 'food_pomegranate_01': '1k', 'food_lime_01': '1k', 'food_pears_asian_01': '1k'}
HDRI = ['kloppenheim_06_puresky', 'table_mountain_2_puresky', 'syferfontein_18d_clear_puresky']
TEX = ['granite_tile', 'marble_01', 'large_sandstone_blocks_01', 'concrete_pavers', 'long_white_tiles', 'white_plaster_02', 'dark_wooden_planks']
# later downloads. The scripts expect these exact names, which differ from the ones above.
SKIES = {'syferfontein_18d_clear_puresky': ('4k', 'syferfontein_18d_clear_puresky_4k'), 'kloofendal_48d_partly_cloudy_puresky': ('8k', 'light_kloofendal_48d_partly_cloudy_puresky_8k')}
TEX4K = ['coast_sand_01', 'leafy_grass', 'concrete_wall_008', 'marble_01', 'granite_tile_04']
RING = {'rock_moss_set_01': '2k', 'rock_moss_set_02': '2k', 'dead_tree_trunk_02': '1k'}
# avatar: (folder, texture code). The codes in the repository do not follow the avatar numbers.
PEOPLE = {'Female_Adult_01': ('Adults', 'f001'), 'Female_Adult_02': ('Adults', 'f002'), 'Female_Adult_03': ('Adults', 'f003'), 'Female_Adult_05': ('Adults', 'f005'),
 'Female_Adult_09': ('Adults', 'f009'), 'Female_Adult_11': ('Adults', 'f011'), 'Female_Adult_17': ('Adults', 'f006'), 'Female_Party_02': ('Adults', 'f022'),
 'Business_Female_01': ('Professions', 'f014'), 'Medical_Female_01': ('Professions', 'f152'),
 'Male_Adult_02': ('Adults', 'm003'), 'Male_Adult_04': ('Adults', 'm006'), 'Male_Adult_05': ('Adults', 'm009'), 'Male_Adult_06': ('Adults', 'm011'), 'Male_Adult_08': ('Adults', 'm014'),
 'Male_Adult_12': ('Adults', 'm007'), 'Male_Adult_13': ('Adults', 'm010'), 'Male_Adult_15': ('Adults', 'm204'), 'Male_Adult_21': ('Adults', 'm251'), 'Business_Male_01': ('Professions', 'm005'),
 'Female_Child_01': ('Children', 'cf001'), 'Male_Child_01': ('Children', 'cm001')}
ANIM = ['xy/f_walk_neutral_01', 'xy/f_walk_neutral_02', 'xy/f_walk_neutral_03', 'xy/f_walk_stroll_01', 'xy/f_walk_cool_01', 'xy/f_walk_slow_01', 'xy/f_walk_self-assured',
 'xy/m_walk_neutral_01', 'xy/m_walk_neutral_02', 'xy/m_walk_neutral_03', 'xy/m_walk_stroll_01', 'xy/m_walk_cool_01', 'xy/m_walk_slow_01', 'xy/f_run_slow_01',
 'static/f_sit_table_idle_look_around', 'static/f_sit_table_idle_relaxed_01', 'static/m_sit_table_gestic_thoughtful', 'static/m_sit_table_idle_relaxed_01',
 'static/f_gestic_talk_neutral_01', 'static/f_gestic_talk_relaxed_01', 'static/m_gestic_talk_neutral_01', 'static/m_gestic_talk_relaxed_01', 'static/f_gestic_laugh_low',
 'static/m_idle_neutral_01', 'static/m_idle_neutral_03', 'static/m_idle_look_around_01', 'static/f_idle_neutral_01', 'static/f_idle_neutral_03', 'static/f_idle_look_around_01']
src = []
def raw(u):
    for k in range(4):
        try: return urllib.request.urlopen(urllib.request.Request(u.replace(' ', '%20'), headers=UA), timeout=180).read()
        except Exception as e: err = e
    raise RuntimeError(f'{u}: {err}')
def save(u, p, lic, page):
    p = R / p
    if not p.exists():
        d = raw(u); p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(d)
    src.append(dict(file=str(p.relative_to(R)).replace('\\', '/'), url=u, licence=lic, page=page, bytes=p.stat().st_size, md5=hashlib.md5(p.read_bytes()).hexdigest()))
def ph(n): return json.loads(raw(f'https://api.polyhaven.com/files/{n}'))
def model(n):
    b = ph(n)['blend'][MODELS[n]]['blend']; pg = f'https://polyhaven.com/a/{n}'
    save(b['url'], f'ph/{n}/{n}.blend', 'CC0', pg)
    for k, v in b.get('include', {}).items(): save(v['url'], f'ph/{n}/{k}', 'CC0', pg)
def hdri(n): save(ph(n)['hdri']['4k']['hdr']['url'], f'hdri/{n}.hdr', 'CC0', f'https://polyhaven.com/a/{n}')
def tex(n):
    f = ph(n)
    for k, s in (('Diffuse', 'diff'), ('nor_gl', 'nor'), ('Rough', 'rough')):
        if k in f: save(f[k]['2k']['jpg']['url'], f'tex/{n}_{s}.jpg', 'CC0', f'https://polyhaven.com/a/{n}')
def sky(n): r, o = SKIES[n]; save(ph(n)['hdri'][r]['hdr']['url'], f'hdri/{o}.hdr', 'CC0', f'https://polyhaven.com/a/{n}')
def tex4k(n):
    f = ph(n)
    for k, s in (('Diffuse', 'diff'), ('Displacement', 'disp'), ('nor_gl', 'nor'), ('Rough', 'rough')): save(f[k]['4k']['jpg']['url'], f'tex/{n}_4k_{s}.jpg', 'CC0', f'https://polyhaven.com/a/{n}')
def boards(n):      # src/quaytex.py reads these two
    f = ph(n)
    for k, s in (('Diffuse', 'diff'), ('Displacement', 'disp')): save(f[k]['4k']['jpg']['url'], f'tex_canal/{n}_{s}_4k.jpg', 'CC0', f'https://polyhaven.com/a/{n}')
def ring(n):
    b = ph(n)['blend'][RING[n]]['blend']; pg = f'https://polyhaven.com/a/{n}'
    save(b['url'], f'ph_ring/{n}/{n}.blend', 'CC0', pg)
    for k, v in b.get('include', {}).items(): save(v['url'], f'ph_ring/{n}/{k}', 'CC0', pg)
def travertine(n):      # ambientCG gives a zip. Only its colour picture is used
    u = f'https://ambientcg.com/get?file={n}_2K-JPG.zip'; p = R / f'tex/surfaces_{n.lower()}_2k_diff.jpg'
    if not p.exists():
        z = zipfile.ZipFile(io.BytesIO(raw(u))); p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(z.read(f'{n}_2K-JPG_Color.jpg'))
    src.append(dict(file=p.relative_to(R).as_posix(), url=u, licence='CC0', page=f'https://ambientcg.com/a/{n}', bytes=p.stat().st_size, md5=hashlib.md5(p.read_bytes()).hexdigest(), note='colour picture out of the zip'))
def person(a):
    g, n, c = a; b = f'Assets/Avatars/{g}/{n}/'; pg = 'https://github.com/microsoft/Microsoft-Rocketbox'
    save(RB + b + f'Export/{n}.fbx', f'people/{n}/{n}.fbx', 'MIT', pg)
    for t in ('body_color', 'body_normal', 'head_color', 'head_normal', 'opacity_color'):
        p = R / f'people/{n}/{t}.png'
        try:
            if not p.exists():
                im = Image.open(io.BytesIO(raw(RB + b + f'Textures/{c}_{t}.tga'))); im.resize((1024, 1024), Image.LANCZOS).save(p)
            src.append(dict(file=f'people/{n}/{t}.png', url=RB + b + f'Textures/{c}_{t}.tga', licence='MIT', page=pg, note='resized to 1024'))
        except RuntimeError as e: print('missing', n, t)
def anim(a):
    k, n = a.split('/'); save(RB + f'Assets/Animations/all_animations_max_motextr_{k}/{n}.max.fbx', f'anim/{n}.fbx', 'MIT', 'https://github.com/microsoft/Microsoft-Rocketbox')
jobs = [(model, m) for m in MODELS] + [(hdri, h) for h in HDRI] + [(tex, t) for t in TEX] + [(person, (g, n, c)) for n, (g, c) in PEOPLE.items()] + [(anim, a) for a in ANIM]
jobs += [(sky, s) for s in SKIES] + [(tex4k, t) for t in TEX4K] + [(boards, 'hinoki_planks'), (travertine, 'Travertine009')] + [(ring, n) for n in RING]
def run(j):
    try: j[0](j[1])
    except Exception as e: print('FAILED', j[0].__name__, j[1], e)
with cf.ThreadPoolExecutor(10) as ex: list(ex.map(run, jobs))
J = R / 'sources.json'; got = {s['file'] for s in src}; src += [s for s in (json.loads(J.read_text()) if J.exists() else []) if s['file'] not in got]      # keep what tools/getph.py added
json.dump(sorted(src, key=lambda s: s['file']), open(R / 'sources.json', 'w'), indent=1)
print(len(src), 'files', round(sum(s.get('bytes', 0) for s in src) / 1e6), 'MB')
