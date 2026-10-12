typedef struct {
    short noi;
    short cv;
} counter_state_t;
typedef enum {
    COUNTER_OK = 0,
    COUNTER_ERROR = -1,
    COUNTER_OVERFLOW = -2
} counter_status_t;
extern counter_state_t global_counter;
counter_status_t add(short some_value);
short valueToBeAdded(short value);

extern void __assert_fail (const char *__assertion, const char *__file,
      unsigned int __line, const char *__function)
     __attribute__ ((__nothrow__ , __leaf__)) __attribute__ ((__noreturn__));
extern void __assert_perror_fail (int __errnum, const char *__file,
      unsigned int __line, const char *__function)
     __attribute__ ((__nothrow__ , __leaf__)) __attribute__ ((__noreturn__));
extern void __assert (const char *__assertion, const char *__file, int __line)
     __attribute__ ((__nothrow__ , __leaf__)) __attribute__ ((__noreturn__));

counter_state_t global_counter = {
    .noi = 0,
    .cv = 0,
};
counter_status_t add(short some_value) {
    short value = valueToBeAdded(some_value);
    if (global_counter.noi >= 0x7fff
            || (value > 0 && global_counter.cv > 0x7fff - value)
            || (value < 0 && global_counter.cv < (-0x7fff - 1) - value)) {
        return COUNTER_OVERFLOW;
    }
    short noi_old = global_counter.noi;
    short cv_old = global_counter.cv;
    global_counter.noi++;
    global_counter.cv += value;
    ((void) sizeof ((global_counter.noi >= noi_old) ? 1 : 0), __extension__ ({ if (global_counter.noi >= noi_old) ; else __assert_fail ("global_counter.noi >= noi_old", "forge-example-modified/verification/add/iter-001/../../../src/counter.c", 26, __extension__ __PRETTY_FUNCTION__); }));
    short diff = global_counter.cv - cv_old;
    ((void) sizeof ((0 <= diff && diff <= 10) ? 1 : 0), __extension__ ({ if (0 <= diff && diff <= 10) ; else __assert_fail ("0 <= diff && diff <= RANGE", "forge-example-modified/verification/add/iter-001/../../../src/counter.c", 30, __extension__ __PRETTY_FUNCTION__); }));
    return COUNTER_OK;
}
extern void abort(void);
void reach_error(void) {}
void __assert_fail(const char *a, const char *f, unsigned int l, const char *fn) {
    reach_error(); abort();
}
void __VERIFIER_assume(int c) { if (!c) abort(); }
extern _Bool __VERIFIER_nondet_bool(void);
extern char __VERIFIER_nondet_char(void);
extern unsigned char __VERIFIER_nondet_uchar(void);
extern short __VERIFIER_nondet_short(void);
extern unsigned short __VERIFIER_nondet_ushort(void);
extern int __VERIFIER_nondet_int(void);
extern unsigned int __VERIFIER_nondet_uint(void);
extern long __VERIFIER_nondet_long(void);
extern unsigned long __VERIFIER_nondet_ulong(void);
extern long long __VERIFIER_nondet_longlong(void);
extern unsigned long long __VERIFIER_nondet_ulonglong(void);
short valueToBeAdded(short value) {
    short r = __VERIFIER_nondet_short();
    if (!(r >= -10 && r <= 10 && (value >= 0 ? r >= 0 : 1))) abort();
    return r;
}
static void hv_driver(void) {
    global_counter.noi = 0;
    global_counter.cv = 0;
    short val = __VERIFIER_nondet_short();
    counter_status_t status = add(val);
    (void)status;
}
int main(void) {
    hv_driver();
    return 0;
}
