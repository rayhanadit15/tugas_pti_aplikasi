#!/usr/bin/env python3
"""
Kalkulator Target Hubungan (Harian & Bulanan)

Fitur:
- Atur target hubungan (quality time, chat, kencan, dll) per hari / per bulan
- Catat progres harian
- Ringkasan harian dan bulanan + progress bar
- Hitung otomatis: "sisa target harus berapa per hari supaya tercapai"
- Kalkulator cepat konversi target harian <-> bulanan
- Data tersimpan otomatis di file JSON
"""

import calendar
import json
import os
import random
from datetime import date

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "target_hubungan.json")

DEFAULT_DATA = {
    "targets": [
        {"nama": "Quality time", "satuan": "menit", "harian": 60, "bulanan": None},
        {"nama": "Chat/telepon", "satuan": "kali", "harian": 3, "bulanan": None},
        {"nama": "Pujian/apresiasi", "satuan": "kali", "harian": 1, "bulanan": None},
        {"nama": "Kencan", "satuan": "kali", "harian": 0, "bulanan": 4},
    ],
    "log": {},
}


# ---------- Penyimpanan ----------
def muat_data():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            print("! File data rusak, memakai data default.")
    return json.loads(json.dumps(DEFAULT_DATA))


def simpan_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


# ---------- Helper input/tampilan ----------
def input_angka(prompt, boleh_kosong=False, minimum=0):
    while True:
        s = input(prompt).strip().replace(",", ".")
        if s == "" and boleh_kosong:
            return None
        try:
            v = float(s)
            if v < minimum:
                print(f"  Angka minimal {minimum}.")
                continue
            return v
        except ValueError:
            print("  Masukkan angka yang valid.")


def fmt(n):
    return str(int(n)) if float(n).is_integer() else f"{n:.1f}"


def bar(persen, panjang=20):
    isi = int(min(persen, 100) / 100 * panjang)
    return "[" + "#" * isi + "-" * (panjang - isi) + f"] {persen:5.1f}%"


def garis(judul=""):
    print("\n" + "=" * 56)
    if judul:
        print(judul)
        print("=" * 56)


def hari_dalam_bulan(tahun, bulan):
    return calendar.monthrange(tahun, bulan)[1]


def target_bulanan(t, tahun, bulan):
    """Target bulanan: pakai nilai manual jika ada, kalau tidak = harian x jumlah hari."""
    if t.get("bulanan") is not None:
        return t["bulanan"]
    return t["harian"] * hari_dalam_bulan(tahun, bulan)


def total_bulan(data, nama, tahun, bulan):
    prefix = f"{tahun:04d}-{bulan:02d}-"
    return sum(v.get(nama, 0) for k, v in data["log"].items() if k.startswith(prefix))


def pilih_target(data):
    if not data["targets"]:
        print("Belum ada target. Tambah dulu lewat menu.")
        return None
    for i, t in enumerate(data["targets"], 1):
        print(f"  {i}. {t['nama']} ({t['satuan']})")
    while True:
        s = input("Pilih nomor target (kosong = batal): ").strip()
        if s == "":
            return None
        if s.isdigit() and 1 <= int(s) <= len(data["targets"]):
            return data["targets"][int(s) - 1]
        print("  Nomor tidak valid.")


# ---------- Menu ----------
def tambah_target(data):
    garis("TAMBAH TARGET")
    nama = input("Nama target (mis. Quality time): ").strip()
    if not nama:
        print("Dibatalkan.")
        return
    if any(t["nama"].lower() == nama.lower() for t in data["targets"]):
        print("Target dengan nama itu sudah ada.")
        return
    satuan = input("Satuan (mis. menit/kali/jam): ").strip() or "kali"
    harian = input_angka("Target per hari (0 jika tidak ada): ")
    bulanan = input_angka("Target per bulan (kosongkan = otomatis harian x hari): ", boleh_kosong=True)
    data["targets"].append({"nama": nama, "satuan": satuan, "harian": harian, "bulanan": bulanan})
    simpan_data(data)
    print(f"Target '{nama}' ditambahkan.")


def hapus_target(data):
    garis("HAPUS TARGET")
    t = pilih_target(data)
    if t is None:
        return
    if input(f"Yakin hapus '{t['nama']}'? (y/n): ").lower() == "y":
        data["targets"].remove(t)
        simpan_data(data)
        print("Terhapus. (Riwayat log lama tetap tersimpan.)")


def catat_progres(data):
    garis("CATAT PROGRES")
    if not data["targets"]:
        print("Belum ada target.")
        return
    tgl = input(f"Tanggal (YYYY-MM-DD, kosong = hari ini {date.today()}): ").strip()
    if not tgl:
        tgl = date.today().isoformat()
    try:
        date.fromisoformat(tgl)
    except ValueError:
        print("Format tanggal salah.")
        return
    t = pilih_target(data)
    if t is None:
        return
    nilai = input_angka(f"Jumlah {t['satuan']} untuk '{t['nama']}' pada {tgl}: ")
    mode = input("Tambahkan ke angka yang sudah ada (t) atau timpa (m)? [t/m]: ").lower()
    hari = data["log"].setdefault(tgl, {})
    if mode == "m":
        hari[t["nama"]] = nilai
    else:
        hari[t["nama"]] = hari.get(t["nama"], 0) + nilai
    simpan_data(data)
    print(f"Tersimpan. Total hari itu: {fmt(hari[t['nama']])} {t['satuan']}")


def ringkasan_harian(data):
    hari_ini = date.today().isoformat()
    garis(f"RINGKASAN HARIAN - {hari_ini}")
    log = data["log"].get(hari_ini, {})
    tercapai = 0
    total = 0
    for t in data["targets"]:
        if t["harian"] <= 0:
            continue
        total += 1
        capai = log.get(t["nama"], 0)
        persen = capai / t["harian"] * 100
        if persen >= 100:
            tercapai += 1
        print(f"{t['nama']:<20} {fmt(capai):>5}/{fmt(t['harian'])} {t['satuan']}")
        print(f"  {bar(persen)}")
    if total:
        print(f"\nTarget harian tercapai: {tercapai}/{total}")
    else:
        print("Tidak ada target harian.")


def ringkasan_bulanan(data):
    today = date.today()
    tahun, bulan = today.year, today.month
    jml_hari = hari_dalam_bulan(tahun, bulan)
    sisa_hari = jml_hari - today.day + 1  # termasuk hari ini
    nama_bulan = today.strftime("%B %Y")
    garis(f"RINGKASAN BULANAN - {nama_bulan}")
    print(f"Hari ke-{today.day} dari {jml_hari} (sisa {sisa_hari} hari termasuk hari ini)")

    for t in data["targets"]:
        tb = target_bulanan(t, tahun, bulan)
        if tb <= 0:
            continue
        capai = total_bulan(data, t["nama"], tahun, bulan)
        persen = capai / tb * 100
        sisa = max(tb - capai, 0)
        print(f"\n{t['nama']}: {fmt(capai)}/{fmt(tb)} {t['satuan']}")
        print(f"  {bar(persen)}")
        if sisa == 0:
            print("  Target bulan ini sudah tercapai!")
        else:
            per_hari = sisa / sisa_hari
            print(f"  Sisa {fmt(sisa)} {t['satuan']} -> butuh ~{per_hari:.1f} {t['satuan']}/hari")
            # Bandingkan dengan laju ideal
            ideal = tb * today.day / jml_hari
            selisih = capai - ideal
            if selisih >= 0:
                print(f"  Status: AMAN (+{selisih:.1f} dari laju ideal)")
            else:
                print(f"  Status: TERTINGGAL ({selisih:.1f} dari laju ideal)")


def kalkulator_cepat(data):
    garis("KALKULATOR CEPAT")
    print("1. Target bulanan -> berapa per hari")
    print("2. Target harian  -> berapa per bulan")
    print("3. Sisa target    -> berapa per hari untuk sisa bulan ini")
    pilihan = input("Pilih (1/2/3): ").strip()
    today = date.today()
    jml_hari = hari_dalam_bulan(today.year, today.month)

    if pilihan == "1":
        b = input_angka("Target bulanan: ")
        h = input_angka(f"Jumlah hari (kosong = {jml_hari}): ", boleh_kosong=True, minimum=1) or jml_hari
        print(f"\n=> {b / h:.2f} per hari (selama {int(h)} hari)")
        print(f"   {b / (h / 7):.2f} per minggu")
    elif pilihan == "2":
        h = input_angka("Target harian: ")
        d = input_angka(f"Jumlah hari (kosong = {jml_hari}): ", boleh_kosong=True, minimum=1) or jml_hari
        print(f"\n=> {h * d:.2f} per bulan (selama {int(d)} hari)")
        print(f"   {h * 7:.2f} per minggu")
    elif pilihan == "3":
        target = input_angka("Target bulanan: ")
        capai = input_angka("Sudah tercapai: ")
        sisa_hari = jml_hari - today.day + 1
        sisa = max(target - capai, 0)
        print(f"\nSisa: {fmt(sisa)} | Sisa hari: {sisa_hari}")
        print(f"=> Butuh {sisa / sisa_hari:.2f} per hari mulai hari ini")
    else:
        print("Pilihan tidak valid.")


def lihat_target(data):
    garis("DAFTAR TARGET")
    today = date.today()
    if not data["targets"]:
        print("Belum ada target.")
    for i, t in enumerate(data["targets"], 1):
        tb = target_bulanan(t, today.year, today.month)
        mode = "manual" if t.get("bulanan") is not None else "otomatis"
        print(f"{i}. {t['nama']}: {fmt(t['harian'])} {t['satuan']}/hari | "
              f"{fmt(tb)} {t['satuan']}/bulan ({mode})")


def isi_data_contoh(data):
    """Isi progres acak dari tanggal 1 sampai hari ini untuk bulan berjalan."""
    garis("ISI DATA CONTOH")
    if input("Ini menimpa log bulan ini. Lanjut? (y/n): ").lower() != "y":
        print("Dibatalkan.")
        return
    today = date.today()
    jml_hari = hari_dalam_bulan(today.year, today.month)
    for hari in range(1, today.day + 1):
        tgl = date(today.year, today.month, hari).isoformat()
        entri = {}
        for t in data["targets"]:
            if t["harian"] > 0:
                # acak sekitar 40%-130% dari target harian
                entri[t["nama"]] = round(random.uniform(0.4, 1.3) * t["harian"])
            elif t.get("bulanan"):
                # target bulanan saja (mis. kencan): muncul di hari acak
                if random.random() < t["bulanan"] / jml_hari:
                    entri[t["nama"]] = 1
        data["log"][tgl] = entri
    simpan_data(data)
    print(f"Data contoh terisi untuk tanggal 1-{today.day}. Cek menu 1 dan 2.")


def menu():
    data = muat_data()
    aksi = {
        "1": ringkasan_harian,
        "2": ringkasan_bulanan,
        "3": catat_progres,
        "4": kalkulator_cepat,
        "5": lihat_target,
        "6": tambah_target,
        "7": hapus_target,
        "8": isi_data_contoh,
    }
    while True:
        garis("KALKULATOR TARGET HUBUNGAN")
        print("1. Ringkasan harian")
        print("2. Ringkasan bulanan")
        print("3. Catat progres")
        print("4. Kalkulator cepat")
        print("5. Lihat daftar target")
        print("6. Tambah target")
        print("7. Hapus target")
        print("8. Isi data contoh")
        print("0. Keluar")
        pilihan = input("Pilih menu: ").strip()
        if pilihan == "0":
            simpan_data(data)
            print("Sampai jumpa! Semangat jaga hubungannya.")
            break
        fungsi = aksi.get(pilihan)
        if fungsi:
            fungsi(data)
        else:
            print("Menu tidak valid.")


if __name__ == "__main__":
    try:
        menu()
    except (KeyboardInterrupt, EOFError):
        print("\nKeluar.")