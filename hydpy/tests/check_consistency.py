"""Perform all available consistency checks."""

import os
import sys

from hydpy import models
from hydpy.core import testtools

print("Perform all available consistency checks:\n")
dirpath: str = models.__path__[0]
basemodels = sorted(
    fn
    for fn in os.listdir(dirpath)
    if os.path.isfile(os.path.join(dirpath, fn, f"{fn}_model.py"))
)
applicationmodels = sorted(
    fn.split(".")[0]
    for fn in os.listdir(dirpath)
    if (fn != "__init__.py") and os.path.isfile(os.path.join(dirpath, fn))
)
results: list[str] = []
for basemodel in basemodels:
    if subresult := testtools.perform_basemodelchecks(basemodel=basemodel, indent=4):
        results.append(f"Potential consistency problems for base model {basemodel}")
        results.append(f"{subresult}\n")
for applicationmodel in applicationmodels:
    if subresult := testtools.perform_applicationmodelchecks(
        applicationmodel=applicationmodel, indent=4
    ):
        results.append(
            f"Potential consistency problems for application model {applicationmodel}"
        )
        results.append(f"{subresult}\n")
if subresult := testtools.check_generalhooks(indent=4):
    results.append("Potential consistency problems between annotations and Mypy plugin")
    results.append(f"{subresult}\n")
if results:
    print("\n".join(results))
    sys.exit(1)
print("   nothing to report\n")
sys.exit(0)
