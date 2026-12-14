def test_add_check_uncheck_and_list(client):
    created = client.post("/api/shopping-items", json={"name": " Milch ", "quantity": "2 Liter"})
    assert created.status_code == 201
    item = created.json()
    assert item["name"] == "Milch"
    assert item["checked"] is False

    checked = client.patch(f"/api/shopping-items/{item['id']}", json={"checked": True})
    assert checked.json()["checked"] is True
    unchecked = client.patch(f"/api/shopping-items/{item['id']}", json={"checked": False})
    assert unchecked.json()["checked"] is False

    items = client.get("/api/shopping-items").json()
    assert [(i["name"], i["quantity"]) for i in items] == [("Milch", "2 Liter")]


def test_quantity_is_optional(client):
    assert client.post("/api/shopping-items", json={"name": "Brot"}).json()["quantity"] == ""


def test_rejects_empty_name(client):
    assert client.post("/api/shopping-items", json={"name": ""}).status_code == 422


def test_delete_single_item(client):
    item = client.post("/api/shopping-items", json={"name": "Eier"}).json()
    assert client.delete(f"/api/shopping-items/{item['id']}").status_code == 204
    assert client.get("/api/shopping-items").json() == []
    assert client.delete(f"/api/shopping-items/{item['id']}").status_code == 404


def test_clear_removes_checked_and_unchecked(client):
    first = client.post("/api/shopping-items", json={"name": "Butter"}).json()
    client.post("/api/shopping-items", json={"name": "Käse"})
    client.patch(f"/api/shopping-items/{first['id']}", json={"checked": True})

    assert client.delete("/api/shopping-items").status_code == 204
    assert client.get("/api/shopping-items").json() == []
