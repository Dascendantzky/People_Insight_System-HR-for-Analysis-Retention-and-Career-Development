# People Insights · Kelompok 3

People Insights menyatukan prediksi risiko resign, simulasi biaya retensi, dan rekomendasi jalur karier.

## File utama

| Berkas | Kegunaan |
| --- | --- |
| `people_insights_app.py` | Aplikasi utama Flask. Menyatukan tiga fitur, memproses profil karyawan, dan meneruskan hasil prediksi ke simulator. |
| `cost_benefit_simulator.py` | Memuat CatBoost, menghitung kontribusi SHAP, serta menghitung biaya dan manfaat retensi pada tiga skenario. |
| `attrition_model.joblib` | Model CatBoost terlatih dan konfigurasi fitur yang diperlukan untuk prediksi. |
| `PindahKarir.html` | Halaman karier dengan JavaScript dan data rekomendasi tertanam. |
| `beranda.html`, `panduan.html`, dan `static/` | Beranda, panduan penggunaan, serta aset tampilan aplikasi. |
| `requirements.txt` | Dependensi aplikasi Python. |
| `vercel-deploy/prepare.sh`, `Dockerfile`, dan `.dockerignore` | Persiapan paket Vercel dan konfigurasi kontainer. |

## Menjalankan aplikasi

Buka terminal di folder ini. Gunakan Python 3.12.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python people_insights_app.py
```

Di Windows PowerShell, buat lingkungan virtual dengan `py -3.12 -m venv .venv` dan aktifkan dengan `.\.venv\Scripts\Activate.ps1`. Lanjutkan dengan dua perintah `python` di atas.

Untuk menjalankan salinan ini di dalam folder proyek yang sudah punya lingkungan virtual, gunakan `../.venv/bin/python people_insights_app.py` dari folder paket.

Buka [People Insights lokal](http://127.0.0.1:5002/). Isi profil di halaman Prediksi Risiko Resign, lalu gunakan tombol **Lanjut ke Cost Benefit Simulator** di tab yang sama. Untuk mencoba Jalur Karier, pilih pekerjaan asal di halaman rekomendasi.

## Notebook analisis

- `notebooks/Train.ipynb` memuat pembersihan data atrisi, EDA, pelatihan, evaluasi, dan ekspor model.
- `notebooks/fitur_&_eda_cost_benefit_simulator.ipynb` memuat EDA variabel biaya dan contoh perhitungan retensi.
- `notebooks/mvp_jaccard_cosine.ipynb` memuat pengolahan JobHop v2 dan ESCO, pemeringkatan, dan evaluasi rekomendasi.
- `analysis/audit_jobhop.py` memeriksa irisan pasangan transisi di data latih dan data uji. Untuk ekspor di folder ini, gunakan argumen `--demo PindahKarir.html`.

Aplikasi web memakai model terlatih dan data rekomendasi yang sudah disertakan. Untuk menjalankan ulang notebook atau audit, siapkan dataset sumber dan sesuaikan path data pada notebook atau argumen perintah.

## Persiapan Vercel

Jalankan `sh vercel-deploy/prepare.sh` dari folder ini. Perintah tersebut menyiapkan paket aplikasi dan mencetak lokasi folder hasilnya.
