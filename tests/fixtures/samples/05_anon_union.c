/*
 * 05_anon_union.c
 * Target feature: anonymous unions and anonymous structs nested inside a
 * named struct, plus unions used purely for type punning (byte arrays and
 * bit-fields overlaid on int32/uint32, int halves and bytes overlaid on
 * long/uint64) and an overlapped register-file view.
 */
#include <stdio.h>
#include <string.h>
#include <stdint.h>
#include "output_mode.h"

typedef union Word32Bits {
    int32_t  i;
    uint32_t u;
    struct {
        uint32_t low  : 23;
        uint32_t high : 8;
        uint32_t sign : 1;
    } parts;
    uint8_t bytes[4];
} Word32Bits;

typedef union Word64Bits {
    long     l;
    uint64_t u;
    int      halves[2];
    uint8_t  bytes[8];
} Word64Bits;

/* A 4-byte register that can be read as 32/16/8 bit pieces. */
typedef union Reg32 {
    uint32_t dword;
    struct { uint16_t lo16, hi16; };            /* anonymous struct */
    struct { uint8_t b0, b1, b2, b3; };         /* anonymous struct */
} Reg32;

typedef struct CpuState {
    Reg32 gpr[8];
    union {                                      /* anonymous union */
        uint32_t flags;
        struct {
            uint32_t carry    : 1;
            uint32_t zero     : 1;
            uint32_t sign     : 1;
            uint32_t overflow : 1;
            uint32_t reserved : 28;
        };
    };
    struct {                                     /* anonymous struct */
        uint32_t pc;
        uint32_t sp;
    };
    char tag[12];
} CpuState;

static void reg_show(const char *name, Reg32 r)
{
    BENCH_VERBOSE_ARG(name);
    BENCH_OUTPUT(
        printf("%s = %08x  lo16=%04x hi16=%04x  bytes=%02x %02x %02x %02x\n",
               name, r.dword, r.lo16, r.hi16, r.b0, r.b1, r.b2, r.b3),
        printf("%08x %04x %04x %02x %02x %02x %02x\n", r.dword,
               r.lo16, r.hi16, r.b0, r.b1, r.b2, r.b3));
}

static void cpu_reset(CpuState *st, const char *tag)
{
    unsigned i;
    memset(st, 0, sizeof(*st));
    for (i = 0; i < 8; i++)
        st->gpr[i].dword = 0x11111111u * (i + 1);
    st->pc = 0x00400500u;
    st->sp = 0x7ffff000u;
    strncpy(st->tag, tag, sizeof(st->tag) - 1);
}

static void cpu_add(CpuState *st, unsigned dst, unsigned src)
{
    uint64_t wide = (uint64_t)st->gpr[dst].dword + (uint64_t)st->gpr[src].dword;
    uint32_t res  = (uint32_t)wide;

    st->carry    = (wide >> 32) & 1u;
    st->zero     = (res == 0);
    st->sign     = (res >> 31) & 1u;
    st->overflow = 0;
    st->gpr[dst].dword = res;
    st->pc += 4;
}

static void cpu_swap_halves(CpuState *st, unsigned r)
{
    uint16_t t = st->gpr[r].lo16;
    st->gpr[r].lo16 = st->gpr[r].hi16;
    st->gpr[r].hi16 = t;
    st->pc += 4;
}

int main(void)
{
    Word32Bits wb;
    Word64Bits qb;
    CpuState cpu;
    unsigned i;

    wb.i = -118625000;
    BENCH_OUTPUT(
        printf("int32 %d -> u=%08x sign=%u high=%02x low=%06x bytes=%02x%02x%02x%02x\n",
               wb.i, wb.u, wb.parts.sign, wb.parts.high, wb.parts.low,
               wb.bytes[3], wb.bytes[2], wb.bytes[1], wb.bytes[0]),
        printf("%d %08x %u %02x %06x %02x %02x %02x %02x\n", wb.i, wb.u,
               wb.parts.sign, wb.parts.high, wb.parts.low,
               wb.bytes[3], wb.bytes[2], wb.bytes[1], wb.bytes[0]));

    wb.parts.sign = 0;
    wb.parts.high += 1;
    BENCH_OUTPUT(printf("patched -> %d (u=%08x)\n", wb.i, wb.u),
                 printf("%d %08x\n", wb.i, wb.u));

    qb.l = -314159265358979L;
    BENCH_OUTPUT(
        printf("long %ld -> u=%016llx halves=%d/%d bytes=%02x%02x%02x%02x%02x%02x%02x%02x\n",
               qb.l, (unsigned long long)qb.u, qb.halves[0], qb.halves[1],
               qb.bytes[7], qb.bytes[6], qb.bytes[5], qb.bytes[4],
               qb.bytes[3], qb.bytes[2], qb.bytes[1], qb.bytes[0]),
        printf("%ld %016llx %d %d %02x %02x %02x %02x %02x %02x %02x %02x\n",
               qb.l, (unsigned long long)qb.u, qb.halves[0], qb.halves[1],
               qb.bytes[7], qb.bytes[6], qb.bytes[5], qb.bytes[4],
               qb.bytes[3], qb.bytes[2], qb.bytes[1], qb.bytes[0]));

    cpu_reset(&cpu, "vm-core-0");
    reg_show("r0", cpu.gpr[0]);
    reg_show("r3", cpu.gpr[3]);

    cpu_add(&cpu, 0, 7);
    cpu_swap_halves(&cpu, 3);
    cpu_add(&cpu, 3, 3);

    reg_show("r0'", cpu.gpr[0]);
    reg_show("r3'", cpu.gpr[3]);
    BENCH_OUTPUT(
        printf("flags=%08x c=%u z=%u s=%u o=%u pc=%08x sp=%08x tag='%s'\n",
               cpu.flags, cpu.carry, cpu.zero, cpu.sign, cpu.overflow,
               cpu.pc, cpu.sp, cpu.tag),
        printf("%08x %u %u %u %u %08x %08x %s\n", cpu.flags, cpu.carry,
               cpu.zero, cpu.sign, cpu.overflow, cpu.pc, cpu.sp, cpu.tag));

    for (i = 0; i < 8; i++)
        cpu.gpr[i].b1 = (uint8_t)(0xA0 + i);
    BENCH_VERBOSE(printf("after byte writes: "));
    for (i = 0; i < 8; i++)
        printf("%08x ", cpu.gpr[i].dword);
    putchar('\n');
    return 0;
}
