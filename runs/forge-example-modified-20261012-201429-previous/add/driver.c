/* Driver body: call add the way main.c does (fresh counter, one call). */
global_counter.noi = 0;
global_counter.cv  = 0;
short val = __VERIFIER_nondet_short();
counter_status_t status = add(val);
(void)status;
