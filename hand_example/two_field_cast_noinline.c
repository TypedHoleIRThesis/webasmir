/* two_field_cast.c with noinline getters, so main still calls them at O1.
 * O1: the casts become narrow loads: dword [rdi+8], dword [rdi+0xc], qword [rdi+8]. */
#include <stdint.h>

struct Pair {
    uint64_t key;
    uint64_t val;
};

__attribute__((noinline)) uint32_t get_low(struct Pair *p) {
    return (uint32_t)p->val;
}

__attribute__((noinline)) uint32_t get_high(struct Pair *p) {
    return (uint32_t)(p->val >> 32);
}

__attribute__((noinline)) uint64_t get_full(struct Pair *p) {
    return p->val;
}

int main(int argc, char **argv) {
    struct Pair p = { (uint64_t)argc, (uint64_t)argc * 3 };
    (void)argv;
    return (int)(get_low(&p) + get_high(&p) + (uint32_t)get_full(&p));
}
