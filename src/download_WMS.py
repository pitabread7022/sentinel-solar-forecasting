from pathlib import Path
import requests

URL = "https://gml.noaa.gov/aftp/data/radiation/surfrad/realtime/sxf/sxf26346.dat"
OUTPUT_FILE = Path("data/sxf26346.dat")


def fetch_surfrad_data(url: str = URL, output_path: Path = OUTPUT_FILE) -> str:
    headers = {"User-Agent": "Mozilla/5.0 (Python SURFRAD client)"}
    response = requests.get(url, headers=headers, timeout=30)
    response.raise_for_status()

    text = response.text
    output_path.write_text(text, encoding="utf-8")
    return text


def preview_lines(text: str, max_lines: int = 10) -> None:
    lines = text.splitlines()
    print(f"Total lines: {len(lines)}")
    for idx, line in enumerate(lines[:max_lines], start=1):
        fields = line.split()
        print(f"Line {idx} ({len(fields)} fields): {line}")


if __name__ == "__main__":
    raw_text = fetch_surfrad_data()
    preview_lines(raw_text)