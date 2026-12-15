#!/usr/bin/env python3

import argparse
import csv
import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.transforms import blended_transform_factory


SCRIPT_DIR = Path(__file__).resolve().parent
REPOSITORY_ROOT = SCRIPT_DIR.parents[3]
DEFAULT_DATA = next(
    (SCRIPT_DIR / "data").glob("*.csv"),
    None,
)
DEFAULT_OUTPUT = (
    REPOSITORY_ROOT / "figures" / "chapter-02" / "Tsensor_validation.pdf"
)
STYLE_FILE = REPOSITORY_ROOT / "plotting" / "styles" / "thesis.mplstyle"
X_AXIS_CUTS = ((5.0, 11.0), (20.0, 29))
CALIBRATION = {
    "Channel A": {
        "thresholds": (1912.93, 1242.35),
        "coefficients": (
            (
                8.187849601187716,
                -125.81474423264427,
                928.4912364057099,
                -3320.9095491078265,
                6755.590178148228,
                -7210.754649805236,
                3393.82787052727,
            ),
            (
                -399.756019807317,
                3231.607093284097,
                -10436.992861616349,
                17306.92562754016,
                -15297.132410445583,
                6850.881798401684,
                -1024.0538293777952,
            ),
            (
                -1378722.2086862787,
                9130188.80967176,
                -25156911.004620735,
                36916831.7158178,
                -30430472.474445794,
                13359729.870043136,
                -2440418.0786040984,
            ),
        ),
    },
    "Channel B": {
        "thresholds": (2163.7, 1321.74),
        "coefficients": (
            (
                -1.7751461115013227,
                51.331536203019645,
                -309.69190151064873,
                1309.1422348780293,
                -2784.0338990697273,
                3241.5764036195596,
                -1269.1901597637777,
            ),
            (
                1061.4048140756647,
                -10970.583283884307,
                47077.09058616899,
                -106873.90052219976,
                135589.60669399277,
                -90813.8281151188,
                25280.500719535117,
            ),
            (
                -828148.5229502108,
                5767729.659818356,
                -16708921.061898906,
                25772484.94152794,
                -22323125.9100986,
                10295279.87210212,
                -1975028.3003496402,
            ),
        ),
    },
}


def read_channel(path: Path, timestamp_column: str, value_column: str):
    timestamps = []
    values = []

    with path.open(newline="", encoding="utf-8") as csv_file:
        reader = csv.DictReader(csv_file)
        required_columns = {timestamp_column, value_column}
        missing_columns = required_columns.difference(reader.fieldnames or [])
        if missing_columns:
            missing = ", ".join(sorted(missing_columns))
            raise ValueError(f"Missing required CSV column(s): {missing}")

        for row in reader:
            try:
                timestamp = float(row[timestamp_column])
                value = float(row[value_column])
            except (TypeError, ValueError):
                continue

            if math.isfinite(timestamp) and math.isfinite(value):
                timestamps.append(timestamp)
                values.append(value)

    if not timestamps:
        raise ValueError(f"No valid samples found for {value_column}")

    return timestamps, values


def resistance_to_temperature(channel: str, resistance: float) -> float:
    if resistance <= 0 or not math.isfinite(resistance):
        return math.nan

    calibration = CALIBRATION[channel]
    first_threshold, second_threshold = calibration["thresholds"]
    if resistance >= first_threshold:
        coefficients = calibration["coefficients"][0]
    elif resistance >= second_threshold:
        coefficients = calibration["coefficients"][1]
    else:
        coefficients = calibration["coefficients"][2]

    normalized_resistance = 1000 / resistance
    temperature = float(
        np.polynomial.polynomial.polyval(
            normalized_resistance,
            coefficients,
        )
    )
    return temperature if 3.5 <= temperature <= 300 else math.nan


def plot_sensor_validation(data_path: Path, output_path: Path) -> None:
    channels = (
        ("Channel A", "timestamp_Ch a", "Ch a_value"),
        ("Channel B", "timestamp_Ch B", "Ch B_value"),
    )

    channel_data = []
    origin = None
    for label, timestamp_column, value_column in channels:
        timestamps, values = read_channel(
            data_path,
            timestamp_column,
            value_column,
        )
        origin = timestamps[0] if origin is None else min(origin, timestamps[0])
        channel_data.append((label, timestamps, values))

    maximum_time = max(
        (timestamp - origin) / 60
        for _, timestamps, _ in channel_data
        for timestamp in timestamps
    )

    ranges = (
        (0.0, X_AXIS_CUTS[0][0]),
        (X_AXIS_CUTS[0][1], X_AXIS_CUTS[1][0]),
        (X_AXIS_CUTS[1][1], maximum_time),
    )

    with plt.style.context(STYLE_FILE):
        figure, axes = plt.subplots(
            2,
            3,
            sharex="col",
            sharey="row",
            figsize=(6.69, 5.0),
            gridspec_kw={
                "width_ratios": [5, 9, 3.75],
                "wspace": 0.05,
                "hspace": 0.1,
            },
        )
        resistance_axes = axes[0]
        temperature_axes = axes[1]

        for label, timestamps, values in channel_data:
            elapsed_minutes = [
                (timestamp - origin) / 60 for timestamp in timestamps
            ]
            temperatures = [
                (
                    resistance_to_temperature(label, resistance)
                    if resistance > 0
                    else math.nan
                )
                for resistance in values
            ]
            for resistance_axis, temperature_axis, (start, end) in zip(
                resistance_axes,
                temperature_axes,
                ranges,
            ):
                indices = [
                    index
                    for index, elapsed in enumerate(elapsed_minutes)
                    if start <= elapsed <= end
                ]
                resistance_axis.plot(
                    [elapsed_minutes[index] for index in indices],
                    [values[index] for index in indices],
                    label=label,
                )
                temperature_axis.plot(
                    [elapsed_minutes[index] for index in indices],
                    [temperatures[index] for index in indices],
                    label=label,
                )

        for resistance_axis, temperature_axis, (start, end) in zip(
            resistance_axes,
            temperature_axes,
            ranges,
        ):
            resistance_axis.set_xlim(start, end)
            temperature_axis.set_xlim(start, end)

        resistance_axes[0].set_ylabel("Resistance (Ohm)")
        temperature_axes[0].set_ylabel("Temperature (K)")
        resistance_axes[0].set_ylim(-100, 2000)
        temperature_axes[0].set_ylim(0, 300)
        for axis in axes.flat:
            axis.grid()
        resistance_axes[0].legend(loc="upper left")

        zone_labels = (
            "Room temperature",
            "Sensor A in liquid N2",
            "Sensor B\nin liquid N2",
        )
        annotation_y = 400
        for axis, label in zip(resistance_axes, zone_labels):
            annotation_transform = blended_transform_factory(
                axis.transAxes,
                axis.transData,
            )
            axis.annotate(
                "",
                xy=(0.98, annotation_y),
                xytext=(0.02, annotation_y),
                xycoords=annotation_transform,
                textcoords=annotation_transform,
                arrowprops={
                    "arrowstyle": "<|-|>",
                    "color": "black",
                    "linewidth": 1,
                },
            )
            axis.text(
                0.5,
                annotation_y,
                label,
                transform=annotation_transform,
                ha="center",
                va="center",
                fontsize=8,
                bbox={
                    "facecolor": "white",
                    "edgecolor": "none",
                    "pad": 2,
                },
            )

        for axis in resistance_axes:
            axis.tick_params(axis="x", which="both", labelbottom=False)

        for row in axes:
            row[0].spines["right"].set_visible(False)
            row[1].spines["left"].set_visible(False)
            row[1].spines["right"].set_visible(False)
            row[2].spines["left"].set_visible(False)

        for axis in resistance_axes[1:]:
            axis.tick_params(axis="y", which="both", left=False, labelleft=False)
        for axis in temperature_axes[1:]:
            axis.tick_params(axis="y", which="both", left=False, labelleft=False)

        diagonal_extent = 0.5
        break_kwargs = {
            "marker": [
                (-1, -diagonal_extent),
                (1, diagonal_extent),
            ],
            "markersize": 12,
            "linestyle": "none",
            "color": "black",
            "mec": "black",
            "mew": 1,
            "clip_on": False,
        }
        for row in axes:
            for axis, x_position in (
                (row[0], 1),
                (row[1], 0),
                (row[1], 1),
                (row[2], 0),
            ):
                axis.plot(
                    [x_position, x_position],
                    [0, 1],
                    transform=axis.transAxes,
                    **break_kwargs,
                )

        figure.supxlabel("Time (min)")
        output_path.parent.mkdir(parents=True, exist_ok=True)
        figure.savefig(output_path)
        plt.close(figure)


def parse_args():
    parser = argparse.ArgumentParser(
        description="Plot Channel A and Channel B resistance and temperature."
    )
    parser.add_argument(
        "data",
        nargs="?",
        type=Path,
        default=DEFAULT_DATA,
        help="CSV file containing the sensor measurements.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help="PDF output path.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.data is None:
        raise FileNotFoundError(f"No CSV file found in {SCRIPT_DIR / 'data'}")

    plot_sensor_validation(args.data.resolve(), args.output.resolve())
    print(f"Saved resistance plot to {args.output.resolve()}")


if __name__ == "__main__":
    main()