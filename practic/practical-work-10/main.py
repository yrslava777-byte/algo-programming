import json
import random
from enum import Enum, auto
from pathlib import Path


class CellState(Enum):
    EMPTY = auto()
    OCCUPIED = auto()
    DELETED = auto()


class HashEntry:
    def __init__(self):
        self.key = None
        self.value = None
        self.state = CellState.EMPTY


class LinearProbingHashTable:
    def __init__(self, capacity, step=1):
        self.capacity = capacity
        self.step = step
        self.table = [HashEntry() for _ in range(capacity)]
        self.size = 0

    @property
    def load_factor(self):
        return self.size / self.capacity

    def _addr(self, key, attempt):
        return (key % self.capacity + self.step * attempt) % self.capacity

    def insert(self, key, value):
        first_deleted = None
        for i in range(self.capacity):
            index = self._addr(key, i)
            cell = self.table[index]
            if cell.state == CellState.OCCUPIED and cell.key == key:
                cell.value = value
                return True
            if cell.state == CellState.DELETED and first_deleted is None:
                first_deleted = index
            if cell.state == CellState.EMPTY:
                index = first_deleted if first_deleted is not None else index
                self.table[index].key = key
                self.table[index].value = value
                self.table[index].state = CellState.OCCUPIED
                self.size += 1
                return True
        if first_deleted is not None:
            cell = self.table[first_deleted]
            cell.key, cell.value, cell.state = key, value, CellState.OCCUPIED
            self.size += 1
            return True
        return False

    def search(self, key):
        for i in range(self.capacity):
            cell = self.table[self._addr(key, i)]
            if cell.state == CellState.EMPTY:
                return None
            if cell.state == CellState.OCCUPIED and cell.key == key:
                return cell.value
        return None

    def delete(self, key):
        for i in range(self.capacity):
            cell = self.table[self._addr(key, i)]
            if cell.state == CellState.EMPTY:
                return False
            if cell.state == CellState.OCCUPIED and cell.key == key:
                cell.state = CellState.DELETED
                self.size -= 1
                return True
        return False

    def stats_probes(self, keys):
        return sum(self._probes(k) for k in keys) / len(keys) if keys else 0

    def _probes(self, key):
        for i in range(self.capacity):
            cell = self.table[self._addr(key, i)]
            if cell.state == CellState.EMPTY:
                return i + 1
            if cell.state == CellState.OCCUPIED and cell.key == key:
                return i + 1
        return self.capacity

    def distribution(self):
        hits = [0] * self.capacity
        for entry in self.table:
            if entry.state != CellState.OCCUPIED:
                continue
            for i in range(self.capacity):
                addr = self._addr(entry.key, i)
                hits[addr] += 1
                if self.table[addr].key == entry.key:
                    break
        return hits


def experiment(capacity, keys):
    ht = LinearProbingHashTable(capacity)
    rows = []
    for n in range(5, 86, 5):
        for key in keys[n-5:n]:
            assert ht.insert(key, f'val_{key}')
        rows.append([n, ht.load_factor, ht.stats_probes(keys[:n])])
    assert all(ht.search(k) == f'val_{k}' for k in keys)
    hits = ht.distribution()
    avg = sum(hits) / capacity
    stats = dict(min=min(hits), max=max(hits), avg=avg,
                 variance=sum((x - avg)**2 for x in hits) / capacity)
    return rows, stats


def main():
    rng = random.Random(19)
    keys = rng.sample(range(10001), 85)
    results = {}
    for capacity in [97, 128]:
        rows, stats = experiment(capacity, keys)
        results[str(capacity)] = dict(rows=rows, stats=stats)
        print(f'capacity={capacity}; step=1; seed=19')
        print('Ключей  load_factor  Среднее число проб')
        for n, load, probes in rows:
            print(f'{n:6}  {load:.6f}     {probes:.6f}')
        print('Нагрузка:', ', '.join(f'{k}={v:.6f}' for k, v in stats.items()))
    similar = []
    for capacity, count in [(97, 68), (128, 90)]:
        ht = LinearProbingHashTable(capacity)
        for key in keys[:min(count, len(keys))]:
            ht.insert(key, key)
        if count > len(keys):
            extra = random.Random(20).sample(range(10001, 20001), count-len(keys))
            for key in extra:
                ht.insert(key, key)
        own = [c.key for c in ht.table if c.state == CellState.OCCUPIED]
        similar.append([capacity, count, ht.load_factor, ht.stats_probes(own)])
    results['similar_load'] = similar
    ht = LinearProbingHashTable(5)
    ht.insert(1, 'a')
    ht.insert(6, 'b')
    assert ht.delete(1) and ht.search(6) == 'b'
    ht.insert(6, 'updated')
    assert ht.size == 1 and ht.search(6) == 'updated'
    print('Проверки поиска, удаления и обновления ключей: OK')
    print('При близком заполнении:', similar)
    Path('results.json').write_text(json.dumps(results, indent=2))


if __name__ == '__main__':
    main()
