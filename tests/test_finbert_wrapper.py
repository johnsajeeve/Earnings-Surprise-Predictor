"""The code around the model: batching, label order, the cut flag, the pinned download, the speed
record and the command line (Feature Engineering FE-05, FE-06, FE-09).

PyTorch, Transformers and the Hugging Face client are replaced by small stand-ins, so this runs
where they are not installed. Every text and score is SYNTHETIC.
"""

import contextlib
import hashlib
import json
import sys
from types import ModuleType, SimpleNamespace

import pytest

from earnings import finbert as fb
from requirement_support import repo_path
from test_sentence_scores import TURNS, FakeScorer, rows, split_on_stops, store


@pytest.fixture
def worker(test_db):
    from earnings.db import get_engine

    return get_engine("worker")


class _Logits:
    def __init__(self, table):
        self.table = table

    def softmax(self, axis):
        assert axis == -1
        return SimpleNamespace(tolist=lambda: self.table)


class _Tokenizer:
    """One token per word. Records the size of every batch it is asked to encode."""

    def __init__(self):
        self.batches = []

    def __call__(self, texts, truncation, padding=False, max_length=None, **_):
        ids = [t.split() for t in texts]
        if truncation:
            assert padding and max_length == fb.MAX_TOKENS
            self.batches.append(len(texts))
        return {"input_ids": ids, "texts": texts} if not truncation else {"texts": texts}


class _Model:
    # the model's own label order differs from ours on purpose
    config = SimpleNamespace(id2label={0: "Neutral", 1: "Positive", 2: "Negative"})

    def eval(self):
        return self

    def __call__(self, texts):
        # the first word is a number; it fixes the outputs, so a mixed-up order is visible
        numbers = [int(t.split()[0]) for t in texts]
        return SimpleNamespace(logits=_Logits([[0.5, n / 1000, 0.5 - n / 1000] for n in numbers]))


@pytest.fixture
def stand_ins(monkeypatch, tmp_path):
    tokenizer, asked = _Tokenizer(), []

    def snapshot_download(model, revision, allow_patterns, cache_dir, local_files_only=False):
        asked.append((model, revision, tuple(allow_patterns), local_files_only))
        return str(tmp_path)

    modules = {
        "torch": {"inference_mode": contextlib.nullcontext},
        "huggingface_hub": {"snapshot_download": snapshot_download},
        "transformers": {
            "AutoTokenizer": SimpleNamespace(from_pretrained=lambda p: tokenizer),
            "AutoModelForSequenceClassification": SimpleNamespace(
                from_pretrained=lambda p, use_safetensors: _Model()
            ),
        },
    }
    for name, content in modules.items():
        module = ModuleType(name)
        module.__dict__.update(content)
        monkeypatch.setitem(sys.modules, name, module)
    return SimpleNamespace(tokenizer=tokenizer, asked=asked, folder=tmp_path)


@pytest.mark.req("FE-05", "FE-06-AC1", "FR-16")
@pytest.mark.code("src/earnings/finbert.py")
def test_batches_keep_each_score_with_its_sentence_and_read_the_label_order(stand_ins):
    scorer = fb.FinBert(stand_ins.folder)
    lengths = [(i * 37) % 71 + 1 for i in range(70)]  # unsorted lengths, more than two batches
    lengths[5], lengths[9] = fb.MAX_TOKENS, fb.MAX_TOKENS + 1
    texts = [f"{i} " + "word " * (n - 1) for i, n in enumerate(lengths)]
    scores = scorer.score(texts)
    assert [round(s.positive * 1000) for s in scores] == list(range(70))
    assert all(s.neutral == 0.5 and abs(s.negative - (0.5 - s.positive)) < 1e-12 for s in scores)
    assert [i for i, s in enumerate(scores) if s.truncated] == [9]  # 512 fits, 513 is cut
    assert stand_ins.tokenizer.batches == [fb.BATCH, fb.BATCH, 6]
    assert scorer.score([]) == [] and scorer.revision == fb.REVISION
    # loaded from the local copy only, at the pinned revision
    assert stand_ins.asked == [(fb.MODEL_ID, fb.REVISION, tuple(fb.FILES), True)]


@pytest.mark.req("FE-05")
@pytest.mark.code("src/earnings/finbert.py")
def test_a_download_that_differs_from_the_pinned_files_is_refused(stand_ins, monkeypatch):
    for name in fb.FILES:
        (stand_ins.folder / name).write_bytes(f"SYNTHETIC {name}".encode())
    right = {n: hashlib.sha256(f"SYNTHETIC {n}".encode()).hexdigest() for n in fb.FILES}
    monkeypatch.setattr(fb, "SHA256", right)
    assert fb.download(stand_ins.folder)["sha256"] == right
    (stand_ins.folder / "model.safetensors").write_bytes(b"changed")
    with pytest.raises(RuntimeError, match="model.safetensors"):
        fb.download(stand_ins.folder)
    assert not any(f.endswith((".bin", ".pt", ".pkl")) for f in fb.FILES)  # no pickled weights


@pytest.mark.req("FE-09-AC1", "FE-29")
@pytest.mark.code("src/earnings/finbert.py")
def test_the_score_command_takes_up_where_it_stopped_and_records_speed_and_hardware(
    worker,
    monkeypatch,
    capsys,
):
    first, second = store(worker, TURNS, "synthetic-a"), store(worker, TURNS, "synthetic-b")
    scorer = FakeScorer(fb.REVISION)
    monkeypatch.setattr(fb, "FinBert", lambda cache: scorer)
    original = fb.score_many
    monkeypatch.setattr(fb, "score_many", lambda e, ids, s: original(e, ids, s, split_on_stops))
    monkeypatch.setattr(fb.sn, "splitter_version", lambda: "stand-in splitter")
    assert fb.main(["x", "score", "1"]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["transcripts"] == 1 and report["failed"] == []
    assert report["sentences_scored"] > 0 and report["sentences_per_second"] > 0
    assert report["hardware"]["logical_cpus"] >= 1 and report["hardware"]["memory_gb"] > 0
    assert report["revision"] == fb.REVISION and report["splitter"] == "stand-in splitter"
    assert {r.transcript_id for r in rows(worker)} == {first}
    assert fb.main(["x", "score"]) == 0  # only the other one is left
    assert json.loads(capsys.readouterr().out)["transcripts"] == 1
    assert {r.transcript_id for r in rows(worker)} == {first, second}
    original_remark = fb.remark
    monkeypatch.setattr(fb, "remark", lambda e: original_remark(e, fb.REVISION, split_on_stops))
    assert fb.main(["x", "remark"]) == 0
    assert json.loads(capsys.readouterr().out)["marks_updated"] == 0
    assert fb.main(["x"]) == 2


@pytest.mark.req("FE-09-AC1")
@pytest.mark.code("audits/evidence/wave-2.1.md")
def test_the_speed_record_is_there_with_the_hardware_and_both_projections():
    record = repo_path("audits/evidence/wave-2.1.md").read_text("utf-8")
    assert "sentences a second" in record and "logical CPUs" in record and "Core Ultra" in record
    assert "100-company set" in record and "all index members" in record
