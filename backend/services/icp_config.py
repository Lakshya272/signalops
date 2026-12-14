from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, Field, model_validator


class PersonaConfig(BaseModel):
    company_name: str = Field(..., min_length=1)
    target_icp_label: str = Field(..., min_length=1)
    min_icp_revenue_billions: float = Field(default=1.0, ge=0.0)
    nurture_opener: str = Field(..., min_length=1)


class LLMConfig(BaseModel):
    primary_model: str = Field(default="gemini-3.5-flash-lite", min_length=1)
    fallback_models: list[str] = Field(default_factory=lambda: ["gemini-3.1-flash-lite", "gemini-3.8-flash"])
    temperature: float = Field(default=0.15, ge=0.0, le=1.0)
    http_timeout_ms: int = Field(default=15000, ge=1000, le=120000)
    failover_cooldown_seconds: int = Field(default=180, ge=10, le=3600)
    input_price_per_million_usd: float = Field(default=0.10, ge=0.0)
    output_price_per_million_usd: float = Field(default=0.40, ge=0.0)


class ScoringWeightsConfig(BaseModel):
    revenue_icp: int = Field(default=25, ge=0, le=50)
    legacy_debt: int = Field(default=25, ge=0, le=50)
    gcp_ai: int = Field(default=25, ge=0, le=50)
    buying_trigger: int = Field(default=25, ge=0, le=50)


class PillarLabelsConfig(BaseModel):
    revenue_icp: str = "Revenue ICP Fit"
    legacy_debt: str = "Legacy Modernization"
    gcp_ai: str = "Cloud & Enterprise AI"
    buying_trigger: str = "Buying Window / Exec"


class TiersConfig(BaseModel):
    tier1_name: str = "Tier 1 (Priority)"
    tier1_queue: str = "Enterprise AE + Solutions Architect"
    tier2_name: str = "Tier 2 (Warm)"
    tier2_queue: str = "SDR Outbound Sequence"
    tier3_name: str = "Tier 3 (Nurture / Disqualified)"
    tier3_queue: str = "Automated Marketing Nurture"


class RoutingDefaultsConfig(BaseModel):
    tier1_cutoff: int = Field(default=82, ge=60, le=95)
    tier2_cutoff: int = Field(default=55, ge=30, le=75)
    weights: ScoringWeightsConfig = Field(default_factory=ScoringWeightsConfig)
    pillar_labels: PillarLabelsConfig = Field(default_factory=PillarLabelsConfig)
    tiers: TiersConfig = Field(default_factory=TiersConfig)

    @model_validator(mode="after")
    def validate_cutoffs(self) -> "RoutingDefaultsConfig":
        if self.tier2_cutoff >= self.tier1_cutoff:
            raise ValueError("routing_defaults.tier2_cutoff must be strictly less than tier1_cutoff")
        return self


class FastGateConfig(BaseModel):
    blocked_email_domains: list[str] = Field(default_factory=list)
    blocked_tld_suffixes: list[str] = Field(default_factory=list)
    blocked_title_keywords: list[str] = Field(default_factory=list)


class TavilyQueryTemplate(BaseModel):
    bucket: Literal["exec_trigger", "gcp_cloud", "ai_initiative", "legacy_debt"]
    primary: str = Field(..., min_length=3)
    primary_ambiguous: str | None = None
    time_range: Literal["day", "week", "month", "year"] | None = None
    fallback: str | None = None
    fallback_ambiguous: str | None = None


class CollectorsConfig(BaseModel):
    timeout_seconds: float = Field(default=12.0, ge=2.0, le=60.0)
    max_results_per_query: int = Field(default=6, ge=1, le=20)
    tavily_queries: list[TavilyQueryTemplate] = Field(..., min_length=1)


class PlayDefinition(BaseModel):
    name: str = Field(..., min_length=1)
    short_label: str = Field(..., min_length=1)
    pitch_focus: str = Field(..., min_length=1)


class PlaysConfig(BaseModel):
    legacy_modernization: PlayDefinition
    cloud_ai_cosell: PlayDefinition
    enterprise_automation: PlayDefinition
    nurture: PlayDefinition


class FreshnessDaysConfig(BaseModel):
    exec_trigger: int = Field(default=365, ge=30, le=3650)
    ai_initiative: int = Field(default=730, ge=30, le=3650)
    infrastructure: int = Field(default=1825, ge=90, le=3650)


class ForbiddenPattern(BaseModel):
    pattern: str = Field(..., min_length=1)
    label: str = Field(..., min_length=1)


class ForbiddenTopicsConfig(BaseModel):
    when_legacy_absent: list[ForbiddenPattern] = Field(default_factory=list)
    when_gcp_absent: list[ForbiddenPattern] = Field(default_factory=list)


class GuardrailsConfig(BaseModel):
    freshness_days: FreshnessDaysConfig = Field(default_factory=FreshnessDaysConfig)
    max_opener_chars: int = Field(default=260, ge=100, le=600)
    banned_buzzwords: list[str] = Field(default_factory=list)
    forbidden_topics: ForbiddenTopicsConfig = Field(default_factory=ForbiddenTopicsConfig)


class ICPConfig(BaseModel):
    """Top-level declarative ICP & Playbook configuration loaded from config/icp_config.yaml."""

    persona: PersonaConfig
    llm: LLMConfig = Field(default_factory=LLMConfig)
    routing_defaults: RoutingDefaultsConfig = Field(default_factory=RoutingDefaultsConfig)
    fast_gate: FastGateConfig = Field(default_factory=FastGateConfig)
    collectors: CollectorsConfig
    plays: PlaysConfig
    guardrails: GuardrailsConfig = Field(default_factory=GuardrailsConfig)


def resolve_icp_config_path() -> Path:
    env_override = os.getenv("ICP_CONFIG_PATH", "").strip()
    if env_override:
        return Path(env_override)

    backend_dir = Path(__file__).resolve().parents[1]
    repo_root = backend_dir.parent
    candidates = [
        repo_root / "config" / "icp_config.yaml",
        backend_dir / "config" / "icp_config.yaml",
    ]
    for path in candidates:
        if path.exists():
            return path
    return candidates[0]


@lru_cache(maxsize=4)
def load_icp_config(config_path: str | None = None) -> ICPConfig:
    """Load and strictly validate config/icp_config.yaml via Pydantic v2."""
    path = Path(config_path) if config_path else resolve_icp_config_path()
    if not path.exists():
        raise FileNotFoundError(
            f"SignalOps ICP configuration not found at {path}. "
            "Provide config/icp_config.yaml or set ICP_CONFIG_PATH."
        )
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError(f"Invalid YAML root in {path}: expected a mapping.")
    return ICPConfig.model_validate(raw)


icp_config: ICPConfig = load_icp_config()
