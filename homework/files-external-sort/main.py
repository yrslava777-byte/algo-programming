import json
import random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from algorithms import (
    write_numbers, read_numbers, build_sparse_index, isam_lookup,
    merge_sorted_files, simple_merge_sort, one_phase_merge_sort,
    natural_merge_sort, replacement_selection_runs, external_experiment,
)

BASE = Path(__file__).parent
DATA = BASE / 'data'
DATA.mkdir(exist_ok=True)
rng = random.Random(20261207)
results = {}


def heading(number, title):
    print(f'\nЗадача {number}. {title}', flush=True)


def almost_sorted(n, generator):
    values = list(range(n))
    for _ in range(n // 10):
        a, b = generator.sample(range(n), 2)
        values[a], values[b] = values[b], values[a]
    return values


heading(1, 'Прямой доступ')
path = DATA / 'records.bin'
with open(path, 'wb') as f:
    for number in range(1, 50_001):
        f.write(str(number).encode().ljust(200, b' '))
offset = (12_345 - 1) * 200
with open(path, 'rb') as f:
    f.seek(offset)
    position = f.tell()
    record = int(f.read(200).strip())
assert position == 2_468_800 and record == 12_345
results['1'] = {'offset': position, 'address': 1_000_000 + position, 'record': record}
print(results['1'], flush=True)

heading(2, 'Индексно-последовательный файл')
path = DATA / 'indexed.txt'
write_numbers(path, range(0, 200_000, 2))
index = build_sparse_index(path)
queries = rng.sample(range(250_000), 1000)
correct = 0
for value in queries:
    found = isam_lookup(path, index, 100, value)
    with open(path) as f:
        full = next((int(line) for line in f if int(line) == value), None)
    assert found == full
    correct += 1
results['2'] = {'index_entries': len(index), 'matching_queries': correct}
print(results['2'], flush=True)

heading(3, 'Слияние двух файлов')
counts = []
for _ in range(100):
    a = sorted(rng.randrange(1_000_000) for _ in range(1000))
    b = sorted(rng.randrange(1_000_000) for _ in range(1000))
    write_numbers(DATA / 'left.txt', a)
    write_numbers(DATA / 'right.txt', b)
    count = merge_sorted_files(DATA / 'left.txt', DATA / 'right.txt', DATA / 'merged.txt')
    assert read_numbers(DATA / 'merged.txt') == sorted(a + b)
    assert count <= 1999
    counts.append(count)
results['3'] = {'tests': 100, 'min': min(counts), 'max': max(counts),
                'mean': sum(counts) / 100, 'upper_bound': 1999}
print(results['3'], flush=True)

heading(4, 'Трассировка двухфазного слияния')
values = [33, 11, 44, 55, 22, 31, 43, 56]
write_numbers(DATA / 'trace.txt', values)
phases, opens = simple_merge_sort(DATA / 'trace.txt', DATA / 'trace-sorted.txt', verbose=True)
assert read_numbers(DATA / 'trace-sorted.txt') == sorted(values)
results['4'] = {'merge_passes': phases, 'phases': 2 * phases, 'opens': opens}
print(results['4'], flush=True)

heading(5, 'Однофазное и двухфазное слияние')
values = [rng.randrange(1_000_000) for _ in range(100_000)]
write_numbers(DATA / 'random-100k.txt', values)
expected = sorted(values)
rows = {}
for name, function in [('two_phase', simple_merge_sort), ('one_phase', one_phase_merge_sort)]:
    destination = DATA / f'{name}.txt'
    passes, opens = function(DATA / 'random-100k.txt', destination)
    assert read_numbers(destination) == expected
    rows[name] = {'merge_passes': passes, 'file_opens': opens}
results['5'] = rows
print(rows, flush=True)

heading(6, 'Естественное слияние: по 1 000 000 чисел')
rows = {}
for name in ['random', 'sorted', 'almost_sorted']:
    n = 1_000_000
    if name == 'random':
        values = [rng.randrange(10 * n) for _ in range(n)]
    elif name == 'sorted':
        values = list(range(n))
    else:
        values = almost_sorted(n, rng)
    src, dst = DATA / f'natural-{name}.txt', DATA / f'natural-{name}-sorted.txt'
    write_numbers(src, values)
    runs, passes = natural_merge_sort(src, dst)
    assert read_numbers(dst) == sorted(values)
    rows[name] = {'runs': runs, 'mean_run_length': n / runs, 'merge_passes': passes}
    print(name, rows[name], flush=True)
results['6'] = rows

heading(7, 'Замещающий отбор: 10 запусков, n=100000, M=1000')
rows = {}
for name in ['random', 'almost_sorted']:
    lengths, run_counts, full_lengths = [], [], []
    for _ in range(10):
        values = ([rng.randrange(1_000_000) for _ in range(100_000)]
                  if name == 'random' else almost_sorted(100_000, rng))
        runs = list(replacement_selection_runs(values, 1000))
        assert sum(map(len, runs)) == len(values)
        assert all(run == sorted(run) for run in runs)
        assert sorted(x for run in runs for x in run) == sorted(values)
        lengths.extend(map(len, runs))
        full_lengths.extend(len(run) for run in runs[1:-1])
        run_counts.append(len(runs))
    rows[name] = {'run_counts': run_counts, 'mean_length': sum(lengths) / len(lengths),
                  'interior_mean_length': sum(full_lengths) / len(full_lengths)}
    print(name, rows[name], flush=True)
results['7'] = rows

heading(8, 'Сравнение трёх схем: n=100000, M=1000, B=10')
rows = {}
for name, k, replacement in [('a', 2, False), ('b', 100, False), ('c', 100, True)]:
    destination, stats = external_experiment(DATA / 'random-100k.txt', DATA / name, 1000, k, replacement)
    assert read_numbers(destination) == expected
    rows[name] = stats
    print(name, stats, flush=True)
results['8'] = rows
image = Image.new('RGB', (1100, 650), 'white')
draw = ImageDraw.Draw(image)
font = ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf', 25)
draw.text((50, 25), 'Передачи записей: n=100000, M=1000, B=10', font=font, fill='black')
maximum = max(row['transfers'] for row in rows.values())
for i, (name, row) in enumerate(rows.items()):
    x, bottom = 150 + 300 * i, 550
    top = bottom - int(430 * row['transfers'] / maximum)
    draw.rectangle((x, top, x + 150, bottom), fill=['#5579a3', '#44948c', '#9c70a5'][i])
    draw.text((x, top - 35), str(row['transfers']), font=font, fill='black')
    draw.text((x, 575), f'Схема ({name})', font=font, fill='black')
image.save(BASE / 'transfers.png')
(BASE / 'results.json').write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding='utf-8')
print('\nВсе проверки пройдены.', flush=True)
