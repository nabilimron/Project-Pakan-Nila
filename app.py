from flask import Flask, render_template, request
from fuzzy_logic import hitung_dosis_fuzzy

app = Flask(__name__)

DEFAULT_INPUT = {
    'suhu': 28,
    'ph': 7.2,
    'kekeruhan': 15,
    'bobot': 150,
}

BATAS_PARAMETER = {
    'suhu': ('Suhu Air', 20.0, 35.0, '°C'),
    'ph': ('pH Air', 4.0, 10.0, ''),
    'kekeruhan': ('Kekeruhan', 0.0, 100.0, 'NTU'),
    'bobot': ('Bobot Ikan', 10.0, 500.0, 'gram'),
}


def _format_angka(val):
    return int(val) if float(val).is_integer() else round(val, 1)


def validasi_dan_parsing(form_data):
    """Memvalidasi 4 masukan form dan mengonversinya menjadi tipe data numerik."""
    nilai_valid = DEFAULT_INPUT.copy()
    errors = []

    for key, (label, min_val, max_val, satuan) in BATAS_PARAMETER.items():
        raw = form_data.get(key, '').strip()
        if not raw:
            errors.append(f"{label} tidak boleh kosong.")
            continue
        try:
            val = float(raw)
        except ValueError:
            errors.append(f"{label} harus berupa angka yang valid.")
            continue

        if val < min_val or val > max_val:
            satuan_str = f" {satuan}" if satuan else ""
            errors.append(f"{label} harus berada dalam rentang {min_val} hingga {max_val}{satuan_str}.")
        else:
            nilai_valid[key] = _format_angka(val)

    return nilai_valid, errors


def hitung_takaran_gram(bobot_gram, persen_dosis):
    """
    Menerjemahkan persentase dosis fuzzy menjadi takaran gram nyata
    berdasarkan bobot ikan dan Feeding Rate (FR) standar SNI 7550:2009.
    """
    if bobot_gram < 50:
        fr = 0.05
        fase = "Benih"
    elif bobot_gram <= 150:
        fr = 0.04
        fase = "Gelondongan"
    else:
        fr = 0.03
        fase = "Pembesaran"

    maks_per_ekor = bobot_gram * fr
    gram_per_ekor = round(maks_per_ekor * (persen_dosis / 100.0), 2)
    gram_100_ekor = round(gram_per_ekor * 100)
    kg_1000_ekor = round((gram_per_ekor * 1000) / 1000.0, 2)

    return {
        'fase': fase,
        'fr_persen': int(fr * 100),
        'maks_per_ekor': round(maks_per_ekor, 2),
        'gram_per_ekor': gram_per_ekor,
        'gram_100_ekor': gram_100_ekor,
        'kg_1000_ekor': kg_1000_ekor,
    }


@app.route('/')
def beranda():
    return render_template('beranda.html', active_page='beranda')


@app.route('/sistem', methods=['GET', 'POST'])
def sistem():
    errors = []
    if request.method == 'POST':
        input_data, errors = validasi_dan_parsing(request.form)
    else:
        input_data = DEFAULT_INPUT.copy()

    hasil = hitung_dosis_fuzzy(
        input_data['suhu'],
        input_data['ph'],
        input_data['kekeruhan'],
        input_data['bobot']
    )
    hasil['takaran'] = hitung_takaran_gram(input_data['bobot'], hasil['dosis'])

    return render_template(
        'sistem.html',
        active_page='sistem',
        input_data=input_data,
        hasil=hasil,
        errors=errors
    )


@app.route('/tentang')
def tentang():
    return render_template('tentang.html', active_page='tentang')


if __name__ == '__main__':
    app.run(debug=True, port=5001)