"""This module implements some "types" to be used for static (and eventually dynamical)
typing."""

from __future__ import annotations
from collections.abc import (
    Callable,
    Collection,
    Generator,
    Hashable,
    ItemsView,
    Iterable,
    Iterator,
    KeysView,
    Mapping,
    MutableMapping,
    Sized,
    Sequence,
    ValuesView,
)
from contextlib import AbstractContextManager
from typing import (
    Any,
    cast,
    ClassVar,
    Concatenate,
    Final,
    Generic,
    get_type_hints,
    Literal,
    NamedTuple,
    NewType,
    NoReturn,
    Optional,
    overload,
    Protocol,
    TextIO,
    TypedDict,
    TypeVar,
    TYPE_CHECKING,
    Union,
)
from typing_extensions import assert_never, Never, ParamSpec, Self, Unpack

import numpy
from numpy.typing import NDArray

if TYPE_CHECKING:
    from hydpy.core import modeltools
    from hydpy.core import parametertools

T_inv = TypeVar("T_inv")
T_co = TypeVar("T_co", covariant=True)
T_contra = TypeVar("T_contra", contravariant=True)
T1 = TypeVar("T1")
T2 = TypeVar("T2")
T3 = TypeVar("T3")

P_ = ParamSpec("P_")

Name = NewType("Name", str)
Name.__doc__ = """Type for strings that represent names."""


Float = TypeVar("Float", bound=float)

type NDArrayObject = NDArray[numpy.generic]
"""Array of arbitrary dimensionality and generic data type."""
type NDArrayFloat = NDArray[numpy.float64]
"""Array of arbitrary dimensionality containing floats."""
type NDArrayInt = NDArray[numpy.int64]
"""Array of arbitrary dimensionality containing integers."""
type NDArrayBool = NDArray[numpy.bool_]
"""Array of arbitrary dimensionality containing booleans."""

type ScalarInputFloat = float | numpy.floating[Any] | numpy.integer[Any] | numpy.bool_
"""Scalar value convertible to a float."""
type ScalarInputInt = int | numpy.integer[Any] | numpy.bool_
"""Scalar value convertible to an integer."""
type ScalarInputBool = bool | numpy.bool_
"""Scalar value convertible to a boolean."""

type DTypeInputFloat = numpy.dtype[
    numpy.floating[Any] | numpy.integer[Any] | numpy.bool_
]
"""Data type of arrays convertible to float arrays."""
type DTypeInputInt = numpy.dtype[numpy.integer[Any] | numpy.bool_]
"""Data type of arrays convertible to integer arrays."""
type DTypeInputBool = numpy.dtype[numpy.bool_]
"""Data type of arrays convertible to boolean arrays."""

type VectorObject = numpy.ndarray[tuple[int], numpy.dtype[numpy.generic]]
"""1-dimensional array of generic data type."""
type VectorFloat = numpy.ndarray[tuple[int], numpy.dtype[numpy.float64]]
"""1-dimensional array containing floats."""
type VectorInt = numpy.ndarray[tuple[int], numpy.dtype[numpy.int64]]
"""1-dimensional array containing integers."""
type VectorBool = numpy.ndarray[tuple[int], numpy.dtype[numpy.bool_]]
"""1-dimensional array containing booleans."""

type VectorInputObject = Sequence[object] | VectorObject
"""Values convertible to a 1-dimensional generic array."""
type VectorInputFloat = (
    Sequence[ScalarInputFloat] | numpy.ndarray[tuple[int], DTypeInputFloat]
)
"""Values convertible to a 1-dimensional float array."""
type VectorInputInt = (
    Sequence[ScalarInputInt] | numpy.ndarray[tuple[int], DTypeInputInt]
)
"""Values convertible to a 1-dimensional integer array."""
type VectorInputBool = (
    Sequence[ScalarInputBool] | numpy.ndarray[tuple[int], DTypeInputBool]
)
"""Values convertible to a 1-dimensional boolean array."""

type VectorInputCompleteObject = object | VectorInputObject
"""Values convertible to a 1-dimensional generic array, including scalars."""
type VectorInputCompleteFloat = ScalarInputFloat | VectorInputFloat
"""Values convertible to a 1-dimensional float array, including scalars."""
type VectorInputCompleteInt = ScalarInputInt | VectorInputInt
"""Values convertible to a 1-dimensional integer array, including scalars."""
type VectorInputCompleteBool = ScalarInputBool | VectorInputBool
"""Values convertible to a 1-dimensional boolean array, including scalars."""

type MatrixObject = numpy.ndarray[tuple[int, int], numpy.dtype[numpy.generic]]
"""2-dimensional array of generic data type."""
type MatrixFloat = numpy.ndarray[tuple[int, int], numpy.dtype[numpy.float64]]
"""2-dimensional array containing floats."""
type MatrixInt = numpy.ndarray[tuple[int, int], numpy.dtype[numpy.int64]]
"""2-dimensional array containing integers."""
type MatrixBool = numpy.ndarray[tuple[int, int], numpy.dtype[numpy.bool_]]
"""2-dimensional array containing booleans."""
type MatrixBytes = numpy.ndarray[tuple[int, int], numpy.dtype[numpy.bytes_]]
"""2-dimensional array containing bytes."""

type MatrixInputObject = Sequence[VectorInputObject] | MatrixObject
"""Values convertible to a 2-dimensional generic array."""
type MatrixInputFloat = (
    Sequence[VectorInputFloat] | numpy.ndarray[tuple[int, int], DTypeInputFloat]
)
"""Values convertible to a 2-dimensional float array."""
type MatrixInputInt = (
    Sequence[VectorInputInt] | numpy.ndarray[tuple[int, int], DTypeInputInt]
)
"""Values convertible to a 2-dimensional integer array."""
type MatrixInputBool = (
    Sequence[VectorInputBool] | numpy.ndarray[tuple[int, int], DTypeInputBool]
)
"""Values convertible to a 2-dimensional boolean array."""

type MatrixInputCompleteObject = object | MatrixInputObject
"""Values convertible to a 2-dimensional generic array, including scalars."""
type MatrixInputCompleteFloat = ScalarInputFloat | MatrixInputFloat
"""Values convertible to a 2-dimensional float array, including scalars."""
type MatrixInputCompleteInt = ScalarInputInt | MatrixInputInt
"""Values convertible to a 2-dimensional integer array, including scalars."""
type MatrixInputCompleteBool = ScalarInputBool | MatrixInputBool
"""Values convertible to a 2-dimensional boolean array, including scalars."""

type TensorObject = numpy.ndarray[tuple[int, int, int], numpy.dtype[numpy.generic]]
"""3-dimensional array of generic data type."""
type TensorFloat = numpy.ndarray[tuple[int, int, int], numpy.dtype[numpy.float64]]
"""3-dimensional array containing floats."""
type TensorInt = numpy.ndarray[tuple[int, int, int], numpy.dtype[numpy.int64]]
"""3-dimensional array containing integers."""
type TensorBool = numpy.ndarray[tuple[int, int, int], numpy.dtype[numpy.bool_]]
"""3-dimensional array containing booleans."""

type TensorInputObject = Sequence[MatrixInputObject] | TensorObject
"""Values convertible to a 3-dimensional generic array."""
type TensorInputFloat = (
    Sequence[MatrixInputFloat] | numpy.ndarray[tuple[int, int, int], DTypeInputFloat]
)
"""Values convertible to a 3-dimensional float array."""
type TensorInputInt = (
    Sequence[MatrixInputInt] | numpy.ndarray[tuple[int, int, int], DTypeInputInt]
)
"""Values convertible to a 3-dimensional integer array."""
type TensorInputBool = (
    Sequence[MatrixInputBool] | numpy.ndarray[tuple[int, int, int], DTypeInputBool]
)
"""Values convertible to a 3-dimensional boolean array."""

type TensorInputCompleteObject = object | TensorInputObject
"""Values convertible to a 3-dimensional generic array, including scalars."""
type TensorInputCompleteFloat = ScalarInputFloat | TensorInputFloat
"""Values convertible to a 3-dimensional float array, including scalars."""
type TensorInputCompleteInt = ScalarInputInt | TensorInputInt
"""Values convertible to a 3-dimensional integer array, including scalars."""
type TensorInputCompleteBool = ScalarInputBool | TensorInputBool
"""Values convertible to a 3-dimensional boolean array, including scalars."""

type NestedFloat = (
    ScalarInputFloat | NDArrayFloat | Mapping[str, NestedFloat] | Sequence[NestedFloat]
)
"""Floats, float arrays, or arbitrarily nested mappings and sequences of them."""

ArrayFloat = TypeVar("ArrayFloat", float, VectorFloat, MatrixFloat, TensorFloat)
ArrayFloatFlex = TypeVar(
    "ArrayFloatFlex",
    float,
    VectorFloat,
    MatrixFloat,
    TensorFloat,
    Union[float, VectorFloat],
    Union[float, MatrixFloat],
    Union[float, TensorFloat],
)
VectorFloatFlex = TypeVar("VectorFloatFlex", float, VectorFloat)

TM_co = TypeVar("TM_co", bound="modeltools.Model", covariant=True)
TOM_co = TypeVar("TOM_co", bound="modeltools.Model | None", covariant=True)
TG_co = TypeVar("TG_co", bound=str, covariant=True)  # G -> sequence group

type ConditionValue = float | NDArrayFloat
"""Value of a condition sequence (a float or a float array)."""


class FastAccessVector(Protocol[T_inv]):
    """A 1-dimensional array handled by a `fastaccess` object.

    HydPy's Mypy plugin applies this protocol to all 1-dimensional variables.  In
    contrast to Numpy's type stubs, indexing with an integer returns a scalar of the
    array's value type.
    """

    def __getitem__(self, index: int, /) -> T_inv: ...

    def __setitem__(self, index: int, value: T_inv, /) -> None: ...

    def __len__(self) -> int: ...


class FastAccessMatrix(Protocol[T_inv]):
    """A 2-dimensional array handled by a `fastaccess` object.

    HydPy's Mypy plugin applies this protocol to all 2-dimensional variables.  In
    contrast to Numpy's type stubs, indexing with a tuple of two integers returns a
    scalar of the array's value type, and indexing with a single integer returns a
    |FastAccessVector|.
    """

    @overload
    def __getitem__(self, index: tuple[int, int], /) -> T_inv: ...

    @overload
    def __getitem__(self, index: int, /) -> FastAccessVector[T_inv]: ...

    def __getitem__(
        self, index: tuple[int, int] | int, /
    ) -> T_inv | FastAccessVector[T_inv]: ...

    @overload
    def __setitem__(self, index: tuple[int, int], value: T_inv, /) -> None: ...

    @overload
    def __setitem__(self, index: int, value: FastAccessVector[T_inv], /) -> None: ...

    def __setitem__(
        self, index: tuple[int, int] | int, value: T_inv | FastAccessVector[T_inv], /
    ) -> None: ...

    def __len__(self) -> int: ...


class FastAccessTensor(Protocol[T_inv]):
    """A 3-dimensional array handled by a `fastaccess` object or a Cython extension
    class.

    Indexing with a tuple of three integers returns a scalar of the array's value type,
    and indexing with a single integer returns a |FastAccessMatrix|.
    """

    @overload
    def __getitem__(self, index: tuple[int, int, int], /) -> T_inv: ...

    @overload
    def __getitem__(self, index: int, /) -> FastAccessMatrix[T_inv]: ...

    def __getitem__(
        self, index: tuple[int, int, int] | int, /
    ) -> T_inv | FastAccessMatrix[T_inv]: ...

    @overload
    def __setitem__(self, index: tuple[int, int, int], value: T_inv, /) -> None: ...

    @overload
    def __setitem__(self, index: int, value: FastAccessMatrix[T_inv], /) -> None: ...

    def __setitem__(
        self,
        index: tuple[int, int, int] | int,
        value: T_inv | FastAccessMatrix[T_inv],
        /,
    ) -> None: ...

    def __len__(self) -> int: ...


class ConditionsGroup(Protocol[TM_co, TG_co]):
    """The values of all condition sequences of a specific group (e.g. `states`) of a
    specific model instance, accessible via the sequences' names.

    The type parameters (the model type and the group name) only serve to allow HydPy's
    Mypy plugin to determine the actual type of each condition value.
    """

    def __getitem__(self, key: str, /) -> ConditionValue: ...

    def __setitem__(self, key: str, value: ConditionValue, /) -> None: ...

    def __iter__(self) -> Iterator[str]: ...

    def __len__(self) -> int: ...

    def __contains__(self, key: object, /) -> bool: ...

    def keys(self) -> KeysView[str]:
        """Return the names of all entries."""

    def values(self) -> ValuesView[ConditionValue]:
        """Return all entries."""

    def items(self) -> ItemsView[str, ConditionValue]:
        """Return all (name, entry) pairs."""


class ConditionsSubmodel(Protocol[TM_co]):
    """The values of all condition sequences of a specific model instance, accessible
    via the sequence groups' names (e.g. `states`).

    The type parameter (the model type) only serves to allow HydPy's Mypy plugin to
    determine the actual type of each condition value.
    """

    def __getitem__(self, key: str, /) -> ConditionsGroup[TM_co, str]: ...

    def __iter__(self) -> Iterator[str]: ...

    def __len__(self) -> int: ...

    def __contains__(self, key: object, /) -> bool: ...

    def keys(self) -> KeysView[str]:
        """Return the names of all entries."""

    def values(self) -> ValuesView[ConditionsGroup[TM_co, str]]:
        """Return all entries."""

    def items(self) -> ItemsView[str, ConditionsGroup[TM_co, str]]:
        """Return all (name, entry) pairs."""


class ConditionsModel(Protocol[TM_co]):
    """The values of all condition sequences of a specific main model instance and its
    submodels, accessible via the submodels' (dotted) names (e.g. `model` or
    `model.rconcmodel`).

    The type parameter (the main model type) only serves to allow HydPy's Mypy plugin
    to determine the actual type of each condition value.
    """

    def __getitem__(self, key: str, /) -> ConditionsSubmodel[modeltools.Model]: ...

    def __iter__(self) -> Iterator[str]: ...

    def __len__(self) -> int: ...

    def __contains__(self, key: object, /) -> bool: ...

    def keys(self) -> KeysView[str]:
        """Return the names of all entries."""

    def values(self) -> ValuesView[ConditionsSubmodel[modeltools.Model]]:
        """Return all entries."""

    def items(self) -> ItemsView[str, ConditionsSubmodel[modeltools.Model]]:
        """Return all (name, entry) pairs."""


type Conditions = dict[str, "ConditionsModel[modeltools.Model]"]
"""The condition values of the models of multiple elements, accessible via the element
names."""

type TypeNDIM = int
"""Type of the `NDIM` attribute of variables (their dimensionality)."""
type TypeTYPE = type[float | int | bool]
"""Type of the `TYPE` attribute of variables (their value type)."""
type TypeSPAN = tuple[int | float | bool | None, int | float | bool | None]
"""Type of the `SPAN` attribute of variables (their lower and upper boundaries)."""
type TypeINIT = int | float | bool | None
"""Type of the `INIT` attribute of variables (their initial value)."""
type TypeTIME = bool | None
"""Type of the `TIME` attribute of parameters (how their values relate to the step
size)."""
type TypeNUMERIC = bool
"""Type of the `NUMERIC` attribute of sequences (whether numerical integration
algorithms handle them)."""

# The following type aliases are broad placeholders for typing different aspects of
# |Variable| subclasses, which different hooks of HydPy's Mypy plugin narrow:
type GeneralHook = Any
"""Values of a variable (for example, its `value` or `series`).

The actual type depends on the variable's dimensionality and type and can be narrowed
by HydPy's Mypy plugin.
"""
type ShapeHookGet = tuple[int, ...]
"""Shape of a variable, as returned by its `shape` property.

The actual tuple length depends on the variable's dimensionality and can be narrowed
by HydPy's Mypy plugin.
"""
type ShapeHookSet = int | tuple[int, ...]
"""Shape of a variable, as accepted by its `shape` property.

The actual type depends on the variable's dimensionality and can be narrowed by
HydPy's Mypy plugin.
"""
type CallHook = (
    ScalarInputFloat | VectorInputFloat | MatrixInputFloat | TensorInputFloat
)
"""Values accepted when calling a variable.

The actual types depend on the variable's dimensionality and type and can be narrowed
by HydPy's Mypy plugin.
"""
type TrimHook = CallHook | None
"""Lower or upper boundary accepted by the `trim` method of a variable.

The actual types depend on the variable's dimensionality and type and can be narrowed
by HydPy's Mypy plugin.  |None| means using the default boundary, which usually stems
from the variable's `SPAN` attribute but may depend on other variables.
"""
type ArrayHook = NDArray[Any]
"""Array returned by the `__array__` method of a variable.

The actual type depends on the variable's dimensionality and type and can be narrowed
by HydPy's Mypy plugin.
"""


class SharableConfiguration(TypedDict):
    """Specification of the configuration data that main models can share with their
    submodels."""

    landtype_constants: parametertools.Constants | None
    """Land cover type-related constants."""
    soiltype_constants: parametertools.Constants | None
    """Soil type-related constants."""
    landtype_refindices: parametertools.NameParameter | None
    """Reference to a land cover type-related index parameter."""
    soiltype_refindices: parametertools.NameParameter | None
    """Reference to a soil type-related index parameter."""
    refweights: parametertools.Parameter | None
    """Reference to a weighting parameter (probably handling the size of some 
    computational subunits like the area of hydrological response units)."""


type DeployMode = Literal[
    "newsim",
    "oldsim",
    "obs",
    "obs_newsim",
    "obs_oldsim",
    "oldsim_bi",
    "obs_bi",
    "obs_oldsim_bi",
    "newsim_update",
    "obs_newsim_update",
]
"""Modes for deploying a node (see |Node.deploymode|)."""

type LineStyle = Literal["-", "--", "-.", ":", "solid", "dashed", "dashdot", "dotted"]
"""Line styles supported for plotting time series."""
type StepSize = Literal["daily", "d", "monthly", "m", "yearly", "y"]
"""Step sizes supported for aggregating time series before plotting."""


class CyParametersProtocol(Protocol):
    """The protocol for the `parameters` attribute of Cython extension classes.

    Class |Cythonizer| generates the actual, model-specific implementations
    automatically.
    """


class CySequencesProtocol(Protocol):
    """The protocol for the `sequences` attribute of Cython extension classes.

    Class |Cythonizer| generates the actual, model-specific implementations
    automatically.
    """


class CyModelProtocol(Protocol):
    """The protocol of Cython extension classes for defining efficient model
    implementations.

    Class |Cythonizer| generates the actual, model-specific implementations
    automatically.
    """

    idx_sim: int
    parameters: CyParametersProtocol
    sequences: CySequencesProtocol


class CySubstepModelProtocol(CyModelProtocol):
    """The protocol of Cython extension classes for defining efficient model
    implementations compatible with class |SubstepModel|.

    Class |Cythonizer| generates the actual, model-specific implementations
    automatically.
    """

    timeleft: float
    """The time left within the current simulation step [s]."""


type SeriesFileType = Literal["npy", "asc", "nc"]
"""File types supported for reading and writing time series (see
|OptionPropertySeriesFileType|)."""
type SeriesAggregationType = Literal["none", "mean"]
"""Supported modes for aggregating time series (see
|OptionPropertySeriesAggregation|)."""
type SeriesConventionType = Literal["model-specific", "HydPy"]
"""Supported naming conventions for reading input time series (see
|OptionPropertySeriesConvention|)."""
type SimulationModeType = Literal["historical", "forecast"]
"""Supported simulation modes (see |OptionPropertySimulationMode|)."""

l1: Literal[1] = 1

type MethodGroup = Literal[
    "RECEIVER_METHODS",
    "INLET_METHODS",
    "OBSERVER_METHODS",
    "RUN_METHODS",
    "PART_ODE_METHODS",
    "FULL_ODE_METHODS",
    "POST_ODE_METHODS",
    "ADD_METHODS",
    "INTERFACE_METHODS",
    "OUTLET_METHODS",
    "SENDER_METHODS",
]
"""Names of the method groups of models."""

type LinkInputOutputSequenceGroup = Literal[
    "inlets", "outlets", "observers", "receivers", "senders", "inputs", "outputs"
]
"""Names of all node groups of elements."""

type LinkInputSequenceGroup = Literal[
    "inlets", "outlets", "observers", "receivers", "senders", "inputs"
]
"""Names of all node groups of elements except `outputs`."""

__all__ = [
    "AbstractContextManager",
    "Any",
    "ArrayFloat",
    "ArrayFloatFlex",
    "ArrayHook",
    "assert_never",
    "Callable",
    "CallHook",
    "cast",
    "Concatenate",
    "ClassVar",
    "Collection",
    "Conditions",
    "ConditionsGroup",
    "ConditionsModel",
    "ConditionsSubmodel",
    "ConditionValue",
    "CyModelProtocol",
    "CySubstepModelProtocol",
    "DeployMode",
    "DTypeInputBool",
    "DTypeInputFloat",
    "DTypeInputInt",
    "FastAccessMatrix",
    "FastAccessTensor",
    "FastAccessVector",
    "Final",
    "Float",
    "GeneralHook",
    "Generator",
    "Generic",
    "get_type_hints",
    "Hashable",
    "Iterable",
    "Iterator",
    "LineStyle",
    "LinkInputOutputSequenceGroup",
    "LinkInputSequenceGroup",
    "Literal",
    "l1",
    "Mapping",
    "MatrixBool",
    "MatrixBytes",
    "MatrixFloat",
    "MatrixInputBool",
    "MatrixInputCompleteBool",
    "MatrixInputCompleteFloat",
    "MatrixInputCompleteInt",
    "MatrixInputCompleteObject",
    "MatrixInputFloat",
    "MatrixInputInt",
    "MatrixInputObject",
    "MatrixInt",
    "MatrixObject",
    "MethodGroup",
    "MutableMapping",
    "Name",
    "NamedTuple",
    "NDArray",
    "NDArrayBool",
    "NDArrayFloat",
    "NDArrayInt",
    "NDArrayObject",
    "NestedFloat",
    "Never",
    "NewType",
    "NoReturn",
    "Optional",
    "overload",
    "P_",
    "ParamSpec",
    "Protocol",
    "ScalarInputBool",
    "ScalarInputFloat",
    "ScalarInputInt",
    "ShapeHookGet",
    "ShapeHookSet",
    "Self",
    "SeriesAggregationType",
    "SeriesConventionType",
    "SeriesFileType",
    "Sequence",
    "SharableConfiguration",
    "SimulationModeType",
    "Sized",
    "StepSize",
    "T_inv",
    "T_co",
    "T_contra",
    "T1",
    "T2",
    "T3",
    "TensorBool",
    "TensorFloat",
    "TensorInputBool",
    "TensorInputCompleteBool",
    "TensorInputCompleteFloat",
    "TensorInputCompleteInt",
    "TensorInputCompleteObject",
    "TensorInputFloat",
    "TensorInputInt",
    "TensorInputObject",
    "TensorInt",
    "TensorObject",
    "TextIO",
    "TM_co",
    "TOM_co",
    "TrimHook",
    "TypeINIT",
    "TypeNDIM",
    "TypeNUMERIC",
    "TypeSPAN",
    "TypeTIME",
    "TypeTYPE",
    "TypeVar",
    "TypedDict",
    "TYPE_CHECKING",
    "Union",
    "Unpack",
    "VectorBool",
    "VectorFloat",
    "VectorFloatFlex",
    "VectorInputBool",
    "VectorInputCompleteBool",
    "VectorInputCompleteFloat",
    "VectorInputCompleteInt",
    "VectorInputCompleteObject",
    "VectorInputFloat",
    "VectorInputInt",
    "VectorInputObject",
    "VectorInt",
    "VectorObject",
]
