# pylint: disable=unused-wildcard-import
"""
|statcorr_main| applies statistical output correction to discharge forecasts.  It reads
the simulated discharge from its inlet node(s), passes it through one or more
|OutputCorrModel_V1| submodels (e.g. |statcorr_arima010|), and delivers the corrected
discharge to the outlet node.

Integration tests
=================

.. how_to_understand_integration_tests::

The exact functionality of the submodels is illustrated in their integration tests.
The main model, |statcorr_main|, serves as a container for the submodels. This
section demonstrates how submodels with different parameterisations can be combined
using the main model.

We prepare a simulation period of ten days:

>>> from hydpy import pub
>>> pub.timegrids = "2000-01-01", "2000-01-11", "1d"

>>> from hydpy.models.statcorr_main import *
>>> parameterstep()

We connect the model to a single inlet and a single outlet node and set up the test
object:

>>> from hydpy import Element, IntegrationTest
>>> element = Element("element", inlets="inlet", outlets="outlet")
>>> element.model = model
>>> test = IntegrationTest(element)
>>> test.dateformat = "%Y-%m-%d"

We attach two submodels to the main model. For both submodels, |lowerlimit| is
`0.0` and |upperlimit| is |numpy.inf|, so the correction should take place for any
observed (positive) discharge. Both submodels should correct the discharge only in
forecast mode. For the second submodel, we limit the correction by setting
|MaxAbsShift| to `0.5` and |MaxRelShift| to `0.05`.

>>> nmbsubmodels(2)
>>> for i, (absshift, relshift) in enumerate(((100.0, 10.0), (0.5, 0.05))):
...     with model.add_outputcorrmodel_v1("statcorr_arima010", position=i):
...         active(True)
...         correctionmode(option="forecast")
...         lowerlimit(0.0)
...         upperlimit(inf)
...         evaluationwindow(1)
...         maxnanskip(2)
...         maxabsshift(absshift)
...         maxrelshift(relshift)
...         minvalue(-inf)
...         maxvalue(inf)
...         averagingwindow(0)
...         transitionsteps(0)
...         stationaritycheck(active=False)
...         reductionsteps(1)

We specify a time series with simulated values for the entire period and a
time series with observations for the first five time steps.

>>> element.inlets.inlet.sequences.sim.series = (
...     8.0, 9.0, 10.0, 10.0, 10.0, 11.0, 12.0, 9.0, 6.0, 3.0
... )
>>> with pub.options.checkseries(False):
...     model.sequences.inputs.measuredq.series = (
...         [9.6, 10.8, 12.6, 12.0, 12.0] + 5 * [nan]
...     )

The next statement means that the corrected value will be propagegated to the outlet
node:

>>> propagate(True)

In operational use, a forecast consists of two separate simulation runs.  First,
a `historical` run covers the period with observations.   Second, a
`forecast` run starts from the conditions which were saved in the last step of the
historical run and covers the forecast horizon.
The following function emulates this workflow by splitting the simulation
period at 2000-01-06, switching |Options.simulationmode| in between, printing the
results of both runs in a single table, and plotting them into the given file:

>>> def forecast_test(filename):
...     test.prepare_model(update_parameters=True, use_conditions=None)
...     first, last = pub.timegrids.sim.firstdate, pub.timegrids.sim.lastdate
...     pub.timegrids.sim.lastdate = "2000-01-06"
...     with pub.options.simulationmode("historical"):
...         test.hydpy.simulate()
...     pub.timegrids.sim.dates = "2000-01-06", last
...     with pub.options.simulationmode("forecast"):
...         test.hydpy.simulate()
...     pub.timegrids.sim.dates = first, last
...     test.print_table()
...     test.plot(filename)

Priority of the last submodel
_____________________________

If more than one submodel is responsible for a correction, the last one always
takes precedence. Thus, the correction is limited according to the parameters of the
second submodel:

.. integration-test::

    >>> forecast_test("statcorr_main_priority")
    |       date | measuredq | originalq | correctedq | inlet | outlet |
    --------------------------------------------------------------------
    | 2000-01-01 |       9.6 |       8.0 |        8.0 |   8.0 |    8.0 |
    | 2000-01-02 |      10.8 |       9.0 |        9.0 |   9.0 |    9.0 |
    | 2000-01-03 |      12.6 |      10.0 |       10.0 |  10.0 |   10.0 |
    | 2000-01-04 |      12.0 |      10.0 |       10.0 |  10.0 |   10.0 |
    | 2000-01-05 |      12.0 |      10.0 |       10.0 |  10.0 |   10.0 |
    | 2000-01-06 |       nan |      11.0 |       11.5 |  11.0 |   11.5 |
    | 2000-01-07 |       nan |      12.0 |       12.5 |  12.0 |   12.5 |
    | 2000-01-08 |       nan |       9.0 |       9.45 |   9.0 |   9.45 |
    | 2000-01-09 |       nan |       6.0 |        6.3 |   6.0 |    6.3 |
    | 2000-01-10 |       nan |       3.0 |       3.15 |   3.0 |   3.15 |

Different correction modes
__________________________

Now we change the correction mode for the first submodel to "both". We see
that in historical mode, the first submodel now does the correction, while in
forecast mode, the second submodel still has priority:

>>> model.outputcorrmodels[0].parameters.control.correctionmode(option="both")

.. integration-test::

    >>> forecast_test("statcorr_main_correction_modes")
    |       date | measuredq | originalq | correctedq | inlet | outlet |
    --------------------------------------------------------------------
    | 2000-01-01 |       9.6 |       8.0 |        9.6 |   8.0 |    9.6 |
    | 2000-01-02 |      10.8 |       9.0 |       10.8 |   9.0 |   10.8 |
    | 2000-01-03 |      12.6 |      10.0 |       12.6 |  10.0 |   12.6 |
    | 2000-01-04 |      12.0 |      10.0 |       12.0 |  10.0 |   12.0 |
    | 2000-01-05 |      12.0 |      10.0 |       12.0 |  10.0 |   12.0 |
    | 2000-01-06 |       nan |      11.0 |       11.5 |  11.0 |   11.5 |
    | 2000-01-07 |       nan |      12.0 |       12.5 |  12.0 |   12.5 |
    | 2000-01-08 |       nan |       9.0 |       9.45 |   9.0 |   9.45 |
    | 2000-01-09 |       nan |       6.0 |        6.3 |   6.0 |    6.3 |
    | 2000-01-10 |       nan |       3.0 |       3.15 |   3.0 |   3.15 |

Different value ranges
______________________

Increasing the |LowerLimit| of the first submodel to `15.0` deactivates it, so no
correction takes place in historical mode, while the second submodel still corrects
in forecast mode:

>>> model.outputcorrmodels[0].parameters.control.lowerlimit(15.0)

.. integration-test::

    >>> forecast_test("statcorr_main_value_ranges")
    |       date | measuredq | originalq | correctedq | inlet | outlet |
    --------------------------------------------------------------------
    | 2000-01-01 |       9.6 |       8.0 |        8.0 |   8.0 |    8.0 |
    | 2000-01-02 |      10.8 |       9.0 |        9.0 |   9.0 |    9.0 |
    | 2000-01-03 |      12.6 |      10.0 |       10.0 |  10.0 |   10.0 |
    | 2000-01-04 |      12.0 |      10.0 |       10.0 |  10.0 |   10.0 |
    | 2000-01-05 |      12.0 |      10.0 |       10.0 |  10.0 |   10.0 |
    | 2000-01-06 |       nan |      11.0 |       11.5 |  11.0 |   11.5 |
    | 2000-01-07 |       nan |      12.0 |       12.5 |  12.0 |   12.5 |
    | 2000-01-08 |       nan |       9.0 |       9.45 |   9.0 |   9.45 |
    | 2000-01-09 |       nan |       6.0 |        6.3 |   6.0 |    6.3 |
    | 2000-01-10 |       nan |       3.0 |       3.15 |   3.0 |   3.15 |


"""

from hydpy.core import modeltools
from hydpy.exe.modelimports import *
from hydpy.interfaces import statcorrinterfaces
from hydpy.models.statcorr import statcorr_model


class Model(statcorr_model.Main_OutputCorrModel_V1):
    """|statcorr_main.DOCNAME.complete|."""

    DOCNAME = modeltools.DocName(
        short="StatCorr-Main",
        description="main statistical output correction model for discharge forecasts",
    )
    __HYDPY_ROOTMODEL__ = True

    INLET_METHODS = (statcorr_model.Pick_OriginalQ_V1,)
    OBSERVER_METHODS = ()
    RECEIVER_METHODS = ()
    RUN_METHODS = (statcorr_model.Calc_CorrectedQ_V1,)
    INTERFACE_METHODS = ()
    ADD_METHODS = (statcorr_model.Calc_CorrectedQ_OutputCorrModel_V1,)
    OUTLET_METHODS = (statcorr_model.Pass_CorrectedQ_V1,)
    SENDER_METHODS = ()
    SUBMODELINTERFACES = (statcorrinterfaces.OutputCorrModel_V1,)
    SUBMODELS = ()

    outputcorrmodels = modeltools.SubmodelsProperty(
        statcorrinterfaces.OutputCorrModel_V1
    )


tester = Tester()
cythonizer = Cythonizer()
