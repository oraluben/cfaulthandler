`cfaulthandler` is like Python's [faulthandler](https://docs.python.org/3/library/faulthandler.html) module, but also prints the C backtrace. This is helpful when debugging extension modules. Of course, one can also look at the core dump; but sometimes the core dump is inconvenient or unavailable.

## Installation

To install `cfaulthandler`: Download the source code and run `python setup.py install`.

`cfaulthandler` requires Python 3.11 or newer. It has only been tested on Linux; other OSes may or may not work.

## Python version support (3.11 – 3.14)

* **Python 3.11, 3.12, 3.13** — the original implementation: the module installs its own
  signal handlers and prints the Python traceback followed by the C backtrace
  (`Current thread's C call stack`). This is the code path the fork shipped for 3.11; on
  3.12/3.13 it only differs by two helpers that became public under new names in 3.13
  (`PyLong_AsInt`, `PyThreadState_GetUnchecked`). Re-verified while making this port on
  CPython 3.11.1 and 3.12.13 (the latter exercises the same code path 3.13 uses, as it only
  renames those two helpers).
* **Python 3.14+** — the module forwards its API to the interpreter's built-in
  `faulthandler`. CPython 3.14 rewrote the stack dumper, moved it into interpreter-internal
  headers and stopped exporting it, so a third-party extension can no longer print Python
  tracebacks from a signal handler; at the same time the built-in module gained this fork's
  features (it now prints a native `C stack trace` right after the Python traceback, and
  provides `dump_c_stack()`, `unregister()` and `_fatal_error_c_thread()`). All public names
  of this module (`enable`, `disable`, `is_enabled`, `dump_traceback`,
  `dump_traceback_later`, `cancel_dump_traceback_later`, `register`, `unregister`) behave as
  before and produce both stacks. Verified on CPython 3.14.9 (Linux x86_64).

### What changed for 3.14 (and why this is not just a type rename)

Checked with `nm -D libpython3.14.so`: of the internal functions the 3.11-era code relied
on, only `_Py_write_noraise` is still exported. `_Py_DumpTracebackThreads`,
  `_Py_DumpTraceback`, `_Py_DumpExtensionModules` and `_Py_DumpHexadecimal` became local
symbols, and the new dumper exports only `_Py_InitDumpStack()` / `_Py_DumpStack(fd)` —
which prints the *native* stack of the calling thread. The PyTime helpers used by
`dump_traceback_later` (`_PyTime_FromSecondsObject`, `_PyTime_AsMicroseconds`,
`_PyTime_ROUND_TIMEOUT`) also moved to internal headers, and `Py_ARRAY_LENGTH()` now
contains a build-time type assertion that cannot initialize a static variable.
Plain C type fixes therefore still leave the extension unloadable
(`undefined symbol: _Py_DumpTraceback`); forwarding to the built-in module is the
supported way to get Python + C stacks on 3.14+.

## Example
Intentionally triggering a segfault for demonstration purposes:
```
>>> import cfaulthandler, ctypes
>>> cfaulthandler.enable()
>>> ctypes.string_at(0)
Fatal Python error: Segmentation fault

Current thread 0x00007fba46dfb000 (most recent call first):
  File "/usr/lib/python3.11/ctypes/__init__.py", line 519 in string_at
  File "<stdin>", line 1 in <module>

Current thread's C call stack (most recent call first):
/usr/lib/python3.11/lib-dynload/cfaulthandler.cpython-311-x86_64-linux-gnu.so(+0x2c81)[0x7fba46c91c81]
/usr/lib/python3.11/lib-dynload/cfaulthandler.cpython-311-x86_64-linux-gnu.so(+0x2e1b)[0x7fba46c91e1b]
/lib/x86_64-linux-gnu/libc.so.6(+0x42520)[0x7fba46a42520]
/lib/x86_64-linux-gnu/libc.so.6(+0x19d9bd)[0x7fba46b9d9bd]
/usr/lib/python3.11/lib-dynload/_ctypes.cpython-311-x86_64-linux-gnu.so(+0xec2c)[0x7fba46986c2c]
/lib/x86_64-linux-gnu/libffi.so.8(+0x7e2e)[0x7fba46c89e2e]
/lib/x86_64-linux-gnu/libffi.so.8(+0x4493)[0x7fba46c86493]
/usr/lib/python3.11/lib-dynload/_ctypes.cpython-311-x86_64-linux-gnu.so(+0x1475f)[0x7fba4698c75f]
/usr/lib/python3.11/lib-dynload/_ctypes.cpython-311-x86_64-linux-gnu.so(+0x13da2)[0x7fba4698bda2]
python3.11(_PyObject_MakeTpCall+0x22c)[0x4e75dc]
python3.11(_PyEval_EvalFrameDefault+0x8f2)[0x4fb152]
...

Extension modules: cfaulthandler (total: 1)
Segmentation fault (core dumped)
```
You may want to run `addr2line` on the resulting addresses, to identify the exact line in the C file. For example:
```
$ addr2line -e /usr/lib/python3.11/lib-dynload/_ctypes.cpython-311-x86_64-linux-gnu.so +0xec2c
./build-static/./Modules/_ctypes/_ctypes.c:5544
```

### Example output on Python 3.14

The same program as above (`cfaulthandler.enable(); ctypes.string_at(0)`) run with this
version on CPython 3.14.9 shows the Python traceback and the interpreter's native stack
(3.11/3.12 instead print `Current thread's C call stack` with raw addresses, as in the
example above):

```
Fatal Python error: Segmentation fault

Current thread 0x000079892afc6740 [python] (most recent call first):
  File "/tmp/demo.py", line 4 in <module>

Current thread's C stack trace (most recent call first):
  Binary file "python", at _Py_DumpStack+0x30 [0x12b01f0]
  Binary file "python" [0x131f5db]
  Binary file "/lib/x86_64-linux-gnu/libc.so.6", at +0x45330 [0x79892b00e330]
  ...

Extension modules: cfaulthandler (total: 1)
```
