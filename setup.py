from setuptools import setup, Extension

setup(
    name = 'cfaulthandler',
    version = '1.1',
    description = 'Like faulthandler, but also prints C backtraces',
    ext_modules = [
        Extension(
            'cfaulthandler',
            sources = ['cfaulthandler.c'],
        ),
    ],
    # cfaulthandler calls a few internal functions of the interpreter that
    # faulthandler itself uses (symbols such as _Py_DumpTracebackThreads).
    # They are stable across 3.11-3.14, and everything else that changed in
    # between is handled by the compatibility layer at the top of
    # cfaulthandler.c. Tested on CPython 3.11 and 3.14 on Linux; other
    # versions in this range are expected to work.
    python_requires = '>=3.11',
    classifiers = [
        'Programming Language :: Python :: 3',
        'Programming Language :: Python :: 3.11',
        'Programming Language :: Python :: 3.12',
        'Programming Language :: Python :: 3.13',
        'Programming Language :: Python :: 3.14',
        'Operating System :: POSIX :: Linux',
        'Topic :: Software Development :: Debuggers',
    ],
)
