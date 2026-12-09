    from time import perf_counter
    import matplotlib.pyplot as plt


    def count_naive(a, b, c):
        counter = 0
        if 1 == c:
            counter = 1
        for y in range(1, b):
            remain = 1
            for i in range(y):
                remain = (remain * a) % b
            if remain == c:
                counter += 1
        return counter

    def count_fastpow(a, b, c):
        counter = 0
        for y in range(0, b):
            if pow(a, y, b) == c:
                counter += 1
        return counter

    def counter_iter(a, b, c):
        counter = 0
        remain = 1
        if remain == c:
            counter += 1
        for y in range(1, b):
            remain = (remain * a) % b
            if remain == c:
                counter += 1
        return counter

    test_data = [[2, 7, 4, 2], 
                [2, 7, 3, 0], 
                [3, 11, 1, 3], 
                [0, 7, 0, 6], 
                [0, 7, 1, 1]]

    b_mas = [100, 300, 1000, 3000, 10000, 100000]
    time_mas_naive = []
    time_mas_pow = []
    time_mas_iter = []

    for b in b_mas:
        a = 2
        c = 1
        start = perf_counter()
        answer_naive = count_naive(a, b, c)
        end = perf_counter()
        time_mas_naive.append(end - start)

        start = perf_counter()
        answer_pow = count_fastpow(a, b, c)
        end = perf_counter()
        time_mas_pow.append(end - start)

        start = perf_counter()
        answer_iter = counter_iter(a, b, c)
        end = perf_counter()
        time_mas_iter.append(end - start)

    plt.loglog(b_mas, time_mas_naive, marker="o", label="Наивная")
    plt.loglog(b_mas, time_mas_pow, marker="s", label="Быстрая")
    plt.loglog(b_mas, time_mas_iter, marker="^", label="Итеративная")

    plt.xlabel("Модуль b")
    plt.ylabel("Время, с")
    plt.legend()
    plt.show()