/* A 16-byte struct passed by value next to two plain long parameters.
 * System V passes struct Pair in rdi and rsi (two INTEGER eightbytes), so
 * sum_pair and sum_two compile to the same code and the struct leaves no
 * memory access to recover. noinline keeps real calls at O1. */
struct Pair {
    long x;
    long y;
};

__attribute__((noinline)) long sum_pair(struct Pair p) {
    return p.x + p.y;
}

__attribute__((noinline)) long sum_two(long x, long y) {
    return x + y;
}

int main(int argc, char **argv) {
    (void)argv;
    struct Pair p = { argc, argc * 3L };
    return (int)(sum_pair(p) + sum_two(argc, argc * 5L));
}
