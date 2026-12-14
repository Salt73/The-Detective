"""Automated test suite for The Detective (Online + Offline Credibility Engine)."""
from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

import pytest

import detective_engine as de


def test_forensic_clues_catch_english_fake_clickbait() -> None:
    text = "BREAKING: SHOCKING MIRACLE CURE EXPOSED!!! SHARE BEFORE IT'S DELETED!! DOCTORS HATE THIS SECRET!!!"
    score, clues = de.analyze_forensic_clues(text)
    assert score <= 38
    assert de.score_to_verdict(score) == "LIKELY FAKE"
    assert any(c.kind == "red_flag" for c in clues)


def test_forensic_clues_catch_arabic_clickbait() -> None:
    text = "عاجل!!! لن تصدق هذا سر خطير جدا شارك قبل الحذف!!!"
    score, clues = de.analyze_forensic_clues(text)
    assert score <= 38
    assert any(c.kind == "red_flag" for c in clues)


def test_forensic_clues_reward_sourced_journalism() -> None:
    text = (
        'According to a 2026 study published in Nature by researchers at Oxford University, '
        'renewable energy output grew 14 percent. "Grid storage is key," said a ministry spokesperson '
        "in an official statement."
    )
    score, clues = de.analyze_forensic_clues(text)
    assert score >= 68
    assert de.score_to_verdict(score) == "LIKELY REAL"
    assert any(c.kind == "trust_signal" for c in clues)


def test_api_key_persistence(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    env_file = tmp_path / ".env"

    assert de.get_api_key(env_file) == ""
    de.save_api_key("AIzaSyDetectiveKey12345", env_file)
    assert de.get_api_key(env_file) == "AIzaSyDetectiveKey12345"


def test_online_mode_requires_api_key(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    eng = de.TheDetectiveEngine(env_path=tmp_path / ".env")
    with pytest.raises(RuntimeError, match="GOOGLE_API_KEY"):
        eng.investigate("Some news article text", engine="online")


def test_online_and_offline_fallback_and_exports(tmp_path: Path) -> None:
    env_file = tmp_path / ".env"
    de.save_api_key("AIzaSyFakeKeyForUnitTest99", env_file)
    eng = de.TheDetectiveEngine(env_path=env_file)

    mock_ai = {
        "credibility_score": 88,
        "verdict": "LIKELY REAL",
        "summary": "Well-sourced statement with clear institutional attribution.",
        "red_flags": [],
        "trust_signals": ["Cites official ministry report"],
        "verification_tips": ["Check official press release archive."],
    }
    with patch.object(eng, "_run_online_gemini", return_value=(mock_ai, "Online (Gemini Detective: gemini-3.8-flash)")):
        r_on = eng.investigate("Official report released in 2026.", engine="online")
        assert r_on.verdict == "LIKELY REAL"
        assert r_on.credibility_score == 88

    with patch("detective_engine.has_internet", return_value=False):
        with patch.object(eng, "_run_offline_transformer", return_value=(18, "mock-roberta", [])):
            r_off = eng.investigate("SHOCKING SECRET SHARE BEFORE DELETED!!!", engine="auto")
            assert r_off.verdict == "LIKELY FAKE"
            assert "Offline" in r_off.engine_used

    txt_path = de.export_cases_txt([r_on, r_off], tmp_path / "dossier.txt")
    csv_path = de.export_cases_csv([r_on, r_off], tmp_path / "dossier.csv")
    assert txt_path.exists() and "LIKELY REAL" in txt_path.read_text(encoding="utf-8")
    assert csv_path.exists() and csv_path.read_bytes().startswith(b"\xef\xbb\xbf")
