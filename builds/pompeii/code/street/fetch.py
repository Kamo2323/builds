from pathlib import Path
import subprocess
from concurrent.futures import ThreadPoolExecutor
root=Path(__file__).parent/'assets'
def get(item):
    name,size=item.split('/')
    file=f'{name}_diff_{size}.jpg'
    url=f'https://dl.polyhaven.org/file/ph-assets/Textures/jpg/{size}/{name}/{file}'
    subprocess.run(['curl.exe','-A','PompeiiFilm/1.0','-fsSL','--retry','2',url,'-o',str(root/file)],check=True)
    print(file,(root/file).stat().st_size)
    return f'* [{file}]({url}) for {assets[item]}.'
assets={'plaster_stone_wall_01/2k':'exposed masonry','rough_plaster_03/2k':'limewash and pottery','damaged_plaster/2k':'flaking render','medieval_wood/1k':'woodwork','dark_rock/1k':'basalt','dirt_floor/2k':'floor and soil','clay_plaster/1k':'fired clay','pine_bark/1k':'pine trunk','aerial_grass_rock/1k':'mountain slopes','rustic_stone_wall/2k':'exposed foundations','old_stone_wall_02/2k':'street masonry','stone_wall_03/2k':'excavation cut'}
with ThreadPoolExecutor(3) as pool:
    (root/'SOURCES.md').write_text('# Material sources\n\nPoly Haven releases these textures under [CC0](https://polyhaven.com/license).\n\n'+'\n'.join(pool.map(get,assets))+'\n')

