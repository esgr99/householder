from datetime import date
from io import BytesIO

from PIL import Image

from app.services.ocr import OcrError
from tests.conftest import make_image


def upload(client, data: bytes, filename: str = "bon.png"):
    return client.post("/api/receipts", files={"file": (filename, data, "image/png")})


def test_upload_prefills_fields_from_ocr(client, fake_ocr, settings):
    fake_ocr.text = "EDEKA\nSUMME EUR 23,45\n02.12.2026"
    response = upload(client, make_image())
    assert response.status_code == 201
    receipt = response.json()
    assert receipt["store"] == "EDEKA"
    assert receipt["total_amount"] == "23.45"
    assert receipt["purchase_date"] == "2026-12-02"
    assert receipt["confirmed"] is False
    assert len(list(settings.upload_dir.iterdir())) == 1


def test_upload_without_recognised_date_suggests_today(client, fake_ocr):
    fake_ocr.text = "Summe 5,00"
    receipt = upload(client, make_image()).json()
    assert receipt["purchase_date"] == date.today().isoformat()


def test_upload_survives_ocr_failure(client, fake_ocr):
    fake_ocr.error = OcrError("tesseract missing")
    response = upload(client, make_image())
    assert response.status_code == 201
    assert response.json()["total_amount"] is None


def test_rejects_non_images(client):
    assert upload(client, b"%PDF-1.4 not an image", "bon.pdf").status_code == 422


def test_rejects_too_large_upload(client, settings):
    settings.max_upload_bytes = 100
    assert upload(client, make_image()).status_code == 413


def test_stored_image_is_jpeg_without_metadata(client, settings):
    source = Image.new("RGB", (300, 300), "white")
    exif = Image.Exif()
    exif[0x010F] = "PhoneMaker"  # camera make
    buffer = BytesIO()
    source.save(buffer, "JPEG", exif=exif)

    receipt = upload(client, buffer.getvalue(), "bon.jpg").json()
    response = client.get(f"/api/receipts/{receipt['id']}/image")
    assert response.headers["content-type"] == "image/jpeg"
    assert not Image.open(BytesIO(response.content)).getexif()


def test_confirm_requires_amount_and_date(client):
    receipt = upload(client, make_image()).json()
    response = client.patch(f"/api/receipts/{receipt['id']}", json={"confirmed": True})
    assert response.status_code == 422


def test_correct_and_confirm(client):
    receipt = upload(client, make_image()).json()
    response = client.patch(
        f"/api/receipts/{receipt['id']}",
        json={"store": "Bäckerei", "total_amount": "3.20", "confirmed": True},
    )
    assert response.status_code == 200
    assert response.json()["store"] == "Bäckerei"
    assert response.json()["confirmed"] is True


def test_delete_removes_image_file(client, settings):
    receipt = upload(client, make_image()).json()
    assert client.delete(f"/api/receipts/{receipt['id']}").status_code == 204
    assert list(settings.upload_dir.iterdir()) == []
    assert client.get(f"/api/receipts/{receipt['id']}").status_code == 404


def test_spending_counts_only_confirmed_receipts(client, fake_ocr):
    fake_ocr.text = "Summe 10,00\n01.12.2026"
    first = upload(client, make_image()).json()
    upload(client, make_image())  # stays unconfirmed
    client.patch(f"/api/receipts/{first['id']}", json={"confirmed": True})

    report = client.get("/api/spending", params={"period": "week"}).json()
    assert report["buckets"] == [
        {"period_start": "2026-11-30", "total": "10.00", "receipt_count": 1}
    ]


def test_spending_rejects_unknown_period(client):
    assert client.get("/api/spending", params={"period": "day"}).status_code == 422
