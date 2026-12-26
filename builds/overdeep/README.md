# OVERDEEP

[![Star this repo](https://img.shields.io/github/stars/Kamo2323/builds?style=for-the-badge&logo=github&label=Star%20this%20repo&color=e3b341&labelColor=161b22)](https://github.com/Kamo2323/builds)

[![A still from OVERDEEP](still.jpg)](https://x.com/SnooptyX/status/2135407715656909009)

A game that runs in the browser. On this planet the water falls up, so the ocean is the sky. You are the engineer who has to repair the machine that holds it there.

| | |
| --- | --- |
| Model | Opus 5.6 |
| Posted | 22 December 2026 |
| Made with | Three.js, WebGPU, Blender, Rust, Python |
| Watch | [Post on X](https://x.com/SnooptyX/status/2135407715656909009) · [snooptyx.dev](https://snooptyx.dev/builds#overdeep) |
| Play it | https://playoverdeep.pages.dev |
| Star | [★ Star Kamo2323/builds](https://github.com/Kamo2323/builds) |

The prompt is in [prompt.md](prompt.md). A line with [...] marks a part that is left out.

## Run it

You need Node and a browser with WebGPU. Then open `http://127.0.0.1:8137`.

```sh
cd code
cd app
npm install
node get-assets.mjs
node serve.mjs 8137
```

The game is in `code/app/src`. The scripts that made the creatures, the rifle, the plants and the water are in `code/tools` and `code/src-assets`. I have not tested a full rebuild of the models from this folder.

## Not in this folder

- The finished models and pictures. `get-assets.mjs` downloads all 102 MB of them from the live game.
- The Blender Studio base mesh of the hands. You only need it to build the gloves again.

## Credits

| What | Who | Licence |
| --- | --- | --- |
| [Anthurium botany 01](https://polyhaven.com/a/anthurium_botany_01) | Poly Haven | CC0 |
| [Calathea orbifolia 01](https://polyhaven.com/a/calathea_orbifolia_01) | Poly Haven | CC0 |
| [Fern 02](https://polyhaven.com/a/fern_02) | Poly Haven | CC0 |
| [Nettle plant](https://polyhaven.com/a/nettle_plant) | Poly Haven | CC0 |
| [Shrub 02](https://polyhaven.com/a/shrub_02) | Poly Haven | CC0 |
| [Shrub 03](https://polyhaven.com/a/shrub_03) | Poly Haven | CC0 |
| [Shrub 04](https://polyhaven.com/a/shrub_04) | Poly Haven | CC0 |
| [Weed plant 02](https://polyhaven.com/a/weed_plant_02) | Poly Haven | CC0 |
| [Shrub sorrel 01](https://polyhaven.com/a/shrub_sorrel_01) | Poly Haven | CC0 |
| [Pachira aquatica 01](https://polyhaven.com/a/pachira_aquatica_01) | Poly Haven | CC0 |
| [Periwinkle plant](https://polyhaven.com/a/periwinkle_plant) | Poly Haven | CC0 |
| [Crystalline iceplant](https://polyhaven.com/a/crystalline_iceplant) | Poly Haven | CC0 |
| [Cheiridopsis succulent](https://polyhaven.com/a/cheiridopsis_succulent) | Poly Haven | CC0 |
| [Boulder 01](https://polyhaven.com/a/boulder_01) | Poly Haven | CC0 |
| [Namaqualand boulder 02](https://polyhaven.com/a/namaqualand_boulder_02) | Poly Haven | CC0 |
| [Namaqualand boulder 05](https://polyhaven.com/a/namaqualand_boulder_05) | Poly Haven | CC0 |
| [Namaqualand cliff 01](https://polyhaven.com/a/namaqualand_cliff_01) | Poly Haven | CC0 |
| [Namaqualand cliff 02](https://polyhaven.com/a/namaqualand_cliff_02) | Poly Haven | CC0 |
| [Rock face 01](https://polyhaven.com/a/rock_face_01) | Poly Haven | CC0 |
| [Rock face 02](https://polyhaven.com/a/rock_face_02) | Poly Haven | CC0 |
| [Rock moss set 01](https://polyhaven.com/a/rock_moss_set_01) | Kless Gyzen, Poly Haven | CC0 |
| [Rock moss set 02](https://polyhaven.com/a/rock_moss_set_02) | Kless Gyzen, Poly Haven | CC0 |
| [Root cluster 01](https://polyhaven.com/a/root_cluster_01) | Poly Haven | CC0 |
| [Root cluster 02](https://polyhaven.com/a/root_cluster_02) | Poly Haven | CC0 |
| [Single root](https://polyhaven.com/a/single_root) | Poly Haven | CC0 |
| [Dead tree trunk 02](https://polyhaven.com/a/dead_tree_trunk_02) | Jenelle van Heerden and Rico Cilliers, Poly Haven | CC0 |
| [Lambis shell](https://polyhaven.com/a/lambis_shell) | Poly Haven | CC0 |
| [Leaves forest ground](https://polyhaven.com/a/leaves_forest_ground) | Poly Haven | CC0 |
| [Forest ground 04](https://polyhaven.com/a/forest_ground_04) | Poly Haven | CC0 |
| [Coral mud 01](https://polyhaven.com/a/coral_mud_01) | Poly Haven | CC0 |
| [Cliff side](https://polyhaven.com/a/cliff_side) | Poly Haven | CC0 |
| [Coral gravel](https://polyhaven.com/a/coral_gravel) | Poly Haven | CC0 |
| [Marble cliff 03](https://polyhaven.com/a/marble_cliff_03) | Poly Haven | CC0 |
| [Japanese camphor bark](https://polyhaven.com/a/japanese_camphor_bark) | Poly Haven | CC0 |
| [Leather white](https://polyhaven.com/a/leather_white) | Poly Haven | CC0 |
| [Hand - Realistic, Human Base Meshes 1.4.1](https://www.blender.org/download/demo-files/) | Dan Ulrich, Blender Studio | CC0 |
| [three.js 0.188.0](https://github.com/mrdoob/three.js) | three.js authors | MIT |
| [TAAUNode from three.js](https://github.com/mrdoob/three.js) | three.js authors | MIT |
| [meshoptimizer 1.3.0](https://github.com/zeux/meshoptimizer) | Arseny Kapoulkine | MIT |
| [Krona One (font)](https://github.com/google/fonts/tree/main/ofl/kronaone) | The font project authors | SIL OFL 1.1 |
| [Hanken Grotesk (font)](https://github.com/google/fonts/tree/main/ofl/hankengrotesk) | The font project authors | SIL OFL 1.1 |

---

> [!TIP]
> Enjoyed this build? Open [Kamo2323/builds](https://github.com/Kamo2323/builds) and click **★ Star** in the top right — new builds, prompts and open-source code go to the top.
