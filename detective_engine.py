"""The Detective — Online + Offline Fake-News & Credibility Investigation Engine.

Combines three complementary layers so results stay accurate, transparent,
and reliable whether the user is ONLINE or 100% OFFLINE:
1. Forensic Linguistic Analyzer (instant, 100% local, English & Arabic signals):
   detects clickbait/sensationalism, ALL-CAPS shouting, punctuation abuse,
   urgency/conspiracy hooks, and journalistic attribution markers.
2. Offline Pretrained Transformer (`transformers` RoBERTa fake-news classifier,
   cached locally on first setup; falls back cleanly to forensic scoring if uncached).
3. Online Gemini Credibility Investigator (`google-genai`, `gemini-3.8-flash` with
   automatic Flash fallback) for deep multi-language reasoning & fact-check guidance.
"""
from __future__ import annotations

import csv
from dataclasses import dataclass, field
from datetime import datetime
import json
import os
from pathlib import Path
import re
import socket
from typing import Callable, List, Optional, Sequence, Tuple

try:
    from dotenv import load_dotenv
except ImportError:
    load_dotenv = None


GEMINI_MODEL_DEFAULT = "gemini-3.8-flash"
GEMINI_MODEL_FALLBACKS = ("gemini-3.7-flash", "gemini-3.5-flash-lite", "gemini-2.5-flash-lite")

OFFLINE_MODEL_CANDIDATES = (
    "hamzab/roberta-fake-news-classification",
    "jy46604790/Fake-News-Bert-Detect",
)


@dataclass
class Clue:
    """Single explainable evidence signal discovered during investigation."""

    kind: str       # "red_flag" | "trust_signal" | "neutral"
    title: str
    detail: str


@dataclass
class CaseReport:
    """Complete investigation dossier returned by The Detective."""

    headline: str
    snippet: str
    verdict: str            # "LIKELY REAL" | "SUSPICIOUS" | "LIKELY FAKE"
    credibility_score: int  # 0 (definitely fake) .. 100 (highly credible)
    engine_used: str
    summary: str
    clues: List[Clue] = field(default_factory=list)
    verification_tips: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    timestamp: str = field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"))


# ----------------------------------------------------------- forensic patterns
_CLICKBAIT_PATTERNS = (
    r"\bshocking\b",
    r"\byou won'?t believe\b",
    r"\bdoctors hate\b",
    r"\bsecret they don'?t want\b",
    r"\bshare before (it'?s |they )?(deleted|banned|removed)\b",
    r"\bexposed!*\b",
    r"\bmiracle cure\b",
    r"\b100%\s*(proven|guaranteed|fake|real)\b",
    r"\bbreaking\s*:+",
    r"\bmainstream media (won'?t|refuses to)\b",
    r"\bwake up\b",
    r"عاجل\s*!+",
    r"لن تصدق",
    r"قبل الحذف",
    r"سر خطير",
    r"صادم",
)

_TRUST_PATTERNS = (
    r"\baccording to\b",
    r"\bpublished in\b",
    r"\bstudy (finds|found|shows|published)\b",
    r"\bpress release\b",
    r"\bofficial statement\b",
    r"\bspokesperson\b",
    r"\b(reuters|associated press|bbc|who|unicef|university|ministry|institute)\b",
    r"\b(19|20)\d{2}\b",
    r"وفقاً لـ|وفقا ل|أعلنت وزارة|بحسب تقرير|دراسة علمية",
)


def analyze_forensic_clues(text: str) -> Tuple[int, List[Clue]]:
    """Run instant, 100% local linguistic forensics. Returns (score 0..100, clues)."""
    cleaned = (text or "").strip()
    if not cleaned:
        return 50, [Clue("neutral", "Empty Input", "No text was provided to investigate.")]

    clues: List[Clue] = []
    score = 62  # neutral-slightly-trusting baseline before evidence

    # 1. Clickbait / sensationalist phrases
    hits = []
    for pat in _CLICKBAIT_PATTERNS:
        m = re.search(pat, cleaned, flags=re.IGNORECASE)
        if m:
            hits.append(m.group(0))
    if hits:
        penalty = min(38, 14 * len(hits))
        score -= penalty
        clues.append(
            Clue(
                "red_flag",
                "Sensationalist / Clickbait Language",
                f"Detected manipulative phrasing: {', '.join(repr(h) for h in hits[:4])}.",
            )
        )

    # 2. Excessive ALL-CAPS shouting (Latin words >= 4 chars)
    latin_words = re.findall(r"\b[A-Za-z]{4,}\b", cleaned)
    caps_words = [w for w in latin_words if w.isupper() and w not in {"NASA", "NATO", "OPEC", "UNICEF", "COVID", "HTTP", "HTTPS"}]
    if latin_words and (len(caps_words) >= 3 or (len(caps_words) / len(latin_words)) >= 0.25):
        score -= 15
        clues.append(
            Clue(
                "red_flag",
                "Excessive ALL-CAPS Emphasis",
                f"Found {len(caps_words)} all-caps words ({', '.join(caps_words[:5])}), a common misinformation pattern.",
            )
        )

    # 3. Exclamation / punctuation abuse
    excl_count = cleaned.count("!")
    if excl_count >= 3 or "!!" in cleaned or "?!" in cleaned or "!?" in cleaned:
        score -= 12
        clues.append(
            Clue(
                "red_flag",
                "Emotional Punctuation Abuse",
                f"Contains {excl_count} exclamation marks or repeated '!!' / '?!' sequences.",
            )
        )

    # 4. Very short unverified claim
    word_count = len(cleaned.split())
    if word_count < 15:
        score -= 6
        clues.append(
            Clue(
                "neutral",
                "Very Short Excerpt",
                f"Only {word_count} words provided — short headlines lack context; paste the full article for higher accuracy.",
            )
        )

    # 5. Direct quotations & journalistic attribution
    quote_pairs = len(re.findall(r'["“”][^"“”]{8,}["“”]', cleaned))
    if quote_pairs >= 1:
        score += min(10, 5 * quote_pairs)
        clues.append(
            Clue(
                "trust_signal",
                "Direct Quotations Present",
                f"Contains {quote_pairs} direct quote(s), typical of attributed reporting.",
            )
        )

    trust_hits = []
    for pat in _TRUST_PATTERNS:
        m = re.search(pat, cleaned, flags=re.IGNORECASE)
        if m:
            trust_hits.append(m.group(0))
    if trust_hits:
        score += min(24, 8 * len(trust_hits))
        clues.append(
            Clue(
                "trust_signal",
                "Source Attribution & Factual Anchors",
                f"References verifiable anchors/sources: {', '.join(repr(t) for t in trust_hits[:4])}.",
            )
        )

    if not clues:
        clues.append(
            Clue(
                "neutral",
                "Neutral Tone",
                "No obvious clickbait triggers or explicit source citations were detected.",
            )
        )

    score = max(5, min(95, score))
    return score, clues


def score_to_verdict(score: int) -> str:
    """Map credibility score (0..100) to a clear detective verdict."""
    if score >= 68:
        return "LIKELY REAL"
    if score <= 38:
        return "LIKELY FAKE"
    return "SUSPICIOUS"


def has_internet(timeout: float = 2.0) -> bool:
    try:
        with socket.create_connection(("generativelanguage.googleapis.com", 443), timeout=timeout):
            return True
    except OSError:
        return False


def get_api_key(env_path: Optional[Path] = None) -> str:
    if load_dotenv is not None:
        target = env_path or (Path(__file__).resolve().parent / ".env")
        if target.exists():
            load_dotenv(target, override=True)
    key = (os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY") or "").strip()
    if not key or "your-" in key.lower():
        return ""
    return key


def save_api_key(api_key: str, env_path: Optional[Path] = None) -> Path:
    target = env_path or (Path(__file__).resolve().parent / ".env")
    lines: List[str] = []
    if target.exists():
        lines = target.read_text(encoding="utf-8", errors="replace").splitlines()
    updated = False
    new_lines: List[str] = []
    for line in lines:
        if line.strip().startswith("GOOGLE_API_KEY="):
            new_lines.append(f"GOOGLE_API_KEY={api_key.strip()}")
            updated = True
        else:
            new_lines.append(line)
    if not updated:
        new_lines.append(f"GOOGLE_API_KEY={api_key.strip()}")
    target.write_text("\n".join(new_lines) + "\n", encoding="utf-8")
    os.environ["GOOGLE_API_KEY"] = api_key.strip()
    return target


# --------------------------------------------------------------- main engine
class TheDetectiveEngine:
    """Unified Online + Offline Fake-News & Credibility Investigator."""

    def __init__(self, env_path: Optional[Path] = None) -> None:
        self.env_path = env_path or (Path(__file__).resolve().parent / ".env")
        self._hf_pipeline = None
        self._hf_model_name: Optional[str] = None

    def _load_offline_transformer(self, progress_cb: Optional[Callable[[str], None]] = None):
        if self._hf_pipeline is not None:
            return self._hf_pipeline, self._hf_model_name
        from transformers import pipeline

        last_err = None
        for model_id in OFFLINE_MODEL_CANDIDATES:
            try:
                if progress_cb:
                    progress_cb(f"Loading local fake-news model ({model_id})...")
                self._hf_pipeline = pipeline(
                    "text-classification",
                    model=model_id,
                    truncation=True,
                    max_length=512,
                )
                self._hf_model_name = model_id
                return self._hf_pipeline, model_id
            except Exception as exc:
                last_err = exc
                continue
        raise RuntimeError(f"Offline transformer unavailable: {last_err}")

    def prepare_offline_model(self, progress_cb: Optional[Callable[[str], None]] = None) -> str:
        """Download and cache the local RoBERTa fake-news model once while online."""
        _, model_id = self._load_offline_transformer(progress_cb=progress_cb)
        return f"Cached local model: {model_id}"

    def _run_offline_transformer(
        self,
        text: str,
        progress_cb: Optional[Callable[[str], None]] = None,
    ) -> Tuple[Optional[int], Optional[str], List[str]]:
        """Return (real_probability_0_to_100, model_name, warnings)."""
        try:
            clf, model_id = self._load_offline_transformer(progress_cb=progress_cb)
            out = clf(text[:2500])[0]
            label = str(out.get("label", "")).upper()
            conf = float(out.get("score", 0.5))
            # Handle both REAL/FAKE and LABEL_1 (Real) / LABEL_0 (Fake) conventions
            if any(tok in label for tok in ("FAKE", "FALSE", "LABEL_0")):
                real_pct = int(round((1.0 - conf) * 100))
            else:
                real_pct = int(round(conf * 100))
            return max(1, min(99, real_pct)), model_id, []
        except Exception as exc:
            return None, None, [
                f"Local transformer model not cached ({exc}); using instant Forensic Linguistic Engine."
            ]

    def _run_online_gemini(self, text: str, api_key: str) -> Tuple[dict, str]:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=api_key)
        preferred = os.getenv("GEMINI_MODEL", GEMINI_MODEL_DEFAULT)
        candidates = list(dict.fromkeys([preferred, GEMINI_MODEL_DEFAULT, *GEMINI_MODEL_FALLBACKS]))

        prompt = (
            "You are The Detective, a calm, objective, forensic journalism analyst.\n"
            "Analyze the following news headline or article (English or Arabic) for credibility, "
            "manipulation signals, sourcing quality, and misinformation patterns.\n"
            "Return STRICT JSON with these exact keys:\n"
            '{\n'
            '  "credibility_score": <integer 0-100 where 0=definitely fake, 100=highly credible>,\n'
            '  "verdict": "<LIKELY REAL | SUSPICIOUS | LIKELY FAKE>",\n'
            '  "summary": "<2-3 concise sentences explaining your assessment>",\n'
            '  "red_flags": ["<specific red flag 1>", ...],\n'
            '  "trust_signals": ["<specific credibility signal 1>", ...],\n'
            '  "verification_tips": ["<concrete step to double-check this claim>", ...]\n'
            '}\n\n'
            f"ARTICLE TEXT:\n{text[:6000]}"
        )

        last_exc: Optional[Exception] = None
        for model_name in candidates:
            try:
                resp = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=types.GenerateContentConfig(response_mime_type="application/json"),
                )
                raw = (resp.text or "").strip()
                if raw.startswith("```"):
                    raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw, flags=re.DOTALL).strip()
                data = json.loads(raw)
                return data, f"Online (Gemini Detective: {model_name})"
            except Exception as exc:
                last_exc = exc
                err = str(exc).lower()
                recoverable = any(
                    tok in err
                    for tok in ("404", "503", "not found", "not_found", "unavailable", "overloaded", "high demand", "deprecated")
                )
                if not recoverable:
                    raise
                continue
        raise RuntimeError(f"All Gemini models failed: {last_exc}")

    def investigate(
        self,
        text: str,
        headline: str = "",
        engine: str = "auto",
        progress_cb: Optional[Callable[[str], None]] = None,
    ) -> CaseReport:
        """Investigate a headline/article and return a structured CaseReport."""
        full_text = f"{headline.strip()}\n\n{text.strip()}".strip() if headline.strip() else text.strip()
        if not full_text:
            raise ValueError("Please paste a news headline or article to investigate.")

        engine_norm = engine.strip().lower()
        if engine_norm not in {"auto", "online", "offline"}:
            raise ValueError(f"Unsupported engine '{engine}'. Choose 'auto', 'online', or 'offline'.")

        title = headline.strip() or (full_text.splitlines()[0][:90] + ("…" if len(full_text.splitlines()[0]) > 90 else ""))
        snippet = full_text[:200].replace("\n", " ")

        # Always run instant local forensic clues first
        forensic_score, forensic_clues = analyze_forensic_clues(full_text)
        warnings: List[str] = []
        api_key = get_api_key(self.env_path)

        use_online = False
        if engine_norm == "online":
            if not api_key:
                raise RuntimeError(
                    "Online mode requires a GOOGLE_API_KEY. Click 'API Key' in The Detective, "
                    "or switch Engine Mode to 'Offline' or 'Auto'."
                )
            use_online = True
        elif engine_norm == "auto":
            if api_key and has_internet():
                use_online = True
            elif not api_key:
                warnings.append("No GOOGLE_API_KEY set — investigating in 100% Offline mode.")
            else:
                warnings.append("No internet connection detected — investigating in 100% Offline mode.")

        if use_online:
            try:
                if progress_cb:
                    progress_cb("Investigating clues online via Gemini AI...")
                data, used = self._run_online_gemini(full_text, api_key)
                score = max(0, min(100, int(data.get("credibility_score", forensic_score))))
                verdict = str(data.get("verdict", score_to_verdict(score))).upper()
                if verdict not in {"LIKELY REAL", "SUSPICIOUS", "LIKELY FAKE"}:
                    verdict = score_to_verdict(score)

                clues: List[Clue] = []
                for rf in data.get("red_flags", []) or []:
                    clues.append(Clue("red_flag", "AI Red Flag", str(rf)))
                for ts in data.get("trust_signals", []) or []:
                    clues.append(Clue("trust_signal", "AI Trust Signal", str(ts)))
                clues.extend(forensic_clues)

                tips = [str(t) for t in (data.get("verification_tips", []) or [])]
                return CaseReport(
                    headline=title,
                    snippet=snippet,
                    verdict=verdict,
                    credibility_score=score,
                    engine_used=used,
                    summary=str(data.get("summary", "")).strip() or "Investigation complete.",
                    clues=clues,
                    verification_tips=tips or _default_verification_tips(),
                    warnings=warnings,
                )
            except Exception as exc:
                if engine_norm == "online":
                    raise
                warnings.append(f"Online investigation failed ({exc}); fell back to Offline mode.")

        # Offline execution: local RoBERTa transformer + Forensic Linguistic Engine
        ml_score, model_id, ml_warnings = self._run_offline_transformer(full_text, progress_cb=progress_cb)
        warnings.extend(ml_warnings)

        if ml_score is not None:
            combined_score = int(round(0.65 * ml_score + 0.35 * forensic_score))
            engine_used = f"Offline (Transformer: {model_id} + Forensics)"
            forensic_clues.insert(
                0,
                Clue(
                    "trust_signal" if ml_score >= 60 else ("red_flag" if ml_score <= 40 else "neutral"),
                    "Local Neural Classifier",
                    f"Pretrained RoBERTa model estimated {ml_score}% credibility.",
                ),
            )
        else:
            combined_score = forensic_score
            engine_used = "Offline (Forensic Linguistic Engine)"

        verdict = score_to_verdict(combined_score)
        summary = (
            f"The Detective rated this text as {verdict} ({combined_score}/100 credibility) "
            f"based on {len(forensic_clues)} extracted forensic signal(s)."
        )
        return CaseReport(
            headline=title,
            snippet=snippet,
            verdict=verdict,
            credibility_score=combined_score,
            engine_used=engine_used,
            summary=summary,
            clues=forensic_clues,
            verification_tips=_default_verification_tips(),
            warnings=warnings,
        )


def _default_verification_tips() -> List[str]:
    return [
        "Cross-check the headline on at least two independent, established news outlets.",
        "Verify the original publication date, author byline, and primary source link.",
        "Watch out for emotional urgency ('share before deleted') or unnamed 'secret insiders'.",
    ]


# --------------------------------------------------------------- export utils
def export_cases_txt(reports: Sequence[CaseReport], dest: str | Path) -> Path:
    path = Path(dest)
    blocks = []
    for r in reports:
        clue_lines = "\n".join(f"  [{c.kind.upper()}] {c.title}: {c.detail}" for c in r.clues)
        tip_lines = "\n".join(f"  - {t}" for t in r.verification_tips)
        blocks.append(
            f"=== CASE FILE: {r.headline} ===\n"
            f"Verdict: {r.verdict} ({r.credibility_score}/100) | Engine: {r.engine_used} | {r.timestamp}\n"
            f"Summary: {r.summary}\n"
            f"Clues:\n{clue_lines}\n"
            f"Verification Steps:\n{tip_lines}\n"
        )
    path.write_text("\n".join(blocks), encoding="utf-8")
    return path


def export_cases_csv(reports: Sequence[CaseReport], dest: str | Path) -> Path:
    path = Path(dest)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["timestamp", "headline", "verdict", "credibility_score", "engine", "summary", "clues"])
        for r in reports:
            clues_str = " | ".join(f"{c.title}: {c.detail}" for c in r.clues)
            writer.writerow([r.timestamp, r.headline, r.verdict, r.credibility_score, r.engine_used, r.summary, clues_str])
    return path
