import json
import glob
import os
import argparse
from collections import Counter

parser = argparse.ArgumentParser()
parser.add_argument('--output_file', required=True)
args = parser.parse_args()

OUTPUT_FILE = args.output_file
batch_files = sorted(glob.glob('artifacts/**/batch_*_reclassificado.json', recursive=True))

print('Encontrados {} arquivos de batch'.format(len(batch_files)))

all_filmes = []
for bf in batch_files:
    with open(bf, encoding='utf-8') as f:
        all_filmes.extend(json.load(f))

print('Total filmes: {}'.format(len(all_filmes)))

stats_status = Counter(f['status_novo'] for f in all_filmes)
stats_acao = Counter(f['acao'] for f in all_filmes)
stats_whisper = Counter(f['whisper_lang'] for f in all_filmes)

print('\nDistribuicao status novo:')
for s, c in stats_status.most_common():
    print('  {:12} : {}'.format(s, c))

print('\nAcoes:')
for a, c in stats_acao.most_common():
    print('  {:10} : {}'.format(a, c))

print('\nTop 10 idiomas Whisper:')
for l, c in stats_whisper.most_common(10):
    print('  {:8} : {}'.format(l, c))

with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
    for filme in all_filmes:
        line = '\"{}\" | tipo={} | status={} | audios={} | link={} | url={}'.format(
            filme['titulo'],
            filme['tipo'],
            filme['status_novo'],
            filme['audios_novo'],
            filme['link'],
            filme['url']
        )
        f.write(line + '\n')

print('\nArquivo final gerado: {}'.format(OUTPUT_FILE))

with open('reclassificacao_completa.json', 'w', encoding='utf-8') as f:
    json.dump(all_filmes, f, ensure_ascii=False, indent=2)

summary_path = os.environ.get('GITHUB_STEP_SUMMARY', '')
if summary_path:
    with open(summary_path, 'a') as s:
        s.write('# Reclassificacao Completa Concluida\n\n')
        s.write('- **Total filmes:** {}\n'.format(len(all_filmes)))
        s.write('- **Arquivo final:** {}\n\n'.format(OUTPUT_FILE))
        s.write('## Novos Status\n')
        for st, cnt in stats_status.most_common():
            s.write('- **{}**: {}\n'.format(st, cnt))
        s.write('\n## Acoes\n')
        for ac, cnt in stats_acao.most_common():
            s.write('- **{}**: {}\n'.format(ac, cnt))
        s.write('\n## Top 10 idiomas Whisper\n')
        for lg, cnt in stats_whisper.most_common(10):
            s.write('- **{}**: {}\n'.format(lg, cnt))