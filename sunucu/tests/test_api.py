import csv
import io

from fastapi.testclient import TestClient
from sqlalchemy import event, func, select
from app.orm_modeller import ButceDB, HesapDB, IslemDB, KategoriDB, KullaniciDB, YinelenenIslemDB
from app.servis import ButceServisi

def auth(client, username="ayse"):
    return {"Authorization": f"Bearer {client.tokens[username]}"}


def test_health(client: TestClient):
    assert client.get("/saglik").json() == {"durum": "calisiyor"}


def test_accounts_require_auth(client: TestClient):
    assert client.get("/hesaplar").status_code == 401


def test_register_creates_regular_user(client: TestClient):
    response = client.post("/auth/kayit", json={"kullaniciAdi": "yeni", "sifre": "YeniKullanici123"})
    assert response.status_code == 201
    assert response.json()["rol"] == "kullanici"


def test_duplicate_username_returns_conflict(client: TestClient):
    response = client.post("/auth/kayit", json={"kullaniciAdi": "ayse", "sifre": "YeniKullanici123"})
    assert response.status_code == 409


def test_login_returns_bearer_token(client: TestClient):
    response = client.post("/auth/token", data={"username": "ayse", "password": "Ornek123!"})
    assert response.status_code == 200 and response.json()["token_type"] == "bearer"


def test_wrong_password_is_unauthorized(client: TestClient):
    response = client.post("/auth/token", data={"username": "ayse", "password": "wrong-password"})
    assert response.status_code == 401


def test_account_list_is_owner_scoped(client: TestClient):
    rows = client.get("/hesaplar", headers=auth(client)).json()
    assert [row["ad"] for row in rows] == ["Ayse banka"]


def test_account_balance_is_calculated_in_cents(client: TestClient):
    row = client.get("/hesaplar", headers=auth(client)).json()[0]
    assert row["bakiyeKurus"] == 87_500


def test_create_zero_balance_account(client: TestClient):
    response = client.post("/hesaplar", headers=auth(client), json={"ad": "Cuzdan", "tur": "nakit", "acilisKurus": 0})
    assert response.status_code == 201 and response.json()["bakiyeKurus"] == 0


def test_foreign_account_filter_is_not_found(client: TestClient):
    response = client.get(f"/islemler?hesapId={client.ids['account_b']}", headers=auth(client))
    assert response.status_code == 404


def test_foreign_account_update_is_not_found(client: TestClient):
    data = {"ad": "Ele gecirilen hesap", "tur": "banka", "acilisKurus": 10}
    response = client.put(f"/hesaplar/{client.ids['account_b']}", headers=auth(client), json=data)
    assert response.status_code == 404


def test_foreign_account_delete_is_not_found(client: TestClient):
    response = client.delete(f"/hesaplar/{client.ids['account_b']}", headers=auth(client))
    assert response.status_code == 404


def test_categories_hide_other_users_categories(client: TestClient):
    rows = client.get("/kategoriler", headers=auth(client)).json()
    assert "Ozel kategori" not in [row["ad"] for row in rows]
    assert "Market" in [row["ad"] for row in rows]


def test_transaction_list_is_owner_scoped(client: TestClient):
    rows = client.get("/islemler", headers=auth(client)).json()
    assert len(rows) == 1 and rows[0]["aciklama"] == "Market alisverisi"


def test_transaction_read_of_foreign_id_returns_404(client: TestClient):
    response = client.get(f"/islemler/{client.ids['tx_b']}", headers=auth(client))
    assert response.status_code == 404


def test_transaction_update_of_foreign_id_returns_404(client: TestClient):
    data = {"hesapId": client.ids["account_a"], "kategoriId": client.ids["market"],
            "tutarKurus": 100, "tarih": "2026-12-06", "aciklama": "guncelleme"}
    response = client.put(f"/islemler/{client.ids['tx_b']}", headers=auth(client), json=data)
    assert response.status_code == 404


def test_transaction_delete_of_foreign_id_returns_404(client: TestClient):
    response = client.delete(f"/islemler/{client.ids['tx_b']}", headers=auth(client))
    assert response.status_code == 404


def test_transaction_with_foreign_account_returns_404(client: TestClient):
    data = {"hesapId": client.ids["account_b"], "kategoriId": client.ids["market"],
            "tutarKurus": 100, "tarih": "2026-12-06", "aciklama": "gizlilik"}
    response = client.post("/islemler", headers=auth(client), json=data)
    assert response.status_code == 404


def test_transaction_with_zero_amount_is_rejected(client: TestClient):
    data = {"hesapId": client.ids["account_a"], "kategoriId": client.ids["market"],
            "tutarKurus": 0, "tarih": "2026-12-06", "aciklama": "gecersiz"}
    assert client.post("/islemler", headers=auth(client), json=data).status_code == 422


def test_budget_list_shows_only_current_users_rows(client: TestClient):
    rows = client.get("/butceler?ay=2026-12", headers=auth(client)).json()
    assert len(rows) == 1 and rows[0]["kategoriAdi"] == "Market"


def test_budget_list_never_includes_another_users_budget(client: TestClient):
    rows = client.get("/butceler?ay=2026-12", headers=auth(client)).json()
    assert client.ids["budget_b"] not in [row["id"] for row in rows]


def test_duplicate_monthly_budget_returns_conflict(client: TestClient):
    data = {"kategoriId": client.ids["market"], "ay": "2026-12", "sinirKurus": 50_000}
    assert client.post("/butceler", headers=auth(client), json=data).status_code == 409


def test_budget_for_another_users_category_returns_404(client: TestClient):
    data = {"kategoriId": client.ids["private_category"], "ay": "2027-01", "sinirKurus": 50_000}
    assert client.post("/butceler", headers=auth(client), json=data).status_code == 404


def test_monthly_report_sums_user_transactions(client: TestClient):
    report = client.get("/raporlar/aylik?ay=2026-12", headers=auth(client)).json()
    assert report["toplamGiderKurus"] == 12_500
    assert report["netKurus"] == -12_500


def test_monthly_report_runs_as_one_sql_query(client: TestClient):
    statement_count = 0

    def count_statement(_connection, _cursor, statement, _parameters, _context, _many):
        nonlocal statement_count
        if statement.lstrip().upper().startswith("SELECT"):
            statement_count += 1

    event.listen(client.test_engine, "before_cursor_execute", count_statement)
    try:
        with client.test_sessions() as db:
            report = ButceServisi(db, client.ids["ayse"]).aylik_rapor("2026-12")
        assert report["toplam_gider_kurus"] == 12_500
        assert statement_count == 1
    finally:
        event.remove(client.test_engine, "before_cursor_execute", count_statement)


def test_regular_user_cannot_open_admin_summary(client: TestClient):
    assert client.get("/yonetim/ozet", headers=auth(client)).status_code == 403


def test_admin_summary_contains_counts_not_transaction_rows(client: TestClient):
    response = client.get("/yonetim/ozet", headers=auth(client, "yonetici"))
    assert response.status_code == 200
    assert response.json()["islemSayisi"] == 2
    assert "aciklama" not in response.text and "tutarKurus" not in response.text


def test_admin_cannot_read_a_users_transaction(client: TestClient):
    response = client.get(f"/islemler/{client.ids['tx_a']}", headers=auth(client, "yonetici"))
    assert response.status_code == 404


def test_admin_cannot_change_type_of_a_used_default_category(client: TestClient):
    response = client.put(f"/yonetim/kategoriler/{client.ids['market']}",
        headers=auth(client, "yonetici"), json={"ad": "Market", "tur": "gelir"})
    assert response.status_code == 409
    with client.test_sessions() as db:
        category = db.get(KategoriDB, client.ids["market"])
        assert category.tur == "gider"
    report = client.get("/raporlar/aylik?ay=2026-12", headers=auth(client)).json()
    assert report["toplamGiderKurus"] == 12_500


def test_invalid_report_month_is_rejected(client: TestClient):
    assert client.get("/raporlar/aylik?ay=2026-13", headers=auth(client)).status_code == 422


def test_invalid_transaction_date_filter_is_rejected(client: TestClient):
    response = client.get("/islemler?baslangic=2026-02-30", headers=auth(client))
    assert response.status_code == 422


def test_transaction_filters_by_date_and_type(client: TestClient):
    response = client.get("/islemler?baslangic=2026-12-04&tur=gelir", headers=auth(client))
    assert response.status_code == 200 and response.json() == []


def test_transaction_pagination_returns_requested_page(client: TestClient):
    response = client.get("/islemler?sayfa=1&boyut=1", headers=auth(client))
    assert response.status_code == 200 and len(response.json()) == 1
    assert response.headers["X-Toplam-Kayit"] == "1"


def test_security_headers_are_present(client: TestClient):
    response = client.get("/saglik")
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["referrer-policy"] == "strict-origin-when-cross-origin"


def test_login_rate_limit_returns_retry_after(client: TestClient):
    for _ in range(5):
        response = client.post("/auth/token", data={"username": "sinir-test", "password": "wrong"})
        assert response.status_code == 401
    limited = client.post("/auth/token", data={"username": "sinir-test", "password": "wrong"})
    assert limited.status_code == 429
    assert int(limited.headers["retry-after"]) > 0


def test_account_delete_cascades_transactions(client: TestClient):
    created = client.post("/yinelenen", headers=auth(client), json={
        "hesapId": client.ids["account_a"], "kategoriId": client.ids["market"],
        "tutarKurus": 8_000, "aciklama": "kira", "gun": 3, "baslangicAyi": "2027-01"})
    assert created.status_code == 201
    response = client.delete(f"/hesaplar/{client.ids['account_a']}", headers=auth(client))
    assert response.status_code == 204
    with client.test_sessions() as db:
        assert db.scalar(select(func.count()).select_from(IslemDB).where(IslemDB.hesap_id == client.ids["account_a"])) == 0
        assert db.scalar(select(func.count()).select_from(YinelenenIslemDB).where(YinelenenIslemDB.hesap_id == client.ids["account_a"])) == 0


def test_csv_export_and_import_round_trip(client: TestClient):
    headers = auth(client)
    formula_text = '=HYPERLINK("https://example.test")'
    quoted_formula_text = "'=1+1"
    with client.test_sessions() as db:
        first = db.get(IslemDB, client.ids["tx_a"])
        first.aciklama = formula_text
        db.add(IslemDB(kullanici_id=client.ids["ayse"], hesap_id=client.ids["account_a"],
            kategori_id=client.ids["market"], tutar_kurus=1_250, tarih="2026-12-05",
            aciklama=quoted_formula_text))
        db.commit()
    exported = client.get("/islemler/csv/disari-aktar", headers=headers)
    assert exported.status_code == 200 and "text/csv" in exported.headers["content-type"]
    exported_rows = list(csv.DictReader(io.StringIO(exported.content.decode("utf-8-sig"))))
    assert exported_rows[0]["aciklama"] == "'" + formula_text
    assert exported_rows[1]["aciklama"] == "'" + quoted_formula_text
    uploaded = client.post("/islemler/csv/ice-aktar", headers=headers,
        files={"file": ("hareketler.csv", exported.content, "text/csv")})
    assert uploaded.status_code == 201
    assert uploaded.json()["aktarilanIslemSayisi"] == 2
    rows = client.get("/islemler", headers=headers).json()
    assert client.get("/islemler", headers=headers).headers["x-toplam-kayit"] == "4"
    descriptions = [row["aciklama"] for row in rows]
    assert descriptions.count(formula_text) == 2
    assert descriptions.count(quoted_formula_text) == 2


def test_csv_import_is_atomic_when_a_row_is_invalid(client: TestClient):
    headers = auth(client)
    content = ("tarih,tur,hesap,kategori,tutar_kurus,aciklama\n"
               "2026-12-05,gider,Ayse banka,Market,1200,gecerli\n"
               "2026-02-30,gider,Ayse banka,Market,400,gecersiz\n")
    response = client.post("/islemler/csv/ice-aktar", headers=headers,
        files={"file": ("hareketler.csv", content, "text/csv")})
    assert response.status_code == 422
    assert client.get("/islemler", headers=headers).headers["x-toplam-kayit"] == "1"


def test_recurring_transaction_generation_is_monthly_and_idempotent(client: TestClient):
    headers = auth(client)
    created = client.post("/yinelenen", headers=headers, json={
        "hesapId": client.ids["account_a"], "kategoriId": client.ids["market"],
        "tutarKurus": 18_000, "aciklama": "Kira", "gun": 31, "baslangicAyi": "2026-01"})
    assert created.status_code == 201
    generated = client.post("/yinelenen/uret?ay=2026-02", headers=headers)
    assert generated.json()["olusturulanIslemSayisi"] == 1
    again = client.post("/yinelenen/uret?ay=2026-02", headers=headers)
    assert again.json()["olusturulanIslemSayisi"] == 0
    with client.test_sessions() as db:
        row = db.scalar(select(IslemDB).where(IslemDB.yinelenen_ay == "2026-02"))
        assert row.tarih == "2026-02-28" and row.tutar_kurus == 18_000


def test_recurring_templates_are_private(client: TestClient):
    headers_a, headers_b = auth(client), auth(client, "mehmet")
    response = client.post("/yinelenen", headers=headers_a, json={
        "hesapId": client.ids["account_a"], "kategoriId": client.ids["market"],
        "tutarKurus": 1_000, "gun": 5, "baslangicAyi": "2026-12"})
    assert response.status_code == 201
    assert client.get("/yinelenen", headers=headers_b).json() == []


def test_deleting_user_cascades_personal_data(client: TestClient):
    with client.test_sessions() as db:
        user_id = client.ids["ayse"]
        db.delete(db.get(KullaniciDB, user_id))
        db.commit()
        assert db.scalar(select(func.count()).select_from(HesapDB).where(HesapDB.kullanici_id == user_id)) == 0
        assert db.scalar(select(func.count()).select_from(IslemDB).where(IslemDB.kullanici_id == user_id)) == 0
        assert db.scalar(select(func.count()).select_from(ButceDB).where(ButceDB.kullanici_id == user_id)) == 0
        assert db.scalar(select(func.count()).select_from(KategoriDB).where(KategoriDB.kullanici_id == user_id)) == 0
        assert db.scalar(select(func.count()).select_from(YinelenenIslemDB).where(YinelenenIslemDB.kullanici_id == user_id)) == 0


def test_user_creates_private_category(client: TestClient):
    created = client.post("/kategoriler", headers=auth(client), json={"ad": "Hobi", "tur": "gider"})
    assert created.status_code == 201
    body = created.json()
    assert body["kullaniciId"] == client.ids["ayse"] and body["varsayilan"] is False
    assert "Hobi" not in [row["ad"] for row in client.get("/kategoriler", headers=auth(client, "mehmet")).json()]


def test_duplicate_private_category_returns_conflict(client: TestClient):
    data = {"ad": "Hobi", "tur": "gider"}
    assert client.post("/kategoriler", headers=auth(client), json=data).status_code == 201
    assert client.post("/kategoriler", headers=auth(client), json=data).status_code == 409


def test_admin_manages_default_categories(client: TestClient):
    admin = auth(client, "yonetici")
    listed = client.get("/yonetim/kategoriler", headers=admin)
    assert listed.status_code == 200 and "Market" in [row["ad"] for row in listed.json()]
    assert client.get("/yonetim/kategoriler", headers=auth(client)).status_code == 403
    assert client.post("/yonetim/kategoriler", headers=auth(client), json={"ad": "Saglik", "tur": "gider"}).status_code == 403
    created = client.post("/yonetim/kategoriler", headers=admin, json={"ad": "Saglik", "tur": "gider"})
    assert created.status_code == 201 and created.json()["varsayilan"] is True
    assert client.post("/yonetim/kategoriler", headers=admin, json={"ad": "Saglik", "tur": "gider"}).status_code == 409


def test_recurring_template_can_be_stopped_by_owner(client: TestClient):
    headers = auth(client)
    created = client.post("/yinelenen", headers=headers, json={
        "hesapId": client.ids["account_a"], "kategoriId": client.ids["market"],
        "tutarKurus": 5_000, "aciklama": "Abonelik", "gun": 10, "baslangicAyi": "2027-01"})
    plan_id = created.json()["id"]
    assert client.delete(f"/yinelenen/{plan_id}", headers=auth(client, "mehmet")).status_code == 404
    assert client.delete(f"/yinelenen/{plan_id}", headers=headers).status_code == 204
    assert client.get("/yinelenen", headers=headers).json()[0]["aktif"] is False


def test_account_deletion_requires_login(client: TestClient):
    assert client.delete("/auth/ben").status_code == 401


def test_account_deletion_removes_only_own_data(client: TestClient):
    assert client.delete("/auth/ben", headers=auth(client)).status_code == 204
    assert client.get("/hesaplar", headers=auth(client)).status_code == 401
    assert client.post("/auth/token", data={"username": "ayse", "password": "Ornek123!"}).status_code == 401
    with client.test_sessions() as db:
        assert db.scalar(select(func.count()).select_from(IslemDB).where(IslemDB.kullanici_id == client.ids["ayse"])) == 0
        assert db.scalar(select(func.count()).select_from(HesapDB).where(HesapDB.kullanici_id == client.ids["ayse"])) == 0
    assert client.get("/hesaplar", headers=auth(client, "mehmet")).status_code == 200


def test_login_limit_applies_per_ip_across_usernames(client: TestClient):
    statuses = [client.post("/auth/token", data={"username": f"kullanici{i}", "password": "yanlis"}).status_code
                for i in range(25)]
    assert 429 in statuses
    assert statuses.index(429) == 20
