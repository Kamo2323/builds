# Library film

This is the source of a 24 second film: a walk through an old library in the late afternoon, to a book that floats out of its shelf and turns its own pages. It has 720 frames at 1920x1080 and 30 frames per second. Python scripts build everything you see and hear, and Blender Cycles renders it. No image or video generator was used.

The photos, scans and recordings are not in this folder. `downloads.json` lists them, `fetch_assets.py` downloads most of them, and `MANUAL_DOWNLOADS.md` lists 26 pictures that you have to fetch by hand. `CREDITS.md` names every source with its licence.

## What you need

| Program | Version we used |
| --- | --- |
| Blender | 5.3.1, on Linux |
| Python | 3.14.4 |
| ffmpeg and ffprobe | 9.0.2, on the PATH |
| Python packages | `requirements.txt` |

- Set `BLENDER` to the path of the Blender program if `blender` is not on the PATH.
- The render uses an NVIDIA card with OptiX.
- Four Windows fonts letter the labels and shelf marks: `pala.ttf`, `timesbd.ttf`, `georgiab.ttf` and `GARABD.TTF`. The scripts look in `C:/Windows/Fonts`. Set `FONTS` to another folder that holds them. Other fonts give other lettering.
- `faster-whisper` is only needed for `sound/check.py speech`.

## Build the film

Run everything from this folder. The order matters.

```sh
pip install -r requirements.txt

# 1. source files, about 945 MB, then the 26 pictures in MANUAL_DOWNLOADS.md by hand
python fetch_assets.py folders
python fetch_assets.py get

# 2. books on the shelves
python prep/books/bret.py
python prep/books/bretcut.py
python prep/books/bretfix.py
python prep/books/tagcut.py
python shelfmarks.py
python spines.py make
python pages.py
python prep/books/labels.py
python prep/books/titles.py
python prep/books/boards.py

# 3. bookcases
python prep/cases/make_oak.py cut A
python prep/cases/make_oak.py cut C
python prep/cases/make_oak.py rail
python prep/cases/make_oak.py board
python prep/cases/calm_oak.py
python prep/cases/make_carving.py
python prep/cases/make_cuts.py
python prep/cases/make_labels.py
python prep/cases/make_marks.py

# 4. ceiling, these six run in their own folder
cd prep/ceiling
python cells.py
python bake.py 0,1,7,8 400
python bake.py 2,3,4,5,6 280
python frieze.py
python skins.py 0,1,2,3,4
python carve.py
cd ../..

# 5. floor and walls
python prep/floor/paint_floor.py near
python prep/floor/paint_floor.py far
python prep/floor/paint_floor.py near pack
python prep/floor/paint_floor.py far pack
python prep/floor/paint_walls.py fine
python prep/floor/paint_walls.py Entrance
python prep/floor/paint_walls.py Apse
python prep/floor/paint_walls.py West
python prep/floor/paint_walls.py East

# 6. floating book, small things, windows
python prep/hero/glyphs.py
python prep/hero/binding.py assets_hero
python prep/hero/pages.py
python prep/small/prep.py
python prep/windows/make_assets.py

# 7. sound
python sound/cut.py
python -P -X utf8 -B sound/mix.py
python -P -X utf8 -B sound/louder.py
python -P -X utf8 -B sound/check.py

# 8. checks without Blender
python -B checks/hall_check.py
python -B checks/preflight.py
python -B checks/run_through.py

# 9. film
python -B film.py render
python -B film.py grade
python -B checks/repair_pages.py try     # look at work/repair/ first
python -B checks/repair_pages.py
python -B film.py film
python -B film.py louder
python -B checks/flicker.py work/film/png 0 719
```

`python -B film.py render 0-23` renders only a part. A second start carries on where the first one stopped.

For a first look at the hall without any downloads, render the grey model. It needs Blender only:

```sh
blender -b --factory-startup -P render.py -- mode=grey out=work/grey frames=0,240,480
```

## Memory and time

- The final render ran on three rented RTX 5090 cards with 400 samples per pixel. It took 65 minutes, or about 3 hours of card time.
- A frame took 13.8 seconds in the middle of the list, 12.1 at least and 29.1 at most.
- The whole hall used 11 to 12 GB of graphics memory in our test renders. The machines had 48 GB of main memory.
- The rendered frames take about 14 GB of disk space.
- `checks/run_through.py` needs about 1.4 GB of memory.

## What the scripts do

### Film

| File | What it does |
| --- | --- |
| `layout.py` | All sizes of the hall, the walk, the camera, the steps, the timing and the exposure |
| `render.py` | Runs inside Blender. Builds the scene and renders the frames |
| `film.py` | Runs the render, the grade, the final mp4 files and their checks |
| `grade.py` | Turns the linear frames into finished pictures |
| `gait_source.py` | Reads real step times from PhysioNet. The result already stands in `layout.py` |

### Scene

| File | What it does |
| --- | --- |
| `hall.py`, `kit.py`, `forms.py` | Put the hall together and hold the shared building tools |
| `part_books.py`, `folio.py` | Books on the shelves and their materials |
| `part_cases.py` | Bookcases, desks, tables and chairs |
| `part_ceiling.py` | Painted ceiling and its timbers |
| `part_floor.py` | Floor and walls |
| `part_windows.py`, `glazing.py`, `courtyard.py` | Windows, old glass and the courtyard with its trees |
| `part_small.py` | Desk lamps, baskets, paintings, papers and one open book |
| `hero.py`, `action.py` | The floating book and its movement |
| `walker.py` | The lower body and the shadow of the person who walks |
| `daylight.py`, `air.py`, `shade.py` | Sky, sun and lamps, haze and dust (both set to zero in this film), shared shader pieces |

### Preparation

| File | What it does |
| --- | --- |
| `spines.py`, `spines.json` | Straighten the photographed spines and make their colour, relief and gloss |
| `pages.py`, `edges.json` | The same for the page edges |
| `shelfmarks.py` | Paper labels and ink numbers on the spines |
| `prep/books/` | Cuts one photo with many spines, draws new labels, measures the boards |
| `prep/cases/`, `prep/ceiling/`, `prep/floor/`, `prep/hero/`, `prep/small/`, `prep/windows/` | Turn the downloads into the pictures and shapes for each part of the hall |

### Sound

| File | What it does |
| --- | --- |
| `sound/cut.py` | Cuts the used stretches out of the recordings |
| `sound/room.py` | Calculates the echo of the hall |
| `sound/mix.py` | Places every sound on the times from `layout.py` |
| `sound/louder.py` | Makes the louder version |
| `sound/check.py` | Measures the finished sound |

### Checks

| File | What it does |
| --- | --- |
| `checks/hall_check.py` | Measures free space along the walk and the view of the floating book |
| `checks/preflight.py` | Checks the camera path and the page turns |
| `checks/run_through.py`, `checks/standin.py` | Run the Blender scripts against a stand-in for Blender |
| `checks/flicker.py` | Looks for frames that jump out from their neighbours |
| `checks/repair_pages.py` | Repairs the ink in nine graded frames. See below |

## What will differ from our film

- We rendered frames 187 to 208 with these scripts, and the other frames just before one last change. That change made the near desk in those frames duller. A new render uses it for all frames.
- In frames 657 to 661 and 668 to 671 a landing page sinks slightly into the page below, so wrong ink shows. `checks/repair_pages.py` repairs the graded pictures. We used it on our own render only. Frames 627 and 630 to 633 have the same fault and are not repaired.
- The noise of a render differs a little between cards and driver versions.
