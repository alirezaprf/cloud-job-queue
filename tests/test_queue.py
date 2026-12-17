from contextlib import nullcontext
from io import BytesIO
from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4

import pytest

import api
import executor
import job_creator


@pytest.fixture
def client():
    return api.app.test_client()


def test_upload_uses_server_id(client, monkeypatch):
    save = Mock()
    monkeypatch.setattr(api.sss, "upload_file", save)
    monkeypatch.setattr(api.db, "add_upload", Mock())
    r = client.post("/upload", data={"file": (BytesIO(b"abc"), "sample.txt")})
    assert r.status_code == 201
    save.assert_called_once_with(b"abc", r.json["upload_id"])
    api.db.add_upload.assert_called_once_with(r.json["upload_id"])


def test_upload_limits(client):
    assert client.post("/upload").status_code == 400
    assert client.post("/upload", data={"file": (BytesIO(b"a" * 65537), "a")}).status_code == 413


@pytest.mark.parametrize("route", ["/execute", "/results"])
def test_missing_id(client, route):
    assert client.post(route).status_code == 400


def test_unknown_upload(client, monkeypatch):
    monkeypatch.setattr(api.db, "get_upload_enable", lambda _: False)
    assert client.post("/execute", data={"upload_id": str(uuid4())}).status_code == 404


def test_commit_before_ack(monkeypatch):
    events = []
    channel = Mock()
    channel.basic_ack.side_effect = lambda **kw: events.append("ack")
    monkeypatch.setattr(job_creator.sss, "read_file", lambda _: b"abc")
    monkeypatch.setattr(job_creator.db, "add_job", lambda *args: events.append("commit"))
    job_creator.recv(channel, SimpleNamespace(delivery_tag=1), None, str(uuid4()).encode())
    assert events == ["commit", "ack"]


def test_no_ack_on_failure(monkeypatch):
    channel = Mock()
    monkeypatch.setattr(job_creator.sss, "read_file", lambda _: b"abc")
    monkeypatch.setattr(job_creator.db, "add_job", Mock(side_effect=RuntimeError))
    with pytest.raises(RuntimeError):
        job_creator.recv(channel, SimpleNamespace(delivery_tag=1), None, str(uuid4()).encode())
    channel.basic_ack.assert_not_called()


def test_malformed_message():
    channel = Mock()
    job_creator.recv(channel, SimpleNamespace(delivery_tag=2), None, b"bad")
    channel.basic_reject.assert_called_once_with(delivery_tag=2, requeue=False)


@pytest.mark.parametrize("data,expected", [(b"abc", "done"), (b"\xff", "failed")])
def test_one_terminal_write(monkeypatch, data, expected):
    monkeypatch.setattr(executor.db, "cursor", lambda: nullcontext(None))
    monkeypatch.setattr(executor.db, "get_undone_job", lambda cur: {"id": 7, "job": data})
    monkeypatch.setattr(executor.db, "job_executed", Mock())
    assert executor.job()
    executor.db.job_executed.assert_called_once()
    assert executor.db.job_executed.call_args.args[2] == expected


def test_unicode():
    assert executor.analyze("سلام دنیا\n".encode()) == {"words": 2, "bytes": 18, "lines": 1}
