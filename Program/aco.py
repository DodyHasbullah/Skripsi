import time
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


# ============================================================
# KONFIGURASI DATA
# ============================================================
NAMA_FILE = "dataset.xlsx"
NAMA_SHEET = "Matriks Waktu Tempuh"
TITIK_AWAL = "G"

# ============================================================
# PARAMETER ACO
# Sesuai rancangan pada Bab III
# ============================================================
ALPHA = 1.0              # Pengaruh feromon
BETA = 2.0               # Pengaruh visibilitas
RHO = 0.5                # Tingkat evaporasi
Q = 100.0                # Konstanta penambahan feromon
JUMLAH_SEMUT = 10
JUMLAH_ITERASI = 100
JUMLAH_RUN = 10


def baca_matriks_waktu(
    nama_file: str,
    nama_sheet: str
) -> pd.DataFrame:
    """
    Membaca matriks waktu tempuh dari file Excel.
    """

    path_file = Path(nama_file)

    if not path_file.exists():
        raise FileNotFoundError(
            f"File '{nama_file}' tidak ditemukan."
        )

    matriks = pd.read_excel(
        nama_file,
        sheet_name=nama_sheet,
        index_col=0
    )

    # Membersihkan nama baris dan kolom
    matriks.index = matriks.index.astype(str).str.strip()
    matriks.columns = matriks.columns.astype(str).str.strip()

    # Mengubah isi matriks menjadi angka
    matriks = matriks.apply(
        pd.to_numeric,
        errors="coerce"
    )

    if matriks.isnull().any().any():
        raise ValueError(
            "Matriks memiliki nilai kosong atau bukan angka."
        )

    if set(matriks.index) != set(matriks.columns):
        raise ValueError(
            "Nama titik pada baris dan kolom tidak sama."
        )

    return matriks


def hitung_total_waktu(
    rute: list[int],
    matriks: np.ndarray
) -> float:
    """
    Menghitung total waktu tempuh dari suatu rute.
    """

    total = 0.0

    for indeks in range(len(rute) - 1):
        asal = rute[indeks]
        tujuan = rute[indeks + 1]

        total += matriks[asal, tujuan]

    return float(total)


def pilih_tujuan_berikutnya(
    posisi_sekarang: int,
    belum_dikunjungi: list[int],
    feromon: np.ndarray,
    visibilitas: np.ndarray,
    rng: np.random.Generator
) -> int:
    """
    Memilih titik berikutnya berdasarkan probabilitas
    feromon dan visibilitas.
    """

    nilai_probabilitas = []

    for tujuan in belum_dikunjungi:
        nilai = (
            feromon[posisi_sekarang, tujuan] ** ALPHA
            *
            visibilitas[posisi_sekarang, tujuan] ** BETA
        )

        nilai_probabilitas.append(nilai)

    nilai_probabilitas = np.array(
        nilai_probabilitas,
        dtype=float
    )

    total_nilai = nilai_probabilitas.sum()

    # Perlindungan jika seluruh probabilitas bernilai nol
    if total_nilai <= 0:
        probabilitas = np.ones(
            len(belum_dikunjungi)
        ) / len(belum_dikunjungi)

    else:
        probabilitas = (
            nilai_probabilitas / total_nilai
        )

    tujuan_terpilih = rng.choice(
        belum_dikunjungi,
        p=probabilitas
    )

    return int(tujuan_terpilih)


def bangun_rute_semut(
    titik_awal: int,
    jumlah_titik: int,
    feromon: np.ndarray,
    visibilitas: np.ndarray,
    rng: np.random.Generator
) -> list[int]:
    """
    Membentuk satu rute lengkap untuk satu semut.
    """

    posisi_sekarang = titik_awal

    belum_dikunjungi = [
        titik
        for titik in range(jumlah_titik)
        if titik != titik_awal
    ]

    rute = [titik_awal]

    while belum_dikunjungi:
        tujuan = pilih_tujuan_berikutnya(
            posisi_sekarang,
            belum_dikunjungi,
            feromon,
            visibilitas,
            rng
        )

        rute.append(tujuan)
        belum_dikunjungi.remove(tujuan)
        posisi_sekarang = tujuan

    # Kembali ke gudang
    rute.append(titik_awal)

    return rute


def perbarui_feromon(
    feromon: np.ndarray,
    seluruh_rute: list[list[int]],
    seluruh_waktu: list[float]
) -> np.ndarray:
    """
    Melakukan evaporasi dan penambahan feromon.
    """

    # Evaporasi feromon
    feromon *= (1.0 - RHO)

    # Menjaga nilai feromon tidak benar-benar nol
    feromon = np.maximum(
        feromon,
        1e-12
    )

    # Menambahkan feromon dari seluruh semut
    for rute, total_waktu in zip(
        seluruh_rute,
        seluruh_waktu
    ):
        tambahan_feromon = Q / total_waktu

        for indeks in range(len(rute) - 1):
            asal = rute[indeks]
            tujuan = rute[indeks + 1]

            # ATSP: feromon hanya ditambahkan pada arah
            # yang benar-benar dilewati
            feromon[asal, tujuan] += tambahan_feromon

    return feromon


def jalankan_aco(
    matriks_df: pd.DataFrame,
    seed: int
) -> tuple[
    list[str],
    float,
    list[float]
]:
    """
    Menjalankan satu eksperimen ACO.
    """

    nama_titik = list(matriks_df.index)
    matriks = matriks_df.to_numpy(dtype=float)

    jumlah_titik = len(nama_titik)
    titik_awal = nama_titik.index(TITIK_AWAL)

    rng = np.random.default_rng(seed)

    # Feromon awal sama pada semua ruas
    feromon = np.ones(
        (jumlah_titik, jumlah_titik),
        dtype=float
    )

    # Visibilitas = 1 / waktu tempuh
    visibilitas = np.zeros_like(
        matriks,
        dtype=float
    )

    for i in range(jumlah_titik):
        for j in range(jumlah_titik):
            if i != j and matriks[i, j] > 0:
                visibilitas[i, j] = (
                    1.0 / matriks[i, j]
                )

    rute_global_terbaik = None
    waktu_global_terbaik = float("inf")

    riwayat_konvergensi = []

    for iterasi in range(JUMLAH_ITERASI):
        seluruh_rute = []
        seluruh_waktu = []

        for _ in range(JUMLAH_SEMUT):
            rute = bangun_rute_semut(
                titik_awal,
                jumlah_titik,
                feromon,
                visibilitas,
                rng
            )

            total_waktu = hitung_total_waktu(
                rute,
                matriks
            )

            seluruh_rute.append(rute)
            seluruh_waktu.append(total_waktu)

            if total_waktu < waktu_global_terbaik:
                waktu_global_terbaik = total_waktu
                rute_global_terbaik = rute.copy()

        feromon = perbarui_feromon(
            feromon,
            seluruh_rute,
            seluruh_waktu
        )

        riwayat_konvergensi.append(
            waktu_global_terbaik
        )

    rute_nama = [
        nama_titik[indeks]
        for indeks in rute_global_terbaik
    ]

    return (
        rute_nama,
        float(waktu_global_terbaik),
        riwayat_konvergensi
    )


def buat_rincian_perjalanan(
    rute: list[str],
    matriks: pd.DataFrame
) -> list[tuple[str, str, float]]:
    """
    Membuat rincian waktu setiap ruas.
    """

    rincian = []

    for indeks in range(len(rute) - 1):
        asal = rute[indeks]
        tujuan = rute[indeks + 1]

        waktu = float(
            matriks.loc[asal, tujuan]
        )

        rincian.append(
            (asal, tujuan, waktu)
        )

    return rincian


def simpan_hasil_excel(
    hasil_run: list[dict],
    nama_file: str = "hasil_aco.xlsx"
) -> None:
    """
    Menyimpan hasil seluruh run ACO ke Excel.
    """

    dataframe = pd.DataFrame(hasil_run)

    dataframe.to_excel(
        nama_file,
        index=False
    )

    print(
        f"\nHasil ACO disimpan ke '{nama_file}'."
    )


def buat_grafik_konvergensi(
    seluruh_konvergensi: list[list[float]],
    indeks_run_terbaik: int,
    waktu_optimal: float = 65.0,
    nama_file: str = "grafik_konvergensi_aco.png"
) -> None:
    """
    Membuat grafik konvergensi seluruh run ACO.
    """

    plt.figure(figsize=(10, 6))

    for nomor, riwayat in enumerate(
        seluruh_konvergensi,
        start=1
    ):
        if nomor - 1 == indeks_run_terbaik:
            plt.plot(
                range(1, len(riwayat) + 1),
                riwayat,
                linewidth=2.5,
                label=f"Run terbaik ({nomor})"
            )
        else:
            plt.plot(
                range(1, len(riwayat) + 1),
                riwayat,
                alpha=0.35
            )

    plt.axhline(
        y=waktu_optimal,
        linestyle="--",
        label=f"Optimal Brute Force = {waktu_optimal:.0f}"
    )

    plt.title(
        "Grafik Konvergensi Ant Colony Optimization"
    )
    plt.xlabel("Iterasi")
    plt.ylabel("Total Waktu Terbaik (menit)")
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.tight_layout()

    plt.savefig(
        nama_file,
        dpi=300
    )

    plt.show()

    print(
        f"Grafik konvergensi disimpan ke "
        f"'{nama_file}'."
    )


def tampilkan_ringkasan(
    hasil_run: list[dict]
) -> None:
    """
    Menampilkan ringkasan hasil 10 run ACO.
    """

    waktu_semua_run = np.array([
        hasil["Total Waktu (menit)"]
        for hasil in hasil_run
    ])

    indeks_terbaik = int(
        np.argmin(waktu_semua_run)
    )

    hasil_terbaik = hasil_run[indeks_terbaik]

    print("\n" + "=" * 70)
    print("RINGKASAN HASIL ANT COLONY OPTIMIZATION")
    print("=" * 70)

    for hasil in hasil_run:
        print(
            f"Run {hasil['Run']:2d} | "
            f"{hasil['Total Waktu (menit)']:.0f} menit | "
            f"{hasil['Waktu Komputasi (detik)']:.8f} detik | "
            f"{hasil['Rute']}"
        )

    print("\n" + "-" * 70)

    print(
        f"Rute terbaik       : "
        f"{hasil_terbaik['Rute']}"
    )

    print(
        f"Waktu terbaik      : "
        f"{waktu_semua_run.min():.0f} menit"
    )

    print(
        f"Waktu rata-rata    : "
        f"{waktu_semua_run.mean():.2f} menit"
    )

    print(
        f"Waktu terburuk     : "
        f"{waktu_semua_run.max():.0f} menit"
    )

    print(
        f"Simpangan baku     : "
        f"{waktu_semua_run.std(ddof=0):.4f} menit"
    )

    jumlah_optimal = int(
        np.sum(waktu_semua_run == 65)
    )

    print(
        f"Mencapai 65 menit  : "
        f"{jumlah_optimal} dari {JUMLAH_RUN} run"
    )

    print("=" * 70)


def main() -> None:
    try:
        matriks = baca_matriks_waktu(
            NAMA_FILE,
            NAMA_SHEET
        )

        print("Matriks waktu berhasil dibaca.")
        print("\nACO mulai dijalankan sebanyak 10 run...")

        hasil_run = []
        seluruh_konvergensi = []

        for nomor_run in range(1, JUMLAH_RUN + 1):
            waktu_mulai = time.perf_counter()

            (
                rute,
                total_waktu,
                riwayat_konvergensi
            ) = jalankan_aco(
                matriks,
                seed=nomor_run
            )

            waktu_selesai = time.perf_counter()
            waktu_komputasi = (
                waktu_selesai - waktu_mulai
            )

            hasil_run.append({
                "Run": nomor_run,
                "Rute": " -> ".join(rute),
                "Total Waktu (menit)": total_waktu,
                "Waktu Komputasi (detik)": waktu_komputasi
            })

            seluruh_konvergensi.append(
                riwayat_konvergensi
            )

            print(
                f"Run {nomor_run} selesai: "
                f"{total_waktu:.0f} menit"
            )

        tampilkan_ringkasan(
            hasil_run
        )

        simpan_hasil_excel(
            hasil_run
        )

        waktu_run = [
            hasil["Total Waktu (menit)"]
            for hasil in hasil_run
        ]

        indeks_run_terbaik = int(
            np.argmin(waktu_run)
        )

        buat_grafik_konvergensi(
            seluruh_konvergensi,
            indeks_run_terbaik,
            waktu_optimal=65.0
        )

        # Menampilkan rincian rute terbaik
        hasil_terbaik = hasil_run[
            indeks_run_terbaik
        ]

        rute_terbaik = hasil_terbaik[
            "Rute"
        ].split(" -> ")

        rincian = buat_rincian_perjalanan(
            rute_terbaik,
            matriks
        )

        print("\nRincian rute ACO terbaik:")

        for nomor, (asal, tujuan, waktu) in enumerate(
            rincian,
            start=1
        ):
            print(
                f"{nomor}. {asal} -> {tujuan} "
                f"= {waktu:.0f} menit"
            )

    except FileNotFoundError as error:
        print(f"\nERROR FILE: {error}")

    except ValueError as error:
        print(f"\nERROR DATA: {error}")

    except Exception as error:
        print(f"\nERROR TIDAK TERDUGA: {error}")


if __name__ == "__main__":
    main()