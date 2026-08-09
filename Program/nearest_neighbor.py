import time
from pathlib import Path

import pandas as pd


# ============================================================
# KONFIGURASI
# ============================================================
NAMA_FILE = "dataset.xlsx"
NAMA_SHEET = "Matriks Waktu Tempuh"
TITIK_AWAL = "G"
NAMA_FILE_HASIL = "hasil_nn.xlsx"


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
            "Pastikan file berada di folder yang sama "
            "dengan nearest_neighbor.py."
        )

    matriks = pd.read_excel(
        nama_file,
        sheet_name=nama_sheet,
        index_col=0
    )

    # Membersihkan nama baris dan kolom
    matriks.index = matriks.index.astype(str).str.strip()
    matriks.columns = matriks.columns.astype(str).str.strip()

    # Mengubah seluruh isi menjadi angka
    matriks = matriks.apply(
        pd.to_numeric,
        errors="coerce"
    )

    # Memastikan tidak ada data kosong
    if matriks.isnull().any().any():
        posisi_kosong = (
            matriks
            .isnull()
            .stack()
        )

        posisi_kosong = (
            posisi_kosong[
                posisi_kosong
            ]
            .index
            .tolist()
        )

        raise ValueError(
            "Matriks memiliki data kosong atau bukan angka "
            f"pada posisi: {posisi_kosong}"
        )

    # Memastikan nama baris dan kolom sama
    if set(matriks.index) != set(matriks.columns):
        raise ValueError(
            "Nama titik pada baris dan kolom matriks tidak sama."
        )

    return matriks


def nearest_neighbor(
    matriks: pd.DataFrame,
    titik_awal: str
) -> tuple[
    list[str],
    float,
    list[tuple[str, str, float]]
]:
    """
    Menjalankan algoritma Nearest Neighbor.

    Output:
    - urutan rute
    - total waktu tempuh
    - rincian perjalanan
    """

    if titik_awal not in matriks.index:
        raise ValueError(
            f"Titik awal '{titik_awal}' tidak ditemukan "
            "dalam matriks."
        )

    posisi_sekarang = titik_awal

    belum_dikunjungi = set(matriks.index)
    belum_dikunjungi.remove(titik_awal)

    rute = [titik_awal]
    total_waktu = 0.0
    rincian_perjalanan = []

    while belum_dikunjungi:
        # Mengambil kandidat outlet yang belum dikunjungi
        kandidat = matriks.loc[
            posisi_sekarang,
            list(belum_dikunjungi)
        ]

        # Memilih outlet dengan waktu paling kecil
        tujuan_berikutnya = kandidat.idxmin()

        waktu_tempuh = float(
            kandidat.loc[tujuan_berikutnya]
        )

        rincian_perjalanan.append(
            (
                posisi_sekarang,
                tujuan_berikutnya,
                waktu_tempuh
            )
        )

        total_waktu += waktu_tempuh
        rute.append(tujuan_berikutnya)

        belum_dikunjungi.remove(
            tujuan_berikutnya
        )

        posisi_sekarang = tujuan_berikutnya

    # Kembali ke gudang
    waktu_kembali = float(
        matriks.loc[
            posisi_sekarang,
            titik_awal
        ]
    )

    rincian_perjalanan.append(
        (
            posisi_sekarang,
            titik_awal,
            waktu_kembali
        )
    )

    total_waktu += waktu_kembali
    rute.append(titik_awal)

    return (
        rute,
        total_waktu,
        rincian_perjalanan
    )


def tampilkan_hasil(
    rute: list[str],
    total_waktu: float,
    rincian_perjalanan: list[
        tuple[str, str, float]
    ],
    waktu_komputasi: float
) -> None:
    """
    Menampilkan hasil Nearest Neighbor ke terminal.
    """

    print("\n" + "=" * 60)
    print("HASIL ALGORITMA NEAREST NEIGHBOR")
    print("=" * 60)

    print("\nUrutan rute:")
    print(" -> ".join(rute))

    print("\nRincian perjalanan:")

    for nomor, (
        asal,
        tujuan,
        waktu
    ) in enumerate(
        rincian_perjalanan,
        start=1
    ):
        print(
            f"{nomor}. "
            f"{asal} -> {tujuan} "
            f"= {waktu:.0f} menit"
        )

    print("\n" + "-" * 60)

    print(
        f"Total waktu tempuh : "
        f"{total_waktu:.0f} menit"
    )

    print(
        f"Waktu komputasi    : "
        f"{waktu_komputasi:.8f} detik"
    )

    print("=" * 60)


def simpan_hasil_excel(
    rute: list[str],
    rincian_perjalanan: list[
        tuple[str, str, float]
    ],
    total_waktu: float,
    waktu_komputasi: float,
    nama_file: str
) -> None:
    """
    Menyimpan hasil Nearest Neighbor ke Excel.
    """

    data_rincian = []

    for nomor, (
        asal,
        tujuan,
        waktu
    ) in enumerate(
        rincian_perjalanan,
        start=1
    ):
        data_rincian.append({
            "Urutan": nomor,
            "Dari": asal,
            "Ke": tujuan,
            "Waktu Tempuh (menit)": waktu
        })

    dataframe_rincian = pd.DataFrame(
        data_rincian
    )

    dataframe_ringkasan = pd.DataFrame({
        "Keterangan": [
            "Rute Nearest Neighbor",
            "Total Waktu Tempuh (menit)",
            "Waktu Komputasi (detik)"
        ],
        "Hasil": [
            " -> ".join(rute),
            total_waktu,
            waktu_komputasi
        ]
    })

    with pd.ExcelWriter(
        nama_file,
        engine="openpyxl"
    ) as writer:
        dataframe_rincian.to_excel(
            writer,
            sheet_name="Rincian Rute",
            index=False
        )

        dataframe_ringkasan.to_excel(
            writer,
            sheet_name="Ringkasan",
            index=False
        )

    print(
        f"\nHasil NN berhasil disimpan ke "
        f"'{nama_file}'."
    )


def main() -> None:
    try:
        # Membaca matriks
        matriks = baca_matriks_waktu(
            NAMA_FILE,
            NAMA_SHEET
        )

        print("Matriks waktu berhasil dibaca.")

        # Menghitung waktu mulai
        waktu_mulai = time.perf_counter()

        # Menjalankan Nearest Neighbor
        (
            rute,
            total_waktu,
            rincian_perjalanan
        ) = nearest_neighbor(
            matriks,
            TITIK_AWAL
        )

        # Menghitung waktu selesai
        waktu_selesai = time.perf_counter()

        waktu_komputasi = (
            waktu_selesai - waktu_mulai
        )

        # Menampilkan hasil
        tampilkan_hasil(
            rute,
            total_waktu,
            rincian_perjalanan,
            waktu_komputasi
        )

        # Menyimpan hasil ke Excel
        simpan_hasil_excel(
            rute,
            rincian_perjalanan,
            total_waktu,
            waktu_komputasi,
            NAMA_FILE_HASIL
        )

    except FileNotFoundError as error:
        print(f"\nERROR FILE: {error}")

    except ValueError as error:
        print(f"\nERROR DATA: {error}")

    except Exception as error:
        print(
            f"\nERROR TIDAK TERDUGA: {error}"
        )


if __name__ == "__main__":
    main()