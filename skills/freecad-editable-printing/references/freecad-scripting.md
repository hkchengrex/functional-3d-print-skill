# Scripted FreeCAD PartDesign models

Read this when writing or debugging a build script that creates an editable model. Run build scripts with FreeCAD's bundled Python. The rules below were checked on FreeCAD 1.1.

## Structure

Keep one `Parameters` spreadsheet with aliased cells and units, one PartDesign body per printed part, sketches attached to origin planes, and features driven by expressions. A person then edits the spreadsheet and recomputes.

```python
doc = App.newDocument('Model')
sheet = doc.addObject('Spreadsheet::Sheet', 'Parameters')
sheet.set('A2', 'Width'); sheet.set('B2', '60 mm'); sheet.setAlias('B2', 'Width')
doc.recompute()

body = doc.addObject('PartDesign::Body', 'Part')
plane = [o for o in body.Origin.OriginFeatures if o.Role == 'XY_Plane'][0]
s = body.newObject('Sketcher::SketchObject', 'BaseSketch')
s.AttachmentSupport = [(plane, '')]
s.MapMode = 'FlatFace'
# add geometry and geometric constraints, then one driven dimension per size:
c = s.addConstraint(Sketcher.Constraint('Distance', 0, 60))
s.setExpression(f'Constraints[{c}]', 'Parameters.Width')

pad = body.newObject('PartDesign::Pad', 'BasePad')
pad.Profile = s
pad.setExpression('Length', 'Parameters.Height')
doc.recompute()
assert s.FullyConstrained and 'Invalid' not in s.State
assert 'Invalid' not in pad.State and not pad.Shape.isNull()
```

Assert after every feature. A feature's `State` can be up to date while its profile sketch is Invalid and its shape is null, so check the sketch state, the feature state and `Shape.isNull()`.

## Expressions

- Prefix every alias with the spreadsheet name: `Parameters.Wall + Parameters.Gap`. A bare alias leaves the sketch Invalid without an error message. A helper that prefixes known aliases with a regular expression prevents this.
- A sketch's normal may point along the negative axis. Multiply an attachment offset by the sign of the sketch normal instead of assuming it.
- Binding an expression to `AttachmentOffset.Rotation.Angle` resets the rotation axis to the sketch normal. To centre geometry about an angle, build one feature at the apex and use two half polar patterns, one of them `Reversed`.
- For a zero distance use a `PointOnObject` constraint to the axis, not a distance constraint of 0.

## Sketches

- Join the lines and arcs of a stadium or rounded outline with endpoint `Tangent` constraints. Pinning a line endpoint at the extreme of a circle is numerically singular and the sketch goes Invalid.
- Put roundings in the sketch as tangent arcs. Treat `PartDesign::Fillet` and `PartDesign::Chamfer` as non-parametric: their edge links break when an upstream dimension changes, on pads as well as revolutions.

## Features

- Set `ReferenceAxis` on a Revolution or Groove before the first recompute, or it is Invalid.
- Pad and Pocket direction varies with the sketch. After creating one, compare the body volume before and after and flip `Reversed` if it moved the wrong way. Where the volume cannot tell, read the bounding box of the feature's `AddSubShape`.
- A pocket whose sketch lies outside the body cuts nothing, so a direction probe fails. For a centred grid of holes, cut it from a slab wider than the part and trim the slab afterwards.
- `Pocket` with `Type='ThroughAll'` and `Midplane` from an origin plane is unreliable. Use a fixed `Length` from an offset sketch plane.

## Patterns

Build repeated geometry (hole grids, slots, honeycombs) from one small sketch and one pattern feature, never from many constrained sketch elements.

```python
grid = body.newObject('PartDesign::LinearPattern', 'HoleGrid')
grid.Originals = [pocket]
grid.Direction = (sketch, ['H_Axis']); grid.Mode = 'Spacing'
grid.Spacings = [-1.0]; grid.Spacings2 = [-1.0]      # -1 means "use Offset"
grid.setExpression('Offset', 'Parameters.Pitch')
grid.setExpression('Occurrences', 'Parameters.Columns')
grid.Direction2 = (sketch, ['V_Axis']); grid.Mode2 = 'Spacing'
grid.setExpression('Offset2', 'Parameters.Pitch')
grid.setExpression('Occurrences2', 'Parameters.Rows')
body.Tip = grid
doc.recompute()
```

- Set `body.Tip` to the pattern after configuring it. A pattern created before its `Originals` are set does not become the tip; later features are inserted before it and the body shape ignores it.
- `Spacings2` starts as `[0.0]`, which puts the second row on top of the first. Set both spacing lists to `[-1.0]` before the occurrences.
- A direction can be a sketch axis or a sketch edge: `(sketch, ['Edge1'])` patterns along a sloped line.

## Measuring and checking

- `Shape.BoundBox` is loose for toroidal faces. Use `Shape.optimalBoundingBox()` for plate-fit checks.
- A body's compound shape has no `CenterOfMass`. Use `Shape.Solids[0].CenterOfMass`.
- `Shape.isInside()` probes and booleans against a solid with many holes are slow. Read planar faces instead: select faces by their plane, count hole wires, use `Face.isInside` for the few point tests, and run joint booleans on the mating features' `AddSubShape` only.

## Build time

- The default run builds and checks the nominal model only. Put parameter-variant sweeps behind a flag.
- Print stage timings to stderr so a slow stage is visible.
