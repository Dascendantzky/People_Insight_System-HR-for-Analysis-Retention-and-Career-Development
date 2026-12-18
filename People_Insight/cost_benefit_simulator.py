import json as _json
import math
from pathlib import Path

import joblib
import pandas as pd
from catboost import Pool
from flask import Flask, request, jsonify, render_template_string

MODEL_PATH = Path(__file__).resolve().with_name("attrition_model.joblib")

bundle     = joblib.load(MODEL_PATH)
risk_model = bundle["risk_model"]
FEATURES   = bundle["features"]
LABELS     = bundle["labels"]
CAT_COLS   = bundle.get("cat_cols", [])
CHOICES    = bundle.get("choices", {})


def risk_profile(payload, *, allow_missing_categories=False):
    profile = {}
    for field in FEATURES:
        if field in CAT_COLS:
            raw_value = payload.get(field) if allow_missing_categories else payload[field]
            value = "" if raw_value is None else str(raw_value).strip()
            if value not in CHOICES[field] and not (allow_missing_categories and value == ""):
                raise ValueError(f"Pilihan {LABELS[field]} tidak valid.")
        else:
            value = int(payload[field])
        profile[field] = value
    return profile


def explain_risk(x, *, exclude_fields=()):
    values = risk_model.get_feature_importance(
        Pool(x, cat_features=CAT_COLS), type="ShapValues"
    )[0][:-1]
    ranked = sorted(
        ((field, value) for field, value in zip(FEATURES, values) if field not in exclude_fields),
        key=lambda item: abs(item[1]),
        reverse=True,
    )
    return [
        {"faktor": LABELS[field], "kontribusi": round(float(value), 3),
         "arah": "naik" if value > 0 else "turun" if value < 0 else "netral"}
        for field, value in ranked[:5]
    ]

app = Flask(__name__)

# ============================== KONFIGURASI ===================================

# --- 0. Kurs ---
# Riyal Saudi (SAR) dipatok ke USD pada 3,75 per USD (peg resmi) -> dipakai
# untuk mengonversi benchmark biaya berbasis USD ke SAR.
USD_TO_SAR = 3.75
# Kurs SAR -> IDR HANYA untuk tampilan.
SAR_TO_IDR_RATE = 4800

# --- 1. Bracket gaji bulanan (SAR) ---
SALARY_BRACKETS = {
    0: {"label": "Kurang dari 5.000 SAR",  "low": 0,     "high": 5000},
    1: {"label": "5.000 - 10.000 SAR",     "low": 5000,  "high": 10000},
    2: {"label": "11.000 - 15.000 SAR",    "low": 11000, "high": 15000},
    3: {"label": "16.000 - 20.000 SAR",    "low": 16000, "high": 20000},
    4: {"label": "21.000 - 25.000 SAR",    "low": 21000, "high": 25000},
    5: {"label": "26.000 - 30.000 SAR",    "low": 26000, "high": 30000},
    6: {"label": "31.000 SAR atau lebih",  "low": 31000, "high": None},   # terbuka
}

TOP_BIN_COUNTS = None
OPEN_BRACKET_FALLBACK = 46500
ALPHA_FLOOR = 2.0   

def pareto_alpha_two_point(t1, t2, n_ge_t1, n_ge_t2):
    """Penaksir dua-titik untuk parameter bentuk Pareto:
       alpha = ln(N(>=t1)/N(>=t2)) / ln(t2/t1)"""
    if not (t1 < t2 and n_ge_t1 > n_ge_t2 > 0):
        raise ValueError("TOP_BIN_COUNTS tidak valid: butuh t1<t2 dan n_ge_t1>n_ge_t2>0")
    return math.log(n_ge_t1 / n_ge_t2) / math.log(t2 / t1)

def open_bracket_value():
    if TOP_BIN_COUNTS is None:
        return OPEN_BRACKET_FALLBACK
    alpha = max(pareto_alpha_two_point(**TOP_BIN_COUNTS), ALPHA_FLOOR)
    lower = SALARY_BRACKETS[max(SALARY_BRACKETS)]["low"]
    return lower * alpha / (alpha - 1)          # rata-rata Pareto di atas 'lower'

def salary_midpoint(bracket_id: int) -> float:
    """Midpoint estimator untuk bracket tertutup: (batas_bawah + batas_atas)/2.
       Bracket terbuka: nilai Pareto/fallback di atas."""
    b = SALARY_BRACKETS[bracket_id]
    if b["high"] is None:
        return open_bracket_value()
    return (b["low"] + b["high"]) / 2

# --- 2. Paket tunjangan (dari level 'Allowances' 0-4) ---
ALLOWANCE_PACKAGE = {
    0: {"housing_pct": 0.00, "transport_pct": 0.00,  "desc": "Tidak ada tunjangan tercatat"},
    1: {"housing_pct": 0.25, "transport_pct": 0.10,  "desc": "Paket standar (level 1)"},
    2: {"housing_pct": 0.25, "transport_pct": 0.10,  "desc": "Paket standar (level 2)"},
    3: {"housing_pct": 0.30, "transport_pct": 0.125, "desc": "Di atas standar (level 3)"},
    4: {"housing_pct": 0.35, "transport_pct": 0.15,  "desc": "Paket lengkap (level 4)"},
}

def annual_compensation(monthly_basic: float, allowances_level: int) -> float:
    pkg = ALLOWANCE_PACKAGE[allowances_level]
    return monthly_basic * (1 + pkg["housing_pct"] + pkg["transport_pct"]) * 12

# --- 3. Biaya kehilangan karyawan = pengali x kompensasi tahunan ---
CONSERVATIVE_MULTIPLE = 0.33
HIGH_MULTIPLE = 2.0
TIER_BASE_MULTIPLE = {
    "entry_clerical":        {"multiple": 0.5, "label": "Entry-level / Klerikal"},
    "skilled_professional":  {"multiple": 1.0, "label": "Skilled / Profesional"},
    "technical_supervisory": {"multiple": 1.5, "label": "Teknis / Supervisor"},
    "executive_specialist":  {"multiple": 2.0, "label": "Eksekutif / Sangat Spesialis"},
}

def pick_tier(academic_degree: int, total_experience: int) -> str:
    """academic_degree: 0=Diploma 1=Bachelor 2=Master 3=PhD;
       total_experience: skala fitur model (0=<5th .. 3=16+th).
       PROXY buatan peneliti: dataset tidak punya 'job level'."""
    if academic_degree == 3:
        return "executive_specialist"
    if academic_degree == 2:
        return "technical_supervisory"
    return "skilled_professional" if total_experience >= 2 else "entry_clerical"

# --- 4. Biaya intervensi ---
def _usd(x):
    return round(x * USD_TO_SAR, 2)

INTERVENTION_OPTIONS = {
    "raise_5":     {"label": "Kenaikan gaji 5%",  "kind": "pct", "value": 0.05},
    "raise_10":    {"label": "Kenaikan gaji 10%", "kind": "pct", "value": 0.10},
    "raise_15":    {"label": "Kenaikan gaji 15%", "kind": "pct", "value": 0.15},
    # ATD 2026 State of the Industry (data 2025): ~USD 846 per karyawan.
    "training":    {"label": "Program training (benchmark belanja per karyawan)", "kind": "flat", "value": _usd(846)},
    # EASNA: EAP ~USD 12-40 per karyawan per tahun -> titik tengah USD 26.
    # Ini biaya AKSES program, bukan biaya sesi konseling individual.
    "eap":         {"label": "Akses EAP / layanan konseling (langganan)", "kind": "flat", "value": _usd(26)},
    # Shortlister 2025: rata-rata belanja wellness ~USD 275 per karyawan (2024);
    # rentang pasar USD 150-1.200.
    "wellness":    {"label": "Program wellness", "kind": "flat", "value": _usd(275)},
    # Benchmark pengakuan/apresiasi ~USD 150-350 per karyawan per tahun -> USD 250.
    "recognition": {"label": "Program pengakuan / apresiasi", "kind": "flat", "value": _usd(250)},
    # ASUMSI TANPA RUJUKAN: biaya administrasi kerja hybrid (efek produktivitas tidak dimodelkan).
    "flexwork":    {"label": "Kerja hybrid/fleksibel (biaya asumsi)", "kind": "flat", "value": 500.0},
    "combo":       {"label": "Kombinasi: gaji 5% + kerja fleksibel", "kind": "combo", "value": None},
}

def intervention_cost(key: str, annual_comp: float) -> float:
    o = INTERVENTION_OPTIONS[key]
    if o["kind"] == "pct":
        return round(annual_comp * o["value"], 2)
    if o["kind"] == "flat":
        return float(o["value"])
    return round(annual_comp * 0.05 + INTERVENTION_OPTIONS["flexwork"]["value"], 2)   # combo

# --- 5. Asumsi efektivitas intervensi (penurunan RISIKO RELATIF) ---
EFFECTIVENESS_OPTIONS = [(0.10, "10% (pesimistis)"), (0.25, "25% (moderat)"), (0.50, "50% (optimistis, ~batas Gallup 52%)")]

# ============================== KALKULASI =====================================

def run_cost_benefit(x, academic_degree, salary_bracket, intervention_key, effectiveness):
    return calculate_cost_benefit(
        float(risk_model.predict_proba(x)[0, 1]), int(x["allowances"].iloc[0]),
        int(x["total_experience"].iloc[0]), academic_degree, salary_bracket,
        intervention_key, effectiveness,
    )


def calculate_cost_benefit(prob, allowances_level, experience, academic_degree,
                           salary_bracket, intervention_key, effectiveness):
    monthly_basic = salary_midpoint(salary_bracket)
    annual_comp = annual_compensation(monthly_basic, allowances_level)

    tier_key = pick_tier(academic_degree, experience)
    interv_cost = intervention_cost(intervention_key, annual_comp)

    multiples = [
        ("Konservatif", CONSERVATIVE_MULTIPLE),
        ("Dasar (" + TIER_BASE_MULTIPLE[tier_key]["label"] + ")", TIER_BASE_MULTIPLE[tier_key]["multiple"]),
        ("Tinggi", HIGH_MULTIPLE),
    ]
    scenarios = []
    for name, m in multiples:
        replacement = annual_comp * m                     # biaya jika karyawan ini keluar
        expected_loss = prob * replacement                # kerugian diharapkan tanpa intervensi
        expected_saving = prob * effectiveness * replacement   # penghematan jika risiko turun sebesar 'efektivitas'
        net = expected_saving - interv_cost
        be_abs = interv_cost / replacement                # penurunan probabilitas absolut agar impas
        be_rel = (be_abs / prob) if prob > 0 else float("inf")   # relatif terhadap risiko saat ini
        scenarios.append({
            "skenario": name, "pengali": m,
            "biaya_kehilangan": round(replacement, 2),
            "expected_loss": round(expected_loss, 2),
            "penghematan_diharapkan": round(expected_saving, 2),
            "net_benefit": round(net, 2),
            "impas_poin_persen": round(be_abs * 100, 2),
            "impas_relatif_persen": None if math.isinf(be_rel) else round(be_rel * 100, 1),
        })

    n_pos = sum(1 for s in scenarios if s["net_benefit"] > 0)
    if n_pos == 3:
        verdict, level = "Layak di semua skenario biaya", "go"
    elif n_pos > 0:
        verdict, level = "Sensitif terhadap asumsi biaya — layak hanya di sebagian skenario", "mid"
    else:
        verdict, level = "Belum layak pada asumsi efektivitas ini", "hold"

    return {
        "probabilitas_resign": round(prob, 4),
        "gaji_pokok_bulanan_estimasi": round(monthly_basic, 2),
        "kompensasi_tahunan_estimasi": round(annual_comp, 2),
        "paket_tunjangan": ALLOWANCE_PACKAGE[allowances_level]["desc"],
        "tier": TIER_BASE_MULTIPLE[tier_key]["label"],
        "intervensi_dipilih": INTERVENTION_OPTIONS[intervention_key]["label"],
        "estimasi_biaya_intervensi": interv_cost,
        "efektivitas_asumsi_persen": int(effectiveness * 100),
        "skenario": scenarios,
        "verdict": verdict, "verdict_level": level,
        "kurs_dipakai": SAR_TO_IDR_RATE,
    }

# ============================== ROUTES ========================================

@app.route("/")
def index():
    return render_template_string(HTML)

@app.route("/simulate", methods=["POST"])
def simulate():
    try:
        p = request.get_json(force=True)
        nama = str(p.get("nama", "")).strip()[:60]
        if not nama:
            return jsonify({"error": "Nama karyawan wajib diisi."}), 400
        x = pd.DataFrame([risk_profile(p)], columns=FEATURES)
        academic_degree = int(p["academic_degree"])
        salary_bracket = int(p["salary_bracket"])
        key = str(p["intervention"])
        eff = float(p["effectiveness"])
        if key not in INTERVENTION_OPTIONS:
            return jsonify({"error": "Jenis intervensi tidak dikenal."}), 400
        if eff not in [e for e, _ in EFFECTIVENESS_OPTIONS]:
            return jsonify({"error": "Asumsi efektivitas tidak valid."}), 400
        if salary_bracket not in SALARY_BRACKETS:
            return jsonify({"error": "Bracket gaji tidak valid."}), 400
    except Exception as e:
        return jsonify({"error": f"Input tidak valid: {e}"}), 400
    out = run_cost_benefit(x, academic_degree, salary_bracket, key, eff)
    out["nama"] = nama
    return jsonify(out)

# ============================== UI ============================================

HTML = """
<!doctype html>
<html lang="id">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Cost-Benefit Simulator — Retensi Karyawan</title>
<style>
  :root { --bg:#f4f6fb; --card:#fff; --ink:#1f2937; --muted:#6b7280; --line:#e5e7eb;
          --blue:#2563eb; --red:#dc2626; --green:#16a34a; --amber:#d97706; }
  * { box-sizing:border-box; }
  body { margin:0; font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif; background:var(--bg); color:var(--ink); }
  header { padding:24px 32px 8px; }
  header h1 { margin:0 0 4px; font-size:22px; }
  header p { margin:0; color:var(--muted); font-size:14px; }
  .wrap { display:grid; grid-template-columns:1fr 1.1fr; gap:20px; padding:16px 32px 32px; align-items:start; }
  @media (max-width:980px){ .wrap{ grid-template-columns:1fr; padding:16px; } }
  .card { background:var(--card); border:1px solid var(--line); border-radius:12px; padding:20px; margin-bottom:20px; }
  .card h2 { margin:0 0 14px; font-size:15px; text-transform:uppercase; letter-spacing:.04em; color:var(--muted); }
  .grid { display:grid; grid-template-columns:1fr 1fr; gap:12px 16px; }
  @media (max-width:600px){ .grid{ grid-template-columns:1fr; } }
  label { display:block; font-size:13px; font-weight:600; margin-bottom:4px; }
  select, input[type=text] { width:100%; padding:9px 10px; border:1px solid var(--line); border-radius:8px; font-size:14px; background:#fff; }
  .section { margin-bottom:22px; }
  .actions { display:flex; gap:10px; margin-top:6px; }
  button { padding:11px 18px; border-radius:8px; border:0; font-size:14px; font-weight:600; cursor:pointer; }
  .primary { background:var(--blue); color:#fff; flex:1; }
  .ghost { background:#eef2ff; color:var(--blue); }
  .primary:disabled { opacity:.6; cursor:wait; }
  #empty { color:var(--muted); font-size:14px; padding:30px 0; text-align:center; }
  #result { display:none; }
  .who { font-size:13px; color:var(--muted); }
  .whoname { font-size:20px; font-weight:700; margin-bottom:10px; word-break:break-word; }
  .row { display:flex; justify-content:space-between; gap:12px; padding:8px 0; border-bottom:1px solid var(--line); font-size:13.5px; }
  .row .k { color:var(--muted); }
  .row .v { font-weight:700; text-align:right; }
  small.idr { display:block; font-weight:500; color:var(--muted); font-size:11px; }
  h3 { margin:18px 0 8px; font-size:13px; text-transform:uppercase; letter-spacing:.04em; color:var(--muted); }
  table { width:100%; border-collapse:collapse; font-size:12.5px; }
  th { text-align:left; color:var(--muted); font-weight:600; padding:6px 4px; border-bottom:1px solid var(--line); }
  td { padding:8px 4px; border-bottom:1px solid var(--line); vertical-align:top; }
  .pos { color:var(--green); font-weight:700; } .neg { color:var(--red); font-weight:700; }
  .verdict { margin-top:14px; padding:14px; border-radius:10px; text-align:center; font-weight:700; font-size:15px; }
  .verdict.go { background:#ecfdf5; color:var(--green); border:1px solid #a7f3d0; }
  .verdict.mid { background:#fffbeb; color:var(--amber); border:1px solid #fde68a; }
  .verdict.hold { background:#fef2f2; color:var(--red); border:1px solid #fecaca; }
  .note { margin-top:14px; font-size:12px; color:var(--muted); line-height:1.5; }
  #err { color:var(--red); font-size:13px; margin-top:10px; }
  .riskpill { display:inline-block; padding:3px 10px; border-radius:999px; font-size:12px; font-weight:700; color:#fff; background:var(--amber); margin-left:8px; }
</style>
</head>
<body>
<header>
  <h1>Cost-Benefit Simulator — Retensi Karyawan</h1>
  <p>Alat bantu prioritas: membandingkan penghematan yang diharapkan dari intervensi dengan biayanya, dalam rentang skenario biaya.</p>
</header>
<div class="wrap">
  <div class="card">
    <div class="section"><h2>Identitas</h2>
      <label for="nama">Nama karyawan</label>
      <input type="text" id="nama" maxlength="60" placeholder="Contoh: Budi Santoso" autocomplete="off"></div>
    <div class="section"><h2>A. Data untuk Prediksi Risiko</h2><div class="grid" id="sec-pred"></div></div>
    <div class="section"><h2>B. Data Kompensasi</h2><div class="grid" id="sec-comp"></div></div>
    <div class="section"><h2>C. Skenario Intervensi</h2><div class="grid" id="sec-interv"></div></div>
    <div class="actions">
      <button class="primary" id="btn">Hitung Cost-Benefit</button>
      <button class="ghost" id="reset" type="button">Reset</button>
    </div>
    <div id="err"></div>
  </div>

  <div class="card">
    <h2>Hasil Simulasi</h2>
    <div id="empty">Belum ada hasil. Isi form lalu klik <b>Hitung Cost-Benefit</b>.</div>
    <div id="result">
      <div class="who">Hasil simulasi untuk</div>
      <div class="whoname" id="whoname"></div>
      <div class="row"><span class="k">Skor risiko resign</span><span class="v" id="prob"></span></div>
      <div class="row"><span class="k">Estimasi gaji pokok bulanan</span><span class="v" id="gaji"></span></div>
      <div class="row"><span class="k">Estimasi kompensasi tahunan</span><span class="v" id="komp"></span></div>
      <div class="row"><span class="k">Paket tunjangan</span><span class="v" id="paket"></span></div>
      <div class="row"><span class="k">Tier peran (untuk skenario Dasar)</span><span class="v" id="tier"></span></div>
      <div class="row"><span class="k">Intervensi</span><span class="v" id="interv"></span></div>
      <div class="row"><span class="k">Biaya intervensi</span><span class="v" id="biayaInterv"></span></div>
      <div class="row"><span class="k">Asumsi penurunan risiko relatif</span><span class="v" id="eff"></span></div>

      <h3>Rentang skenario biaya kehilangan</h3>
      <table>
        <thead><tr><th>Skenario</th><th>Biaya kehilangan</th><th>Hemat diharapkan</th><th>Net benefit</th><th>Impas jika risiko turun</th></tr></thead>
        <tbody id="scen"></tbody>
      </table>
      <div class="verdict" id="verdict"></div>
      <div class="note">
        <b>Cara membaca:</b> "Hemat diharapkan" = skor risiko x penurunan risiko yang diasumsikan x biaya kehilangan.
        "Impas" = seberapa besar penurunan risiko (poin persentase, dan relatif terhadap skor saat ini) yang dibutuhkan agar biaya
        intervensi tertutup; kalau angka relatif &gt; 100% berarti intervensi ini tidak mungkin impas meski risiko dihapus total.<br><br>
        <b>Batasan:</b> estimasi arah besaran berbasis benchmark (pengali gaji tahunan: Work Institute, Gallup; midpoint gaji:
        von Hippel et al., 2016; tunjangan: praktik pasar Saudi), bukan hitungan biaya internal perusahaan. Efektivitas intervensi adalah
        asumsi skenario, bukan hasil pengukuran. Skor risiko adalah kemiripan profil dengan karyawan yang pernah resign pada data latih,
        bukan kepastian. Nilai Rupiah = konversi tampilan (kurs referensi, berfluktuasi). Keputusan tetap pertimbangan HR.
      </div>
    </div>
  </div>
</div>

<script>
const PRED_FIELDS = __FEATURE_FIELDS__;
const COMP_FIELDS = [
  {id:"academic_degree", label:"Tingkat pendidikan terakhir", def:1, opts:[[0,"Diploma"],[1,"Bachelor"],[2,"Master"],[3,"PhD"]]},
  {id:"salary_bracket", label:"Rentang gaji bulanan (SAR)", def:1, opts: __SALARY_OPTS__ },
];
const INTERV_FIELDS = [
  {id:"intervention", label:"Jenis intervensi", def:"raise_10", opts: __INTERV_OPTS__ },
  {id:"effectiveness", label:"Asumsi efektivitas (penurunan risiko relatif)", def:"0.25", opts: __EFF_OPTS__ },
];
function build(boxId, list){
  const box = document.getElementById(boxId);
  list.forEach(f => {
    const d = document.createElement("div");
    d.innerHTML = `<label for="${f.id}">${esc(f.label)}</label><select id="${f.id}">` +
      f.opts.map(o => `<option value="${esc(o[0])}" ${String(o[0])===String(f.def)?"selected":""}>${esc(o[1])}</option>`).join("") + `</select>`;
    box.appendChild(d);
  });
}
build("sec-pred", PRED_FIELDS); build("sec-comp", COMP_FIELDS); build("sec-interv", INTERV_FIELDS);
const ALL = [...PRED_FIELDS, ...COMP_FIELDS, ...INTERV_FIELDS];

function esc(s){ return String(s).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c])); }
function sar(n){ return "SAR " + Number(n).toLocaleString("en-US", {maximumFractionDigits:0}); }
function idr(n){ return "Rp " + Number(n).toLocaleString("id-ID", {maximumFractionDigits:0}); }
// SAR = nilai utama; IDR = konversi tampilan (kurs referensi dari server), bukan hitung ulang.
function both(nSar, kurs){ return sar(nSar) + `<small class="idr">${idr(nSar*kurs)}</small>`; }

async function run(){
  const btn = document.getElementById("btn"), err = document.getElementById("err");
  const nama = document.getElementById("nama").value.trim();
  err.textContent = "";
  if(!nama){ err.textContent = "Nama karyawan wajib diisi."; return; }
  btn.disabled = true; btn.textContent = "Menghitung...";
  const payload = {nama}; ALL.forEach(f => payload[f.id] = document.getElementById(f.id).value);
  try {
    const r = await fetch("/simulate", {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify(payload)});
    const d = await r.json();
    if(!r.ok) throw new Error(d.error || "Terjadi kesalahan");
    show(d);
  } catch(e){ err.textContent = e.message; }
  btn.disabled = false; btn.textContent = "Hitung Cost-Benefit";
}
document.getElementById("btn").onclick = run;
document.getElementById("reset").onclick = () => {
  document.getElementById("nama").value = "";
  ALL.forEach(f => document.getElementById(f.id).value = f.def);
  document.getElementById("result").style.display = "none";
  document.getElementById("empty").style.display = "block";
  document.getElementById("err").textContent = "";
};

function show(d){
  const k = d.kurs_dipakai;
  document.getElementById("empty").style.display = "none";
  document.getElementById("result").style.display = "block";
  document.getElementById("whoname").innerHTML = esc(d.nama) +
    `<span class="riskpill">${Math.round(d.probabilitas_resign*100)}% skor risiko</span>`;
  document.getElementById("prob").textContent = (d.probabilitas_resign*100).toFixed(1) + "%";
  document.getElementById("gaji").innerHTML = both(d.gaji_pokok_bulanan_estimasi, k);
  document.getElementById("komp").innerHTML = both(d.kompensasi_tahunan_estimasi, k);
  document.getElementById("paket").textContent = d.paket_tunjangan;
  document.getElementById("tier").textContent = d.tier;
  document.getElementById("interv").textContent = d.intervensi_dipilih;
  document.getElementById("biayaInterv").innerHTML = both(d.estimasi_biaya_intervensi, k);
  document.getElementById("eff").textContent = d.efektivitas_asumsi_persen + "%";
  document.getElementById("scen").innerHTML = d.skenario.map(s => {
    const cls = s.net_benefit >= 0 ? "pos" : "neg", sign = s.net_benefit >= 0 ? "+" : "-";
    const rel = s.impas_relatif_persen === null ? "-" : s.impas_relatif_persen + "% dari skor";
    return `<tr><td><b>${esc(s.skenario)}</b><small class="idr">${s.pengali}x gaji tahunan</small></td>
      <td>${both(s.biaya_kehilangan,k)}</td><td>${both(s.penghematan_diharapkan,k)}</td>
      <td class="${cls}">${sign}${both(Math.abs(s.net_benefit),k)}</td>
      <td>${s.impas_poin_persen} poin<small class="idr">${rel}</small></td></tr>`;
  }).join("");
  const v = document.getElementById("verdict");
  v.textContent = d.verdict; v.className = "verdict " + d.verdict_level;
}
</script>
</body>
</html>
"""

_PRED_FIELD_DEFS = [
    {"id": "total_experience",   "label": "Total pengalaman kerja", "def": 1,
     "opts": [[0, "< 5 tahun"], [1, "5-10 tahun"], [2, "11-15 tahun"], [3, "16+ tahun"]]},
    {"id": "tenure_current_org", "label": "Masa kerja di perusahaan ini", "def": 0,
     "opts": [[0, "< 5 tahun"], [1, "5-10 tahun"], [2, "11+ tahun"]]},
    {"id": "allowances",         "label": "Jumlah tunjangan", "def": 1,
     "opts": [[0, "0"], [1, "1"], [2, "2"], [3, "3"], [4, "4"]]},
    {"id": "training_3y",        "label": "Training 3 tahun terakhir", "def": 1,
     "opts": [[0, "Tidak ada"], [1, "1-3 program"], [2, "4-6 program"], [3, "7+ program"]]},
    {"id": "job_opportunities",  "label": "Merasa ada peluang kerja lain", "def": 0, "opts": [[0, "Tidak"], [1, "Ya"]]},
    {"id": "job_satisfaction",   "label": "Kepuasan kerja", "def": 1,
     "opts": [[0, "Tidak puas"], [1, "Puas"], [2, "Sangat puas"]]},
    {"id": "emotional_commitment", "label": "Komitmen emosional", "def": 1,
     "opts": [[0, "Rendah"], [1, "Sedang"], [2, "Tinggi"]]},
    {"id": "job_engagement",     "label": "Job engagement", "def": 1,
     "opts": [[0, "Sulit"], [1, "Sedang"], [2, "Mudah"]]},
    {"id": "work_life_balance",  "label": "Work-life balance", "def": 1,
     "opts": [[0, "Sulit"], [1, "Sedang"], [2, "Mudah"]]},
    {"id": "job_stability",      "label": "Job stability", "def": 1, "opts": [[0, "Tidak"], [1, "Ya"]]},
    {"id": "deserved_promotion", "label": "Promosi yang pantas", "def": 0, "opts": [[0, "Tidak"], [1, "Ya"]]},
    {"id": "job_support",        "label": "Dukungan kerja", "def": 1,
     "opts": [[0, "Rendah"], [1, "Sedang"], [2, "Tinggi"]]},
    {"id": "reward_satisfaction", "label": "Kepuasan gaji & reward", "def": 0, "opts": [[0, "Tidak"], [1, "Ya"]]},
]

_PRED_FIELD_DEFS.extend(
    {"id": field, "label": LABELS[field], "def": "",
     "opts": [["", "Pilih " + LABELS[field]]] + [[value, value] for value in CHOICES[field]]}
    for field in CAT_COLS
)

HTML = (HTML
        .replace("__FEATURE_FIELDS__", _json.dumps(_PRED_FIELD_DEFS).replace("<", "\\u003c"))
        .replace("__SALARY_OPTS__", _json.dumps([[k, v["label"]] for k, v in SALARY_BRACKETS.items()]))
        .replace("__INTERV_OPTS__", _json.dumps([[k, v["label"]] for k, v in INTERVENTION_OPTIONS.items()]))
        .replace("__EFF_OPTS__", _json.dumps([[str(e), l] for e, l in EFFECTIVENESS_OPTIONS])))

if __name__ == "__main__":
    app.run(debug=True, port=5001)
