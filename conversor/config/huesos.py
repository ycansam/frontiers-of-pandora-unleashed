"""Correspondencia de huesos: Snowdrop (humano) <- Dunia (soldado de Avatar: The Game). Solo datos."""

# destino -> (origen, hijo que define la direccion del hueso o None, par que define el giro o None)
HUESOS: dict[str, tuple[str, str | None, tuple[str, str] | None]] = {
    "C_pelvis": ("Pelvis", "C_spine_01", ("L_upperLeg", "R_upperLeg")),
    "C_spine_01": ("Spine", "C_spine_03", None),
    "C_spine_03": ("Spine1", "C_spine_04", None),
    "C_spine_04": ("Spine2", "C_neck_01", ("L_shoulder", "R_shoulder")),
    "C_neck_01": ("Neck", "C_head", None),
    "C_head": ("Head", None, None),
}
for _s in ("L", "R"):
    HUESOS.update({
        f"{_s}_shoulder": (f"{_s} Clavicle", f"{_s}_upperArm", None),
        f"{_s}_upperArm": (f"{_s} UpperArm", f"{_s}_lowerArm", None),
        f"{_s}_lowerArm": (f"{_s} Forearm", f"{_s}_hand", None),
        f"{_s}_hand": (f"{_s} Hand", f"{_s}_fingerMiddle_01", (f"{_s}_fingerIndex_01", f"{_s}_fingerPinky_01")),
        f"{_s}_upperLeg": (f"{_s} Thigh", f"{_s}_lowerLeg", None),
        f"{_s}_lowerLeg": (f"{_s} Calf", f"{_s}_foot", None),
        f"{_s}_foot": (f"{_s} Foot", f"{_s}_toeBase", None),
        f"{_s}_toeBase": (f"{_s} Toe", None, None),
        f"{_s}_fingerThumb_01": (f"{_s} Thumb02", f"{_s}_fingerThumb_02", None),
        f"{_s}_fingerThumb_02": (f"{_s} Thumb03", None, None),
    })
    for _dedo in ("Index", "Middle", "Ring", "Pinky"):
        for _k in (1, 2, 3):
            HUESOS[f"{_s}_finger{_dedo}_0{_k}"] = (
                f"{_s} {_dedo}0{_k}",
                f"{_s}_finger{_dedo}_0{_k + 1}" if _k < 3 else None,
                None,
            )

RAIZ = "C_pelvis"
