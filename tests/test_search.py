import pytest
from rag.ingest import ingest
from rag.search import Corpus

@pytest.fixture(scope="module")
def C():
    ingest()
    return Corpus.load()

def test_weatherization_finds_p2(C): h = C.search("built during or after 2000 weatherization assessment")[0]; assert (h.doc_id, h.page) == ("rebate_form", 2)
def test_tenant_payee_finds_p4(C): h = C.search("tenant permission rebate payee rental")[0]; assert (h.doc_id, h.page) == ("rebate_form", 4)
def test_amounts_find_p3(C): assert C.search("per ton whole-home partial-home sizing bonus")[0].page == 3
def test_empty_query(C): assert C.search("   ") == []

# Beyond the plan
def test_enhanced_amount_found(C):
    assert any(h.doc_id in ("enhanced_form", "enhanced_rebates_page") for h in C.search("enhanced income-based heat pump rebate 16,000"))
def test_hit_text_truncated(C): assert all(len(h.text) <= 1200 for h in C.search("heat pump rebate", k=10))
def test_cite_as_has_page_only_for_pdfs(C):
    pdf = C.search("tenant permission rebate payee rental")[0]
    assert pdf.cite_as == "Residential Air Source Heat Pump Rebate Form (2026), p.4"
    page = next(h for h in C.search("renters landlord permission", k=10) if h.doc_id == "renters_landlords")
    assert page.cite_as == page.title and "p." not in page.cite_as
