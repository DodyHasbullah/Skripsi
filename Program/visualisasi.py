from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


# ============================================================
# KONFIGURASI FILE
# ============================================================
FILE_DATASET = "dataset.xlsx"
SHEET_KOORDINAT = "Dataset Rute"
SHEET_MATRIKS = "Matriks Waktu Tempuh"

FILE_NN = "hasil_nn.xlsx"
FILE_ACO = "hasil_aco.xlsx"
FILE_BRUTE_FORCE = "hasil_brute_force.xlsx"

# Rute aktual berdasarkan hasil observasi
RUTE_AKTUAL = [
    "G",
    "A6",
    "A4",
    "A5",
    "A2",
    "A1",
    "A3",
    "G"
]


def baca_koordinat() -> dict[str, tuple[float, float]]:
    """
    Membaca koordinat titik distribusi dari dataset.
    Hasil disimpan dalam format:
    {
        "G": (longitude, latitude),
        "A1": (longitude, latitude),
        ...
    }
    """

    if not Path(FILE_DATASET).exists():
        raise FileNotFoundError(
            f"File '{FILE_DATASET}' tidak ditemukan."
        )

    data = pd.read_excel(
        FILE_DATASET,
        sheet_name=SHEET_KOORDINAT
    )

    # Menyesuaikan nama kolom pada file Excel
    data.columns = [
        str(kolom).strip()
        for kolom in data.columns
    ]

    print("Kolom pada sheet koordinat:")
    print(data.columns.tolist())

    # Ubah bagian ini jika nama kolom Excel berbeda
    kolom_kode = "ID"
    kolom_latitude = "Latitude"
    kolom_longitude = "Longitude"

    for kolom in [
        kolom_kode,
        kolom_latitude,
        kolom_longitude
    ]:
        if kolom not in data.columns:
            raise ValueError(
                f"Kolom '{kolom}' tidak ditemukan. "
                "Sesuaikan nama kolom pada fungsi baca_koordinat()."
            )

    posisi = {}

    for _, baris in data.iterrows():
        kode = str(baris[kolom_kode]).strip()

        if kode == "nan":
            continue

        latitude = float(baris[kolom_latitude])
        longitude = float(baris[kolom_longitude])

        posisi[kode] = (
            longitude,
            latitude
        )

    return posisi


def baca_matriks_waktu() -> pd.DataFrame:
    """
    Membaca matriks waktu tempuh.
    """

    matriks = pd.read_excel(
        FILE_DATASET,
        sheet_name=SHEET_MATRIKS,
        index_col=0
    )

    matriks.index = (
        matriks.index
        .astype(str)
        .str.strip()
    )

    matriks.columns = (
        matriks.columns
        .astype(str)
        .str.strip()
    )

    matriks = matriks.apply(
        pd.to_numeric,
        errors="coerce"
    )

    return matriks


def baca_rute_nn() -> tuple[list[str], float]:
    """
    Membaca rute dan total waktu Nearest Neighbor.
    """

    ringkasan = pd.read_excel(
        FILE_NN,
        sheet_name="Ringkasan"
    )

    rute = ringkasan.loc[
        ringkasan["Keterangan"]
        == "Rute Nearest Neighbor",
        "Hasil"
    ].iloc[0]

    total_waktu = float(
        ringkasan.loc[
            ringkasan["Keterangan"]
            == "Total Waktu Tempuh (menit)",
            "Hasil"
        ].iloc[0]
    )

    return (
        str(rute).split(" -> "),
        total_waktu
    )


def baca_rute_aco() -> tuple[list[str], float]:
    """
    Membaca rute terbaik ACO.
    """

    data = pd.read_excel(FILE_ACO)

    indeks_terbaik = data[
        "Total Waktu (menit)"
    ].idxmin()

    baris_terbaik = data.loc[
        indeks_terbaik
    ]

    rute = str(
        baris_terbaik["Rute"]
    ).split(" -> ")

    total_waktu = float(
        baris_terbaik[
            "Total Waktu (menit)"
        ]
    )

    return rute, total_waktu


def baca_rute_brute_force() -> tuple[list[str], float]:
    """
    Membaca rute optimal Brute Force.
    """

    data = pd.read_excel(
        FILE_BRUTE_FORCE
    )

    if "Peringkat" in data.columns:
        baris_terbaik = (
            data.sort_values("Peringkat")
            .iloc[0]
        )
    else:
        indeks_terbaik = data[
            "Total Waktu (menit)"
        ].idxmin()

        baris_terbaik = data.loc[
            indeks_terbaik
        ]

    rute = str(
        baris_terbaik["Rute"]
    ).split(" -> ")

    total_waktu = float(
        baris_terbaik[
            "Total Waktu (menit)"
        ]
    )

    return rute, total_waktu


def buat_visualisasi_rute(
    rute: list[str],
    total_waktu: float,
    posisi: dict[str, tuple[float, float]],
    matriks: pd.DataFrame,
    judul: str,
    nama_file: str
) -> None:
    """
    Membuat visualisasi rute berdasarkan koordinat asli.
    """

    plt.figure(figsize=(12, 8))

    # Menggambar garis rute
    for indeks in range(len(rute) - 1):
        asal = rute[indeks]
        tujuan = rute[indeks + 1]

        x1, y1 = posisi[asal]
        x2, y2 = posisi[tujuan]

        waktu = float(
            matriks.loc[asal, tujuan]
        )

        plt.plot(
            [x1, x2],
            [y1, y2],
            linewidth=2
        )

        # Label urutan ruas dan waktu tempuh
        posisi_x = (x1 + x2) / 2
        posisi_y = (y1 + y2) / 2

        plt.text(
            posisi_x,
            posisi_y,
            f"{indeks + 1}\n{waktu:.0f} menit",
            fontsize=9,
            ha="center",
            va="center",
            bbox={
                "facecolor": "white",
                "alpha": 0.75,
                "edgecolor": "none"
            }
        )

        # Panah arah perjalanan
        plt.annotate(
            "",
            xy=(x2, y2),
            xytext=(x1, y1),
            arrowprops={
                "arrowstyle": "->",
                "linewidth": 1.5
            }
        )

    # Menggambar titik
    for titik, (longitude, latitude) in posisi.items():
        ukuran = 180 if titik == "G" else 130

        plt.scatter(
            longitude,
            latitude,
            s=ukuran,
            zorder=5
        )

        plt.text(
            longitude,
            latitude,
            titik,
            fontsize=11,
            fontweight="bold",
            ha="left",
            va="bottom"
        )

    plt.title(
        f"{judul}\n"
        f"Total Waktu Tempuh: {total_waktu:.0f} menit",
        fontsize=15
    )

    plt.xlabel("Longitude")
    plt.ylabel("Latitude")
    plt.grid(True, alpha=0.25)
    plt.tight_layout()

    plt.savefig(
        nama_file,
        dpi=300,
        bbox_inches="tight"
    )

    plt.show()

    print(
        f"Visualisasi berhasil disimpan: "
        f"{nama_file}"
    )


def hitung_total_waktu(
    rute: list[str],
    matriks: pd.DataFrame
) -> float:
    """
    Menghitung total waktu tempuh dari suatu rute.
    """

    total = 0.0

    for indeks in range(len(rute) - 1):
        asal = rute[indeks]
        tujuan = rute[indeks + 1]

        total += float(
            matriks.loc[asal, tujuan]
        )

    return total


def main() -> None:
    try:
        posisi = baca_koordinat()
        matriks = baca_matriks_waktu()

        rute_nn, waktu_nn = baca_rute_nn()
        rute_aco, waktu_aco = baca_rute_aco()
        rute_bf, waktu_bf = baca_rute_brute_force()

        waktu_aktual = hitung_total_waktu(
            RUTE_AKTUAL,
            matriks
        )

        print("\nRute Nearest Neighbor:")
        print(" -> ".join(rute_nn))

        print("\nRute ACO:")
        print(" -> ".join(rute_aco))

        print("\nRute Brute Force:")
        print(" -> ".join(rute_bf))

        print("\nRute Aktual Sopir:")
        print(" -> ".join(RUTE_AKTUAL))

        buat_visualisasi_rute(
            rute_nn,
            waktu_nn,
            posisi,
            matriks,
            "Rute Nearest Neighbor",
            "rute_nearest_neighbor.png"
        )

        buat_visualisasi_rute(
            rute_aco,
            waktu_aco,
            posisi,
            matriks,
            "Rute Terbaik Ant Colony Optimization",
            "rute_aco.png"
        )

        buat_visualisasi_rute(
            rute_bf,
            waktu_bf,
            posisi,
            matriks,
            "Rute Optimal Brute Force",
            "rute_brute_force.png"
        )

        buat_visualisasi_rute(
            RUTE_AKTUAL,
            waktu_aktual,
            posisi,
            matriks,
            "Rute Aktual Sopir",
            "rute_aktual_sopir_detail.png"
        )

    except FileNotFoundError as error:
        print(f"\nERROR FILE: {error}")

    except ValueError as error:
        print(f"\nERROR DATA: {error}")

    except KeyError as error:
        print(
            f"\nERROR KOLOM ATAU TITIK: {error}"
        )

    except Exception as error:
        print(
            f"\nERROR TIDAK TERDUGA: {error}"
        )


if __name__ == "__main__":
    main()