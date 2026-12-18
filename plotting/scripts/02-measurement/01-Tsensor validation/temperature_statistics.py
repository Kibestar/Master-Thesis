#!/usr/bin/env python3

import csv
import math
import statistics
from pathlib import Path


SCRIPT_DIR = Path(__file__).resolve().parent
DATA_DIR = SCRIPT_DIR / "data"
# Add one or more CSV filenames here. Relative filenames are resolved under data/.
DATA_FILES = ["2026-12-16_11-04-18_d4086ece.csv"]
CHANNELS = (
    ("Channel A", "timestamp_CH A temperature", "CH A temperature_value"),
    ("Channel B", "timestamp_CH B temperature", "CH B temperature_value"),
)
WINDOWS = (
    ("Room temperature (0-40 s)", 0, 40 / 60),
    ("Cold (20-80 min)", 20, 80),
)


def read_temperatures(data_path: Path):
    samples = {label: [] for label, _, _ in CHANNELS}
    with data_path.open(newline="", encoding="utf-8") as csv_file:
        reader = csv.DictReader(csv_file)
        required_columns = {
            column
            for _, timestamp_column, value_column in CHANNELS
            for column in (timestamp_column, value_column)
        }
        missing_columns = required_columns.difference(reader.fieldnames or [])
        if missing_columns:
            missing = ", ".join(sorted(missing_columns))
            raise ValueError(f"Missing required CSV column(s): {missing}")

        for row in reader:
            for label, timestamp_column, value_column in CHANNELS:
                try:
                    timestamp = float(row[timestamp_column])
                    temperature = float(row[value_column])
                except (TypeError, ValueError):
                    continue
                if math.isfinite(timestamp) and math.isfinite(temperature):
                    samples[label].append((timestamp, temperature))

    for label, channel_samples in samples.items():
        if not channel_samples:
            raise ValueError(f"No valid temperature samples found for {label}")
    return samples


def main() -> None:
    if not DATA_FILES:
        raise ValueError("Add at least one CSV filename to DATA_FILES.")

    for filename in DATA_FILES:
        data_path = Path(filename)
        if not data_path.is_absolute():
            data_path = DATA_DIR / data_path
        data_path = data_path.resolve()
        samples = read_temperatures(data_path)
        origin = min(
            timestamp
            for channel_samples in samples.values()
            for timestamp, _ in channel_samples
        )

        print(f"Data: {data_path}")
        for label, channel_samples in samples.items():
            print(f"\n{label}")
            for window_name, start_minutes, end_minutes in WINDOWS:
                temperatures = [
                    temperature
                    for timestamp, temperature in channel_samples
                    if start_minutes <= (timestamp - origin) / 60 <= end_minutes
                ]
                if not temperatures:
                    raise ValueError(f"No samples found for {label}, {window_name}")
                if len(temperatures) < 2:
                    raise ValueError(
                        f"At least two samples are required for an error "
                        f"calculation: {label}, {window_name}"
                    )

                sample_std = statistics.stdev(temperatures)
                standard_error = sample_std / math.sqrt(len(temperatures))
                print(
                    f"  {window_name}: mean = {statistics.mean(temperatures):.2f} K, "
                    f"population std = {statistics.pstdev(temperatures):.3f} K, "
                    f"sample std = {sample_std:.3f} K, "
                    f"standard error = {standard_error:.5f} K "
                    f"(n = {len(temperatures)})"
                )


if __name__ == "__main__":
    main()
