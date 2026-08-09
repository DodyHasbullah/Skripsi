import time
from itertools import permutations
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


# ============================================================
# KONFIGURASI
# ============================================================
NAMA_FILE = "dataset.xlsx"
NAMA_SHEET = "Matriks Waktu Tempuh"
FILE_HASIL_ACO = "hasil_aco.xlsx"
TITIK_AWAL = "G"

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

# Koordinat untuk visualisasi rute
KOORDINAT = {
    "G": (-5.091234, 119.489953),
    "A1": (-5.084565, 119.536731),
    "A2": (-5.082855, 119.528320),
    "A3": (-5.134320, 119.507034),
    "A4": (-5.124820, 119.530798),
    "A5": (-5.119317, 119.523460),
    "A6": (-5.124087, 119.522665),
}


def baca_matriks() -> pd.DataFrame:
    """Membaca dan memvalidasi matriks waktu."""

    if not Path(NAMA_FILE).exists():
        raise FileNotFoundError(
            f"File '{NAMA_FILE}' tidak ditemukan."
        )

    matriks = pd.read_excel(
        NAMA_FILE,
        sheet_name=NAMA_SHEET,
        index_col=0
    )

    matriks.index = matriks.index.astype(str).str.strip()
    matriks.columns = matriks.columns.astype(str).str.strip()
    matriks = matriks.apply(pd.to_numeric, errors="coerce")

    if matriks.isnull().any().any():
        raise ValueError(
            "Matriks memiliki data kosong atau bukan angka."
        )

    return matriks


def hitung_total_rute(
    rute: list[str],
    matriks: pd.DataFrame
) -> float:
    """Menghitung total waktu dari suatu rute."""

    total = 0.0

    for indeks in range(len(rute) - 1):
        asal = rute[indeks]
        tujuan = rute[indeks + 1]
        total += float(matriks.loc[asal, tujuan])

    return total


def jalankan_nearest_neighbor(
    matriks: pd.DataFrame
) -> tuple[list[str], float, float]:
    """Menjalankan algoritma Nearest Neighbor."""

    waktu_mulai = time.perf_counter()

    posisi = TITIK_AWAL
    belum_dikunjungi = set(matriks.index)
    belum_dikunjungi.remove(TITIK_AWAL)

    rute = [TITIK_AWAL]

    while belum_dikunjungi:
        kandidat = matriks.loc[
            posisi,
            sorted(belum_dikunjungi)
        ]

        tujuan = kandidat.idxmin()

        rute.append(tujuan)
        belum_dikunjungi.remove(tujuan)
        posisi = tujuan

    rute.append(TITIK_AWAL)

    total_waktu = hitung_total_rute(
        rute,
        matriks
    )

    waktu_komputasi = (
        time.perf_counter() - waktu_mulai
    )

    return rute, total_waktu, waktu_komputasi


def jalankan_brute_force(
    matriks: pd.DataFrame
) -> tuple[list[str], float, float]:
    """Mencari solusi optimal dari seluruh kemungkinan rute."""

    waktu_mulai = time.perf_counter()

    outlet = [
        titik
        for titik in matriks.index
        if titik != TITIK_AWAL
    ]

    rute_terbaik = []
    waktu_terbaik = float("inf")

    for urutan in permutations(outlet):
        rute = [
            TITIK_AWAL,
            *urutan,
            TITIK_AWAL
        ]

        total = hitung_total_rute(
            rute,
            matriks
        )

        if total < waktu_terbaik:
            waktu_terbaik = total
            rute_terbaik = rute

    waktu_komputasi = (
        time.perf_counter() - waktu_mulai
    )

    return (
        rute_terbaik,
        waktu_terbaik,
        waktu_komputasi
    )


def baca_hasil_aco() -> tuple[
    list[str],
    float,
    float,
    float,
    float
]:
    """Membaca hasil eksperimen ACO dari Excel."""

    if not Path(FILE_HASIL_ACO).exists():
        raise FileNotFoundError(
            f"File '{FILE_HASIL_ACO}' tidak ditemukan. "
            "Jalankan aco.py terlebih dahulu."
        )

    hasil = pd.read_excel(FILE_HASIL_ACO)

    indeks_terbaik = hasil[
        "Total Waktu (menit)"
    ].idxmin()

    baris_terbaik = hasil.loc[indeks_terbaik]

    rute = str(
        baris_terbaik["Rute"]
    ).split(" -> ")

    waktu_terbaik = float(
        hasil["Total Waktu (menit)"].min()
    )

    waktu_rata_rata = float(
        hasil["Total Waktu (menit)"].mean()
    )

    simpangan_baku = float(
        hasil["Total Waktu (menit)"].std(ddof=0)
    )

    komputasi_rata_rata = float(
        hasil["Waktu Komputasi (detik)"].mean()
    )

    return (
        rute,
        waktu_terbaik,
        waktu_rata_rata,
        simpangan_baku,
        komputasi_rata_rata
    )


def buat_tabel_perbandingan(
    hasil: list[dict]
) -> pd.DataFrame:
    """Membentuk tabel ringkasan."""

    dataframe = pd.DataFrame(hasil)

    waktu_optimal = float(
        dataframe.loc[
            dataframe["Metode"] == "Brute Force",
            "Total Waktu (menit)"
        ].iloc[0]
    )

    dataframe["Selisih dari Optimal (menit)"] = (
        dataframe["Total Waktu (menit)"]
        - waktu_optimal
    )

    dataframe["Selisih dari Optimal (%)"] = (
        dataframe["Selisih dari Optimal (menit)"]
        / waktu_optimal
        * 100
    )

    return dataframe


def buat_grafik_perbandingan(
    dataframe: pd.DataFrame
) -> None:
    """Membuat grafik batang total waktu."""

    plt.figure(figsize=(10, 6))

    metode = dataframe["Metode"]
    waktu = dataframe["Total Waktu (menit)"]

    batang = plt.bar(
        metode,
        waktu
    )

    plt.title(
        "Perbandingan Total Waktu Tempuh Rute"
    )
    plt.xlabel("Metode")
    plt.ylabel("Total Waktu Tempuh (menit)")
    plt.ylim(
        max(0, waktu.min() - 5),
        waktu.max() + 5
    )

    for objek, nilai in zip(batang, waktu):
        plt.text(
            objek.get_x() + objek.get_width() / 2,
            objek.get_height() + 0.3,
            f"{nilai:.0f}",
            ha="center"
        )

    plt.tight_layout()
    plt.savefig(
        "grafik_perbandingan_total_waktu.png",
        dpi=300
    )
    plt.show()


def gambar_satu_rute(
    rute: list[str],
    judul: str,
    nama_file: str
) -> None:
    """Menggambar rute berdasarkan koordinat lokasi."""

    plt.figure(figsize=(9, 7))

    for indeks in range(len(rute) - 1):
        asal = rute[indeks]
        tujuan = rute[indeks + 1]

        latitude_asal, longitude_asal = KOORDINAT[asal]
        latitude_tujuan, longitude_tujuan = KOORDINAT[tujuan]

        plt.plot(
            [longitude_asal, longitude_tujuan],
            [latitude_asal, latitude_tujuan],
            marker="o"
        )

        titik_tengah_x = (
            longitude_asal + longitude_tujuan
        ) / 2

        titik_tengah_y = (
            latitude_asal + latitude_tujuan
        ) / 2

        plt.text(
            titik_tengah_x,
            titik_tengah_y,
            str(indeks + 1),
            fontsize=9
        )

    for kode, (latitude, longitude) in KOORDINAT.items():
        plt.scatter(
            longitude,
            latitude,
            s=90
        )

        plt.text(
            longitude,
            latitude,
            f" {kode}",
            fontsize=10
        )

    plt.title(judul)
    plt.xlabel("Longitude")
    plt.ylabel("Latitude")
    plt.grid(True, alpha=0.3)
    plt.tight_layout()

    plt.savefig(
        nama_file,
        dpi=300
    )

    plt.show()


def tampilkan_ringkasan(
    dataframe: pd.DataFrame,
    waktu_aco_rata: float,
    simpangan_baku_aco: float
) -> None:
    """Menampilkan hasil perbandingan di terminal."""

    print("\n" + "=" * 90)
    print("HASIL PERBANDINGAN AKHIR")
    print("=" * 90)

    for _, baris in dataframe.iterrows():
        print(
            f"\nMetode              : {baris['Metode']}"
        )
        print(
            f"Rute                : {baris['Rute']}"
        )
        print(
            f"Total waktu         : "
            f"{baris['Total Waktu (menit)']:.0f} menit"
        )
        print(
            f"Waktu komputasi     : "
            f"{baris['Waktu Komputasi (detik)']:.8f} detik"
        )
        print(
            f"Selisih dari optimal: "
            f"{baris['Selisih dari Optimal (menit)']:.0f} menit "
            f"({baris['Selisih dari Optimal (%)']:.2f}%)"
        )

    print("\n" + "-" * 90)
    print(
        f"Rata-rata hasil ACO : "
        f"{waktu_aco_rata:.2f} menit"
    )
    print(
        f"Simpangan baku ACO  : "
        f"{simpangan_baku_aco:.4f} menit"
    )
    print("=" * 90)


def main() -> None:
    try:
        matriks = baca_matriks()

        # Nearest Neighbor
        (
            rute_nn,
            waktu_nn,
            komputasi_nn
        ) = jalankan_nearest_neighbor(matriks)

        # Brute Force
        (
            rute_bf,
            waktu_bf,
            komputasi_bf
        ) = jalankan_brute_force(matriks)

        # ACO
        (
            rute_aco,
            waktu_aco,
            waktu_aco_rata,
            simpangan_baku_aco,
            komputasi_aco
        ) = baca_hasil_aco()

        # Rute aktual sopir
        waktu_aktual = hitung_total_rute(
            RUTE_AKTUAL,
            matriks
        )

        hasil = [
            {
                "Metode": "ACO",
                "Rute": " -> ".join(rute_aco),
                "Total Waktu (menit)": waktu_aco,
                "Waktu Komputasi (detik)": komputasi_aco
            },
            {
                "Metode": "Nearest Neighbor",
                "Rute": " -> ".join(rute_nn),
                "Total Waktu (menit)": waktu_nn,
                "Waktu Komputasi (detik)": komputasi_nn
            },
            {
                "Metode": "Brute Force",
                "Rute": " -> ".join(rute_bf),
                "Total Waktu (menit)": waktu_bf,
                "Waktu Komputasi (detik)": komputasi_bf
            },
            {
                "Metode": "Rute Aktual Sopir",
                "Rute": " -> ".join(RUTE_AKTUAL),
                "Total Waktu (menit)": waktu_aktual,
                "Waktu Komputasi (detik)": 0.0
            }
        ]

        dataframe = buat_tabel_perbandingan(
            hasil
        )

        dataframe.to_excel(
            "hasil_perbandingan_akhir.xlsx",
            index=False
        )

        tampilkan_ringkasan(
            dataframe,
            waktu_aco_rata,
            simpangan_baku_aco
        )

        buat_grafik_perbandingan(
            dataframe
        )

        gambar_satu_rute(
            rute_aco,
            f"Rute Terbaik ACO ({waktu_aco:.0f} menit)",
            "rute_terbaik_aco.png"
        )

        # Nama file dibedakan dari keluaran visualisasi.py
        # agar gambar rute Nearest Neighbor tidak saling menimpa
        gambar_satu_rute(
            rute_nn,
            f"Rute Nearest Neighbor ({waktu_nn:.0f} menit)",
            "rute_nearest_neighbor_ringkas.png"
        )

        gambar_satu_rute(
            RUTE_AKTUAL,
            f"Rute Aktual Sopir ({waktu_aktual:.0f} menit)",
            "rute_aktual_sopir.png"
        )

        print("\nFile yang berhasil dibuat:")
        print("1. hasil_perbandingan_akhir.xlsx")
        print("2. grafik_perbandingan_total_waktu.png")
        print("3. rute_terbaik_aco.png")
        print("4. rute_nearest_neighbor_ringkas.png")
        print("5. rute_aktual_sopir.png")

    except Exception as error:
        print(f"\nERROR: {error}")


if __name__ == "__main__":
    main()