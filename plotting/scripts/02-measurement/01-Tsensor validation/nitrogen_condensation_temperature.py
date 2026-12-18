#!/usr/bin/env python3

import math

from CoolProp.CoolProp import PropsSI


# Set the nitrogen absolute pressure here.
PRESSURE = 970
PRESSURE_UNIT = "hPa"  # Supported units: Pa, kPa, bar

PRESSURE_TO_PA = {
    "Pa": 1,
    "kPa": 1_000,
    "hPa": 100,
    "bar": 100_000,
}


def main() -> None:
    if PRESSURE_UNIT not in PRESSURE_TO_PA:
        supported_units = ", ".join(PRESSURE_TO_PA)
        raise ValueError(
            f"Unsupported pressure unit {PRESSURE_UNIT!r}. "
            f"Use one of: {supported_units}."
        )
    if not math.isfinite(PRESSURE) or PRESSURE <= 0:
        raise ValueError("Pressure must be a finite positive absolute pressure.")

    pressure_pa = PRESSURE * PRESSURE_TO_PA[PRESSURE_UNIT]
    saturation_temperature_k = PropsSI(
        "T",
        "P",
        pressure_pa,
        "Q",
        0,
        "Nitrogen",
    )
    saturation_temperature_c = saturation_temperature_k - 273.15

    print(f"Nitrogen pressure: {PRESSURE:g} {PRESSURE_UNIT} (absolute)")
    print(
        f"Condensation (saturation) temperature: "
        f"{saturation_temperature_k:.2f} K "
        f"({saturation_temperature_c:.2f} deg C)"
    )


if __name__ == "__main__":
    main()
