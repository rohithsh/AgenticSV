#include "vdns/doh.h"
#include "vdns/httpsrr.h"
#include "urldata.h"
#include <stdlib.h>

int main(void)
{
  struct Curl_easy *data = NULL;
  struct Curl_https_rrinfo *hrr = NULL;
  size_t len = __VERIFIER_nondet_size_t();
  unsigned char buf[16];
  size_t i;
  for(i = 0; i < sizeof(buf); i++)
    buf[i] = (unsigned char)__VERIFIER_nondet_int();
  if(len > sizeof(buf))
    len = sizeof(buf);
  (void)doh_resp_decode_httpsrr(data, buf, len, &hrr);
  Curl_httpsrr_destroy(hrr);
  return 0;
}
