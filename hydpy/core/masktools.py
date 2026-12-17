"""This module implements masking features to define which entries of |Parameter| or
|Sequence_| arrays are relevant and which are not."""

from __future__ import annotations
import inspect

import numpy

from hydpy import config
from hydpy.core import exceptiontools
from hydpy.core import objecttools

# from hydpy.core import parametertools    actual import below
from hydpy.core.typingtools import *

if TYPE_CHECKING:
    from hydpy.core import variabletools
    from hydpy.core import parametertools


type MaskInput = NDArrayBool | VectorInputBool | MatrixInputBool | TensorInputBool
"""Boolean array or (nested) sequence of booleans that defines the entries of a new
|BaseMask| object."""

type MaskKey = str | type[BaseMask]
"""Name or type of a mask, as accepted when indexing |Masks| objects."""


class BaseMask(numpy.ndarray[Any, numpy.dtype[numpy.bool_]]):
    """Base class for defining |CustomMask| and |DefaultMask| classes."""

    name: str

    def __new__(cls, array: MaskInput | None = None, doc: str | None = None) -> Self:
        self = cls.array2mask(array)
        self.__doc__ = doc
        return self

    def __init_subclass__(cls) -> None:
        cls.name = cls.__name__.lower()

    @classmethod
    def array2mask(cls, array: MaskInput | None = None) -> Self:
        """Create a new mask object based on the given |numpy.ndarray| and return it."""
        if array is None:
            return numpy.ndarray.__new__(cls, 0, dtype=bool)
        return numpy.asarray(array, dtype=bool).view(cls)

    def __repr__(self) -> str:  # ToDo: required?
        return numpy.ndarray.__repr__(self).replace(", dtype=bool", "")


class CustomMask(BaseMask):
    """Mask that awaits one sets all |bool| values manually.

    Class |CustomMask| is the most basic applicable mask and provides no special
    features except for allowing its |bool| values to be defined manually.  Use it
    when you require a masking behaviour not captured by an available mask.

    Like the more advanced masks, |CustomMask| can work via Python's descriptor
    protocol, but it is primarily thought to be applied directly:

    >>> from hydpy.core.masktools import CustomMask
    >>> mask1 = CustomMask([[True, False, False],
    ...                     [True, False, False]])

    Note that calling any mask object (not only those of type |CustomMask|) returns a
    new mask without changing the existing one.

    >>> mask2 = mask1([[False, True, False],
    ...                [False, True, False]])
    >>> mask1
    CustomMask([[ True, False, False],
                [ True, False, False]])
    >>> mask2
    CustomMask([[False,  True, False],
                [False,  True, False]])

    All masks stem from |numpy.ndarray|.  Here are some useful examples of working with
    them:

    >>> mask3 = mask1 + mask2
    >>> mask3
    CustomMask([[ True,  True, False],
                [ True,  True, False]])
    >>> mask3 ^ mask1
    CustomMask([[False,  True, False],
                [False,  True, False]])
    >>> ~mask3
    CustomMask([[False, False,  True],
                [False, False,  True]])
    >>> mask1 & mask2
    CustomMask([[False, False, False],
                [False, False, False]])

    Use the `in` operator to check if a mask defines a subset of another:

    >>> mask1 in mask3
    True
    >>> mask3 in mask1
    False

    The `in` operator also accepts (nested) tuples, which it interprets as boolean masks
    instead of as multidimensional indices:

    >>> ((True, False, False), (True, False, False)) in mask3
    True
    >>> ((False, False, True), (False, False, False)) in mask3
    False
    """

    def __call__(
        self, bools: VectorInputBool | MatrixInputBool | TensorInputBool
    ) -> Self:
        return type(self)(bools)

    def __contains__(
        self,
        other: VectorInputBool | MatrixInputBool | TensorInputBool,  # type: ignore[override]  # pylint: disable=line-too-long
    ) -> bool:
        return bool(numpy.all(self[numpy.asarray(other, dtype=bool)]))


class DefaultMask(BaseMask):
    """A mask with all entries being |True| of the same shape as its master |Variable|
    object.

    See the documentation on class |CustomMask| for the basic usage of class
    |DefaultMask|.

    The following example shows how to apply |DefaultMask| via Python's descriptor
    protocol, which should be the common situation:

    >>> from hydpy.core.parametertools import Parameter
    >>> from hydpy.core.masktools import DefaultMask
    >>> class Par1(Parameter):
    ...     NDIM = 2
    ...     TYPE = float
    ...     shape = (2, 3)
    ...     defaultmask = DefaultMask()
    >>> Par1(None).defaultmask
    DefaultMask([[ True,  True,  True],
                 [ True,  True,  True]])

    Alternatively, you can directly connect a |DefaultMask| with a |Variable| object:

    >>> class Par2(Parameter):
    ...     NDIM = 2
    ...     TYPE = float
    ...     shape = (2,)
    >>> mask = DefaultMask(Par2(None))
    >>> mask
    DefaultMask([ True,  True])
    """

    variable: variabletools.Variable | None

    def __new__(
        cls, variable: variabletools.Variable | None = None, doc: str | None = None
    ) -> Self:
        if variable is None:
            self = super().__new__(cls)
        else:
            self = cls.new(variable)
        self.__doc__ = doc
        self.variable = variable
        return self

    def __get__(
        self,
        obj: variabletools.Variable | None,
        type_: type[variabletools.Variable] | None,
    ) -> Self:
        if (obj is None) or (self.variable is not None):
            return self
        return type(self)(obj)

    def __call__(self) -> Self:
        return type(self)(self.variable)

    def __contains__(self, other: NDArrayBool) -> bool:  # type: ignore[override]
        return bool(numpy.all(self()[other]))

    @classmethod
    def new(cls, variable: variabletools.Variable) -> Self:
        """Return a new |DefaultMask| object associated with the given |Variable|
        object."""
        return cls.array2mask(numpy.full(variable.shape, True))


class IndexMask(DefaultMask):
    """A mask that adapts to different kinds of model-specific information.

    |IndexMask| must be subclassed.  See the masks |hland_masks.Complete| and
    |hland_masks.Soil| of base model |hland| for two concrete example classes, which
    are members of the parameter classes |hland_parameters.ParameterComplete| and
    |hland_parameters.ParameterSoil|.  The documentation on these parameter classes
    provides some application examples.  Further, see the documentation on class
    |CustomMask| for the basic usage of class |DefaultMask|.
    """

    relevant: tuple[int, ...]
    """The integer values that are relevant to the referenced index parameter."""
    variable: variabletools.Variable
    """The variable for which |IndexMask| determines the relevant entries."""

    @classmethod
    def new(cls, variable: variabletools.Variable) -> Self:
        """Return a properly prepared |IndexMask| object.

        If an |IndexMask| relies on a "reference index parameter", one must prepare this
        parameter before the mask is usable:

        >>> from hydpy.models.hland import *
        >>> parameterstep()
        >>> states.sm.mask
        Traceback (most recent call last):
        ...
        RuntimeError: The mask of parameter `sm` of element `?` cannot be determined \
as long as parameter `zonetype` is not prepared properly.

        >>> nmbzones(4)
        >>> zonetype(FIELD, FOREST, ILAKE, GLACIER)
        >>> states.sm.mask
        Soil([ True,  True, False, False])

        If the shape of the |IndexMask.refindices| parameter is zero (which is not
        allowed for |hland|), the returned mask is empty:

        >>> zonetype.shape = 0
        >>> states.shape = 0
        >>> states.sm.mask
        Soil([])
        """
        if (indices := cls.get_refindices(variable)) is None:
            mask = cls.array2mask(
                numpy.full(variable.valuevector.shape, config.NP_BOOL)
            )
        else:
            values = exceptiontools.getattr_(indices, "values", None)
            if (values is None) or ((len(values) > 0) and (numpy.min(values) < 1)):
                raise RuntimeError(
                    f"The mask of parameter {objecttools.elementphrase(variable)} "
                    f"cannot be determined as long as parameter `{indices.name}` is "
                    f"not prepared properly."
                )
            if isinstance(variable, parametertools.ZipParameter) and (
                variable.relevant is not None
            ):
                relevant = variable.relevant
            else:
                relevant = cls.relevant
            mask = cls.array2mask(numpy.isin(indices.values, relevant))
        if (refinement := cls.get_refinement(variable)) is not None:
            mask[~refinement.values] = False
        return mask

    @classmethod
    def get_refindices(
        cls, variable: variabletools.Variable
    ) -> parametertools.NameParameter | None:
        """If available, return the |Parameter| object to determine which entries of
        |IndexMask| must be |True| and which |False|.

        The given `variable` must be the concrete |Variable| object the |IndexMask| is
        responsible for.

        Needs to be overwritten by subclasses:

        >>> from hydpy.core.parametertools import Parameter
        >>> from hydpy.core.masktools import IndexMask
        >>> class Par(Parameter):
        ...     NDIM = 2
        ...     TYPE = float
        ...     mask = IndexMask()
        >>> Par(None).mask
        Traceback (most recent call last):
        ...
        NotImplementedError: Method `get_refindices` of class `IndexMask` must be \
overridden, which is not the case for class `IndexMask`.
        """
        raise NotImplementedError(
            f"Method `get_refindices` of class `IndexMask` must be overridden, which "
            f"is not the case for class `{cls.__name__}`."
        )

    @property
    def refindices(self) -> parametertools.NameParameter:
        """|Parameter| object for determining which entries of |IndexMask| are |True|
        and which |False|.

        Property |IndexMask.refindices| raises the following error if an |IndexMask| is
        not connected to a referenced index parameter:

        >>> from hydpy.core.masktools import IndexMask
        >>> class IM(IndexMask):
        ...     def get_refindices(cls, variable):
        ...         return None
        >>> IM().refindices
        Traceback (most recent call last):
        ...
        NotImplementedError: The index mask IM is not connected to a referenced index \
parameter.
        """
        refindices = self.get_refindices(self.variable)
        if refindices is None:
            raise NotImplementedError(
                f"The index mask {type(self).__name__} is not connected to a "
                "referenced index parameter."
            )
        return refindices

    @staticmethod
    def get_refinement(
        variable: variabletools.Variable,  # pylint: disable=unused-argument
    ) -> variabletools.Variable | None:
        """If available, return a boolean variable for selecting only the relevant
        entries of the considered variable."""
        return None

    @property
    def refinement(self) -> variabletools.Variable | None:
        """If available, a boolean variable for selecting only the relevant entries of
        the considered variable."""
        return self.get_refinement(self.variable)

    def narrow_relevant(self, relevant: tuple[int, ...] | None = None) -> set[int]:
        """Return a |set| of all currently relevant constants."""
        if relevant is None:
            relevant = self.relevant
        values = self.refindices.values
        if (refinement := self.refinement) is not None:
            values = values[refinement.values]
        return set(values).intersection(relevant)


class SubmodelIndexMask(IndexMask):
    """|IndexMask| version for submodels."""

    @classmethod
    def get_refindices(
        cls, variable: variabletools.Variable
    ) -> parametertools.NameParameter | None:
        """If available, return the |Parameter| object to determine which entries of
        |SubmodelIndexMask| must be |True| and which |False|.

        For |ZipParameter| objects, |SubmodelIndexMask| tries to return the currently
        handled |ZipParameter.refindices| parameter instance and returns |None| for all
        other |Variable| subclasses.
        """
        if isinstance(variable, parametertools.ZipParameter):
            if (refindices := variable.refindices) is None:
                raise RuntimeError(
                    f"Variable {objecttools.elementphrase(variable)} does currently "
                    f"not reference an instance-specific index parameter."
                )
            return refindices
        return None


class Masks:
    """Base class for handling groups of masks.

    |Masks| subclasses are basically just containers, which are defined similar as
    |SubParameters| and |SubSequences| subclasses:

    >>> from hydpy.core.masktools import Masks
    >>> from hydpy.core.masktools import IndexMask, DefaultMask, CustomMask
    >>> class Masks(Masks):
    ...     CLASSES = (IndexMask, DefaultMask)
    >>> masks = Masks()

    The contained mask classes are available via attribute access in lower case letters:

    >>> masks
    indexmask of module hydpy.core.masktools
    defaultmask of module hydpy.core.masktools
    >>> masks.indexmask is IndexMask
    True
    >>> "indexmask" in dir(masks)
    True

    The `in` operator accepts strings (in whatever case) and mask classes:

    >>> IndexMask in masks
    True
    >>> CustomMask in masks
    False
    >>> "IndexMask" in masks
    True
    >>> "indexmask" in masks
    True
    >>> "mask" in masks
    False

    Mask objects and other types are not accepted:

    >>> IndexMask() in masks
    Traceback (most recent call last):
    ...
    TypeError: While trying to check if key `IndexMask([])` defines an available \
mask, the following error occurred: The given key is neither a string nor a mask type.
    >>> 1 in masks
    Traceback (most recent call last):
    ...
    TypeError: While trying to check if key `1` defines an available mask, the \
following error occurred: The given key is neither a string nor a mask type.

    Item access accepts the same keys:

    >>> masks["IndexMask"] is IndexMask
    True
    >>> masks["indexmask"] is IndexMask
    True
    >>> masks[IndexMask] is IndexMask
    True
    >>> masks[CustomMask]
    Traceback (most recent call last):
    ...
    KeyError: 'No mask named `custommask` available.'
    >>> masks["test"]
    Traceback (most recent call last):
    ...
    KeyError: 'No mask named `test` available.'
    >>> masks["name"]
    Traceback (most recent call last):
    ...
    KeyError: 'No mask named `name` available.'
    >>> masks[1]
    Traceback (most recent call last):
    ...
    TypeError: While trying to retrieve a mask based on key `1`, the following error \
occurred: The given key is neither a string nor a mask type.

    Mask objects are not accepted:

    >>> masks[IndexMask()]
    Traceback (most recent call last):
    ...
    TypeError: While trying to retrieve a mask based on key `IndexMask([])`, the \
following error occurred: The given key is neither a string nor a mask type.
    """

    CLASSES: tuple[type[DefaultMask], ...] = ()

    def __init__(self) -> None:
        for cls in self.CLASSES:
            setattr(self, cls.__name__.lower(), cls)

    @property
    def name(self) -> Literal["masks"]:
        """`masks`

        >>> from hydpy.core.masktools import Masks
        >>> Masks().name
        'masks'
        """
        return "masks"

    def __iter__(self) -> Iterator[type[DefaultMask]]:
        for cls in self.CLASSES:
            yield getattr(self, cls.__name__.lower())

    @staticmethod
    def _get_name(key: object) -> str:
        if isinstance(key, str):
            return key.lower()
        if inspect.isclass(key) and issubclass(key, BaseMask):
            return key.__name__.lower()
        raise TypeError("The given key is neither a string nor a mask type.")

    def _is_available(self, name: str) -> bool:
        return any(cls.__name__.lower() == name for cls in self.CLASSES)

    def __contains__(self, key: MaskKey) -> bool:
        try:
            name = self._get_name(key)
        except BaseException:
            objecttools.augment_excmessage(
                f"While trying to check if key `{repr(key)}` defines an available mask"
            )
        return self._is_available(name)

    def __getitem__(self, key: MaskKey) -> type[DefaultMask]:
        try:
            name = self._get_name(key)
        except BaseException:
            objecttools.augment_excmessage(
                f"While trying to retrieve a mask based on key `{repr(key)}`"
            )
        if self._is_available(name):
            mask: type[DefaultMask] = getattr(self, name)
            return mask
        raise KeyError(f"No mask named `{name}` available.")

    def __repr__(self) -> str:
        lines = []
        for mask in self:
            lines.append(f"{mask.__name__.lower()} of module {mask.__module__}")
        return "\n".join(lines)


class NodeMasks(Masks):
    """|Masks| subclass for class |Node|.

    At the moment, the purpose of class |NodeMasks| is to make the implementation of
    |ModelSequence| and |NodeSequence| more similar.  It will become relevant for
    applications as soon as we support 1-dimensional node sequences.
    """

    CLASSES = (DefaultMask,)


from hydpy.core import parametertools  # pylint: disable=(wrong-import-position
