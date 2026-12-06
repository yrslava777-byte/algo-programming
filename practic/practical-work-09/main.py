import json
import math
import random
from pathlib import Path
from statistics import median
from time import perf_counter_ns


def linear_scan(keys, target):
    for steps, key in enumerate(keys, 1):
        if key == target:
            return steps
    return len(keys)


def average_steps(keys, queries):
    return sum(linear_scan(keys, q) for q in queries) / len(queries)


def time_queries(keys, queries):
    times = []
    for _ in range(31):
        start = perf_counter_ns()
        for query in queries:
            linear_scan(keys, query)
        times.append((perf_counter_ns() - start) / len(queries))
    return median(times)


def main():
    rng = random.Random(19)
    keys = [f'key_{i:02}' for i in range(1, 21)]
    harmonic = sum(1 / i for i in range(1, 21))
    c = 1 / harmonic
    probabilities = [c / i for i in range(1, 21)]
    queries = rng.choices(keys, weights=probabilities, k=1000)
    shuffled = keys.copy()
    rng.shuffle(shuffled)
    ordered_avg = average_steps(keys, queries)
    shuffled_avg = average_steps(shuffled, queries)
    theory = sum(p * i for i, p in enumerate(probabilities, 1))
    random_theory = sum(probabilities[keys.index(key)] * i
                        for i, key in enumerate(shuffled, 1))
    data = dict(c=c, probability_sum=sum(probabilities),
                probabilities=probabilities, shuffled=shuffled,
                ordered_avg=ordered_avg, shuffled_avg=shuffled_avg,
                theory=theory, shuffled_theory=random_theory,
                k=theory / math.log(20),
                ordered_ns=time_queries(keys, queries),
                shuffled_ns=time_queries(shuffled, queries))
    assert len(queries) == 1000 and math.isclose(sum(probabilities), 1)
    assert all(linear_scan(keys, key) == i for i, key in enumerate(keys, 1))
    print('n=20; запросов=1000; seed=19')
    print('Ранг Ключ       1/l       p(l)')
    for i, (key, p) in enumerate(zip(keys, probabilities), 1):
        print(f'{i:4} {key:8} {1/i:.6f}  {p:.6f}')
    print(f'c={c:.9f}; сумма p={sum(probabilities):.12f}')
    print('Перемешанный список:', ', '.join(shuffled))
    print(f'Средние шаги: по частоте {ordered_avg:.3f}; случайно {shuffled_avg:.3f}')
    print(f'Теория: по частоте {theory:.6f}; случайно {random_theory:.6f}')
    print(f'Выигрыш в шагах: {shuffled_avg/ordered_avg:.3f} раза')
    print(f'Время запроса (медиана): {data["ordered_ns"]:.1f} / {data["shuffled_ns"]:.1f} нс')
    print(f'k=t/ln(20)={data["k"]:.6f}')
    Path('results.json').write_text(json.dumps(data, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
