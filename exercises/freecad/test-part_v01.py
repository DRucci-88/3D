# Builds exercises/freecad/test-part_v01.FCStd: a filleted box with 4 holes,
# a flange and a spur gear, each as its own PartDesign Body, driven by a Params spreadsheet.
# Run inside FreeCAD (Macro > Execute or exec(open(path).read())).
import FreeCAD as App

DOC_NAME = "Test_Part"
doc = App.newDocument(DOC_NAME)
doc.Label = "Test Part"

# ---------- Params ----------
params = [
    # box
    ("box_l", "50 mm"), ("box_w", "30 mm"), ("box_h", "20 mm"),
    ("box_fillet", "2 mm"), ("box_hole_d", "5 mm"), ("box_hole_inset", "10 mm"),
    # flange
    ("fl_od", "100 mm"), ("fl_t", "10 mm"), ("fl_bore", "20 mm"),
    ("fl_bolt_d", "8 mm"), ("fl_pcd", "70 mm"),
    # gear
    ("gear_teeth", "20"), ("gear_module", "2 mm"), ("gear_pa", "20 deg"),
    ("gear_t", "20 mm"), ("gear_bore", "10 mm"),
    # layout
    ("gap", "30 mm"),
]
sheet = doc.addObject("Spreadsheet::Sheet", "Params")
for i, (alias, val) in enumerate(params, start=1):
    sheet.set(f"A{i}", alias)
    sheet.set(f"B{i}", f"={val}" if not val.replace(".", "").isdigit() else val)
    sheet.setAlias(f"B{i}", alias)
doc.recompute()


def body(name, label):
    b = doc.addObject("PartDesign::Body", name)
    b.Label = label
    return b


def sub_cyl(b, name, dia_expr, h_expr, x_expr, y_expr, z_expr="0 mm"):
    c = doc.addObject("PartDesign::SubtractiveCylinder", name)
    b.addObject(c)
    c.setExpression("Radius", f"({dia_expr}) / 2")
    c.setExpression("Height", h_expr)
    c.setExpression(".Placement.Base.x", x_expr)
    c.setExpression(".Placement.Base.y", y_expr)
    c.setExpression(".Placement.Base.z", z_expr)
    return c


# ---------- 1. Box ----------
box_body = body("Box", "Box")
box = doc.addObject("PartDesign::AdditiveBox", "BoxBase")
box_body.addObject(box)
box.setExpression("Length", "Params.box_l")
box.setExpression("Width", "Params.box_w")
box.setExpression("Height", "Params.box_h")
doc.recompute()
fil = doc.addObject("PartDesign::Fillet", "BoxFillet")
box_body.addObject(fil)
fil.Base = (box, [f"Edge{i}" for i in range(1, 13)])
fil.setExpression("Radius", "Params.box_fillet")
doc.recompute()
i = 0
for xe in ("Params.box_hole_inset", "Params.box_l - Params.box_hole_inset"):
    for ye in ("Params.box_hole_inset", "Params.box_w - Params.box_hole_inset"):
        i += 1
        sub_cyl(box_body, f"BoxHole{i}", "Params.box_hole_d", "Params.box_h", xe, ye)

# ---------- 2. Flange ----------
fl_body = body("Flange", "Flange")
disc = doc.addObject("PartDesign::AdditiveCylinder", "FlangeDisc")
fl_body.addObject(disc)
disc.setExpression("Radius", "Params.fl_od / 2")
disc.setExpression("Height", "Params.fl_t")
sub_cyl(fl_body, "FlangeBore", "Params.fl_bore", "Params.fl_t", "0 mm", "0 mm")
for k, (xe, ye) in enumerate([("Params.fl_pcd / 2", "0 mm"), ("0 mm", "Params.fl_pcd / 2"),
                              ("-Params.fl_pcd / 2", "0 mm"), ("0 mm", "-Params.fl_pcd / 2")], 1):
    sub_cyl(fl_body, f"FlangeBolt{k}", "Params.fl_bolt_d", "Params.fl_t", xe, ye)
fl_body.setExpression(".Placement.Base.x", "Params.box_l + Params.gap + Params.fl_od / 2")
fl_body.setExpression(".Placement.Base.y", "Params.box_w / 2")

# ---------- 3. Spur gear (PartDesign InvoluteGear; Gear workbench not installed) ----------
import InvoluteGearFeature
gear_body = body("Gear", "Spur Gear")
doc.recompute()
App.ActiveDocument = doc
import FreeCADGui as Gui
try:
    Gui.ActiveDocument.ActiveView.setActiveObject("pdbody", gear_body)
except Exception:
    pass
profile = InvoluteGearFeature.makeInvoluteGear("GearProfile")
if profile not in gear_body.Group:
    gear_body.addObject(profile)
profile.setExpression("NumberOfTeeth", "Params.gear_teeth")
profile.setExpression("Modules", "Params.gear_module")
profile.setExpression("PressureAngle", "Params.gear_pa")
profile.HighPrecision = False
profile.ExternalGear = True
doc.recompute()
pad = doc.addObject("PartDesign::Pad", "GearPad")
gear_body.addObject(pad)
pad.Profile = profile
pad.setExpression("Length", "Params.gear_t")
doc.recompute()
sub_cyl(gear_body, "GearBore", "Params.gear_bore", "Params.gear_t", "0 mm", "0 mm")
gear_body.setExpression(".Placement.Base.x",
    "Params.box_l + Params.gap + Params.fl_od + Params.gap + Params.gear_module * (Params.gear_teeth + 2) / 2")
gear_body.setExpression(".Placement.Base.y", "Params.box_w / 2")

doc.recompute()
try:
    Gui.ActiveDocument.ActiveView.setActiveObject("pdbody", None)
except Exception:
    pass
