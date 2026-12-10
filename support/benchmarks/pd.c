/* Polymorphic virtual dispatch benchmark — C anchor (explicit vtable). */
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

typedef struct Shape Shape;
typedef struct {
    double (*area)(const Shape*);
    double (*perimeter)(const Shape*);
} ShapeVtable;

struct Shape { const ShapeVtable* vt; double a, b; };

static double circle_area(const Shape* s) { return 3.141592653589793 * s->a * s->a; }
static double circle_perim(const Shape* s) { return 6.283185307179586 * s->a; }
static double rect_area(const Shape* s) { return s->a * s->b; }
static double rect_perim(const Shape* s) { return 2.0 * (s->a + s->b); }
static double tri_area(const Shape* s) { return 0.5 * s->a * s->b; }
static double tri_perim(const Shape* s) { return s->a + s->b + (s->a * s->a + s->b * s->b); }
static double ell_area(const Shape* s) { return 3.141592653589793 * s->a * s->b; }
static double ell_perim(const Shape* s) { return 3.141592653589793 * (s->a + s->b); }

static const ShapeVtable VT[4] = {
    { circle_area, circle_perim },
    { rect_area, rect_perim },
    { tri_area, tri_perim },
    { ell_area, ell_perim }
};

static double now_ms(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return ts.tv_sec * 1000.0 + ts.tv_nsec / 1e6;
}

int main(int argc, char** argv) {
    long long rounds = argc > 1 ? atoll(argv[1]) : 20000LL;
    if (rounds < 1) rounds = 1;
    const int count = 4096;
    Shape** shapes = (Shape**)malloc(sizeof(Shape*) * count);
    for (int i = 0; i < count; i++) {
        shapes[i] = (Shape*)malloc(sizeof(Shape));
        shapes[i]->vt = &VT[i & 3];
        shapes[i]->a = (double)((i % 97) + 1);
        shapes[i]->b = (double)((i % 53) + 1);
    }
    double t0 = now_ms();
    double sum = 0.0;
    for (long long r = 0; r < rounds; r++) {
        for (int j = 0; j < count; j++) {
            Shape* s = shapes[j];
            sum += s->vt->area(s) + s->vt->perimeter(s);
        }
    }
    double ms = now_ms() - t0;
    if (ms < 1.0) ms = 1.0;
    long long calls = rounds * count * 2LL;
    printf("checksum=%.2f calls=%lld ms=%.0f rate=%.4e\n", sum, calls, ms, (double)calls / (ms / 1000.0));
    for (int i = 0; i < count; i++) free(shapes[i]);
    free(shapes);
    return 0;
}
