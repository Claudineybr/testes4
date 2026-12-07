import subprocess
import json
import os
import csv
import sys
from pathlib import Path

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

# Parse arguments
import argparse
parser = argparse.ArgumentParser()
parser.add_argument('--batch_file', required=True)
parser.add_argument('--output_csv', required=True)
parser.add_argument('--sample_sec', required=True, type=int)
parser.add_argument('--whisper_model', required=True)
parser.add_argument('--seek_percent', required=True, type=float)
parser.add_argument('--dl_timeout', required=True, type=int)
args = parser.parse_args()

BATCH_FILE = args.batch_file
OUTPUT_CSV = args.output_csv
SAMPLE_SEC = args.sample_sec
WHISPER_MODEL = args.whisper_model
SEEK_PERCENT = args.seek_percent
DL_TIMEOUT = args.dl_timeout

# Load batch
with open(BATCH_FILE) as f:
    lines = [l.strip() for l in f if l.strip()]

print('Batch: {}, Videos: {}'.format(BATCH_FILE, len(lines)))

Path('tmp').mkdir(exist_ok=True)

with open(OUTPUT_CSV, 'w', newline='', encoding='utf-8') as out:
    writer = csv.writer(out)
    writer.writerow(['titulo', 'url', 'whisper_lang'])
    
    for i, line in enumerate(lines):
        if '|' in line:
            titulo, url = [x.strip() for x in line.split('|', 1)]
        else:
            titulo, url = 'item_{}'.format(i), line
            
        print('[{}] {} (url: {})'.format(i+1, titulo[:70], url))
        
        # Get duration
        dur = get_duration(url)
        if dur and dur > 120:
            start = dur * SEEK_PERCENT
            print('  Duracao: {:.0f}s -> seek {:.0f}s'.format(dur, start))
        else:
            start = 0
            print('  Duracao curta/desconhecida -> inicio')
            
        # Download sample
        wav = 'tmp/sample_{}.wav'.format(i)
        lang = 'dl_fail'
        if download_sample(url, wav, start, SAMPLE_SEC, DL_TIMEOUT):
            lang = whisper_lang(wav, WHISPER_MODEL)
            try:
                os.remove(wav)
            except:
                pass
        elif start > 0:
            print('  Fallback: tentando do inicio...')
            if download_sample(url, wav, 0, SAMPLE_SEC, DL_TIMEOUT):
                lang = whisper_lang(wav, WHISPER_MODEL)
                try:
                    os.remove(wav)
                except:
                    pass
                    
        writer.writerow([titulo, url, lang])
        out.flush()
        print('  -> {}'.format(lang))

print('Batch {} concluido: {}'.format(BATCH_FILE, OUTPUT_CSV))