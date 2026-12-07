import json
import os
import subprocess
import sys
from pathlib import Path

BATCH_IDX = int(os.environ.get('BATCH_IDX', '0'))
BATCH_FILE = 'batch_{}.json'.format(BATCH_IDX)
OUT_FILE = 'batch_{}_reclassificado.json'.format(BATCH_IDX)
SAMPLE_SEC = int(os.environ.get('SAMPLE_SEC', '60'))
WHISPER_MODEL = os.environ.get('WHISPER_MODEL', 'base')
DL_TIMEOUT = int(os.environ.get('DL_TIMEOUT', '180'))
SEEK_PERCENT = float(os.environ.get('SEEK_PERCENT', '0.5'))

LANG_MAP = {
    'pt': ('pt', 'por'), 'por': ('pt', 'por'),
    'en': ('original', 'eng'), 'eng': ('original', 'eng'),
    'es': ('original', 'spa'), 'spa': ('original', 'spa'),
    'fr': ('original', 'fre'), 'fre': ('original', 'fre'), 'fra': ('original', 'fre'),
    'ja': ('original', 'jpn'), 'jpn': ('original', 'jpn'),
    'ko': ('original', 'kor'), 'kor': ('original', 'kor'),
    'it': ('original', 'ita'), 'ita': ('original', 'ita'),
    'de': ('original', 'ger'), 'ger': ('original', 'ger'), 'deu': ('original', 'ger'),
    'zh': ('original', 'chi'), 'chi': ('original', 'chi'), 'zho': ('original', 'chi'),
    'ru': ('original', 'rus'), 'rus': ('original', 'rus'),
    'nl': ('original', 'dut'), 'dut': ('original', 'dut'),
    'pl': ('original', 'pol'), 'pol': ('original', 'pol'),
    'tr': ('original', 'tur'), 'tur': ('original', 'tur'),
    'ar': ('original', 'ara'), 'ara': ('original', 'ara'),
    'sv': ('original', 'swe'), 'swe': ('original', 'swe'),
    'da': ('original', 'dan'), 'dan': ('original', 'dan'),
    'fi': ('original', 'fin'), 'fin': ('original', 'fin'),
    'no': ('original', 'nor'), 'nor': ('original', 'nor'),
    'he': ('original', 'heb'), 'heb': ('original', 'heb'),
    'th': ('original', 'tha'), 'tha': ('original', 'tha'),
    'vi': ('original', 'vie'), 'vie': ('original', 'vie'),
}

def get_duration(url):
    cmd = ['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'json', url]
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        return float(json.loads(out.stdout)['format']['duration'])
    except:
        return None

def download_sample(url, out_path, start_sec, duration=60, timeout=180):
    cmd = ['ffmpeg', '-v', 'error', '-y', '-ss', str(start_sec), '-t', str(duration), '-i', url,
           '-vn', '-acodec', 'pcm_s16le', '-ar', '16000', '-ac', '1', out_path]
    try:
        subprocess.run(cmd, check=True, timeout=timeout)
        return True
    except subprocess.TimeoutExpired:
        print('  [TIMEOUT {}s]'.format(timeout))
        return False
    except Exception as e:
        print('  [ERRO download] {}'.format(e))
        return False

def whisper_lang(wav_path, model_name):
    import whisper
    model = whisper.load_model(model_name)
    result = model.transcribe(wav_path, language=None, task='transcribe', fp16=False)
    return result.get('language', 'und')

# Carrega o batch
with open(BATCH_FILE, 'r', encoding='utf-8') as f:
    filmes = json.load(f)

print('Batch {}: {} filmes | Modelo: {} | Amostra: {}s @ {}%'.format(BATCH_IDX, len(filmes), WHISPER_MODEL, SAMPLE_SEC, int(SEEK_PERCENT*100)))

Path('tmp').mkdir(exist_ok=True)

reclassificados = []
stats = {'pt': 0, 'original': 0, 'indefinido': 0, 'erro': 0}

for i, filme in enumerate(filmes):
    titulo = filme['titulo']
    url = filme['url']
    status_antigo = filme['status_atual']
    audios_antigo = filme['audios_atual']

    print('[{}] {} (status: {}, audios: {})'.format(i+1, titulo[:60], status_antigo, audios_antigo))

    # 1. Pega duracao
    dur = get_duration(url)
    if dur and dur > 120:
        start = dur * SEEK_PERCENT
        print('  Duracao: {:.0f}s -> seek {:.0f}s'.format(dur, start))
    else:
        start = 0
        print('  Duracao curta/desconhecida ({}) -> inicio'.format(dur))

    # 2. Baixa amostra
    wav = 'tmp/sample_{}.wav'.format(i)
    whisper_lang_code = 'dl_fail'
    if download_sample(url, wav, start, SAMPLE_SEC, DL_TIMEOUT):
        whisper_lang_code = whisper_lang(wav, WHISPER_MODEL)
        try:
            os.remove(wav)
        except:
            pass
    elif start > 0:
        print('  Fallback: tentando do inicio...')
        if download_sample(url, wav, 0, SAMPLE_SEC, DL_TIMEOUT):
            whisper_lang_code = whisper_lang(wav, WHISPER_MODEL)
            try:
                os.remove(wav)
            except:
                pass

    # 3. Determina novo status
    lang_lower = whisper_lang_code.lower()
    if lang_lower in LANG_MAP:
        status_novo, audios_novo = LANG_MAP[lang_lower]
    elif lang_lower in ('dl_fail', 'err', 'und', ''):
        status_novo, audios_novo = 'erro', 'und'
    else:
        status_novo, audios_novo = 'indefinido', 'und'

    stats[status_novo] = stats.get(status_novo, 0) + 1

    reclassificados.append({
        **filme,
        'status_novo': status_novo,
        'audios_novo': audios_novo,
        'whisper_lang': whisper_lang_code,
        'acao': 'alterado' if (status_novo != status_antigo or audios_novo != audios_antigo) else 'mantido'
    })

    print('  -> Whisper: {} | Novo: {} / {}'.format(whisper_lang_code, status_novo, audios_novo))

# Salva o batch reclassificado
with open(OUT_FILE, 'w', encoding='utf-8') as f:
    json.dump(reclassificados, f, ensure_ascii=False, indent=2)

print('Batch {} concluido: {}'.format(BATCH_IDX, OUT_FILE))
print('Stats: {}'.format(stats))