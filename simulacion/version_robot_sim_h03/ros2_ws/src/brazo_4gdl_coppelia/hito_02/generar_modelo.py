"""Compone el brazo validado con un chasis 4WD provisional."""
import math
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


def add_link(robot, name, geometry, origin, mass, inertia, color, rpy="0 0 0"):
    link = ET.SubElement(robot, "link", name=name)
    inertial = ET.SubElement(link, "inertial")
    ET.SubElement(inertial, "origin", xyz=origin)
    ET.SubElement(inertial, "mass", value=str(mass))
    ET.SubElement(inertial, "inertia", ixx=str(inertia[0]), ixy="0",
                  ixz="0", iyy=str(inertia[1]), iyz="0", izz=str(inertia[2]))
    for kind in ("visual", "collision"):
        part = ET.SubElement(link, kind)
        ET.SubElement(part, "origin", xyz=origin, rpy=rpy)
        ET.SubElement(ET.SubElement(part, "geometry"), geometry[0], geometry[1])
        if kind == "visual":
            material = ET.SubElement(part, "material", name=name + "_color")
            ET.SubElement(material, "color", rgba=color)
    return link


def add_joint(robot, name, kind, child, xyz):
    joint = ET.SubElement(robot, "joint", name=name, type=kind)
    ET.SubElement(joint, "parent", link="chasis")
    ET.SubElement(joint, "child", link=child)
    ET.SubElement(joint, "origin", xyz=xyz)
    return joint


def main(description, output):
    model = ET.parse(description / "urdf" / "brazo_4gdl.urdf")
    robot = model.getroot()
    robot.set("name", "manipulador_provisional")
    for mesh in robot.iter("mesh"):
        path = description / "meshes" / Path(mesh.attrib["filename"]).name
        mesh.set("filename", str(path.resolve(strict=True)))

    # Cotas nominales de parametros_robot.m. El origen del chasis está en el suelo.
    length, width, deck_height = 0.20, 0.14, 0.12
    track, wheelbase, radius = 0.165, 0.14, 0.03
    deck_thickness, wheel_width = 0.035, 0.018
    chassis_mass, wheel_mass = 1.0, 0.04
    deck_origin = f"0 0 {deck_height - deck_thickness / 2}"
    squared_axes = (width**2 + deck_thickness**2,
                    length**2 + deck_thickness**2, length**2 + width**2)
    add_link(robot, "chasis", ("box", {"size": f"{length} {width} {deck_thickness}"}),
             deck_origin, chassis_mass, [chassis_mass * d / 12 for d in squared_axes],
             "0.14 0.28 0.41 1")
    add_joint(robot, "montaje_brazo", "fixed", "base_link", f"0.03 0 {deck_height}")

    # Girar cada cilindro de Z a Y para alinearlo con el eje de la junta.
    radial_inertia = wheel_mass * (3 * radius**2 + wheel_width**2) / 12
    axle_inertia = wheel_mass * radius**2 / 2
    for axle, x in (("del", wheelbase / 2), ("tras", -wheelbase / 2)):
        for side, y in (("izq", track / 2), ("der", -track / 2)):
            wheel = f"rueda_{axle}_{side}"
            link = add_link(robot, wheel,
                            ("cylinder", {"radius": str(radius), "length": str(wheel_width)}),
                            "0 0 0", wheel_mass, (radial_inertia, axle_inertia, radial_inertia),
                            "0.11 0.11 0.13 1", f"{-math.pi / 2} 0 0")
            marker = ET.SubElement(link, "visual")
            side_sign = math.copysign(1, y)
            ET.SubElement(marker, "origin", xyz=f"0.016 {side_sign * (wheel_width / 2 + 0.001)} 0")
            ET.SubElement(ET.SubElement(marker, "geometry"), "box", size="0.015 0.002 0.004")
            ET.SubElement(ET.SubElement(marker, "material", name=wheel + "_marca"),
                          "color", rgba="0.97 0.72 0.23 1")
            joint = add_joint(robot, f"giro_{wheel}", "continuous", wheel, f"{x} {y} {radius + 0.002}")
            ET.SubElement(joint, "axis", xyz="0 1 0")
            ET.SubElement(joint, "limit", effort="0.12", velocity="12")

    ET.indent(model)
    model.write(output, encoding="utf-8", xml_declaration=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
