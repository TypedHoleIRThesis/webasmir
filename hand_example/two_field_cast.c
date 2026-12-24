/* One u64 field read whole and in 32-bit halves through casts.
 * O0: the casts leave no instruction in the getters; main reads eax of the
 *     returned rax (call-result truncation).
 * O1: the getters are inlined into main and never called, so they are not lifted. */
#include <stdint.h>

struct Pair {
    uint64_t key;
    uint64_t val;
};

uint32_t get_low(struct Pair *p) {
    return (uint32_t)p->val;
}

uint32_t get_high(struct Pair *p) {
    return (uint32_t)(p->val >> 32);
}

uint64_t get_full(struct Pair *p) {
    return p->val;
}

int main(int argc, char **argv) {
    struct Pair p = { (uint64_t)argc, (uint64_t)argc * 3 };
    (void)argv;
    return (int)(get_low(&p) + get_high(&p) + (uint32_t)get_full(&p));
}
