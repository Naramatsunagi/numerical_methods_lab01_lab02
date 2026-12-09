from decimal import Decimal, localcontext
from math import ceil, copysign, isfinite, sqrt, ulp
import matplotlib.pyplot as plt


class Evaluator:
    def __init__(self, f):
        self.f = f
        self.cache = {}
        self.count = 0

    def value(self, x):
        if x not in self.cache:
            self.cache[x] = self.f(x)
            self.count += 1
        return self.cache[x]


def check_parameters(a, b, eps, budget):
    if not (isfinite(a) and isfinite(b) and a <= b and isfinite(b - a)):
        raise ValueError("Неверные границы отрезка")
    if eps is not None and (not isfinite(eps) or eps <= 0):
        raise ValueError("Точность должна быть положительной")
    if budget is not None and (not isinstance(budget, int) or budget < 3):
        raise ValueError("Бюджет должен быть целым числом не меньше трёх")
    if eps is None and budget is None:
        raise ValueError("Укажи точность или бюджет")


def start_search(f, a, b):
    evaluator = Evaluator(f)
    evaluator.value(a)
    evaluator.value(b)
    return evaluator


def step_record(a, b, c, d, fc, fd, next_a, next_b, step):
    return {"a": a, "b": b, "c": c, "d": d, "fc": fc, "fd": fd,
            "next_a": next_a, "next_b": next_b, "step": step}


def finish_search(evaluator, a, b, history, reason, nodes=None):
    x = a + (b - a) / 2
    return {"x": x, "fx": evaluator.value(x), "a": a, "b": b,
            "iterations": len(history), "nf": evaluator.count,
            "reason": reason, "history": history, "nodes": nodes}


def fits_budget(evaluator, budget, *points):
    if budget is None:
        return True
    new_values = sum(x not in evaluator.cache for x in set(points))
    return evaluator.count + new_values <= budget - 1


def grid_nodes(a, b, intervals):
    return [a + (b - a) * (i / intervals) for i in range(intervals)] + [b]


def grid_limit_result(nodes):
    return {"x": None, "fx": None, "a": None, "b": None, "iterations": 0,
            "nf": 0, "reason": "превышен лимит", "history": [], "nodes": nodes}


def grid_search(f, a, b, eps=None, budget=None):
    check_parameters(a, b, eps, budget)
    if a == b:
        evaluator = start_search(f, a, b)
        reason = "точность" if eps is not None else "бюджет"
        return finish_search(evaluator, a, b, [], reason, 1)

    if eps is None:
        intervals = budget - 2
    else:
        intervals = ceil((b - a) / eps)
        if budget is not None:
            intervals = min(intervals, budget - 2)
    nodes = intervals + 1
    if nodes + 1 > 100000:
        return grid_limit_result(nodes)

    points = grid_nodes(a, b, intervals)
    if eps is not None and intervals >= 2:
        # При равенстве шага и eps проверяем длину с учётом округления.
        width = max(points[i + 2] - points[i] for i in range(intervals - 1))
        if width > 2 * eps and (budget is None or nodes + 1 < budget):
            intervals += 1
            nodes = intervals + 1
            if nodes + 1 > 100000:
                return grid_limit_result(nodes)
            points = grid_nodes(a, b, intervals)

    evaluator = start_search(f, a, b)
    if any(left >= right for left, right in zip(points, points[1:])):
        return finish_search(evaluator, a, b, [], "округление", nodes)
    history = []
    best = 0
    best_value = evaluator.value(a)
    for i, x in enumerate(points):
        value = evaluator.value(x)
        if value < best_value:
            best = i
            best_value = value
        history.append(step_record(a, b, x, None, value, None, a, b, "узел сетки"))

    next_a = points[max(0, best - 1)]
    next_b = points[min(intervals, best + 1)]
    history[-1]["next_a"] = next_a
    history[-1]["next_b"] = next_b
    if eps is not None and next_b - next_a <= 2 * eps:
        reason = "точность"
    elif budget is not None:
        reason = "бюджет"
    else:
        reason = "округление"
    return finish_search(evaluator, next_a, next_b, history, reason, nodes)


def dichotomy(f, a, b, eps=None, budget=None, delta=None):
    check_parameters(a, b, eps, budget)
    if delta is None:
        delta = eps / 10 if eps is not None else 1e-8
    if not isfinite(delta) or delta <= 0:
        raise ValueError("Смещение должно быть положительным")

    evaluator = start_search(f, a, b)
    history = []
    while True:
        if eps is not None and b - a <= 2 * eps:
            reason = "точность"
            break
        middle = a + (b - a) / 2
        c, d = middle - delta, middle + delta
        if not a < c < d < b:
            reason = "округление"
            break
        if not fits_budget(evaluator, budget, c, d):
            reason = "бюджет"
            break

        fc, fd = evaluator.value(c), evaluator.value(d)
        next_a, next_b = (a, d) if fc <= fd else (c, b)
        history.append(step_record(a, b, c, d, fc, fd, next_a, next_b, "дихотомия"))
        a, b = next_a, next_b

    return finish_search(evaluator, a, b, history, reason)


def golden_section(f, a, b, eps=None, budget=None):
    check_parameters(a, b, eps, budget)
    evaluator = start_search(f, a, b)
    history = []
    ratio = (sqrt(5) - 1) / 2
    c, d = b - ratio * (b - a), a + ratio * (b - a)

    while True:
        if eps is not None and b - a <= 2 * eps:
            reason = "точность"
            break
        if not a < c < d < b:
            reason = "округление"
            break
        if not fits_budget(evaluator, budget, c, d):
            reason = "бюджет"
            break

        fc, fd = evaluator.value(c), evaluator.value(d)
        if fc <= fd:
            history.append(step_record(a, b, c, d, fc, fd, a, d, "золотое сечение"))
            b, d = d, c
            c = b - ratio * (b - a)
        else:
            history.append(step_record(a, b, c, d, fc, fd, c, b, "золотое сечение"))
            a, c = c, d
            d = a + ratio * (b - a)

    return finish_search(evaluator, a, b, history, reason)


def fibonacci_search(f, a, b, eps=None, budget=None):
    check_parameters(a, b, eps, budget)
    evaluator = start_search(f, a, b)
    history = []
    if eps is not None and b - a <= 2 * eps:
        return finish_search(evaluator, a, b, history, "точность")

    # При F[n] последний шаг оставляет не более 1.01 * (b - a) / F[n].
    fib = [0, 1, 1, 2]
    if eps is None:
        while len(fib) <= budget - 2:
            fib.append(fib[-1] + fib[-2])
    else:
        while 1.01 * ((b - a) / fib[-1]) > 2 * eps:
            if budget is not None and len(fib) > budget - 2:
                break
            fib.append(fib[-1] + fib[-2])
    m = len(fib) - 1
    c = a + (b - a) * (fib[m - 2] / fib[m])
    d = a + (b - a) * (fib[m - 1] / fib[m])
    known = c
    reason = "бюджет" if budget is not None else "округление"

    while m >= 3:
        if eps is not None and b - a <= 2 * eps:
            reason = "точность"
            break

        step = "Фибоначчи"
        if m == 3:
            # При F[1] = F[2] две расчётные пробы совпадают.
            c, d = known, known + (b - a) / 200
            step = "последний шаг Фибоначчи"
        if not a < c < d < b:
            reason = "округление"
            break
        if not fits_budget(evaluator, budget, c, d):
            reason = "бюджет"
            break

        fc, fd = evaluator.value(c), evaluator.value(d)
        if fc <= fd:
            history.append(step_record(a, b, c, d, fc, fd, a, d, step))
            b, d = d, c
            known = d
            m -= 1
            if m > 3:
                c = a + (b - a) * (fib[m - 2] / fib[m])
        else:
            history.append(step_record(a, b, c, d, fc, fd, c, b, step))
            a, c = c, d
            known = c
            m -= 1
            if m > 3:
                d = a + (b - a) * (fib[m - 1] / fib[m])

    if eps is not None and b - a <= 2 * eps:
        reason = "точность"
    return finish_search(evaluator, a, b, history, reason)


def parabolic_shift(x, fx, w, fw, v, fv):
    tw = w - x
    tv = v - x
    if tw == 0 or tv == 0 or tw == tv:
        return None

    dw = (fw - fx) / tw
    dv = (fv - fx) / tv
    alpha = (dw - dv) / (tw - tv)
    if not isfinite(alpha) or alpha <= 0:
        return None

    beta = dw - alpha * tw
    shift = -(beta / alpha) / 2
    if isfinite(shift):
        return shift
    return None


def brent_search(f, a, b, eps):
    check_parameters(a, b, eps, None)
    evaluator = Evaluator(f)
    fa = evaluator.value(a)
    fb = evaluator.value(b)
    history = []
    if b - a <= 2 * eps:
        return finish_search(evaluator, a, b, history, "точность")

    golden_ratio = (3 - sqrt(5)) / 2
    x = a + golden_ratio * (b - a)
    if not a < x < b:
        return finish_search(evaluator, a, b, history, "округление")
    fx = evaluator.value(x)
    w, fw = a, fa
    v, fv = b, fb
    previous_step = b - a

    while b - a > 2 * eps:
        middle = a + (b - a) / 2
        tolerance = max(eps / 4, ulp(max(abs(a), abs(b))))
        shift = parabolic_shift(x, fx, w, fw, v, fv)
        if shift is not None and abs(shift) < tolerance:
            shift = copysign(tolerance, middle - x)

        trial = x if shift is None else x + shift
        step = "парабола"
        if (shift is None or abs(shift) > max(previous_step / 2, tolerance)
                or not a + tolerance <= trial <= b - tolerance):
            step = "золотое сечение"
            end = b if x <= middle else a
            trial = x + golden_ratio * (end - x)

        if not a < trial < b or trial == x:
            return finish_search(evaluator, a, b, history, "округление")
        previous_step = abs(trial - x)
        ftrial = evaluator.value(trial)

        if x < trial:
            c, d = x, trial
            fc, fd = fx, ftrial
        else:
            c, d = trial, x
            fc, fd = ftrial, fx

        next_a, next_b = a, b
        if fc <= fd:
            next_b = d
            best = c
        else:
            next_a = c
            best = d
        history.append({"a": a, "b": b, "c": c, "d": d, "fc": fc, "fd": fd,
                        "next_a": next_a, "next_b": next_b, "step": step})
        a, b = next_a, next_b

        if best == trial:
            v, fv = w, fw
            w, fw = x, fx
            x, fx = trial, ftrial
        elif ftrial <= fw:
            v, fv = w, fw
            w, fw = trial, ftrial
        elif ftrial <= fv:
            v, fv = trial, ftrial

    return finish_search(evaluator, a, b, history, "точность")


C = 0.37
R = 0.4
ACCURACIES = (1e-2, 1e-4, 1e-6)
BUDGETS = (10, 20, 40)

METHOD_NAMES = {
    'grid': 'Сетка',
    'dichotomy': 'Дихотомия',
    'golden': 'Золотое сечение',
    'fibonacci': 'Фибоначчи',
    'brent': 'Брент',
}
METHOD_MARKERS = {
    'grid': 'o',
    'dichotomy': 's',
    'golden': '^',
    'fibonacci': 'D',
    'brent': 'v',
}


def f0(x):
    return 1


def f1(x):
    return x


def f2(x):
    return -x


def f3(x):
    return (x - C) ** 2


def f4(x):
    return abs(x - C)


def f5(x):
    return (x - C) ** 4


def f6(x):
    return max(abs(x - C) - R, 0) ** 2


def boundary(x):
    return (x - 2) ** 2


def g(x):
    return min((x - 1.2) ** 2, (x + 0.8) ** 2 + 0.15)


FUNCTIONS = {
    'f0': (f0, 1, -2, 2),
    'f1': (f1, -2, -2, -2),
    'f2': (f2, -2, 2, 2),
    'f3': (f3, 0, C, C),
    'f4': (f4, 0, C, C),
    'f5': (f5, 0, C, C),
    'f6': (f6, 0, C - R, C + R),
    'boundary': (boundary, 0, 2, 2),
    'g': (g, 0, 1.2, 1.2),
}


def calculation(name, method, eps=None, budget=None, left=-2, right=2, function=None):
    original, minimum, x_left, x_right = FUNCTIONS[name]
    search = {
        'grid': grid_search,
        'dichotomy': dichotomy,
        'golden': golden_section,
        'fibonacci': fibonacci_search,
        'brent': brent_search,
    }
    if function is None:
        function = original
    if budget is None:
        result = search[method](function, left, right, eps=eps)
    else:
        result = search[method](function, left, right, budget=budget)
    x = result['x']
    length = ex = ef = None
    if x is not None:
        length = result['b'] - result['a']
        ex = max(x_left - x, x - x_right, 0)
        ef = original(x) - minimum
    result.update(function=name, method=method, eps=eps, budget=budget, left=left, right=right,
                  length=length, ex=ex, ef=ef)
    return result


def loss_step(row):
    for k, step in enumerate(row['history'], 1):
        if step['a'] <= 1.2 <= step['b'] and not step['next_a'] <= 1.2 <= step['next_b']:
            return dict(step, k=k)
    return None


def comparison(c, d):
    if c < d:
        return '<'
    if c > d:
        return '>'
    return '='


def check_comparisons(row):
    power = 2 if row['function'] == 'f3' else 4
    first_comparison = first_branch = None
    with localcontext() as context:
        context.prec = 80
        center = Decimal('0.37')
        for k, step in enumerate(row['history'], 1):
            c, d = Decimal.from_float(step['c']), Decimal.from_float(step['d'])
            value_c, value_d = (c - center) ** power, (d - center) ** power
            exact = comparison(value_c, value_d)
            actual = comparison(step['fc'], step['fd'])
            if exact == actual:
                continue
            difference = dict(step, k=k, exact_order=exact, scaled_order=actual,
                              plain_fc=str(value_c), plain_fd=str(value_d))
            if first_comparison is None:
                first_comparison = difference
            if (exact == '>') != (actual == '>'):
                first_branch = difference
                break
    return first_comparison, first_branch


def run_experiments():
    methods = ('grid', 'dichotomy', 'golden', 'fibonacci')
    names = ('f1', 'f2', 'f3', 'f4', 'f5', 'f6')
    length_runs = [calculation('f3', method, eps=1e-6) for method in methods[1:]]
    accuracy = [calculation(name, method, eps=eps)
                for name in names for eps in ACCURACIES for method in methods]
    extra = [calculation(name, method, eps=1e-4)
             for name in ('f0', 'boundary') for method in methods]
    budgets = [calculation(name, method, budget=limit)
               for name in ('f3', 'f6') for limit in BUDGETS for method in methods]

    multimodal = []
    for left in (-2, 0.5):
        for method in methods:
            row = calculation('g', method, eps=1e-4, left=left)
            row['first_loss'] = None if method == 'grid' else loss_step(row)
            multimodal.append(row)

    scaled = []
    for name in ('f3', 'f5'):
        original = FUNCTIONS[name][0]
        for scale in (1e-12, 1, 1e12):
            for shift in (0, 1e16):
                def transformed(x):
                    return scale * original(x) + shift

                row = calculation(name, 'golden', eps=1e-6, function=transformed)
                first_comparison, first_branch = check_comparisons(row)
                row.update(scale=scale, shift=shift, first_comparison=first_comparison,
                           first_branch=first_branch)
                scaled.append(row)

    brent = [calculation(name, method, eps=eps)
             for name in ('f3', 'f4', 'f5') for eps in (1e-4, 1e-6)
             for method in ('golden', 'brent')]
    return dict(length_runs=length_runs, accuracy=accuracy, extra=extra, budgets=budgets,
                multimodal=multimodal, scaled=scaled, brent=brent)


def interval_lengths(row):
    lengths = [row['right'] - row['left']]
    for step in row['history']:
        lengths.append(step['next_b'] - step['next_a'])
    return lengths


def length_figures(rows):
    length_figure, length_axis = plt.subplots(figsize=(7, 4))
    ratio_figure, ratio_axis = plt.subplots(figsize=(7, 4))
    for row in rows:
        name = METHOD_NAMES[row['method']]
        marker = METHOD_MARKERS[row['method']]
        lengths = interval_lengths(row)
        ratios = [after / before for before, after in zip(lengths, lengths[1:])]
        length_axis.semilogy(range(len(lengths)), lengths, marker=marker, markersize=3, label=name)
        ratio_axis.plot(range(len(ratios)), ratios, marker=marker, markersize=3, label=name)
    length_axis.set(xlabel='Итерация k', ylabel='Длина Lₖ')
    ratio_axis.set(xlabel='Итерация k', ylabel='Отношение Lₖ₊₁ / Lₖ')
    for fig, axis in ((length_figure, length_axis), (ratio_figure, ratio_axis)):
        axis.grid(alpha=0.25)
        axis.legend()
        fig.tight_layout()
    return length_figure, ratio_figure


def accuracy_figure(rows):
    fig, axes = plt.subplots(2, 3, figsize=(9.2, 5.5), sharex=True, sharey=True)
    for name, axis in zip(('f1', 'f2', 'f3', 'f4', 'f5', 'f6'), axes.flat):
        for method in ('grid', 'dichotomy', 'golden', 'fibonacci'):
            series = [row for row in rows if row['method'] == method and
                      row['function'] == name and row['x'] is not None]
            axis.loglog([row['eps'] for row in series], [row['nf'] for row in series],
                        marker=METHOD_MARKERS[method], label=METHOD_NAMES[method])
        for row in rows:
            if row['function'] == name and row['x'] is None:
                axis.scatter(row['eps'], row['nodes'], marker='x', color='black', s=45,
                             label='Лимит сетки (расчёт узлов)')
        axis.set_title(name)
        axis.grid(alpha=0.25)
    axes[0, 0].invert_xaxis()
    for axis in axes[:, 0]:
        axis.set_ylabel('Вычисления $N_f$')
    for axis in axes[1, :]:
        axis.set_xlabel('Точность εₓ')
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc='upper center', ncol=3, fontsize=9)
    fig.tight_layout(rect=(0, 0, 1, 0.89))
    return fig


def budget_figure(rows):
    fig, axes = plt.subplots(2, 3, figsize=(9.2, 5.5))
    for row_id, name in enumerate(('f3', 'f6')):
        for col_id, (key, label) in enumerate((('length', 'Длина L'), ('ex', 'Ошибка Eₓ'),
                                               ('ef', 'Ошибка $E_f$'))):
            axis = axes[row_id, col_id]
            values = [row[key] for row in rows if row['function'] == name and row[key] > 0]
            if key == 'length':
                axis.set_yscale('log')
            elif values:
                axis.set_yscale('symlog', linthresh=min(values))
                axis.yaxis.get_major_locator().set_params(numticks=6)
            for method in ('grid', 'dichotomy', 'golden', 'fibonacci'):
                series = [row for row in rows if row['function'] == name and row['method'] == method]
                axis.plot([row['nf'] for row in series], [row[key] for row in series],
                          marker=METHOD_MARKERS[method], label=METHOD_NAMES[method])
            if key != 'length' and values:
                ticks = axis.get_yticks()
                if 0 in ticks:
                    axis.set_yticks([tick for tick in ticks if tick == 0 or tick >= 5 * min(values)])
            axis.set_title(f'{name}. {label}')
            axis.set_xlabel('Вычисления $N_f$')
            axis.grid(alpha=0.25)
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc='upper center', ncol=4, fontsize=9)
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    return fig


def g_figure():
    fig, axes = plt.subplots(1, 2, figsize=(8.5, 3.6))
    for left, axis in zip((-2, 0.5), axes):
        x_mas = [left + (2 - left) * i / 600 for i in range(601)]
        axis.plot(x_mas, [g(x) for x in x_mas], label='g(x)')
        axis.plot(1.2, g(1.2), marker='o', label='Глобальный минимум')
        if left == -2:
            axis.plot(-0.8, g(-0.8), marker='o', label='Локальный минимум')
        axis.set(title=f'[{left}, 2]', xlabel='x', ylabel='g(x)')
        axis.grid(alpha=0.25)
        axis.legend(fontsize=8)
    fig.tight_layout()
    return fig


def history_figure(rows):
    fig, axes = plt.subplots(2, 3, figsize=(9.2, 5.5))
    sequential = [row for row in rows if row['method'] != 'grid']
    for row, axis in zip(sequential, axes.flat):
        history = row['history']
        indices = range(len(history) + 1)
        bounds_a = [row['left']] + [step['next_a'] for step in history]
        bounds_b = [row['right']] + [step['next_b'] for step in history]
        axis.step(indices, bounds_a, where='post', label='Левая граница')
        axis.step(indices, bounds_b, where='post', label='Правая граница')
        axis.axhline(1.2, color='black', linestyle=':', label='Глобальный минимум')
        if row['first_loss'] is not None:
            axis.axvline(row['first_loss']['k'], color='crimson', linestyle='--',
                         label='Исключение минимума')
        axis.set(title=f"{METHOD_NAMES[row['method']]} [{row['left']}, 2]",
                 xlabel='Итерация k')
        axis.grid(alpha=0.25)
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc='upper center', ncol=4, fontsize=9)
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    return fig


def make_figures(data):
    length, ratio = length_figures(data['length_runs'])
    return dict(length=length, ratio=ratio, accuracy=accuracy_figure(data['accuracy']),
                budget=budget_figure(data['budgets']), g=g_figure(),
                g_history=history_figure(data['multimodal']))


def short_number(value):
    return '—' if value is None else f'{value:.8g}'


def print_results(rows):
    print(f"{'f':<9} {'Метод':<15} {'Условие':>11} {'Nf':>8} {'L':>12} "
          f"{'x':>12} {'Ex':>12} {'Ef':>12}  Остановка")
    for row in rows:
        request = f"N={row['budget']}" if row['budget'] else f"ε={row['eps']:.0e}"
        print(f"{row['function']:<9} {METHOD_NAMES[row['method']]:<15} {request:>11} "
              f"{row['nf']:8} {short_number(row['length']):>12} "
              f"{short_number(row['x']):>12} {short_number(row['ex']):>12} "
              f"{short_number(row['ef']):>12}  {row['reason']}", end='')
        if row['x'] is None and row['nodes'] is not None:
            print(f" ({row['nodes']} узлов)", end='')
        print()


def print_experiments(data):
    print('Заданная точность')
    print_results(data['accuracy'])
    print('\nПостоянная функция и граничный минимум')
    print_results(data['extra'])
    print('\nЗаданный бюджет')
    print_results(data['budgets'])

    for left in (-2, 0.5):
        print(f'\nФункция g на [{left}, 2]')
        rows = [row for row in data['multimodal'] if row['left'] == left]
        print_results(rows)
        for row in rows:
            if row['method'] == 'grid':
                continue
            print(METHOD_NAMES[row['method']])
            for k, step in enumerate(row['history'], 1):
                print(f"{k:2}  c={step['c']:.8g} d={step['d']:.8g} "
                      f"f(c)={step['fc']:.8g} f(d)={step['fd']:.8g}  "
                      f"[{step['next_a']:.8g}, {step['next_b']:.8g}]")
            if row['first_loss'] is not None:
                print(f"Глобальный минимум исключён на шаге {row['first_loss']['k']}.")

    print('\nМасштабирование функции')
    print(' f        A        B          x                 [a, b]                 Nf'
          '           Ex           Ef   Первое отличие: знак / ветвь')
    for row in data['scaled']:
        first_comparison, first_branch = row['first_comparison'], row['first_branch']
        k_compare = first_comparison['k'] if first_comparison else '—'
        k_branch = first_branch['k'] if first_branch else '—'
        print(f"{row['function']:>2} {row['scale']:8.0e} {row['shift']:8.0e} {row['x']:14.8g} "
              f"[{row['a']:12.8g}, {row['b']:12.8g}] {row['nf']:4} "
              f"{row['ex']:12.6g} {row['ef']:12.6g}   {k_compare} / {k_branch}")

    print('\nМетод Брента')
    print_results(data['brent'])
    for row in data['brent']:
        if row['method'] == 'brent':
            step_types = ', '.join(step['step'] for step in row['history'])
            print(f"{row['function']}, ε={row['eps']:.0e} — {step_types}")


if __name__ == "__main__":
    data = run_experiments()
    print_experiments(data)
    make_figures(data)
    plt.show()