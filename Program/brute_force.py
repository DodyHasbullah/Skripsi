import time
from itertools import permutations
from pathlib import Path

import pandas as pd


# ============================================================
# KONFIGURASI
# ============================================================
NAMA_FILE = "dataset.xlsx"
NAMA_SHEET = "Matriks Waktu Tempuh"
TITIK_AWAL = "G"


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
            f"File '{nama_file}' tidak ditemukan. "
            "Pastikan file berada di folder yang sama."
        )

    matriks = pd.read_excel(
        nama_file,
        sheet_name=nama_sheet,
        index_col=0
    )

    # Membersihkan nama baris dan kolom
    matriks.index = matriks.index.astype(str).str.strip()
    matriks.columns = matriks.columns.astype(str).str.strip()

    # Mengubah nilai menjadi angka
    matriks = matriks.apply(
        pd.to_numeric,
        errors="coerce"
    )

    # Memeriksa apakah ada nilai kosong
    if matriks.isnull().any().any():
        raise ValueError(
            "Matriks memiliki nilai kosong atau bukan angka."
        )

    # Memeriksa kesamaan nama baris dan kolom
    if set(matriks.index) != set(matriks.columns):
        raise ValueError(
            "Nama titik pada baris dan kolom matriks tidak sama."
        )

    return matriks


def hitung_total_waktu(
    rute: list[str],
    matriks: pd.DataFrame
) -> float:
    """
    Menghitung total waktu tempuh suatu rute.
    """

    total_waktu = 0.0

    for indeks in range(len(rute) - 1):
        asal = rute[indeks]
        tujuan = rute[indeks + 1]

        total_waktu += float(
            matriks.loc[asal, tujuan]
        )

    return total_waktu


def brute_force(
    matriks: pd.DataFrame,
    titik_awal: str
) -> tuple[
    list[str],
    float,
    int,
    list[tuple[list[str], float]]
]:
    """
    Mengevaluasi seluruh kemungkinan urutan outlet.

    Menghasilkan:
    - rute optimal
    - total waktu optimal
    - jumlah rute yang diperiksa
    - daftar seluruh rute beserta waktunya
    """

    if titik_awal not in matriks.index:
        raise ValueError(
            f"Titik awal '{titik_awal}' tidak ditemukan."
        )

    outlet = [
        titik
        for titik in matriks.index
        if titik != titik_awal
    ]

    rute_terbaik = []
    waktu_terbaik = float("inf")
    jumlah_rute = 0
    seluruh_hasil = []

    # Membuat semua kemungkinan urutan outlet
    for urutan_outlet in permutations(outlet):
        rute = [
            titik_awal,
            *urutan_outlet,
            titik_awal
        ]

        total_waktu = hitung_total_waktu(
            rute,
            matriks
        )

        jumlah_rute += 1
        seluruh_hasil.append(
            (rute, total_waktu)
        )

        # Menyimpan solusi terbaik
        if total_waktu < waktu_terbaik:
            waktu_terbaik = total_waktu
            rute_terbaik = rute

    return (
        rute_terbaik,
        waktu_terbaik,
        jumlah_rute,
        seluruh_hasil
    )


def buat_rincian_perjalanan(
    rute: list[str],
    matriks: pd.DataFrame
) -> list[tuple[str, str, float]]:
    """
    Membuat rincian waktu setiap ruas perjalanan.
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


def simpan_semua_hasil(
    seluruh_hasil: list[tuple[list[str], float]],
    nama_file: str = "hasil_brute_force.xlsx"
) -> None:
    """
    Menyimpan seluruh 720 kemungkinan rute ke Excel.
    """

    data_hasil = []

    # Mengurutkan dari waktu terkecil
    hasil_terurut = sorted(
        seluruh_hasil,
        key=lambda item: item[1]
    )

    for nomor, (rute, waktu) in enumerate(
        hasil_terurut,
        start=1
    ):
        data_hasil.append({
            "Peringkat": nomor,
            "Rute": " -> ".join(rute),
            "Total Waktu (menit)": waktu
        })

    dataframe_hasil = pd.DataFrame(data_hasil)

    dataframe_hasil.to_excel(
        nama_file,
        index=False
    )

    print(
        f"\nSeluruh kemungkinan rute disimpan ke "
        f"'{nama_file}'."
    )


def tampilkan_hasil(
    rute_terbaik: list[str],
    waktu_terbaik: float,
    jumlah_rute: int,
    rincian: list[tuple[str, str, float]],
    waktu_komputasi: float
) -> None:
    """
    Menampilkan hasil Brute Force ke terminal.
    """

    print("\n" + "=" * 60)
    print("HASIL VALIDASI BRUTE FORCE")
    print("=" * 60)

    print(
        f"\nJumlah kemungkinan yang diperiksa : "
        f"{jumlah_rute} rute"
    )

    print("\nRute optimal:")
    print(" -> ".join(rute_terbaik))

    print("\nRincian perjalanan:")

    for nomor, (asal, tujuan, waktu) in enumerate(
        rincian,
        start=1
    ):
        print(
            f"{nomor}. {asal} -> {tujuan} "
            f"= {waktu:.0f} menit"
        )

    print("\n" + "-" * 60)
    print(
        f"Total waktu optimal : "
        f"{waktu_terbaik:.0f} menit"
    )
    print(
        f"Waktu komputasi     : "
        f"{waktu_komputasi:.8f} detik"
    )
    print("=" * 60)


def main() -> None:
    try:
        matriks = baca_matriks_waktu(
            NAMA_FILE,
            NAMA_SHEET
        )

        print("Matriks waktu berhasil dibaca.")
        print(
            "Brute Force sedang memeriksa "
            "seluruh kemungkinan rute..."
        )

        waktu_mulai = time.perf_counter()

        (
            rute_terbaik,
            waktu_terbaik,
            jumlah_rute,
            seluruh_hasil
        ) = brute_force(
            matriks,
            TITIK_AWAL
        )

        waktu_selesai = time.perf_counter()
        waktu_komputasi = (
            waktu_selesai - waktu_mulai
        )

        rincian = buat_rincian_perjalanan(
            rute_terbaik,
            matriks
        )

        tampilkan_hasil(
            rute_terbaik,
            waktu_terbaik,
            jumlah_rute,
            rincian,
            waktu_komputasi
        )

        simpan_semua_hasil(
            seluruh_hasil
        )

    except FileNotFoundError as error:
        print(f"\nERROR FILE: {error}")

    except ValueError as error:
        print(f"\nERROR DATA: {error}")

    except Exception as error:
        print(f"\nERROR TIDAK TERDUGA: {error}")


if __name__ == "__main__":
    main()