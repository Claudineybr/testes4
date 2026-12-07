import csv
import glob
import os
from collections import Counter

import argparse
parser = argparse.ArgumentParser()
parser.add_argument('--output_file', required=True)
args = parser.parse_args()

OUTPUT_FILE = args.output_file
batch_files = sorted(glob.glob('artifacts/**/result_*.csv', recursive=True))

print('Encontrados {} arquivos de batch'.format(len(batch_files)))

total_rows = 0
with open(OUTPUT_FILE, 'w', newline='', encoding='utf-8') as out:
    writer = csv.writer(out)
    writer.writerow(['titulo', 'url', 'whisper_lang'])
    for bf in batch_files:
        with open(bf, encoding='utf-8') as inp:
            reader = csv.reader(inp)
            next(reader)  # skip header
            for row in reader:
                writer.writerow(row)
                total_rows += 1

print('Merge final: {} linhas em {}'.format(total_rows, OUTPUT_FILE))

# Stats finais
langs = Counter()
with open(OUTPUT_FILE, encoding='utf-8') as f:
    reader = csv.DictReader(f)
    for row in reader:
        langs[row['whisper_lang']] += 1

print('\nDistribuicao final:')
for lang, count in langs.most_common():
    print('  {:8} : {}'.format(lang, count))

pt_count = langs.get('pt', 0) + langs.get('por', 0)
print('\nPortugues (pt/por): {}'.format(pt_count))

# GITHUB_STEP_SUMMARY
summary_path = os.environ.get('GITHUB_STEP_SUMMARY', '')
if summary_path:
    with open(summary_path, 'a') as s:
        s.write('# Whisper Detection Concluido\n\n')
        s.write('- **Total videos:** {}\n'.format(total_rows))
        s.write('- **Arquivo final:** {}\n\n'.format(OUTPUT_FILE))
        s.write('## Distribuicao de idiomas\n')
        for lang, cnt in langs.most_common():
            s.write('- **{}**: {}\n'.format(lang, cnt))
