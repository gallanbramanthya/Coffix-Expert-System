import streamlit as st
import models.reasoning as logic
import pandas as pd
import time
import re

# ==============================================================================
# KONFIGURASI HALAMAN 
# ==============================================================================
st.set_page_config(
    page_title="Coffix",
    page_icon="☕",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ==============================================================================
# CSS POSISI KONTEN SIDEBAR 
# ==============================================================================
st.markdown("""
    <style>
    [data-testid="stSidebarUserContent"] {
        padding-top: 1rem !important; 
    }
    [data-testid="stSidebar"] > div:first-child {
        padding-top: 1rem !important;
    }
    </style>
""", unsafe_allow_html=True)

# ==============================================================================
# MEMUAT FILE CSS
# ==============================================================================
def load_css(style):
    with open(style) as f:
        st.markdown(f'<style>{f.read()}</style>', unsafe_allow_html=True)

try:
    load_css("assets/style.css")
except FileNotFoundError:
    pass

# ==============================================================================
# MEMUAT DATA ONTOLOGI & DAFTAR GEJALA
# ==============================================================================
@st.cache_resource
def load_data():
    kb_ready = logic.load_knowledge_graph()
    if kb_ready:
        gejala = logic.get_gejala_list()
        return True, gejala 
    return None, []

onto, list_gejala = load_data()

# ==============================================================================
# SKALA CF USER (TINGKAT KEYAKINAN)
# ==============================================================================
CF_USER_OPTIONS = {
    "Sangat Yakin - 1.0": 1.0,
    "Yakin - 0.8": 0.8,
    "Sedang - 0.6": 0.6,
    "Tidak Yakin - 0.4": 0.4,
    "Sangat Tidak Yakin - 0.2": 0.2
}

# ==============================================================================
# PENGELOMPOKAN GEJALA BERDASARKAN BAGIAN TANAMAN
# ==============================================================================
SYMPTOM_GROUPS = {
    "Gejala Daun": {
        "icon": "🍃",
        "symptoms": [
            {"display": "Bercak Coklat dengan Cincin Kuning", "value": "Bercak_coklat_dengan_cincin_kuning_di_daun"},
            {"display": "Bercak Kuning Pucat", "value": "Bercak_kuning_pucat"},
            {"display": "Bercak Mengering", "value": "Bercak_mengering"},
            {"display": "Daun Kering", "value": "Daun_kering"},
            {"display": "Daun Layu", "value": "Daun_layu"},
            {"display": "Daun Menguning", "value": "Daun_menguning"},
            {"display": "Daun Rontok", "value": "Daun_rontok"},
            {"display": "Semut Rangrang/Hitam di Daun", "value": "Semut_rangrang_atau_hitam_di_daun"},
            {"display": "Serbuk kuning di bawah daun", "value": "Serbuk_kuning_di_bawah_daun"},
        ]
    },
    "Gejala Akar": {
        "icon": "🪱",
        "symptoms": [
            {"display": "Akar Busuk", "value": "Akar_busuk"},
            {"display": "Akar Serabut Rusak", "value": "Akar_serabut_rusak"}
        ]
    },
    "Gejala Buah, Biji & Bunga": {
        "icon": "🍒",
        "symptoms": [
            {"display": "Biji Buah Berlubang & Menghitam", "value": "Biji_buah_berlubang_dan_menghitam"},
            {"display": "Buah Keriput/Kerdil", "value": "Buah_keriput_atau_kerdil"},
            {"display": "Kulit Buah Coklat & Mengeras", "value": "Kulit_buah_berwarna_coklat_dan_mengeras"},
            {"display": "Kulit Buah Sulit Dikupas", "value": "Kulit_buah_sulit_dikupas"},
            {"display": "Kotoran di Lubang Gerekan", "value": "Kotoran_di_lubang_gerekan"},
            {"display": "Lapisan Lilin Putih di Bunga/Buah", "value": "Lapisan_lilin_putih_di_bunga_atau_buah_kopi"},
            {"display": "Lubang Gerekan Ujung Buah", "value": "Lubang_gerekan_ujung_buah"},
            {"display": "Organisme di Kumpulan Bunga/Buah", "value": "Organisme_di_kumpulan_bunga_dan_buah_kopi"},
            {"display": "Terdapat Organisme PBKo di Buah", "value": "Terdapat_organisme_PBKo_di_dalam_buah"}
        ]
    },
    "Gejala Cabang, Batang & Ranting": {
        "icon": "🪵",
        "symptoms": [
            {"display": "Batang Mengering", "value": "Batang_mengering"},
            {"display": "Batas Tegas Antara Batang Kering & Segar", "value": "Batas_tegas_antara_batang_kering_dan_segar"},
            {"display": "Cabang Layu", "value": "Cabang_layu"},
            {"display": "Celah Memanjang di Pangkal Batang", "value": "Celah_memanjang_pada_pangkal_batang"},
            {"display": "Jalur Cokelat pada Kayu", "value": "Jalur_cokelat_pada_kayu"},
            {"display": "Kerak Merah di Bawah Cabang", "value": "Kerak_merah_di_bawah_cabang"},
            {"display": "Kotoran Serangga di Dalam Batang", "value": "Kotoran_serangga_di_dalam_batang"},
            {"display": "Lubang di Dalam Ranting", "value": "Lubang_di_dalam_ranting"},
            {"display": "Miselium Putih di Pangkal", "value": "Miselium_putih_di_sekitar_pangkal"},
            {"display": "Pangkal Batang Busuk", "value": "Pangkal_batang_busuk"},
            {"display": "Pangkal Batang Mengering Berlekuk", "value": "Pangkal_batang_mengering_berlekuk"},
            {"display": "Ranting Layu", "value": "Ranting_layu"},
            {"display": "Ujung Batang Mati", "value": "Ujung_batang_mati"}
        ]
    },
    "Gejala Tunas & Bibit": {
        "icon": "🌱",
        "symptoms": [
            {"display": "Daun Bibit Kopi Mengering", "value": "Daun_bibit_kopi_mengering"},
            {"display": "Tunas Malformasi", "value": "Tunas_malformasi"}
        ]
    },
    "Gejala Keseluruhan Tanaman": {
        "icon": "🌳",
        "symptoms": [
            {"display": "Hifa Putih", "value": "Hifa_putih"},
            {"display": "Organisme Oval Hijau pada Tanaman", "value": "Organisme_oval_hijau_pada_tanaman"},
            {"display": "Serbuk Gerekan di Bawah Pohon", "value": "Serbuk_gerekan_di_bawah_pohon"},
            {"display": "Tanaman Ditumbuhi Embun Jelaga", "value": "Tanaman_ditumbuhi_jamur_embun_jelaga"},
            {"display": "Tanaman Ditumbuhi Lapisan Lilin Putih", "value": "Tanaman_ditumbuhi_lapisan_lilin_putih"},
            {"display": "Tanaman Kerdil", "value": "Tanaman_kerdil"},
            {"display": "Tanaman Mati", "value": "Tanaman_mati"},
            {"display": "Tanaman Mati Dalam 1 Bulan", "value": "Tanaman_mati_dalam_1_bulan"},
            {"display": "Tanaman Mengering", "value": "Tanaman_mengering"},
            {"display": "Terlihat Organisme Putih Kehijauan", "value": "Terlihat_organisme_putih_kehijauan"}
        ]
    }
}

# ==============================================================================
# MENENTUKAN IKON BERDASARKAN KATEGORI PENGENDALIAN
# ==============================================================================
def get_icon_for_method(group_name, method_name):
    g_lower = group_name.lower()
    if "kimia" in g_lower: return "🧪"
    if "nabati" in g_lower: return "🌿"
    if "fisik" in g_lower: return "✂️"
    if "mekanis" in g_lower: return "⚙️"
    if "biologi" in g_lower: return "🐞"
    if "kultur" in g_lower: return "🚜"
    if "genetik" in g_lower: return "🧬"
    if "steril" in g_lower: return "🔥"
    return "🛡️"

# ==============================================================================
# MERAPIKAN FORMAT TEKS LANGKAH PENGENDALIAN (TEKS BIASA)
# ==============================================================================
def format_steps_plain(text):
    if not text: return "Tidak ada langkah khusus."
    formatted = re.sub(r'(\s)(\d+\.)', r'\n\n\2', text)
    return formatted

# ==============================================================================
# MERAPIKAN FORMAT TEKS LANGKAH PENGENDALIAN (HTML / UI)
# ==============================================================================
def format_steps_html_coklat(text):
    if not text: return "-"
    lines = str(text).split('\n')
    html_out = "<ol style='margin: 0; padding-left: 20px; font-family: sans-serif; color: #4E342E;'>"
    for line in lines:
        line = line.strip()
        if not line: continue
        clean_line = re.sub(r'^\d+\.\s*', '', line).strip()
        html_out += f"<li style='margin-bottom: 8px; line-height: 1.5;'>{clean_line}</li>"
    html_out += "</ol>"
    return html_out

# ==============================================================================
# MENGAMBIL DATA PENYAKIT DAN PENGENDALIAN DARI ONTOLOGI (JSON)
# ==============================================================================
def get_kb_data(onto):
    diseases = []
    controls = []
    kb_data = getattr(logic, 'KB_DATA', {}) 
    if not kb_data: return [], []
    for pid, details in kb_data.items():
        name_clean = details.get('nama_penyakit', pid)
        solusi_list = details.get('pengendalian', []) 
        controls.extend(solusi_list)
        diseases.append({"Kode": pid, "Nama": name_clean})
    unique_controls = []
    seen = set()
    for c in controls:
        if c['nama'] not in seen:
            unique_controls.append(c)
            seen.add(c['nama'])
    return diseases, unique_controls

list_penyakit_data, list_pengendalian_data = get_kb_data(onto)

# ==============================================================================
# MENGELOMPOKKAN SOLUSI PENGENDALIAN BERDASARKAN KATEGORI
# ==============================================================================
def group_controls_logic(controls):
    list_biologi = ["Bakteri Endofit", "Ektoparasitoid Epipyropidae", "Jamur Beauveria bassiana", "Jamur Empusa fresenii", "Jamur Lecanicillium lecanii", "Jamur Paecilomyces lilacinus", "Jamur Synnematium sp.", "Parasitoid Anagyrus greenii", "Parasitoid Aphanomerus sp.", "Parasitoid Bracon zeuzerae", "Parasitoid Carcelia", "Parasitoid Cephalonomia stephanoderis", "Parasitoid Encarsia sp.", "Parasitoid Isosturmia chatterjeena", "Parasitoid Leptomastik trilongifasciatus", "Predator Azya lutiepes", "Predator Brumus suturalis", "Predator Cryptolaemus montrouzieri", "Predator Nephus roepkei", "Predator Scymnus apicivlavus", "Media semai dicampur Trichoderma sp"]
    list_fisik = ["Lelesan", "Membongkar dan membakar tanaman sakit", "Pemotongan dan pembakaran bagian terserang", "Pemusnahan bagian terserang", "Penyemprotan air untuk mematikan nimfa", "Petik bubuk", "Rampasan atau racutan"]
    list_genetik = ["Menanam klon tahan seperti BP 308 sebagai batang bawah.", "Menanam varietas tahan S 795 USDA 762 Komasti dan AS2K"]
    list_kimia = ["Fungisida berbahan aktif mancozeb", "Fungisida Triadimefon sistemik", "Injeksi lubang gerek dengan Carbaryl", "Mengolesi ranting dengan fungisida tembaga", "Penggunaan insektisida Imidakloprid", "Penggunaan insektisida Spirotetramat", "Penggunaan kapur atau belerang", "Perlakuan fungisida tembaga pada perbenihan", "Tabur belerang"]
    list_kultural = ["Membuat parit isolasi 60 sampai 90 cm", "Mengurangi penyiraman", "Menjarangkan atap penaung", "Menjarangkan persemaian", "Pemangkasan rutin", "Pemupukan seragam", "Pengaturan naungan"]
    list_mekanis = ["Membuat drainase kebun yang baik", "Penggunaan perangkap atraktan etanol", "Perangkap kumbang betina", "Perangkap lampu di malam hari"]
    list_nabati = ["Air rendaman tembakau", "Ekstrak biji atau daun mimba", "Insektisida BIOTRIS"]
    list_sterilisasi = ["Media semai dicampur Trichoderma sp.", "Media semai dicampur Trichoderma sp"]

    groups = {"🐞 Pengendalian Biologis": [], "✂️ Pengendalian Fisik": [], "🧬 Pencegahan Genetik": [], "🧪 Pengendalian Kimiawi": [], "🚜 Pengendalian Kultural": [], "⚙️ Pengendalian Mekanis": [], "🌿 Pengendalian Nabati": [], "🔥 Pengendalian Sterilisasi": [], "🔍 Lainnya": []}

    for c in controls:
        name = c['nama']
        if any(b in name for b in list_biologi): groups["🐞 Pengendalian Biologis"].append(c)
        elif any(f in name for f in list_fisik): groups["✂️ Pengendalian Fisik"].append(c)
        elif any(g in name for g in list_genetik): groups["🧬 Pencegahan Genetik"].append(c)
        elif any(k in name for k in list_kimia): groups["🧪 Pengendalian Kimiawi"].append(c)
        elif any(ku in name for ku in list_kultural): groups["🚜 Pengendalian Kultural"].append(c)
        elif any(m in name for m in list_mekanis): groups["⚙️ Pengendalian Mekanis"].append(c)
        elif any(n in name for n in list_nabati): groups["🌿 Pengendalian Nabati"].append(c)
        elif any(s in name for s in list_sterilisasi): groups["🔥 Pengendalian Sterilisasi"].append(c)
        else: groups["🔍 Lainnya"].append(c)
    return groups

# ==============================================================================
# MEMETAKAN DAFTAR GEJALA KE DALAM GRUP (UI)
# ==============================================================================
def map_symptoms_to_groups(all_symptoms_from_kb):
    kb_lookup = {item['id']: item for item in all_symptoms_from_kb}
    final_groups = {}
    for group_name, details in SYMPTOM_GROUPS.items():
        icon = details['icon']
        symptoms_in_group = []
        for sym_def in details['symptoms']:
            kb_id = sym_def['value']
            display_name = sym_def['display']
            if kb_id in kb_lookup:
                symptoms_in_group.append({'id': kb_id, 'label': display_name})
        if symptoms_in_group:
            full_group_name = f"{icon} {group_name}"
            final_groups[full_group_name] = symptoms_in_group
    return final_groups

# ==============================================================================
# MERENDER DATAFRAME MENJADI TABEL HTML KUSTOM
# ==============================================================================
def render_custom_table(df):
    return df.to_html(classes="styled-table", index=False, escape=False)

# ==============================================================================
# SIDEBAR
# ==============================================================================
with st.sidebar:
    st.markdown('<div class="sidebar-brand">☕ COFFIX</div>', unsafe_allow_html=True)
    if "menu_selection" not in st.session_state: st.session_state.menu_selection = "Beranda"
    
    # Biar tidak over-refresh
    def update_selection(): pass
    selected_menu = st.radio("", ["Beranda", "Diagnosis", "Daftar Pengendalian"], key="menu_selection", on_change=update_selection, label_visibility="collapsed")
    
    # Footer Sidebar
    st.markdown("""<div style="margin-top: 350px; text-align: center; padding: 20px; border-top: 1px solid #333;"><p style="color: #888; font-size: 0.85rem; margin-bottom: 5px;">Sistem Pakar Kopi</p><p style="color: #555; font-size: 0.75rem;">© 2026 Coffix</p></div>""", unsafe_allow_html=True)

top_padding = "5rem" if selected_menu == "Beranda" else "2rem"
st.markdown(f"""<style>.block-container {{ padding-top: {top_padding} !important; padding-bottom: 2rem !important; }}</style>""", unsafe_allow_html=True)

# ==============================================================================
# 🏠 HALAMAN: BERANDA
# ==============================================================================
if selected_menu == "Beranda":
    _, col_center, _ = st.columns([1, 6, 1])
    with col_center:
        st.markdown("""<div class="hero-card"><div class="hero-logo">🌱☕</div><div class="hero-title">COFFIX</div><div class="hero-subtitle">Sistem Pakar Tanaman Kopi</div><div class="hero-desc">Aplikasi cerdas untuk mendiagnosis hama dan penyakit pada tanaman kopi Anda.</div></div>""", unsafe_allow_html=True)
        c_spacer1, c_btn, c_spacer2 = st.columns([1, 2, 1])
        with c_btn:
            st.markdown("""<style>div.stButton > button:first-child { background-color: #2F5D50 !important; height: 3.5em; border-radius: 50px; box-shadow: 0 4px 14px 0 rgba(47, 93, 80, 0.39); transition: transform 0.2s ease-in-out; margin-top: 10px; } div.stButton > button:first-child:hover { transform: scale(1.05); background-color: #D4A017 !important; border: none; }</style>""", unsafe_allow_html=True)
            def go_to_diagnosa(): st.session_state.menu_selection = "Diagnosis"
            st.button("MULAI DIAGNOSIS SEKARANG", use_container_width=True, on_click=go_to_diagnosa)

# ==============================================================================
# 🩺 HALAMAN: DIAGNOSIS (DENGAN PERHITUNGAN & RANKING)
# ==============================================================================
elif selected_menu == "Diagnosis":
    st.markdown("<div class='page-title'>Diagnosis Hama & Penyakit</div>", unsafe_allow_html=True)
    st.write("Silakan pilih gejala yang terlihat pada tanaman kopi Anda.")
    
    # ==================================================
    # REVISI PENGUJI 1: TUTORIAL SINGKAT DENGAN DEFINISI 
    # ==================================================
    with st.container(border=True):
        st.markdown("""
            <div style="background-color: #F6FAF7; border-left: 5px solid #2F5D50; padding: 18px; border-radius: 6px; box-shadow: 0 1px 3px rgba(0,0,0,0.05);">
                <h4 style="margin: 0 0 12px 0; color: #1F3D2B; font-weight: 800; font-size: 1.1rem;">💡 Panduan Singkat Penggunaan Aplikasi</h4>
                <ol style="margin: 0; padding-left: 20px; color: #2F5D50; font-size: 0.92rem; line-height: 1.6; text-align: justify;">
                    <li style="margin-bottom: 8px;">Amati kondisi fisik tanaman kopi Anda secara menyeluruh (Daun, Batang, Ranting, Buah, atau Akar).</li>
                    <li style="margin-bottom: 8px;">Centang kotak pada gejala-gejala visual yang <b>sesuai dengan kondisi nyata</b> di lapangan.</li>
                    <li style="margin-bottom: 8px;">
                        Setelah mencentang gejala, tentukan <b>Tingkat Keyakinan Anda</b> dengan mengacu pada definisi berikut:
                        <ul style="margin: 8px 0; padding-left: 20px; color: #4E342E; list-style-type: disc;">
                            <li style="margin-bottom: 5px;"><b>Sangat Yakin (1.0):</b> Kepastian Mutlak <i>(Definite Belief)</i>. Seluruh ciri visual khas gejala terlihat sempurna.</li>
                            <li style="margin-bottom: 5px;"><b>Yakin (0.8):</b> Bukti Kuat <i>(Strong Evidence)</i>. Gejala terlihat jelas dan dominan, namun secara psikologis masih ada keraguan.</li>
                            <li style="margin-bottom: 5px;"><b>Sedang (0.6):</b> Bukti Menengah <i>(Moderate Evidence)</i>. Gejala terlihat kasat mata tapi terbatas .</li>
                            <li style="margin-bottom: 5px;"><b>Tidak Yakin (0.4):</b> Bukti Lemah <i>(Weak Evidence)</i>. Tanda fisik baru berupa indikasi awal yang masih samar di permukaan organ tanaman.</li>
                            <li style="margin-bottom: 5px;"><b>Sangat Tidak Yakin (0.2):</b> Bukti Minimal <i>(Minimal Evidence)</i>. Gejala hampir tidak terlihat, namun terdeteksi sedikit anomali minor pada tanaman kopi.</li>
                        </ul>
                    </li>
                    <li>Klik tombol <b>🔬 ANALISA HASIL DIAGNOSIS</b> di bagian paling bawah untuk melihat peringkat hasil diagnosis dan langkah pencegahan/pengendaliannya.</li>
                </ol>
            </div>
        """, unsafe_allow_html=True)

    # CSS untuk form diagnosis
    st.markdown("""
        <style>
        .streamlit-expanderHeader { background-color: #F6FAF7 !important; color: #1F3D2B !important; border: 1px solid #E6F4EA !important; border-radius: 6px !important; }
        div[data-testid="stSelectbox"] div[data-baseweb="select"] > div { background-color: #4E342E !important; color: #FFFFFF !important; border: 1px solid #3E2723 !important; border-radius: 6px !important; cursor: pointer !important; }
        div[data-testid="stSelectbox"] div[data-baseweb="select"] div[class*="singleValue"] { color: #FFFFFF !important; font-weight: 600 !important; }
        div[data-testid="stSelectbox"] div[data-baseweb="select"] svg { fill: #FFFFFF !important; }
        </style>
    """, unsafe_allow_html=True)

    if not onto:
        st.error("Gagal terhubung ke Knowledge Base (JSON). Pastikan parsing_ontology.py sudah dijalankan.")
    else:
        grouped_symptoms = map_symptoms_to_groups(list_gejala)
        user_selections = {}
        
        for group_name, items in grouped_symptoms.items():
            if items:
                st.markdown(f"""<div style='margin-top: 25px; margin-bottom: 12px; border-bottom: 2px solid #E0E0E0; padding-bottom: 5px;'><span style='font-size: 1.15rem; font-weight: 800; color: #2F5D50;'>{group_name}</span></div>""", unsafe_allow_html=True)
                cols = st.columns(2)
                for j, item in enumerate(items):
                    col = cols[j % 2]
                    with col:
                        unique_checkbox_key = f"diag_{group_name}_{item['id']}"
                        is_checked = st.checkbox(item['label'], key=unique_checkbox_key)
                        
                        # ==========================================================
                        # REVISI PAKAR & PENGUJI 2: DESKRIPSI BAHASA LAPANGAN GEJALA
                        # ==========================================================
                        if item['id'] == "Celah_memanjang_pada_pangkal_batang":
                            st.markdown("<div style='margin-top: -12px; margin-bottom: 10px; margin-left: 28px; font-size: 0.85rem; color: #7F8C8D; font-style: italic; line-height: 1.3;'><b>Celah</b>: Kulit batang kopi di bagian bawah (dekat tanah) terlihat retak, pecah-pecah, merekah, atau terbelah secara vertikal.</div>", unsafe_allow_html=True)
                        # ==========================================================
                        
                        if is_checked:
                            st.markdown("<div style='margin-top: -5px; margin-bottom: 5px; font-weight: 800; color: #4E342E; font-size: 0.95rem;'>Pilih Tingkat Keyakinan Anda :</div>", unsafe_allow_html=True)
                            cf_pilihan = st.selectbox("", list(CF_USER_OPTIONS.keys()), key=f"cf_{group_name}_{item['id']}", label_visibility="collapsed")
                            user_selections[item['id']] = CF_USER_OPTIONS[cf_pilihan]
        
        st.markdown("<div style='margin-top: 40px;'></div>", unsafe_allow_html=True)
        _, c_btn, _ = st.columns([1, 2, 1])
        with c_btn: analyze = st.button("🔬 ANALISA HASIL DIAGNOSIS", use_container_width=True)
        
        if analyze:
            if not user_selections: st.warning("⚠️ Harap pilih minimal satu gejala.")
            else:
                with st.spinner("Menganalisa gejala..."):
                    time.sleep(0.5)
                    hasil = logic.run_diagnosis(onto, user_selections)
                
                st.markdown("<h3 style='color:#1C1C1C; margin-top:30px; margin-bottom:15px;'>📋 Hasil Diagnosis</h3>", unsafe_allow_html=True)
                
                # ==============================================================================
                # 📋 PROSES MERENDER HASIL DIAGNOSIS (DENGAN KONDISI PERINGKAT/RANKING)
                # ==============================================================================
                if not hasil: 
                    st.error("❌ Gejala yang Anda pilih tidak cocok dengan pola penyakit manapun.")
                else:
                    # Looping untuk menampilkan semua hasil diagnosis (Ranking)
                    for i, res in enumerate(hasil):
                        rank = i + 1
                        cf_percentage = round(res['cf_score'] * 100, 2)
                        
                        # Style Header Ranking
                        bg_header = "#5D4037" if rank == 1 else "#8D6E63"
                        border_color = "#D4A017" if rank == 1 else "#BDBDBD"
                        
                        st.markdown(f"""
                            <div style="background-color: {bg_header}; color: white; padding: 20px; border-radius: 12px; text-align: center; margin-bottom: 20px; box-shadow: 0 4px 10px rgba(0,0,0,0.1); border-bottom: 5px solid {border_color};">
                                <div style="font-size: 0.9rem; font-weight: 800; text-transform: uppercase; letter-spacing: 2px; color: #FFECB3;">Peringkat {rank}</div>
                                <h2 style="margin: 5px 0; font-weight: 900; color: white; font-size: 1.8rem; text-transform: uppercase;">{res['penyakit']}</h2>
                                <div style="margin-top: 5px; font-size: 1.1rem; color: #EFEBE9;">Tingkat Keyakinan Certainty Factor: <b style="color: #66BB6A; font-size: 1.4rem;">{cf_percentage}%</b></div>
                            </div>
                        """, unsafe_allow_html=True)

                        # ==========================================================
                        # FUNGSI INTERN: MENAMPILKAN KONTEN REKOMENDASI PENGENDALIAN
                        # ==========================================================
                        def render_rekomendasi_konten(penyakit_name, pengendalian_list):
                            st.markdown(f"""<div style='display:flex; align-items:center; gap:10px; margin-bottom:15px; margin-top:10px;'><span style='font-size:1.3rem;'>🛠️</span><span style='font-weight:800; font-size:1.1rem; color:#4E342E;'>Rekomendasi Penanganan untuk {penyakit_name}</span></div>""", unsafe_allow_html=True)
                            
                            if pengendalian_list:
                                grouped_sols = group_controls_logic(pengendalian_list)
                                for g_name, sols in grouped_sols.items():
                                    if sols:
                                        with st.container(border=True):
                                            st.markdown(f"""<div style='background-color: #4E342E; color: white; padding: 8px 12px; border-radius: 5px; font-weight: bold; margin-bottom: 15px; font-size: 0.9rem; text-transform: uppercase; display: inline-block;'>{g_name}</div>""", unsafe_allow_html=True)
                                            for sol in sols:
                                                with st.container(border=True):
                                                    icon = get_icon_for_method(g_name, sol['nama'])
                                                    st.markdown(f"""<div style='background-color: #EFEBE9; padding: 15px; border-radius: 8px; border-left: 5px solid #8D6E63; margin-bottom: 10px;'><div style='color: #3E2723; font-weight: 700; font-size: 1.05rem; display: flex; align-items: center; gap: 10px; margin-bottom: 8px;'><span style='font-size: 1.2rem;'>{icon}</span> {sol['nama']}</div><div style='font-size: 0.9rem; color: #5D4037; line-height: 1.5; text-align: justify;'>{sol['deskripsi']}</div></div>""", unsafe_allow_html=True)
                                                    langkah_pengendalian = format_steps_html_coklat(sol['langkah'])
                                                    
                                                    # Logika dinamis untuk judul langkah berdasarkan revisi Penguji 2
                                                    judul_dropdown_diag = f"📝 Lihat Langkah Pencegahan: {sol['nama']}" if "Pencegahan" in g_name else f"📝 Lihat Langkah: {sol['nama']}"
                                                    
                                                    with st.expander(judul_dropdown_diag):
                                                        st.markdown(f"""<div style="background-color: #EFEBE9; padding: 15px; border-radius: 6px; margin-top: 10px; margin-bottom: 10px; border-left: 5px solid #5D4037; box-shadow: 0 1px 3px rgba(0,0,0,0.1); color: #4E342E;">{langkah_pengendalian}</div>""", unsafe_allow_html=True)
                            else:
                                st.info(f"Belum ada data penanganan spesifik untuk {penyakit_name}.")

                        # ================================================================
                        # REVISI PENGUJI 1: HANYA PERINGKAT 1 YANG MENAMPILKAN REKOMENDASI
                        # ================================================================
                        if rank == 1:
                            render_rekomendasi_konten(res['penyakit'], res['pengendalian'])
                        
                        # Garis pemisah antar ranking
                        st.markdown("<hr style='margin: 40px 0; border: 0; border-top: 2px dashed #D7CCC8;'>", unsafe_allow_html=True)

# ==============================================================================
# 🛡️ HALAMAN: DAFTAR PENGENDALIAN (SUDAH DIPERBARUI)
# ==============================================================================
elif selected_menu == "Daftar Pengendalian":
    st.markdown("<div class='page-title'>Metode Pengendalian</div>", unsafe_allow_html=True)
    if list_pengendalian_data:
        search_term = st.text_input("", placeholder="🔍 Cari metode pengendalian...")
        grouped_controls = group_controls_logic(list_pengendalian_data)
        for group_name, items in grouped_controls.items():
            filtered_items = [i for i in items if search_term.lower() in i['nama'].lower() or search_term.lower() in i['deskripsi'].lower()]
            if filtered_items:
                st.markdown(f"""<div style="background-color: #EFEBE9; padding: 10px 15px; border-radius: 6px; margin-top: 25px; margin-bottom: 15px; border-left: 5px solid #5D4037; box-shadow: 0 1px 3px rgba(0,0,0,0.1);"><h3 style="margin:0; color: #4E342E; font-size: 1.1rem; font-weight: 700;">{group_name}</h3></div>""", unsafe_allow_html=True)
                cols = st.columns(2)
                for idx, item in enumerate(filtered_items):
                    col = cols[idx % 2]
                    with col:
                        with st.container(border=True):
                            icon = get_icon_for_method(group_name, item['nama'])
                            st.markdown(f"<div class='control-card-title'>{icon} {item['nama']}</div>", unsafe_allow_html=True)
                            st.markdown(f"<div class='control-card-desc'>{item['deskripsi']}</div>", unsafe_allow_html=True)
                            langkah_rapi = format_steps_plain(item['langkah'])
                            
                            # =============================================================================
                            # REVISI PAKAR & PENGUJI 2: "PENGENDALIAN GENETIK" DIGANTI "PENCEGAHAN GENETIK"
                            # =============================================================================
                            judul_dropdown = "📝 Lihat Langkah Pencegahan" if "Pencegahan" in group_name else "📝 Lihat Langkah Pengendalian"
                            
                            with st.expander(judul_dropdown): 
                                st.info(langkah_rapi)
    else: st.info("Data pengendalian tidak ditemukan.")