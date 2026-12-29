# The Old Library

[![Star this repo](https://img.shields.io/github/stars/Kamo2323/builds?style=for-the-badge&logo=github&label=Star%20this%20repo&color=e3b341&labelColor=161b22)](https://github.com/Kamo2323/builds)

[![A still from The Old Library](still.jpg)](https://x.com/SnooptyX/status/2137937211652026473)

A 24-second walk through an old library in one unbroken shot, where a book slides off its shelf, floats and opens.

| | |
| --- | --- |
| Model | Opus 5.6 and GPT-6.3 Astra |
| Posted | 29 December 2026 |
| Made with | Blender, Python, FFmpeg |
| Watch | [Post on X](https://x.com/SnooptyX/status/2137937211652026473) · [snooptyx.dev](https://snooptyx.dev/builds#old-library) |
| Star | [★ Star Kamo2323/builds](https://github.com/Kamo2323/builds) |

The prompt is in [prompt.md](prompt.md).

## Run it

You need an NVIDIA card with OptiX, Blender 5.3.1, FFmpeg and Python 3.14 with the packages in `requirements.txt`. Set `BLENDER` to the Blender program if it is not on the path. The labels use four Windows fonts.

```sh
cd code
pip install -r requirements.txt
python fetch_assets.py folders
python fetch_assets.py get
# save the 26 pictures from MANUAL_DOWNLOADS.md by hand, then run steps 2 to 8 in README.md
python -B film.py render
python -B film.py grade
python -B film.py film
```

All the steps in order are in [code/README.md](code/README.md). The final render had 400 samples per pixel and took 65 minutes on three RTX 5090 cards.

I have not tested a full rebuild from this folder. The checks without Blender pass, and the last step made a complete film from the original frames. A new render will differ a little, because most frames were rendered before one last change to a desk.

GPT-6.3 Astra wrote the first version of eleven scripts, with the layout, the walk and the render, and later reviewed the film. Opus 5.6 took over and built the library.

## Not in this folder

- The source photos, scans, textures and recordings, about 945 MB. `fetch_assets.py get` downloads them.
- 26 pictures of old books from the Wellcome Collection. `MANUAL_DOWNLOADS.md` has the link for each one, because the site refuses scripts.
- The fonts Palatino, Times New Roman Bold, Georgia Bold and Garamond Bold. They come with Windows or Office.
- The finished textures, the sound, the frames and the film. The scripts make them.
- The script that sent the frames to three rented cards. `film.py` renders on one computer instead.

## Credits

| What | Who | Licence |
| --- | --- | --- |
| [Step timing contains information from the Gait Dynamics in Neuro-Degenerative Disease Data Base, which is made available under the ODC Attribution License 1.0](https://physionet.org/content/gaitndd/1.0.0/) | Jeffrey Hausdorff, PhysioNet | ODC Attribution License 1.0 |
| [Sound: R10-55 Slow Confident Footsteps](https://archive.org/details/Red_Library_Footsteps_2) | USC Cinema / Sunset Editorial Collection | CC0 1.0 |
| [Sound: R10-12 Heavy Leather and Wood Foley](https://archive.org/details/Red_Library_Foley_Props_1) | USC Cinema / Sunset Editorial Collection | CC0 1.0 |
| [Sound: R19-09 Putting Objects onto Wooden Table](https://archive.org/details/Red_Library_Foley_Props_2) | USC Cinema / Sunset Editorial Collection | CC0 1.0 |
| [Sound: Nightingale floor, former library in Potsdam](https://archive.org/details/aporee_33914_39009) | Peter Cusack | Public Domain Mark 1.0 |
| [Sound: reading room, National and University Library, Ljubljana](https://archive.org/details/aporee_17582_20460) | OR poiesis | Public Domain Mark 1.0 |
| [Sound: Blackbird song, Valley Traouiero, Tregastel](https://archive.org/details/aporee_45002_51132) | Yponomeutaneko ! | Public Domain Mark 1.0 |
| [LeafSet028](https://ambientcg.com/view?id=LeafSet028) | ambientCG | CC0 1.0 |
| [LeafSet017](https://ambientcg.com/view?id=LeafSet017) | ambientCG | CC0 1.0 |
| [LeafSet007](https://ambientcg.com/view?id=LeafSet007) | ambientCG | CC0 1.0 |
| [SurfaceImperfections007](https://ambientcg.com/view?id=SurfaceImperfections007) | ambientCG | CC0 1.0 |
| [SurfaceImperfections013](https://ambientcg.com/view?id=SurfaceImperfections013) | ambientCG | CC0 1.0 |
| [Jacaranda Tree](https://polyhaven.com/a/jacaranda_tree) | Rico Cilliers, Rob Tuytel, Poly Haven | CC0 1.0 |
| [Autumn Park](https://polyhaven.com/a/autumn_park) | Sergej Majboroda, Poly Haven | CC0 1.0 |
| [Worn Rock Natural 01](https://polyhaven.com/a/worn_rock_natural_01) | Rob Tuytel, Dimitrios Savva, Poly Haven | CC0 1.0 |
| [Sandstone Blocks 08](https://polyhaven.com/a/sandstone_blocks_08) | Rob Tuytel, Poly Haven | CC0 1.0 |
| [Sandstone Blocks 04](https://polyhaven.com/a/sandstone_blocks_04) | Rob Tuytel, Poly Haven | CC0 1.0 |
| [Old Stone Wall](https://polyhaven.com/a/old_stone_wall) | Charlotte Baglioni, Poly Haven | CC0 1.0 |
| [Roof Slates 02](https://polyhaven.com/a/roof_slates_02) | Rob Tuytel, Poly Haven | CC0 1.0 |
| [Grass Path 3](https://polyhaven.com/a/grass_path_3) | Rob Tuytel, Poly Haven | CC0 1.0 |
| [Ceiling, Austrian, about 1500](https://www.metmuseum.org/art/collection/search/471063) | The Met | CC0 1.0 |
| [Ceiling, Spanish, 16th century](https://www.metmuseum.org/art/collection/search/451373) | The Met | CC0 1.0 |
| [Rough Wood](https://polyhaven.com/a/rough_wood) | Rob Tuytel, Poly Haven | CC0 1.0 |
| [Dark Wooden Planks](https://polyhaven.com/a/dark_wooden_planks) | Amal Kumar, Poly Haven | CC0 1.0 |
| [Raw Wooden Floor 01](https://polyhaven.com/a/raw_wooden_floor_01) | Charlotte Baglioni, Poly Haven | CC0 1.0 |
| [Wood Floor](https://polyhaven.com/a/wood_floor) | Dimitrios Savva, Poly Haven | CC0 1.0 |
| [Wood Planks](https://polyhaven.com/a/wood_planks) | Amal Kumar, Poly Haven | CC0 1.0 |
| [Painted Plaster Wall](https://polyhaven.com/a/painted_plaster_wall) | Amal Kumar, Poly Haven | CC0 1.0 |
| [Plastered Wall 03](https://polyhaven.com/a/plastered_wall_03) | Rob Tuytel, Poly Haven | CC0 1.0 |
| [Oak Veneer 03](https://polyhaven.com/a/oak_veneer_03) | Jenelle van Heerden, Poly Haven | CC0 1.0 |
| [Wicker surface (colour, gloss, relief)](https://polyhaven.com/a/wicker_basket_01) | Kuutti Siitonen | CC0 1.0 |
| [Plain gilt frame](https://polyhaven.com/a/fancy_picture_frame_01) | Rob Tuytel, Rico Cilliers | CC0 1.0 |
| [Carved gilt frame](https://polyhaven.com/a/fancy_picture_frame_02) | Rob Tuytel, Rico Cilliers | CC0 1.0 |
| [Spectacles](https://polyhaven.com/a/round_spectacles) | Sean Buckley | CC0 1.0 |
| [Three pages of the open book, page images 102 to 104: Curtis's Botanical Magazine, volume 24, London 1806](https://archive.org/details/s1id13292260) | John Sims, editor. Scan by the Wellcome Library, hosted by archive.org, Public Domain Mark, as archive.org states it | Public Domain Mark |
| [Portrait of Mrs. Leneve, c. 1657](https://clevelandart.org/art/1942.247) | Peter Lely | CC0 1.0 |
| [Charles Apthorp, 1748](https://clevelandart.org/art/1919.1006) | Robert Feke | CC0 1.0 |
| [Rest on the Flight into Egypt, early 1640s](https://clevelandart.org/art/1962.151) | Claude Lorrain | CC0 1.0 |
| [Saint Jerome, c. 1638-40](https://clevelandart.org/art/1961.219) | Jusepe de Ribera | CC0 1.0 |
| [Interior of a Church, c. 1680](https://clevelandart.org/art/1971.1) | Emanuel de Witte | CC0 1.0 |
| [Portrait of Francesca Gommi Maratti, c. 1701](https://clevelandart.org/art/2018.1) | Carlo Maratti | CC0 1.0 |
| [Portrait of Cardinal Guillaume Dubois, 1723](https://clevelandart.org/art/1967.17) | Hyacinthe Rigaud | CC0 1.0 |
| [Jeremiah Belknap, c. 1758](https://clevelandart.org/art/1919.1016) | Joseph Badger | CC0 1.0 |
| [Portrait of a Man, c. 1620](https://clevelandart.org/art/1985.143) | Tanzio da Varallo | CC0 1.0 |
| [Portrait of Colonel Charles Heathcote, c. 1771-72](https://clevelandart.org/art/2017.100) | Joseph Wright of Derby | CC0 1.0 |
| [Portrait of Tieleman Roosterman, 1634](https://clevelandart.org/art/1999.173) | Frans Hals | CC0 1.0 |
| [Silver Wine Jug, Ham, and Fruit, c. 1660-66](https://clevelandart.org/art/1960.80) | Abraham van Beyeren | CC0 1.0 |
| [Portrait of Infante Don Luis de Borbon, c. 1776](https://clevelandart.org/art/1966.14) | Anton Raphael Mengs | CC0 1.0 |
| [Portrait of a Woman, c. 1665](https://clevelandart.org/art/1944.93) | Gerard ter Borch | CC0 1.0 |
| [Portrait of George Pitt, First Baron Rivers, 1769](https://clevelandart.org/art/1971.2) | Thomas Gainsborough | CC0 1.0 |
| [A Bearded Man Wearing a Hat, c. 1655-60](https://clevelandart.org/art/1950.252) | Rembrandt van Rijn | CC0 1.0 |
| [The Botanical Magazine or Flower Garden Displayed: Plate 929, Symphyum Asperrim. Prickley Comfrey. Symphytum asperum , 1806](https://clevelandart.org/art/2005.334) | Francis Sansom (British, 1815), Thomas Curtis (British, 1846–1920), Sydenham Edwards (British, 1768–1819). Cleveland Museum of Art | CC0 1.0 |
| [The Botanical Magazine or Flower Garden Displayed: Plate 931, Phytolacca Decandra. Virginian Poke. Phytolaca Americana , 1806](https://clevelandart.org/art/2005.335) | Francis Sansom (British, 1815), Thomas Curtis (British, 1846–1920), Sydenham Edwards (British, 1768–1819). Cleveland Museum of Art | CC0 1.0 |
| [Gospel Book with Commentaries, c. 1000-1100](https://clevelandart.org/art/1942.152) | Cleveland Museum of Art | CC0 1.0 |
| [Brown Leather](https://polyhaven.com/a/brown_leather) | Poly Haven | CC0 1.0 |
| [The Gotha Missal, c. 1375](https://clevelandart.org/art/1962.287) | Cleveland Museum of Art | CC0 1.0 |
| [Chest, c. 1490-1520, for the oak of the bookcases](https://clevelandart.org/art/1971.281) | Cleveland Museum of Art | CC0 1.0 |
| [Chest, 1600s, for the oak of the bookcases](https://clevelandart.org/art/1975.173) | Cleveland Museum of Art | CC0 1.0 |
| [41 photos of old bindings, each listed in code/CREDITS.md](https://commons.wikimedia.org/) | Wikimedia Commons, most from the Bibliothèque municipale de Reims | CC0 or public domain |
| [Photos of 26 old books, each listed in code/CREDITS.md](https://wellcomecollection.org/) | Wellcome Collection | Public Domain Mark |

---

> [!TIP]
> Enjoyed this build? Open [Kamo2323/builds](https://github.com/Kamo2323/builds) and click **★ Star** in the top right — new builds, prompts and open-source code go to the top.
