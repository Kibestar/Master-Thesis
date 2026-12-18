#!/usr/bin/env python3

import argparse
import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from Tsensor_validation import (
    REPOSITORY_ROOT,
    SCRIPT_DIR,
    STYLE_FILE,
    read_channel,
    resistance_to_temperature,
)


DEFAULT_DATA = max(
    (SCRIPT_DIR / "data").glob("*.csv"),
    key=lambda path: path.name,
    default=None,
)
DEFAULT_OUTPUT = (
    REPOSITORY_ROOT / "figures" / "chapter-02" / "Tsensor_validation_new_data.pdf"
)
CHANNELS = (
    (
        "Channel A",
        "timestamp_Ch a",
        "Ch a_value",
        "timestamp_CH A temperature",
        "CH A temperature_value",
    ),
    (
        "Channel B",
        "timestamp_Ch B",
        "Ch B_value",
        "timestamp_CH B temperature",
        "CH B temperature_value",
    ),
)


def read_optional_channel(path: Path, timestamp_column: str, value_column: str):
    with path.open(newline="", encoding="utf-8") as csv_file:
        reader = csv.DictReader(csv_file)
        if not {timestamp_column, value_column}.issubset(reader.fieldnames or []):
            return None

    return read_channel(path, timestamp_column, value_column)


def plot_sensor_validation(data_path: Path, output_path: Path) -> None:
    channel_data = []
    origin = None
    for label, timestamp_column, value_column, temp_timestamp, temp_value in CHANNELS:
        timestamps, values = read_channel(
            data_path,
            timestamp_column,
            value_column,
        )
        recorded_temperatures = read_optional_channel(
            data_path,
            temp_timestamp,
            temp_value,
        )
        origin = timestamps[0] if origin is None else min(origin, timestamps[0])
        channel_data.append((label, timestamps, values, recorded_temperatures))

    with plt.style.context(STYLE_FILE):
        figure, axes = plt.subplots(
            2,
            1,
            sharex=True,
            figsize=(6.69, 5.0),
            gridspec_kw={"hspace": 0.1},
        )
        resistance_axis, temperature_axis = axes

        for label, timestamps, values, recorded_temperatures in channel_data:
            elapsed_resistance_minutes = [
                (timestamp - origin) / 60 for timestamp in timestamps
            ]
            resistance_axis.plot(
                elapsed_resistance_minutes,
                values,
                label=label,
            )
            if recorded_temperatures is None:
                temperature_timestamps = timestamps
                temperatures = [
                    resistance_to_temperature(label, resistance)
                    if resistance > 0
                    else float("nan")
                    for resistance in values
                ]
            else:
                temperature_timestamps, temperatures = recorded_temperatures
            elapsed_temperature_minutes = [
                (timestamp - origin) / 60 for timestamp in temperature_timestamps
            ]
            temperature_axis.plot(
                elapsed_temperature_minutes,
                temperatures,
                label=label if recorded_temperatures is None else None,
            )
        temperature_axis.hlines(77, 0, 15, colors="red", linestyles="dashed", label="77 K", linewidth=1)
        temperature_axis.legend()
        resistance_axis.set_ylabel("Resistance (Ohm)")
        temperature_axis.set_ylabel("Temperature (K)")
        resistance_axis.set_ylim(-100, 2000)
        temperature_axis.set_ylim(0, 300)
        resistance_axis.set_xlim(0, 15)
        resistance_axis.grid()
        temperature_axis.grid()
        resistance_axis.legend(loc="upper left")
        figure.supxlabel("Time (min)")
        output_path.parent.mkdir(parents=True, exist_ok=True)
        figure.savefig(output_path)
        plt.close(figure)


def parse_args():
    parser = argparse.ArgumentParser(
        description="Plot sensor temperatures and resistances over time."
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

    output_path = args.output.resolve()
    plot_sensor_validation(args.data.resolve(), output_path)
    print(f"Saved temperature and resistance plot to {output_path}")


if __name__ == "__main__":
    main()
