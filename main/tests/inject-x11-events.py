"""Generate input only on the explicitly selected isolated test display."""
import ctypes as c
import os
import time

assert os.environ.get('EXILED_TEST_DISPLAY') == os.environ.get('DISPLAY')
assert os.environ.get('EXILED_TEST_DISPLAY'), 'An isolated display is required'
x11 = c.CDLL('libX11.so.6')
xtst = c.CDLL('libXtst.so.6')
x11.XOpenDisplay.restype = c.c_void_p
x11.XOpenDisplay.argtypes = [c.c_char_p]
x11.XSync.argtypes = [c.c_void_p, c.c_int]
x11.XCloseDisplay.argtypes = [c.c_void_p]
xtst.XTestFakeKeyEvent.argtypes = [c.c_void_p, c.c_uint, c.c_int, c.c_ulong]
xtst.XTestFakeMotionEvent.argtypes = [c.c_void_p, c.c_int, c.c_int, c.c_int, c.c_ulong]
display = x11.XOpenDisplay(None)
assert display
for i in range(100):
    xtst.XTestFakeKeyEvent(display, 38, 1, 0)
    xtst.XTestFakeKeyEvent(display, 38, 0, 0)
    xtst.XTestFakeMotionEvent(display, 0, 100 + i, 100 + i, 0)
x11.XSync(display, 0)
# Let the native worker enqueue while the parent JS thread is blocked in spawnSync.
time.sleep(0.2)
x11.XCloseDisplay(display)
