import json
import os
import sys
import argparse

parser = argparse.ArgumentParser()
parser.add_argument('--links_file', required=True)
parser.add_argument('--batch_size', required=True, type=int)
parser.add_argument('--start_index', required=True, type=int)
args = parser.parse_args()

LINKS_FILE = args.links_file
BATCH_SIZE = args.batch_size
START_INDEX = args.start_index

if not os.path.exists(LINKS_FILE):
    print('Arquivo {} nao encontrado'.format(LINKS_FILE))
    print('Disponiveis:', os.listdir('.'))
    sys.exit(1)

with open(LINKS_FILE, 'r', encoding='utf-8') as f:
    lines = [l.strip() for l in f if l.strip() and not l.startswith('#')]

lines = lines[START_INDEX:]
chunks = [lines[i:i+BATCH_SIZE] for i in range(0, len(lines), BATCH_SIZE)]

indices = list(range(len(chunks)))

with open(os.environ['GITHUB_OUTPUT'], 'a') as f:
    f.write('indices={}\n'.format(json.dumps(indices)))
    f.write('chunks={}\n'.format(json.dumps(chunks)))
    f.write('total={}\n'.format(len(lines)))
    f.write('batches_count={}\n'.format(len(chunks)))

print('OK {} videos -> {} batches de {}'.format(len(lines), len(chunks), BATCH_SIZE))