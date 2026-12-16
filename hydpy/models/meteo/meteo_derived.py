# pylint: disable=missing-module-docstring

import math

import numpy

import hydpy
from hydpy.core import objecttools
from hydpy.core import parametertools
from hydpy.core.typingtools import *
from hydpy.models.meteo import meteo_fixed
from hydpy.models.meteo import meteo_control
from hydpy.models.meteo import meteo_variables


class DOY(parametertools.DOYParameter):
    """References the "global" day of the year index array [-]."""


class MOY(parametertools.MOYParameter):
    """References the "global" month of the year index array [-]."""


class Seconds(parametertools.SecondsParameter):
    """The length of the actual simulation step size in seconds [s]."""


class Hours(parametertools.HoursParameter):
    """The length of the actual simulation step size in hours [h]."""


class Days(parametertools.DaysParameter):
    """The length of the actual simulation step size in days [d]."""


class SCT(parametertools.SCTParameter):
    """References the "global" standard clock time array [h]."""


class HRUAreaFraction(meteo_variables.MixinHRUs, parametertools.Parameter):
    """The area fraction of each hydrological response unit [-]."""

    NDIM: Final[Literal[1]] = 1
    TYPE: Final = float
    SPAN = (0.0, 1.0)

    CONTROLPARAMETERS = (meteo_control.HRUArea,)

    def update(self) -> None:
        r"""Calculate the fractions based on
        :math:`HRUAreaFraction_i = HRUArea_i / \Sigma HRUArea`.

        >>> from hydpy.models.meteo import *
        >>> parameterstep()
        >>> nmbhru(5)
        >>> hruarea(10.0, 40.0, 20.0, 25.0, 5.0)
        >>> derived.hruareafraction.update()
        >>> derived.hruareafraction
        hruareafraction(0.1, 0.4, 0.2, 0.25, 0.05)
        """
        hruarea = self.subpars.pars.control.hruarea.values
        self.values = hruarea / numpy.sum(hruarea)


class NmbLogEntries(parametertools.NmbParameter):
    """The number of log entries required for memorising one day's data [-]."""

    SPAN = (1, None)

    def update(self) -> None:
        """Calculate the number of entries.

        The aimed memory duration is always one day.  Hence, the number of the required
        log entries depends on the simulation step size:

        >>> from hydpy.models.meteo import *
        >>> parameterstep()
        >>> from hydpy import pub
        >>> pub.timegrids = "2000-01-01", "2000-01-02", "1h"
        >>> derived.nmblogentries.update()
        >>> derived.nmblogentries
        nmblogentries(24)

        There is an explicit check for inappropriate simulation step sizes:

        >>> pub.timegrids = "2000-01-01 00:00", "2000-01-01 10:00", "5h"
        >>> derived.nmblogentries.update()
        Traceback (most recent call last):
        ...
        ValueError: The value of parameter `nmblogentries` of element `?` cannot be \
determined for a the current simulation step size.  The fraction of the memory period \
(1d) and the simulation step size (5h) leaves a remainder.

        .. testsetup::

            >>> del pub.timegrids
        """
        nmb = "1d" / hydpy.pub.options.simulationstep
        if nmb % 1:
            raise ValueError(
                f"The value of parameter {objecttools.elementphrase(self)} cannot be "
                f"determined for a the current simulation step size.  The fraction of "
                f"the memory period (1d) and the simulation step size "
                f"({hydpy.pub.timegrids.stepsize}) leaves a remainder."
            )
        self(int(nmb))


class UTCLongitude(parametertools.UTCLongitudeParameter):
    """Longitude of the centre of the local time zone [°]."""


class LatitudeRad(parametertools.Parameter):
    """The latitude [rad]."""

    NDIM: Final[Literal[0]] = 0
    TYPE: Final = float
    SPAN = (-1.5708, 1.5708)

    FIXEDPARAMETERS = (meteo_fixed.Pi,)
    CONTROLPARAMETERS = (meteo_control.Latitude,)

    def update(self) -> None:
        """Update |LatitudeRad| based on parameter |Latitude|.

        >>> from hydpy import round_
        >>> from hydpy.models.meteo import *
        >>> parameterstep()
        >>> for value in (-90.0, -45.0, 0.0, 45.0, 90.0):
        ...     latitude(value)
        ...     derived.latituderad.update()
        ...     round_(latitude.value, end=": ")
        ...     round_(derived.latituderad.value)
        -90.0: -1.570796
        -45.0: -0.785398
        0.0: 0.0
        45.0: 0.785398
        90.0: 1.570796
        """
        pars = self.subpars.pars
        self.value = pars.fixed.pi / 180.0 * pars.control.latitude


class SinLatitude(parametertools.Parameter):
    """The sine of the latitude [-]."""

    NDIM: Final[Literal[0]] = 0
    TYPE: Final = float
    SPAN = (-1.0, 1.0)

    CONTROLPARAMETERS = (meteo_control.Latitude,)
    DERIVEDPARAMETERS = (LatitudeRad,)

    def update(self) -> None:
        """Calculate the sine based on :math:`SinLatitude = sin(LatitudeRad)`.

        >>> from hydpy import round_
        >>> from hydpy.models.meteo import *
        >>> parameterstep()
        >>> for value in (-90.0, -45.0, 0.0, 45.0, 90.0):
        ...     latitude(value)
        ...     derived.latituderad.update()
        ...     derived.sinlatitude.update()
        ...     round_(latitude.value, end=": ")
        ...     round_(derived.sinlatitude.value)
        -90.0: -1.0
        -45.0: -0.707107
        0.0: 0.0
        45.0: 0.707107
        90.0: 1.0
        """
        self.value = math.sin(self.subpars.latituderad.value)


class CosLatitude(parametertools.Parameter):
    """The cosine of the latitude [-]."""

    NDIM: Final[Literal[0]] = 0
    TYPE: Final = float
    SPAN = (0.0, 1.0)

    CONTROLPARAMETERS = (meteo_control.Latitude,)
    DERIVEDPARAMETERS = (LatitudeRad,)

    def update(self) -> None:
        """Calculate the cosine based on :math:`CosLatitude = cos(LatitudeRad)`.

        >>> from hydpy import round_
        >>> from hydpy.models.meteo import *
        >>> parameterstep()
        >>> for value in (-90.0, -45.0, 0.0, 45.0, 90.0):
        ...     latitude(value)
        ...     derived.latituderad.update()
        ...     derived.coslatitude.update()
        ...     round_(latitude.value, end=": ")
        ...     round_(derived.coslatitude.value)
        -90.0: 0.0
        -45.0: 0.707107
        0.0: 1.0
        45.0: 0.707107
        90.0: 0.0
        """
        self.value = math.cos(self.subpars.latituderad.value)


class TanLatitude(parametertools.Parameter):
    """The tangent of the latitude [-]."""

    NDIM: Final[Literal[0]] = 0
    TYPE: Final = float

    CONTROLPARAMETERS = (meteo_control.Latitude,)
    DERIVEDPARAMETERS = (LatitudeRad,)

    def update(self) -> None:
        """Calculate the tangent based on :math:`TanLatitude = tan(LatitudeRad)`.

        >>> from hydpy import round_
        >>> from hydpy.models.meteo import *
        >>> parameterstep()
        >>> for value in (-60.0, -45.0, 0.0, 45.0, 60.0):
        ...     latitude(value)
        ...     derived.latituderad.update()
        ...     derived.tanlatitude.update()
        ...     round_(latitude.value, end=": ")
        ...     round_(derived.tanlatitude.value)
        -60.0: -1.732051
        -45.0: -1.0
        0.0: 0.0
        45.0: 1.0
        60.0: 1.732051
        """
        self.value = math.tan(self.subpars.latituderad.value)
