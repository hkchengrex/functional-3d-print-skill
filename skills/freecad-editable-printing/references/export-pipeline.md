# Scripted FreeCAD and Bambu export

Run `scripts/export_project.py` with ordinary Python. It launches FreeCAD's bundled Python and Bambu from the manifest. The worker needs FreeCAD, NumPy and Pillow (present in the tested FreeCAD 1.1 installation); the launcher uses only the standard library. This packages an existing editable FCStd. Geometry creation remains a separate project script or CAD edit.

## Manifest

Paths are absolute or relative to the manifest. Configure once and reuse. This is a minimal single-part example; select the user's actual profiles, nozzle and preferences.

```json
{
  "schema_version": 1,
  "source": "master.FCStd",
  "work": ".export",
  "freecad_python": "C:/Program Files/FreeCAD 1.1/bin/python.exe",
  "outputs": {
    "freecad": "exports/part.FCStd",
    "bambu": "exports/part.3mf",
    "preview": "exports/preview.png"
  },
  "preserve_objects": ["Body"],
  "design_intent": ["Preserve lettering and colors."],
  "presentation": {
    "objects": ["Body"],
    "colors": {"Body": [0.2, 0.3, 0.4]}
  },
  "objects": [{
    "name": "Part",
    "position": [100, 100],
    "parts": [{
      "object": "Body", "name": "Main body", "extruder": 1,
      "transform": [1,0,0, 0,1,0, 0,0,1, 0,0,0]
    }]
  }],
  "bambu": {
    "executable": "C:/Program Files/Bambu Studio/bambu-studio.exe",
    "machine": "profiles/machine.json",
    "process": "profiles/process.json",
    "filaments": ["profiles/filament.json"],
    "process_overrides": {"wall_loops": "4"},
    "expected_settings": {"nozzle_diameter": ["0.4"], "curr_bed_type": "Textured PEI Plate"},
    "slice": true,
    "forbidden_features": []
  }
}
```

The exporter ignores keys it does not use, so the manifest is also the project record. Where they apply, use `material` (filament and colour assumptions), `orientation` (how the parts lie on each plate, supports), `editing` (how to change and rebuild the model), `not_verified` (open physical checks), `guide` (path to the print and assembly guide) and `dependencies`. The export command is the same for every project and needs no entry.

## Profiles and overrides

The CLI needs complete profiles. Create them once per project from the installed slicer's system presets:

```text
python <skill>/scripts/resolve_bambu_profiles.py --machine "<printer preset>" --process "<process preset>" --filament "<filament preset>" --bed-type "<plate name>" --out <project>/work/inputs
```

Repeat `--filament` for each slot; `--colour #RRGGBB` sets slot colours in order. The script follows each preset's `inherits` chain and merges its `include` templates, which hold the start, end and filament-change G-code; a profile without them slices with a generic start sequence. Without `--bed-type` the slice uses the slicer's default plate and its bed temperature. Pin `curr_bed_type` in `expected_settings`, and after the first export of a project check the sliced G-code for the printer's own start sequence and the intended bed temperature. The export checks do not cover either.

`process_overrides` holds the project's intentional process changes as exact serialized values (usually strings). The exporter applies them on top of the process profile, verifies them in the exported project and registers them in `different_settings_to_system`. Change walls, infill and similar settings here and leave the resolved profile as generated. When the user has changed settings in the slicer and saved the project, copy those values from its `Metadata/project_settings.config` into the overrides before exporting again; otherwise the export replaces them. `expected_settings` verifies additional CLI-reopened values. Preserve filament/printer override markers from native export.

## Parts and plates

Each object is a print assembly; its parts share alignment and use one-based filament slots. Part names must be unique. Transforms follow 3MF's 12-number convention: output x = x*t0+y*t3+z*t6+t9 (similarly y/z). Use rigid rotations/translations, with part minimum z >= 0; assembly `position` supplies bed x/y translation within its plate. Upper accents may begin above z=0.

An object may carry a one-based `plate`; objects without it share plate 1. Number plates from 1 without gaps. Use separate plates for parts that cannot share a bed or that print at different times. Assign plates explicitly; the slicer's own arrangement (`--arrange 1`) moves objects between plates and may rotate them. The exporter writes the plate assignments into the project metadata and places each plate where the slicer lays it out, so the native project opens with the same plates and every plate is sliced. The slicer fills a grid of ceil(sqrt(plate count)) columns along +x, then continues on rows along -y, spaced 1.2 times the printable width and depth (override with `bambu.plate_stride` and `bambu.plate_stride_y`). Object positions must stay inside the printable area of their plate; the exporter checks this from the sliced layout. A slicer exit code of -50 means an object lies partly outside its plate: check its `plate` and `position`. Inspect the final layout and relevant paths.

Optional `mesh_deflection` defaults to 0.015 mm; `timeout_seconds` to 1800 per subprocess. `dependencies` adds files to cache invalidation. `presentation` controls output CAD visibility/colors and the software-rendered axonometric preview, not print orientation. `preserve_objects` checks existence only. `design_intent` guides the agent; visual review establishes actual appearance preservation.

## Run and inspect

```text
python <skill>/scripts/export_project.py <project>/print-project.json
python <skill>/scripts/export_project.py <project>/print-project.json --force
```

Use a separate output directory for each revision. Generated outputs may be replaced on rerun; treat human-edited outputs as a new source first. Source and output CAD must differ. Native 3MF is published only after checks pass. A failure can leave new CAD/preview in the output directory; do not deliver a mixed or failed run.

One final JSON line reports `ok`, `cached`, or `error`, paths, elapsed time and log location. Progress lives in `work/status.json`, solid/mesh results in `work/cad-checks.json`. Read only the tail of `work/export.log` on failure. A lock prevents concurrent runs; remove a stale lock only after confirming no exporter is running.

Cache checks manifest, CAD, profiles, helper code, explicit dependencies, tool file metadata and output hashes.

Checks cover exported solids, closed tessellations, CAD reopen/visibility, settings, named filament assignments, one sliced G-code per manifest plate, objects inside the printable area, and optional forbidden feature labels such as `Support` or `Brim`. The result lists each plate's objects, estimated time and filament mass taken from the sliced G-code. They do not establish mechanism travel, all interference, all lettering strokes, strength, removability or desktop Open Project persistence. Apply additional checks only when relevant to the change. `slice:false` cannot validate toolpaths. This helper supports normal parts on one or more plates; use native slicer workflows for modifiers or other slicers.
