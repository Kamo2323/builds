# A Clockwork Christmas

[![Star this repo](https://img.shields.io/github/stars/Kamo2323/builds?style=for-the-badge&logo=github&label=Star%20this%20repo&color=e3b341&labelColor=161b22)](https://github.com/Kamo2323/builds)

[![A still from A Clockwork Christmas](still.jpg)](https://x.com/SnooptyX/status/2136507856774201602)

A 45-second loop through a clockwork Christmas world, from a mechanical poinsettia past a great tree, a frozen lake, Santa's workshop and a steam train to midnight.

| | |
| --- | --- |
| Model | Opus 5.6 |
| Posted | 25 December 2026 |
| Made with | Blender, Python, FFmpeg |
| Watch | [Post on X](https://x.com/SnooptyX/status/2136507856774201602) · [snooptyx.dev](https://snooptyx.dev/builds#clockwork-christmas) |
| Star | [★ Star Kamo2323/builds](https://github.com/Kamo2323/builds) |

The prompt is in [prompt.md](prompt.md).

## Run it

You need Windows with Git Bash and OpenSSH, Blender 5.3.1, FFmpeg and Python with NumPy, SciPy, OpenCV, OpenEXR, Pillow, Matplotlib, soundfile and pyloudnorm. Set `BLENDER` to the Blender program.

```sh
cd code
python src/audio/build.py fetch
NOGPU=1 tools/bl.sh src/film.py frames=0 parts=land,tree,lake,shop,train,midnight,finale check=1
python tools/farm.py up 7 "NVIDIA GeForce RTX 4090" 90
python tools/render.py work/final 1920 200 .01 4
python tools/gradeall.py work/final
python tools/check.py work/final/png
python tools/flash.py work/final/png
python tools/pop.py work/final/png
tools/deliver.sh
python tools/farm.py down
```

`tools/farm.py up` rents machines on Runpod, which costs money. It reads your own key from the file named in `work/rp_key_path.txt`. Keep that file private, and run `tools/farm.py down` when you finish.

Frames 828 to 839 and 1050 to 1063 are a mix of two renders. The second versions go to `work/final/alt`, and their exact commands were not kept. I have not tested a full rebuild from this folder.

The tune is "Shchedryk" from 1916 in a new arrangement without words. Nothing comes from the later English version.

## Not in this folder

- The light picture. Save Studio Small 09 (1k HDR) as `assets/hdri/studio_small_09.hdr`.
- The wood. Save the 2k colour and roughness pictures of Black Walnut Veneer 01 as `assets/tex/black_walnut_veneer_01_diff.jpg` and `assets/tex/black_walnut_veneer_01_rough.jpg`.
- The smudges and scratches. Save the 2k opacity picture of Fingerprints002 as `assets/tex/fingerprints.jpg` and the 2k colour picture of Scratches004 as `assets/tex/scratches.jpg`.
- The sound samples. `src/audio/build.py fetch` downloads them.
- The font Constantia Bold. It comes with Windows and the scripts read it from there.
- The Blender files, the frames and the finished sound. The scripts make them.

## Credits

| What | Who | Licence |
| --- | --- | --- |
| [Studio Small 09](https://polyhaven.com/a/studio_small_09) | Sergej Majboroda, Poly Haven | CC0 |
| [Black Walnut Veneer 01](https://polyhaven.com/a/black_walnut_veneer_01) | Jenelle van Heerden, Poly Haven | CC0 |
| [Fingerprints002](https://ambientcg.com/view?id=Fingerprints002) | ambientCG | CC0 |
| [Scratches004](https://ambientcg.com/view?id=Scratches004) | ambientCG | CC0 |
| [VSCO 2 Community Edition](https://github.com/sgossner/VSCO-2-CE) | Sam Gossner and Simon Dalzell, Versilian Studios | CC0 |
| [Versilian Community Sample Library](https://github.com/sgossner/VCSL) | Versilian Studios | CC0 |
| [Shchedryk (1916)](https://en.wikipedia.org/wiki/Shchedryk_(song)) | Mykola Leontovych | Public domain |
| [Constantia Bold](https://learn.microsoft.com/typography/font-list/constantia) | John Hudson for Microsoft | Microsoft font licence, not included |

---

> [!TIP]
> Enjoyed this build? Open [Kamo2323/builds](https://github.com/Kamo2323/builds) and click **★ Star** in the top right — new builds, prompts and open-source code go to the top.
