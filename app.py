"""
Kalkulator Target Hubungan (Harian & Bulanan) - versi Streamlit

Jalankan lokal:  streamlit run app.py
"""

import calendar
import json
import os
import random
from datetime import date, datetime
from zoneinfo import ZoneInfo

import streamlit as st

st.set_page_config(page_title="Kalkulator Target Hubungan", page_icon="💕", layout="centered")

TZ = ZoneInfo("Asia/Jakarta")  # server Streamlit Cloud pakai UTC, jadi paksa WIB
DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "target_hubungan.json")
NAMA_BULAN = [
    "", "Januari", "Februari", "Maret", "April", "Mei", "Juni",
    "Juli", "Agustus", "September", "Oktober", "November", "Desember",
]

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
            pass
    return json.loads(json.dumps(DEFAULT_DATA))


def simpan_data():
    """Simpan ke file JSON (best-effort). Di Streamlit Cloud file ini bisa reset
    saat app restart, jadi pakai tombol Backup di tab Data."""
    try:
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump(st.session_state.data, f, indent=2, ensure_ascii=False)
    except OSError:
        pass


if "data" not in st.session_state:
    st.session_state.data = muat_data()

data = st.session_state.data


# ---------- Helper ----------
def hari_ini():
    return datetime.now(TZ).date()


def fmt(n):
    return str(int(n)) if float(n).is_integer() else f"{n:.1f}"


def hari_dalam_bulan(tahun, bulan):
    return calendar.monthrange(tahun, bulan)[1]


def target_bulanan(t, tahun, bulan):
    """Pakai nilai manual jika ada, kalau tidak = harian x jumlah hari."""
    if t.get("bulanan") is not None:
        return t["bulanan"]
    return t["harian"] * hari_dalam_bulan(tahun, bulan)


def total_bulan(nama, tahun, bulan):
    prefix = f"{tahun:04d}-{bulan:02d}-"
    return sum(v.get(nama, 0) for k, v in data["log"].items() if k.startswith(prefix))


def progress(persen):
    st.progress(min(max(persen, 0), 100) / 100, text=f"{persen:.1f}%")


# ---------- Tab: Ringkasan harian ----------
def tab_harian():
    tgl = st.date_input("Tanggal", value=hari_ini(), key="tgl_harian")
    log = data["log"].get(tgl.isoformat(), {})
    tercapai, total = 0, 0
    for t in data["targets"]:
        if t["harian"] <= 0:
            continue
        total += 1
        capai = log.get(t["nama"], 0)
        persen = capai / t["harian"] * 100
        if persen >= 100:
            tercapai += 1
        st.markdown(f"**{t['nama']}** — {fmt(capai)}/{fmt(t['harian'])} {t['satuan']}")
        progress(persen)
    if total:
        st.success(f"Target harian tercapai: {tercapai}/{total}")
    else:
        st.info("Tidak ada target harian.")


# ---------- Tab: Ringkasan bulanan ----------
def tab_bulanan():
    today = hari_ini()
    tahun, bulan = today.year, today.month
    jml_hari = hari_dalam_bulan(tahun, bulan)
    sisa_hari = jml_hari - today.day + 1  # termasuk hari ini
    st.subheader(f"{NAMA_BULAN[bulan]} {tahun}")
    st.caption(f"Hari ke-{today.day} dari {jml_hari} (sisa {sisa_hari} hari termasuk hari ini)")

    ada = False
    for t in data["targets"]:
        tb = target_bulanan(t, tahun, bulan)
        if tb <= 0:
            continue
        ada = True
        capai = total_bulan(t["nama"], tahun, bulan)
        persen = capai / tb * 100
        sisa = max(tb - capai, 0)
        st.markdown(f"**{t['nama']}** — {fmt(capai)}/{fmt(tb)} {t['satuan']}")
        progress(persen)
        if sisa == 0:
            st.success("Target bulan ini sudah tercapai! 🎉")
        else:
            per_hari = sisa / sisa_hari
            ideal = tb * today.day / jml_hari
            selisih = capai - ideal
            st.write(f"Sisa {fmt(sisa)} {t['satuan']} → butuh ~{per_hari:.1f} {t['satuan']}/hari")
            if selisih >= 0:
                st.success(f"AMAN (+{selisih:.1f} dari laju ideal)")
            else:
                st.warning(f"TERTINGGAL ({selisih:.1f} dari laju ideal)")
        st.divider()
    if not ada:
        st.info("Belum ada target bulanan.")


# ---------- Tab: Catat progres ----------
def tab_catat():
    if not data["targets"]:
        st.info("Belum ada target. Tambah dulu di tab Target.")
        return
    tgl = st.date_input("Tanggal", value=hari_ini(), key="tgl_catat")
    nama_list = [t["nama"] for t in data["targets"]]
    nama = st.selectbox("Target", nama_list)
    t = next(x for x in data["targets"] if x["nama"] == nama)
    nilai = st.number_input(f"Jumlah ({t['satuan']})", min_value=0.0, step=1.0, key="nilai_catat")
    mode = st.radio("Mode", ["Tambahkan ke yang sudah ada", "Timpa"], horizontal=True)
    if st.button("Simpan progres", type="primary"):
        hari = data["log"].setdefault(tgl.isoformat(), {})
        if mode == "Timpa":
            hari[nama] = nilai
        else:
            hari[nama] = hari.get(nama, 0) + nilai
        simpan_data()
        st.success(f"Tersimpan. Total hari itu: {fmt(hari[nama])} {t['satuan']}")


# ---------- Tab: Kalkulator cepat ----------
def tab_kalkulator():
    today = hari_ini()
    jml_hari = hari_dalam_bulan(today.year, today.month)
    pilihan = st.radio(
        "Mode",
        ["Bulanan → per hari", "Harian → per bulan", "Sisa target → per hari"],
    )
    if pilihan == "Bulanan → per hari":
        b = st.number_input("Target bulanan", min_value=0.0, step=1.0)
        h = st.number_input("Jumlah hari", min_value=1, value=jml_hari, step=1)
        st.metric("Per hari", f"{b / h:.2f}")
        st.metric("Per minggu", f"{b / (h / 7):.2f}")
    elif pilihan == "Harian → per bulan":
        h = st.number_input("Target harian", min_value=0.0, step=1.0)
        d = st.number_input("Jumlah hari", min_value=1, value=jml_hari, step=1)
        st.metric("Per bulan", f"{h * d:.2f}")
        st.metric("Per minggu", f"{h * 7:.2f}")
    else:
        target = st.number_input("Target bulanan", min_value=0.0, step=1.0)
        capai = st.number_input("Sudah tercapai", min_value=0.0, step=1.0)
        sisa_hari = jml_hari - today.day + 1
        sisa = max(target - capai, 0)
        st.write(f"Sisa: **{fmt(sisa)}** | Sisa hari: **{sisa_hari}**")
        st.metric("Butuh per hari mulai hari ini", f"{sisa / sisa_hari:.2f}")


# ---------- Tab: Target ----------
def tab_target():
    today = hari_ini()
    st.subheader("Daftar target")
    if not data["targets"]:
        st.info("Belum ada target.")
    for i, t in enumerate(data["targets"], 1):
        tb = target_bulanan(t, today.year, today.month)
        mode = "manual" if t.get("bulanan") is not None else "otomatis"
        st.write(
            f"{i}. **{t['nama']}**: {fmt(t['harian'])} {t['satuan']}/hari | "
            f"{fmt(tb)} {t['satuan']}/bulan ({mode})"
        )

    st.divider()
    st.subheader("Tambah target")
    with st.form("form_tambah", clear_on_submit=True):
        nama = st.text_input("Nama target (mis. Quality time)")
        satuan = st.text_input("Satuan (mis. menit/kali/jam)", value="kali")
        harian = st.number_input("Target per hari (0 jika tidak ada)", min_value=0.0, step=1.0)
        pakai_manual = st.checkbox("Isi target bulanan manual (kalau tidak, otomatis harian × hari)")
        bulanan = st.number_input("Target per bulan (dipakai jika dicentang)", min_value=0.0, step=1.0)
        kirim = st.form_submit_button("Tambah")
    if kirim:
        nama = nama.strip()
        if not nama:
            st.error("Nama tidak boleh kosong.")
        elif any(t["nama"].lower() == nama.lower() for t in data["targets"]):
            st.error("Target dengan nama itu sudah ada.")
        else:
            data["targets"].append({
                "nama": nama,
                "satuan": satuan.strip() or "kali",
                "harian": harian,
                "bulanan": bulanan if pakai_manual else None,
            })
            simpan_data()
            st.success(f"Target '{nama}' ditambahkan.")
            st.rerun()

    if data["targets"]:
        st.divider()
        st.subheader("Hapus target")
        hapus = st.selectbox("Pilih target", [t["nama"] for t in data["targets"]], key="hapus_pilih")
        if st.button("Hapus"):
            data["targets"] = [t for t in data["targets"] if t["nama"] != hapus]
            simpan_data()
            st.success("Terhapus. (Riwayat log lama tetap tersimpan.)")
            st.rerun()


# ---------- Tab: Data ----------
def tab_data():
    st.subheader("Backup & restore")
    st.caption(
        "Kalau di-deploy di Streamlit Cloud, file di server bisa reset kapan saja. "
        "Download backup secara berkala, lalu upload lagi kalau datanya hilang."
    )
    st.download_button(
        "⬇️ Download backup (JSON)",
        data=json.dumps(data, indent=2, ensure_ascii=False),
        file_name="target_hubungan.json",
        mime="application/json",
    )
    up = st.file_uploader("Upload backup", type="json")
    if up is not None and st.button("Muat data dari file"):
        try:
            baru = json.load(up)
            if "targets" in baru and "log" in baru:
                st.session_state.data = baru
                simpan_data()
                st.success("Data dimuat.")
                st.rerun()
            else:
                st.error("Format file tidak sesuai.")
        except json.JSONDecodeError:
            st.error("File bukan JSON yang valid.")

    st.divider()
    st.subheader("Isi data contoh")
    st.caption("Mengisi progres acak dari tanggal 1 sampai hari ini (menimpa log bulan ini).")
    yakin = st.checkbox("Saya yakin")
    if st.button("Isi data contoh", disabled=not yakin):
        today = hari_ini()
        jml_hari = hari_dalam_bulan(today.year, today.month)
        for hari in range(1, today.day + 1):
            tgl = date(today.year, today.month, hari).isoformat()
            entri = {}
            for t in data["targets"]:
                if t["harian"] > 0:
                    entri[t["nama"]] = round(random.uniform(0.4, 1.3) * t["harian"])
                elif t.get("bulanan"):
                    if random.random() < t["bulanan"] / jml_hari:
                        entri[t["nama"]] = 1
            data["log"][tgl] = entri
        simpan_data()
        st.success(f"Data contoh terisi untuk tanggal 1-{today.day}.")


# ---------- Main ----------
st.title("💕 Kalkulator Target Hubungan")

tabs = st.tabs(["Harian", "Bulanan", "Catat", "Kalkulator", "Target", "Data"])
with tabs[0]:
    tab_harian()
with tabs[1]:
    tab_bulanan()
with tabs[2]:
    tab_catat()
with tabs[3]:
    tab_kalkulator()
with tabs[4]:
    tab_target()
with tabs[5]:
    tab_data()
