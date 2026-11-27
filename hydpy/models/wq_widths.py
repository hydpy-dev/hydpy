# pylint: disable=line-too-long, unused-wildcard-import
"""
|wq_widths| is a stateless "two-way" submodel that describes river cross-sections via
tabulated height/width pairs.  It calculates properties such as wetted area for a given
water depth and, conversely, water depth for a given wetted area.

|wq_widths| relates to |wq_widths_strickler| as |wq_trapeze| relates to
|wq_trapeze_strickler|.  It relies on the same geometry definition as
|wq_widths_strickler| (height/width pairs grouped into separate sectors) but does not
calculate discharges.  The documentation on method |WidthsModel.plot| visualises how
the individual parameter values translate into actual geometries.

Like |wq_widths_strickler|, |wq_widths| distinguishes between parts of a cross-section
involved in water routing and those that only provide storage volume.  It interprets a
given wetted area as the wetted area of the total cross-section, which is relevant for
storing water.  In contrast, the wetted area and wetted perimeter it returns refer only
to the subareas involved in water routing, which are relevant, for example, for
calculating friction losses.  If the flow widths and total widths are identical, the
two interpretations coincide.

Integration tests
=================

.. how_to_understand_integration_tests::

|wq_widths| is not a stand-alone model.  Hence, we test it as a sub-submodel of the
application model |sw1d_channel|, which needs both ways of calculation: its storage
submodels determine water depths from wetted areas, and its routing submodels determine
wetted areas and perimeters from water levels.  The first example reproduces results of
the |sw1d_channel| documentation, which relies on |wq_trapeze|, to confirm that
|wq_widths| works as expected for equivalent geometries.  The subsequent examples deal
with geometries |wq_trapeze| does not support.

We select a simulation period of two hours and an "external" simulation step size of
five minutes for all integration tests:

>>> from hydpy import pub
>>> pub.timegrids = "2000-01-01 00:00", "2000-01-01 02:00", "5m"

We take the channel configuration from the documentation on |sw1d_channel| (eight
segments with alternating lengths of two and three kilometres) but replace all
|wq_trapeze| sub-submodels with |wq_widths| sub-submodels.  We start with rectangular
profiles with a bottom level of 5 m and identical flow and total widths of 5 m, which
are equivalent to the trapeziums defined in the |sw1d_channel| documentation:

>>> from hydpy.models.sw1d_channel import *
>>> parameterstep()
>>> nmbsegments(8)
>>> lengths = 2.0, 3.0, 2.0, 3.0, 2.0, 3.0, 2.0, 3.0
>>> for i, length_ in enumerate(lengths):
...     with model.add_storagemodel_v1("sw1d_storage", position=i):
...         length(length_)
...         with model.add_crosssection_v2("wq_widths"):
...             nmbsectors(1)
...             nmbwidths(1)
...             heights(5.0)
...             flowwidths(5.0)
...             totalwidths(5.0)
>>> for i in range(1, nmbsegments.value):
...     with model.add_routingmodel_v2("sw1d_lias", position=i):
...         lengthupstream(2.0 if i % 2 else 3.0)
...         lengthdownstream(3.0 if i % 2 else 2.0)
...         stricklercoefficient(1.0/0.03)
...         timestepfactor(0.7)
...         diffusionfactor(0.2)
...         with model.add_crosssection_v2("wq_widths"):
...             nmbsectors(1)
...             nmbwidths(1)
...             heights(5.0)
...             flowwidths(5.0)
...             totalwidths(5.0)

Unlike the first |sw1d_channel| example, we already add a |sw1d_q_in| submodel at the
channel inlet and a |sw1d_q_out| submodel at the channel outlet, so all following
examples can rely on the same model configuration:

>>> with model.add_routingmodel_v1("sw1d_q_in", position=0):
...     lengthdownstream(2.0)
...     timestepfactor(0.7)
...     with model.add_crosssection_v2("wq_widths"):
...         nmbsectors(1)
...         nmbwidths(1)
...         heights(5.0)
...         flowwidths(5.0)
...         totalwidths(5.0)
>>> with model.add_routingmodel_v3("sw1d_q_out", position=8):
...     lengthupstream(3.0)
...     timestepfactor(0.7)
...     with model.add_crosssection_v2("wq_widths"):
...         nmbsectors(1)
...         nmbwidths(1)
...         heights(5.0)
...         flowwidths(5.0)
...         totalwidths(5.0)

The remaining setup agrees with the one the |sw1d_channel| documentation builds up step
by step:

>>> from hydpy import Element, Node
>>> inflow = Node("inflow", variable="LongQ")
>>> outflow = Node("outflow", variable="LongQ")
>>> outflow.deploymode = "oldsim_bi"
>>> channel = Element("channel", inlets=inflow, outlets=outflow)
>>> channel.model = model

>>> from hydpy.core.testtools import IntegrationTest
>>> test = IntegrationTest(channel)
>>> test.plotting_options.axis1 = (factors.waterlevels,)

The following function prepares the storage models' initial water volumes based on the
given water depths.  To this end, it lets the |wq_widths| sub-submodels calculate the
corresponding wetted areas of the total cross-sections.  Additionally, it sets the
initial discharges of all routing models to zero:

>>> def prepare_inits(hs):
...     inits = []
...     for h, storagemodel in zip(hs, model.storagemodels):
...         crosssection = storagemodel.crosssection
...         crosssection.use_waterdepth(h)
...         a = crosssection.sequences.factors.totalarea.value
...         v = a * storagemodel.parameters.control.length.value
...         inits.append((storagemodel.sequences.states.watervolume, v))
...     for routingmodel in model.routingmodels:
...         inits.append((routingmodel.sequences.states.discharge, 0.0))
...     test.inits = inits

.. _wq_widths_identical_widths:

Identical widths
________________

We set the inflow and outflow to zero and the same initial water depths as in the
:ref:`sw1d_channel_zero_inflow_and_outflow` example on |sw1d_channel|:

>>> inflow.sequences.sim.series = 0.0
>>> outflow.sequences.sim.series = 0.0
>>> prepare_inits(hs=[3.0, 3.0, 3.0, 3.0, 1.0, 1.0, 1.0, 1.0])

As expected, the following results match the first two hours of the
:ref:`sw1d_channel_zero_inflow_and_outflow` example:

.. integration-test::

    >>> conditions = test("wq_widths_identical_widths", get_conditions="2000-01-01 00:00")
    |                date |  timestep |                                                                       waterlevels |                                                                             discharges | inflow | outflow |
    -----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
    | 2000-01-01 00:00:00 | 41.932744 |      8.0       8.0   7.99689  7.659739   6.51142  6.001387       6.0          6.0 | 0.0       0.0       0.0  0.103665  17.116697  0.069362       0.0       0.0         0.0 |    0.0 |     0.0 |
    | 2000-01-01 00:05:00 | 41.932744 | 7.999992  7.996361  7.824697  7.649492  6.587536  6.077925  6.002109          6.0 | 0.0   0.00028  0.182249  5.922032   6.434402  3.897203  0.070336  0.000021         0.0 |    0.0 |     0.0 |
    | 2000-01-01 00:10:00 |  41.86989 | 7.993352  7.931422   7.78946  7.595997  6.715088   6.12184  6.026127      6.00139 | 0.0  0.221329  3.468262  4.642813   7.317577  3.065842  0.870068  0.069492         0.0 |    0.0 |     0.0 |
    | 2000-01-01 00:15:00 | 40.570615 | 7.942995  7.887898  7.761077  7.556577  6.807278   6.17491   6.04788     6.007794 | 0.0  1.678558  3.854736  4.800826   6.771817  3.698807   1.04529  0.320178         0.0 |    0.0 |     0.0 |
    | 2000-01-01 00:20:00 | 38.464288 | 7.876758   7.85486  7.731448  7.524701  6.879592    6.2307  6.069909     6.017934 | 0.0  2.207898  3.859806  4.847457   6.441228  4.030779  1.241302  0.506993         0.0 |    0.0 |     0.0 |
    | 2000-01-01 00:25:00 | 36.060713 | 7.818283   7.81743  7.702268  7.498342  6.934081  6.288067  6.093754      6.03057 | 0.0  1.949184  3.820718  4.793387   6.111343  4.295028   1.42665  0.631814         0.0 |    0.0 |     0.0 |
    | 2000-01-01 00:30:00 | 33.726739 | 7.771332   7.77554  7.671519  7.475733  6.974537  6.345257  6.120048      6.04518 | 0.0  1.565018  3.659513  4.684456   5.814913  4.466393  1.606941  0.730501         0.0 |    0.0 |     0.0 |
    | 2000-01-01 00:35:00 | 31.578426 |  7.73188  7.733155  7.638895  7.455195    7.0041  6.400921  6.148744     6.061651 | 0.0  1.315079  3.434327  4.521823   5.548742  4.563291  1.780091  0.823557         0.0 |    0.0 |     0.0 |
    | 2000-01-01 00:40:00 | 29.590331 | 7.695544  7.693043  7.605781  7.435459  7.025353  6.454008  6.179562     6.079997 | 0.0  1.211187  3.216789  4.320583   5.307354  4.598933  1.944567  0.917288         0.0 |    0.0 |     0.0 |
    | 2000-01-01 00:45:00 | 27.697934 | 7.660109  7.655911  7.573675  7.415932  7.040288  6.503779  6.212122     6.100249 | 0.0  1.181168  3.037773  4.107951   5.084325  4.586478  2.097941  1.012595         0.0 |    0.0 |     0.0 |
    | 2000-01-01 00:50:00 | 25.854608 | 7.625278  7.621259  7.543316  7.396526  7.050449  6.549766  6.245998     6.122422 | 0.0  1.161016  2.893595  3.905593   4.875904  4.537222   2.23787  1.108668         0.0 |    0.0 |     0.0 |
    | 2000-01-01 00:55:00 | 24.044617 | 7.591516  7.588403  7.514686  7.377366  7.057039  6.591734  6.280746     6.146505 | 0.0  1.125422  2.768196  3.722499   4.680467  4.460811    2.3624  1.204147         0.0 |    0.0 |     0.0 |
    | 2000-01-01 01:00:00 | 22.271186 | 7.559223  7.556936  7.487453  7.358578  7.060989  6.629639  6.315927     6.172454 | 0.0  1.076444  2.649834    3.5576   4.497034  4.365364   2.47012  1.297422         0.0 |    0.0 |     0.0 |
    | 2000-01-01 01:05:00 | 20.541621 | 7.528507  7.526715  7.461316  7.340213  7.062994  6.663585  6.351131     6.200189 | 0.0  1.023846  2.534864  3.406128   4.324343  4.257504  2.560214  1.386749         0.0 |    0.0 |     0.0 |
    | 2000-01-01 01:10:00 | 18.859766 | 7.499272  7.497721  7.436118  7.322279  7.063549  6.693783  6.385994     6.229596 | 0.0  0.974495  2.424218  3.264124   4.160846  4.142345  2.632447   1.47035         0.0 |    0.0 |     0.0 |
    | 2000-01-01 01:15:00 | 17.225223 | 7.471356   7.46994  7.411816  7.304769  7.062995  6.720512  6.420212     6.260525 | 0.0  0.930529  2.319569  3.129639    4.00511  4.023586  2.687091  1.546498         0.0 |    0.0 |     0.0 |
    | 2000-01-01 01:20:00 | 15.635338 | 7.444619  7.443332  7.388403  7.287689  7.061565  6.744091  6.453548     6.292798 | 0.0  0.891234  2.221637  3.002079   3.856098  3.903739   2.72482  1.613616         0.0 |    0.0 |     0.0 |
    | 2000-01-01 01:25:00 | 14.087165 | 7.418965  7.417833  7.365868  7.271051  7.059429  6.764847  6.485835     6.326205 | 0.0  0.855147  2.130122  2.881273   3.713189  3.784411  2.746582   1.67035         0.0 |    0.0 |     0.0 |
    | 2000-01-01 01:30:00 | 12.578396 |  7.39433  7.393371  7.344187  7.254869  7.056713  6.783109   6.51697     6.360518 | 0.0   0.82117  2.044235   2.76695   3.576035  3.666568  2.753481  1.715636         0.0 |    0.0 |     0.0 |
    | 2000-01-01 01:35:00 | 11.107466 | 7.370666  7.369884  7.323322  7.239154  7.053523   6.79919  6.546909     6.395492 | 0.0  0.788783  1.963163  2.658648   3.444403  3.550737  2.746682  1.748731         0.0 |    0.0 |     0.0 |
    | 2000-01-01 01:40:00 |   9.67329 | 7.347931  7.347315  7.303237  7.223909   7.04995  6.813386  6.575652     6.430877 | 0.0  0.757842  1.886273  2.555805   3.318058  3.437146  2.727335  1.769232         0.0 |    0.0 |     0.0 |
    | 2000-01-01 01:45:00 |  8.274999 | 7.326081  7.325619  7.283894  7.209132  7.046077  6.825972  6.603235     6.466418 | 0.0  0.728329  1.813123  2.457882   3.196719  3.325814  2.696526  1.777071         0.0 |    0.0 |     0.0 |
    | 2000-01-01 01:50:00 |   6.91179 | 7.305075  7.304755  7.265263  7.194819   7.04198    6.8372  6.629718     6.501868 | 0.0  0.700211  1.743393  2.364414   3.080056  3.216616  2.655249  1.772492         0.0 |    0.0 |     0.0 |
    | 2000-01-01 01:55:00 |  5.582889 | 7.284873  7.284687  7.247317  7.180966  7.037731  6.847298  6.655169     6.536988 | 0.0  0.673412   1.67682  2.275012   2.967695  3.109324  2.604399  1.756018         0.0 |    0.0 |     0.0 |

There is no indication of an error in the water balance:

>>> from hydpy import round_
>>> round_(model.check_waterbalance(conditions))
0.0

.. _wq_widths_storage_areas:

Storage areas
_____________

Now, we double the total widths, so that each cross-section consists of a 5 m-wide part
involved in water routing and an equally wide part that only stores water.  The
following function assigns the same geometry to all |wq_widths| sub-submodels and
updates their derived parameters:

>>> def set_geometry(heights_, flowwidths_, totalwidths_):
...     submodels = list(model.storagemodels) + list(model.routingmodels)
...     for submodel in submodels:
...         control = submodel.crosssection.parameters.control
...         control.nmbwidths(len(heights_))
...         control.heights(heights_)
...         control.flowwidths(flowwidths_)
...         control.totalwidths(totalwidths_)
...         submodel.crosssection.parameters.update()

>>> set_geometry(heights_=[5.0], flowwidths_=[5.0], totalwidths_=[10.0])

We take the initial water depths of the :ref:`wq_widths_identical_widths` example
(which doubles the initial water volumes):

>>> prepare_inits(hs=[3.0, 3.0, 3.0, 3.0, 1.0, 1.0, 1.0, 1.0])

Compared to the :ref:`wq_widths_identical_widths` example, the flow cross-sections and,
hence, the conveyance for a given water level gradient are the same, but each
transferred cubic metre of water changes the water levels only half as much.  So, the
water surface levels out more slowly, the water-level differences and resulting
discharges persist longer, and the last segment's water level rises more slowly:

.. integration-test::

    >>> conditions = test("wq_widths_storage_areas", get_conditions="2000-01-01 00:00")
    |                date |  timestep |                                                                       waterlevels |                                                                             discharges | inflow | outflow |
    -----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
    | 2000-01-01 00:00:00 | 41.932744 |      8.0       8.0  7.999206  7.829311  6.256366  6.000309       6.0          6.0 | 0.0       0.0       0.0  0.052963  17.121903  0.030864       0.0       0.0         0.0 |    0.0 |     0.0 |
    | 2000-01-01 00:05:00 | 41.932744 | 7.999999  7.999199  7.944572  7.795365  6.326803  6.024143  6.000566          6.0 | 0.0  0.000036  0.080103  3.722342   7.116921  2.421117  0.037719  0.000002         0.0 |    0.0 |     0.0 |
    | 2000-01-01 00:10:00 | 41.918954 | 7.998709  7.984468  7.904068  7.756969  6.416726  6.040182  6.007536     6.000356 | 0.0  0.086053  1.559214  4.259458   8.099062  2.104156  0.500245  0.035563         0.0 |    0.0 |     0.0 |
    | 2000-01-01 00:15:00 | 41.631668 | 7.989778  7.964288  7.876652  7.723594  6.496071  6.058517  6.015051       6.0019 | 0.0  0.595363    2.6133   4.44108     7.7786  2.488951  0.655384  0.154412         0.0 |    0.0 |     0.0 |
    | 2000-01-01 00:20:00 | 41.050044 | 7.971925  7.945263  7.854876  7.692649  6.568895  6.078687  6.022597     6.004539 | 0.0  1.190187  3.092727  4.544462   7.638934  2.784006  0.767011  0.263917         0.0 |    0.0 |     0.0 |
    | 2000-01-01 00:25:00 | 40.250195 |  7.94879  7.927659  7.834941  7.664386  6.634775  6.100703  6.030379     6.007996 | 0.0  1.542367  3.302791  4.631755   7.458085  3.066065  0.864517  0.345736         0.0 |    0.0 |     0.0 |
    | 2000-01-01 00:30:00 | 39.327663 | 7.924254  7.910006  7.815667  7.638518  6.694004  6.124364   6.03865     6.012062 | 0.0  1.635712  3.400996  4.685942   7.272739   3.32417  0.958022  0.406608         0.0 |    0.0 |     0.0 |
    | 2000-01-01 00:35:00 | 38.356711 | 7.900452  7.891525   7.79654  7.614801  6.746857   6.14945  6.047545     6.016628 | 0.0   1.58681  3.434885   4.70998   7.081683  3.558114  1.049556  0.456547         0.0 |    0.0 |     0.0 |
    | 2000-01-01 00:40:00 | 37.379767 | 7.878047  7.872187  7.777349  7.592984  6.793684  6.175716   6.05712     6.021646 | 0.0  1.493642  3.427435  4.706838   6.888506  3.766718  1.140152  0.501838         0.0 |    0.0 |     0.0 |
    | 2000-01-01 00:45:00 | 36.414515 | 7.856934  7.852304  7.758081   7.57283  6.834877  6.202909   6.06739     6.027102 | 0.0  1.407551  3.395884   4.68043   6.695788  3.949589  1.230256  0.545545         0.0 |    0.0 |     0.0 |
    | 2000-01-01 00:50:00 | 35.464333 | 7.836742  7.832238   7.73884  7.554126  6.870862  6.230778  6.078355     6.032992 | 0.0  1.346124  3.352702  4.635427   6.505841  4.106873  1.319961  0.588986         0.0 |    0.0 |     0.0 |
    | 2000-01-01 00:55:00 | 34.526272 | 7.817112   7.81227  7.719773  7.536686  6.902082  6.259079  6.090002     6.039318 | 0.0  1.308706  3.305476  4.576607   6.320577  4.239231   1.40915  0.632693         0.0 |    0.0 |     0.0 |
    | 2000-01-01 01:00:00 | 33.595953 |   7.7978  7.792567  7.701016  7.520354  6.928988   6.28758  6.102313     6.046087 | 0.0  1.287453  3.257758   4.50822   6.141508  4.347759  1.497594  0.676874         0.0 |    0.0 |     0.0 |
    | 2000-01-01 01:05:00 | 32.669991 | 7.778691  7.773202  7.682668  7.504993  6.952026  6.316069  6.115264     6.053303 | 0.0  1.273898  3.210424  4.433658    5.96974   4.43388  1.584998    0.7216         0.0 |    0.0 |     0.0 |
    | 2000-01-01 01:10:00 | 31.746727 | 7.759763  7.754191  7.664782  7.490487  6.971627  6.344352  6.128826     6.060972 | 0.0   1.26192  3.163027  4.355392   5.805984  4.499259  1.671033  0.766882         0.0 |    0.0 |     0.0 |
    | 2000-01-01 01:15:00 | 30.826009 | 7.741038  7.735526  7.647378  7.476732    6.9882  6.372255  6.142966     6.069099 | 0.0  1.248281  3.114796  4.275101   5.650588  4.545702  1.755345  0.812692         0.0 |    0.0 |     0.0 |
    | 2000-01-01 01:20:00 |  29.90862 | 7.722559  7.717194  7.630447  7.463635  7.002128   6.39963  6.157645     6.077689 | 0.0  1.231953  3.065177  4.193885   5.503583  4.575088  1.837578  0.858973         0.0 |    0.0 |     0.0 |
    | 2000-01-01 01:25:00 | 28.995741 | 7.704362  7.699185   7.61397  7.451112  7.013759  6.426349  6.172821     6.086745 | 0.0  1.213159  3.013997  4.112462   5.364746  4.589298  1.917377  0.905646         0.0 |    0.0 |     0.0 |
    | 2000-01-01 01:30:00 | 28.088571 | 7.686473  7.681497  7.597922  7.439089  7.023412  6.452307  6.188448     6.096271 | 0.0    1.1926  2.961407  4.031324   5.233666  4.590165    1.9944  0.952608         0.0 |    0.0 |     0.0 |
    | 2000-01-01 01:35:00 | 27.188143 | 7.668908   7.66413  7.582275  7.427499  7.031367  6.477418  6.204477     6.106269 | 0.0  1.171006  2.907754  3.950835   5.109804  4.579438  2.068329  0.999737         0.0 |    0.0 |     0.0 |
    | 2000-01-01 01:40:00 | 26.295265 | 7.651674  7.647084  7.567008  7.416286  7.037874  6.501617  6.220856     6.116738 | 0.0  1.148938  2.853456  3.871283   4.992556  4.558747  2.138869  1.046892         0.0 |    0.0 |     0.0 |
    | 2000-01-01 01:45:00 | 25.410533 | 7.634772  7.630363  7.552098  7.405402   7.04315  6.524855  6.237534     6.127677 | 0.0  1.126766  2.798918  3.792896   4.881293  4.529596  2.205762  1.093916         0.0 |    0.0 |     0.0 |
    | 2000-01-01 01:50:00 | 24.534379 | 7.618202  7.613965  7.537528  7.394807  7.047381  6.547101  6.254456     6.139083 | 0.0  1.104704  2.744492  3.715857     4.7754  4.493345  2.268783  1.140637         0.0 |    0.0 |     0.0 |
    | 2000-01-01 01:55:00 | 23.667106 | 7.601959  7.597889   7.52328  7.384467  7.050727  6.568336  6.271569     6.150952 | 0.0  1.082868   2.69046  3.640305   4.674294  4.451212  2.327746  1.186872         0.0 |    0.0 |     0.0 |

>>> round_(model.check_waterbalance(conditions))
0.0

.. _wq_widths_dead_storage_inflow:

Dead storage and inflow
_______________________

|wq_widths| allows defining cross-sections whose flow widths are zero up to a certain
height while their total widths are not (or, more generally, whose flow widths are much
smaller than their total widths).  This results in "dead" storage areas that do not
contribute to water routing.  Such geometries are reasonable in principle, but the main
models using |wq_widths| might not be prepared to handle them well.  This and the
following example demonstrate this for |sw1d_channel|.

We set the flow widths to start 1 m above the channel bottom, while the total widths
remain 5 m everywhere.  So, each cross-section has a "dead" storage area of 5 m² at its
bottom:

>>> set_geometry(
...     heights_=[5.0, 6.0, 6.0],
...     flowwidths_=[0.0, 0.0, 5.0],
...     totalwidths_=[5.0, 5.0, 5.0],
... )

The channel is initially empty and receives an inflow of 5 m³/s during the first hour:

>>> inflow.sequences.sim.series = [5.0] * 12 + [0.0] * 12
>>> prepare_inits(hs=[0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0])

The inflowing water first fills the first segment's dead storage area.  Even after its
water level exceeds the 6 m flow threshold, no water flows into the second segment.
This is because |sw1d_lias| determines the flow area of the cross-section between both
segments based on a weighted average of both segments' water levels (with a weight of
0.6 for the first segment).  While the second segment is still empty, this average
reaches the flow threshold only when the first segment's water level exceeds about 6.67
m.  Then, water flows in pulses.  This results from the large water-level difference,
the long internal integration steps (up to the simulation step size of 300 s), and the
strong friction when the averaged water level is close to the flow threshold
(|sw1d_lias| calculates friction based on the previous discharge).  Hence, the first
segment's water level decreases only slowly, while the second segment's water level
remains far below the flow threshold.  The remaining segments receive no water at all:

.. integration-test::

    >>> conditions = test("wq_widths_dead_storage_inflow", get_conditions="2000-01-01 00:00")
    |                date | timestep |                                              waterlevels |                                              discharges | inflow | outflow |
    --------------------------------------------------------------------------------------------------------------------------------------------------------------------------
    | 2000-01-01 00:00:00 |    300.0 |     5.15       5.0  5.0  5.0  5.0  5.0  5.0          5.0 | 5.0       0.0  0.0  0.0  0.0  0.0  0.0  0.0         0.0 |    5.0 |     0.0 |
    | 2000-01-01 00:05:00 |    300.0 |      5.3       5.0  5.0  5.0  5.0  5.0  5.0          5.0 | 5.0       0.0  0.0  0.0  0.0  0.0  0.0  0.0         0.0 |    5.0 |     0.0 |
    | 2000-01-01 00:10:00 |    300.0 |     5.45       5.0  5.0  5.0  5.0  5.0  5.0          5.0 | 5.0       0.0  0.0  0.0  0.0  0.0  0.0  0.0         0.0 |    5.0 |     0.0 |
    | 2000-01-01 00:15:00 |    300.0 |      5.6       5.0  5.0  5.0  5.0  5.0  5.0          5.0 | 5.0       0.0  0.0  0.0  0.0  0.0  0.0  0.0         0.0 |    5.0 |     0.0 |
    | 2000-01-01 00:20:00 |    300.0 |     5.75       5.0  5.0  5.0  5.0  5.0  5.0          5.0 | 5.0       0.0  0.0  0.0  0.0  0.0  0.0  0.0         0.0 |    5.0 |     0.0 |
    | 2000-01-01 00:25:00 |    300.0 |      5.9       5.0  5.0  5.0  5.0  5.0  5.0          5.0 | 5.0       0.0  0.0  0.0  0.0  0.0  0.0  0.0         0.0 |    5.0 |     0.0 |
    | 2000-01-01 00:30:00 |    300.0 |     6.05       5.0  5.0  5.0  5.0  5.0  5.0          5.0 | 5.0       0.0  0.0  0.0  0.0  0.0  0.0  0.0         0.0 |    5.0 |     0.0 |
    | 2000-01-01 00:35:00 | 113.6712 |      6.2       5.0  5.0  5.0  5.0  5.0  5.0          5.0 | 5.0       0.0  0.0  0.0  0.0  0.0  0.0  0.0         0.0 |    5.0 |     0.0 |
    | 2000-01-01 00:40:00 |    132.0 |     6.35       5.0  5.0  5.0  5.0  5.0  5.0          5.0 | 5.0       0.0  0.0  0.0  0.0  0.0  0.0  0.0         0.0 |    5.0 |     0.0 |
    | 2000-01-01 00:45:00 |      6.0 |      6.5       5.0  5.0  5.0  5.0  5.0  5.0          5.0 | 5.0       0.0  0.0  0.0  0.0  0.0  0.0  0.0         0.0 |    5.0 |     0.0 |
    | 2000-01-01 00:50:00 |    300.0 |     6.65       5.0  5.0  5.0  5.0  5.0  5.0          5.0 | 5.0       0.0  0.0  0.0  0.0  0.0  0.0  0.0         0.0 |    5.0 |     0.0 |
    | 2000-01-01 00:55:00 |    300.0 |      6.8       5.0  5.0  5.0  5.0  5.0  5.0          5.0 | 5.0       0.0  0.0  0.0  0.0  0.0  0.0  0.0         0.0 |    5.0 |     0.0 |
    | 2000-01-01 01:00:00 |    300.0 | 6.774572  5.016952  5.0  5.0  5.0  5.0  5.0          5.0 | 0.0  0.847584  0.0  0.0  0.0  0.0  0.0  0.0         0.0 |    0.0 |     0.0 |
    | 2000-01-01 01:05:00 |    300.0 | 6.774448  5.017035  5.0  5.0  5.0  5.0  5.0          5.0 | 0.0  0.004156  0.0  0.0  0.0  0.0  0.0  0.0         0.0 |    0.0 |     0.0 |
    | 2000-01-01 01:10:00 |    300.0 | 6.766103  5.022598  5.0  5.0  5.0  5.0  5.0          5.0 | 0.0  0.278148  0.0  0.0  0.0  0.0  0.0  0.0         0.0 |    0.0 |     0.0 |
    | 2000-01-01 01:15:00 |    300.0 | 6.765878  5.022748  5.0  5.0  5.0  5.0  5.0          5.0 | 0.0   0.00751  0.0  0.0  0.0  0.0  0.0  0.0         0.0 |    0.0 |     0.0 |
    | 2000-01-01 01:20:00 |    300.0 | 6.760942  5.026039  5.0  5.0  5.0  5.0  5.0          5.0 | 0.0  0.164528  0.0  0.0  0.0  0.0  0.0  0.0         0.0 |    0.0 |     0.0 |
    | 2000-01-01 01:25:00 |    300.0 | 6.760628  5.026248  5.0  5.0  5.0  5.0  5.0          5.0 | 0.0  0.010478  0.0  0.0  0.0  0.0  0.0  0.0         0.0 |    0.0 |     0.0 |
    | 2000-01-01 01:30:00 |    300.0 | 6.757121  5.028586  5.0  5.0  5.0  5.0  5.0          5.0 | 0.0   0.11691  0.0  0.0  0.0  0.0  0.0  0.0         0.0 |    0.0 |     0.0 |
    | 2000-01-01 01:35:00 |    300.0 | 6.756727  5.028849  5.0  5.0  5.0  5.0  5.0          5.0 | 0.0  0.013122  0.0  0.0  0.0  0.0  0.0  0.0         0.0 |    0.0 |     0.0 |
    | 2000-01-01 01:40:00 |    300.0 | 6.753994  5.030671  5.0  5.0  5.0  5.0  5.0          5.0 | 0.0  0.091106  0.0  0.0  0.0  0.0  0.0  0.0         0.0 |    0.0 |     0.0 |
    | 2000-01-01 01:45:00 |    300.0 |  6.75353   5.03098  5.0  5.0  5.0  5.0  5.0          5.0 | 0.0  0.015458  0.0  0.0  0.0  0.0  0.0  0.0         0.0 |    0.0 |     0.0 |
    | 2000-01-01 01:50:00 |    300.0 | 6.751277  5.032482  5.0  5.0  5.0  5.0  5.0          5.0 | 0.0  0.075105  0.0  0.0  0.0  0.0  0.0  0.0         0.0 |    0.0 |     0.0 |
    | 2000-01-01 01:55:00 |    300.0 | 6.750752  5.032832  5.0  5.0  5.0  5.0  5.0          5.0 | 0.0  0.017496  0.0  0.0  0.0  0.0  0.0  0.0         0.0 |    0.0 |     0.0 |

>>> round_(model.check_waterbalance(conditions))
0.0

.. _wq_widths_dead_storage_outflow:

Dead storage and outflow
________________________

We keep the geometry of the :ref:`wq_widths_dead_storage_inflow` example.  Now, all
segments are initially filled up to 6.2 m (0.2 m above the flow threshold), there is no
inflow, and |sw1d_q_out| withdraws 1 m³/s from the last segment during the first 45
minutes:

>>> inflow.sequences.sim.series = 0.0
>>> outflow.sequences.sim.series = [1.0] * 9 + [0.0] * 15
>>> prepare_inits(hs=[1.2, 1.2, 1.2, 1.2, 1.2, 1.2, 1.2, 1.2])

Only the thin water layer above the flow threshold contributes to the flow areas.
Hence, the upstream segments resupply the last segment only slowly, and its water level
approaches the flow threshold.  When |sw1d_q_out| stops withdrawing water, it is only
about 3 cm above the threshold and recovers very slowly afterwards:

.. integration-test::

    >>> conditions = test("wq_widths_dead_storage_outflow", get_conditions="2000-01-01 00:00")
    |                date | timestep |                                                                       waterlevels |                                                                            discharges | inflow | outflow |
    ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
    | 2000-01-01 00:00:00 |    300.0 |      6.2       6.2       6.2       6.2       6.2       6.2       6.2         6.18 | 0.0       0.0       0.0       0.0       0.0       0.0       0.0       0.0         1.0 |    0.0 |     1.0 |
    | 2000-01-01 00:05:00 |    300.0 |      6.2       6.2       6.2       6.2       6.2       6.2  6.199322     6.160452 | 0.0       0.0       0.0       0.0       0.0       0.0       0.0  0.022602         1.0 |    0.0 |     1.0 |
    | 2000-01-01 00:10:00 |    300.0 |      6.2       6.2       6.2       6.2       6.2  6.199984  6.196997     6.142018 | 0.0       0.0       0.0       0.0       0.0       0.0  0.000797   0.07828         1.0 |    0.0 |     1.0 |
    | 2000-01-01 00:15:00 |    300.0 |      6.2       6.2       6.2       6.2  6.199999  6.199753  6.196041     6.122887 | 0.0       0.0       0.0       0.0       0.0  0.000019  0.011589  0.043468         1.0 |    0.0 |     1.0 |
    | 2000-01-01 00:20:00 |    300.0 |      6.2       6.2       6.2       6.2  6.199956  6.199535  6.194633     6.104072 | 0.0       0.0       0.0       0.0  0.000001  0.001463  0.012324   0.05925         1.0 |    0.0 |     1.0 |
    | 2000-01-01 00:25:00 |    300.0 |      6.2       6.2       6.2  6.199996  6.199879    6.1993  6.193624     6.085035 | 0.0       0.0       0.0       0.0  0.000199  0.002743  0.014505  0.048149         1.0 |    0.0 |     1.0 |
    | 2000-01-01 00:30:00 |    300.0 |      6.2       6.2  6.199999  6.199985  6.199778  6.199085    6.1925     6.066078 | 0.0       0.0       0.0  0.000025  0.000567  0.003932  0.014702  0.052162         1.0 |    0.0 |     1.0 |
    | 2000-01-01 00:35:00 |    300.0 |      6.2       6.2  6.199997  6.199966  6.199667  6.198867  6.191572      6.04701 | 0.0       0.0  0.000003  0.000093  0.001069  0.004767  0.015645  0.046571         1.0 |    0.0 |     1.0 |
    | 2000-01-01 00:40:00 | 3.839261 |      6.2       6.2  6.199991  6.199937  6.199553  6.198657  6.190618     6.027965 | 0.0       0.0  0.000016  0.000218  0.001625  0.005437  0.015927  0.047746         1.0 |    0.0 |     1.0 |
    | 2000-01-01 00:45:00 |    300.0 |      6.2  6.199998  6.199977    6.1999  6.199434  6.198355   6.19063     6.028387 | 0.0  0.000005  0.000072  0.000516  0.002415  0.006398  0.021502  0.021099         0.0 |    0.0 |     0.0 |
    | 2000-01-01 00:50:00 |    300.0 | 6.199999  6.199996  6.199959  6.199856   6.19931  6.198191   6.18983     6.029225 | 0.0  0.000013  0.000134  0.000739  0.002902  0.007034  0.015276  0.041938         0.0 |    0.0 |     0.0 |
    | 2000-01-01 00:55:00 |    300.0 | 6.199999  6.199992  6.199936  6.199809  6.199204  6.198002  6.189498     6.029773 | 0.0  0.000028  0.000225  0.000988  0.003366  0.006882  0.016322   0.02738         0.0 |    0.0 |     0.0 |
    | 2000-01-01 01:00:00 |    300.0 | 6.199997  6.199986  6.199909   6.19976  6.199105   6.19783  6.188907     6.030479 | 0.0  0.000053  0.000344  0.001252   0.00371  0.007011  0.015591  0.035289         0.0 |    0.0 |     0.0 |
    | 2000-01-01 01:05:00 |    300.0 | 6.199994  6.199978  6.199878   6.19971  6.199012  6.197647  6.188494     6.031079 | 0.0  0.000089   0.00049   0.00151  0.003992  0.007098  0.016255  0.030039         0.0 |    0.0 |     0.0 |
    | 2000-01-01 01:10:00 |    300.0 |  6.19999  6.199968  6.199845   6.19966   6.19892   6.19747  6.187989     6.031738 | 0.0  0.000139  0.000657  0.001753  0.004224  0.007287  0.016116  0.032933         0.0 |    0.0 |     0.0 |
    | 2000-01-01 01:15:00 |    300.0 | 6.199984  6.199955  6.199811  6.199611   6.19883   6.19729  6.187555     6.032357 | 0.0  0.000202  0.000838  0.001976   0.00443  0.007444   0.01647   0.03095         0.0 |    0.0 |     0.0 |
    | 2000-01-01 01:20:00 |    300.0 | 6.199976   6.19994  6.199777  6.199563  6.198739  6.197112  6.187092     6.032996 | 0.0  0.000278  0.001024  0.002178  0.004614  0.007628  0.016516  0.031947         0.0 |    0.0 |     0.0 |
    | 2000-01-01 01:25:00 |    300.0 | 6.199965  6.199923  6.199742  6.199514  6.198649  6.196933  6.186659     6.033619 | 0.0  0.000363   0.00121  0.002361  0.004785  0.007792  0.016737  0.031154         0.0 |    0.0 |     0.0 |
    | 2000-01-01 01:30:00 |    300.0 | 6.199951  6.199904  6.199708  6.199466  6.198558  6.196756  6.186221     6.034248 | 0.0  0.000454  0.001389  0.002527  0.004943   0.00796   0.01684  0.031448         0.0 |    0.0 |     0.0 |
    | 2000-01-01 01:35:00 |    300.0 | 6.199935  6.199884  6.199674  6.199418  6.198468  6.196578  6.185799      6.03487 | 0.0  0.000548  0.001557   0.00268  0.005092  0.008117  0.017002  0.031091         0.0 |    0.0 |     0.0 |
    | 2000-01-01 01:40:00 |    300.0 | 6.199916  6.199863  6.199641  6.199369  6.198377  6.196401  6.185378     6.035493 | 0.0   0.00064  0.001713   0.00282  0.005234   0.00827  0.017117   0.03113         0.0 |    0.0 |     0.0 |
    | 2000-01-01 01:45:00 |    300.0 | 6.199894   6.19984  6.199608  6.199321  6.198285  6.196224  6.184968     6.036111 | 0.0  0.000728  0.001855  0.002951  0.005369  0.008416  0.017249  0.030934         0.0 |    0.0 |     0.0 |
    | 2000-01-01 01:50:00 |    300.0 |  6.19987  6.199817  6.199576  6.199272  6.198193  6.196048  6.184562     6.036729 | 0.0  0.000808  0.001984  0.003072  0.005499  0.008558  0.017361  0.030881         0.0 |    0.0 |     0.0 |
    | 2000-01-01 01:55:00 |    300.0 | 6.199843  6.199792  6.199543  6.199224  6.198101  6.195873  6.184164     6.037344 | 0.0   0.00088  0.002099  0.003186  0.005624  0.008694  0.017475  0.030746         0.0 |    0.0 |     0.0 |

>>> round_(model.check_waterbalance(conditions))
0.0

|sw1d_q_out| limits its computation time step based on the flow area (see method
|sw1d_model.Calc_MaxTimeStep_V4|).  So, the time steps approach zero when the last
segment's water level approaches the flow threshold.  If |sw1d_q_out| withdrew water
for ten more minutes, the simulation would stall with time steps of about 6e-12 s
because the withdrawn volumes would become too small to change the segment's total
water volume in floating-point arithmetic.  Without dead storage, the water volume
shrinks together with the flow area and soon reaches zero, so the simulation does not
stall (see the :ref:`sw1d_channel_excessive_water_withdrawal` example).

Hence, dead storage areas defined via |wq_widths| should be used with care, at least
when combined with |sw1d_lias|, |sw1d_q_out|, or similar routing models.
"""

from hydpy.core import modeltools
from hydpy.interfaces import routinginterfaces
from hydpy.exe.modelimports import *
from hydpy.models.wq import wq_model


class Model(wq_model.WidthsModel, routinginterfaces.CrossSectionModel_V2):
    """|wq_widths.DOCNAME.complete|."""

    DOCNAME = modeltools.DocName(
        short="WQ-Widths", description="tabulated widths river profile submodel"
    )
    __HYDPY_ROOTMODEL__ = False

    INLET_METHODS = ()
    OBSERVER_METHODS = ()
    RECEIVER_METHODS = ()
    RUN_METHODS = ()
    INTERFACE_METHODS = (
        wq_model.Use_WaterDepth_V5,
        wq_model.Use_WaterLevel_V5,
        wq_model.Use_WettedArea_V2,
        wq_model.Get_WaterDepth_V1,
        wq_model.Get_WaterLevel_V1,
        wq_model.Get_WettedArea_V3,
        wq_model.Get_WettedPerimeter_V2,
    )
    ADD_METHODS = (
        wq_model.Set_WaterDepth_V1,
        wq_model.Set_WaterLevel_V1,
        wq_model.Set_TotalArea_V1,
        wq_model.Calc_WaterDepth_V3,
        wq_model.Calc_WaterDepth_V4,
        wq_model.Calc_WaterLevel_V2,
        wq_model.Calc_Index_Excess_Weight_V1,
        wq_model.Calc_FlowWidths_V1,
        wq_model.Calc_TotalWidths_V1,
        wq_model.Calc_FlowAreas_V1,
        wq_model.Calc_TotalAreas_V1,
        wq_model.Calc_FlowPerimeters_V1,
        wq_model.Calc_FlowArea_V1,
        wq_model.Calc_TotalArea_V1,
        wq_model.Calc_FlowPerimeter_V1,
    )
    OUTLET_METHODS = ()
    SENDER_METHODS = ()
    SUBMODELINTERFACES = ()
    SUBMODELS = ()


tester = Tester()
cythonizer = Cythonizer()
