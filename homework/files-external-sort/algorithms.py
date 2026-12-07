import bisect
import heapq
import itertools
from contextlib import ExitStack
from pathlib import Path


class Counter:
    def __init__(self):
        self.opens = 0
        self.reads = 0
        self.writes = 0

    def open(self, path, mode='r'):
        self.opens += 1
        return open(path, mode, encoding='utf-8')


def write_numbers(path, values):
    with open(path, 'w', encoding='utf-8') as f:
        f.writelines(f'{x}\n' for x in values)


def read_numbers(path):
    with open(path, encoding='utf-8') as f:
        return [int(line) for line in f]


def build_sparse_index(path, block_size=100):
    index = []
    with open(path, 'rb') as f:
        number = 0
        while True:
            offset = f.tell()
            line = f.readline()
            if not line:
                break
            if number % block_size == 0:
                index.append((int(line), offset))
            number += 1
    return index


def isam_lookup(path, index, block_size, value):
    i = bisect.bisect_right(index, (value, float('inf'))) - 1
    if i < 0:
        return None
    with open(path, 'rb') as f:
        f.seek(index[i][1])
        for line in itertools.islice(f, block_size):
            if int(line) == value:
                return value
    return None


def merge_sorted_files(left, right, destination):
    comparisons = 0
    with open(left) as a, open(right) as b, open(destination, 'w') as out:
        x, y = a.readline(), b.readline()
        while x and y:
            comparisons += 1
            if int(x) <= int(y):
                out.write(x)
                x = a.readline()
            else:
                out.write(y)
                y = b.readline()
        out.write(x or y)
        out.writelines(a if not y else b)
    return comparisons


def merge_pair(a, b, out, left_size, right_size):
    left = itertools.islice(a, left_size)
    right = itertools.islice(b, right_size)
    out.writelines(heapq.merge(left, right, key=int))


def simple_merge_sort(src, dst, verbose=False):
    counter = Counter()
    with counter.open(src) as f:
        n = sum(1 for _ in f)
    a_path, b_path = str(dst) + '.a', str(dst) + '.b'
    current, width, phases = src, 1, 0
    while width < n:
        with counter.open(current) as f, counter.open(a_path, 'w') as a, counter.open(b_path, 'w') as b:
            for i, line in enumerate(f):
                side = i < n // 2 if n & (n - 1) == 0 else (i // width) % 2 == 0
                (a if side else b).write(line)
        if verbose:
            print('f1:', read_numbers(a_path))
            print('f2:', read_numbers(b_path))
        with counter.open(a_path) as a, counter.open(b_path) as b, counter.open(dst, 'w') as out:
            for start in range(0, n, 2 * width):
                merge_pair(a, b, out, width, width)
        current, width, phases = dst, width * 2, phases + 1
        if verbose:
            print(f'Проход {phases}:', read_numbers(dst))
    if n <= 1:
        Path(dst).write_bytes(Path(src).read_bytes())
    for path in (a_path, b_path):
        Path(path).unlink(missing_ok=True)
    return phases, counter.opens


def one_phase_merge_sort(src, dst):
    counter = Counter()
    with counter.open(src) as f:
        n = sum(1 for _ in f)
    paths = [str(dst) + f'.{i}' for i in range(4)]
    a_path, b_path, c_path, d_path = paths
    with counter.open(src) as f, counter.open(a_path, 'w') as a, counter.open(b_path, 'w') as b:
        for i, line in enumerate(f):
            (a if i % 2 == 0 else b).write(line)
    width, phases = 1, 0
    while width < n:
        with counter.open(a_path) as a, counter.open(b_path) as b, counter.open(c_path, 'w') as c, counter.open(d_path, 'w') as d:
            for i, start in enumerate(range(0, n, 2 * width)):
                merge_pair(a, b, c if i % 2 == 0 else d, width, width)
        a_path, b_path, c_path, d_path = c_path, d_path, a_path, b_path
        width, phases = width * 2, phases + 1
    Path(a_path).replace(dst)
    for path in paths:
        Path(path).unlink(missing_ok=True)
    return phases, counter.opens


def natural_merge_sort(src, dst):
    current = src
    a_path, b_path = str(dst) + '.a', str(dst) + '.b'
    passes, first_runs = 0, None
    while True:
        lengths = [[], []]
        with open(current) as f, open(a_path, 'w') as a, open(b_path, 'w') as b:
            prev, side, length = None, 0, 0
            for line in f:
                value = int(line)
                if prev is not None and value < prev:
                    lengths[side].append(length)
                    side, length = 1 - side, 0
                (a if side == 0 else b).write(line)
                prev, length = value, length + 1
            if length:
                lengths[side].append(length)
        runs = sum(map(len, lengths))
        if first_runs is None:
            first_runs = runs
        if runs <= 1:
            if current != dst:
                Path(a_path).replace(dst)
            break
        with open(a_path) as a, open(b_path) as b, open(dst, 'w') as out:
            for left, right in itertools.zip_longest(*lengths, fillvalue=0):
                merge_pair(a, b, out, left, right)
        current, passes = dst, passes + 1
    for path in (a_path, b_path):
        Path(path).unlink(missing_ok=True)
    return first_runs, passes


def replacement_selection_runs(sequence, memory_size):
    sequence = iter(sequence)
    heap = [(0, x) for x in itertools.islice(sequence, memory_size)]
    heapq.heapify(heap)
    current, run_id = [], 0
    while heap:
        rid, value = heapq.heappop(heap)
        if rid != run_id:
            yield current
            current, run_id = [], rid
        current.append(value)
        new = next(sequence, None)
        if new is not None:
            heapq.heappush(heap, (rid if new >= value else rid + 1, new))
    if current:
        yield current


def external_experiment(src, directory, memory, k, replacement=False):
    directory.mkdir(exist_ok=True)
    counter, paths = Counter(), []
    with counter.open(src) as f:
        def numbers():
            for line in f:
                counter.reads += 1
                yield int(line)
        values = numbers()
        def chunks():
            while chunk := list(itertools.islice(values, memory)):
                yield sorted(chunk)
        runs = replacement_selection_runs(values, memory) if replacement else chunks()
        for i, run in enumerate(runs):
            path = directory / f'run-{i}.txt'
            with counter.open(path, 'w') as out:
                for value in run:
                    out.write(f'{value}\n')
                    counter.writes += 1
            paths.append(path)
    initial, levels = len(paths), 0
    while len(paths) > 1:
        merged = []
        for group_no, start in enumerate(range(0, len(paths), k)):
            group = paths[start:start + k]
            output = directory / f'level-{levels}-{group_no}.txt'
            with ExitStack() as stack:
                handles = [stack.enter_context(counter.open(p)) for p in group]
                out = stack.enter_context(counter.open(output, 'w'))
                def counted(handle):
                    for line in handle:
                        counter.reads += 1
                        yield int(line)
                for value in heapq.merge(*(counted(h) for h in handles)):
                    out.write(f'{value}\n')
                    counter.writes += 1
            for path in group:
                path.unlink()
            merged.append(output)
        paths, levels = merged, levels + 1
    return paths[0], {'runs': initial, 'levels': levels, 'reads': counter.reads,
                     'writes': counter.writes, 'transfers': counter.reads + counter.writes}
