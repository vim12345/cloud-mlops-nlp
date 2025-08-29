from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_healthz():
    r = client.get("/healthz")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"

def test_analyze_missing_text():
    r = client.post("/analyze", json={"text": ""})
    assert r.status_code == 400

def test_analyze_ok(monkeypatch):
    from app import model_loader

    def fake_sentiment(self, text):
        return {"label": "Positive", "scores": {"positive": 0.9, "neutral": 0.05, "negative": 0.05}}

    def fake_moderation(self, text):
        return {"flags": {"toxic": False, "severe_toxic": False, "obscene": False, "threat": False, "insult": False, "identity_attack": False, "sexual_explicit": False}, "raw": []}

    def fake_ner(self, text):
        return [{"text":"John","type":"PER","start":0,"end":4,"confidence":0.99}]

    monkeypatch.setattr(model_loader.InferenceEngine, "predict_sentiment", fake_sentiment)
    monkeypatch.setattr(model_loader.InferenceEngine, "predict_moderation", fake_moderation)
    monkeypatch.setattr(model_loader.InferenceEngine, "predict_ner", fake_ner)

    r = client.post("/analyze", json={"text": "John works at OpenAI in San Francisco."})
    assert r.status_code == 200
    data = r.json()
    assert data["sentiment"]["label"] == "Positive"
    assert data["entities"][0]["type"] in {"PER","PERSON"}
