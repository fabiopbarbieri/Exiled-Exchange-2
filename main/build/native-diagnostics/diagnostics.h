#ifndef EXILED_NATIVE_DIAGNOSTICS_H
#define EXILED_NATIVE_DIAGNOSTICS_H
#include <errno.h>
#include <stdio.h>
#include <time.h>
#include <unistd.h>
#include <pthread.h>

#define EXILED_DIAGNOSTIC_REVISION "exiled-native-diag-v1"

static const char* exiled_status_name(napi_status status) {
  switch (status) {
#define EXILED_STATUS(s) case s: return #s;
    EXILED_STATUS(napi_ok)
    EXILED_STATUS(napi_invalid_arg)
    EXILED_STATUS(napi_object_expected)
    EXILED_STATUS(napi_string_expected)
    EXILED_STATUS(napi_name_expected)
    EXILED_STATUS(napi_function_expected)
    EXILED_STATUS(napi_number_expected)
    EXILED_STATUS(napi_boolean_expected)
    EXILED_STATUS(napi_array_expected)
    EXILED_STATUS(napi_generic_failure)
    EXILED_STATUS(napi_pending_exception)
    EXILED_STATUS(napi_cancelled)
    EXILED_STATUS(napi_escape_called_twice)
    EXILED_STATUS(napi_handle_scope_mismatch)
    EXILED_STATUS(napi_callback_scope_mismatch)
    EXILED_STATUS(napi_queue_full)
    EXILED_STATUS(napi_closing)
    EXILED_STATUS(napi_bigint_expected)
    EXILED_STATUS(napi_date_expected)
    EXILED_STATUS(napi_arraybuffer_expected)
    EXILED_STATUS(napi_detachable_arraybuffer_expected)
    EXILED_STATUS(napi_would_deadlock)
    EXILED_STATUS(napi_no_external_buffers_allowed)
    EXILED_STATUS(napi_cannot_run_js)
#undef EXILED_STATUS
    default: return "unmapped_status";
  }
}

/* Called only on the JS thread, immediately after the failing N-API call.
 * Do not inspect JS values or clear exceptions: preserve the original failure.
 * Fixed buffers and a direct stderr write keep this independent of JS logging.
 */
static void exiled_napi_failure(napi_env env, napi_status status,
                               const char* category, int running) {
  const napi_extended_error_info* info = NULL;
  napi_status detail_status = napi_get_last_error_info(env, &info);
  char detail[256] = "unavailable";
  unsigned int engine_code = 0;
  if (detail_status == napi_ok && info != NULL) {
    engine_code = info->engine_error_code;
    if (info->error_message != NULL) {
      size_t i;
      for (i = 0; i < sizeof(detail) - 1 && info->error_message[i]; ++i) {
        unsigned char c = (unsigned char)info->error_message[i];
        detail[i] = (c < 32 || c == '"' || c == '\\') ? ' ' : (char)c;
      }
      detail[i] = '\0';
    }
  }
  struct timespec now = {0, 0};
  clock_gettime(CLOCK_REALTIME, &now);
  char line[1024];
  int length = snprintf(line, sizeof(line),
    "{\"diagnostic\":\"%s\",\"time_ms\":%lld,\"pid\":%ld,"
    "\"thread\":\"%lu\",\"operation\":\"uiohook_to_js_event.napi_define_properties\","
    "\"status\":%d,\"status_name\":\"%s\",\"detail_status\":%d,"
    "\"engine_error_code\":%u,\"detail\":\"%s\","
    "\"event_category\":\"%s\",\"worker_running\":%s}\n",
    EXILED_DIAGNOSTIC_REVISION,
    (long long)now.tv_sec * 1000 + now.tv_nsec / 1000000,
    (long)getpid(), (unsigned long)pthread_self(),
    (int)status, exiled_status_name(status), (int)detail_status,
    engine_code, detail, category, running ? "true" : "false");
  if (length > 0) {
    size_t total = (size_t)length < sizeof(line) ? (size_t)length : sizeof(line) - 1;
    size_t sent = 0;
    while (sent < total) {
      ssize_t n = write(STDERR_FILENO, line + sent, total - sent);
      if (n > 0) sent += (size_t)n;
      else if (n < 0 && errno == EINTR) continue;
      else break;
    }
  }
  napi_fatal_error("uiohook_to_js_event", NAPI_AUTO_LENGTH,
                   "napi_define_properties", NAPI_AUTO_LENGTH);
}
#endif
