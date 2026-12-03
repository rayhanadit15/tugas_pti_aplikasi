import calendar
import json
import os
import tkinter as tk
from datetime import date
from tkinter import messagebox, ttk


DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "target_tabungan.json")


def muat_data():
    if not os.path.exists(DATA_FILE):
        return {"target_bulanan": 0.0, "tabungan": {}}
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)
        if not isinstance(data, dict):
            raise ValueError
        target = float(data.get("target_bulanan", 0))
        tabungan = data.get("tabungan", {})
        if target < 0 or not isinstance(tabungan, dict):
            raise ValueError
        return {"target_bulanan": target, "tabungan": tabungan}
    except (json.JSONDecodeError, OSError, TypeError, ValueError):
        return {"target_bulanan": 0.0, "tabungan": {}}


def simpan_data(data):
    try:
        with open(DATA_FILE, "w", encoding="utf-8") as file:
            json.dump(data, file, indent=2, ensure_ascii=False)
        return True
    except OSError:
        return False


class KalkulatorTabungan(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Kalkulator Target Tabungan")
        self.geometry("620x620")
        self.minsize(540, 560)
        self.data = muat_data()
        self.var_target = tk.StringVar(value=self.format_angka(self.data["target_bulanan"]))
        self.var_harian = tk.StringVar()
        self.var_tersimpan = tk.StringVar()
        self.var_bulan = tk.StringVar(value=date.today().strftime("%Y-%m"))
        self.buat_antarmuka()
        self.hitung()

    def buat_antarmuka(self):
        ttk.Style(self).theme_use("clam")

        padding = {"padx": 14, "pady": 7}
        judul = ttk.Label(self, text="Target Tabungan Harian & Bulanan", font=("Segoe UI", 16, "bold"))
        judul.pack(pady=(14, 8))

        frame = ttk.Frame(self)
        frame.pack(fill="x", **padding)

        ttk.Label(frame, text="Target bulanan (Rp)").grid(row=0, column=0, sticky="w")
        ttk.Entry(frame, textvariable=self.var_target).grid(row=0, column=1, sticky="ew", padx=8)

        ttk.Label(frame, text="Sudah tersimpan bulan ini (Rp)").grid(row=1, column=0, sticky="w")
        ttk.Entry(frame, textvariable=self.var_tersimpan).grid(row=1, column=1, sticky="ew", padx=8)

        ttk.Label(frame, text="Jumlah hari/jadwal").grid(row=2, column=0, sticky="w")
        ttk.Entry(frame, textvariable=self.var_harian).grid(row=2, column=1, sticky="ew", padx=8)

        ttk.Label(frame, text="Bulan (YYYY-MM)").grid(row=3, column=0, sticky="w")
        ttk.Entry(frame, textvariable=self.var_bulan).grid(row=3, column=1, sticky="ew", padx=8)

        frame.columnconfigure(1, weight=1)

        tombol = ttk.Frame(self)
        tombol.pack(fill="x", **padding)
        ttk.Button(tombol, text="Hitung Target Harian", command=self.hitung).pack(side="left")
        ttk.Button(tombol, text="Simpan Progres", command=self.simpan_progres).pack(side="left", padx=8)
        ttk.Button(tombol, text="Bulan Ini", command=self.isi_bulan_ini).pack(side="right")

        hasil = ttk.LabelFrame(self, text="Hasil Pengecekan", padding=14)
        hasil.pack(fill="both", expand=True, **padding)

        self.label_hasil = ttk.Label(
            hasil,
            text="-",
            font=("Segoe UI", 12),
            justify="left",
            anchor="nw",
        )
        self.label_hasil.pack(fill="both", expand=True)

        info = ttk.Label(
            self,
            text="Isi 0 pada target tersimpan untuk mengecek dari awal bulan.",
            foreground="#666666",
        )
        info.pack(pady=(0, 10))

    @staticmethod
    def format_angka(nilai):
        nilai = float(nilai)
        if nilai.is_integer():
            return str(int(nilai))
        return f"{nilai:.2f}"

    @staticmethod
    def parse_angka(var, nama):
        teks = var.get().strip().replace("Rp", "").replace(".", "").replace(",", ".")
        if not teks:
            return 0.0
        try:
            nilai = float(teks)
        except ValueError:
            raise ValueError(f"{nama} harus berupa angka.")
        if nilai < 0:
            raise ValueError(f"{nama} tidak boleh negatif.")
        return nilai

    def hitung(self):
        try:
            target = self.parse_angka(self.var_target, "Target bulanan")
            tersimpan = self.parse_angka(self.var_tersimpan, "Tabungan")

            today = date.today()
            hari_bulan = calendar.monthrange(today.year, today.month)[1]
            sisa_hari = hari_bulan - today.day + 1

            jumlah_teks = self.var_harian.get().strip()
            jumlah_hari = sisa_hari
            if jumlah_teks:
                jumlah_hari = int(jumlah_teks)
                if jumlah_hari <= 0:
                    raise ValueError("Jumlah hari harus lebih dari 0.")

            sisa = max(target - tersimpan, 0)
            per_hari = sisa / jumlah_hari if jumlah_hari else 0
            target_harian = target / hari_bulan
            persen = tersimpan / target * 100 if target > 0 else 0
            persen = min(persen, 100)

            if tersimpan >= target and target > 0:
                status = "TERCAPAI"
                pesan = "Target tabungan bulan ini sudah tercapai!"
            elif target == 0:
                status = "BELUM DITENTUKAN"
                pesan = "Masukkan target bulanan terlebih dahulu."
            else:
                status = "BELUM TERCAPAI"
                pesan = "Tetap konsisten untuk mencapai target."

            teks = (
                f"Status: {status}\n"
                f"{pesan}\n\n"
                f"Target bulanan: Rp {target:,.2f}\n"
                f"Sudah tersimpan: Rp {tersimpan:,.2f}\n"
                f"Sisa tabungan: Rp {sisa:,.2f}\n"
                f"Progres: {persen:.1f}%\n"
                f"Target harian ideal: Rp {target_harian:,.2f}\n"
                f"Sisa wajib per hari: Rp {per_hari:,.2f}\n"
                f"Periode: {jumlah_hari} hari\n"
                f"Jumlah hari tersisa bulan ini: {sisa_hari}"
            )
            self.label_hasil.configure(text=teks)
        except ValueError as exc:
            messagebox.showerror("Input tidak valid", str(exc))

    def isi_bulan_ini(self):
        today = date.today()
        kunci = today.strftime("%Y-%m")
        self.var_bulan.set(kunci)
        tersimpan = self.data["tabungan"].get(kunci, 0)
        target = self.data["target_bulanan"]
        self.var_target.set(self.format_angka(target))
        self.var_tersimpan.set(self.format_angka(tersimpan))
        self.hitung()

    def simpan_progres(self):
        try:
            target = self.parse_angka(self.var_target, "Target bulanan")
            tersimpan = self.parse_angka(self.var_tersimpan, "Tabungan")
            kunci = self.var_bulan.get().strip()
            year, month = kunci.split("-")
            year = int(year)
            month = int(month)
            if month < 1 or month > 12:
                raise ValueError
            calendar.monthrange(year, month)

            self.data["target_bulanan"] = target
            self.data["tabungan"][kunci] = tersimpan
            if simpan_data(self.data):
                messagebox.showinfo("Berhasil", f"Progres tabungan {kunci} berhasil disimpan.")
            else:
                messagebox.showerror("Gagal", "Data tidak dapat disimpan.")
        except (TypeError, ValueError):
            messagebox.showerror("Input tidak valid", "Bulan harus berformat YYYY-MM, contoh 2026-12.")


if __name__ == "__main__":
    app = KalkulatorTabungan()
    app.mainloop()
