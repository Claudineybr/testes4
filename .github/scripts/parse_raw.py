import json
import re
import os
import sys
import argparse

parser = argparse.ArgumentParser()
parser.add_argument('--raw_file', required=True)
parser.add_argument('--batch_size', required=True, type=int)
args = parser.parse_args()

RAW_FILE = args.raw_file
BATCH_SIZE = args.batch_size

if not os.path.exists(RAW_FILE):
    print('::error::Arquivo {} nao encontrado'.format(RAW_FILE))
    sys.exit(1)

with open(RAW_FILE, 'r', encoding='utf-8') as f:
    content = f.read()

# Parse: cada linha = "Título (Ano) | tipo=filme | status=X | audios=Y | link=... | url=..."
pattern = re.compile(
    r'^"([^"]+?\s\(\d{4}\))"\s*\|\s*tipo=([^\|]+)\s*\|\s*status=([^\|]+)\s*\|\s*audios=([^\|]+)\s*\|\s*link=([^\|]+)\s*\|\s*url=(https?://\S+)',
    re.MULTILINE
)

matches = pattern.findall(content)
print('Total filmes parseados: {}'.format(len(matches)))

filmes = []
for titulo, tipo, status, audios, link, url in matches:
    filmes.append({
        "titulo": titulo.strip(),
        "tipo": tipo.strip(),
        "status_atual": status.strip(),
        "audios_atual": audios.strip(),
        "link": link.strip(),
        "url": url.strip()
    })

# Divide em batches
chunks = [filmes[i:i+BATCH_SIZE] for i in range(0, len(filmes), BATCH_SIZE)]
indices = list(range(len(chunks)))

with open(os.environ['GITHUB_OUTPUT'], 'a') as f:
    f.write('indices={}\n'.format(json.dumps(indices)))
    f.write('chunks={}\n'.format(json.dumps(chunks)))
    f.write('total={}\n'.format(len(filmes)))
    f.write('batches_count={}\n'.format(len(chunks)))

print('OK {} filmes -> {} batches de {}'.format(len(filmes), len(chunks), BATCH_SIZE))