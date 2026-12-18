"""
Proyek: Demo "Data -> Informasi" dari Nilai Mahasiswa
Mata kuliah : Data Raya dan Pemrograman

Alur program mengikuti siklus pengolahan data:
    1. INPUT   : membaca data mentah nilai dari berkas CSV
    2. PROCESS : validasi, menghitung nilai akhir, statistik, grade, peringkat
    3. OUTPUT  : menampilkan informasi (tabel, ringkasan) dan grafik

Cara menjalankan:
    pip install pandas matplotlib
    python analisis_nilai.py
    python analisis_nilai.py data_nilai.csv     (memakai berkas lain)
"""

import sys
from pathlib import Path

import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

BOBOT = {"Tugas": 0.30, "UTS": 0.30, "UAS": 0.40} 

KAMUS_DATA = {
    "NIM": "Nomor induk mahasiswa (teks)",
    "Nama": "Nama lengkap mahasiswa (teks)",
    "Tugas": "Nilai tugas, rentang 0-100 (angka)",
    "UTS": "Nilai Ujian Tengah Semester, rentang 0-100 (angka)",
    "UAS": "Nilai Ujian Akhir Semester, rentang 0-100 (angka)",
}

FOLDER_OUTPUT = Path("hasil")


def baca_data(path_csv):
    """Membaca data mentah dari berkas CSV."""
    df = pd.read_csv(path_csv, dtype={"NIM": str})
    print(f"[INPUT] Berkas '{path_csv}' dibaca: {len(df)} baris, {len(df.columns)} kolom.")
    return df


def validasi_data(df):
    """Memeriksa kualitas data: kolom lengkap, tidak kosong, nilai 0-100."""
    kolom_hilang = [k for k in KAMUS_DATA if k not in df.columns]
    if kolom_hilang:
        raise ValueError(f"Kolom berikut tidak ditemukan di CSV: {kolom_hilang}")

    kolom_nilai = list(BOBOT)
    for kolom in kolom_nilai:
        df[kolom] = pd.to_numeric(df[kolom], errors="coerce")

    jumlah_kosong = int(df[kolom_nilai].isna().sum().sum())
    if jumlah_kosong:
        print(f"[PROSES] Peringatan: {jumlah_kosong} sel nilai kosong/tidak valid, barisnya dibuang.")
    df = df.dropna(subset=kolom_nilai)

    di_luar_rentang = ((df[kolom_nilai] < 0) | (df[kolom_nilai] > 100)).any(axis=1)
    if di_luar_rentang.any():
        print(f"[PROSES] Peringatan: {int(di_luar_rentang.sum())} baris punya nilai di luar 0-100, dibuang.")
    df = df[~di_luar_rentang]

    duplikat = df.duplicated(subset="NIM").sum()
    if duplikat:
        print(f"[PROSES] Peringatan: {int(duplikat)} NIM ganda, dipertahankan yang pertama.")
        df = df.drop_duplicates(subset="NIM", keep="first")

    return df.reset_index(drop=True)


def tentukan_grade(nilai):
    """Mengubah nilai angka menjadi grade huruf."""
    if nilai >= 85:
        return "A"
    if nilai >= 70:
        return "B"
    if nilai >= 55:
        return "C"
    if nilai >= 40:
        return "D"
    return "E"


def olah_data(df):
    """Menghitung nilai akhir, grade, dan peringkat."""
    assert abs(sum(BOBOT.values()) - 1.0) < 1e-9, "Total bobot harus 1.0"

    df = df.copy()
    df["Nilai Akhir"] = sum(df[k] * b for k, b in BOBOT.items()).round(2)
    df["Grade"] = df["Nilai Akhir"].apply(tentukan_grade)
    df["Peringkat"] = df["Nilai Akhir"].rank(method="min", ascending=False).astype(int)
    df = df.sort_values(["Peringkat", "Nama"]).reset_index(drop=True)
    print("[PROSES] Nilai akhir, grade, dan peringkat selesai dihitung.")
    return df


def buat_ringkasan(df):
    """Menyusun statistik ringkasan kelas (inilah 'informasi')."""
    na = df["Nilai Akhir"]
    terbaik = df.iloc[0]
    terendah = df.iloc[-1]
    return {
        "jumlah_mahasiswa": len(df),
        "rata_rata": round(na.mean(), 2),
        "median": round(na.median(), 2),
        "tertinggi": na.max(),
        "terendah": na.min(),
        "simpangan_baku": round(na.std(), 2),
        "nama_tertinggi": terbaik["Nama"],
        "nama_terendah": terendah["Nama"],
        "rata_per_komponen": df[list(BOBOT)].mean().round(2).to_dict(),
        "sebaran_grade": df["Grade"].value_counts().reindex(list("ABCDE"), fill_value=0).to_dict(),
        "persen_lulus": round((na >= 55).mean() * 100, 1), 
    }


def tampilkan_informasi(df, r):
    """Mencetak informasi ke layar."""
    garis = "=" * 62
    print("\n" + garis)
    print("  INFORMASI HASIL PENGOLAHAN NILAI MAHASISWA")
    print(garis)
    print(f"Jumlah mahasiswa     : {r['jumlah_mahasiswa']}")
    print(f"Rata-rata kelas      : {r['rata_rata']}")
    print(f"Median               : {r['median']}")
    print(f"Simpangan baku       : {r['simpangan_baku']}")
    print(f"Nilai tertinggi      : {r['tertinggi']}  ({r['nama_tertinggi']})")
    print(f"Nilai terendah       : {r['terendah']}  ({r['nama_terendah']})")
    print(f"Persentase lulus (>=C): {r['persen_lulus']}%")
    print("\nRata-rata per komponen:")
    for k, v in r["rata_per_komponen"].items():
        print(f"  - {k:<6}: {v}")
    print("\nSebaran grade:")
    for g, jml in r["sebaran_grade"].items():
        print(f"  - {g}: {jml} mahasiswa")
    print("\n5 peringkat teratas:")
    print(df[["Peringkat", "NIM", "Nama", "Nilai Akhir", "Grade"]].head(5).to_string(index=False))
    print(garis)


def simpan_berkas(df, r):
    """Menyimpan tabel peringkat dan ringkasan ke berkas."""
    FOLDER_OUTPUT.mkdir(exist_ok=True)

    df.to_csv(FOLDER_OUTPUT / "peringkat_kelas.csv", index=False, encoding="utf-8")

    baris = [
        ("Jumlah mahasiswa", r["jumlah_mahasiswa"]),
        ("Rata-rata", r["rata_rata"]),
        ("Median", r["median"]),
        ("Simpangan baku", r["simpangan_baku"]),
        ("Nilai tertinggi", r["tertinggi"]),
        ("Nilai terendah", r["terendah"]),
        ("Persentase lulus (>=C)", r["persen_lulus"]),
    ]
    pd.DataFrame(baris, columns=["Statistik", "Nilai"], dtype=object).to_csv(
        FOLDER_OUTPUT / "ringkasan_kelas.csv", index=False, encoding="utf-8"
    )
    print(f"[OUTPUT] Tabel disimpan di folder '{FOLDER_OUTPUT}/'.")


def buat_grafik(df, r):
    """Membuat tiga grafik: histogram, sebaran grade, rata-rata komponen."""
    FOLDER_OUTPUT.mkdir(exist_ok=True)
    na = df["Nilai Akhir"]

    fig, ax = plt.subplots(figsize=(7, 4.2))
    ax.hist(na, bins=range(30, 105, 10), edgecolor="black", color="#4C78A8")
    ax.axvline(r["rata_rata"], color="red", linestyle="--", label=f"Rata-rata = {r['rata_rata']}")
    ax.set_title("Distribusi Nilai Akhir Mahasiswa")
    ax.set_xlabel("Nilai akhir")
    ax.set_ylabel("Jumlah mahasiswa")
    ax.legend()
    fig.tight_layout()
    fig.savefig(FOLDER_OUTPUT / "grafik_histogram.png", dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(6, 4.2))
    grade = list(r["sebaran_grade"].keys())
    jumlah = list(r["sebaran_grade"].values())
    batang = ax.bar(grade, jumlah, color="#59A14F", edgecolor="black")
    ax.bar_label(batang)
    ax.set_title("Sebaran Grade")
    ax.set_xlabel("Grade")
    ax.set_ylabel("Jumlah mahasiswa")
    fig.tight_layout()
    fig.savefig(FOLDER_OUTPUT / "grafik_grade.png", dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(6, 4.2))
    komp = list(r["rata_per_komponen"].keys())
    rata = list(r["rata_per_komponen"].values())
    batang = ax.bar(komp, rata, color="#F28E2B", edgecolor="black")
    ax.bar_label(batang, fmt="%.1f")
    ax.set_ylim(0, 100)
    ax.set_title("Rata-rata Nilai per Komponen")
    ax.set_ylabel("Rata-rata nilai")
    fig.tight_layout()
    fig.savefig(FOLDER_OUTPUT / "grafik_komponen.png", dpi=150)
    plt.close(fig)

    print(f"[OUTPUT] 3 grafik disimpan di folder '{FOLDER_OUTPUT}/'.")


def main():
    path_csv = sys.argv[1] if len(sys.argv) > 1 else "data_nilai.csv"
    if not Path(path_csv).exists():
        print(f"Berkas '{path_csv}' tidak ditemukan.")
        sys.exit(1)

    data_mentah = baca_data(path_csv)

    data_bersih = validasi_data(data_mentah)
    data_olahan = olah_data(data_bersih)
    ringkasan = buat_ringkasan(data_olahan)

    tampilkan_informasi(data_olahan, ringkasan)
    simpan_berkas(data_olahan, ringkasan)
    buat_grafik(data_olahan, ringkasan)


if __name__ == "__main__":
    main()
