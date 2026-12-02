from app.playbook import search, split_sections, tokenize


def test_tokenize_drops_stopwords_and_folds_plurals():
    assert tokenize("Why are the couriers late?") == ["courier", "late"]


def test_each_section_becomes_a_passage():
    md = "# Title\n\n## First\nOne.\n\n## Second\nTwo.\n"
    passages = split_sections("doc", md)
    assert [(p.title, p.section, p.text) for p in passages] == [("Title", "First", "One."), ("Title", "Second", "Two.")]


def test_finds_the_second_courier_rule():
    top = search("when can a courier request a second courier")[0]
    assert (top.doc, top.section) == ("heavy-orders", "Second courier rule")


def test_finds_compensation_thresholds():
    top = search("how much do we refund a customer whose order was 40 minutes late")[0]
    assert top.doc == "customer-compensation"


def test_dinner_question_finds_the_dinner_playbook():
    assert search("what should we do about dinner peak lateness")[0].doc == "dinner-peak"


def test_results_are_sorted_and_limited():
    results = search("courier fleet late", k=2)
    assert len(results) == 2 and results[0].score >= results[1].score


def test_unrelated_query_returns_nothing():
    assert search("quantum chromodynamics") == []


def test_search_endpoint(client):
    body = client.get("/playbook/search", params={"q": "fleet partner leaving"}).json()
    assert body[0]["doc"] == "fleet-partners"


def test_owner_section_is_within_five_results():
    # Regression: with only three results, the model was never shown "Who owns it"
    # and told the user the playbook names no owner.
    sections = [(p.doc, p.section) for p in search("dinner peak late orders action owner", k=5)]
    assert ("dinner-peak", "Who owns it") in sections
