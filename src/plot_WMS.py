from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

FILE_PATH = Path("data/sxf26346.dat")

# Standard SURFRAD 1-minute layout (48 fields):
# 0..5: year, doy, month, day, hour, minute
# 6: decimal_time, 7: sza_deg
# 8..47: 20 pairs of (value, flag) starting at index 8 (field 9)
PAIR_SPECS = [
    (8, "dw_solar"),       # Downwelling global shortwave (W/m^2)
    (10, "uw_solar"),      # Upwelling shortwave (W/m^2)
    (12, "direct_n"),      # Direct normal solar (W/m^2)
    (14, "diffuse"),       # Downwelling diffuse solar (W/m^2)
    (16, "dw_ir"),         # Downwelling thermal IR / longwave (W/m^2)
    (18, "dw_casetemp_k"), # Downwelling IR case temp (K)
    (20, "dw_dometemp_k"), # Downwelling IR dome temp (K)
    (22, "uw_ir"),         # Upwelling thermal IR / longwave (W/m^2)
    (24, "uw_casetemp_k"), # Upwelling IR case temp (K)
    (26, "uw_dometemp_k"), # Upwelling IR dome temp (K)
    (28, "uvb"),           # UVB (W/m^2)
    (30, "uvb_aux"),       # UVB auxiliary / raw channel
    (32, "par"),           # Photosynthetically active radiation (W/m^2)
    (34, "net_aux_1"),     # Net radiation channel 1 (W/m^2)
    (36, "net_aux_2"),     # Net radiation channel 2 (W/m^2)
    (38, "temp_c"),        # Air temperature (deg C)
    (40, "rh_pct"),        # Relative humidity (%)
    (42, "wind_spd_ms"),   # Wind speed (m/s)
    (44, "wind_dir_deg"),  # Wind direction (deg)
    (46, "pressure_mb"),   # Station pressure (mb / hPa)
]


def load_surfrad(path: Path) -> tuple[dict, pd.DataFrame]:
    lines = path.read_text(encoding="utf-8").splitlines()
    station = lines[0].strip()
    meta_parts = lines[1].split()
    metadata = {
        "station": station,
        "lat": float(meta_parts[0]),
        "lon": float(meta_parts[1]),
        "elevation_m": float(meta_parts[2]),
        "version": " ".join(meta_parts[4:]) if len(meta_parts) > 4 else "",
    }

    rows = [line.split() for line in lines[2:] if len(line.split()) >= 48]
    raw = pd.DataFrame(rows, dtype=float)

    df = pd.DataFrame({
        "timestamp_utc": pd.to_datetime(
            {
                "year": raw[0].astype(int),
                "month": raw[2].astype(int),
                "day": raw[3].astype(int),
                "hour": raw[4].astype(int),
                "minute": raw[5].astype(int),
            },
            utc=True,
        ),
        "sza_deg": raw[7],
    })

    for val_idx, name in PAIR_SPECS:
        vals = raw[val_idx].copy()
        flags = raw[val_idx + 1].astype(int)
        # Mask sentinel missing values (< -900) and non-zero QC flags
        vals[(vals < -900.0) | (flags != 0)] = np.nan
        df[name] = vals
        df[f"{name}_flag"] = flags

    df.loc[df["sza_deg"] < -900.0, "sza_deg"] = np.nan
    return metadata, df


def plot_surfrad(metadata: dict, df: pd.DataFrame) -> None:
    fig, axes = plt.subplots(3, 1, figsize=(11, 8.5), sharex=True)
    fig.suptitle(
        f"SURFRAD Realtime — {metadata['station']} "
        f"({metadata['lat']}, {metadata['lon']}, {metadata['elevation_m']} m)",
        fontsize=13,
    )

    t = df["timestamp_utc"]

    # 1. Shortwave radiation & Solar Zenith Angle
    axes[0].plot(t, df["dw_solar"], label="Downwelling SW (W/m²)", linewidth=1.2)
    axes[0].plot(t, df["diffuse"], label="Diffuse SW (W/m²)", linewidth=1.0, alpha=0.85)
    axes[0].plot(t, df["direct_n"], label="Direct Normal SW (W/m²)", linewidth=1.0, alpha=0.85)
    axes[0].set_ylabel("Irradiance (W/m²)")
    axes[0].legend(loc="upper left", fontsize=8)
    axes[0].grid(True, alpha=0.3)

    ax0_sza = axes[0].twinx()
    ax0_sza.plot(t, df["sza_deg"], "--", color="gray", label="SZA (deg)", linewidth=0.9)
    ax0_sza.axhline(90, color="gray", linestyle=":", linewidth=0.8)
    ax0_sza.set_ylabel("SZA (deg)", color="gray")
    ax0_sza.tick_params(axis="y", labelcolor="gray")

    # 2. Longwave / Infrared radiation
    axes[1].plot(t, df["dw_ir"], label="Downwelling LW/IR (W/m²)", linewidth=1.2)
    axes[1].plot(t, df["uw_ir"], label="Upwelling LW/IR (W/m²)", linewidth=1.2)
    axes[1].set_ylabel("Longwave (W/m²)")
    axes[1].legend(loc="upper right", fontsize=8)
    axes[1].grid(True, alpha=0.3)

    # 3. Air temperature & Relative humidity
    axes[2].plot(t, df["temp_c"], color="tab:red", label="Air Temp (°C)", linewidth=1.2)
    axes[2].set_ylabel("Temp (°C)", color="tab:red")
    axes[2].tick_params(axis="y", labelcolor="tab:red")
    axes[2].set_xlabel("Time (UTC)")
    axes[2].grid(True, alpha=0.3)

    ax2_rh = axes[2].twinx()
    ax2_rh.plot(t, df["rh_pct"], color="tab:blue", label="RH (%)", linewidth=1.0, alpha=0.8)
    ax2_rh.set_ylabel("RH (%)", color="tab:blue")
    ax2_rh.tick_params(axis="y", labelcolor="tab:blue")

    plt.tight_layout()
    plt.savefig("surfrad_sxf26346.png", dpi=150)
    plt.show()


if __name__ == "__main__":
    meta, data = load_surfrad(FILE_PATH)
    cols_to_show = [
        "dw_solar", "uw_solar", "direct_n", "diffuse",
        "dw_ir", "uw_ir", "temp_c", "rh_pct", "wind_spd_ms", "pressure_mb",
    ]
    print(data[cols_to_show].describe().round(2))
    plot_surfrad(meta, data)