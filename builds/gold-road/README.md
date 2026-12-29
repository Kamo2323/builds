# Gold Road

[![Star this repo](https://img.shields.io/github/stars/Kamo2323/builds?style=for-the-badge&logo=github&label=Star%20this%20repo&color=e3b341&labelColor=161b22)](https://github.com/Kamo2323/builds)

[![A still from Gold Road](still.jpg)](https://x.com/SnooptyX/status/2137563801692352672)

Drift a cobalt blue hypercar down a spiral ramp and through the flooded streets of an abandoned business district.

| | |
| --- | --- |
| Model | Opus 5.6 |
| Posted | 28 December 2026 |
| Made with | JavaScript, Three.js, WebGPU, Jolt Physics and Blender |
| Watch | [Post on X](https://x.com/SnooptyX/status/2137563801692352672) · [snooptyx.dev](https://snooptyx.dev/builds#gold-road) |
| Play it | https://snooptyx.dev/gold-road |
| Star | [★ Star Kamo2323/builds](https://github.com/Kamo2323/builds) |

The prompt is in [prompt.md](prompt.md).

## Run it

You need Node.js 22 or newer, npm and a desktop browser with WebGPU. First download [gold-road-assets.zip](https://github.com/Kamo2323/builds/releases/download/gold-road-assets/gold-road-assets.zip) (333 MB) and unzip it in the `code` folder. After the last command, open http://127.0.0.1:8250/.

```sh
cd code
npm ci
npm test
npm run build
npm run play
```

## Not in this folder

- The models, textures, movement and sounds are in [gold-road-assets.zip](https://github.com/Kamo2323/builds/releases/download/gold-road-assets/gold-road-assets.zip), because they are too big for this folder.
- 20 files are not in the download either, because their licences don't let me hand them out as files: 14 sound packs made with [Sonniss GDC recordings](https://sonniss.com/gdc-bundle-license/), and 6 files for her body and her [MetaHuman](https://www.metahuman.com/license) head. `npm run play` loads them from the live game.
- The offline film tools and the recorded drives are omitted.

## Credits

| What | Who | Licence |
| --- | --- | --- |
| [How Exciting, shortened and recut](https://archive.org/details/RevolutionVoid-ThePoliticsOfDesire) | Revolution Void | CC BY 3.0 |
| [CrackingDryWood, cut and mixed](https://freesound.org/s/33206/) | HerbertBoland | CC BY 4.0 |
| [IR64-CAR, edited](https://zenodo.org/records/15168578) | Lopez-Ballester and colleagues | CC BY 4.0 |
| [pigeons_wings, edited](https://freesound.org/s/242405/) | Zabuhailo | CC BY 4.0 |
| [Respirator or Gas Mask Breathing, edited](https://freesound.org/s/790828/) | DeqstersLab | CC BY 4.0 |
| [Spillway water, edited](https://freesound.org/s/458269/) | nicStage | CC BY 4.0 |
| [Open Motion Project, adapted](https://accad.osu.edu/research/motion-lab/mocap-system-and-data) | ACCAD, The Ohio State University | CC BY 3.0 |
| [Environment-aware Motion Matching data, adapted](https://zenodo.org/records/17220516) | Jose Luis Ponton, Sheldon Andrews, Carlos Andújar and Nuria Pelechano | CC BY 4.0 |
| [CMU Motion Capture. The database was created with funding from NSF EIA-0196217](http://mocap.cs.cmu.edu) | Carnegie Mellon University | Free to use, not to sell |
| [Jost](https://github.com/indestructible-type/Jost) | The Jost Project Authors | SIL OFL 1.1 |
| [Three.js](https://threejs.org/) | Three.js authors | MIT |
| [Jolt Physics](https://github.com/jrouwe/JoltPhysics) | Jorrit Rouwe | MIT |
| [FidelityFX Super Resolution 1.0, adapted for WGSL](https://github.com/GPUOpen-Effects/FidelityFX-FSR) | Advanced Micro Devices, Inc. | MIT |

---

> [!TIP]
> Enjoyed this build? Open [Kamo2323/builds](https://github.com/Kamo2323/builds) and click **★ Star** in the top right — new builds, prompts and open-source code go to the top.
