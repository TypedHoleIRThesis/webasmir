/*
 * 14_array_of_structs.c
 * Target feature: array-of-structs vs struct-of-arrays over the same data,
 * large struct passed/returned by value (memcpy or hidden-pointer ABI), and
 * qsort with a comparator over user structs.
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include "output_mode.h"

#define N_PARTICLES 12

/*
 * Array-of-structs layout. Physical quantities are fixed-point milli-units
 * (x1000) throughout: positions, velocities, masses, charges and energies.
 */
typedef struct Particle {
    int32_t  pos[3];         /* milli-units */
    int32_t  vel[3];         /* milli-units per second */
    int32_t  mass;           /* milli-units */
    int32_t  charge;         /* milli-units */
    uint32_t id;
    uint16_t flags;
    uint8_t  team;
    uint8_t  alive;
} Particle;

/* Struct-of-arrays layout of the very same fields. */
typedef struct ParticleSoa {
    int32_t  pos_x[N_PARTICLES];
    int32_t  pos_y[N_PARTICLES];
    int32_t  pos_z[N_PARTICLES];
    int32_t  vel_x[N_PARTICLES];
    int32_t  vel_y[N_PARTICLES];
    int32_t  vel_z[N_PARTICLES];
    int32_t  mass[N_PARTICLES];
    uint32_t id[N_PARTICLES];
    uint8_t  team[N_PARTICLES];
    uint32_t count;
} ParticleSoa;

/* Big aggregate returned by value. */
typedef struct SystemStats {
    int64_t  kinetic_energy;     /* milli-units */
    int64_t  center_of_mass[3];  /* milli-units */
    int64_t  momentum[3];        /* milli-units */
    int32_t  min_mass;
    int32_t  max_mass;
    uint32_t alive;
    uint32_t per_team[4];
    char     summary[48];
} SystemStats;

static void aos_init(Particle *arr, size_t n)
{
    size_t i;

    for (i = 0; i < n; i++) {
        Particle *p = &arr[i];
        p->id      = (uint32_t)(500 + i);
        p->pos[0]  = (int32_t)i * 1500;
        p->pos[1]  = (int32_t)(i % 4) * 2000;
        p->pos[2]  = (int32_t)(i * i % 7) * 1000;
        p->vel[0]  = 500 - (int32_t)(i % 3) * 1000;
        p->vel[1]  = (int32_t)(i % 5) * 250;
        p->vel[2]  = -750 + (int32_t)(i % 2) * 1000;
        p->mass    = 1000 + (int32_t)(i % 6) * 500;
        p->charge  = (i % 2) ? 1000 : -1000;
        p->flags   = (uint16_t)(0x100u | i);
        p->team    = (uint8_t)(i % 4);
        p->alive   = (uint8_t)((i % 7) != 6);
    }
}

static void aos_to_soa(const Particle *arr, size_t n, ParticleSoa *soa)
{
    size_t i;

    memset(soa, 0, sizeof(*soa));
    for (i = 0; i < n && i < N_PARTICLES; i++) {
        soa->pos_x[i] = arr[i].pos[0];
        soa->pos_y[i] = arr[i].pos[1];
        soa->pos_z[i] = arr[i].pos[2];
        soa->vel_x[i] = arr[i].vel[0];
        soa->vel_y[i] = arr[i].vel[1];
        soa->vel_z[i] = arr[i].vel[2];
        soa->mass[i]  = arr[i].mass;
        soa->id[i]    = arr[i].id;
        soa->team[i]  = arr[i].team;
        soa->count++;
    }
}

/* dt in milliseconds; gravity is 9810 milli-units */
static void soa_step(ParticleSoa *soa, int32_t dt)
{
    uint32_t i;

    for (i = 0; i < soa->count; i++) {
        soa->pos_x[i] += soa->vel_x[i] * dt / 1000;
        soa->pos_y[i] += soa->vel_y[i] * dt / 1000;
        soa->pos_z[i] += soa->vel_z[i] * dt / 1000;
        soa->vel_y[i] -= 9810 * dt / soa->mass[i];
    }
}

/* returns a 100+ byte struct by value */
static SystemStats compute_stats(const Particle *arr, size_t n)
{
    SystemStats st;
    int64_t total_mass = 0;
    size_t i;

    memset(&st, 0, sizeof(st));
    st.min_mass = INT32_MAX;
    st.max_mass = INT32_MIN;

    for (i = 0; i < n; i++) {
        const Particle *p = &arr[i];
        /* squared speed in micro-units (milli * milli) */
        int64_t v2 = (int64_t)p->vel[0] * p->vel[0] +
                     (int64_t)p->vel[1] * p->vel[1] +
                     (int64_t)p->vel[2] * p->vel[2];
        if (!p->alive)
            continue;
        st.alive++;
        st.per_team[p->team & 3]++;
        /* m * v^2 / 2: milli * micro = nano, rescaled to milli */
        st.kinetic_energy += (int64_t)p->mass * v2 / 2000000;
        total_mass += p->mass;
        /* mass * pos stays in micro-units until divided by total_mass */
        st.center_of_mass[0] += (int64_t)p->mass * p->pos[0];
        st.center_of_mass[1] += (int64_t)p->mass * p->pos[1];
        st.center_of_mass[2] += (int64_t)p->mass * p->pos[2];
        st.momentum[0] += (int64_t)p->mass * p->vel[0] / 1000;
        st.momentum[1] += (int64_t)p->mass * p->vel[1] / 1000;
        st.momentum[2] += (int64_t)p->mass * p->vel[2] / 1000;
        if (p->mass < st.min_mass) st.min_mass = p->mass;
        if (p->mass > st.max_mass) st.max_mass = p->mass;
    }
    if (total_mass > 0) {
        st.center_of_mass[0] /= total_mass;
        st.center_of_mass[1] /= total_mass;
        st.center_of_mass[2] /= total_mass;
    }
    snprintf(st.summary, sizeof(st.summary), "alive=%u mass=%lld ke=%lld",
             st.alive, (long long)total_mass, (long long)st.kinetic_energy);
    return st;
}

/* takes a big struct by value, mutates the copy */
/* k is a milli-unit factor (1000 = x1) */
static SystemStats stats_rescale(SystemStats st, int64_t k)
{
    int i;
    st.kinetic_energy = st.kinetic_energy * k / 1000;
    for (i = 0; i < 3; i++) {
        st.center_of_mass[i] = st.center_of_mass[i] * k / 1000;
        st.momentum[i] = st.momentum[i] * k / 1000;
    }
    snprintf(st.summary, sizeof(st.summary), "scaled x%lld ke=%lld",
             (long long)k, (long long)st.kinetic_energy);
    return st;
}

static int cmp_by_mass_then_id(const void *a, const void *b)
{
    const Particle *pa = (const Particle *)a;
    const Particle *pb = (const Particle *)b;

    if (pa->mass < pb->mass) return 1;
    if (pa->mass > pb->mass) return -1;
    return (pa->id < pb->id) ? -1 : (pa->id > pb->id);
}

static void aos_dump(const Particle *arr, size_t n, const char *label)
{
    size_t i;
    BENCH_VERBOSE_ARG(label);
    BENCH_VERBOSE(printf("%s\n", label));
    for (i = 0; i < n; i++)
        BENCH_OUTPUT(
            printf("  id=%u team=%u m=%d q=%+d pos=(%6d %6d %6d) flags=%04x %s\n",
                   arr[i].id, arr[i].team, arr[i].mass, arr[i].charge,
                   arr[i].pos[0], arr[i].pos[1], arr[i].pos[2], arr[i].flags,
                   arr[i].alive ? "" : "(dead)"),
            printf("%u %u %d %d %d %d %d %04x %u\n",
                   arr[i].id, arr[i].team, arr[i].mass, arr[i].charge,
                   arr[i].pos[0], arr[i].pos[1], arr[i].pos[2], arr[i].flags,
                   arr[i].alive));
}

static void stats_dump(const SystemStats *st, const char *label)
{
    BENCH_VERBOSE_ARG(label);
    BENCH_OUTPUT(
        printf("%s: ke=%lld com=(%lld %lld %lld) p=(%lld %lld %lld)\n",
               label, (long long)st->kinetic_energy,
               (long long)st->center_of_mass[0],
               (long long)st->center_of_mass[1],
               (long long)st->center_of_mass[2], (long long)st->momentum[0],
               (long long)st->momentum[1], (long long)st->momentum[2]),
        printf("%lld %lld %lld %lld %lld %lld %lld\n",
               (long long)st->kinetic_energy,
               (long long)st->center_of_mass[0],
               (long long)st->center_of_mass[1],
               (long long)st->center_of_mass[2], (long long)st->momentum[0],
               (long long)st->momentum[1], (long long)st->momentum[2]));
    BENCH_OUTPUT(
        printf("   mass=[%d..%d] alive=%u teams=%u/%u/%u/%u '%s'\n",
               st->min_mass, st->max_mass, st->alive, st->per_team[0],
               st->per_team[1], st->per_team[2], st->per_team[3], st->summary),
        printf("%d %d %u %u %u %u %u\n", st->min_mass, st->max_mass,
               st->alive, st->per_team[0], st->per_team[1], st->per_team[2],
               st->per_team[3]));
}

int main(void)
{
    Particle aos[N_PARTICLES];
    Particle copy[N_PARTICLES];
    ParticleSoa soa;
    SystemStats st, scaled;
    int step;

    aos_init(aos, N_PARTICLES);
    aos_dump(aos, N_PARTICLES, "AoS initial:");

    st = compute_stats(aos, N_PARTICLES);
    stats_dump(&st, "stats");

    scaled = stats_rescale(st, 2500);
    stats_dump(&scaled, "rescaled");

    aos_to_soa(aos, N_PARTICLES, &soa);
    for (step = 0; step < 3; step++)
        soa_step(&soa, 100);
    BENCH_OUTPUT(printf("SoA after 3 steps (count=%u):\n", soa.count),
                 printf("%u\n", soa.count));
    {
        uint32_t i;
        for (i = 0; i < soa.count; i += 3)
            BENCH_OUTPUT(
                printf("  id=%u pos=(%6d %6d %6d) vel_y=%6d team=%u\n",
                       soa.id[i], soa.pos_x[i], soa.pos_y[i], soa.pos_z[i],
                       soa.vel_y[i], soa.team[i]),
                printf("%u %d %d %d %d %u\n", soa.id[i],
                       soa.pos_x[i], soa.pos_y[i], soa.pos_z[i],
                       soa.vel_y[i], soa.team[i]));
    }

    memcpy(copy, aos, sizeof(copy));            /* whole-array struct copy */
    qsort(copy, N_PARTICLES, sizeof(Particle), cmp_by_mass_then_id);
    aos_dump(copy, N_PARTICLES, "sorted by mass desc:");

    return 0;
}
