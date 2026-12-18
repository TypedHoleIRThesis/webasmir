/*
 * 01_basic_struct.c
 * Target feature: plain user-defined structs, nesting by value, mixed scalar
 * widths (padding/alignment holes), fixed char arrays, struct passed and
 * returned by value.
 */
#include <stdio.h>
#include <string.h>
#include <stdint.h>
#include "output_mode.h"

/* Fixed-point vector: every component is in milli-units (x1000). */
typedef struct Vec3i {
    int32_t x;
    int32_t y;
    int32_t z;
} Vec3i;

typedef struct RgbaColor {
    uint8_t r;
    uint8_t g;
    uint8_t b;
    uint8_t a;
} RgbaColor;

typedef struct Material {
    char      name[16];
    RgbaColor diffuse;
    RgbaColor specular;
    int32_t   shininess;  /* milli-units */
    uint32_t  flags;      /* bit 0: lit, bit 1: two-sided, bit 2: alpha blend */
} Material;

typedef struct Transform {
    Vec3i position;
    Vec3i rotation;
    Vec3i scale;
} Transform;

/* Deliberately padded: uint64 / char[24] / nested / int16 / uint8 / int64 */
typedef struct SceneObject {
    uint64_t  id;
    char      label[24];
    Transform xform;
    Material  material;
    int16_t   layer;
    uint8_t   visible;
    int64_t   lod_bias;   /* milli-units */
} SceneObject;

static Vec3i vec3_make(int32_t x, int32_t y, int32_t z)
{
    Vec3i v;
    v.x = x;
    v.y = y;
    v.z = z;
    return v;
}

static Vec3i vec3_add(Vec3i a, Vec3i b)
{
    return vec3_make(a.x + b.x, a.y + b.y, a.z + b.z);
}

/* k is in milli-units; widen before multiplying so the product cannot overflow. */
static Vec3i vec3_scale(Vec3i a, int32_t k)
{
    return vec3_make((int32_t)((int64_t)a.x * k / 1000),
                     (int32_t)((int64_t)a.y * k / 1000),
                     (int32_t)((int64_t)a.z * k / 1000));
}

/* Result in milli-units. */
static int32_t vec3_dot(Vec3i a, Vec3i b)
{
    return (int32_t)(((int64_t)a.x * b.x + (int64_t)a.y * b.y +
                      (int64_t)a.z * b.z) / 1000);
}

static RgbaColor color_blend(RgbaColor a, RgbaColor b, uint8_t t)
{
    RgbaColor out;
    out.r = (uint8_t)(((unsigned)a.r * (255u - t) + (unsigned)b.r * t) / 255u);
    out.g = (uint8_t)(((unsigned)a.g * (255u - t) + (unsigned)b.g * t) / 255u);
    out.b = (uint8_t)(((unsigned)a.b * (255u - t) + (unsigned)b.b * t) / 255u);
    out.a = (uint8_t)(((unsigned)a.a * (255u - t) + (unsigned)b.a * t) / 255u);
    return out;
}

static void material_init(Material *m, const char *name, RgbaColor diffuse, int32_t shininess)
{
    memset(m, 0, sizeof(*m));
    strncpy(m->name, name, sizeof(m->name) - 1);
    m->diffuse   = diffuse;
    m->specular  = color_blend(diffuse, (RgbaColor){255, 255, 255, 255}, 128);
    m->shininess = shininess;
    m->flags     = 0x1u | 0x4u;
}

static void object_init(SceneObject *o, uint64_t id, const char *label, Vec3i pos)
{
    memset(o, 0, sizeof(*o));
    o->id = id;
    strncpy(o->label, label, sizeof(o->label) - 1);
    o->xform.position = pos;
    o->xform.rotation = vec3_make(0, 0, 0);
    o->xform.scale    = vec3_make(1000, 1000, 1000);
    o->layer          = (int16_t)(id % 8);
    o->visible        = 1;
    o->lod_bias       = 500 + (int64_t)(id % 4) * 250;
}

/* Result in milli-units. */
static int32_t object_radius(const SceneObject *o)
{
    Vec3i s = o->xform.scale;
    return (int32_t)((int64_t)vec3_dot(s, s) * o->material.shininess / 1000);
}

static void object_dump(const SceneObject *o)
{
    BENCH_OUTPUT(
        printf("obj #%llu '%s' layer=%d visible=%u lod=%lld\n",
               (unsigned long long)o->id, o->label, (int)o->layer,
               (unsigned)o->visible, (long long)o->lod_bias),
        printf("%llu %s %d %u %lld\n", (unsigned long long)o->id, o->label,
               (int)o->layer, (unsigned)o->visible, (long long)o->lod_bias));
    BENCH_OUTPUT(
        printf("   pos=(%d %d %d) scale=(%d %d %d)\n",
               o->xform.position.x, o->xform.position.y, o->xform.position.z,
               o->xform.scale.x, o->xform.scale.y, o->xform.scale.z),
        printf("%d %d %d %d %d %d\n",
               o->xform.position.x, o->xform.position.y, o->xform.position.z,
               o->xform.scale.x, o->xform.scale.y, o->xform.scale.z));
    BENCH_OUTPUT(
        printf("   mat '%s' diffuse=%02x%02x%02x%02x shininess=%d flags=0x%x radius=%d\n",
               o->material.name, o->material.diffuse.r, o->material.diffuse.g,
               o->material.diffuse.b, o->material.diffuse.a,
               o->material.shininess, o->material.flags, object_radius(o)),
        printf("%s %02x %02x %02x %02x %d %x %d\n", o->material.name,
               o->material.diffuse.r, o->material.diffuse.g,
               o->material.diffuse.b, o->material.diffuse.a,
               o->material.shininess, o->material.flags, object_radius(o)));
}

int main(void)
{
    SceneObject scene[4];
    Vec3i centroid = vec3_make(0, 0, 0);
    unsigned i;

    for (i = 0; i < 4; i++) {
        char label[24];
        RgbaColor c;

        snprintf(label, sizeof(label), "node_%u", i);
        c.r = (uint8_t)(i * 60);
        c.g = (uint8_t)(255 - i * 40);
        c.b = (uint8_t)(i * i * 17);
        c.a = 255;

        object_init(&scene[i], 1000 + i, label,
                    vec3_make((int32_t)i * 1000, (int32_t)(i * 2) * 1000,
                              (int32_t)(i * i) * 1000));
        material_init(&scene[i].material, label, c, 8000 + (int32_t)i * 1000);
        scene[i].xform.scale = vec3_scale(scene[i].xform.scale, 1000 + 100 * (int32_t)i);
        centroid = vec3_add(centroid, scene[i].xform.position);
    }

    centroid = vec3_scale(centroid, 250);

    for (i = 0; i < 4; i++)
        object_dump(&scene[i]);

    BENCH_OUTPUT(
        printf("centroid=(%d %d %d)\n", centroid.x, centroid.y, centroid.z),
        printf("%d %d %d\n", centroid.x, centroid.y, centroid.z));
    return 0;
}
