from tests.test_auth import register
from tests.test_invoices import document_client
from tests.test_reviews import approve, processed, review


def test_duplicate_lookup_and_resolution_enable_validation(document_client, db):
    client, query, _ = document_client
    original = processed(document_client, db)
    duplicate = processed(document_client, db)
    page = client.get(original + "/duplicates" + query)
    assert page.status_code == 200 and page.json()["total"] == 1
    assert page.json()["items"][0]["id"] == duplicate.rsplit("/", 1)[1]
    assert approve(document_client, original).status_code == 409
    # Eight saved confirmations do not bypass a duplicate. Rejecting the spare
    # copy preserves its file/history and allows the original to be rechecked.
    spare = review(document_client, duplicate)
    assert client.post(duplicate + "/reject" + query, json={"revision": spare["revision"], "reason": "Copie de test en double"}).status_code == 200
    assert client.get(original + "/duplicates" + query).json()["total"] == 0
    current = review(document_client, original)
    checked = client.post(original + "/revalidate" + query, json={"revision": current["revision"]})
    assert checked.status_code == 200 and not checked.json()["issues"]
    assert checked.json()["confirmed_fields"] == current["confirmed_fields"]
    assert client.post(original + "/validate" + query, json={"revision": checked.json()["revision"]}).status_code == 200


def test_duplicate_lookup_is_tenant_scoped_and_paginated(document_client, db):
    client, query, _ = document_client
    first = processed(document_client, db)
    second = processed(document_client, db)
    processed(document_client, db)
    page = client.get(first + "/duplicates" + query + "&page_size=1&page=2").json()
    assert page["total"] == 2 and len(page["items"]) == 1
    assert client.get(first + "/duplicates" + query + "&page_size=0").status_code == 422
    client.post("/api/v1/auth/logout")
    other = register(client, "duplicate-other@example.com").json()["organizations"][0]["id"]
    assert client.get(first + "/duplicates" + f"?organization_id={other}").status_code == 404
    assert client.get(second + "/duplicates" + query).status_code == 404
