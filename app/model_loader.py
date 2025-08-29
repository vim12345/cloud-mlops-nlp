from __future__ import annotations
import logging
import os
from typing import Dict, Any, List

from transformers import AutoTokenizer, AutoModelForSequenceClassification, pipeline, AutoModelForTokenClassification

from .config import settings

logger = logging.getLogger("mlops_nlp")

class InferenceEngine:
    """Singleton-style lazy loader for all NLP pipelines."""
    _instance: "InferenceEngine | None" = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if getattr(self, "_initialized", False):
            return
        self._initialized = True
        cache_dir = settings.HF_CACHE_DIR
        os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

        # Sentiment
        logger.info("Loading sentiment model: %s", settings.SENTIMENT_MODEL)
        self.sentiment_tokenizer = AutoTokenizer.from_pretrained(settings.SENTIMENT_MODEL, cache_dir=cache_dir)
        self.sentiment_model = AutoModelForSequenceClassification.from_pretrained(settings.SENTIMENT_MODEL, cache_dir=cache_dir)
        self.sentiment = pipeline(
            "text-classification",
            model=self.sentiment_model,
            tokenizer=self.sentiment_tokenizer,
            return_all_scores=True,
            truncation=True,
            max_length=512,
        )

        # Moderation / toxicity (multi-label)
        logger.info("Loading moderation model: %s", settings.MODERATION_MODEL)
        self.moderation_tokenizer = AutoTokenizer.from_pretrained(settings.MODERATION_MODEL, cache_dir=cache_dir)
        self.moderation_model = AutoModelForSequenceClassification.from_pretrained(settings.MODERATION_MODEL, cache_dir=cache_dir)
        self.moderation = pipeline(
            "text-classification",
            model=self.moderation_model,
            tokenizer=self.moderation_tokenizer,
            return_all_scores=True,
            truncation=True,
            max_length=512,
        )

        # NER
        logger.info("Loading NER model: %s", settings.NER_MODEL)
        self.ner_tokenizer = AutoTokenizer.from_pretrained(settings.NER_MODEL, cache_dir=cache_dir)
        self.ner_model = AutoModelForTokenClassification.from_pretrained(settings.NER_MODEL, cache_dir=cache_dir)
        self.ner = pipeline(
            "ner",
            model=self.ner_model,
            tokenizer=self.ner_tokenizer,
            aggregation_strategy="simple",
            truncation=True,
            max_length=512,
        )

        self.versions: Dict[str, str] = {
            "sentiment": settings.SENTIMENT_MODEL,
            "moderation": settings.MODERATION_MODEL,
            "ner": settings.NER_MODEL,
        }

    def predict_sentiment(self, text: str) -> Dict[str, Any]:
        res = self.sentiment(text)[0]
        mapping = {}
        for item in res:
            label = item["label"].lower()
            score = float(item["score"])
            if "pos" in label:
                mapping["positive"] = score
            elif "neu" in label:
                mapping["neutral"] = score
            elif "neg" in label:
                mapping["negative"] = score
            elif label in {"label_0","label0","0"}:
                mapping.setdefault("negative", score)
            elif label in {"label_1","label1","1"}:
                mapping.setdefault("neutral", score)
            elif label in {"label_2","label2","2"}:
                mapping.setdefault("positive", score)
        positive = float(mapping.get("positive", 0.0))
        neutral = float(mapping.get("neutral", 0.0))
        negative = float(mapping.get("negative", 0.0))
        top = max([("positive", positive), ("neutral", neutral), ("negative", negative)], key=lambda x: x[1])[0]
        return {"label": top.capitalize(), "scores": {"positive": positive, "neutral": neutral, "negative": negative}}

    def predict_moderation(self, text: str) -> Dict[str, Any]:
        preds = self.moderation(text, top_k=None)
        if isinstance(preds, list) and preds and isinstance(preds[0], list):
            preds = preds[0]
        thr = settings.MODERATION_THRESHOLD
        flags = {
            "toxic": False,
            "severe_toxic": False,
            "obscene": False,
            "threat": False,
            "insult": False,
            "identity_attack": False,
            "sexual_explicit": False,
        }
        for item in preds:
            label = item["label"].lower().replace("-", "_").replace(" ", "_")
            score = float(item["score"])
            if label in flags:
                flags[label] = score >= thr
        return {"flags": flags, "raw": preds}

    def predict_ner(self, text: str) -> List[Dict[str, Any]]:
        ents = self.ner(text)
        out = []
        for e in ents:
            out.append({
                "text": e.get("word") or e.get("text"),
                "type": e.get("entity_group") or e.get("entity"),
                "start": int(e.get("start", 0)),
                "end": int(e.get("end", 0)),
                "confidence": float(e.get("score", 0.0)),
            })
        return out
