/* MPSC channel pipeline benchmark — C anchor (pthread mutex/cond ring queue). */
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

#define QCAP 4096
typedef struct {
    long long buf[QCAP];
    int head, tail, count;
    pthread_mutex_t mu;
    pthread_cond_t not_empty, not_full;
} Queue;

static void q_init(Queue* q) {
    q->head = q->tail = q->count = 0;
    pthread_mutex_init(&q->mu, NULL);
    pthread_cond_init(&q->not_empty, NULL);
    pthread_cond_init(&q->not_full, NULL);
}
static void q_push(Queue* q, long long v) {
    pthread_mutex_lock(&q->mu);
    while (q->count == QCAP) pthread_cond_wait(&q->not_full, &q->mu);
    q->buf[q->tail] = v;
    q->tail = (q->tail + 1) & (QCAP - 1);
    q->count++;
    pthread_cond_signal(&q->not_empty);
    pthread_mutex_unlock(&q->mu);
}
static long long q_take(Queue* q) {
    pthread_mutex_lock(&q->mu);
    while (q->count == 0) pthread_cond_wait(&q->not_empty, &q->mu);
    long long v = q->buf[q->head];
    q->head = (q->head + 1) & (QCAP - 1);
    q->count--;
    pthread_cond_signal(&q->not_full);
    pthread_mutex_unlock(&q->mu);
    return v;
}

typedef struct { Queue* q; int idx; long long count; } ProdArg;
static void* producer(void* ap) {
    ProdArg* a = (ProdArg*)ap;
    long long base = (long long)a->idx * 1000000LL;
    for (long long k = 1; k <= a->count; k++) q_push(a->q, base + k);
    return NULL;
}

static double now_ms(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return ts.tv_sec * 1000.0 + ts.tv_nsec / 1e6;
}

int main(int argc, char** argv) {
    long long msgs = argc > 1 ? atoll(argv[1]) : 1000000LL;
    long long per_prod = msgs / 4;
    if (per_prod < 1) per_prod = 1;
    long long total = per_prod * 4;
    Queue q; q_init(&q);
    pthread_t th[4];
    ProdArg args[4];
    double t0 = now_ms();
    for (int p = 0; p < 4; p++) {
        args[p].q = &q; args[p].idx = p; args[p].count = per_prod;
        pthread_create(&th[p], NULL, producer, &args[p]);
    }
    long long sum = 0;
    for (long long i = 0; i < total; i++) sum += q_take(&q);
    for (int p = 0; p < 4; p++) pthread_join(th[p], NULL);
    double ms = now_ms() - t0;
    if (ms < 1.0) ms = 1.0;
    printf("checksum=%lld msgs=%lld ms=%.0f rate=%.4e\n", sum, total, ms, (double)total / (ms / 1000.0));
    return 0;
}
