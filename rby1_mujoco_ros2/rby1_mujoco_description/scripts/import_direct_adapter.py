"""Convert Wuji's Direct-Adapter-Mount.step (mm, 6061 alloy) to a metre STL.

Offline asset preparation only; requires cadquery-ocp. The mesh origin is the
arm flange centre, +Z points toward the hand, and the palm seat is at z=30 mm.
"""
import argparse
import json
from pathlib import Path

from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
from OCP.BRepGProp import BRepGProp
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.GProp import GProp_GProps
from OCP.gp import gp_Pnt, gp_Trsf
from OCP.IFSelect import IFSelect_RetDone
from OCP.STEPControl import STEPControl_Reader
from OCP.StlAPI import StlAPI_Writer


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    reader = STEPControl_Reader()
    if reader.ReadFile(str(args.source)) != IFSelect_RetDone:
        raise ValueError("Cannot read direct adapter STEP")
    assert reader.TransferRoots() == 1
    scale = gp_Trsf()
    scale.SetScale(gp_Pnt(0, 0, 0), 0.001)
    shape = BRepBuilderAPI_Transform(reader.OneShape(), scale, True).Shape()
    properties = GProp_GProps()
    BRepGProp.VolumeProperties_s(shape, properties)
    # The source STEP specifies 6061 alloy at 2700 kg/m^3.
    density = 2700.0
    mass = properties.Mass() * density
    assert abs(mass - 0.0749904493) < 1e-10
    centre = properties.CentreOfMass()
    inertia = properties.MatrixOfInertia()
    print(json.dumps({
        "mass_kg": mass,
        "centre_m": [centre.X(), centre.Y(), centre.Z()],
        "inertia_kg_m2": [[inertia.Value(i, j) * density for j in range(1, 4)]
                           for i in range(1, 4)],
    }, indent=2))
    BRepMesh_IncrementalMesh(shape, 0.00005, False, 0.15, False)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    writer = StlAPI_Writer()
    writer.ASCIIMode = False
    if not writer.Write(shape, str(args.output)):
        raise ValueError("Cannot write direct adapter STL")


if __name__ == "__main__":
    main()
