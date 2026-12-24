/* Two u32 fields lo/hi and a getter that joins them into a u64.
 * O0/O1: two dword loads plus shl/or. At O2 GCC merges them into one qword
 * load, and the getters become identical to two_field_cast_noinline at O2. */
#include <stdint.h>

struct Pair {
    uint64_t key;
    uint32_t lo;
    uint32_t hi;
};

__attribute__((noinline)) uint32_t get_low(struct Pair *p) {
    return p->lo;
}

__attribute__((noinline)) uint32_t get_high(struct Pair *p) {
    return p->hi;
}

__attribute__((noinline)) uint64_t get_full(struct Pair *p) {
    return ((uint64_t)p->hi << 32) | p->lo;
}

int main(int argc, char **argv) {
    struct Pair p = { (uint64_t)argc, (uint32_t)argc * 3, (uint32_t)argc * 5 };
    (void)argv;
    return (int)(get_low(&p) + get_high(&p) + (uint32_t)get_full(&p));
}
