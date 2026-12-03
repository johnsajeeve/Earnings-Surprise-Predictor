"""The client for public sources that need no contact string (Ingestion IG-10; Project-Wide
SP-06, decision C-10). Responses are SYNTHETIC.
"""

import pytest

from earnings.clients import public
from earnings.clients.edgar import SourceError
from test_edgar_client import FakeResponse, FakeSession

HOSTS = ("raw.githubusercontent.com",)


@pytest.mark.req("IG-10")
@pytest.mark.code("src/earnings/clients/public.py")
def test_it_returns_the_payload_as_received_with_its_origin():
    session = FakeSession(FakeResponse(content=b"a,b\n1,2\n"))
    raw = public.PublicClient("a-source", HOSTS, session).get(f"https://{HOSTS[0]}/x.csv")
    assert (raw.source, raw.status, raw.body) == ("a-source", 200, b"a,b\n1,2\n")
    assert raw.url.endswith("/x.csv") and raw.retrieved_at.tzinfo is not None


@pytest.mark.req("SP-06", "IG-10")
@pytest.mark.code("src/earnings/clients/public.py")
def test_it_calls_only_its_own_hosts_over_https_and_sends_no_personal_contact(monkeypatch):
    monkeypatch.setenv("SEC_USER_AGENT", "Person person@example.org")
    session = FakeSession()
    client = public.PublicClient("a-source", HOSTS, session)
    for url in (
        f"http://{HOSTS[0]}/x",
        "https://example.org/x",
        f"https://{HOSTS[0]}.example.org/x",
        f"https://{HOSTS[0]}@example.org/x",
    ):
        with pytest.raises(ValueError, match="may only fetch"):
            client.get(url)
    assert session.calls == []  # refused before any request
    client.get(f"https://{HOSTS[0]}/x")
    headers = session.calls[0][1]
    assert headers == {"User-Agent": public.USER_AGENT} and "@" not in public.USER_AGENT


@pytest.mark.req("IG-10")
@pytest.mark.code("src/earnings/clients/public.py")
def test_a_failed_answer_is_an_error_and_not_a_payload():
    client = public.PublicClient("a-source", HOSTS, FakeSession(FakeResponse(status_code=404)))
    with pytest.raises(SourceError, match="404"):
        client.get(f"https://{HOSTS[0]}/x")
