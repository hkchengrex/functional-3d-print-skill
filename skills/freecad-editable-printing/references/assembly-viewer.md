# Assembly viewer

[Part viewer](https://github.com/hkchengrex/part-viewer) is a separate local web app that shows a multipart model in the browser: one colour per part, dimension lines, a section plane, measuring, and step-by-step playback of an assembly declared in a file. Use it when the user wants to see how parts go together without opening FreeCAD, or to hand over assembly instructions. It is optional; install it only when the user wants it. It needs Node.js 24 or later and FreeCAD 1.1.

It is a display. It does not check clearance or interference, and it does not read 3MF files, colours or print settings. Mating checks stay in CAD ([mechanical-design.md](mechanical-design.md)); the slicer preview stays the check for the print.

## Open a model

From the viewer's folder, after `npm install`:

```text
npm run open -- <path to the .FCStd or STEP file> --no-browser
```

The last line printed is the model's address (`http://127.0.0.1:5180/#/m/<id>`). Give that address to the user; omit `--no-browser` to open it for them. The model is linked to the file: after a revision the same address shows the new geometry, with no second open. `npm run stop` stops the server.

## Prepare the model

- Every shown object whose shape has faces becomes one part; a PartDesign body is one part. Hide construction objects and anything that is not part of the product.
- The part id is the FreeCAD object `Name`; the displayed name is its `Label`. Give objects stable, descriptive names when creating them, because the assembly file refers to parts by id.
- Model bought hardware (screws, magnets, bearings, boards) as separate objects so it can be shown as reference parts.
- Place every part in its assembled position. Print-plate arrangement belongs to the slicer project.

## Declare the assembly

Write `<CAD file stem>.assembly.json` beside the CAD file and keep it with the project. The viewer infers nothing from geometry: a part with no declared motion does not move. Take the steps from the design intent, in the order a person assembles the product.

```json
{
  "schema_version": 1,
  "reference_parts": ["Magnet"],
  "hidden_parts": ["FitCoupon"],
  "steps": [
    { "title": "Start with the box", "parts": ["Box"] },
    { "title": "Press the magnet into its pocket", "parts": ["Magnet"],
      "approach": { "direction": [0, 0, 1], "distance": 15 } },
    { "title": "Twist the lid on", "note": "Turn until it stops.", "parts": ["Lid"],
      "approach": { "direction": [0, 0, 1], "distance": 25,
                    "rotate": { "axis": [0, 0, 1], "origin": [0, 0, 0], "angle_deg": 45 } } }
  ],
  "explode": { "Lid": { "direction": [0, 0, 1], "distance": 50 } },
  "states": [
    { "id": "open", "label": "Lid open", "poses": { "Lid": { "translate": [0, 60, 0] } } }
  ]
}
```

- Lengths are millimetres; directions, axes and origins are in the model's coordinates.
- `approach.direction` points from the seated position towards where the part starts, opposite to its travel. A part lowered into place has direction `[0, 0, 1]`.
- Set `approach.distance` longer than the engagement depth so the part starts clear of what it mates with. Add `rotate` for a part that is turned as it goes in.
- A part belongs to at most one step. Parts in no step are shown in place from the start.
- `explode` is optional: without an entry a part uses its step's approach. Add entries when parts stacked along one axis need increasing distances, or when the exploded view should differ from the assembly path.
- `states` hold other positions of the finished product (lid open, jaw retracted). A pose is `{"translate"}` or `{"rotate": {"axis", "origin", "angle_deg"}, "translate"}` (rotate, then translate), applied on top of the assembled position.
- `reference_parts` are not printed and are drawn translucent. `hidden_parts` (fit coupons, test pieces) start hidden.

The full format is `schema/assembly.schema.json` in the viewer's repository; its `examples/` folder has two complete files.

## Check

- `GET http://127.0.0.1:5180/api/models/<id>` returns the model with its `parts` (ids and labels) and a `warnings` list. An unknown part id in the assembly file is dropped with a warning; a file that fails the schema is ignored whole. Resolve every warning.
- Play every step and look at the exploded view when a browser is available. Confirm each part arrives from the side that is open in the real assembly and does not pass through another part.
- "Save" in the app's assembly editor stores a copy in the viewer, and that copy is used instead of the file beside the CAD file until "Reset saved override" removes it. If edits to the file have no effect, a saved copy exists. To keep the project file as the source, use "Download" in the editor, save the result over the project file, then reset the saved copy.
