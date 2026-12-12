"""The model packages in the worker image (decision C-73; Proposal 4.2). Skipped where they are not
installed: the API image has none. The data here is SYNTHETIC and no project data is read."""

import hashlib
import importlib.metadata as md

import pytest

xgb = pytest.importorskip("xgboost")
sklearn = pytest.importorskip("sklearn")


@pytest.mark.req("DP-03", "EQ-04")
@pytest.mark.code("requirements-worker.txt", "requirements-worker.lock")
def test_the_pinned_model_packages_are_installed_without_gpu_libraries():
    assert md.version("xgboost-cpu") == "3.4.1" and md.version("scikit-learn") == "1.9.1"
    names = {d.metadata["Name"].lower() for d in md.distributions()}
    assert "xgboost" not in names and not any(n.startswith("nvidia") for n in names)


@pytest.mark.req("ML-01")
@pytest.mark.code("requirements-worker.txt")
def test_a_three_class_model_with_missing_values_trains_the_same_twice(tmp_path):
    import numpy as np

    rng = np.random.default_rng(7)  # SYNTHETIC
    x = rng.normal(size=(150, 4))
    x[::5, 1] = np.nan
    y = rng.integers(0, 3, size=150)

    def trained(name):
        model = xgb.train(
            {"objective": "multi:softprob", "num_class": 3, "max_depth": 3, "seed": 7,
             "nthread": 1}, xgb.DMatrix(x, label=y, missing=np.nan), num_boost_round=10,
        )  # fmt: skip
        path = tmp_path / name
        model.save_model(path)  # the native format, never pickle
        return hashlib.sha256(path.read_bytes()).hexdigest()

    assert trained("a.json") == trained("b.json")
