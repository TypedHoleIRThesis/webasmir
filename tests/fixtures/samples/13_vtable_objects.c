/*
 * 13_vtable_objects.c
 * Target feature: hand-rolled C++-style objects - a struct of function
 * pointers (vtable) shared by instances, "inheritance" by embedding the base
 * struct as the first member, and upcasts/downcasts done with casts.
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include "output_mode.h"

typedef struct Shape Shape;

typedef struct ShapeVTable {
    const char *type_name;
    int64_t (*area)(const Shape *);        /* milli-units^2 */
    int64_t (*perimeter)(const Shape *);   /* milli-units */
    void   (*scale)(Shape *, int64_t);     /* factor in milli */
    void   (*describe)(const Shape *, char *, size_t);
    void   (*destroy)(Shape *);
} ShapeVTable;

/* Base class. */
struct Shape {
    const ShapeVTable *vt;
    uint32_t           id;
    char               tag[12];
};

/* Derived: base embedded first. */
/* All lengths are fixed point in milli-units (1000 == one unit). */
typedef struct Circle {
    Shape   base;
    int64_t radius;
} Circle;

typedef struct Rect {
    Shape   base;
    int64_t width;
    int64_t height;
} Rect;

typedef struct Polygon {
    Shape    base;
    uint32_t n;
    struct { int64_t x, y; } pts[8];
} Polygon;

/* Second-level derivation. */
typedef struct RoundedRect {
    Rect    rect;     /* which itself starts with Shape */
    int64_t corner_r;
} RoundedRect;

#define PI_MICRO 3141593    /* pi * 10^6 */

/* floor(sqrt(v)) by integer Newton iteration */
static int64_t isqrt64(int64_t v)
{
    int64_t x = v, y;

    if (v < 2)
        return v;
    y = (x + 1) / 2;
    while (y < x) {
        x = y;
        y = (x + v / x) / 2;
    }
    return x;
}

static int64_t circle_area(const Shape *s)      { return PI_MICRO * ((const Circle *)s)->radius * ((const Circle *)s)->radius / 1000000000; }
static int64_t circle_perim(const Shape *s)     { return 2 * PI_MICRO * ((const Circle *)s)->radius / 1000000; }
static void    circle_scale(Shape *s, int64_t k) { ((Circle *)s)->radius = ((Circle *)s)->radius * k / 1000; }
static void    circle_describe(const Shape *s, char *buf, size_t n)
{
    snprintf(buf, n, "circle r=%lld", (long long)((const Circle *)s)->radius);
}

static int64_t rect_area(const Shape *s)
{
    const Rect *r = (const Rect *)s;
    return r->width * r->height / 1000;
}
static int64_t rect_perim(const Shape *s)
{
    const Rect *r = (const Rect *)s;
    return 2 * (r->width + r->height);
}
static void rect_scale(Shape *s, int64_t k)
{
    Rect *r = (Rect *)s;
    r->width  = r->width * k / 1000;
    r->height = r->height * k / 1000;
}
static void rect_describe(const Shape *s, char *buf, size_t n)
{
    const Rect *r = (const Rect *)s;
    snprintf(buf, n, "rect %lldx%lld", (long long)r->width, (long long)r->height);
}

static int64_t poly_area(const Shape *s)
{
    const Polygon *p = (const Polygon *)s;
    int64_t acc = 0;    /* micro-units^2, twice the signed area */
    uint32_t i;

    for (i = 0; i < p->n; i++) {
        uint32_t j = (i + 1) % p->n;
        acc += p->pts[i].x * p->pts[j].y - p->pts[j].x * p->pts[i].y;
    }
    return (acc < 0 ? -acc : acc) / 2000;
}
static int64_t poly_perim(const Shape *s)
{
    const Polygon *p = (const Polygon *)s;
    int64_t acc = 0;
    uint32_t i;

    for (i = 0; i < p->n; i++) {
        uint32_t j = (i + 1) % p->n;
        int64_t dx = p->pts[j].x - p->pts[i].x;
        int64_t dy = p->pts[j].y - p->pts[i].y;
        int64_t d2 = dx * dx + dy * dy;     /* micro-units^2 */
        acc += isqrt64(d2);                 /* back to milli-units */
    }
    return acc;
}
static void poly_scale(Shape *s, int64_t k)
{
    Polygon *p = (Polygon *)s;
    uint32_t i;
    for (i = 0; i < p->n; i++) {
        p->pts[i].x = p->pts[i].x * k / 1000;
        p->pts[i].y = p->pts[i].y * k / 1000;
    }
}
static void poly_describe(const Shape *s, char *buf, size_t n)
{
    snprintf(buf, n, "polygon n=%u", ((const Polygon *)s)->n);
}

static int64_t rrect_area(const Shape *s)
{
    const RoundedRect *rr = (const RoundedRect *)s;
    int64_t r = rr->corner_r;
    return rect_area(s) - (4000000 - PI_MICRO) * r * r / 1000000000;
}
static void rrect_describe(const Shape *s, char *buf, size_t n)
{
    const RoundedRect *rr = (const RoundedRect *)s;
    snprintf(buf, n, "rrect %lldx%lld r=%lld", (long long)rr->rect.width,
             (long long)rr->rect.height, (long long)rr->corner_r);
}

static void generic_destroy(Shape *s) { free(s); }

static const ShapeVTable CIRCLE_VT = {
    "Circle", circle_area, circle_perim, circle_scale, circle_describe, generic_destroy
};
static const ShapeVTable RECT_VT = {
    "Rect", rect_area, rect_perim, rect_scale, rect_describe, generic_destroy
};
static const ShapeVTable POLY_VT = {
    "Polygon", poly_area, poly_perim, poly_scale, poly_describe, generic_destroy
};
static const ShapeVTable RRECT_VT = {
    "RoundedRect", rrect_area, rect_perim, rect_scale, rrect_describe, generic_destroy
};

static uint32_t g_next_id = 1;

static Shape *shape_init(Shape *s, const ShapeVTable *vt, const char *tag)
{
    s->vt = vt;
    s->id = g_next_id++;
    memset(s->tag, 0, sizeof(s->tag));
    strncpy(s->tag, tag, sizeof(s->tag) - 1);
    return s;
}

static Shape *make_circle(int64_t r, const char *tag)
{
    Circle *c = (Circle *)calloc(1, sizeof(Circle));
    if (!c) exit(1);
    c->radius = r;
    return shape_init(&c->base, &CIRCLE_VT, tag);
}

static Shape *make_rect(int64_t w, int64_t h, const char *tag)
{
    Rect *r = (Rect *)calloc(1, sizeof(Rect));
    if (!r) exit(1);
    r->width = w;
    r->height = h;
    return shape_init(&r->base, &RECT_VT, tag);
}

static Shape *make_rrect(int64_t w, int64_t h, int64_t cr, const char *tag)
{
    RoundedRect *rr = (RoundedRect *)calloc(1, sizeof(RoundedRect));
    if (!rr) exit(1);
    rr->rect.width  = w;
    rr->rect.height = h;
    rr->corner_r    = cr;
    return shape_init(&rr->rect.base, &RRECT_VT, tag);
}

static Shape *make_poly(const int64_t *xy, uint32_t n, const char *tag)
{
    Polygon *p = (Polygon *)calloc(1, sizeof(Polygon));
    uint32_t i;
    if (!p) exit(1);
    if (n > 8) n = 8;
    p->n = n;
    for (i = 0; i < n; i++) {
        p->pts[i].x = xy[i * 2];
        p->pts[i].y = xy[i * 2 + 1];
    }
    return shape_init(&p->base, &POLY_VT, tag);
}

static void report(Shape **shapes, size_t n)
{
    char buf[64];
    size_t i;
    int64_t total = 0;

    for (i = 0; i < n; i++) {
        Shape *s = shapes[i];
        s->vt->describe(s, buf, sizeof(buf));
        BENCH_OUTPUT(
            printf("  #%u %-12s %-11s area=%9lld perim=%9lld  %s\n",
                   s->id, s->tag, s->vt->type_name, (long long)s->vt->area(s),
                   (long long)s->vt->perimeter(s), buf),
            printf("%u|%s|%lld|%lld|%zu\n", s->id, s->tag,
                   (long long)s->vt->area(s), (long long)s->vt->perimeter(s),
                   strlen(buf)));
        total += s->vt->area(s);
    }
    BENCH_OUTPUT(printf("  total area = %lld\n", (long long)total),
                 printf("%lld\n", (long long)total));
}

int main(void)
{
    /* milli-units */
    static const int64_t tri[]  = {0, 0, 4000, 0, 0, 3000};
    static const int64_t quad[] = {0, 0, 5000, 0, 6000, 4000, 1000, 4000};
    Shape *shapes[5];
    size_t i;

    shapes[0] = make_circle(2500, "c1");
    shapes[1] = make_rect(3000, 4000, "r1");
    shapes[2] = make_poly(tri, 3, "tri");
    shapes[3] = make_poly(quad, 4, "quad");
    shapes[4] = make_rrect(6000, 4000, 1000, "rr1");

    BENCH_VERBOSE(printf("initial:\n"));
    report(shapes, 5);

    for (i = 0; i < 5; i++)
        shapes[i]->vt->scale(shapes[i], 1500);    /* x3/2 */
    BENCH_VERBOSE(printf("after scale(x3/2):\n"));
    report(shapes, 5);

    /* downcast based on vtable identity */
    for (i = 0; i < 5; i++) {
        if (shapes[i]->vt == &RRECT_VT) {
            RoundedRect *rr = (RoundedRect *)shapes[i];
            BENCH_OUTPUT(
                printf("downcast rrect: %lldx%lld corner=%lld base_id=%u\n",
                       (long long)rr->rect.width, (long long)rr->rect.height,
                       (long long)rr->corner_r, rr->rect.base.id),
                printf("%lld %lld %lld %u\n", (long long)rr->rect.width,
                       (long long)rr->rect.height, (long long)rr->corner_r,
                       rr->rect.base.id));
        } else if (shapes[i]->vt == &POLY_VT) {
            Polygon *p = (Polygon *)shapes[i];
            BENCH_OUTPUT(
                printf("downcast poly '%s': first=(%lld,%lld) last=(%lld,%lld)\n",
                       p->base.tag, (long long)p->pts[0].x,
                       (long long)p->pts[0].y, (long long)p->pts[p->n - 1].x,
                       (long long)p->pts[p->n - 1].y),
                printf("%s %lld %lld %lld %lld\n", p->base.tag,
                       (long long)p->pts[0].x, (long long)p->pts[0].y,
                       (long long)p->pts[p->n - 1].x,
                       (long long)p->pts[p->n - 1].y));
        }
    }

    for (i = 0; i < 5; i++)
        shapes[i]->vt->destroy(shapes[i]);

    return 0;
}
