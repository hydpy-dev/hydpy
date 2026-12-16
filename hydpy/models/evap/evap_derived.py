# pylint: disable=missing-module-docstring

import numpy

import hydpy
from hydpy.core import objecttools
from hydpy.core import parametertools
from hydpy.core.typingtools import *
from hydpy.models.evap import evap_parameters
from hydpy.models.evap import evap_control
from hydpy.models.evap import evap_fixed
from hydpy.models.evap import evap_variables


class MOY(parametertools.MOYParameter):
    """References the "global" month of the year index array [-]."""


class HRUAreaFraction(evap_variables.MixinHRUs, parametertools.Parameter):
    """The area fraction of each hydrological response unit [-]."""

    NDIM: Final[Literal[1]] = 1
    TYPE: Final = float
    SPAN = (0.0, 1.0)

    CONTROLPARAMETERS = (evap_control.HRUArea,)

    def update(self) -> None:
        r"""Calculate the fractions based on
        :math:`HRUAreaFraction_i = HRUArea_i / \Sigma HRUArea`.

        >>> from hydpy.models.evap import *
        >>> parameterstep()
        >>> nmbhru(5)
        >>> hruarea(10.0, 40.0, 20.0, 25.0, 5.0)
        >>> derived.hruareafraction.update()
        >>> derived.hruareafraction
        hruareafraction(0.1, 0.4, 0.2, 0.25, 0.05)
        """
        hruarea = self.subpars.pars.control.hruarea.values
        self.values = hruarea / numpy.sum(hruarea)


class Altitude(parametertools.Parameter):
    """Average (reference) subbasin altitude [100m]."""

    NDIM: Final[Literal[0]] = 0
    TYPE: Final = float

    CONTROLPARAMETERS = (evap_control.HRUArea, evap_control.HRUAltitude)

    def update(self) -> None:
        """Average the individual hydrological response units' altitudes.

        >>> from hydpy.models.evap import *
        >>> parameterstep()
        >>> nmbhru(3)
        >>> hruarea(5.0, 3.0, 2.0)
        >>> hrualtitude(1.0, 3.0, 8.0)
        >>> derived.altitude.update()
        >>> derived.altitude
        altitude(3.0)
        """
        control = self.subpars.pars.control
        self.value = numpy.dot(
            control.hruarea.values, control.hrualtitude.values
        ) / numpy.sum(control.hruarea.values)


class Seconds(parametertools.SecondsParameter):
    """The length of the actual simulation step size in seconds [h]."""


class Hours(parametertools.HoursParameter):
    """The length of the actual simulation step size in hours [h]."""


class Days(parametertools.DaysParameter):
    """The length of the actual simulation step size in days [d]."""


class NmbLogEntries(parametertools.NmbParameter):
    """The number of log entries required for a memory duration of 24 hours [-]."""

    SPAN = (1, None)

    CONTROLPARAMETERS = (evap_control.NmbHRU,)

    def update(self) -> None:
        """Calculate the number of entries.

        The aimed memory duration is one day.  Hence, the number of required log
        entries depends on the simulation step size:

        >>> from hydpy.models.evap import *
        >>> parameterstep()
        >>> from hydpy import pub
        >>> pub.timegrids = "2000-01-01", "2000-01-02", "8h"
        >>> derived.nmblogentries.update()
        >>> derived.nmblogentries
        nmblogentries(3)

        There is an explicit check for inappropriate simulation step sizes:

        >>> pub.timegrids = "2000-01-01 00:00", "2000-01-01 10:00", "5h"
        >>> derived.nmblogentries.update()
        Traceback (most recent call last):
        ...
        ValueError: The value of parameter `nmblogentries` of element `?` cannot be \
determined for a the current simulation step size.  The fraction of the memory period \
(1d) and the simulation step size (5h) leaves a remainder.
        """
        nmb = "1d" / hydpy.pub.timegrids.stepsize
        if nmb % 1:
            raise ValueError(
                f"The value of parameter {objecttools.elementphrase(self)} cannot be "
                f"determined for a the current simulation step size.  The fraction of "
                f"the memory period (1d) and the simulation step size "
                f"({hydpy.pub.timegrids.stepsize}) leaves a remainder."
            )
        self(int(nmb))


class RoughnessLength(
    evap_parameters.LandMonthParameter
):  # ToDo: not directy required, remove?
    """Roughness length [m]."""

    SPAN = (0.0, None)

    CONTROLPARAMETERS = (evap_control.CropHeight,)

    def update(self) -> None:
        r"""Calculate the roughness length based on
        :math:`max(0.13 \cdot CropHeight, \ 0.00013)`.

        The original equation seems to go back to Montheith.  We added the minimum
        value of 0.13 mm to cope with water areas and bare soils (to avoid zero
        roughness lengths):

        ToDo: Add a reference.

        >>> from hydpy.models.evap import *
        >>> parameterstep()
        >>> nmbhru(3)
        >>> cropheight(
        ...     ANY=[0.0, 0.001, 0.01, 0.1, 1.0, 2.0, 3.0, 4.0, 5.0, 10.0, 15.0, 20.0])
        >>> derived.roughnesslength.update()
        >>> derived.roughnesslength
        roughnesslength(ANY=[0.00013, 0.00013, 0.0013, 0.013, 0.13, 0.26, 0.39,
                             0.52, 0.65, 1.3, 1.95, 2.6])
        """
        cropheight = self.subpars.pars.control.cropheight.values
        self.values = numpy.clip(0.13 * cropheight, 0.00013, None)


class AerodynamicResistanceFactorAMBAV(evap_parameters.LandMonthParameter):
    """Factor for calculating aerodynamic resistance according to
    :cite:t:`ref-Löpmeier2014` [-]."""

    SPAN = (0.0, None)

    CONTROLPARAMETERS = (evap_control.CropHeight,)
    DERIVEDPARAMETERS = (RoughnessLength,)
    FIXEDPARAMETERS = (evap_fixed.AerodynamicResistanceFactorMinimum,)

    def update(self) -> None:
        r"""Calculate the factor for calculating aerodynamic resistance based on the
        :math:`max \big( ln(2 / z_0) \cdot ln(10 / z_0) / 0.41^2, \ \tau \big)` with
        :math:`z_0` being the |RoughnessLength| :cite:p:`ref-Löpmeier2014` and
        :math:`\tau` the "alternative value" suggested by :cite:t:`ref-Thompson1981`
        and also used by :cite:t:`ref-LARSIM`.


        >>> from hydpy.models.evap import *
        >>> parameterstep()
        >>> derived.roughnesslength(
        ...     ANY=[0.00013, 0.00013, 0.0013, 0.013, 0.13, 0.26, 0.39, 0.52, 0.65,
        ...          1.3, 1.95, 2.6])
        >>> derived.aerodynamicresistancefactorambav.update()
        >>> derived.aerodynamicresistancefactorambav
        aerodynamicresistancefactorambav(ANY=[752.975177, 752.975177, 476.301466,
                                              262.708041, 112.194903, 94.0, 94.0,
                                              94.0, 94.0, 94.0, 94.0, 94.0])
        """
        pars = self.subpars.pars
        z0 = pars.derived.roughnesslength.values
        min_ = pars.fixed.aerodynamicresistancefactorminimum.value
        self.values = numpy.clip(
            numpy.log(10.0 / z0) * numpy.log(10.0 / z0) / 0.41**2, min_, None
        )


class AerodynamicResistanceFactorMORSIM(evap_parameters.LandMonthParameter):
    """Factor for calculating aerodynamic resistance according to :cite:t:`ref-LARSIM`
    [-]."""

    SPAN = (0.0, None)

    CONTROLPARAMETERS = (evap_control.CropHeight,)

    def update(self) -> None:
        r"""Update |AerodynamicResistanceFactorMORSIM| based on
        :cite:t:`ref-Thompson1981` (:math:`z_0` after :cite:t:`ref-Quast1997`).

        .. math::
          F = \begin{cases}
          6.25 \cdot ln\left(\frac{10}{z_0}\right)^2 &|\ H < 10
          \\
          94 &|\ H \geq 10
          \end{cases}
          \\ \\
          z_0 = 0.021 + 0.163 \cdot H
          \\ \\
          F = AerodynamicResistanceFactorMORSIM \\
          H = CropHeight

        The factor decreases with increasing crop height.  However, when reaching a
        crop height of 10 m, it increases discontinuously and remains constant above:

        >>> from hydpy.models.evap import *
        >>> parameterstep()
        >>> cropheight(
        ...     ANY=[0.0, 0.5, 1.0, 2.0, 5.0, 8.0, 9.0, 9.9, 10.0, 11.0, 12.0, 30.0])
        >>> derived.aerodynamicresistancefactormorsim.update()
        >>> derived.aerodynamicresistancefactormorsim
        aerodynamicresistancefactormorsim(ANY=[237.608192, 131.129843, 99.770363,
                                               70.602661, 38.493083, 25.532118,
                                               22.68503, 20.501104, 94.0, 94.0,
                                               94.0, 94.0])

        One could use a threshold crop height of 1.14 m instead of 10 m to remove this
        discontinuity:

        :math:`1.1404411695422059 = \frac{\frac{10}{\exp\sqrt{94/6.25}}-0.021}{0.163}`
        """
        cropheight = self.subpars.pars.control.cropheight.values
        z0 = 0.021 + 0.163 * cropheight
        self.values = numpy.where(
            cropheight < 10.0, 6.25 * numpy.log(10.0 / z0) ** 2, 94.0
        )


class SoilSurfaceWeight(evap_parameters.LandMonthParameter):
    """Weight of the soil surface resistance when calculating the actual surface
    resistance during daytime [-]."""

    SPAN = (0.0, 1.0)

    CONTROLPARAMETERS = (evap_control.LeafAreaIndex,)

    def update(self) -> None:
        r"""Calculate the weight based on
        :math:`SoilSurfaceWeight = 0.7^{LeafAreaIndex}` :cite:p:`ref-Grant1975`.

        >>> from hydpy.models.evap import *
        >>> parameterstep()
        >>> leafareaindex(
        ...     ANY=[0.0, 0.1, 0.5, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 8.0, 10.0, 15.0])
        >>> derived.soilsurfaceweight.update()
        >>> derived.soilsurfaceweight
        soilsurfaceweight(ANY=[1.0, 0.964961, 0.83666, 0.7, 0.49, 0.343, 0.2401,
                               0.16807, 0.117649, 0.057648, 0.028248, 0.004748])
        """
        self.values = 0.7**self.subpars.pars.control.leafareaindex.values
