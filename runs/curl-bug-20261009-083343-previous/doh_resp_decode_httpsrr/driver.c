#include <stddef.h>
#include <stdint.h>
#include "vdns/doh.h"
#include "vdns/httpsrr.h"
#include "curl.h"

int main(void)
{
  struct Curl_easy *data = NULL;
  struct Curl_https_rrinfo *hrr = NULL;
  unsigned char buf[256];
  size_t len = __VERIFIER_nondet_size_t();
  if(len > sizeof(buf))
    len = sizeof(buf);
  for(size_t i = 0; i < len; i++)
    buf[i] = (unsigned char)__VERIFIER_nondet_int();
  CURLcode rc = doh_resp_decode_httpsrr(data, buf, len, &hrr);
  (void)rc;
  if(hrr)
    Curl_httpsrr_destroy(hrr);
  return 0;
}
