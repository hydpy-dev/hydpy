# pylint: disable=missing-module-docstring

import numpy

from hydpy.core import parametertools
from hydpy.core.typingtools import *
from hydpy.models.snow import snow_parameters
from hydpy.models.snow import snow_control
from hydpy.models.snow import snow_fixed


class DOY(parametertools.DOYParameter):
    """References the "global" month of the year index array [-]."""


class GThresh(snow_parameters.Parameter1DLayers):
    """Accumulation threshold [mm]."""

    SPAN = (0.0, None)

    CONTROLPARAMETERS = (
        snow_control.NLayers,
        snow_control.MeanAnSolidPrecip,
        snow_control.CN4,
    )

    def update(self) -> None:
        r"""Update |GThresh| based on
        :math:`GThresh = MeanAnSolidPrecip \cdot CN4`.

        >>> from hydpy.models.snow import *
        >>> parameterstep()
        >>> nlayers(5)
        >>> meanansolidprecip(700.0, 750.0, 730.0, 630.0, 700.0)
        >>> cn4(0.6)
        >>> derived.gthresh.update()
        >>> derived.gthresh
        gthresh(420.0, 450.0, 438.0, 378.0, 420.0)
        """
        control = self.subpars.pars.control
        self.values = control.meanansolidprecip * control.cn4


class ZMean(parametertools.Parameter):
    """Mean elevation of all layer [m]."""

    NDIM: Final[Literal[0]] = 0
    TYPE: Final = float

    CONTROLPARAMETERS = (snow_control.ZLayers,)

    def update(self) -> None:
        """Update |ZMean| by averaging |ZLayers| (weighted with |LayerArea|).

        >>> from hydpy.models.snow import *
        >>> parameterstep()
        >>> nlayers(5)
        >>> zlayers(700.0, 750.0, 730.0, 630.0, 700.0)
        >>> layerarea(0.1, 0.3, 0.2, 0.2, 0.2)
        >>> derived.zmean.update()
        >>> derived.zmean
        zmean(707.0)
        """
        self.value = self.subpars.pars.control.zlayers.average_values()


class RelPLayer(snow_parameters.Parameter1DLayers):
    """Ratio of the precipitation of the individual layers to the average precipitation
    [-]."""

    SPAN = (0.0, None)

    CONTROLPARAMETERS = (
        snow_control.NLayers,
        snow_control.ZLayers,
        snow_control.LayerArea,
        snow_control.GradP,
    )
    DERIVEDPARAMETERS = (ZMean,)
    FIXEDPARAMETERS = (snow_fixed.ZThreshold,)

    def update(self) -> None:
        r"""Update |RelPLayer| according to :cite:t:`ref-Valery`.

        .. math::
          R_i = \frac{R_i^*}{\sum_{j=1}^{N} A_j \cdot R_j^*}
          \\ \\
          R_i^* = \begin{cases}
          e^{G \cdot \big(Z_i - \overline{Z}\big)} &|\ Z_i \leq T \\
          e^{G \cdot max\big(T - \overline{Z}, \, 0\big)} &|\ Z_i > T
          \end{cases}
          \\ \\
          R = RelPLayer \\
          N = NLayers \\
          A = LayerArea \\
          G = GradP \\
          Z = ZLayers \\
          \overline{Z} = ZMean \\
          T = ZThreshold

        >>> from hydpy.models.snow import *
        >>> parameterstep()
        >>> nlayers(5)
        >>> layerarea(0.2)
        >>> gradp(0.00041)

        The threshold parameter |ZThreshold| is usually fixed to 4000 m:

        >>> fixed.zthreshold
        zthreshold(4000.0)

        If all layers lie below the threshold, the same equation applies to all of
        them:

        >>> zlayers(2199.0, 2599.0, 2999.0, 3399.0, 3799.0)
        >>> derived.zmean.update()
        >>> derived.zmean
        zmean(2999.0)
        >>> derived.relplayer.update()
        >>> derived.relplayer
        relplayer(0.701355, 0.826347, 0.973613, 1.147125, 1.351559)

        The average ratio is always one, which keeps the total precipitation volume
        intact:

        >>> from hydpy import round_
        >>> round_(derived.relplayer.average_values())
        1.0

        Layers above the threshold altitude are only adjusted with respect to the
        threshold:

        >>> zlayers(3199.0, 3599.0, 3999.0, 4399.0, 4799.0)
        >>> derived.zmean.update()
        >>> derived.zmean
        zmean(3999.0)
        >>> derived.relplayer.update()
        >>> derived.relplayer
        relplayer(0.788156, 0.928617, 1.09411, 1.094558, 1.094558)
        >>> round_(derived.relplayer.average_values())
        1.0

        If the average layer altitude exceeds the threshold, the ratios of the upper
        layers are not directly adjusted.  Still, they increase indirectly due to
        decreasing the lower layers' ratios and subsequently adjusting all ratios so
        that their average is one:

        >>> zlayers(3201.0, 3601.0, 4001.0, 4401.0, 4801.0)
        >>> derived.zmean.update()
        >>> derived.zmean
        zmean(4001.0)
        >>> derived.relplayer.update()
        >>> derived.relplayer
        relplayer(0.788298, 0.928784, 1.094306, 1.094306, 1.094306)
        >>> round_(derived.relplayer.average_values())
        1.0

        If all layers lie above the threshold, all ratios are one:

        >>> zlayers(4201.0, 4601.0, 5001.0, 5401.0, 5801.0)
        >>> derived.zmean.update()
        >>> derived.relplayer.update()
        >>> derived.relplayer
        relplayer(1.0)

        The last example demonstrates that the average ratio is also one for layers
        with different sizes:

        >>> zlayers(3201.0, 3601.0, 4001.0, 4401.0, 4801.0)
        >>> layerarea(0.3, 0.2, 0.2, 0.2, 0.1)
        >>> derived.zmean.update()
        >>> derived.relplayer.update()
        >>> derived.relplayer
        relplayer(0.81337, 0.958324, 1.128648, 1.128648, 1.128648)
        >>> round_(derived.relplayer.average_values())
        1.0
        """
        pars = self.subpars.pars
        control = pars.control
        zlayers = control.zlayers.values
        zmean = pars.derived.zmean.value
        zthreshold = pars.fixed.zthreshold.value
        delta = numpy.where(
            zlayers <= zthreshold, zlayers - zmean, max(zthreshold - zmean, 0.0)
        )
        ratios = numpy.exp(control.gradp.value * delta)
        self.values = ratios / numpy.dot(control.layerarea.values, ratios)
