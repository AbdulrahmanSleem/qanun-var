from fastapi.testclient import TestClient

import api
from agents.contract_review import detect_contract_type, run_agent, segment_clauses
from shared.schemas import AgentRequest, Intent

client = TestClient(api.app)


def test_segment_clauses_with_arabic_and_markdown_headings():
    text = (
        "## عقد عمل\n"
        "## البند الأول: طبيعة العمل\n"
        "يلتزم العامل بأداء المهام.\n"
        "المادة الثانية:\n"
        "يحدد الأجر في ملحق العقد."
    )

    clauses = segment_clauses(text)

    assert [clause.label for clause in clauses] == ["مقدمة", "البند الأول", "المادة الثانية"]
    assert clauses[1].heading == "طبيعة العمل"
    assert clauses[1].number == 1
    assert "يلتزم العامل" in clauses[1].text
    assert "يحدد الأجر" in clauses[2].text


def test_segment_clauses_accepts_numbered_arabic_hyphen_headings():
    clauses = segment_clauses("١- الالتزامات\nالنص الأول.\n٢- الأجر\nالنص الثاني.")

    assert [clause.number for clause in clauses] == [1, 2]
    assert [clause.heading for clause in clauses] == ["الالتزامات", "الأجر"]


def test_detect_contract_type_for_all_mvp_types():
    samples = {
        "employment": "عقد عمل بين صاحب العمل والعامل، يحدد الأجر وفترة الاختبار.",
        "nda": "اتفاقية عدم إفصاح لحماية المعلومات السرية بين الطرف المفصح والمستلم.",
        "service": "عقد خدمات يحدد نطاق الخدمات والأتعاب والتسليم ومقدم الخدمة.",
    }

    for expected_type, text in samples.items():
        detected_type, scores = detect_contract_type(text)
        assert detected_type == expected_type
        assert scores[expected_type] > 0


def test_type_detection_does_not_guess_when_no_markers_match():
    assert detect_contract_type("اتفاق بين طرفين")[0] is None


def test_review_marks_unsigned_checklist_and_unfilled_clause_as_degraded():
    response = run_agent(
        AgentRequest(
            intent=Intent.CONTRACT_REVIEW,
            text="## عقد عمل\n## البند الأول: الأجر\nالأجر الشهري ................ جنيه.",
            party_role="second",
        )
    )
    report = response.artifacts["review_report"]

    assert response.status == "degraded"
    assert report["checklist_status"] == "draft_unsigned"
    assert report["party_role"] == "second"
    assert report["clauses"][-1]["risk_level"] == "high"
    assert "غير معتمدة" in report["disclaimer"]


def test_review_endpoint_returns_structured_draft_report():
    response = client.post(
        "/contracts/review",
        json={
            "text": "اتفاقية عدم إفصاح عن المعلومات السرية بين الطرف المفصح والطرف المستلم.",
            "party_role": "first",
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "degraded"
    assert data["artifacts"]["review_report"]["contract_type"] == "nda"


def test_confirmed_ocr_text_flows_to_contract_review(monkeypatch, tmp_path):
    monkeypatch.setattr(api, "UPLOAD_DIR", tmp_path / "uploads")
    monkeypatch.setattr(
        api.document_service,
        "extract",
        lambda _path: api.document_service.ExtractedDocument(
            text="OCR draft", source_format="image", ocr_used=True,
            needs_human_confirmation=True, ocr_confidence=71.0
        ),
    )
    uploaded = client.post("/documents/upload", files={"file": ("scan.png", b"image")})
    doc_id = uploaded.json()["doc_id"]
    contract_text = (
        "## عقد عمل\n"
        "## البند الأول: طبيعة العمل\n"
        "يؤدي العامل مهام الوظيفة.\n"
        "## البند الثاني: الأجر\n"
        "الأجر الشهري ................ جنيه."
    )
    assert client.post(
        f"/documents/{doc_id}/confirm",
        json={"corrected_text": contract_text},
    ).status_code == 200

    response = client.post(
        "/agent/run",
        json={
            "intent": "contract_review",
            "file_id": doc_id,
            "text": "must be replaced with confirmed text",
            "party_role": "first",
        },
    )

    assert response.status_code == 200
    report = response.json()["artifacts"]["review_report"]
    assert report["contract_type"] == "employment"
    assert report["party_role"] == "first"
    assert any("الأجر الشهري" in clause["text"] for clause in report["clauses"])
