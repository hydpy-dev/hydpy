"""This Cython module provides fast mathematical helper functions.

We define the complete implementations here to allow inlining in other modules.
"""

from libc.math cimport sqrt

cpdef inline double power2(double x) noexcept nogil:
    return x * x

cpdef inline double power3(double x) noexcept nogil:
    return x * x * x

cpdef inline double power4(double x) noexcept nogil:
    cdef double x2 = x * x
    return x2 * x2

cpdef inline double power10(double x) noexcept nogil:
    return power2(power4(x) * x)

cpdef inline double root2(double x) noexcept nogil:
    return sqrt(x)

cpdef inline double root4(double x) noexcept nogil:
    return sqrt(sqrt(x))
