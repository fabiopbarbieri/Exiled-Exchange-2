#include <node_api.h>
#include <stdlib.h>
#include <sys/prctl.h>
#include <string.h>
static napi_status test_last_error(napi_env env, const napi_extended_error_info** result) {
  if (getenv("EXILED_TEST_DETAIL_FAILURE")) return napi_generic_failure;
  return napi_get_last_error_info(env, result);
}
#define napi_get_last_error_info test_last_error
#include "../build/native-diagnostics/diagnostics.h"
#undef napi_get_last_error_info
static napi_value fail(napi_env env, napi_callback_info cb) {
  (void)cb;
  napi_property_descriptor desc = {0};
  /* Exercise a real N-API error, without starting input hooks. */
  napi_status status = napi_define_properties(env, NULL, 1, &desc);
  if (status != napi_ok) exiled_napi_failure(env, status, "keyboard", 1);
  return NULL;
}
static napi_value init(napi_env env, napi_value exports) {
  if (prctl(PR_SET_DUMPABLE, 0, 0, 0, 0) != 0) abort();
  napi_value fn;
  napi_create_function(env, "fail", NAPI_AUTO_LENGTH, fail, NULL, &fn);
  napi_set_named_property(env, exports, "fail", fn);
  return exports;
}
NAPI_MODULE(NODE_GYP_MODULE_NAME, init)
