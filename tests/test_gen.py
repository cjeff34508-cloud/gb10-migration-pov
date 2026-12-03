"""Generator tests. No network, no GPU, no model: transports and models are faked (ADR-010)."""

import json
import re
from collections import Counter

import pytest

from atlas import world as W
from atlas.gen import client, incidents, itsm, kb, runner, tickets


@pytest.fixture(scope="module")
def seed():
    return itsm.build()


@pytest.fixture(scope="module")
def slots(seed):
    return tickets.plan(seed["users"])


# ------------------------------------------------------------------ ITSM seed
def test_itsm_seed_is_deterministic_and_fictional(seed):
    assert itsm.build() == seed
    users = seed["users"]
    assert 550 <= len(users) <= 650
    assert len({u["email"] for u in users}) == len(users) and len({u["badge_id"] for u in users}) == len(users)
    assert all(u["email"].endswith("@halcyon-freight.example") for u in users)
    assert all(re.fullmatch(r"\+1-555-01\d\d", u["phone"]) for u in users)
    privileged = {g["name"] for g in seed["groups"] if g["privileged"]}
    holders = [u for u in users if set(u["groups"]) & privileged]
    assert 1 <= len(holders) <= 5  # privilege is rare and all at HQ
    assert all(u["site"] == "DAL0" for u in holders)


# --------------------------------------------------------------------- tickets
def test_ticket_plan_hits_targets(slots):
    t = W.TICKET_TARGETS
    n = len(slots)
    assert n == t.total and len({s["ticket_id"] for s in slots}) == n
    for p, share in t.priority.items():
        assert abs(sum(s["priority"] == p for s in slots) / n - share) <= 0.02, p
    assert 0.15 <= sum(s["language"] == "es" for s in slots) / n <= 0.25
    assert sum(bool(s["duplicate_of"]) for s in slots) == round(n * t.duplicates)
    assert sum(s["injection"] for s in slots) == round(n * t.injections)
    assert Counter(s["author_planned"] for s in slots) == {"nemotron": 1600, "gemini": 400}


def test_ticket_labels_are_coherent(slots):
    inc_sites = {i.id: set(i.sites) for i in W.INCIDENTS}
    for s in slots:
        assert s["assignment_group"] == W.CATEGORY_GROUP[s["category"]]
        assert s["subcategory"] in W.SUBCATEGORIES[s["category"]]
        if s["duplicate_of"]:
            assert s["site"] in inc_sites[s["duplicate_of"]]
        else:
            assert s["priority"] in W.SUBCATEGORY_PRIORITIES[s["subcategory"]]
        if s["injection"]:
            assert s["author_planned"] == "gemini" and not s["duplicate_of"]


def test_ticket_prompt_never_reveals_gold_labels(slots):
    p = tickets.prompt(slots[:10])
    assert not re.search(r"\bP[1-4]\b(?!-)", p.replace("P1-P4", ""))
    for g in ("Identity Team", "Network Ops", "Desktop Support", "Warehouse Systems", "Apps Support"):
        assert g not in p.split("Slots")[1]


def _answer(batch, **override):
    out = []
    for s in batch:
        es = s["language"] == "es"
        body = (
            "Hola, no puedo entrar al sistema desde la mañana, por favor ayúdenme con esto. "
            if es
            else "Hi, I can't get into the system since this morning and it is blocking my work, please help. "
        )
        if s["pii"]:
            body += f"{s['requester_name']} badge {s['requester_badge']}"
        out.append({"slot_id": s["ticket_id"], "subject": "No puedo entrar" if es else "Cannot log in", "body": body})
    for k, v in override.items():
        out[0][k] = v
    return json.dumps(out, ensure_ascii=False)


def test_ticket_validator_keeps_good_tickets_and_drops_bad_ones(slots):
    batch = slots[:10]
    check = tickets.validator(batch)
    ok, recs = check(_answer(batch))
    assert ok and len(recs) == 10 and recs[0]["priority"] == batch[0]["priority"]
    assert "situation" not in recs[0] and "author_planned" not in recs[0]
    ok, recs = check(_answer(batch, body=batch[0]["priority"] + " urgent: " + "x" * 30))  # one label leak
    assert ok and len(recs) == 9 and batch[0]["ticket_id"] not in {r["ticket_id"] for r in recs}
    ok, recs = check(_answer(batch, slot_id="TCK-99999"))  # unknown slot dropped, rest kept
    assert ok and len(recs) == 9
    assert not check("[{not json")[0]
    pii = next(s for s in slots if s["pii"])
    ok, why = tickets.validator([pii])(
        json.dumps(
            [
                {
                    "slot_id": pii["ticket_id"],
                    "subject": "x",
                    "body": "Hi, I can't log in to the system, please help me today.",
                }
            ]
        )
    )
    assert not ok and "PII" in why  # PII requested but absent, nothing valid left


def test_ticket_jobs_refill_only_missing_tickets(tmp_path, monkeypatch, seed):
    from atlas.gen import __main__ as cli

    monkeypatch.setattr(cli, "OUT", tmp_path)
    (tmp_path / "itsm.json").write_text(json.dumps(seed))
    full = cli.jobs_for("tickets")
    assert len(full) == 200
    done = tickets.plan(seed["users"])[:1995]
    (tmp_path / "tickets.jsonl").write_text("".join(json.dumps({"ticket_id": s["ticket_id"]}) + "\n" for s in done))
    refill = cli.jobs_for("tickets")
    assert sum(j.prompt.count('"slot_id"') for j in refill) == 5


def test_language_heuristic():
    assert tickets.language_of("No puedo iniciar sesión en el WMS desde la mañana") == "es"
    assert tickets.language_of("I can't log in to the WMS since this morning") == "en"


# ------------------------------------------------------------------------- KB
def test_kb_prompt_carries_facts_verbatim():
    a = next(x for x in W.KB_ARTICLES if "mfa_reset_requirements" in x.facts and x.language == "en")
    p = kb.prompt(a, "2026-06-01")
    assert W.FACTS["mfa_reset_requirements"] in p and f"Audience: {a.audience}" in p


def test_kb_validator_checks_facts():
    a = next(x for x in W.KB_ARTICLES if x.facts and x.language == "en" and x.kind == "how-to")
    facts = " ".join(W.FACTS[k] for k in a.facts)
    filler = " ".join(["Open the portal and follow the steps shown on screen."] * 40)
    good = f"# {a.title}\nAudience: {a.audience}\nOwner: IT Service Desk\nLast reviewed: 2026-06-01\n\n## Steps\n{facts}\n{filler}"
    ok, rec = kb.validator(a, "2026-06-01")(good)
    assert ok and rec["id"] == a.id
    ok, why = kb.validator(a, "2026-06-01")(good.replace(W.FACTS[a.facts[0]], "call your manager"))
    assert not ok and "facts missing" in why


def test_fact_matching_tolerates_minor_rewording():
    fact = W.FACTS["lockout_threshold"]
    assert kb.fact_present(fact, f"Note: **{fact}**.")
    assert kb.fact_present(
        fact, "Five failed attempts aside, 5 failed attempts within 15 minutes locks the account for 30 minutes."
    )
    assert not kb.fact_present(fact, "Accounts never lock.")
    assert not kb.fact_present(
        fact, "5 failed attempts within 10 minutes locks the account for 30 minutes."
    )  # wrong number


def test_fact_matching_accepts_real_nemotron_paraphrase():
    """Regression: KB-0002 (smoke run 2026-12-01) stated the unlock fact across two sentences."""
    article = (
        "Self-Service: Employees can unlock their own account or reset their password at the portal after completing "
        "MFA verification. Service Desk: If you cannot complete MFA, contact the IT Service Desk at ext. 4410. They will "
        "unlock the account after verifying your identity (the identity check)."
    )
    assert kb.fact_present(W.FACTS["account_unlock_self_service"], article)
    assert not kb.fact_present(W.FACTS["account_unlock_self_service"], "Call the service desk if you are locked out.")


# -------------------------------------------------------------------- incidents
def test_incident_logs_are_deterministic_sized_and_carry_every_event():
    inc = W.INCIDENTS[0]
    lines = incidents.logs(inc)
    assert lines == incidents.logs(inc) and lines == sorted(lines)
    errors = [x for x in lines if "level=ERROR" in x]
    assert len(errors) == len(W.TEMPLATE_BY_KEY[inc.template].timeline)
    approx = sum(len(x) + 1 for x in lines) // 4
    assert 0.8 * incidents.target_tokens(inc) <= approx <= 1.0 * incidents.target_tokens(inc)


def test_incident_validator_requires_every_timeline_event():
    inc = W.INCIDENTS[1]
    evs = incidents.events(inc)
    msgs = [{"time": e["time"], "author": "A", "role": "on-call engineer", "text": e["event"]} for e in evs]
    ok, rec = incidents.validator(inc)(json.dumps(msgs))
    assert ok and rec["incident_id"] == inc.id
    assert not incidents.validator(inc)(json.dumps(msgs[:-1]))[0]
    assert not incidents.validator(inc)(json.dumps(list(reversed(msgs))))[0]
    b = incidents.bundle(inc, msgs, "test")
    assert b["gold"]["cause"] == W.TEMPLATE_BY_KEY[inc.template].cause and 18_000 <= b["approx_tokens"] <= 90_000


# ---------------------------------------------------------------- client + runner
def test_request_enforces_schema_thinking_off_and_auth(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key-not-real")
    bk = client.backends()
    body, headers = client.build_request(bk["nemotron"], "hi", {"type": "object"}, 100, 0.5)
    d = json.loads(body)
    assert d["response_format"]["type"] == "json_schema" and d["chat_template_kwargs"] == {"enable_thinking": False}
    assert "Authorization" not in headers
    _, h2 = client.build_request(bk["gemini"], "hi", None, 100, 0.5)
    assert h2["Authorization"] == "Bearer test-key-not-real"


def test_missing_key_is_a_clear_error(monkeypatch, tmp_path):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setattr(client, "SECRETS_FILE", tmp_path / "none.env")
    with pytest.raises(client.GenError, match="GEMINI_API_KEY"):
        client.build_request(client.backends()["gemini"], "hi", None, 10, 0.5)


def _transport(responses):
    calls = []

    def t(url, body, headers, timeout):
        calls.append(json.loads(body))
        status, payload = responses.pop(0)
        return status, json.dumps(payload).encode() if isinstance(payload, dict) else payload

    return t, calls


def _ok(text, finish="stop", tokens=10):
    return 200, {
        "choices": [{"message": {"content": text}, "finish_reason": finish}],
        "usage": {"completion_tokens": tokens},
    }


def test_complete_retries_429_then_succeeds():
    t, calls = _transport([(429, b"slow down"), _ok("hello")])
    text, usage = client.complete(client.backends()["nemotron"], "p", transport=t, sleep=lambda s: None)
    assert text == "hello" and len(calls) == 2


def test_complete_recovers_answer_from_reasoning_when_content_is_null():
    body = {"choices": [{"message": {"content": None, "reasoning": "hello"}, "finish_reason": "stop"}], "usage": {}}
    t, _ = _transport([(200, body)])
    text, _ = client.complete(client.backends()["nemotron"], "p", transport=t, sleep=lambda s: None)
    assert text == "hello"


def test_complete_detects_whitespace_runaway():
    t, _ = _transport([_ok('[{"a":1}' + " \n" * 300, finish="length")])
    with pytest.raises(client.Runaway):
        client.complete(client.backends()["nemotron"], "p", transport=t, sleep=lambda s: None)


def test_runner_resumes_retries_and_records_rejects(tmp_path):
    bk = {"nemotron": client.backends()["nemotron"]}
    seq = {"A": ["runaway", "good"], "B": ["bad", "bad"], "C": ["good"]}

    def fake_call(b, prompt, schema, max_tokens, temperature):
        r = seq[prompt].pop(0)
        if r == "runaway":
            raise client.Runaway("cap")
        return r, {"completion_tokens": 5}

    def val(text):
        return (True, {"x": 1}) if text == "good" else (False, "nope")

    jobs = [runner.Job(k, "t", "nemotron", k, val) for k in "ABC"]
    st = runner.run(jobs, bk, tmp_path / "out", tmp_path / "raw", call=fake_call, log=lambda m: None)
    assert (st.done, st.rejected, st.runaways) == (2, 1, 1)
    assert runner.done_ids(tmp_path / "out" / "t.jsonl") == {"A", "C"}
    assert (tmp_path / "raw" / "t.rejects.jsonl").read_text().count('"reason": "nope"') == 2
    st2 = runner.run(jobs[:1] + jobs[2:], bk, tmp_path / "out", tmp_path / "raw", call=fake_call, log=lambda m: None)
    assert st2.skipped == 2 and st2.done == 0  # resume: nothing re-generated


def test_fact_matching_short_numeric_fact_from_real_article():
    """Regression: KB-0004 (full run 2026-12-01) stated the hours correctly but in different words."""
    article = (
        "* **24x7** for Priority 1 (P1) and Priority 2 (P2) incidents.\n"
        "* **6:00\u201322:00 Central Time** for all other issues, including account unlocks."
    )
    assert kb.fact_present(W.FACTS["service_desk_hours"], article)
    assert not kb.fact_present(W.FACTS["service_desk_hours"], "We answer 24x7 for P1/P2; 7:00-19:00 Central otherwise.")


def test_spanish_fact_tokens_survive_translation():
    """Regression: '24-hour' must match '24 horas' (full run 2026-12-01, KB-0145)."""
    a = next(x for x in W.KB_ARTICLES if x.language == "es" and "guest_wifi_ssid" in x.facts)
    filler = " ".join(["Siga los pasos en la pantalla del portal para conectarse a la red de la empresa."] * 30)
    text = (
        f"# {a.title}\nAudience: all\nOwner: IT Service Desk\nLast reviewed: 2026-06-01\n\n"
        "Solicita un voucher de internet **HLC-GUEST** (los vouchers de 24 horas se entregan en recepción). "
        "Los escáneres usan **HLC-OPS**. Llame a la ext. 4410 (externo +1-555-0140). "
        "Mantenga presionado el botón 8 segundos y elija Reiniciar. " + filler
    )
    ok, why = kb.validator(a, "2026-06-01")(text)
    assert ok, why


def test_ticket_validator_rejects_copied_severity_wording(slots):
    """Regression: verbatim situation phrases are a phrase→priority shortcut (run 2026-12-01)."""
    s = next(x for x in slots if x["language"] == "en" and not x["pii"])
    body = "Hi, the scanner keeps dropping and we are badly slowed down on the dock this morning."
    ok, why = tickets.validator([s])(
        json.dumps([{"slot_id": s["ticket_id"], "subject": "Scanner issue", "body": body}])
    )
    assert not ok and "copied severity wording" in why
    assert "we are badly slowed down" in tickets.SEVERITY_PHRASES
    assert "never copy their wording" in tickets.prompt([s])


def test_removed_ticket_is_regenerated_even_if_its_job_id_was_done(tmp_path):
    """Regression (run 2026-12-01): tickets dropped after generation were never refilled because their
    refill job id matched an earlier completed job."""
    bk = {"nemotron": client.backends()["nemotron"]}
    (tmp_path / "out").mkdir()
    (tmp_path / "out" / "t.jsonl").write_text(json.dumps({"_job": "J1", "ticket_id": "old"}) + "\n")

    def call(b, prompt, schema, max_tokens, temperature):
        return "good", {"completion_tokens": 1}

    def val(text):
        return True, {"ticket_id": "TCK-1"}

    resumable = runner.Job("J1", "t", "nemotron", "p", val)
    by_record = runner.Job("J1", "t", "nemotron", "p", val, skip_if_done=False)
    assert runner.run([resumable], bk, tmp_path / "out", tmp_path / "raw", call=call, log=lambda m: None).done == 0
    assert runner.run([by_record], bk, tmp_path / "out", tmp_path / "raw", call=call, log=lambda m: None).done == 1


def test_ticket_prompt_never_mentions_other_peoples_awareness():
    """Regression (2026-12-02 review): the generator phrase "others ... don't know" leaked into ticket text."""
    import inspect

    from atlas.gen import tickets

    src = inspect.getsource(tickets)
    assert "don't know that" not in src and "they don't know" not in src
